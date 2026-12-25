"""Đọc map JSON của repo mẫu (assets/maps/N.json) thành LevelData. Không phụ thuộc pygame.

- map:           ma trận id ô (1..32) chỉ dùng để VẼ (id 32 = ô trong suốt)
- collision_map: ma trận 4 bit cho biết hướng đi được từ mỗi ô
                 (bit0=phải, bit1=xuống, bit2=trái, bit3=lên); 0 = không đi được
- characters:    vị trí xuất phát (x có thể là N.5 = nằm giữa ô N và N+1)
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from .paths import MAPS_DIR

Rect = tuple[int, int, int, int]  # (cột trái, hàng trên, cột phải, hàng dưới) - gồm cả biên
REQUIRED_CHARACTERS = ("pacman", "blinky", "pinky", "inky", "clyde")


@dataclass(frozen=True)
class LevelData:
    level_id: str
    tiles: list[list[int]]
    collision: list[list[int]]
    spawns: dict[str, tuple[float, float]]
    energizers: list[tuple[int, int]]
    fruit: tuple[float, float]
    no_dots: list[Rect]
    slow_zones: list[Rect]

    @property
    def width(self) -> int:
        return len(self.collision[0])

    @property
    def height(self) -> int:
        return len(self.collision)


def available_levels() -> list[str]:
    return sorted((p.stem for p in MAPS_DIR.glob("*.json")), key=lambda s: (len(s), s))


def load_level(level_id: int | str, maps_dir: Path = MAPS_DIR) -> LevelData:
    path = Path(maps_dir) / f"{level_id}.json"
    with open(path, encoding="utf-8") as f:
        raw = json.load(f)
    return parse_level(raw, str(level_id))


def parse_level(raw: dict, level_id: str = "?") -> LevelData:
    tiles, collision = raw["map"], raw["collision_map"]
    h, w = len(collision), len(collision[0])
    if len(tiles) != h or any(len(r) != w for r in tiles) or any(len(r) != w for r in collision):
        raise ValueError(f"Map {level_id}: 'map' và 'collision_map' phải cùng kích thước chữ nhật")
    if any(not 1 <= t <= 32 for r in tiles for t in r):
        raise ValueError(f"Map {level_id}: id ô phải nằm trong 1..32")
    if any(not 0 <= m <= 15 for r in collision for m in r):
        raise ValueError(f"Map {level_id}: collision_map phải nằm trong 0..15")
    chars = raw["characters"]
    missing = [n for n in REQUIRED_CHARACTERS if n not in chars]
    if missing:
        raise ValueError(f"Map {level_id}: thiếu nhân vật {missing}")

    return LevelData(
        level_id=level_id,
        tiles=[list(r) for r in tiles],
        collision=[list(r) for r in collision],
        spawns={n: (float(chars[n][0]), float(chars[n][1])) for n in REQUIRED_CHARACTERS},
        energizers=[(int(x), int(y)) for x, y in raw["static_objects"]["big_dots"]],
        fruit=(float(raw["static_objects"]["fruit"][0]), float(raw["static_objects"]["fruit"][1])),
        no_dots=[tuple(r) for r in raw["rects"]["no_dots"]],
        slow_zones=[tuple(r) for r in raw["rects"]["slow_zone"]],
    )
