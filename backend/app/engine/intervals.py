"""Interval arithmetic that the free time calculation is built on."""

from collections.abc import Iterable

from app.engine.models import Interval


def merge_intervals(intervals: Iterable[Interval]) -> list[Interval]:
    """Combine overlapping or touching intervals, sorted by start.

    10:00-12:00 and 11:00-13:00 become 10:00-13:00.
    10:00-12:00 and 12:00-13:00 become 10:00-13:00.
    10:00-12:00 and 13:00-14:00 stay separate.

    The input can be in any order and must not be changed.
    """
    merged: list[Interval] = []
    for current in sorted(intervals):
        if merged and current.start <= merged[-1].end:
            last = merged[-1]
            # max() matters when `current` sits entirely inside `last`.
            merged[-1] = Interval(last.start, max(last.end, current.end))
        else:
            merged.append(current)
    return merged
