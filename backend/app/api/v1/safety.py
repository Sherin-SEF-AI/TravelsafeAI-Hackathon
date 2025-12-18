"""
TravelSafe AI - Safety API v1

Advanced safety scoring endpoints.
"""

from fastapi import APIRouter, Query
from datetime import datetime, timezone

from app.schemas import SafetyScoreResponse, CategoryScores, RiskFactor, TemporalAdjustment
from app.services.safety.engine import SafetyEngine

router = APIRouter()
safety_engine = SafetyEngine()


@router.get("/score", response_model=SafetyScoreResponse)
async def get_safety_score(
    lat: float = Query(..., ge=-90, le=90, description="Latitude"),
    lng: float = Query(..., ge=-180, le=180, description="Longitude"),
    country_code: str = Query(None, description="ISO 3166-1 alpha-2 country code")
):
    """
    Get comprehensive safety score for a location.
    
    Returns multi-factor safety analysis including:
    - Overall safety score (0-100)
    - Category-specific subscores
    - Risk factors with explanations
    - Time-of-day adjustments
    """
    result = await safety_engine.get_safety_score(
        latitude=lat,
        longitude=lng,
        country_code=country_code
    )
    
    return SafetyScoreResponse(
        location=result.get("location", f"{lat}, {lng}"),
        country=result.get("country", "Unknown"),
        latitude=lat,
        longitude=lng,
        overall_score=result.get("overall_score", 75),
        risk_level=result.get("risk_level", "moderate"),
        scores=CategoryScores(
            crime=result.get("scores", {}).get("crime", 75),
            health=result.get("scores", {}).get("health", 80),
            political_stability=result.get("scores", {}).get("political_stability", 75),
            infrastructure=result.get("scores", {}).get("infrastructure", 80),
            natural_disaster=result.get("scores", {}).get("natural_disaster", 85)
        ),
        factors=[
            RiskFactor(**f) for f in result.get("factors", [])
        ],
        temporal_adjustment=TemporalAdjustment(**result["temporal_adjustment"]) if result.get("temporal_adjustment") else None,
        last_updated=datetime.now(timezone.utc)
    )


@router.get("/country/{country_code}")
async def get_country_safety(country_code: str):
    """Get safety profile for an entire country."""
    result = await safety_engine.get_country_score(country_code.upper())
    return result


@router.get("/advisories")
async def get_travel_advisories(
    country_code: str = Query(None, description="Target country code"),
    issuing_country: str = Query("US", description="Issuing country code")
):
    """Get official travel advisories."""
    return await safety_engine.get_advisories(
        target_country=country_code,
        issuing_country=issuing_country
    )


@router.get("/incidents")
async def get_nearby_incidents(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(50, ge=1, le=500),
    days: int = Query(7, ge=1, le=30)
):
    """Get recent safety incidents near a location."""
    return await safety_engine.get_nearby_incidents(
        latitude=lat,
        longitude=lng,
        radius_km=radius_km,
        days=days
    )


@router.get("/zones")
async def get_safety_zones(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(10, ge=1, le=100)
):
    """Get safety zones for map visualization."""
    return await safety_engine.get_safety_zones(
        latitude=lat,
        longitude=lng,
        radius_km=radius_km
    )
