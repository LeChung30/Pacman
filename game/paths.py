"""Đường dẫn tới thư mục assets (không phụ thuộc pygame)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ASSET_DIR = ROOT / "assets"
MAPS_DIR = ASSET_DIR / "maps"
