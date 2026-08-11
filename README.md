# AstroMe Backend

FastAPI backend for the AstroMe iOS app: natal charts, transits, generic
(FREE) and personalized (Premium) daily forecasts, and compatibility /
synastry between two people.

## Architecture

```
app/
  main.py              FastAPI app, lifespan (starts the job scheduler)
  core/                 settings, logging, dev auth
  api/v1/endpoints/      one file per resource, thin — no business logic here
  models/                SQLAlchemy ORM models (Postgres/SQLite-portable)
  schemas/                Pydantic request/response models
  services/
    astrology/            AstrologyProvider abstraction (see below)
    ai/                     AIProvider abstraction (see below)
    generic_horoscope/       GenericHoroscopeProvider abstraction (see below)
    *.py                     orchestration: natal chart, daily forecast,
                             compatibility, subscription, user, timezone
  jobs/                   APScheduler nightly jobs
  db/                     engine/session, Base, base_all (imports every
                          model so Alembic/create_all see the full schema)
migrations/               Alembic
tests/                    pytest — all pure-logic + full API integration tests
                          run against an in-memory SQLite DB, no Docker needed
scripts/
  seed.py                 development seed data
  smoke_test.py            manual end-to-end script (not part of pytest)
```

**Business logic lives in `services/`, never in `api/` route handlers.**
Routes only: parse the request, call a service, shape the response.

### Provider abstractions

Three swappable interfaces, each with a `mock` implementation that needs
zero external dependencies/API keys, so the whole backend runs and is
fully testable out of the box:

| Interface | File | Mock impl | Production impl |
|---|---|---|---|
| `AstrologyProvider` | `services/astrology/provider.py` | `mock_provider.py` (low-precision Keplerian elements, no native deps) | `swisseph_provider.py` (`pyswisseph`) |
| `AIProvider` | `services/ai/provider.py` | `mock_provider.py` (deterministic Greek/English phrase banks) | `llm_provider.py` (OpenAI or Anthropic) |
| `GenericHoroscopeProvider` | `services/generic_horoscope/provider.py` | `mock_provider.py` | `external_provider.py` (generic vendor-agnostic placeholder) or `free_horoscope_api_provider.py` (live, wired to freehoroscopeapi.com) |

Select each via env var: `ASTROLOGY_PROVIDER`, `AI_PROVIDER`,
`GENERIC_HOROSCOPE_PROVIDER`. Nothing outside these three modules ever
imports `swisseph`, an LLM SDK, or a horoscope vendor's client directly.

#### Live generic horoscope: freehoroscopeapi.com

`GENERIC_HOROSCOPE_PROVIDER=freehoroscopeapi` fetches real daily
horoscopes from `https://freehoroscopeapi.com` (`FREE_HOROSCOPE_API_BASE_URL`,
no API key needed) via `free_horoscope_api_provider.py`. English content
only for now — no AI translation/rewrite has been added yet (planned for
a later milestone).

```bash
GENERIC_HOROSCOPE_PROVIDER=freehoroscopeapi
```

Manual live check (hits the real third-party API, no backend/DB needed):

```bash
python -m scripts.test_free_horoscope_api
```

**Caching**: `generic_horoscope_service.get_or_create_daily_horoscope`
sits in front of every provider — `GET /api/v1/horoscope/daily/{sign}`
checks the DB for today's row first and only calls the provider on a
cache miss (lazy population), so users never trigger an external request
directly and a slot is fetched at most once per (date, sign, period,
language) — enforced by the same `UniqueConstraint` as before, race-safe
via `IntegrityError` retry-read.

**Fallback if freehoroscopeapi.com is unreachable** (timeout, DNS/network
error, non-200, invalid JSON, empty/mismatched content — none of these
crash the backend):
1. Today's cached row (no external call needed).
2. A fresh live fetch.
3. The most recent older cached row, served with its own true `date` and
   `is_stale: true` in the response — never relabeled as today's.
4. DEV/STAGING ONLY, opt-in via `GENERIC_HOROSCOPE_DEV_MOCK_FALLBACK=true`:
   deterministic Mock content (tagged `source_provider="mock-fallback"`
   in the DB, never in production regardless of the flag).
5. Otherwise: `503 Service Unavailable` — a controlled error, not a 500.

