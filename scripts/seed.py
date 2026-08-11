"""Development seed data: a Free user, a Premium user (with birth profile,
natal chart, a saved partner, and example forecasts), so `docker compose up`
gives you something to look at immediately.

Run with:  python -m scripts.seed   (from backend/, with DATABASE_URL set
to a real, migrated database — see README).

Reuses the exact same service functions the API uses (not hand-crafted
rows) so seeded data is guaranteed to look like anything the API would
actually produce.
"""

import sys
from datetime import date, time

from app.db.session import SessionLocal
from app.models.partner import Partner
from app.services.compatibility_service import generate_compatibility_report
from app.services.natal_chart_service import recalculate_natal_chart
from app.services.personal_forecast_service import get_or_generate_daily_forecast
from app.services.subscription_service import set_dev_premium_status
from app.services.user_service import get_or_create_dev_user
from app.services.zodiac_dates import zodiac_sign_for_date


def run() -> None:
    db = SessionLocal()
    try:
        free_user = get_or_create_dev_user(db, dev_identifier="seed-free-user")
        print(f"Free user:    dev token = seed-free-user      (id={free_user.id})")

        premium_user = get_or_create_dev_user(db, dev_identifier="seed-premium-user")
        set_dev_premium_status(db, premium_user, True)
        print(f"Premium user: dev token = seed-premium-user   (id={premium_user.id})")

        from app.models.birth_profile import BirthProfile

        profile = premium_user.birth_profile
        if profile is None:
            profile = BirthProfile(user_id=premium_user.id)
            db.add(profile)
        profile.birth_date = date(1994, 7, 16)
        profile.birth_time = time(14, 30)
        profile.birth_time_known = True
        profile.birth_city = "Αθήνα"
        profile.birth_country = "Ελλάδα"
        profile.latitude = 37.9838
        profile.longitude = 23.7275
        profile.timezone = "Europe/Athens"
        profile.zodiac_sign = zodiac_sign_for_date(profile.birth_date)
        db.commit()
        db.refresh(premium_user)

        recalculate_natal_chart(db, premium_user)
        print("  natal chart calculated.")

        forecast = get_or_generate_daily_forecast(db, premium_user)
        print(f"  daily forecast generated for {forecast.date} (confidence={forecast.personalization_confidence.value}).")

        existing_partner = db.query(Partner).filter_by(user_id=premium_user.id).first()
        if existing_partner is None:
            partner = Partner(
                user_id=premium_user.id,
                nickname="Μαρία",
                birth_date=date(1992, 3, 2),
                birth_time=time(9, 15),
                birth_time_known=True,
                birth_city="Θεσσαλονίκη",
                birth_country="Ελλάδα",
                latitude=40.6401,
                longitude=22.9444,
                timezone="Europe/Athens",
                zodiac_sign=zodiac_sign_for_date(date(1992, 3, 2)),
            )
            db.add(partner)
            db.commit()
            db.refresh(partner)
        else:
            partner = existing_partner
        print(f"  partner saved: {partner.nickname} (id={partner.id})")

        report = generate_compatibility_report(db, premium_user, partner)
        print(f"  compatibility report generated (overall_score={report.overall_score}).")

        print("\nSeed complete. Use these as `Authorization: Bearer <token>` headers:")
        print("  Free:    Bearer seed-free-user")
        print("  Premium: Bearer seed-premium-user")
    finally:
        db.close()


if __name__ == "__main__":
    sys.exit(run() or 0)
