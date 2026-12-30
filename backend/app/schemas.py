"""What the API accepts and returns. Dates and times are London wall-clock."""

from datetime import date, datetime, time
from typing import Annotated, Literal, Self

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    StringConstraints,
    model_validator,
)


def _to_the_minute(value: time) -> time:
    if value.tzinfo or value.second or value.microsecond:
        raise ValueError("Use a plain time such as 16:00")
    return value


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
Minutes = Annotated[int, Field(ge=0, le=600)]
Clock = Annotated[time, AfterValidator(_to_the_minute)]
Weekday = Annotated[int, Field(ge=0, le=6)]


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class LoginIn(BaseModel):
    passphrase: Annotated[str, Field(max_length=200)]
    device_name: Name


class DeviceOut(Out):
    id: int
    device_name: str
    last_seen_at: datetime
    current: bool


class PlaceIn(BaseModel):
    name: Name
    travel_minutes: Minutes
    usable_minutes: Minutes = 0

    @model_validator(mode="after")
    def usable_fits(self) -> Self:
        if self.usable_minutes > self.travel_minutes:
            raise ValueError("Usable time can't be longer than the journey")
        return self


class PlaceOut(Out):
    id: int
    name: str
    kind: Literal["uni", "work", "other"]
    travel_minutes: int
    usable_minutes: int


class TimeRange(BaseModel):
    start: Clock
    end: Clock

    @model_validator(mode="after")
    def has_length(self) -> Self:
        if self.start == self.end:
            raise ValueError("Start and end can't be the same")
        return self


class ShiftIn(TimeRange):
    date: date


class ShiftsIn(BaseModel):
    shifts: Annotated[list[ShiftIn], Field(min_length=1, max_length=31)]


class ActivityDetails(TimeRange):
    title: Name
    place_id: int | None = None
    travel_minutes: Minutes | None = None


class ActivityIn(ActivityDetails):
    date: date


class RuleIn(ActivityDetails):
    """A weekly activity or shift. A shift's place is always work."""

    kind: Literal["work", "activity"] = "activity"
    weekdays: Annotated[set[Weekday], Field(min_length=1)]
    starts_on: date
    ends_on: date | None = None

    @model_validator(mode="after")
    def dates_in_order(self) -> Self:
        if self.ends_on and self.ends_on < self.starts_on:
            raise ValueError("The last date is before the first")
        return self


class RuleOut(Out):
    id: int
    kind: Literal["work", "activity"]
    title: str
    weekdays: list[int]
    start: time
    end: time
    starts_on: date
    ends_on: date | None
    place_id: int | None
    travel_minutes: int | None


class SkipIn(BaseModel):
    date: date


class MoveIn(BaseModel):
    """Changes one date of a weekly activity or shift."""

    date: date
    to: ShiftIn


class CalendarIn(BaseModel):
    url: Annotated[SecretStr, Field(min_length=1, max_length=2000)]


class SyncIn(BaseModel):
    only_if_stale: bool = False


class CalendarOut(BaseModel):
    connected: bool
    last_synced_at: datetime | None = None
    last_error: str | None = None
    added: int = 0
    changed: int = 0
    removed: int = 0


class ScheduleItem(BaseModel):
    """One thing on one day. It has an `event_id` or a `rule_id`, never both."""

    date: date
    kind: Literal["uni", "work", "activity"]
    title: str
    start: time
    end: time
    ends_next_day: bool
    place: str | None
    place_id: int | None
    location: str | None = None
    travel_minutes: int
    travel_override: int | None
    event_id: int | None = None
    rule_id: int | None = None
