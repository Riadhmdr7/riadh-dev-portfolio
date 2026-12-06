"""Sorting algorithms that record every step, so a frontend can replay them.

Each function returns a SortTrace. Its steps are small dicts:

    {"type": "compare", "i": 2, "j": 3}    two positions were compared
    {"type": "swap", "i": 2, "j": 3}       two positions were swapped
    {"type": "set", "i": 4, "value": 7}    one position was overwritten (merge sort)

Replaying the swap and set steps on a copy of the input gives the sorted list
(see `replay`). That is exactly what the browser does to animate a run.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass

COMPARE = "compare"
SWAP = "swap"
SET = "set"


@dataclass(frozen=True)
class SortTrace:
    result: list[int]  # the sorted values
    steps: list[dict]  # everything the algorithm did, in order
    comparisons: int
    writes: int  # array writes: a swap counts as 2, a set as 1


class _Recorder:
    """Holds the list being sorted and writes down each operation on it."""

    def __init__(self, values: Sequence[int]) -> None:
        self.items = list(values)  # a copy: the caller's list is never changed
        self.steps: list[dict] = []
        self.comparisons = 0
        self.writes = 0

    def compare(self, i: int, j: int) -> None:
        self.comparisons += 1
        self.steps.append({"type": COMPARE, "i": i, "j": j})

    def less(self, i: int, j: int) -> bool:
        """Is items[i] < items[j]? Records the comparison."""
        self.compare(i, j)
        return self.items[i] < self.items[j]

    def swap(self, i: int, j: int) -> None:
        if i == j:
            return
        self.items[i], self.items[j] = self.items[j], self.items[i]
        self.writes += 2
        self.steps.append({"type": SWAP, "i": i, "j": j})

    def set(self, i: int, value: int) -> None:
        self.items[i] = value
        self.writes += 1
        self.steps.append({"type": SET, "i": i, "value": value})

    def finish(self) -> SortTrace:
        return SortTrace(self.items, self.steps, self.comparisons, self.writes)


def bubble_sort(values: Sequence[int]) -> SortTrace:
    """Repeatedly swap neighbours that are out of order.

    After each pass the largest remaining value has "bubbled" to the end.
    A pass with no swaps means the list is sorted, so we stop early:
    that is what makes the best case O(n).
    """
    rec = _Recorder(values)
    for end in range(len(rec.items) - 1, 0, -1):
        swapped = False
        for i in range(end):
            if rec.less(i + 1, i):
                rec.swap(i, i + 1)
                swapped = True
        if not swapped:
            break
    return rec.finish()


def insertion_sort(values: Sequence[int]) -> SortTrace:
    """Grow a sorted section on the left, sliding each new value back into place."""
    rec = _Recorder(values)
    for i in range(1, len(rec.items)):
        j = i
        while j > 0 and rec.less(j, j - 1):
            rec.swap(j - 1, j)
            j -= 1
    return rec.finish()


def merge_sort(values: Sequence[int]) -> SortTrace:
    """Sort each half, then merge the two sorted halves (divide and conquer)."""
    rec = _Recorder(values)
    _merge_sort(rec, 0, len(rec.items))
    return rec.finish()


def _merge_sort(rec: _Recorder, lo: int, hi: int) -> None:
    """Sort items[lo:hi]."""
    if hi - lo < 2:
        return
    mid = (lo + hi) // 2
    _merge_sort(rec, lo, mid)
    _merge_sort(rec, mid, hi)
    _merge(rec, lo, mid, hi)


def _merge(rec: _Recorder, lo: int, mid: int, hi: int) -> None:
    """Merge the sorted runs items[lo:mid] and items[mid:hi] back into items[lo:hi]."""
    left = rec.items[lo:mid]
    right = rec.items[mid:hi]
    i = j = 0
    for k in range(lo, hi):
        if i < len(left) and j < len(right):
            rec.compare(lo + i, mid + j)
            # <= takes from the left on a tie, which keeps equal values in order (stable)
            take_left = left[i] <= right[j]
        else:
            take_left = i < len(left)

        if take_left:
            rec.set(k, left[i])
            i += 1
        else:
            rec.set(k, right[j])
            j += 1


def quick_sort(values: Sequence[int]) -> SortTrace:
    """Pick a pivot, move smaller values to its left, then sort each side.

    The pivot is the last value of the range (Lomuto partition). That is the
    simplest version to follow, but an already sorted list is its worst case:
    every partition is as uneven as possible, giving O(n^2).
    """
    rec = _Recorder(values)
    _quick_sort(rec, 0, len(rec.items) - 1)
    return rec.finish()


def _quick_sort(rec: _Recorder, lo: int, hi: int) -> None:
    """Sort items[lo..hi], both ends included."""
    if lo >= hi:
        return
    pivot = hi
    boundary = lo  # everything left of the boundary is smaller than the pivot
    for j in range(lo, hi):
        if rec.less(j, pivot):
            rec.swap(boundary, j)
            boundary += 1
    rec.swap(boundary, pivot)  # the pivot is now in its final position
    _quick_sort(rec, lo, boundary - 1)
    _quick_sort(rec, boundary + 1, hi)


SORTERS: dict[str, Callable[[Sequence[int]], SortTrace]] = {
    "bubble": bubble_sort,
    "insertion": insertion_sort,
    "merge": merge_sort,
    "quick": quick_sort,
}


def replay(values: Sequence[int], steps: Sequence[dict]) -> list[int]:
    """Apply recorded steps to a copy of `values`, the way the frontend does."""
    items = list(values)
    for step in steps:
        if step["type"] == SWAP:
            i, j = step["i"], step["j"]
            items[i], items[j] = items[j], items[i]
        elif step["type"] == SET:
            items[step["i"]] = step["value"]
    return items
