"""
Safety Scoring API Endpoints

Provides real-time safety scores for locations with multi-factor analysis.
"""

from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.services.safety.engine import SafetyEngine

router = APIRouter()
safety_engine = SafetyEngine()


class SafetyScoreResponse(BaseModel):
    """Safety score response model."""
    location: str
    country: str
    latitude: float
    longitude: float
    overall_score: int
    risk_level: str  # low, moderate, high, critical
    scores: dict  # Category-specific scores
    factors: List[dict]  # Contributing factors
    temporal_adjustment: Optional[dict] = None
    last_updated: datetime


class LocationRequest(BaseModel):
    """Location request for safety scoring."""
    latitude: float
    longitude: float
    include_temporal: bool = True


@router.get("/score")
async def get_safety_score(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"),
    country: Optional[str] = Query(None, description="Country code (ISO 3166-1 alpha-2)"),
    city: Optional[str] = Query(None, description="City name")
) -> SafetyScoreResponse:
    """
    Get real-time safety score for a location.
    
    Returns an overall safety index (0-100) plus category breakdowns.
    """
    try:
        result = await safety_engine.get_safety_score(
            latitude=lat,
            longitude=lng,
            country_code=country,
            city=city
        )
        return SafetyScoreResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/score/{country_code}")
async def get_country_safety(country_code: str) -> SafetyScoreResponse:
    """Get safety score for an entire country."""
    try:
        result = await safety_engine.get_country_score(country_code.upper())
        return SafetyScoreResponse(**result)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/advisories/{country_code}")
async def get_travel_advisories(country_code: str):
    """
    Get travel advisories from multiple government sources.
    
    Aggregates data from US State Dept, UK FCDO, and Australian Smartraveller.
    """
    advisories = await safety_engine.get_advisories(country_code.upper())
    return {
        "country_code": country_code.upper(),
        "advisories": advisories,
        "last_updated": datetime.utcnow()
    }


@router.get("/incidents")
async def get_nearby_incidents(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"),
    radius_km: float = Query(10, description="Search radius in kilometers"),
    limit: int = Query(50, description="Maximum incidents to return")
):
    """Get recent safety incidents near a location."""
    incidents = await safety_engine.get_nearby_incidents(
        latitude=lat,
        longitude=lng,
        radius_km=radius_km,
        limit=limit
    )
    return {
        "center": {"lat": lat, "lng": lng},
        "radius_km": radius_km,
        "incidents": incidents,
        "count": len(incidents)
    }


@router.get("/zones")
async def get_safety_zones(
    lat: float = Query(..., description="Center latitude"),
    lng: float = Query(..., description="Center longitude"),
    radius_km: float = Query(5, description="Search radius in kilometers")
):
    """
    Get safety zone overlays for map display.
    
    Returns GeoJSON features with safety scoring for visualization.
    """
    zones = await safety_engine.get_safety_zones(
        latitude=lat,
        longitude=lng,
        radius_km=radius_km
    )
    return {
        "type": "FeatureCollection",
        "features": zones
    }
