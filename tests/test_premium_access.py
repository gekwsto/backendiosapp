from tests.conftest import FULL_BIRTH_PROFILE_PAYLOAD, auth_headers


def test_free_user_cannot_access_daily_forecast(client):
    headers = auth_headers("free-user")
    client.put("/api/v1/me/profile", headers=headers, json=FULL_BIRTH_PROFILE_PAYLOAD)

    response = client.get("/api/v1/me/daily-forecast", headers=headers)
    assert response.status_code == 403


def test_free_user_can_access_generic_horoscope(client):
    response = client.get("/api/v1/horoscope/daily/leo", headers=auth_headers("free-user"))
    assert response.status_code == 200


def test_premium_user_can_access_daily_forecast(client):
    headers = auth_headers("premium-user")
    client.put("/api/v1/me/profile", headers=headers, json=FULL_BIRTH_PROFILE_PAYLOAD)
    client.post("/api/v1/subscription/dev-set", headers=headers, json={"is_premium": True})

    response = client.get("/api/v1/me/daily-forecast", headers=headers)
    assert response.status_code == 200
    assert response.json()["personalized"] is True


def test_subscription_status_reflects_dev_set(client):
    headers = auth_headers("toggle-user")
    assert client.get("/api/v1/subscription/status", headers=headers).json()["is_premium"] is False

    client.post("/api/v1/subscription/dev-set", headers=headers, json={"is_premium": True})
    assert client.get("/api/v1/subscription/status", headers=headers).json()["is_premium"] is True

    client.post("/api/v1/subscription/dev-set", headers=headers, json={"is_premium": False})
    assert client.get("/api/v1/subscription/status", headers=headers).json()["is_premium"] is False


def test_missing_or_short_bearer_token_is_rejected(client):
    assert client.get("/api/v1/me/profile").status_code == 401
    assert client.get("/api/v1/me/profile", headers={"Authorization": "Bearer x"}).status_code == 401
