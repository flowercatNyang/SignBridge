"""Build the standalone backend ZIP from an explicit list of public files."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
FILES = (
    "start_server.bat", "backend/.env.example", "backend/__init__.py",
    "backend/assistant.py", "backend/guided.py", "backend/server.py",
    "backend/README.md",
)

if __name__ == "__main__":
    archive = ROOT / "dist" / "SignBridge-Backend.zip"
    archive.parent.mkdir(exist_ok=True)
    with ZipFile(archive, "w", compression=ZIP_DEFLATED) as bundle:
        for name in FILES:
            dest = "README.md" if name == "backend/README.md" else name
            bundle.write(ROOT / name, dest)
    print(archive)
