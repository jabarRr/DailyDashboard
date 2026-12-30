from datetime import date
from pathlib import Path

import pytest

from app.uni_calendar import FeedError, UniClass, classify_change, parse_feed
from tests.helpers import at

SAMPLE = (Path(__file__).parent / "sample_timetable.ics").read_bytes()
FIRST, LAST = date(2027, 3, 1), date(2027, 6, 1)


def parse(content: bytes = SAMPLE) -> list[UniClass]:
    return parse_feed(content, FIRST, LAST)


def named(title: str) -> list[UniClass]:
    return [c for c in parse() if c.title == title]


def test_repeating_class_keeps_london_time_and_drops_cancelled_dates() -> None:
    lectures = named("Machine Learning")
    # 22 March is before the clocks change. 29 March is moved, 5 April is cancelled.
    assert [c.starts_at for c in lectures] == [
        at("10:00", date(2027, 3, 22)),
        at("14:00", date(2027, 3, 30)),
        at("10:00", date(2027, 4, 12)),
    ]


def test_moved_class_keeps_its_identity() -> None:
    before = parse(SAMPLE.replace(b"20270330T140000", b"20270330T130000"))
    assert {c.key for c in before} == {c.key for c in parse()}


def test_times_without_a_zone_are_london() -> None:
    assert named("Seminar")[0].starts_at == at("10:00", date(2027, 4, 20))


def test_utc_times() -> None:
    assert named("Lab")[0].starts_at == at("10:00", date(2027, 4, 21))


def test_all_day_and_cancelled_entries_are_left_out() -> None:
    assert named("Reading week") == [] and named("Called off") == []


def test_online_classes_are_spotted() -> None:
    assert named("Seminar")[0].online
    assert not named("Lab")[0].online


@pytest.mark.parametrize("content", [b"", b"<html>Please sign in</html>", SAMPLE[:400]])
def test_anything_but_a_whole_calendar_is_refused(content: bytes) -> None:
    with pytest.raises(FeedError):
        parse(content)


def test_classify_change() -> None:
    lab, seminar = named("Lab")[0], named("Seminar")[0]
    assert classify_change(None, lab) == "new"
    assert classify_change(lab, lab) == "same"
    assert classify_change(seminar, lab) == "changed"
