"""Tests for BFS, DFS, Dijkstra and A* on a grid."""

import random

import pytest
from algo_visualiser.pathfinding import (
    FRONTIER,
    SEARCHES,
    VISIT,
    a_star,
    bfs,
    dfs,
    dijkstra,
    manhattan,
    path_cost,
)

OPTIMAL = ["dijkstra", "astar"]  # the searches that promise the cheapest route


def parse(picture):
    """Build a grid from a drawing: '#' wall, '.' ground, '~' mud (cost 5), S start, G goal."""
    costs = {"#": 0, ".": 1, "~": 5, "S": 1, "G": 1}
    grid, start, goal = [], None, None
    for r, line in enumerate(picture.split()):
        grid.append([costs[char] for char in line])
        if "S" in line:
            start = (r, line.index("S"))
        if "G" in line:
            goal = (r, line.index("G"))
    return grid, start, goal


def random_grid(seed, rows=12, cols=16):
    """A grid with scattered walls and mud. The corners are kept open for start and goal."""
    rng = random.Random(seed)
    grid = [[rng.choice([0, 1, 1, 1, 1, 5]) for _ in range(cols)] for _ in range(rows)]
    grid[0][0] = grid[rows - 1][cols - 1] = 1
    return grid, (0, 0), (rows - 1, cols - 1)


def assert_valid_path(grid, start, goal, path):
    assert path[0] == start
    assert path[-1] == goal
    assert len(set(path)) == len(path), "the path visits a cell twice"
    for cell in path:
        assert grid[cell[0]][cell[1]] != 0, f"the path goes through a wall at {cell}"
    for a, b in zip(path, path[1:], strict=False):
        assert manhattan(a, b) == 1, f"{a} and {b} are not neighbours"


OPEN = """
    S....
    .....
    ....G
"""

WALL_WITH_GAP = """
    S.#..
    ..#..
    ..#.G
    .....
"""

BLOCKED = """
    S.#..
    ..#.G
    ..#..
"""

# The direct route crosses mud (cost 5 + 5 + 1 = 11); the detour underneath costs 5.
MUD = """
    S~~G
    ....
"""


# --- every search finds a real route -----------------------------------------


@pytest.mark.parametrize("name", SEARCHES)
@pytest.mark.parametrize("picture", [OPEN, WALL_WITH_GAP, MUD])
def test_finds_a_valid_path(name, picture):
    grid, start, goal = parse(picture)
    result = SEARCHES[name](grid, start, goal)
    assert result.found
    assert_valid_path(grid, start, goal, result.path)
    assert result.cost == path_cost(grid, result.path)


@pytest.mark.parametrize("name", SEARCHES)
def test_reports_when_there_is_no_route(name):
    grid, start, goal = parse(BLOCKED)
    result = SEARCHES[name](grid, start, goal)
    assert not result.found
    assert result.path == []
    assert result.cost == 0
    assert result.visited == 6  # every cell on the start's side of the wall


@pytest.mark.parametrize("name", SEARCHES)
def test_start_equal_to_goal(name):
    grid, start, _ = parse(OPEN)
    result = SEARCHES[name](grid, start, start)
    assert result.found
    assert result.path == [start]
    assert result.cost == 0
    assert result.visited == 1


@pytest.mark.parametrize("name", SEARCHES)
@pytest.mark.parametrize("seed", range(20))
def test_random_grids(name, seed):
    grid, start, goal = random_grid(seed)
    result = SEARCHES[name](grid, start, goal)
    assert result.found == bfs(grid, start, goal).found  # all four agree on reachability
    if result.found:
        assert_valid_path(grid, start, goal, result.path)


# --- what each search promises -----------------------------------------------


@pytest.mark.parametrize("name", ["bfs", *OPTIMAL])
def test_shortest_route_on_open_ground(name):
    grid, start, goal = parse(OPEN)
    result = SEARCHES[name](grid, start, goal)
    assert len(result.path) - 1 == manhattan(start, goal) == 6
    assert result.cost == 6


