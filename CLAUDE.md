# Daily dashboard

Personal, single-user app that shows how much free time a day really has.

## Commands (run in the repo root, PowerShell)
- Set up: `npm install`, `npm install --prefix frontend`, then in `backend/`: `py -3.13 -m venv .venv` and `.venv\Scripts\python -m pip install -e ".[dev]"`
- Run everything: `npm run dev`, then open http://localhost:3000
- All checks: `npm run check`. Backend tests only: `npm test`
- After changing the API: `npm run types`
- After changing `app/tables.py`: create a migration with Alembic and read it before running it
- Set the passphrase: `npm run passphrase`. Hosting: see `DEPLOY.md`

## Conventions
- Python owns logic and data. Next.js owns the UI. Never duplicate logic.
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
- Local work and tests use a Postgres that runs inside the project (`.localdb/`), never the hosted database.
- Sign-in is one passphrase (Argon2 hash in the environment) and a revocable session per device. Only token hashes are stored.
- Shifts and one-off activities are stored as UTC moments. Weekly ones are stored as London wall-clock rules and worked out when read.
- API types for the website are generated, never written by hand.
- The timetable link is encrypted in the database with `FEED_KEY`. It is never logged, returned by the API or put in an error message.
- A sync matches classes by feed ID and occurrence. A failed or empty feed keeps the saved classes. Only a missing future class counts as cancelled.
- Weekly shifts are rules with `kind = work`. Changing one date skips it in the rule and adds a one-off shift.
- The timetable import (phase 4) was built before the Today and Week screens (phase 3).