**Nightly job**: `fetch_all_daily_horoscopes` (used by both the
`00:10` scheduled job and, transitively, the lazy-fetch path) fetches the
12 signs with bounded concurrency (4 at a time — it's only 12 requests,
not worth either serializing or firing all at once), skips signs already
cached, retries a failed sign once, and never lets one permanently-failing
sign abort the other 11.

**⚠️ Swiss Ephemeris licensing**: `pyswisseph` is dual-licensed (AGPL or a
paid commercial license from Astrodienst AG). Verify the commercial
licensing terms with Astrodienst before shipping a paid/closed-source iOS
app that depends on it in production — see the docstring in
`swisseph_provider.py`. Swapping providers later means writing one new
class, not touching any other layer.

### Calculation flow (the part that must never be skipped)

```
today's planetary positions (computed once/day, shared — DailyAstrologyData)
                 +
natal chart (computed once per user, recalculated when birth data changes)
                 v
      AstrologyProvider.calculate_transits()  -> real aspects
                 v
      app.services.astrology.scoring  -> deterministic 0-100 scores
                 v
      AIProvider.generate_daily_forecast()  -> writes prose ABOUT the scores
                 v
      DailyPersonalForecast + ForecastScore[] (persisted, unique per user/date/language)
```

The AI layer never invents a planetary position, an aspect, or a score —
it only receives already-calculated structured data
(`app/services/ai/models.py: DailyForecastContext`) and writes copy about
it. Compatibility/synastry follows the identical pattern
(`compatibility_scoring.py` decides the numbers, the AI layer writes
`strengths`/`challenges`/`advice`).

### Missing birth time

If a user doesn't know their birth time: the Ascendant, Midheaven, and
houses are never calculated (never guessed via a fabricated default like
noon) — `NatalChart.personalization_confidence` becomes `"partial"`
instead of `"full"`, and every forecast/compatibility response carries that
confidence through. Planets themselves (Sun, Moon, etc.) are still
computed, using local noon purely so slow-moving bodies get a sign; this is
never used to compute an Ascendant.

## Database

13 tables: `users`, `birth_profiles`, `natal_charts`, `natal_planets`,
`natal_aspects`, `daily_astrology_data`, `daily_generic_horoscopes`,
`daily_personal_forecasts`, `forecast_scores`, `partners`,
`compatibility_reports`, `synastry_aspects`, `subscriptions`. See
`app/models/*.py` for full column/index/constraint definitions — every
"never duplicate" requirement in the spec is a `UniqueConstraint`, not
application-level trust (e.g. `daily_personal_forecasts` is unique on
`(user_id, date, language)`).

Enum-like columns (`ZodiacSign`, `CelestialBody`, etc.) use
`sa.Enum(..., native_enum=False)` (see `app/models/db_enum.py`) rather than
plain `String` — this is what makes them round-trip as real Python enum
members after a DB read/refresh instead of silently degrading to raw
strings, and it's also why the same models work against both Postgres
(production) and SQLite (tests) without change.

## Authentication

Dev-only for now (`AUTH_MODE=dev`): the client sends any stable,
self-generated opaque string as a bearer token
(`Authorization: Bearer <anything-at-least-8-chars>`); the first request
with a given token creates the account. Every route depends on
`get_current_user` (`app/core/security.py`) — switching to Sign in with
Apple later means implementing `_verify_apple_identity_token` in that one
file, nothing else changes.

## Premium

`app/services/subscription_service.py::is_premium(user)` is the single
source of truth every Premium-gated endpoint calls. No real payment
processing exists yet — `POST /api/v1/subscription/dev-set` flips it
manually for testing (returns 404 if `ENVIRONMENT=production`). Real
StoreKit/App Store Server Notifications integration adds `Subscription`
rows with `source="app_store"` the same way; `is_premium()` won't need to
change.

## API

Interactive docs at `/docs` (Swagger) once running. Endpoints:

```
GET  /health
GET  /api/v1/horoscope/daily/{sign}

GET  /api/v1/me/profile
PUT  /api/v1/me/profile
GET  /api/v1/me/natal-chart

GET  /api/v1/me/daily-forecast
POST /api/v1/me/daily-forecast/generate

POST /api/v1/partners
GET  /api/v1/partners
GET  /api/v1/partners/{id}

POST /api/v1/compatibility/{partner_id}
GET  /api/v1/compatibility/{partner_id}

GET  /api/v1/subscription/status
POST /api/v1/subscription/dev-set     (dev/staging only)
```

## Background jobs

`app/jobs/scheduler.py` (APScheduler, timezone from `APP_TIMEZONE`, never
hardcoded):

