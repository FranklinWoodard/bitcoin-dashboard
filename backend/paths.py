"""Shared data directory. DATA_DIR defaults to backend/data; the Fly volume mounts at /data."""
import os
from pathlib import Path

def data_dir() -> Path:
    p = Path(os.environ.get("DATA_DIR", Path(__file__).parent / "data"))
    p.mkdir(parents=True, exist_ok=True)
    return p
