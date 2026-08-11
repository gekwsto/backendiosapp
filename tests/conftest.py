import os

os.environ.setdefault("ASTROLOGY_PROVIDER", "mock")
os.environ.setdefault("AI_PROVIDER", "mock")
os.environ.setdefault("GENERIC_HOROSCOPE_PROVIDER", "mock")
os.environ.setdefault("ENVIRONMENT", "development")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.base_all import Base
from app.db.session import get_db
from app.main import app


@pytest.fixture()
def db_session():
    """A fresh, isolated in-memory SQLite DB per test — fast, and never
    touches the real (Postgres) DATABASE_URL. StaticPool keeps the same
    in-memory connection alive across the whole test (a plain in-memory
    SQLite DB is dropped as soon as its one connection closes)."""
    engine = create_engine(
        "sqlite:///:memory:", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def auth_headers(token: str = "test-dev-user-000001") -> dict:
    return {"Authorization": f"Bearer {token}"}


FULL_BIRTH_PROFILE_PAYLOAD = {
    "birth_date": "1994-07-16",
    "birth_time": "14:30:00",
    "knows_birth_time": True,
    "birth_city": "Athens",
    "birth_country": "Greece",
    "latitude": 37.9838,
    "longitude": 23.7275,
    "timezone": "Europe/Athens",
}

PARTIAL_BIRTH_PROFILE_PAYLOAD = {
    "birth_date": "1994-07-16",
    "knows_birth_time": False,
    "birth_city": "Athens",
    "birth_country": "Greece",
}
