# Daily dashboard

Personal, single-user app that shows how much free time a day really has.

## Commands (run in `backend/`, PowerShell)
- Set up: `py -3.13 -m venv .venv`, then `.venv\Scripts\python -m pip install -e ".[dev]"`
- Test: `.venv\Scripts\python -m pytest`
- Lint: `.venv\Scripts\python -m ruff check .`
- Types: `.venv\Scripts\python -m mypy`

## Conventions
- Python owns logic and data. Next.js (from phase 2) owns the UI. Never duplicate logic.
- `app/engine` is pure: no database, API, or reading the clock. Pass `now` in.
- Datetimes in the engine are UTC. Convert with `app/engine/clock.py`, using Europe/London.
- Write engine tests first. Commit in small steps. Never commit or log secrets, including the calendar URL.
- Check current docs before using library APIs.
- Work in phases and stop after each one. Leave one small function per phase for the owner to write, and never fill it in for them.

## Decisions
- An event belongs to the day it starts, even if it ends after midnight.
- Estimated wake is never later than the free-day default (10:00).
- Estimated bedtime moves later after a late return: arrival + buffer + wind-down. A bedtime set by hand always wins.
- The buffer applies before leaving home and after returning, not around every event.
- Gaps between classes stay on campus. Going home is a setting, off by default.
- In-person uni and work on one day gives a warning and no totals.
- Fourth has no shift export, so shifts are entered by hand. Never scrape it.
- A day with no committed tasks breaks the streak. Rest days and days under 1 hour of realistic work time pause it.
