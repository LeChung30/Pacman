"""Liệt kê skin Pacman trong assets/images/pacman (mỗi skin là 1 thư mục có walk/dead/aura.png)."""
from .paths import ASSET_DIR

REQUIRED = ("walk.png", "dead.png", "aura.png")


def list_skins() -> list[str]:
    root = ASSET_DIR / "images" / "pacman"
    skins = sorted(p.name for p in root.iterdir() if p.is_dir() and all((p / f).exists() for f in REQUIRED))
    if "default" in skins:                      # đưa default lên đầu
        skins.remove("default")
        skins.insert(0, "default")
    return skins