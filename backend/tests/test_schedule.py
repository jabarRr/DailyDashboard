from datetime import UTC, date, datetime, time

import pytest

from app.schedule import repeat_dates, resolve_shift_end, to_moments

DAY = date(2027, 1, 13)  # a Wednesday


@pytest.mark.parametrize(
    ("start", "end", "expected"),
    [
        (time(16), time(22), date(2027, 1, 13)),
        (time(18), time(2), date(2027, 1, 14)),
        (time(18), time(0), date(2027, 1, 14)),
        (time(0), time(8), date(2027, 1, 13)),
        (time(23, 30), time(23, 15), date(2027, 1, 14)),
    ],
)
def test_resolve_shift_end(start: time, end: time, expected: date) -> None:
    assert resolve_shift_end(DAY, start, end) == expected


def test_resolve_shift_end_on_the_last_day_of_the_year() -> None:
    assert resolve_shift_end(date(2026, 12, 31), time(20), time(1)) == date(2027, 1, 1)


def test_overnight_shift_when_the_clocks_go_back() -> None:
    start, end = to_moments(date(2027, 10, 30), time(22), time(6))
    assert (start, end) == (
        datetime(2027, 10, 30, 21, tzinfo=UTC),
        datetime(2027, 10, 31, 6, tzinfo=UTC),
    )


def test_repeat_dates_respects_range_and_skips() -> None:
    wednesdays_and_fridays = repeat_dates(
        {2, 4},
        starts_on=DAY,
        ends_on=date(2027, 1, 27),
        skipped={date(2027, 1, 20)},
        first=date(2027, 1, 1),
        last=date(2027, 2, 28),
    )
    assert [day.day for day in wednesdays_and_fridays] == [13, 15, 22, 27]


def test_repeat_dates_outside_the_range() -> None:
    assert repeat_dates({2}, DAY, None, set(), date(2026, 1, 1), date(2026, 2, 1)) == []
