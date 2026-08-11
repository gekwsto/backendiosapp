"""Manual end-to-end smoke test against an in-process TestClient + SQLite.
Not part of the pytest suite (uses a throwaway file DB) — run directly:
    python scripts/smoke_test.py
"""

import os
import sys

os.environ.setdefault("DATABASE_URL", "sqlite:///./smoke.db")
os.environ.setdefault("ASTROLOGY_PROVIDER", "mock")
os.environ.setdefault("AI_PROVIDER", "mock")
os.environ.setdefault("GENERIC_HOROSCOPE_PROVIDER", "mock")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient  # noqa: E402

from app.db import base_all  # noqa: E402
from app.db.session import engine  # noqa: E402
from app.main import app  # noqa: E402

base_all.Base.metadata.drop_all(engine)
base_all.Base.metadata.create_all(engine)

client = TestClient(app)
headers = {"Authorization": "Bearer smoke-test-dev-user-1"}


def check(label, response, expect=200):
    ok = response.status_code == expect
    print(f"[{'OK' if ok else 'FAIL'}] {label}: {response.status_code}")
    if not ok:
        print("   ", response.text[:500])
        raise SystemExit(1)
    return response.json()


r = check("health", client.get("/health"))

r = check("free horoscope", client.get("/api/v1/horoscope/daily/leo"))
print("   summary:", r["summary"][:60])

r = check("get profile (empty)", client.get("/api/v1/me/profile", headers=headers))
assert r["profile"] is None and r["is_premium"] is False

r = check(
    "put profile",
    client.put(
        "/api/v1/me/profile",
        headers=headers,
        json={
            "birth_date": "1994-07-16",
            "birth_time": "14:30:00",
            "knows_birth_time": True,
            "birth_city": "Athens",
            "birth_country": "Greece",
            "latitude": 37.9838,
            "longitude": 23.7275,
            "timezone": "Europe/Athens",
        },
    ),
)
print("   zodiac:", r["profile"]["zodiac_sign"], "moon:", r["profile"]["moon_sign"], "asc:", r["profile"]["ascendant_sign"])
assert r["profile"]["zodiac_sign"] == "cancer"

r = check("natal chart", client.get("/api/v1/me/natal-chart", headers=headers))
assert len(r["planets"]) == 10
print("   ascendant:", r["ascendant_sign"], "planets:", len(r["planets"]), "aspects:", len(r["aspects"]))

r = check("daily forecast without premium (expect 403)", client.get("/api/v1/me/daily-forecast", headers=headers), expect=403)

r = check("dev-set premium", client.post("/api/v1/subscription/dev-set", headers=headers, json={"is_premium": True}))
assert r["is_premium"] is True

r = check("daily forecast", client.get("/api/v1/me/daily-forecast", headers=headers))
print("   scores:", {k: r[k]["score"] for k in ["love", "career", "money", "energy", "mood"]})
print("   summary:", r["summary"])
print("   lucky:", r["lucky_number"], r["lucky_color"])

r2 = check("daily forecast again (must be identical, no duplicate)", client.get("/api/v1/me/daily-forecast", headers=headers))
assert r == r2, "forecast changed between two reads on the same day!"

r = check(
    "create partner",
    client.post(
        "/api/v1/partners",
        headers=headers,
        json={
            "nickname": "A.",
            "birth_date": "1992-03-02",
            "knows_birth_time": False,
            "birth_city": "Thessaloniki",
            "birth_country": "Greece",
        },
    ),
    expect=201,
)
partner_id = r["id"]
print("   partner sign:", r["zodiac_sign"])

r = check("compatibility report", client.post(f"/api/v1/compatibility/{partner_id}", headers=headers))
print("   overall:", r["overall_score"], "confidence in report? ", r["confidence"])
print("   strengths:", r["strengths"])
print("   challenges:", r["challenges"])

print("\nALL SMOKE CHECKS PASSED")
