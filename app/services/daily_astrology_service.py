"""Today's planetary positions, computed exactly once per calendar date and
reused by every user's transit calculation.

    date
      v
    DailyAstrologyData (already computed today?) --yes--> return it
      v no
    AstrologyProvider.get_planetary_positions()
      v
    persisted, unique on `date`
"""

from datetime import date as date_, datetime, time, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.daily_astrology import DailyAstrologyData
from app.models.enums import CelestialBody
from app.services.astrology.factory import get_astrology_provider
from app.services.astrology.models import PlanetPosition
from app.services.timezone_utils import get_app_timezone, today_in_app_timezone


def get_or_create_daily_positions(db: Session, for_date: date_ | None = None) -> DailyAstrologyData:
    target_date = for_date or today_in_app_timezone()

    existing = db.query(DailyAstrologyData).filter_by(date=target_date).one_or_none()
    if existing is not None:
        return existing

    provider = get_astrology_provider()
    # Local noon (not midnight) for the target calendar date — representative
    # of "today" without landing on a DST-ambiguous midnight instant.
    local_noon = datetime.combine(target_date, time(12, 0), tzinfo=get_app_timezone())
    positions = provider.get_planetary_positions(local_noon.astimezone(timezone.utc))

    record = DailyAstrologyData(
        date=target_date,
        planetary_positions=[p.to_dict() for p in positions],
        provider=provider.name,
        calculated_at=datetime.now(timezone.utc),
    )
    db.add(record)
    try:
        db.commit()
    except IntegrityError:
        # Another request/the nightly job created it concurrently — fine,
        # this table is unique on `date` on purpose so we never duplicate.
        db.rollback()
        record = db.query(DailyAstrologyData).filter_by(date=target_date).one()
    return record


def positions_from_record(record: DailyAstrologyData) -> list[PlanetPosition]:
    return [
        PlanetPosition(body=CelestialBody(d["body"]), longitude=d["longitude"], is_retrograde=d.get("is_retrograde", False))
        for d in record.planetary_positions
    ]
