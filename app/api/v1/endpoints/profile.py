from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.birth_profile import BirthProfile
from app.models.user import User
from app.schemas.profile import BirthProfileIn, BirthProfileOut, MeProfileOut
from app.services.natal_chart_service import recalculate_natal_chart
from app.services.subscription_service import is_premium
from app.services.zodiac_dates import zodiac_sign_for_date

router = APIRouter()


def _me_profile_out(user: User) -> MeProfileOut:
    return MeProfileOut(
        user_id=user.id,
        locale=user.locale,
        is_premium=is_premium(user),
        profile=BirthProfileOut.model_validate(user.birth_profile) if user.birth_profile else None,
    )


@router.get("/me/profile", response_model=MeProfileOut, summary="Current user's account + birth profile")
def get_my_profile(user: User = Depends(get_current_user)) -> MeProfileOut:
    return _me_profile_out(user)


@router.put(
    "/me/profile",
    response_model=MeProfileOut,
    summary="Create/update birth profile — recalculates the natal chart",
)
def update_my_profile(
    payload: BirthProfileIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MeProfileOut:
    birth_time_known = payload.knows_birth_time and payload.birth_time is not None
    zodiac_sign = zodiac_sign_for_date(payload.birth_date)

    profile = user.birth_profile
    if profile is None:
        profile = BirthProfile(user_id=user.id)
        db.add(profile)

    profile.birth_date = payload.birth_date
    profile.birth_time = payload.birth_time if birth_time_known else None
    profile.birth_time_known = birth_time_known
    profile.birth_city = payload.birth_city
    profile.birth_country = payload.birth_country
    # Stored regardless of birth_time_known: knowing where (but not when)
    # someone was born is still useful once they add the missing time later.
    profile.latitude = payload.latitude
    profile.longitude = payload.longitude
    profile.timezone = payload.timezone
    profile.zodiac_sign = zodiac_sign
    db.commit()
    db.refresh(user)

    # Birth details changed -> the natal chart (and any cached moon/ascendant
    # sign on the profile) must be recalculated now, not lazily on next read.
    recalculate_natal_chart(db, user)
    db.refresh(user)

    return _me_profile_out(user)
