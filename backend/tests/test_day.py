from datetime import UTC, date, datetime, time, timedelta

import pytest

from app.engine.clock import bedtime_to_utc
from app.engine.day import calculate_day, free_time_from, sleep_shortfall
from app.engine.models import (
    DayInput,
    DayResult,
    Event,
    EventKind,
    FreeTime,
    Interval,
    SegmentKind,
    Settings,
    Warning,
)
from tests.helpers import DAY, at, event, hm, shown, span

UNI, WORK, ACTIVITY = EventKind.UNI, EventKind.WORK, EventKind.ACTIVITY
SETTINGS = Settings()


def run(
    *events: Event,
    settings: Settings = SETTINGS,
    wake: str | None = None,
    bed: str | None = None,
    day: date = DAY,
) -> DayResult:
    return calculate_day(
        DayInput(
            day,
            events,
            actual_wake=at(wake, day) if wake else None,
            bedtime=at(bed, day) if bed else None,
        ),
        settings,
    )


def free(result: DayResult) -> FreeTime:
    assert result.free is not None
    return result.free


# The three days worked through in the plan


def test_uni_day() -> None:
    result = run(event(UNI, "10:00", "12:00"), event(UNI, "14:00", "16:00"))
    assert result.wake == at("7:00")
    assert result.wake_is_estimate
    assert shown(free(result).blocks) == ["12:00-14:00 campus", "18:00-00:00 home"]
    assert free(result).total == hm(8)
    assert free(result).realistic == hm(5, 36)


def test_work_day() -> None:
    result = run(event(WORK, "16:00", "22:00"))
    assert result.wake == at("10:00")
    assert shown(free(result).blocks) == ["11:00-14:45 home", "23:15-00:00 home"]
    assert free(result).total == hm(4, 30)
    assert free(result).realistic == hm(3, 9)


def test_free_day() -> None:
    result = run(wake="11:30")
    assert not result.wake_is_estimate
    assert shown(free(result).blocks) == ["12:30-00:00 home"]
    assert free(result).total == hm(11, 30)
    assert free(result).realistic == hm(8, 3)


# Wake and bedtime


def test_empty_day_uses_editable_defaults() -> None:
    result = run(settings=Settings(default_wake=time(9), default_bedtime=time(23)))
    assert (result.wake, result.bedtime) == (at("9:00"), at("23:00"))
    assert result.wake_is_estimate and result.bedtime_is_estimate


def test_early_online_class_moves_the_wake_estimate() -> None:
    assert run(event(UNI, "9:00", "10:00", online=True)).wake == at("8:00")


def test_late_shift_moves_the_bedtime_estimate() -> None:
    result = run(event(WORK, "16:00", "23:30"))
    assert result.bedtime == at("25:15")
    assert result.bedtime_is_estimate
    assert result.segments[-1].kind == SegmentKind.WIND_DOWN
    assert result.segments[-1].span == span("24:45", "25:15")
    assert shown(free(result).blocks) == ["11:00-14:45 home"]


def test_bedtime_set_by_hand_wins() -> None:
    result = run(event(WORK, "16:00", "23:30"), bed="24:00")
    assert result.bedtime == at("24:00")
    assert not result.bedtime_is_estimate
    assert Warning.PAST_BEDTIME in result.warnings


def test_bedtime_past_midnight_adds_free_time() -> None:
    assert shown(free(run(wake="11:30", bed="26:00")).blocks) == ["12:30-02:00 home"]


def test_default_bedtime_before_noon_is_the_following_night() -> None:
    assert bedtime_to_utc(DAY, time(0)) == at("24:00")
    assert bedtime_to_utc(DAY, time(1, 30)) == at("25:30")
    assert bedtime_to_utc(DAY, time(23)) == at("23:00")


def test_waking_too_late_to_get_ready_warns() -> None:
    result = run(event(UNI, "10:00", "12:00"), wake="8:00")
    assert Warning.WOKE_TOO_LATE in result.warnings
    assert shown(free(result).blocks) == ["14:00-00:00 home"]


def test_sleep_shortfall() -> None:
    assert sleep_shortfall(at("24:00"), at("31:00"), SETTINGS) == hm(1)
    assert sleep_shortfall(at("24:00"), at("32:00"), SETTINGS) is None


# Travel and outings


def test_online_class_needs_no_travel() -> None:
    result = run(event(UNI, "14:00", "15:00", online=True))
    assert {s.kind for s in result.segments} == {SegmentKind.GETTING_READY, SegmentKind.EVENT}
    assert shown(free(result).blocks) == ["11:00-14:00 home", "15:00-00:00 home"]


def test_long_gap_stays_on_campus_by_default() -> None:
    result = run(event(UNI, "9:00", "10:00"), event(UNI, "17:00", "18:00"))
    assert shown(free(result).blocks)[0] == "10:00-17:00 campus"


def test_long_gap_goes_home_when_it_leaves_enough_time() -> None:
    classes = event(UNI, "9:00", "10:00"), event(UNI, "17:00", "18:00")
    # 7h gap, minus 3h30 travel and 30 min of buffers, leaves 3h at home.
    result = run(*classes, settings=Settings(min_time_at_home=hm(3)))
    assert shown(free(result).blocks)[0] == "12:00-15:00 home"
    result = run(*classes, settings=Settings(min_time_at_home=hm(3, 1)))
    assert shown(free(result).blocks)[0] == "10:00-17:00 campus"


