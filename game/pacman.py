from __future__ import annotations

from .constants import PACMAN_SPEED
from .direction import Direction
from .entities import Entity
from .grid import Grid

SCORE = {".": 10, "o": 50}


class Pacman(Entity):
    def __init__(self, grid: Grid, score: int = 0):
        x, y = grid.level.spawns["pacman"]
        super().__init__(grid, (int(x), int(y)), PACMAN_SPEED)
        self.place(x, y, Direction.LEFT)
        self.started = False                    # đứng yên cho tới khi người chơi bấm phím đầu tiên
        self.desired: Direction | None = None   # hướng người chơi muốn rẽ (nhớ cho tới ngã rẽ gần nhất)
        self.facing = Direction.LEFT            # hướng nhìn (để vẽ)
        self.score = score
        self.dead = False
        self.pending_energizer = False   # Game đọc cờ này để làm ma sợ

    def set_desired(self, d: Direction) -> None:
        self.started = True
        self.desired = d
        if self.direction is not None and d is self.direction.opposite():
            self.reverse()

    def choose_direction(self) -> Direction | None:
        if self.desired and self.grid.can_move(self.cell, self.desired):
            return self.desired
        return self.direction  # đi tiếp thẳng; _begin_move sẽ kiểm tra có bị chặn không

    def on_arrive(self) -> None:
        item = self.grid.eat(self.cell)
        if item:
            self.score += SCORE[item]
            if item == "o":
                self.pending_energizer = True

    def die(self) -> None:
        self.dead = True

    def update(self, dt: float) -> None:
        if not self.started or self.dead:
            return
        super().update(dt)
        if self.direction is not None:
            self.facing = self.direction

    @property
    def is_moving(self) -> bool:
        return self.started and not self.dead and self.target is not None

    # ---- lưu / nạp ----
    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update(started=self.started, desired=self.desired.name if self.desired else None,
                 facing=self.facing.name, score=self.score, dead=self.dead,
                 pending_energizer=self.pending_energizer)
        return d

    def load_dict(self, d: dict) -> None:
        super().load_dict(d)
        if not self.grid.is_walkable(self.cell):
            raise ValueError("Pacman đang ở ô tường")
        facing = self._parse_direction(d["facing"])
        if facing is None:
            raise ValueError("thiếu hướng nhìn")
        self.facing = facing
        self.desired = self._parse_direction(d.get("desired"))
        self.started = bool(d["started"])
        self.score = int(d["score"])
        self.dead = bool(d["dead"])
        self.pending_energizer = bool(d.get("pending_energizer", False))
