from sqlalchemy.orm import Session

from app.models.enums import Language
from app.models.user import User


def get_or_create_dev_user(db: Session, dev_identifier: str) -> User:
    """Dev-auth identity resolution: the client sends any opaque, stable
    string (e.g. a device UUID it generates once and keeps) as its bearer
    token; the first request with a given identifier creates the account.
    See app.core.security for how this is wired to Sign in with Apple later
    without changing anything downstream of `User`.
    """
    user = db.query(User).filter_by(dev_identifier=dev_identifier).one_or_none()
    if user is not None:
        return user

    user = User(dev_identifier=dev_identifier, locale=Language.el)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
