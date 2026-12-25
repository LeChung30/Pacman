from __future__ import annotations

from .constants import PACMAN_SPEED
from .direction import Direction
from .entities import Entity
from .grid import Grid

SCORE = {".": 10, "o": 50}


class Pacman(Entity):
    def __init__(self, grid: Grid):
        x, y = grid.level.spawns["pacman"]
        super().__init__(grid, (int(x), int(y)), PACMAN_SPEED)
        self.place(x, y, Direction.LEFT)
        self.started = False                    # đứng yên cho tới khi người chơi bấm phím đầu tiên
        self.desired: Direction | None = None   # hướng người chơi muốn rẽ (nhớ cho tới ngã rẽ gần nhất)
        self.facing = Direction.LEFT            # hướng nhìn (để vẽ)
        self.score = 0
        self.dead = False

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
