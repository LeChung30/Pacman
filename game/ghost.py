from __future__ import annotations

from enum import Enum

from ai.pathfinding import bfs_distances
from ai.strategy import RandomStrategy
from . import constants as K
from .direction import Direction
from .entities import Entity
from .grid import Grid, cells_under

INF = 10**9


class GhostState(Enum):
    INDOOR = 0      # đứng trong nhà, chờ tới giờ
    LEAVING = 1     # đang đi (theo kịch bản) ra khỏi nhà
    ACTIVE = 2      # đang đuổi Pacman theo strategy
    FRIGHTENED = 3  # đang sợ (Pacman ăn energizer): đi ngẫu nhiên, ăn được
    EATEN = 4       # chỉ còn đôi mắt, chạy về cửa nhà bằng BFS
    ENTERING = 5    # đang đi (theo kịch bản) vào nhà để hồi sinh


ON_MAP = (GhostState.ACTIVE, GhostState.FRIGHTENED, GhostState.EATEN)


class Ghost(Entity):
    def __init__(self, grid: Grid, name: str, pacman, strategy, release_delay: float, frightened_strategy=None,
                 speed_mult: float = 1.0):
        x, y = grid.level.spawns[name]
        super().__init__(grid, (int(x), int(y)), K.GHOST_SPEED * speed_mult)
        self.speed_mult = speed_mult                     # theo độ khó
        self.name = name
        self.pacman = pacman
        self.strategy = strategy
        self.frightened_strategy = frightened_strategy or RandomStrategy()
        self.facing = Direction.LEFT
        self.fright_timer = 0.0
        self.free_pos = (x, y)                           # vị trí tự do khi ở trong nhà / đang vào-ra nhà
        self._door = grid.level.spawns["blinky"]         # điểm ngay trên cửa nhà ma
        self._door_cells = cells_under(*self._door)
        self._home = grid.level.spawns["pinky"]          # tâm nhà ma
        self._wait = release_delay
        self._timer = 0.0
        self._waypoints: list[tuple[float, float]] = []
        self._reverse_pending = False
        self._home_dist: dict | None = None
        if name == "blinky":
            self.state = GhostState.ACTIVE
            self.place(x, y, Direction.LEFT)
        else:
            self.state = GhostState.INDOOR

    # ---- trạng thái ----
    @property
    def on_map(self) -> bool:
        return self.state in ON_MAP

    @property
    def position(self) -> tuple[float, float]:
        return super().position if self.on_map else self.free_pos

    def _current_speed(self) -> float:
        if self.state is GhostState.EATEN:
            return K.GHOST_EATEN_SPEED
        base = K.GHOST_FRIGHT_SPEED if self.state is GhostState.FRIGHTENED else K.GHOST_SPEED * self.speed_mult
        return base * (K.GHOST_SLOW_FACTOR if self.grid.in_slow_zone(self.cell) else 1.0)

    def frighten(self, duration: float) -> None:
        """Gọi khi Pacman ăn energizer. Chỉ ma đang trên map (chưa bị ăn) mới sợ."""
        if self.state not in (GhostState.ACTIVE, GhostState.FRIGHTENED):
            return
        was_active = self.state is GhostState.ACTIVE
        self.state = GhostState.FRIGHTENED
        self.fright_timer = duration
        self.speed = self._current_speed()
        if was_active:                                   # như bản gốc: ma quay đầu khi bắt đầu sợ
            if self.target is not None:
                self.reverse()
            else:
                self._reverse_pending = True

    def get_eaten(self) -> None:
        self.state = GhostState.EATEN
        self.fright_timer = 0.0
        self.speed = self._current_speed()

    # ---- logic trên map ----
    def choose_direction(self) -> Direction | None:
        if not self.on_map:
            return None
        options = [d for d, _ in self.grid.neighbors(self.cell)]
        if not options:
            return None
        if self.state is GhostState.EATEN:               # mắt ma: đi thẳng về cửa nhà bằng đường ngắn nhất
            if self._home_dist is None:
                self._home_dist = bfs_distances(self.grid, self._door_cells[0])
            return min(options, key=lambda d: self._home_dist.get(self.grid.step(self.cell, d), INF))
        if self._reverse_pending:
            self._reverse_pending = False
            if self.direction is not None and self.direction.opposite() in options:
                return self.direction.opposite()
        if self.direction is not None:
            forward = [d for d in options if d is not self.direction.opposite()]
            options = forward or options                  # chỉ quay đầu khi cụt đường
        strategy = self.frightened_strategy if self.state is GhostState.FRIGHTENED else self.strategy
        return strategy.choose(self, self.pacman, self.grid, options)

    def on_arrive(self) -> None:
        if self.state is GhostState.EATEN and self.cell in self._door_cells:
            self._start_entering()
            return
        self.speed = self._current_speed()

    # ---- vòng đời ----
    def update(self, dt: float) -> None:
        if self.state is GhostState.INDOOR:
            self._timer += dt
            if self._timer >= self._wait:
                self._start_leaving()
        elif self.state in (GhostState.LEAVING, GhostState.ENTERING):
            if self._follow_waypoints(dt):
                self._finish_scripted_move()
        else:
            if self.state is GhostState.FRIGHTENED:
                self.fright_timer -= dt
                if self.fright_timer <= 0:
                    self.state = GhostState.ACTIVE
                    self.speed = self._current_speed()
            super().update(dt)
            if self.direction is not None:
                self.facing = self.direction

    # ---- đi theo kịch bản (trong nhà, không dùng collision_map) ----
    def _start_leaving(self) -> None:
        self.state = GhostState.LEAVING
        door_x, door_y = self._door
        x, y = self.free_pos
        self._waypoints = [(door_x, y)] if x != door_x else []   # căn giữa theo chiều ngang
        self._waypoints.append((door_x, door_y))                  # rồi đi thẳng lên qua cửa

    def _start_entering(self) -> None:
        self.state = GhostState.ENTERING
        self.free_pos = (float(self.cell[0]), float(self.cell[1]))
        self.target, self.direction, self.progress = None, None, 0.0
        door_x, door_y = self._door
        self._waypoints = [(door_x, door_y), (door_x, self._home[1])]   # trượt vào giữa cửa rồi đi xuống

    def _follow_waypoints(self, dt: float) -> bool:
        """Đi theo các điểm (chỉ theo trục). Trả về True khi đã tới điểm cuối."""
        budget = (K.GHOST_LEAVE_SPEED if self.state is GhostState.LEAVING else K.GHOST_EATEN_SPEED) * dt
        x, y = self.free_pos
        while budget > 1e-9 and self._waypoints:
            wx, wy = self._waypoints[0]
            dx, dy = wx - x, wy - y
            dist = abs(dx) + abs(dy)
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
        return not self._waypoints

    def _finish_scripted_move(self) -> None:
        x, y = self.free_pos
        if self.state is GhostState.LEAVING:
            self.state = GhostState.ACTIVE
            self.place(x, y, Direction.LEFT)
            self.speed = self._current_speed()
        else:                                            # ENTERING xong: nghỉ chút rồi đi ra lại
            self.state = GhostState.INDOOR
            self._timer, self._wait = 0.0, K.REVIVE_DELAY

    
    # ---- lưu / nạp ----
    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update(name=self.name, state=self.state.name, facing=self.facing.name,
                 free_pos=list(self.free_pos), timer=self._timer, wait=self._wait,
                 fright_timer=self.fright_timer, waypoints=[list(w) for w in self._waypoints],
                 reverse_pending=self._reverse_pending)
        return d

    def load_dict(self, d: dict) -> None:
        if d["name"] != self.name:
            raise ValueError("sai tên ma")
        super().load_dict(d)
        try:
            state = GhostState[d["state"]]
        except KeyError:
            raise ValueError("trạng thái ma không hợp lệ") from None
        if state in ON_MAP and not self.grid.is_walkable(self.cell):
            raise ValueError(f"ma {self.name} đang ở ô tường")
        facing = self._parse_direction(d["facing"])
        if facing is None:
            raise ValueError("thiếu hướng nhìn")
        self.state, self.facing = state, facing
        self.free_pos = (float(d["free_pos"][0]), float(d["free_pos"][1]))
        self._timer, self._wait = float(d["timer"]), float(d["wait"])
        self.fright_timer = float(d["fright_timer"])
        self._waypoints = [(float(x), float(y)) for x, y in d["waypoints"]]
        self._reverse_pending = bool(d["reverse_pending"])