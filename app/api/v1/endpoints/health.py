from fastapi import APIRouter

router = APIRouter()


@router.get("/health", summary="Liveness/readiness check")
def health() -> dict:
    return {"status": "ok"}
