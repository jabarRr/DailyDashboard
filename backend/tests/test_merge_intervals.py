from app.engine.intervals import merge_intervals
from tests.helpers import span


def test_nothing_to_merge() -> None:
    assert merge_intervals([]) == []


def test_separate_intervals_stay_separate() -> None:
    spans = [span("10:00", "12:00"), span("13:00", "14:00")]
    assert merge_intervals(spans) == spans


def test_overlapping_intervals_combine() -> None:
    spans = [span("10:00", "12:00"), span("11:00", "13:00")]
    assert merge_intervals(spans) == [span("10:00", "13:00")]


def test_touching_intervals_combine() -> None:
    spans = [span("10:00", "12:00"), span("12:00", "13:00")]
    assert merge_intervals(spans) == [span("10:00", "13:00")]


def test_interval_inside_another_disappears() -> None:
    spans = [span("10:00", "16:00"), span("11:00", "12:00")]
    assert merge_intervals(spans) == [span("10:00", "16:00")]


def test_input_can_be_in_any_order_and_is_not_changed() -> None:
    spans = [span("15:00", "16:00"), span("11:00", "13:00"), span("10:00", "12:00")]
    before = list(spans)
    assert merge_intervals(spans) == [span("10:00", "13:00"), span("15:00", "16:00")]
    assert spans == before


def test_one_long_interval_can_absorb_several() -> None:
    spans = [
        span("10:00", "15:00"),
        span("10:30", "11:00"),
        span("12:00", "13:00"),
        span("14:00", "17:00"),
    ]
    assert merge_intervals(spans) == [span("10:00", "17:00")]
