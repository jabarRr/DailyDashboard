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
    # Yours to write. tests/test_merge_intervals.py describes what it must do.
    raise NotImplementedError("merge_intervals is waiting for you")
