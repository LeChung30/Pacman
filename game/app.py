import random
from math import hypot

import pygame

from ai.strategy import ShortestPathStrategy
from . import constants as K
from .direction import Direction
from .ghost import Ghost, GhostState
from .grid import Grid
from .map_loader import load_level
from .pacman import Pacman
from .render import Renderer, screen_size

KEYS = {
    pygame.K_UP: Direction.UP, pygame.K_w: Direction.UP,
    pygame.K_DOWN: Direction.DOWN, pygame.K_s: Direction.DOWN,
    pygame.K_LEFT: Direction.LEFT, pygame.K_a: Direction.LEFT,
    pygame.K_RIGHT: Direction.RIGHT, pygame.K_d: Direction.RIGHT,
}


class Game:
    """State + logic. Không chứa code vẽ."""

    def __init__(self, level_id: int | str = 0, rng: random.Random | None = None):
        self.level_id = level_id
        self.grid = Grid(load_level(level_id))
        self.pacman = Pacman(self.grid)
        rng = rng or random.Random()
        self.ghosts = [
            Ghost(self.grid, name, self.pacman, ShortestPathStrategy(random_chance, rng), delay)
            for name, (delay, random_chance) in K.GHOSTS.items()
        ]

    @property
    def cleared(self) -> bool:
        return self.grid.dots_left == 0

    def handle_key(self, key: int) -> None:
        if key in KEYS and not self.pacman.dead:
            self.pacman.set_desired(KEYS[key])

    def update(self, dt: float) -> None:
        if self.cleared or self.pacman.dead:
            return
        self.pacman.update(dt)
        if not self.pacman.started:              # mọi thứ đứng yên cho tới khi bấm phím đầu tiên
            return
        for ghost in self.ghosts:
            ghost.update(dt)
        self._check_collisions()

    def _check_collisions(self) -> None:
        px, py = self.pacman.position
        for ghost in self.ghosts:
            if ghost.state is not GhostState.ACTIVE:
                continue
            gx, gy = ghost.position
            dx = abs(px - gx)
            dx = min(dx, self.grid.width - dx)   # có tính đường hầm
            if hypot(dx, py - gy) < K.COLLISION_DIST:
                self.pacman.die()
                return


def run(level_id: int | str = 0) -> None:
    pygame.init()
    game = Game(level_id)
    screen = pygame.display.set_mode(screen_size(game.grid), pygame.SCALED)
    pygame.display.set_caption("Pacman Py")
    renderer = Renderer(game.grid.level)
    clock = pygame.time.Clock()

    running = True
    while running:
        dt = min(clock.tick(K.FPS) / 1000.0, 0.05)
        for event in pygame.event.get():
            if event.type == pygame.QUIT or (event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE):
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r and (game.pacman.dead or game.cleared):
                    game = Game(level_id)
                    renderer.reset()
                else:
                    game.handle_key(event.key)
        game.update(dt)
        renderer.update(dt, game)
        renderer.draw(screen, game)
        pygame.display.flip()
    pygame.quit()
