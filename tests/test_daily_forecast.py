from app.models.forecast import DailyPersonalForecast
from tests.conftest import FULL_BIRTH_PROFILE_PAYLOAD, auth_headers


def _make_premium_user_with_profile(client, headers):
    client.put("/api/v1/me/profile", headers=headers, json=FULL_BIRTH_PROFILE_PAYLOAD)
    client.post("/api/v1/subscription/dev-set", headers=headers, json={"is_premium": True})


def test_daily_forecast_is_generated_once_and_reused(client, db_session):
    headers = auth_headers()
    _make_premium_user_with_profile(client, headers)

    first = client.get("/api/v1/me/daily-forecast", headers=headers)
    second = client.get("/api/v1/me/daily-forecast", headers=headers)
    assert first.status_code == 200 and second.status_code == 200
    assert first.json() == second.json()
    assert db_session.query(DailyPersonalForecast).count() == 1


def test_generate_endpoint_does_not_create_duplicate_either(client, db_session):
    headers = auth_headers()
    _make_premium_user_with_profile(client, headers)

    client.get("/api/v1/me/daily-forecast", headers=headers)
    client.post("/api/v1/me/daily-forecast/generate", headers=headers)
    assert db_session.query(DailyPersonalForecast).count() == 1


def test_forecast_scores_are_present_for_all_five_categories(client):
    headers = auth_headers()
    _make_premium_user_with_profile(client, headers)

    response = client.get("/api/v1/me/daily-forecast", headers=headers)
    body = response.json()
    for category in ("love", "career", "money", "energy", "mood"):
        assert 0 <= body[category]["score"] <= 100
        assert body[category]["text"]


def test_daily_forecast_without_profile_returns_422(client):
    headers = auth_headers()
    client.post("/api/v1/subscription/dev-set", headers=headers, json={"is_premium": True})

    response = client.get("/api/v1/me/daily-forecast", headers=headers)
    assert response.status_code == 422
