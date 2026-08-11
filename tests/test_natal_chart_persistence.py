from app.models.natal_chart import NatalChart, NatalPlanet
from tests.conftest import FULL_BIRTH_PROFILE_PAYLOAD, auth_headers


def test_saving_profile_persists_natal_chart_with_ten_planets(client, db_session):
    headers = auth_headers()
    response = client.put("/api/v1/me/profile", headers=headers, json=FULL_BIRTH_PROFILE_PAYLOAD)
    assert response.status_code == 200

    chart_response = client.get("/api/v1/me/natal-chart", headers=headers)
    assert chart_response.status_code == 200
    body = chart_response.json()
    assert len(body["planets"]) == 10
    assert body["ascendant_sign"] is not None
    assert body["personalization_confidence"] == "full"

    assert db_session.query(NatalChart).count() == 1
    assert db_session.query(NatalPlanet).count() == 10


def test_recalculating_natal_chart_updates_same_row_not_a_new_one(client, db_session):
    headers = auth_headers()
    client.put("/api/v1/me/profile", headers=headers, json=FULL_BIRTH_PROFILE_PAYLOAD)
    first_chart_id = db_session.query(NatalChart).one().id

    changed_payload = dict(FULL_BIRTH_PROFILE_PAYLOAD, birth_date="1990-02-02")
    response = client.put("/api/v1/me/profile", headers=headers, json=changed_payload)
    assert response.status_code == 200

    assert db_session.query(NatalChart).count() == 1
    assert db_session.query(NatalChart).one().id == first_chart_id
    # Sun sign must reflect the *new* birth date, not the old one.
    assert response.json()["profile"]["zodiac_sign"] == "aquarius"
