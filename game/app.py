import random
from math import hypot

import pygame

from ai.strategy import RandomStrategy, ShortestPathStrategy
from . import constants as K
from .direction import Direction
from .ghost import Ghost, GhostState
from .grid import Grid
from .map_loader import available_levels, load_level
from .pacman import Pacman
from . import storage

KEYS = {
    pygame.K_UP: Direction.UP, pygame.K_w: Direction.UP,
    pygame.K_DOWN: Direction.DOWN, pygame.K_s: Direction.DOWN,
    pygame.K_LEFT: Direction.LEFT, pygame.K_a: Direction.LEFT,
    pygame.K_RIGHT: Direction.RIGHT, pygame.K_d: Direction.RIGHT,
}


class Game:
    """State + logic. Không chứa code vẽ."""

    def __init__(self, level_id: int | str = 0, rng: random.Random | None = None, lives: int = K.START_LIVES,
                 difficulty: str = "normal"):
        self.levels = available_levels()
        if str(level_id) not in self.levels:
            raise ValueError(f"Không có map {level_id}; các map có: {self.levels}")
        self.level_index = self.levels.index(str(level_id))
        if difficulty not in K.DIFFICULTIES:
            raise ValueError(f"độ khó không hợp lệ: {difficulty!r}")
        self.difficulty = difficulty
        self.rng = rng or random.Random()
        self.lives = lives
        self.over = False
        self._death_timer = 0.0
        self._clear_timer = 0.0
        self.ghost_chain = 0                         # số ma đã ăn bằng 1 energizer (để nhân điểm)
        self.grid = Grid(load_level(self.levels[self.level_index]))
        self._spawn(score=0)

    def _spawn(self, score: int) -> None:
        """Đặt lại Pacman và ma về chỗ xuất phát (giữ nguyên map/chấm đã ăn)."""
        cfg = K.DIFFICULTIES[self.difficulty]
        self.pacman = Pacman(self.grid, score)
        self.ghosts = [
            Ghost(self.grid, name, self.pacman,
                  ShortestPathStrategy(min(1.0, max(0.0, random_chance + cfg["random_bonus"])), self.rng),
                  delay, RandomStrategy(self.rng), speed_mult=cfg["ghost_speed"])
            for name, (delay, random_chance) in K.GHOSTS.items()
        ]
        self.ghost_chain = 0

    @property
    def cleared(self) -> bool:
        return self.grid.dots_left == 0

    def handle_key(self, key: int) -> None:
        if key in KEYS and not self.pacman.dead and not self.over:
            self.pacman.set_desired(KEYS[key])

    def update(self, dt: float) -> None:
        if self.over:
            return
        if self.cleared:
            self._clear_timer += dt
            if self._clear_timer >= K.CLEAR_DELAY:
                self._next_level()
            return
        if self.pacman.dead:
            self._death_timer += dt
            if self._death_timer >= K.DEATH_DELAY:
                self._after_death()
            return

        self.pacman.update(dt)
        if not self.pacman.started:                  # mọi thứ đứng yên cho tới khi bấm phím
            return
        if self.pacman.pending_energizer:
            self.pacman.pending_energizer = False
            self._frighten_ghosts()
        for ghost in self.ghosts:
            ghost.update(dt)
        self._check_collisions()

    def _frighten_ghosts(self) -> None:
        self.ghost_chain = 0
        for ghost in self.ghosts:
            ghost.frighten(K.DIFFICULTIES[self.difficulty]["fright_time"])

    def _check_collisions(self) -> None:
        px, py = self.pacman.position
        for ghost in self.ghosts:
            if ghost.state not in (GhostState.ACTIVE, GhostState.FRIGHTENED):
                continue                              # mắt ma / ma trong nhà không va chạm
            gx, gy = ghost.position
            dx = abs(px - gx)
            dx = min(dx, self.grid.width - dx)        # có tính đường hầm
            if hypot(dx, py - gy) >= K.COLLISION_DIST:
                continue
            if ghost.state is GhostState.FRIGHTENED:
                self.ghost_chain += 1
                self.pacman.score += min(K.GHOST_EAT_SCORE * 2 ** (self.ghost_chain - 1), 1600)
                ghost.get_eaten()
            else:
                self.pacman.die()
                return

    def _after_death(self) -> None:
        self._death_timer = 0.0
        self.lives -= 1
        if self.lives <= 0:
            self.over = True
        else:
            self._spawn(self.pacman.score)

    def _next_level(self) -> None:
        self._clear_timer = 0.0
        self.level_index = (self.level_index + 1) % len(self.levels)
        self.grid = Grid(load_level(self.levels[self.level_index]))
        self._spawn(self.pacman.score)

    # ---- lưu / nạp ván (JSON) ----
    def to_dict(self) -> dict:
        return {
            "level_id": self.levels[self.level_index],
            "difficulty": self.difficulty,
            "lives": self.lives,
            "ghost_chain": self.ghost_chain,
            "death_timer": self._death_timer,
            "clear_timer": self._clear_timer,
            "items": self.grid.to_items(),
            "pacman": self.pacman.to_dict(),
            "ghosts": [g.to_dict() for g in self.ghosts],
        }

    @classmethod
    def from_dict(cls, d: dict, rng: random.Random | None = None) -> "Game":
        """Dựng lại ván từ dict; ném ValueError nếu dữ liệu hỏng hoặc không hợp lệ."""
        try:
            lives = int(d["lives"])
            if not 1 <= lives <= 9:
                raise ValueError("số mạng không hợp lệ")
            game = cls(d["level_id"], rng=rng, lives=lives, difficulty=d["difficulty"])
            game.ghost_chain = int(d["ghost_chain"])
            game._death_timer = float(d["death_timer"])
            game._clear_timer = float(d["clear_timer"])
            game.grid.load_items(d["items"])
            game.pacman.load_dict(d["pacman"])
            if len(d["ghosts"]) != len(game.ghosts):
                raise ValueError("số lượng ma không khớp")
            for ghost, gd in zip(game.ghosts, d["ghosts"]):
                ghost.load_dict(gd)
        except (KeyError, TypeError, AttributeError, IndexError) as exc:
            raise ValueError(f"bản lưu hỏng: {exc!r}") from exc
        return game


def load_saved_game(rng: random.Random | None = None) -> "Game | None":
    """Đọc ván đã lưu; bản lưu hỏng sẽ bị đổi tên *.bad và coi như không có."""
    data = storage.load_game_dict()
    if data is None:
        return None
    try:
        return Game.from_dict(data, rng)
    except ValueError:
        storage.quarantine_save()
        return None