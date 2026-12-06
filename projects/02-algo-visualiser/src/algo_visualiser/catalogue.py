"""What the app knows about each algorithm: its name, a summary and its Big-O.

For the grid searches, V is the number of open cells and E the number of
links between neighbouring cells (at most 4 per cell, so E <= 4V).
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

SORTING = "sorting"
PATHFINDING = "pathfinding"


@dataclass(frozen=True)
class Algorithm:
    id: str
    name: str
    category: str
    summary: str
    best: str
    average: str
    worst: str
    space: str
    notes: tuple[str, ...]


ALGORITHMS = (
    Algorithm(
        "bubble", "Bubble sort", SORTING,
        "Repeatedly swaps neighbours that are out of order, so the largest value "
        "left bubbles to the end on every pass.",
        best="O(n)", average="O(n^2)", worst="O(n^2)", space="O(1)",
        notes=(
            "Stable",
            "Best case is an already sorted list: one pass with no swaps, then stop",
            "Worst case is a reversed list: every pair is swapped",
        ),
    ),
    Algorithm(
        "insertion", "Insertion sort", SORTING,
        "Grows a sorted section on the left and slides each new value back into its place.",
        best="O(n)", average="O(n^2)", worst="O(n^2)", space="O(1)",
        notes=(
            "Stable",
            "Fast on small or nearly sorted lists, which is why real libraries use it "
            "for short runs",
            "Each swap fixes exactly one inversion (a pair in the wrong order)",
        ),
    ),
    Algorithm(
        "merge", "Merge sort", SORTING,
        "Splits the list in half, sorts each half, then merges the two sorted halves.",
        best="O(n log n)", average="O(n log n)", worst="O(n log n)", space="O(n)",
        notes=(
            "Stable",
            "Recurrence T(n) = 2T(n/2) + O(n): log n levels, O(n) merging work on each",
            "Needs O(n) extra memory for the halves being merged",
        ),
    ),
    Algorithm(
        "quick", "Quick sort", SORTING,
        "Picks the last value as a pivot, moves smaller values to its left, "
        "then sorts each side.",
        best="O(n log n)", average="O(n log n)", worst="O(n^2)", space="O(log n)",
        notes=(
            "Not stable",
            "Worst case is an already sorted list with this pivot choice: "
            "T(n) = T(n-1) + O(n)",
            "Space is the recursion stack: O(log n) on average, O(n) in the worst case",
        ),
    ),
    Algorithm(
        "bfs", "Breadth-first search", PATHFINDING,
        "Explores in rings around the start using a queue, nearest cells first.",
        best="O(1)", average="O(V + E)", worst="O(V + E)", space="O(V)",
        notes=(
            "Finds the route with the fewest moves",
            "Ignores costs, so it walks straight through mud",
        ),
    ),
    Algorithm(
        "dfs", "Depth-first search", PATHFINDING,
        "Follows one direction as far as it can using a stack, then backs up.",
        best="O(1)", average="O(V + E)", worst="O(V + E)", space="O(V)",
        notes=(
            "Finds a route if one exists, but usually not the shortest",
            "Useful for reachability, cycle detection and topological sorting",
        ),
    ),
    Algorithm(
        "dijkstra", "Dijkstra's algorithm", PATHFINDING,
        "Always expands the cheapest cell reached so far, using a priority queue.",
        best="O(1)", average="O((V + E) log V)", worst="O((V + E) log V)", space="O(V)",
        notes=(
            "Finds the cheapest route when no cost is negative",
            "With every cost equal to 1 it explores the same rings as BFS",
        ),
    ),
    Algorithm(
        "astar", "A* search", PATHFINDING,
        "Dijkstra plus an estimate of the distance left (Manhattan distance), "
        "which pulls the search towards the goal.",
        best="O(1)", average="O((V + E) log V)", worst="O((V + E) log V)", space="O(V)",
        notes=(
            "Finds the cheapest route, because the estimate never overshoots",
            "Same worst case as Dijkstra, but usually expands far fewer cells",
        ),
    ),
)

BY_ID = {algorithm.id: algorithm for algorithm in ALGORITHMS}


def as_dicts() -> list[dict]:
    return [asdict(algorithm) for algorithm in ALGORITHMS]