- `00:05` — today's planetary positions (once, shared by everyone)
- `00:10` — the 12 generic horoscopes, per configured language
- `00:15` — personalized forecasts for every Premium user

All idempotent (unique-constrained, so reruns no-op) and one user/sign
failing never aborts the batch (see `app/jobs/daily_jobs.py`). If a new
Premium user shows up mid-day with no forecast yet, `GET
/me/daily-forecast` generates-and-caches it on that first request — the
nightly job is a warm-cache optimization, not a requirement for
correctness.

## Running locally

### With Docker (recommended — this is how `swisseph` actually runs)

```bash
cp .env.example .env
docker compose up --build
```

This starts Postgres + the API, runs Alembic migrations automatically on
container start (`docker-entrypoint.sh`), and serves the API at
`http://localhost:8000` (docs at `/docs`).

Seed development data (a Free user, a Premium user with a full natal
chart + generated forecast + a saved partner + a compatibility report):

```bash
docker compose exec api python -m scripts.seed
```

Then use `Authorization: Bearer seed-free-user` or
`Authorization: Bearer seed-premium-user` to try the API as either user.

### Without Docker (pure Python, `ASTROLOGY_PROVIDER=mock` only)

`pyswisseph` needs a C compiler and is Linux-only in `requirements.txt`
— on Windows/Mac without Docker, use the mock astrology provider (real,
if lower-precision, calculations — see its module docstring):

```bash
python -m venv .venv
.venv\Scripts\activate                      # Windows
# source .venv/bin/activate                 # macOS/Linux
pip install -r requirements.txt             # pyswisseph is skipped automatically off-Linux

# Point at any Postgres you have, or run one just for this:
#   docker run -d -p 5432:5432 -e POSTGRES_USER=astrome -e POSTGRES_PASSWORD=astrome -e POSTGRES_DB=astrome postgres:16-alpine
$env:DATABASE_URL = "postgresql+psycopg://astrome:astrome@localhost:5432/astrome"   # PowerShell
$env:ASTROLOGY_PROVIDER = "mock"
$env:AI_PROVIDER = "mock"

alembic upgrade head
python -m scripts.seed
uvicorn app.main:app --reload
```

## Tests

No Docker/Postgres needed — the whole suite runs against an isolated
in-memory SQLite DB per test:

```bash
pip install -r requirements.txt
pytest -q
```

Covers: zodiac sign date-range calculation, aspect/orb geometry,
deterministic scoring (forecast + compatibility), natal chart persistence
(including "recalculation updates the same row, not a new one"), no
duplicate daily forecasts, Free vs. Premium access control, compatibility
scoring, and missing-birth-time behavior (partial confidence, no
Ascendant/houses).

`scripts/smoke_test.py` is a separate, manual end-to-end script (not part
of `pytest` — it uses a throwaway SQLite file) that exercises the full
vertical slice through a real `TestClient`:

```bash
python scripts/smoke_test.py
```

## Environment variables

See `.env.example` for the full list with explanations. Nothing sensitive
has a real default — `AI_API_KEY`, `GENERIC_HOROSCOPE_API_KEY`, and any
production `DATABASE_URL` password must be supplied via the environment,
never committed.

## Privacy

- Birth date/time/place are personal data — `app/core/logging.py`
  explicitly documents never logging a full `BirthProfile`/`Partner`
  object or request body.
- The AI layer receives only already-calculated structured astrology data
  (`app/services/ai/models.py`) — never raw birth data, never a user's
  name/email.
- User identity is a UUID everywhere except `users.email` (unused today,
  reserved for later).
- Deleting a `User` row cascades to their `BirthProfile`, `NatalChart`,
  `Partner`s, forecasts, and compatibility reports (`ondelete="CASCADE"`
  on every FK) — a full account-deletion endpoint is a thin wrapper away
  whenever that's needed.

## Next steps

1. **Sign in with Apple** — implement `_verify_apple_identity_token` in
   `app/core/security.py`; everything else already depends on
   `get_current_user`.
2. **Real AstrologyProvider validation** — before relying on
   `swisseph_provider.py` for paying Premium users, cross-check a handful
   of known real birth charts against astro.com, and resolve the Swiss
   Ephemeris commercial licensing question.
3. **StoreKit subscriptions** — replace `POST /subscription/dev-set` with
   real App Store Server Notifications creating `Subscription` rows with
   `source="app_store"`; `is_premium()` needs no changes.
