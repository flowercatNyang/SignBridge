"""Project paths shared by CLI entry points and the inference pipeline."""

from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data"
MODEL_DIR = PROJECT_ROOT / "models"
REPORT_DIR = PROJECT_ROOT / "reports"
MEDIAPIPE_DIR = PROJECT_ROOT / "assets" / "mediapipe"

TEAM_VIDEO_DIR = DATA_DIR / "selfmade_data"
EXPERT_DIR = DATA_DIR / "expert_data"
SEQUENCE_DIR = DATA_DIR / "processed"
