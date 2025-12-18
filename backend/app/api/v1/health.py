"""
TravelSafe AI - Health API v1

Health data and medical facility endpoints.
"""

from fastapi import APIRouter, Query, HTTPException
from datetime import datetime, timezone
from typing import List, Optional

from app.integrations.health import (
    HealthIntelligenceService,
    WHODiseaseOutbreakIntegration,
    CDCTravelHealthIntegration,
    MedicalFacilityService
)

router = APIRouter()


@router.get("/profile/{country}")
async def get_health_profile(country: str):
    """
    Get comprehensive health profile for a destination.
    
    Includes:
    - Overall risk assessment
    - Active disease outbreaks
    - Vaccination requirements
    - Medical infrastructure quality
    """
    service = HealthIntelligenceService()
    
    try:
        profile = await service.get_destination_profile(country)
        return profile.to_dict()
    finally:
        await service.close()


@router.get("/alerts")
async def get_health_alerts(
    country: str = Query(None, description="Filter by country"),
    min_level: int = Query(1, ge=1, le=5, description="Minimum risk level")
):
    """
    Get active health alerts from WHO and CDC.
    
    Sources:
    - WHO Disease Outbreak News
    - CDC Travel Health Notices
    """
    service = HealthIntelligenceService()
    
    try:
        countries = [country] if country else None
        alerts = await service.get_active_alerts(countries=countries)
        
        # Filter by level
        alerts = [a for a in alerts if a.risk_level.value >= min_level]
        
        return {
            "count": len(alerts),
            "alerts": [a.to_dict() for a in alerts],
            "sources": ["WHO", "CDC"]
        }
    finally:
        await service.close()


@router.get("/outbreaks")
async def get_disease_outbreaks(
    country: str = Query(None),
    disease: str = Query(None)
):
    """
    Get current disease outbreaks from WHO.
    """
    who = WHODiseaseOutbreakIntegration()
    
    try:
        countries = [country] if country else None
        alerts = await who.fetch_alerts(countries=countries)
        
        if disease:
            alerts = [a for a in alerts if disease.lower() in (a.disease_name or "").lower()]
        
        return {
            "count": len(alerts),
            "outbreaks": [a.to_dict() for a in alerts],
            "source": "WHO Disease Outbreak News"
        }
    finally:
        await who.close()


@router.get("/vaccinations/{country}")
async def get_vaccination_requirements(country: str):
    """
    Get vaccination requirements and recommendations for a country.
    """
    cdc = CDCTravelHealthIntegration()
    
    try:
        health_info = await cdc.get_destination_health(country)
        return health_info
    finally:
        await cdc.close()


@router.get("/facilities")
async def search_medical_facilities(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"),
    radius_km: float = Query(10, description="Search radius"),
    type: str = Query("hospital", description="Facility type")
):
    """
    Search for medical facilities near a location.
    
    Types: hospital, clinic, pharmacy, dentist
    """
    service = MedicalFacilityService()
    
    try:
        types = [type] if type != "all" else None
        results = await service.search_nearby(lat, lng, radius_km, types)
        
        return {
            "count": len(results),
            "facilities": [
                {
                    **r.facility.to_dict(),
                    "distance_km": r.distance_km
                }
                for r in results
            ]
        }
    finally:
        await service.close()


@router.get("/facilities/emergency")
async def get_emergency_facilities(
    lat: float = Query(...),
    lng: float = Query(...),
    radius_km: float = Query(25)
):
    """
    Get hospitals with emergency services near location.
    """
    service = MedicalFacilityService()
    
    try:
        results = await service.get_emergency_facilities(lat, lng, radius_km)
        
        return {
            "count": len(results),
            "emergency_facilities": [
                {
                    **r.facility.to_dict(),
                    "distance_km": r.distance_km
                }
                for r in results
            ]
        }
    finally:
        await service.close()


@router.get("/stats")
async def get_health_stats():
    """
    Get health integration statistics.
    """
    service = HealthIntelligenceService()
    
    try:
        return service.get_stats()
    finally:
        await service.close()
