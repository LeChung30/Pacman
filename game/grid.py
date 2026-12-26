"""Bản đồ logic của màn chơi. Chỉ chứa dữ liệu + truy vấn, KHÔNG vẽ, KHÔNG phụ thuộc pygame,
để BFS/A*/Minimax dùng chung và có thể copy để mô phỏng."""
from __future__ import annotations

import copy

from .direction import Direction
from .map_loader import LevelData, Rect

Cell = tuple[int, int]  # (cột, hàng)


def cells_under(x: float, y: float) -> list[Cell]:
    """Các ô bị một nhân vật chiếm tại toạ độ (x, y); x = N.5 nghĩa là nằm giữa ô N và N+1."""
    if float(x).is_integer():
        return [(int(x), int(y))]
    a = int(x // 1)
    return [(a, int(y)), (a + 1, int(y))]


class Grid:
    def __init__(self, level: LevelData):
        self.level = level
        self.width = level.width
        self.height = level.height
        self._mask = [list(r) for r in level.collision]
        self._items = [["." if m else " " for m in row] for row in self._mask]

        for x, y in (level.fruit, level.spawns["pacman"]):
            for c, r in cells_under(x, y):
                self._clear(c, r)
        for x0, y0, x1, y1 in level.no_dots:
            for r in range(y0, y1 + 1):
                for c in range(x0, x1 + 1):
                    self._clear(c, r)
        for c, r in level.energizers:
            self._items[r][c] = "o"

        self.dots_left = sum(row.count(".") + row.count("o") for row in self._items)

    def _clear(self, c: int, r: int) -> None:
        if 0 <= r < self.height and 0 <= c < self.width:
            self._items[r][c] = " "

    def copy(self) -> "Grid":
        """Bản sao nhanh (map tĩnh dùng chung, chấm thì sao chép) - dành cho AI mô phỏng."""
        g = copy.copy(self)
        g._items = [list(r) for r in self._items]
        return g

    # ---- lưu / nạp chấm đã ăn ----
    def to_items(self) -> list[str]:
        return ["".join(row) for row in self._items]

    def load_items(self, rows) -> None:
        if not isinstance(rows, list) or len(rows) != self.height:
            raise ValueError("số hàng chấm không khớp map")
        new = []
        for r, row in enumerate(rows):
            if not isinstance(row, str) or len(row) != self.width:
                raise ValueError("độ rộng hàng chấm không khớp map")
            for c, ch in enumerate(row):
                if ch not in (".", "o", " ") or (ch != " " and not self.is_walkable((c, r))):
                    raise ValueError(f"vật phẩm không hợp lệ ở ({c},{r})")
            new.append(list(row))
        self._items = new
        self.dots_left = sum(row.count(".") + row.count("o") for row in new)

    # ---- truy vấn ----
    def mask(self, cell: Cell) -> int:
        c, r = cell
        if r < 0 or r >= self.height:
            return 0
        return self._mask[r][c % self.width]

    def is_walkable(self, cell: Cell) -> bool:
        return self.mask(cell) != 0

    def can_move(self, cell: Cell, d: Direction) -> bool:
        return bool(self.mask(cell) & (1 << d.index))

    def step(self, cell: Cell, d: Direction) -> Cell:
        """Ô kế tiếp theo hướng d (wrap ngang cho đường hầm)."""
        return ((cell[0] + d.dx) % self.width, cell[1] + d.dy)

    def neighbors(self, cell: Cell) -> list[tuple[Direction, Cell]]:
        return [(d, self.step(cell, d)) for d in Direction if self.can_move(cell, d)]

    def item(self, cell: Cell) -> str:
        return self._items[cell[1]][cell[0]]

    @staticmethod
    def in_rects(cell: Cell, rects: list[Rect]) -> bool:
        c, r = cell
        return any(x0 <= c <= x1 and y0 <= r <= y1 for x0, y0, x1, y1 in rects)

    def in_slow_zone(self, cell: Cell) -> bool:
        return self.in_rects(cell, self.level.slow_zones)

    # ---- thay đổi ----
    def eat(self, cell: Cell) -> str | None:
        """Ăn vật phẩm ở ô; trả '.' hoặc 'o' nếu có, ngược lại None."""
        c, r = cell
        ch = self._items[r][c]
        if ch in ".o":
            self._items[r][c] = " "
            self.dots_left -= 1
            return ch
        return None
