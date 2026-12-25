"""Tìm đường trên lưới. Chỉ phụ thuộc giao diện Grid (neighbors) nên dùng được cho cả bản sao dùng mô phỏng."""
from __future__ import annotations

from collections import deque

from game.grid import Cell, Grid


def bfs_distances(grid: Grid, start: Cell) -> dict[Cell, int]:
    """Khoảng cách (số bước) từ start tới mọi ô với tới được. Một lần BFS dùng chung cho mọi con ma."""
    dist = {start: 0}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        for _, nxt in grid.neighbors(cur):
            if nxt not in dist:
                dist[nxt] = dist[cur] + 1
                queue.append(nxt)
    return dist


def shortest_path(grid: Grid, start: Cell, goal: Cell) -> list[Cell] | None:
    """Đường ngắn nhất start -> goal (gồm cả hai đầu), hoặc None nếu không có."""
    if start == goal:
        return [start]
    parent: dict[Cell, Cell] = {start: start}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        for _, nxt in grid.neighbors(cur):
            if nxt in parent:
                continue
            parent[nxt] = cur
            if nxt == goal:
                path = [goal]
                while path[-1] != start:
                    path.append(parent[path[-1]])
                return path[::-1]
            queue.append(nxt)
    return None
