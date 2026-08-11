"""Authenticated-user abstraction.

Today (AUTH_MODE=dev): the bearer token is just an opaque, client-generated
identifier — good enough to keep one iOS install's data stable across
requests during development, not a real credential. See
app.services.user_service.get_or_create_dev_user.

Tomorrow (AUTH_MODE=apple): `_verify_apple_identity_token` is the one
function that needs a real implementation (validate the Sign in with Apple
JWT against Apple's public keys, extract `sub`) — every API route already
depends on `get_current_user`, so nothing else changes.
"""

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.models.user import User
from app.services.user_service import get_or_create_dev_user


def _verify_apple_identity_token(token: str) -> str:
    raise NotImplementedError(
        "Sign in with Apple is not wired up yet. Set AUTH_MODE=dev for now; "
        "implement JWT verification against Apple's public keys here when ready."
    )


def get_current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
) -> User:
    if authorization is None or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token.")

    token = authorization.split(" ", 1)[1].strip()
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Empty bearer token.")

    settings = get_settings()
    if settings.AUTH_MODE == "apple":
        apple_user_id = _verify_apple_identity_token(token)
        user = db.query(User).filter_by(apple_user_id=apple_user_id).one_or_none()
        if user is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unknown account.")
        return user

    if len(token) < 8:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid dev token.")
    return get_or_create_dev_user(db, dev_identifier=token)
