"""Premium entitlement abstraction. No real payment processing — see
app.models.subscription.Subscription for why `source` exists. Every
Premium-only endpoint calls `is_premium(user)`; nothing else in the
codebase is allowed to re-derive that decision independently.
"""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.enums import SubscriptionStatus
from app.models.subscription import Subscription
from app.models.user import User


def is_premium(user: User) -> bool:
    latest = user.subscriptions[0] if user.subscriptions else None
    if latest is None or latest.status != SubscriptionStatus.active:
        return False
    if latest.expires_at is not None and latest.expires_at < datetime.now(timezone.utc):
        return False
    return True


def set_dev_premium_status(db: Session, user: User, is_premium_flag: bool) -> Subscription:
    """Dev-only way to flip a user's Premium status without a real
    purchase — used by seed data and manual testing. Real StoreKit
    server-notification handling will add rows with source="app_store"
    the same way, and `is_premium()` above won't need to change.
    """
    subscription = Subscription(
        user_id=user.id,
        product_id="dev.manual.premium" if is_premium_flag else None,
        status=SubscriptionStatus.active if is_premium_flag else SubscriptionStatus.inactive,
        source="dev_manual",
        started_at=datetime.now(timezone.utc) if is_premium_flag else None,
        expires_at=None,
    )
    db.add(subscription)
    db.commit()
    db.refresh(subscription)
    db.refresh(user)
    return subscription
