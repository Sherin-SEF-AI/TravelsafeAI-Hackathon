"""
TravelSafe AI - Environment API v1

Environmental hazards and disaster alerts.
"""

from fastapi import APIRouter, Query, HTTPException
from datetime import datetime, timezone
from typing import List, Optional

from app.integrations.environment import (
    USGSEarthquakeIntegration,
    NOAAWeatherIntegration,
    GDACSIntegration,
    AirQualityIntegration,
    HazardSeverity
)

router = APIRouter()


@router.get("/earthquakes")
async def get_earthquakes(
    min_magnitude: float = Query(4.0, description="Minimum magnitude"),
    timeframe: str = Query("day", description="hour, day, week"),
    lat: float = Query(None),
    lng: float = Query(None),
    radius_km: float = Query(500)
):
    """
    Get recent earthquakes from USGS.
    
    Filtered by magnitude (default 4.0+) for safety relevance.
    """
    usgs = USGSEarthquakeIntegration(min_magnitude=min_magnitude)
    
    try:
        if lat and lng:
            alerts = await usgs.fetch_near_location(lat, lng, radius_km, timeframe)
        else:
            alerts = await usgs.fetch_alerts(timeframe=timeframe)
        
        return {
            "count": len(alerts),
            "timeframe": timeframe,
            "min_magnitude": min_magnitude,
            "earthquakes": [a.to_dict() for a in alerts]
        }
    finally:
        await usgs.close()


@router.get("/weather")
async def get_weather_alerts(
    state: str = Query(None, description="US state code (e.g., CA, FL)"),
    lat: float = Query(None),
    lng: float = Query(None)
):
    """
    Get active weather alerts from NOAA.
    
    Includes hurricanes, tornadoes, severe storms, floods, etc.
    """
    noaa = NOAAWeatherIntegration()
    
    try:
        if lat and lng:
            alerts = await noaa.fetch_by_point(lat, lng)
        else:
            alerts = await noaa.fetch_alerts(state=state)
        
        return {
            "count": len(alerts),
            "alerts": [a.to_dict() for a in alerts],
            "source": "NOAA Weather Service"
        }
    finally:
        await noaa.close()


@router.get("/disasters")
async def get_global_disasters(
    event_type: str = Query("all", description="all, earthquakes, cyclones, floods, volcanoes"),
    min_severity: int = Query(1, ge=1, le=5)
):
    """
    Get global disaster alerts from GDACS.
    
    Provides coordinated information on major disasters worldwide.
    """
    gdacs = GDACSIntegration()
    
    try:
        severity = HazardSeverity(min_severity)
        alerts = await gdacs.fetch_alerts(
            event_type=event_type,
            min_severity=severity
        )
        
        return {
            "count": len(alerts),
            "event_type": event_type,
            "alerts": [a.to_dict() for a in alerts],
            "source": "GDACS"
        }
    finally:
        await gdacs.close()


@router.get("/air-quality")
async def get_air_quality(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"),
    radius_km: float = Query(25)
):
    """
    Get air quality index (AQI) for a location.
    
    Returns AQI value, health level, and guidance.
    """
    aq = AirQualityIntegration()
    
    try:
        result = await aq.get_air_quality(lat, lng, radius_km)
        return result
    finally:
        await aq.close()


@router.get("/air-quality/city/{city}")
async def get_city_air_quality(city: str, country: str = Query("US")):
    """
    Get air quality for a city.
    """
    aq = AirQualityIntegration()
    
    try:
        result = await aq.get_city_air_quality(city, country)
        return result
    finally:
        await aq.close()


@router.get("/hazards")
async def get_all_hazards(
    lat: float = Query(...),
    lng: float = Query(...),
    radius_km: float = Query(500)
):
    """
    Get all environmental hazards near a location.
    
    Aggregates earthquakes, weather, and air quality.
    """
    results = {
        "location": {"lat": lat, "lng": lng},
        "radius_km": radius_km,
        "hazards": []
    }
    
    # Earthquakes
    usgs = USGSEarthquakeIntegration()
    try:
        earthquakes = await usgs.fetch_near_location(lat, lng, radius_km, "week")
        for eq in earthquakes[:5]:
            results["hazards"].append({
                "type": "earthquake",
                **eq.to_dict()
            })
    finally:
        await usgs.close()
    
    # Air Quality
    aq = AirQualityIntegration()
    try:
        air = await aq.get_air_quality(lat, lng)
        if air and air.get("aqi", 0) > 100:  # Only include if unhealthy
            results["hazards"].append({
                "type": "air_quality",
                **air
            })
    finally:
        await aq.close()
    
    results["count"] = len(results["hazards"])
    
    return results
