from datetime import datetime

from pydantic import BaseModel

from app.models.enums import SubscriptionStatus


class SubscriptionStatusOut(BaseModel):
    is_premium: bool
    status: SubscriptionStatus | None
    product_id: str | None
    expires_at: datetime | None


class DevSubscriptionSetIn(BaseModel):
    is_premium: bool
