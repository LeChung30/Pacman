from __future__ import annotations

from enum import Enum

from . import constants as K
from .direction import Direction
from .entities import Entity
from .grid import Grid


class GhostState(Enum):
    INDOOR = 0    # đứng trong nhà, chờ tới giờ
    LEAVING = 1   # đang đi (theo kịch bản) ra khỏi nhà
    ACTIVE = 2    # đang trên map, chạy theo strategy


class Ghost(Entity):
    def __init__(self, grid: Grid, name: str, pacman, strategy, release_delay: float):
        x, y = grid.level.spawns[name]
        super().__init__(grid, (int(x), int(y)), K.GHOST_SPEED)
        self.name = name
        self.pacman = pacman
        self.strategy = strategy
        self.release_delay = release_delay
        self.facing = Direction.LEFT
        self.free_pos = (x, y)                       # vị trí tự do khi còn trong nhà
        self._door = grid.level.spawns["blinky"]     # điểm ngay trên cửa nhà ma
        self._timer = 0.0
        self._waypoints: list[tuple[float, float]] = []
        if name == "blinky":
            self.state = GhostState.ACTIVE
            self.place(x, y, Direction.LEFT)
        else:
            self.state = GhostState.INDOOR

    # ---- vị trí để vẽ / kiểm tra va chạm ----
    @property
    def position(self) -> tuple[float, float]:
        if self.state is GhostState.ACTIVE:
            return super().position
        return self.free_pos

    # ---- logic trên map ----
    def choose_direction(self) -> Direction | None:
        options = [d for d, _ in self.grid.neighbors(self.cell)]
        if self.direction is not None:
            forward = [d for d in options if d is not self.direction.opposite()]
            options = forward or options          # chỉ quay đầu khi cụt đường
        if not options:
            return None
        return self.strategy.choose(self, self.pacman, self.grid, options)

    def on_arrive(self) -> None:
        slow = self.grid.in_slow_zone(self.cell)
        self.speed = K.GHOST_SPEED * (K.GHOST_SLOW_FACTOR if slow else 1.0)

    # ---- vòng đời ----
    def update(self, dt: float) -> None:
        if self.state is GhostState.INDOOR:
            self._timer += dt
            if self._timer >= self.release_delay:
                self._start_leaving()
        elif self.state is GhostState.LEAVING:
            self._leave(dt)
        else:
            super().update(dt)
            if self.direction is not None:
                self.facing = self.direction

    def _start_leaving(self) -> None:
        self.state = GhostState.LEAVING
        door_x, door_y = self._door
        x, y = self.free_pos
        self._waypoints = []
        if x != door_x:
            self._waypoints.append((door_x, y))     # căn giữa theo chiều ngang
        self._waypoints.append((door_x, door_y))    # rồi đi thẳng lên qua cửa

    def _leave(self, dt: float) -> None:
        budget = K.GHOST_LEAVE_SPEED * dt
        x, y = self.free_pos
        while budget > 1e-9 and self._waypoints:
            wx, wy = self._waypoints[0]
            dx, dy = wx - x, wy - y
            dist = abs(dx) + abs(dy)                # chỉ đi theo trục nên cộng trị tuyệt đối là đủ
            if dx:
                self.facing = Direction.RIGHT if dx > 0 else Direction.LEFT
            elif dy:
                self.facing = Direction.DOWN if dy > 0 else Direction.UP
            if dist <= budget:
                x, y = wx, wy
                budget -= dist
                self._waypoints.pop(0)
            else:
                x += dx / dist * budget
                y += dy / dist * budget
                budget = 0.0
        self.free_pos = (x, y)
        if not self._waypoints:
            self.state = GhostState.ACTIVE
            self.speed = K.GHOST_SPEED
            self.place(x, y, Direction.LEFT)
