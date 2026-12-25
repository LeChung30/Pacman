from collections import deque

import pytest

from game.direction import Direction
from game.grid import Grid, cells_under
from game.map_loader import available_levels, load_level
from game.pacman import Pacman

LEVELS = available_levels()


def reachable_from(grid, starts):
    seen, q = set(starts), deque(starts)
    while q:
        cur = q.popleft()
        for _, n in grid.neighbors(cur):
            if n not in seen:
                seen.add(n)
                q.append(n)
    return seen


def test_there_are_levels():
    assert len(LEVELS) >= 1


@pytest.mark.parametrize("lvl", LEVELS)
def test_level_loads_and_is_consistent(lvl):
    g = Grid(load_level(lvl))
    # mọi hướng đi được phải dẫn tới ô đi được
    for r in range(g.height):
        for c in range(g.width):
            for d, n in g.neighbors((c, r)):
                assert g.is_walkable(n), f"map {lvl}: ({c},{r}) {d.name} -> {n} là tường"
    # Pacman xuất phát trên ô đi được
    starts = cells_under(*g.level.spawns["pacman"])
    assert all(g.is_walkable(s) for s in starts)
    # mọi chấm và energizer đều ăn được
    seen = reachable_from(g, starts)
    for r in range(g.height):
        for c in range(g.width):
            if g.item((c, r)) in ".o":
                assert (c, r) in seen, f"map {lvl}: chấm ({c},{r}) không với tới được"
    for e in g.level.energizers:
        assert g.is_walkable(e)
    assert g.dots_left > 0


@pytest.mark.parametrize("lvl", LEVELS)
def test_blinky_start_and_slow_zone_are_valid(lvl):
    g = Grid(load_level(lvl))
    assert all(g.is_walkable(c) for c in cells_under(*g.level.spawns["blinky"]))
    for rect in g.level.slow_zones:
        assert rect[0] <= rect[2] and rect[1] <= rect[3]


def test_pacman_waits_for_first_key_then_moves_and_eats():
    g = Grid(load_level(LEVELS[0]))
    p = Pacman(g)
    pos0 = p.position
    for _ in range(30):
        p.update(1 / 60)
    assert p.position == pos0 and not p.is_moving          # chưa bấm phím -> đứng yên
    p.set_desired(Direction.LEFT)
    for _ in range(300):
        p.update(1 / 60)
    assert p.position != pos0 and p.score > 0
    assert g.is_walkable(p.cell)


def test_start_is_between_two_cells_and_reverse_works():
    g = Grid(load_level(LEVELS[0]))
    p = Pacman(g)
    assert p.position[0] == g.level.spawns["pacman"][0]      # ví dụ 13.5
    p.set_desired(Direction.RIGHT)                           # quay đầu ngay giữa 2 ô
    assert p.direction is Direction.RIGHT


def test_pacman_never_enters_wall_on_any_level():
    import random
    for lvl in LEVELS:
        g = Grid(load_level(lvl))
        p = Pacman(g)
        rng = random.Random(7)
        p.set_desired(Direction.LEFT)
        for i in range(2000):
            if i % 20 == 0:
                p.set_desired(rng.choice(list(Direction)))
            p.update(1 / 60)
            assert g.is_walkable(p.cell), f"map {lvl}: Pacman ở ô tường {p.cell}"


def test_tunnel_wrap():
    # map có đường hầm: hàng nào có cả cột đầu và cột cuối cho phép đi ra ngoài
    g = Grid(load_level(LEVELS[0]))
    rows = [r for r in range(g.height)
            if g.can_move((0, r), Direction.LEFT) and g.can_move((g.width - 1, r), Direction.RIGHT)]
    assert rows, "map không có đường hầm?"
    r = rows[0]
    assert g.step((0, r), Direction.LEFT) == (g.width - 1, r)


