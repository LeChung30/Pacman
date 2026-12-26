"""Entity: di chuyển mượt từ ô này sang ô kế tiếp theo collision_map.
Logic dùng cell + progress (0..1) nên hợp với AI trên lưới.
Lớp con ghi đè choose_direction() và on_arrive()."""
from __future__ import annotations

from .direction import Direction
from .grid import Cell, Grid


class Entity:
    def __init__(self, grid: Grid, cell: Cell, speed: float):
        self.grid = grid
        self.cell: Cell = cell
        self.target: Cell | None = None
        self.direction: Direction | None = None
        self.progress = 0.0
        self.speed = speed  # ô / giây

    # ---- hook cho lớp con ----
    def choose_direction(self) -> Direction | None:
        return None

    def on_arrive(self) -> None:
        pass

    # ---- lưu / nạp trạng thái (JSON) ----
    @staticmethod
    def _parse_direction(name) -> Direction | None:
        if name is None:
            return None
        try:
            return Direction[name]
        except (KeyError, TypeError):
            raise ValueError(f"hướng không hợp lệ: {name!r}") from None

    def _parse_cell(self, raw) -> Cell:
        try:
            c, r = int(raw[0]), int(raw[1])
        except (TypeError, ValueError, IndexError, KeyError):
            raise ValueError(f"ô không hợp lệ: {raw!r}") from None
        if not (0 <= c < self.grid.width and 0 <= r < self.grid.height):
            raise ValueError(f"ô nằm ngoài map: {raw!r}")
        return (c, r)

    def to_dict(self) -> dict:
        return {
            "cell": list(self.cell),
            "target": list(self.target) if self.target is not None else None,
            "direction": self.direction.name if self.direction is not None else None,
            "progress": self.progress,
            "speed": self.speed,
        }

    def load_dict(self, d: dict) -> None:
        cell = self._parse_cell(d["cell"])
        target = self._parse_cell(d["target"]) if d.get("target") is not None else None
        direction = self._parse_direction(d.get("direction"))
        progress = float(d.get("progress", 0.0))
        if target is not None and (direction is None or not self.grid.is_walkable(target)):
            raise ValueError("đích di chuyển không hợp lệ")
        if not 0.0 <= progress <= 1.0:
            raise ValueError("progress phải nằm trong 0..1")
        self.cell, self.target, self.direction = cell, target, direction
        self.progress = progress if target is not None else 0.0
        self.speed = float(d.get("speed", self.speed))
        
    # ---- đặt vị trí ----
    def place(self, x: float, y: float, heading: Direction = Direction.LEFT) -> None:
        """Đặt theo toạ độ trong JSON. x = N.5 nghĩa là đang ở giữa ô N và N+1, hướng theo heading."""
        self.target, self.direction, self.progress = None, None, 0.0
        if float(x).is_integer():
            self.cell = (int(x), int(y))
            return
        if heading not in (Direction.LEFT, Direction.RIGHT):
            heading = Direction.LEFT
        a = int(x // 1)
        b = (a + 1) % self.grid.width
        if heading is Direction.LEFT:
            self.cell, self.target = (b, int(y)), (a, int(y))
        else:
            self.cell, self.target = (a, int(y)), (b, int(y))
        self.direction, self.progress = heading, 0.5

    # ---- cơ chế chung ----
    @property
    def position(self) -> tuple[float, float]:
        """Vị trí theo đơn vị ô (số thực, góc trên-trái của ô); dùng để vẽ. Đã wrap đường hầm."""
        x, y = self.cell
        if self.direction is not None and self.target is not None:
            x += self.direction.dx * self.progress
            y += self.direction.dy * self.progress
        return (x % self.grid.width, y)

    @property
    def is_moving(self) -> bool:
        return self.target is not None

    @property
    def nearest_cell(self) -> Cell:
        """Ô gần nhất với vị trí hiện tại (dùng làm đích cho AI)."""
        if self.target is not None and self.progress >= 0.5:
            return self.target
        return self.cell

    def _begin_move(self) -> bool:
        d = self.choose_direction()
        if d is None or not self.grid.can_move(self.cell, d):
            self.direction = None
            return False
        self.direction = d
        self.target = self.grid.step(self.cell, d)
        self.progress = 0.0
        return True

    def reverse(self) -> None:
        """Quay đầu ngay giữa 2 ô."""
        if self.target is None or self.direction is None:
            return
        self.cell, self.target = self.target, self.cell
        self.progress = 1.0 - self.progress
        self.direction = self.direction.opposite()

    def update(self, dt: float) -> None:
        budget = self.speed * dt
        while budget > 1e-9:
            if self.target is None and not self._begin_move():
                return
            need = 1.0 - self.progress
            if budget >= need:
                budget -= need
                self.cell, self.target, self.progress = self.target, None, 0.0
                self.on_arrive()
            else:
                self.progress += budget
                budget = 0.0
