import random

import pygame
import pytest

from ai.pathfinding import bfs_distances, shortest_path
from ai.strategy import ShortestPathStrategy
from game import constants as K
from game.app import Game
from game.direction import Direction
from game.ghost import GhostState
from game.grid import Grid, cells_under
from game.map_loader import available_levels, load_level
from game.render import Renderer, screen_size

LEVELS = available_levels()


@pytest.mark.parametrize("lvl", LEVELS)
def test_graph_is_symmetric(lvl):
    """Nếu đi được a -> b thì cũng đi ngược được b -> a (BFS từ Pacman mới đúng cho ma)."""
    g = Grid(load_level(lvl))
    for r in range(g.height):
        for c in range(g.width):
            for d, n in g.neighbors((c, r)):
                assert g.can_move(n, d.opposite()), f"map {lvl}: {(c, r)}->{n} không đi ngược được"


def test_shortest_path_matches_bfs():
    g = Grid(load_level(LEVELS[0]))
    start = cells_under(*g.level.spawns["pacman"])[0]
    dist = bfs_distances(g, start)
    rng = random.Random(1)
    for goal in rng.sample(sorted(dist), 20):
        path = shortest_path(g, start, goal)
        assert path[0] == start and path[-1] == goal and len(path) - 1 == dist[goal]
        for a, b in zip(path, path[1:]):
            assert any(n == b for _, n in g.neighbors(a))


def test_ghosts_leave_house_in_order_and_stay_on_map():
    game = Game(0, rng=random.Random(3))
    game.pacman.started = True                      # cho ma chạy, Pacman đứng một chỗ
    game.pacman.direction = game.pacman.target = None
    seen_active_at = {}
    for i in range(60 * 30):
        for g in game.ghosts:
            g.update(1 / 60)
            if g.state is GhostState.ACTIVE:
                seen_active_at.setdefault(g.name, i / 60)
                assert game.grid.is_walkable(g.cell), f"{g.name} vào tường {g.cell}"
    assert set(seen_active_at) == {"blinky", "pinky", "inky", "clyde"}
    t = seen_active_at
    assert t["blinky"] < t["pinky"] < t["inky"] < t["clyde"]


@pytest.mark.parametrize("lvl", LEVELS)
def test_blinky_catches_a_still_pacman(lvl):
    game = Game(lvl, rng=random.Random(5))
    game.pacman.started = True
    game.pacman.direction = game.pacman.target = None   # Pacman đứng yên tại ô xuất phát
    game.pacman.place(float(game.pacman.cell[0]), float(game.pacman.cell[1]))
    blinky = game.ghosts[0]
    blinky.strategy = ShortestPathStrategy(0.0)
    best = 99.0
    for _ in range(60 * 60):
        blinky.update(1 / 60)
        px, py = game.pacman.position
        gx, gy = blinky.position
        best = min(best, abs(px - gx) + abs(py - gy))
        if best < K.COLLISION_DIST:
            break
    assert best < K.COLLISION_DIST, f"map {lvl}: Blinky không bắt được Pacman (gần nhất {best:.2f})"


def test_collision_kills_pacman_and_freezes_game():
    game = Game(0, rng=random.Random(1))
    game.pacman.started = True
    blinky = game.ghosts[0]
    blinky.place(*game.grid.level.spawns["pacman"], Direction.LEFT)
    game.update(1 / 60)
    assert game.pacman.dead
    cell, score = game.pacman.cell, game.pacman.score
    game.handle_key(pygame.K_LEFT)
    game.update(1.0)
    assert game.pacman.cell == cell and game.pacman.score == score


def test_nothing_moves_before_first_key():
    game = Game(0)
    pos = [g.position for g in game.ghosts]
    for _ in range(300):
        game.update(1 / 60)
    assert [g.position for g in game.ghosts] == pos


def test_full_game_headless_render():
    pygame.init()
    game = Game(0, rng=random.Random(2))
    screen = pygame.display.set_mode(screen_size(game.grid))
    rd = Renderer(game.grid.level)
    game.handle_key(pygame.K_LEFT)
    for i in range(60 * 40):
        if i % 45 == 0:
            game.handle_key(random.Random(i).choice([pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT]))
        game.update(1 / 60)
        rd.update(1 / 60, game)
        rd.draw(screen, game)
        if game.pacman.dead and rd.dead_anim.finished:
            break
