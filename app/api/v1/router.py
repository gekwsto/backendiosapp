from fastapi import APIRouter

from app.api.v1.endpoints import (
    compatibility,
    forecast,
    health,
    horoscope,
    natal_chart,
    partners,
    profile,
    subscription,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(horoscope.router, tags=["horoscope"])
api_router.include_router(profile.router, tags=["profile"])
api_router.include_router(natal_chart.router, tags=["natal-chart"])
api_router.include_router(forecast.router, tags=["forecast"])
api_router.include_router(partners.router, tags=["partners"])
api_router.include_router(compatibility.router, tags=["compatibility"])
api_router.include_router(subscription.router, tags=["subscription"])
