from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.subscription import DevSubscriptionSetIn, SubscriptionStatusOut
from app.services.subscription_service import is_premium, set_dev_premium_status

router = APIRouter()


@router.get("/subscription/status", response_model=SubscriptionStatusOut, summary="Current Premium entitlement")
def get_subscription_status(user: User = Depends(get_current_user)) -> SubscriptionStatusOut:
    latest = user.subscriptions[0] if user.subscriptions else None
    return SubscriptionStatusOut(
        is_premium=is_premium(user),
        status=latest.status if latest else None,
        product_id=latest.product_id if latest else None,
        expires_at=latest.expires_at if latest else None,
    )


@router.post(
    "/subscription/dev-set",
    response_model=SubscriptionStatusOut,
    summary="DEV ONLY: manually flip Premium status (disabled outside development)",
)
def dev_set_subscription_status(
    payload: DevSubscriptionSetIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SubscriptionStatusOut:
    if get_settings().ENVIRONMENT == "production":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found.")
    set_dev_premium_status(db, user, payload.is_premium)
    return get_subscription_status(user)
