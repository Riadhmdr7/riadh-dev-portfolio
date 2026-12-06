"""Graph search on a grid: BFS, DFS, Dijkstra and A*.

The grid is a list of rows. Each cell holds a number:

    0        a wall
    1..9     the cost of stepping onto that cell (1 = normal ground, 5 = mud)

Moves go up, right, down or left. Each search records what it did:

    {"type": "frontier", "cell": [2, 3]}   the cell was discovered and queued
    {"type": "visit", "cell": [2, 3]}      the cell was taken off the queue and expanded
"""

from __future__ import annotations

import heapq
from collections import deque
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass

Cell = tuple[int, int]  # (row, column)
Grid = Sequence[Sequence[int]]

WALL = 0
FRONTIER = "frontier"
VISIT = "visit"

_MOVES = ((-1, 0), (0, 1), (1, 0), (0, -1))  # up, right, down, left


@dataclass(frozen=True)
class PathResult:
    found: bool
    path: list[Cell]  # start to goal, both included; empty if there is no route
    cost: int  # sum of the costs of the cells stepped onto (the start is free)
    steps: list[dict]
    visited: int  # how many cells were expanded


def bfs(grid: Grid, start: Cell, goal: Cell) -> PathResult:
    """Breadth-first search: explore in rings, nearest cells first.

    Uses a queue (first in, first out). Finds the route with the fewest moves,
    but ignores costs, so it will happily walk straight through mud.
    """
    _check(grid, start, goal)
    steps: list[dict] = []
    parent: dict[Cell, Cell | None] = {start: None}
    queue = deque([start])
    visited = 0

    while queue:
        cell = queue.popleft()
        visited += 1
        steps.append(_step(VISIT, cell))
        if cell == goal:
            break
        for nxt in _neighbours(grid, cell):
            if nxt not in parent:
                parent[nxt] = cell
                queue.append(nxt)
                steps.append(_step(FRONTIER, nxt))

    return _result(grid, parent, goal, steps, visited)


def dfs(grid: Grid, start: Cell, goal: Cell) -> PathResult:
    """Depth-first search: follow one direction as far as possible, then back up.

    Uses a stack (last in, first out). It finds *a* route if one exists,
    usually a long and winding one, with no guarantee it is the shortest.
    """
    _check(grid, start, goal)
    steps: list[dict] = []
    parent: dict[Cell, Cell | None] = {start: None}
    done: set[Cell] = set()
    stack = [start]

    while stack:
        cell = stack.pop()
        if cell in done:
            continue  # it was pushed more than once; only expand it the first time
        done.add(cell)
        steps.append(_step(VISIT, cell))
        if cell == goal:
            break
        # Reversed so that "up" ends on top of the stack and is tried first.
        for nxt in reversed(list(_neighbours(grid, cell))):
            if nxt not in done:
                parent[nxt] = cell
                stack.append(nxt)
                steps.append(_step(FRONTIER, nxt))

    return _result(grid, parent, goal, steps, len(done))


def dijkstra(grid: Grid, start: Cell, goal: Cell) -> PathResult:
    """Dijkstra's algorithm: always expand the cheapest cell reached so far.

    Uses a priority queue ordered by the cost from the start. Because no cost
    is negative, the first time a cell is expanded its cost is final, so the
    route found is the cheapest one.
    """
    return _best_first(grid, start, goal, heuristic=lambda cell: 0)


def a_star(grid: Grid, start: Cell, goal: Cell) -> PathResult:
    """A*: Dijkstra plus an estimate of the distance still to go.

    The priority is (cost so far) + (Manhattan distance to the goal). Every
    move costs at least 1, so the estimate never overshoots; that keeps the
    route optimal while the search is pulled towards the goal and expands
    fewer cells than Dijkstra.
    """
    return _best_first(grid, start, goal, heuristic=lambda cell: manhattan(cell, goal))


def manhattan(a: Cell, b: Cell) -> int:
    """Distance between two cells when only up/down/left/right moves are allowed."""
    return abs(a[0] - b[0]) + abs(a[1] - b[1])


def _best_first(
    grid: Grid, start: Cell, goal: Cell, heuristic: Callable[[Cell], int]
) -> PathResult:
    """Shared loop for Dijkstra (heuristic = 0) and A* (heuristic = Manhattan)."""
    _check(grid, start, goal)
    steps: list[dict] = []
    parent: dict[Cell, Cell | None] = {start: None}
    cost: dict[Cell, int] = {start: 0}
    done: set[Cell] = set()
    pushed = 0  # tie-breaker: among equal priorities, the cell queued first comes out first
    heap = [(heuristic(start), pushed, start)]

    while heap:
        _, _, cell = heapq.heappop(heap)
        if cell in done:
            continue  # an out-of-date entry: a cheaper route to this cell was found later
        done.add(cell)
        steps.append(_step(VISIT, cell))
        if cell == goal:
            break
        for nxt in _neighbours(grid, cell):
            new_cost = cost[cell] + grid[nxt[0]][nxt[1]]
            if nxt not in cost or new_cost < cost[nxt]:
                cost[nxt] = new_cost
                parent[nxt] = cell
                pushed += 1
                heapq.heappush(heap, (new_cost + heuristic(nxt), pushed, nxt))
                steps.append(_step(FRONTIER, nxt))

    return _result(grid, parent, goal, steps, len(done))


SEARCHES: dict[str, Callable[[Grid, Cell, Cell], PathResult]] = {
    "bfs": bfs,
    "dfs": dfs,
    "dijkstra": dijkstra,
    "astar": a_star,
}


def path_cost(grid: Grid, path: Sequence[Cell]) -> int:
    """Cost of walking a path: every cell stepped onto, not counting the start."""
    return sum(grid[row][col] for row, col in path[1:])


def _neighbours(grid: Grid, cell: Cell) -> Iterator[Cell]:
    """The cells next to `cell` that are inside the grid and not walls."""
    row, col = cell
    for d_row, d_col in _MOVES:
        r, c = row + d_row, col + d_col
        if 0 <= r < len(grid) and 0 <= c < len(grid[0]) and grid[r][c] != WALL:
            yield (r, c)


def _step(kind: str, cell: Cell) -> dict:
    return {"type": kind, "cell": [cell[0], cell[1]]}


def _result(
    grid: Grid,
    parent: dict[Cell, Cell | None],
    goal: Cell,
    steps: list[dict],
    visited: int,
) -> PathResult:
    """Walk the parent links back from the goal to rebuild the route."""
    if goal not in parent:
        return PathResult(False, [], 0, steps, visited)
    path = []
    cell: Cell | None = goal
    while cell is not None:
        path.append(cell)
        cell = parent[cell]
    path.reverse()
    return PathResult(True, path, path_cost(grid, path), steps, visited)


def _check(grid: Grid, start: Cell, goal: Cell) -> None:
    """Raise ValueError with a clear message if the input cannot be searched."""
    if not grid or not grid[0]:
        raise ValueError("the grid is empty")
    width = len(grid[0])
    if any(len(row) != width for row in grid):
        raise ValueError("every row of the grid must have the same length")
    if any(value < 0 for row in grid for value in row):
        raise ValueError("cell costs cannot be negative")
    for name, (row, col) in (("start", start), ("goal", goal)):
        if not (0 <= row < len(grid) and 0 <= col < width):
            raise ValueError(f"the {name} ({row}, {col}) is outside the grid")
        if grid[row][col] == WALL:
            raise ValueError(f"the {name} ({row}, {col}) is on a wall")
