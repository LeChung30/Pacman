"""Chiến lược chọn hướng cho ma. Ghost chỉ gọi strategy.choose() ở mỗi ngã rẽ,
nên sau này thêm Minimax/MCTS chỉ cần viết thêm một lớp mới."""
from __future__ import annotations

import random
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

from ai.pathfinding import bfs_distances

if TYPE_CHECKING:
    from game.direction import Direction
    from game.ghost import Ghost
    from game.grid import Grid
    from game.pacman import Pacman

INF = 10**9


class GhostStrategy(ABC):
    @abstractmethod
    def choose(self, ghost: "Ghost", pacman: "Pacman", grid: "Grid", options: list["Direction"]) -> "Direction":
        """options: các hướng hợp lệ (đã loại hướng quay đầu nếu còn lối khác). Phải trả về 1 phần tử trong options."""


class RandomStrategy(GhostStrategy):
    def __init__(self, rng: random.Random | None = None):
        self.rng = rng or random.Random()

    def choose(self, ghost, pacman, grid, options):
        return self.rng.choice(options)


class ShortestPathStrategy(GhostStrategy):
    """Đi theo đường BFS ngắn nhất tới Pacman. random_chance = xác suất đi bừa ở mỗi ngã rẽ (độ khó)."""

    def __init__(self, random_chance: float = 0.0, rng: random.Random | None = None):
        self.random_chance = random_chance
        self.rng = rng or random.Random()

    def choose(self, ghost, pacman, grid, options):
        if len(options) == 1:
            return options[0]
        if self.rng.random() < self.random_chance:
            return self.rng.choice(options)
        dist = bfs_distances(grid, pacman.nearest_cell)
        return min(options, key=lambda d: dist.get(grid.step(ghost.cell, d), INF))
