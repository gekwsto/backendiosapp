from tests.conftest import PARTIAL_BIRTH_PROFILE_PAYLOAD, auth_headers


def test_profile_without_birth_time_has_no_ascendant_or_moon_sign(client):
    headers = auth_headers()
    response = client.put("/api/v1/me/profile", headers=headers, json=PARTIAL_BIRTH_PROFILE_PAYLOAD)
    assert response.status_code == 200
    profile = response.json()["profile"]
    assert profile["birth_time_known"] is False
    assert profile["ascendant_sign"] is None
    # The Sun sign is still known (needs only the birth date).
    assert profile["zodiac_sign"] == "cancer"


def test_natal_chart_without_birth_time_has_partial_confidence_and_no_houses(client):
    headers = auth_headers()
    client.put("/api/v1/me/profile", headers=headers, json=PARTIAL_BIRTH_PROFILE_PAYLOAD)

    chart = client.get("/api/v1/me/natal-chart", headers=headers).json()
    assert chart["personalization_confidence"] == "partial"
    assert chart["ascendant_sign"] is None
    assert all(planet["house"] is None for planet in chart["planets"])
    # Planets themselves (Sun, Moon, etc.) are still calculated.
    assert len(chart["planets"]) == 10


def test_forecast_still_generates_with_partial_confidence(client):
    headers = auth_headers()
    client.put("/api/v1/me/profile", headers=headers, json=PARTIAL_BIRTH_PROFILE_PAYLOAD)
    client.post("/api/v1/subscription/dev-set", headers=headers, json={"is_premium": True})

    response = client.get("/api/v1/me/daily-forecast", headers=headers)
    assert response.status_code == 200
    assert response.json()["confidence"] == "partial"
