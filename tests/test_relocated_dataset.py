import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np

from modules.data import read_manifest
from modules.preprocessing import load_manifest, run_preprocessing, write_manifest
from modules.vocabulary import LABEL_MAP


class RelocatedDatasetTest(unittest.TestCase):
    def test_reuses_legacy_windows_cache_after_move(self):
        with tempfile.TemporaryDirectory(prefix="수어 프로젝트 ") as temp:
            root = Path(temp)
            videos = root / "raw recordings"
            videos.mkdir()
            clip = videos / "sample_WORD1152.mp4"
            clip.touch()
            (root / "core_label_map.json").write_text(json.dumps(LABEL_MAP))
            cached = root / "sequences" / "team" / "old_hash.npz"
            cached.parent.mkdir(parents=True)
            np.savez(cached, x=np.zeros((30, 452)))
            manifest = root / "manifest.csv"
            write_manifest(manifest, [{
                "path": r"sequences\team\old_hash.npz", "domain": "team",
                "signer_id": "sample", "class_key": "WORD1152", "label": LABEL_MAP["WORD1152"],
                "source_video": r"D:\old machine\videos\sample_WORD1152.mp4", "camera_angle": "정면",
            }])
            self.assertEqual(read_manifest(manifest)[0].path, cached)
            with patch("modules.preprocessing.create_landmarkers", return_value=(Mock(), Mock())), \
                 patch("modules.preprocessing.validate_counts"), \
                 patch("modules.preprocessing.process_video") as extract:
                for _ in range(2):
                    self.assertEqual(run_preprocessing(root, root / "unused", root, ("team",),
                                                       flat_team_root=videos), (1, 0))
                extract.assert_not_called()
            row, = load_manifest(manifest)
            self.assertEqual(row["source_video"], clip.name)
            self.assertEqual(row["path"], cached.relative_to(root).as_posix())
            self.assertEqual(list(root.rglob("*.npz")), [cached])
