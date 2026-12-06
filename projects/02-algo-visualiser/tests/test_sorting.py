"""Tests for the sorting algorithms and the steps they record."""

import math
import random

import pytest
from algo_visualiser.sorting import (
    COMPARE,
    SET,
    SORTERS,
    SWAP,
    bubble_sort,
    insertion_sort,
    merge_sort,
    quick_sort,
    replay,
)

CASES = {
    "empty": [],
    "one value": [7],
    "two in order": [1, 2],
    "two out of order": [2, 1],
    "already sorted": [1, 2, 3, 4, 5, 6],
    "reversed": [6, 5, 4, 3, 2, 1],
    "duplicates": [3, 1, 3, 2, 1, 2, 3],
    "all equal": [4, 4, 4, 4],
    "negatives": [0, -5, 12, -1, 3, -5],
    "odd length": [9, 4, 7, 1, 8],
}


def random_list(seed, size=40):
    rng = random.Random(seed)
    return [rng.randint(-50, 50) for _ in range(size)]


def inversions(values):
    """Number of pairs that are in the wrong order."""
    return sum(
        1
        for i in range(len(values))
        for j in range(i + 1, len(values))
        if values[i] > values[j]
    )


# --- every algorithm sorts correctly -----------------------------------------


@pytest.mark.parametrize("name", SORTERS)
@pytest.mark.parametrize("case", CASES)
def test_sorts_correctly(name, case):
    values = CASES[case]
    assert SORTERS[name](values).result == sorted(values)


@pytest.mark.parametrize("name", SORTERS)
@pytest.mark.parametrize("seed", range(10))
def test_sorts_random_lists(name, seed):
    values = random_list(seed)
    assert SORTERS[name](values).result == sorted(values)


@pytest.mark.parametrize("name", SORTERS)
def test_input_list_is_not_changed(name):
    values = [3, 1, 2]
    SORTERS[name](values)
    assert values == [3, 1, 2]


# --- the recorded steps ------------------------------------------------------


@pytest.mark.parametrize("name", SORTERS)
@pytest.mark.parametrize("seed", range(5))
def test_replaying_the_steps_sorts_the_list(name, seed):
    """The frontend only has the steps, so they must be enough to sort the list."""
    values = random_list(seed)
    trace = SORTERS[name](values)
    assert replay(values, trace.steps) == sorted(values)


@pytest.mark.parametrize("name", SORTERS)
def test_counters_match_the_steps(name):
    trace = SORTERS[name](random_list(seed=1))
    kinds = [step["type"] for step in trace.steps]
    assert trace.comparisons == kinds.count(COMPARE)
    assert trace.writes == 2 * kinds.count(SWAP) + kinds.count(SET)


@pytest.mark.parametrize("name", SORTERS)
def test_steps_stay_inside_the_list(name):
    values = random_list(seed=2, size=20)
    for step in SORTERS[name](values).steps:
        assert 0 <= step["i"] < len(values)
        if step["type"] != SET:
            assert 0 <= step["j"] < len(values)


def test_step_shapes():
    assert bubble_sort([2, 1]).steps == [
        {"type": "compare", "i": 1, "j": 0},
        {"type": "swap", "i": 0, "j": 1},
    ]
    assert merge_sort([2, 1]).steps == [
        {"type": "compare", "i": 0, "j": 1},
        {"type": "set", "i": 0, "value": 1},
        {"type": "set", "i": 1, "value": 2},
    ]


# --- complexity: the counts should match the Big-O in the README -------------


@pytest.mark.parametrize("n", [2, 10, 50])
def test_bubble_best_case_is_one_pass(n):
    trace = bubble_sort(list(range(n)))
    assert trace.comparisons == n - 1
    assert trace.writes == 0


@pytest.mark.parametrize("n", [2, 10, 50])
def test_bubble_worst_case_compares_every_pair(n):
    trace = bubble_sort(list(range(n, 0, -1)))
    pairs = n * (n - 1) // 2
    assert trace.comparisons == pairs
    assert trace.writes == 2 * pairs


@pytest.mark.parametrize("n", [2, 10, 50])
def test_insertion_best_case_is_linear(n):
    trace = insertion_sort(list(range(n)))
    assert trace.comparisons == n - 1
    assert trace.writes == 0


@pytest.mark.parametrize("seed", range(5))
def test_insertion_swaps_once_per_inversion(seed):
    values = random_list(seed)
    assert insertion_sort(values).writes == 2 * inversions(values)


@pytest.mark.parametrize("n", [2, 7, 16, 50, 64])
def test_merge_sort_never_exceeds_n_log_n_comparisons(n):
    for values in (list(range(n)), list(range(n, 0, -1)), random_list(seed=n, size=n)):
        assert merge_sort(values).comparisons <= n * math.ceil(math.log2(n))


@pytest.mark.parametrize("n", [2, 10, 50])
def test_quick_sort_worst_case_is_a_sorted_list(n):
    """With the last value as pivot, a sorted list gives the most uneven splits."""
    assert quick_sort(list(range(n))).comparisons == n * (n - 1) // 2


def test_quick_sort_is_much_better_on_shuffled_input():
    n = 64
    assert quick_sort(random_list(seed=3, size=n)).comparisons < n * (n - 1) // 4
