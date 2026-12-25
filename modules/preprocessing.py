import argparse
import csv
import hashlib
import json
import re
import unicodedata
from pathlib import Path, PureWindowsPath

import cv2
import mediapipe as mp
import numpy as np

from .features import build_temporal_features, extract_keypoints
from .utils import MockResults
from .vocabulary import EXPECTED_PER_CLASS, LABEL_MAP, NUM_CLASSES, WORDS, DISPLAY_LABELS
from .paths import DATA_DIR, PROJECT_ROOT, SEQUENCE_DIR, TEAM_VIDEO_DIR


VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".mkv", ".webm"}
FILENAME_FORMATS = ("signer-angle-word", "signer-word-angle")
DOMAINS = ("expert", "team", "external")


def create_landmarkers(project_dir):
    project_dir = Path(project_dir)
    asset_dir = project_dir / "assets" / "mediapipe"
    base_options = mp.tasks.BaseOptions
    running_mode = mp.tasks.vision.RunningMode
    hand_options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=base_options(model_asset_path=str(asset_dir / "hand_landmarker.task")),
        running_mode=running_mode.IMAGE,
        num_hands=2,
        min_hand_detection_confidence=0.5,
        min_hand_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )
    pose_options = mp.tasks.vision.PoseLandmarkerOptions(
        base_options=base_options(model_asset_path=str(asset_dir / "pose_landmarker_lite.task")),
        running_mode=running_mode.IMAGE,
        min_pose_detection_confidence=0.5,
        min_pose_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )
    return (
        mp.tasks.vision.HandLandmarker.create_from_options(hand_options),
        mp.tasks.vision.PoseLandmarker.create_from_options(pose_options),
    )


def resize_for_detection(frame, max_dimension=640):
    if max(frame.shape[:2]) <= max_dimension:
        return frame
    scale = max_dimension / max(frame.shape[:2])
    return cv2.resize(frame, None, fx=scale, fy=scale)


def process_video(video_path, hand_landmarker, pose_landmarker, frame_stride=2):
    capture = cv2.VideoCapture(str(video_path))
    if not capture.isOpened():
        raise ValueError(f"Cannot open video: {video_path}")

    frame_features, hand_masks = [], []
    try:
        frame_index = 0
        while True:
            success, frame = capture.read()
            if not success:
                break
            frame_index += 1
            if frame_index % frame_stride:
                continue
            # Same stride as webcam inference; limit detection resolution.
            frame = resize_for_detection(frame)
            height, width = frame.shape[:2]
            image = mp.Image(
                image_format=mp.ImageFormat.SRGB,
                data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB),
            )
            results = MockResults(pose_landmarker.detect(image), hand_landmarker.detect(image))
            features, mask = extract_keypoints(results, width, height, return_mask=True)
            frame_features.append(features)
            hand_masks.append(mask)
    finally:
        capture.release()

    if not frame_features:
        raise ValueError(f"No frames decoded: {video_path}")
    return build_temporal_features(frame_features, hand_masks)


def parse_team_filename(video_path, filename_format="signer-angle-word"):
    """Use an explicit layout: words such as 위/아래 can also be camera angles."""
    if filename_format not in FILENAME_FORMATS:
        raise ValueError(f"Unknown filename format: {filename_format}")
    parts = unicodedata.normalize("NFC", Path(video_path).stem).split("_")
    if len(parts) == 2:
        signer, word = parts
        angle = "정면"
    elif len(parts) == 3:
        if filename_format == "signer-word-angle":
            signer, word, angle = parts
        else:
            signer, angle, word = parts
    else:
        raise ValueError(f"Expected signer_[angle_]word: {video_path}")
    if not signer or not angle:
        raise ValueError(f"Empty signer or angle: {video_path}")
    if filename_format == "signer-word-angle" or len(parts) == 3:
        word = {"위": "WORD2576", "위(장기)": "WORD2100", "팔(8)": "WORD2639",
                "(8)": "WORD2639"}.get(word, word)
    if word == "위":
        raise ValueError(f"Ambiguous 위: use WORD2100/위(내장) or WORD2576/위(방향): {video_path}")
    matches = [word] if word in WORDS else [key for key, name in WORDS.items()
                                          if name == word or DISPLAY_LABELS.get(key) == word]
    if len(matches) != 1:
        raise ValueError(f"Unknown active word {word!r}: {video_path}")
    return signer, angle, matches[0]


def find_class_key(path, label_map):
    matches = re.findall(r"WORD\d{4}", str(path).upper())
    return next((match for match in matches if match in label_map), None)


def find_signer_id(video_path, domain, domain_root):
    relative = video_path.relative_to(domain_root)
    if domain in {"team", "external"}:
        if len(relative.parts) < 3:
            raise ValueError(
                f"{domain} videos must use {domain}/<signer_id>/<class_key>/<video>"
            )
        return relative.parts[0]
    match = re.search(r"(REAL\d+)", str(relative).upper())
    return match.group(1) if match else "expert_unknown"


def discover_videos(raw_root, domains):
    for domain in domains:
        domain_root = raw_root / domain
        if not domain_root.exists():
            continue
        for path in domain_root.rglob("*"):
            if path.is_file() and path.suffix.lower() in VIDEO_EXTENSIONS:
                yield domain, domain_root, path


def _output_path(processed_root, domain, class_key, signer_id, relative_source):
    digest = hashlib.sha1(relative_source.encode("utf-8")).hexdigest()[:12]
    return processed_root / "sequences" / domain / class_key / signer_id / f"{digest}.npz"