def test_shortest_route_around_a_wall():
    grid, start, goal = parse(WALL_WITH_GAP)
    assert len(bfs(grid, start, goal).path) - 1 == 8


def test_bfs_walks_through_mud_but_dijkstra_and_a_star_go_around():
    grid, start, goal = parse(MUD)
    assert bfs(grid, start, goal).cost == 11  # fewest moves (3), but expensive
    assert len(bfs(grid, start, goal).path) - 1 == 3
    for search in (dijkstra, a_star):
        result = search(grid, start, goal)
        assert result.cost == 5
        assert len(result.path) - 1 == 5  # more moves, lower cost


@pytest.mark.parametrize("seed", range(30))
def test_dijkstra_and_a_star_agree_and_nothing_beats_them(seed):
    grid, start, goal = random_grid(seed)
    best = dijkstra(grid, start, goal)
    if not best.found:
        return
    assert a_star(grid, start, goal).cost == best.cost
    assert bfs(grid, start, goal).cost >= best.cost
    assert dfs(grid, start, goal).cost >= best.cost


@pytest.mark.parametrize("seed", range(30))
def test_bfs_uses_the_fewest_moves(seed):
    grid, start, goal = random_grid(seed)
    fewest = bfs(grid, start, goal)
    for name in SEARCHES:
        result = SEARCHES[name](grid, start, goal)
        if result.found:
            assert len(result.path) >= len(fewest.path)


@pytest.mark.parametrize("seed", range(30))
def test_a_star_never_expands_more_cells_than_dijkstra(seed):
    grid, start, goal = random_grid(seed)
    assert a_star(grid, start, goal).visited <= dijkstra(grid, start, goal).visited


def test_a_star_heads_straight_for_the_goal_on_open_ground():
    grid = [[1] * 20 for _ in range(20)]
    start, goal = (10, 2), (10, 17)
    assert a_star(grid, start, goal).visited == manhattan(start, goal) + 1
    assert dijkstra(grid, start, goal).visited > 200


# --- the recorded steps ------------------------------------------------------


@pytest.mark.parametrize("name", SEARCHES)
def test_steps_describe_the_search(name):
    grid, start, goal = random_grid(seed=4)
    result = SEARCHES[name](grid, start, goal)
    visits = [tuple(step["cell"]) for step in result.steps if step["type"] == VISIT]

    assert {step["type"] for step in result.steps} <= {VISIT, FRONTIER}
    assert visits[0] == start
    assert len(visits) == len(set(visits)) == result.visited  # no cell is expanded twice
    if result.found:
        assert visits[-1] == goal  # the search stops as soon as it reaches the goal
        assert set(result.path) <= set(visits) | {goal}

    # A cell is always discovered (frontier) before it is expanded (visit).
    seen = {start}
    for step in result.steps:
        cell = tuple(step["cell"])
        if step["type"] == FRONTIER:
            seen.add(cell)
        else:
            assert cell in seen


# --- bad input ---------------------------------------------------------------


@pytest.mark.parametrize("name", SEARCHES)
@pytest.mark.parametrize(
    ("grid", "start", "goal", "message"),
    [
        ([], (0, 0), (0, 0), "empty"),
        ([[]], (0, 0), (0, 0), "empty"),
        ([[1, 1], [1]], (0, 0), (0, 1), "same length"),
        ([[1, -1]], (0, 0), (0, 1), "negative"),
        ([[1, 1]], (0, 2), (0, 1), "start (0, 2) is outside"),
        ([[1, 1]], (0, 0), (-1, 0), "goal (-1, 0) is outside"),
        ([[0, 1]], (0, 0), (0, 1), "start (0, 0) is on a wall"),
        ([[1, 0]], (0, 0), (0, 1), "goal (0, 1) is on a wall"),
    ],
)
def test_bad_input_is_rejected_with_a_reason(name, grid, start, goal, message):
    with pytest.raises(ValueError, match=message.replace("(", r"\(").replace(")", r"\)")):
        SEARCHES[name](grid, start, goal)
