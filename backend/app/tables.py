"""Database tables. After a change here, create a migration."""

from datetime import date, datetime, time

from sqlalchemy import (
    ARRAY,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    MetaData,
    SmallInteger,
    text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_name)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s",
            "pk": "pk_%(table_name)s",
        }
    )
    type_annotation_map = {datetime: DateTime(timezone=True)}


class Place(Base):
    __tablename__ = "places"
    __table_args__ = (
        CheckConstraint("kind IN ('uni', 'work', 'other')", name="kind"),
        CheckConstraint("travel_minutes >= 0", name="travel"),
        CheckConstraint("usable_minutes BETWEEN 0 AND travel_minutes", name="usable"),
        # One uni and one work, so their travel times are never ambiguous.
        Index("uq_places_kind", "kind", unique=True, postgresql_where=text("kind <> 'other'")),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    kind: Mapped[str] = mapped_column(default="other")
    travel_minutes: Mapped[int]  # each way
    usable_minutes: Mapped[int] = mapped_column(default=0)  # each way


class Event(Base):
    """Something at an exact moment: a class, a shift or a one-off activity."""

    __tablename__ = "events"
    __table_args__ = (
        CheckConstraint("source IN ('uni', 'work', 'activity')", name="source"),
        CheckConstraint("ends_at > starts_at", name="order"),
        # Syncing the timetable again can't create duplicates.
        Index("uq_events_feed", "feed_uid", "feed_occurrence", unique=True),
        # Submitting the same shift twice can't create a duplicate.
        Index(
            "uq_events_work_start",
            "starts_at",
            unique=True,
            postgresql_where=text("source = 'work'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str]
    title: Mapped[str]
    starts_at: Mapped[datetime] = mapped_column(index=True)
    ends_at: Mapped[datetime]
    place_id: Mapped[int | None] = mapped_column(ForeignKey("places.id"))
    travel_minutes: Mapped[int | None]  # each way, replaces the place's own time
    # Only for classes from the timetable feed.
    location: Mapped[str | None]
    feed_uid: Mapped[str | None]
    feed_occurrence: Mapped[str | None]
    place: Mapped[Place | None] = relationship(lazy="joined")


class ActivityRule(Base):
    """An activity or shift that repeats weekly, in London wall-clock time."""

    __tablename__ = "activity_rules"
    __table_args__ = (CheckConstraint("kind IN ('work', 'activity')", name="kind"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[str] = mapped_column(server_default="activity")
    title: Mapped[str]
    weekdays: Mapped[list[int]] = mapped_column(ARRAY(SmallInteger))  # 0 is Monday
    start: Mapped[time]
    end: Mapped[time]
    starts_on: Mapped[date]
    ends_on: Mapped[date | None]
    skipped: Mapped[list[date]] = mapped_column(ARRAY(Date), default=list)
    place_id: Mapped[int | None] = mapped_column(ForeignKey("places.id"))
    travel_minutes: Mapped[int | None]
    place: Mapped[Place | None] = relationship(lazy="joined")


class CalendarFeed(Base):
    """The university timetable link. There is at most one row."""

    __tablename__ = "calendar_feed"

    id: Mapped[int] = mapped_column(primary_key=True)
    url_encrypted: Mapped[str]
    last_synced_at: Mapped[datetime]
    last_error: Mapped[str | None]
    last_added: Mapped[int] = mapped_column(default=0)
    last_changed: Mapped[int] = mapped_column(default=0)
    last_removed: Mapped[int] = mapped_column(default=0)


class DeviceSession(Base):
    """A signed-in device. Only a hash of its token is kept."""

    __tablename__ = "sessions"

    id: Mapped[int] = mapped_column(primary_key=True)
    token_hash: Mapped[str] = mapped_column(unique=True)
    device_name: Mapped[str]
    last_seen_at: Mapped[datetime]
    expires_at: Mapped[datetime]


class LoginFailure(Base):
    __tablename__ = "login_failures"

    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[datetime] = mapped_column(index=True)
