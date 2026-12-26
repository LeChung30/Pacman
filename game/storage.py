"""Lưu/đọc JSON: cài đặt, điểm cao, ván đang chơi. Không phụ thuộc pygame.

Thư mục dữ liệu: Windows %APPDATA%\\PacmanPy, Linux/macOS ~/.local/share/pacman_py
(đổi được bằng biến môi trường PACMAN_PY_DATA). Ghi file theo kiểu nguyên tử (ghi file tạm rồi đổi tên)
nên dù game bị tắt giữa chừng, file cũ vẫn nguyên vẹn; file hỏng thì được đổi tên thành *.bad."""
from __future__ import annotations

import json
import os
import sys
import tempfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from . import constants as K

SETTINGS_FILE = "settings.json"
SCORES_FILE = "highscores.json"
SAVE_FILE = "savegame.json"


def data_dir() -> Path:
    override = os.environ.get("PACMAN_PY_DATA")
    if override:
        base = Path(override)
    elif sys.platform == "win32":
        base = Path(os.environ.get("APPDATA", str(Path.home()))) / "PacmanPy"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local" / "share"))) / "pacman_py"
    base.mkdir(parents=True, exist_ok=True)
    return base


def _quarantine(path: Path) -> None:
    try:
        os.replace(path, path.with_suffix(path.suffix + ".bad"))
    except OSError:
        pass


def read_json(name: str) -> dict | None:
    """Trả về dict, hoặc None nếu chưa có file / file hỏng (file hỏng được đổi tên *.bad)."""
    path = data_dir() / name
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        _quarantine(path)
        return None
    if not isinstance(data, dict):
        _quarantine(path)
        return None
    return data


def write_json(name: str, data: dict) -> bool:
    path = data_dir() / name
    tmp = None
    try:
        fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=name + ".", suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)          # đổi tên là thao tác nguyên tử
        return True
    except (OSError, TypeError, ValueError):
        if tmp:
            try:
                os.remove(tmp)
            except OSError:
                pass
        return False                   # ổ đĩa đầy/không ghi được: bỏ qua, không làm sập game


# ---------------- cài đặt ----------------
@dataclass
class Settings:
    skin: str = "default"
    fullscreen: bool = False
    difficulty: str = "normal"

    @classmethod
    def load(cls, skins: list[str]) -> "Settings":
        data = read_json(SETTINGS_FILE) or {}
        s = cls()
        if isinstance(data.get("skin"), str) and data["skin"] in skins:
            s.skin = data["skin"]
        s.fullscreen = data.get("fullscreen") is True
        if isinstance(data.get("difficulty"), str) and data["difficulty"] in K.DIFFICULTIES:
            s.difficulty = data["difficulty"]
        return s

    def save(self) -> bool:
        return write_json(SETTINGS_FILE, {"version": 1, "skin": self.skin, "fullscreen": self.fullscreen,
                                          "difficulty": self.difficulty})


# ---------------- điểm cao ----------------
def load_scores() -> list[dict]:
    data = read_json(SCORES_FILE) or {}
    out = []
    for e in data.get("scores", []) if isinstance(data.get("scores"), list) else []:
        if isinstance(e, dict) and isinstance(e.get("score"), int) and isinstance(e.get("level"), int):
            out.append({"score": e["score"], "level": e["level"], "date": str(e.get("date", ""))})
    out.sort(key=lambda e: -e["score"])
    return out[:K.MAX_HIGHSCORES]


def add_score(score: int, level: int) -> int | None:
    """Thêm điểm; trả về hạng (1 = cao nhất) nếu lọt top, ngược lại None."""
    if score <= 0:
        return None
    scores = load_scores()
    entry = {"score": int(score), "level": int(level), "date": datetime.now().strftime("%Y-%m-%d")}
    rank = sum(1 for e in scores if e["score"] >= score) + 1     # bằng điểm thì người cũ xếp trước
    if rank > K.MAX_HIGHSCORES:
        return None
    scores.insert(rank - 1, entry)
    write_json(SCORES_FILE, {"version": 1, "scores": scores[:K.MAX_HIGHSCORES]})
    return rank


def best_score() -> int:
    scores = load_scores()
    return scores[0]["score"] if scores else 0


# ---------------- ván đang chơi ----------------
def save_game(game_dict: dict) -> bool:
    return write_json(SAVE_FILE, {"version": K.SAVE_VERSION,
                                  "saved_at": datetime.now().isoformat(timespec="seconds"),
                                  "game": game_dict})


def load_game_dict() -> dict | None:
    data = read_json(SAVE_FILE)
    if data is None:
        return None
    if data.get("version") != K.SAVE_VERSION or not isinstance(data.get("game"), dict):
        quarantine_save()
        return None
    return data["game"]


def clear_game() -> None:
    try:
        os.remove(data_dir() / SAVE_FILE)
    except OSError:
        pass


def quarantine_save() -> None:
    _quarantine(data_dir() / SAVE_FILE)