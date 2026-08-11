from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.natal_chart import NatalChartOut
from app.services.natal_chart_service import ensure_natal_chart

router = APIRouter()


@router.get("/me/natal-chart", response_model=NatalChartOut, summary="Current user's natal chart")
def get_my_natal_chart(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> NatalChartOut:
    if user.birth_profile is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Save a birth profile (PUT /me/profile) before requesting a natal chart.",
        )
    chart = ensure_natal_chart(db, user)
    return NatalChartOut.from_model(chart)