def load_manifest(manifest_path):
    if not manifest_path.exists():
        return []
    with manifest_path.open("r", encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        row["path"] = row["path"].replace("\\", "/")
    return rows


def write_manifest(manifest_path, rows):
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    fields = ["path", "label", "class_key", "domain", "signer_id", "source_video", "camera_angle"]
    with manifest_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda row: (row["domain"], int(row["label"]), row["path"])))


def validate_counts(rows, label_map, domains):
    failures = []
    for domain, required in EXPECTED_PER_CLASS.items():
        if domain not in domains:
            continue
        for class_key in label_map:
            count = sum(
                row["domain"] == domain and row["class_key"] == class_key for row in rows
            )
            if count < required:
                failures.append(f"{domain}/{class_key}: {count} found, {required} required")
    if failures:
        preview = "\n".join(failures[:20])
        raise ValueError(f"Dataset count validation failed:\n{preview}")


def run_preprocessing(project_dir, raw_root, processed_root, domains, overwrite=False, flat_team_root=None,
                      filename_format="signer-angle-word"):
    label_map_path = processed_root / "core_label_map.json"
    with label_map_path.open("r", encoding="utf-8") as handle:
        label_map = json.load(handle)
    if label_map != LABEL_MAP:
        raise ValueError(f"Expected the active {NUM_CLASSES}-word label map")

    manifest_path = processed_root / "manifest.csv"
    existing = load_manifest(manifest_path)
    retained = [row for row in existing if row["domain"] not in domains]
    for row in retained:
        if row["domain"] == "expert" and "#" in row["source_video"]:
            row["source_video"] = PureWindowsPath(row["source_video"]).name
    cached = {}
    for row in existing:
        if row["domain"] in domains:
            key = (row["domain"], row["class_key"], row["signer_id"])
            cached.setdefault(key, []).append(row)
    rows, failures = [], []
    hands, pose = create_landmarkers(project_dir)
    try:
        videos = list(discover_videos(raw_root, domains)) if raw_root is not None else []
        if flat_team_root is not None:
            if "team" not in domains:
                raise ValueError("--flat-team-root requires --domain team")
            videos.extend(("team", flat_team_root, p) for p in sorted(flat_team_root.iterdir())
                          if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS)
        for video_index, (domain, domain_root, video_path) in enumerate(videos, 1):
            class_key = find_class_key(video_path, label_map)
            flat = flat_team_root is not None and domain_root == flat_team_root
            if class_key is None and not flat:
                failures.append(f"No class key: {video_path}")
                continue
            try:
                angle = "unknown"
                if flat:
                    signer_id, angle, class_key = parse_team_filename(video_path, filename_format)
                else:
                    signer_id = find_signer_id(video_path, domain, domain_root)
                relative_source = video_path.relative_to(domain_root).as_posix()
                output_path = _output_path(
                    processed_root, domain, class_key, signer_id, relative_source
                )
                # Reuse legacy cache names derived from the original machine's absolute path.
                matches = []
                for row in cached.get((domain, class_key, signer_id), []):
                    source = row["source_video"].replace("\\", "/")
                    absolute = Path(source).is_absolute() or PureWindowsPath(source).is_absolute()
                    if source == relative_source or (absolute and source.endswith("/" + relative_source)):
                        matches.append(processed_root / row["path"])
                if len(matches) == 1 and matches[0].is_file():
                    output_path = matches[0]
                if overwrite or not output_path.exists():
                    sequence = process_video(video_path, hands, pose)
                    output_path.parent.mkdir(parents=True, exist_ok=True)
                    np.savez_compressed(output_path, x=sequence)
                rows.append(
                    {
                        "path": output_path.relative_to(processed_root).as_posix(),
                        "label": label_map[class_key],
                        "class_key": class_key,
                        "domain": domain,
                        "signer_id": signer_id,
                        "source_video": relative_source,
                        "camera_angle": angle,
                    }
                )
                print(f"Video {video_index}/{len(videos)}: {signer_id} / {WORDS[class_key]} / {angle}", flush=True)
            except (OSError, ValueError) as error:
                failures.append(str(error))
    finally:
        hands.close()
        pose.close()

    all_rows = retained + rows
    write_manifest(manifest_path, all_rows)
    if failures:
        failure_path = processed_root / "preprocessing_failures.txt"
        failure_path.write_text("\n".join(failures), encoding="utf-8")
    validate_counts(all_rows, label_map, set(domains))
    return len(rows), len(failures)


def main():
    parser = argparse.ArgumentParser(description="Preprocess all videos with one MediaPipe pipeline")
    parser.add_argument("--project-dir", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--raw-root", type=Path, help="Root of a structured domain dataset")
    parser.add_argument("--processed-root", type=Path, default=SEQUENCE_DIR)
    parser.add_argument("--domain", choices=DOMAINS, action="append")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--flat-team-root", type=Path)
    parser.add_argument("--filename-format", choices=FILENAME_FORMATS, default="signer-angle-word")
    args = parser.parse_args()
    domains = tuple(args.domain or (DOMAINS if args.raw_root else ("team",)))
    if args.raw_root is None and "team" in domains and args.flat_team_root is None:
        args.flat_team_root = TEAM_VIDEO_DIR
    if args.raw_root is None and any(domain != "team" for domain in domains):
        args.raw_root = DATA_DIR / "raw_videos"
    processed, failed = run_preprocessing(
        args.project_dir.resolve(),
        args.raw_root.resolve() if args.raw_root else None,
        args.processed_root.resolve(),
        domains,
        args.overwrite,
        args.flat_team_root.resolve() if args.flat_team_root else None,
        args.filename_format,
    )
    print(f"Processed {processed} videos. Failed {failed}.")


if __name__ == "__main__":
    main()
