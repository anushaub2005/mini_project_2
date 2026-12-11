"""Analytics routes."""

from fastapi import APIRouter

from app.models.schemas import AnalyticsResponse
from app.services.analytics_service import get_analytics

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])


@router.get("", response_model=AnalyticsResponse)
def fetch_analytics():
    return get_analytics()
