"""Premium compatibility / synastry pipeline.

    user's natal chart (persisted) + partner's chart (computed on demand,
    never persisted separately — Partner isn't a User)
                            v
                AstrologyProvider.calculate_synastry()
                            v
                real cross-chart aspects
                            v
        app.services.astrology.compatibility_scoring (deterministic scores)
                            v
        AIProvider.generate_compatibility_report() (writes prose ABOUT the scores)
                            v
        CompatibilityReport + SynastryAspect[] (persisted, upserted per user/partner/language)
"""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.compatibility import CompatibilityReport, SynastryAspect
from app.models.enums import Language, PersonalizationConfidence
from app.models.partner import Partner
from app.models.user import User
from app.services.ai.factory import get_ai_provider
from app.services.ai.models import CompatibilityContext
from app.services.astrology.compatibility_scoring import score_all
from app.services.astrology.factory import get_astrology_provider
from app.services.astrology.models import ChartAngles, NatalChartData, PlanetPosition
from app.services.natal_chart_service import ensure_natal_chart
from app.services.personal_forecast_service import ProfileIncompleteError
from app.services.timezone_utils import combine_birth_datetime_utc


def _partner_has_precise_time(partner: Partner) -> bool:
    return partner.birth_time_known and partner.birth_time is not None and partner.latitude is not None


def build_partner_chart_data(partner: Partner) -> NatalChartData:
    provider = get_astrology_provider()
    has_precise_time = _partner_has_precise_time(partner)
    birth_datetime_utc = combine_birth_datetime_utc(partner.birth_date, partner.birth_time, partner.timezone)
    return provider.calculate_natal_chart(
        birth_datetime_utc=birth_datetime_utc,
        latitude=partner.latitude if has_precise_time else None,
        longitude=partner.longitude if has_precise_time else None,
    )


def generate_compatibility_report(
    db: Session, user: User, partner: Partner, language: Language | None = None
) -> CompatibilityReport:
    profile = user.birth_profile
    if profile is None:
        raise ProfileIncompleteError("Save a birth profile before requesting compatibility.")

    language = language or user.locale
    settings = get_settings()

    user_natal_chart = ensure_natal_chart(db, user)
    partner_chart_data = build_partner_chart_data(partner)

    user_chart_data = NatalChartData(
        planets=[
            PlanetPosition(body=p.body, longitude=p.longitude, is_retrograde=p.is_retrograde)
            for p in user_natal_chart.planets
        ],
        angles=ChartAngles(),
        house_system=user_natal_chart.house_system,
        houses=None,
        provider=user_natal_chart.provider,
        is_mock_data=user_natal_chart.is_mock_data,
    )

    provider = get_astrology_provider()
    synastry_aspects = provider.calculate_synastry(
        user_chart_data, partner_chart_data, orb_degrees=settings.NATAL_ASPECT_ORB_DEGREES
    )
    scores = score_all(synastry_aspects)

    confidence = (
        PersonalizationConfidence.full
        if profile.has_precise_birth_time and _partner_has_precise_time(partner)
        else PersonalizationConfidence.partial
    )

    context = CompatibilityContext(
        user_sign=profile.zodiac_sign,
        partner_sign=partner.zodiac_sign,
        scores=scores,
        synastry_aspects=[a.to_dict() for a in synastry_aspects],
        confidence=confidence,
        user_ascendant=profile.ascendant_sign,
        partner_ascendant=partner_chart_data.angles.ascendant_sign,
        partner_label=partner.nickname or "ο/η σύντροφος",
    )
    ai_provider = get_ai_provider()
    text = ai_provider.generate_compatibility_report(context, language)

    report = (
        db.query(CompatibilityReport)
        .filter_by(user_id=user.id, partner_id=partner.id, language=language)
        .one_or_none()
    )
    if report is None:
        report = CompatibilityReport(user_id=user.id, partner_id=partner.id, language=language)
        db.add(report)

    report.overall_score = scores["overall_score"]
    report.love_score = scores["love"]
    report.emotional_score = scores["emotional"]
    report.communication_score = scores["communication"]
    report.sexual_chemistry_score = scores["sexual_chemistry"]
    report.long_term_score = scores["long_term"]
    report.strengths = text.strengths
    report.challenges = text.challenges
    report.advice = f"{text.key_message} {text.advice}".strip()
    report.confidence = confidence
    report.ai_provider = ai_provider.name
    report.generated_at = datetime.now(timezone.utc)
    db.flush()

    report.synastry_aspects.clear()
    db.flush()
    for aspect in synastry_aspects:
        report.synastry_aspects.append(
            SynastryAspect(
                user_body=aspect.body_a, partner_body=aspect.body_b,
                aspect_type=aspect.aspect_type, orb=aspect.orb,
            )
        )

    db.commit()
    db.refresh(report)
    return report
