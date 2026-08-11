from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.compatibility import CompatibilityReport
from app.models.enums import Language
from app.models.partner import Partner
from app.models.user import User
from app.schemas.compatibility import CompatibilityReportOut
from app.services.compatibility_service import generate_compatibility_report
from app.services.personal_forecast_service import ProfileIncompleteError
from app.services.subscription_service import is_premium

router = APIRouter()


def _require_premium(user: User) -> None:
    if not is_premium(user):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="This feature requires Premium.")


def _get_owned_partner(db: Session, user: User, partner_id: UUID) -> Partner:
    partner = db.query(Partner).filter_by(id=partner_id, user_id=user.id).one_or_none()
    if partner is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Partner not found.")
    return partner


@router.post(
    "/compatibility/{partner_id}",
    response_model=CompatibilityReportOut,
    summary="Generate (or regenerate) a Premium compatibility/synastry report",
)
def create_compatibility_report(
    partner_id: UUID,
    language: Language | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CompatibilityReportOut:
    _require_premium(user)
    partner = _get_owned_partner(db, user, partner_id)
    try:
        report = generate_compatibility_report(db, user, partner, language=language)
    except ProfileIncompleteError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    return CompatibilityReportOut.from_model(report)


@router.get(
    "/compatibility/{partner_id}",
    response_model=CompatibilityReportOut,
    summary="Get the most recently generated compatibility report for a partner",
)
def get_compatibility_report(
    partner_id: UUID,
    language: Language | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CompatibilityReportOut:
    _require_premium(user)
    partner = _get_owned_partner(db, user, partner_id)
    language = language or user.locale
    report = (
        db.query(CompatibilityReport)
        .filter_by(user_id=user.id, partner_id=partner.id, language=language)
        .one_or_none()
    )
    if report is None:
        try:
            report = generate_compatibility_report(db, user, partner, language=language)
        except ProfileIncompleteError as exc:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    return CompatibilityReportOut.from_model(report)
