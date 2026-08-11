from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.partner import Partner
from app.models.user import User
from app.schemas.partner import PartnerIn, PartnerOut
from app.services.zodiac_dates import zodiac_sign_for_date

router = APIRouter()


@router.post("/partners", response_model=PartnerOut, status_code=status.HTTP_201_CREATED, summary="Add a partner for compatibility")
def create_partner(
    payload: PartnerIn, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> PartnerOut:
    birth_time_known = payload.knows_birth_time and payload.birth_time is not None
    partner = Partner(
        user_id=user.id,
        nickname=payload.nickname,
        birth_date=payload.birth_date,
        birth_time=payload.birth_time if birth_time_known else None,
        birth_time_known=birth_time_known,
        birth_city=payload.birth_city,
        birth_country=payload.birth_country,
        latitude=payload.latitude,
        longitude=payload.longitude,
        timezone=payload.timezone,
        zodiac_sign=zodiac_sign_for_date(payload.birth_date),
    )
    db.add(partner)
    db.commit()
    db.refresh(partner)
    return PartnerOut.model_validate(partner)


@router.get("/partners", response_model=list[PartnerOut], summary="List the current user's saved partners")
def list_partners(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[PartnerOut]:
    partners = db.query(Partner).filter_by(user_id=user.id).order_by(Partner.created_at.desc()).all()
    return [PartnerOut.model_validate(p) for p in partners]


@router.get("/partners/{partner_id}", response_model=PartnerOut, summary="Get one saved partner")
def get_partner(partner_id: UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> PartnerOut:
    partner = db.query(Partner).filter_by(id=partner_id, user_id=user.id).one_or_none()
    if partner is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Partner not found.")
    return PartnerOut.model_validate(partner)
