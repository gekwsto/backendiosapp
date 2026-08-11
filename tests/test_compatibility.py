from app.models.enums import AspectType, CelestialBody
from app.services.astrology.compatibility_scoring import score_all
from app.services.astrology.models import AspectData
from tests.conftest import FULL_BIRTH_PROFILE_PAYLOAD, PARTIAL_BIRTH_PROFILE_PAYLOAD, auth_headers


def _aspect(body_a, body_b, aspect_type, orb=0.0):
    exact_angle = {
        AspectType.conjunction: 0, AspectType.sextile: 60, AspectType.square: 90,
        AspectType.trine: 120, AspectType.opposition: 180,
    }[aspect_type]
    return AspectData(body_a=body_a, body_b=body_b, aspect_type=aspect_type, exact_angle=exact_angle, orb=orb)


def test_score_all_returns_every_dimension_plus_overall_within_bounds():
    aspects = [
        _aspect(CelestialBody.venus, CelestialBody.moon, AspectType.trine, orb=1.0),
        _aspect(CelestialBody.mars, CelestialBody.saturn, AspectType.square, orb=2.0),
    ]
    scores = score_all(aspects)
    for key in ("love", "emotional", "communication", "sexual_chemistry", "long_term", "overall_score"):
        assert key in scores
        assert 0 <= scores[key] <= 100


def test_compatibility_scoring_is_deterministic():
    aspects = [_aspect(CelestialBody.venus, CelestialBody.mars, AspectType.trine, orb=0.5)]
    assert score_all(aspects) == score_all(aspects)


def test_more_harmonious_aspects_score_higher_than_hard_aspects():
    harmonious = [_aspect(CelestialBody.venus, CelestialBody.moon, AspectType.trine, orb=0.0)]
    hard = [_aspect(CelestialBody.venus, CelestialBody.moon, AspectType.square, orb=0.0)]
    assert score_all(harmonious)["love"] > score_all(hard)["love"]


def _create_partner(client, headers, **overrides):
    payload = {
        "nickname": "A.",
        "birth_date": "1992-03-02",
        "knows_birth_time": False,
        "birth_city": "Thessaloniki",
        "birth_country": "Greece",
        **overrides,
    }
    response = client.post("/api/v1/partners", headers=headers, json=payload)
    assert response.status_code == 201
    return response.json()


def test_compatibility_report_requires_premium(client):
    headers = auth_headers()
    client.put("/api/v1/me/profile", headers=headers, json=FULL_BIRTH_PROFILE_PAYLOAD)
    partner = _create_partner(client, headers)

    response = client.post(f"/api/v1/compatibility/{partner['id']}", headers=headers)
    assert response.status_code == 403


def test_compatibility_report_has_full_confidence_when_both_birth_times_known(client):
    headers = auth_headers()
    client.put("/api/v1/me/profile", headers=headers, json=FULL_BIRTH_PROFILE_PAYLOAD)
    client.post("/api/v1/subscription/dev-set", headers=headers, json={"is_premium": True})
    partner = _create_partner(
        client, headers,
        knows_birth_time=True, birth_time="09:15:00",
        latitude=40.6401, longitude=22.9444, timezone="Europe/Athens",
    )

    response = client.post(f"/api/v1/compatibility/{partner['id']}", headers=headers)
    assert response.status_code == 200
    body = response.json()
    assert body["confidence"] == "full"
    assert 0 <= body["overall_score"] <= 100
    assert isinstance(body["strengths"], list) and body["strengths"]
    assert isinstance(body["synastry_aspects"], list)


def test_compatibility_report_has_partial_confidence_when_partner_birth_time_unknown(client):
    headers = auth_headers()
    client.put("/api/v1/me/profile", headers=headers, json=FULL_BIRTH_PROFILE_PAYLOAD)
    client.post("/api/v1/subscription/dev-set", headers=headers, json={"is_premium": True})
    partner = _create_partner(client, headers)  # no birth time

    response = client.post(f"/api/v1/compatibility/{partner['id']}", headers=headers)
    assert response.status_code == 200
    assert response.json()["confidence"] == "partial"


def test_regenerating_compatibility_report_updates_same_row(client, db_session):
    from app.models.compatibility import CompatibilityReport

    headers = auth_headers()
    client.put("/api/v1/me/profile", headers=headers, json=FULL_BIRTH_PROFILE_PAYLOAD)
    client.post("/api/v1/subscription/dev-set", headers=headers, json={"is_premium": True})
    partner = _create_partner(client, headers)

    client.post(f"/api/v1/compatibility/{partner['id']}", headers=headers)
    client.post(f"/api/v1/compatibility/{partner['id']}", headers=headers)

    assert db_session.query(CompatibilityReport).count() == 1