def test_gap_in_a_split_shift_is_at_work() -> None:
    result = run(event(WORK, "12:00", "14:00"), event(WORK, "17:00", "20:00"))
    assert "14:00-17:00 work" in shown(free(result).blocks)


def test_activity_with_its_own_travel() -> None:
    result = run(event(ACTIVITY, "14:00", "15:00", travel=20))
    assert shown(free(result).blocks) == ["11:00-13:25 home", "15:35-00:00 home"]


def test_activity_at_home_has_no_travel_or_buffer() -> None:
    result = run(event(ACTIVITY, "14:00", "15:00"))
    assert shown(free(result).blocks) == ["11:00-14:00 home", "15:00-00:00 home"]


def test_activity_during_a_campus_gap_adds_no_buffer() -> None:
    result = run(
        event(UNI, "10:00", "12:00"),
        event(ACTIVITY, "13:00", "14:00", travel=10),
        event(UNI, "16:00", "17:00"),
    )
    assert shown(free(result).blocks)[:2] == ["12:00-12:50 campus", "14:10-16:00 campus"]
    assert result.warnings == ()


def test_outings_with_overlapping_travel_warn() -> None:
    result = run(event(UNI, "10:00", "12:00"), event(ACTIVITY, "13:00", "14:00", travel=30))
    assert Warning.OVERLAPPING_OUTINGS in result.warnings


def test_in_person_uni_and_work_warns_instead_of_guessing() -> None:
    result = run(event(UNI, "10:00", "12:00"), event(WORK, "16:00", "20:00"))
    assert result.warnings == (Warning.UNI_AND_WORK,)
    assert result.free is None
    assert not any(s.kind == SegmentKind.TRAVEL for s in result.segments)


def test_online_uni_and_work_is_fine() -> None:
    result = run(event(UNI, "11:00", "12:00", online=True), event(WORK, "16:00", "20:00"))
    assert result.warnings == ()
    assert result.free is not None


def test_usable_travel_is_separate_from_free_time() -> None:
    settings = Settings(uni_usable_travel=hm(0, 40))
    result = run(event(UNI, "10:00", "12:00"), settings=settings)
    assert result.usable_travel == hm(1, 20)
    assert free(result).total == free(run(event(UNI, "10:00", "12:00"))).total


# Blocks and totals


def test_overlapping_events_are_subtracted_once() -> None:
    result = run(event(ACTIVITY, "13:00", "15:00"), event(ACTIVITY, "14:00", "16:00"))
    assert free(result).total == hm(10)


def test_short_blocks_are_listed_apart_and_are_not_work_time() -> None:
    result = run(event(ACTIVITY, "11:20", "23:00"))
    assert shown(free(result).short_blocks) == ["11:00-11:20 home"]
    assert shown(free(result).blocks) == ["23:00-00:00 home"]
    assert free(result).total == hm(1, 20)
    assert free(result).realistic == hm(0, 42)


def test_block_of_exactly_the_minimum_counts() -> None:
    assert shown(free(run(event(ACTIVITY, "11:30", "24:00"), bed="24:00")).blocks) == [
        "11:00-11:30 home"
    ]


def test_fully_booked_day() -> None:
    result = run(event(ACTIVITY, "8:00", "24:00"), wake="7:00", bed="24:00")
    assert free(result) == FreeTime((), (), hm(0), hm(0))


def test_time_left_from_now() -> None:
    day = free(run(event(UNI, "10:00", "12:00"), event(UNI, "14:00", "16:00")))
    left = free_time_from(day, at("13:40"), SETTINGS)
    assert shown(left.short_blocks) == ["13:40-14:00 campus"]
    assert shown(left.blocks) == ["18:00-00:00 home"]
    assert left.total == hm(6, 20)
    assert left.realistic == hm(4, 12)
    assert free_time_from(day, at("24:00"), SETTINGS).total == hm(0)


# Midnight and clock changes


def test_shift_past_midnight_belongs_to_the_day_it_starts() -> None:
    result = run(event(WORK, "18:00", "26:00"))
    assert result.bedtime == at("27:45")
    assert shown(free(result).blocks) == ["11:00-16:45 home"]


@pytest.mark.parametrize(
    ("day", "expected"),
    [
        (date(2027, 3, 27), hm(3)),  # clocks go forward overnight
        (date(2027, 1, 13), hm(4)),
        (date(2027, 10, 30), hm(5)),  # clocks go back overnight
    ],
)
def test_clock_changes_change_the_real_hours(day: date, expected: timedelta) -> None:
    result = run(day=day, wake="22:00", bed="27:00")
    assert free(result).total == expected


def test_summer_times_are_london_times() -> None:
    assert run(day=date(2027, 7, 1)).wake == datetime(2027, 7, 1, 9, tzinfo=UTC)


def test_interval_rejects_bad_input() -> None:
    with pytest.raises(ValueError, match="after"):
        Interval(at("12:00"), at("12:00"))
    with pytest.raises(ValueError, match="UTC"):
        Interval(datetime(2027, 1, 1, 9), datetime(2027, 1, 1, 10))  # noqa: DTZ001
