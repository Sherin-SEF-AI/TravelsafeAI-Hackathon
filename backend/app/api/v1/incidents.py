"""
TravelSafe AI - Incidents API v1

Crime and incident data endpoints.
"""

from fastapi import APIRouter, Query, HTTPException
from datetime import datetime, timezone, timedelta
from typing import List, Optional

from app.integrations.incidents import (
    IncidentPipelineOrchestrator,
    ACLEDIntegration,
    NewsIncidentDetector,
    IncidentCorrelationEngine
)
from app.integrations.incidents.city_data import (
    NYCCrimeDataIntegration,
    LondonCrimeDataIntegration
)

router = APIRouter()


@router.get("/")
async def get_recent_incidents(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"),
    radius_km: float = Query(50, description="Search radius in km"),
    hours: int = Query(24, description="Hours to look back"),
    min_severity: int = Query(1, ge=1, le=5)
):
    """
    Get recent incidents near a location.
    
    Aggregates from all sources: conflict data, city crime, news, social media.
    """
    # Create sources
    sources = []
    
    # ACLED for global conflicts
    acled = ACLEDIntegration()
    conflicts = await acled.fetch_incidents(
        since=datetime.now(timezone.utc) - timedelta(hours=hours)
    )
    sources.extend(conflicts)
    await acled.close()
    
    # News monitoring
    news = NewsIncidentDetector()
    news_incidents = await news.fetch_incidents(
        since=datetime.now(timezone.utc) - timedelta(hours=hours)
    )
    sources.extend(news_incidents)
    await news.close()
    
    # Filter by location and severity
    from math import radians, sin, cos, sqrt, atan2
    
    def distance_km(lat1, lon1, lat2, lon2):
        R = 6371
        lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
        dlat, dlon = lat2 - lat1, lon2 - lon1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        return R * 2 * atan2(sqrt(a), sqrt(1-a))
    
    filtered = []
    for incident in sources:
        if incident.severity.value < min_severity:
            continue
        
        if incident.location and incident.location.latitude != 0:
            dist = distance_km(lat, lng, incident.location.latitude, incident.location.longitude)
            if dist <= radius_km:
                filtered.append(incident)
        else:
            # Include incidents without precise location
            filtered.append(incident)
    
    # Sort by severity and time
    filtered.sort(key=lambda x: (x.severity.value, x.incident_time or datetime.min.replace(tzinfo=timezone.utc)), reverse=True)
    
    return {
        "count": len(filtered),
        "center": {"lat": lat, "lng": lng},
        "radius_km": radius_km,
        "hours": hours,
        "incidents": [i.to_dict() for i in filtered[:50]]
    }


@router.get("/conflicts")
async def get_conflict_data(
    country_code: str = Query(None, description="ISO country code"),
    days: int = Query(7, description="Days to look back")
):
    """
    Get armed conflict data from ACLED.
    
    Includes: battles, explosions, violence against civilians, protests, riots.
    """
    acled = ACLEDIntegration()
    
    country_codes = [country_code] if country_code else None
    
    incidents = await acled.fetch_incidents(
        since=datetime.now(timezone.utc) - timedelta(days=days),
        country_codes=country_codes
    )
    
    await acled.close()
    
    # Group by type
    by_type = {}
    for inc in incidents:
        cat = inc.category.value
        if cat not in by_type:
            by_type[cat] = []
        by_type[cat].append(inc.to_dict())
    
    return {
        "source": "ACLED",
        "count": len(incidents),
        "days": days,
        "country_filter": country_code,
        "by_category": by_type,
        "incidents": [i.to_dict() for i in incidents[:100]]
    }


@router.get("/city/{city}")
async def get_city_crime(
    city: str,
    days: int = Query(7),
    category: str = Query(None)
):
    """
    Get crime data for a specific city.
    
    Supported cities: nyc, london
    """
    city_sources = {
        "nyc": NYCCrimeDataIntegration,
        "london": LondonCrimeDataIntegration,
    }
    
    if city.lower() not in city_sources:
        raise HTTPException(status_code=404, detail=f"City not supported: {city}")
    
    source = city_sources[city.lower()]()
    
    incidents = await source.fetch_incidents(
        since=datetime.now(timezone.utc) - timedelta(days=days)
    )
    
    await source.close()
    
    # Filter by category if specified
    if category:
        incidents = [i for i in incidents if i.category.value == category]
    
    return {
        "city": city,
        "days": days,
        "count": len(incidents),
        "incidents": [i.to_dict() for i in incidents[:100]]
    }


@router.get("/news")
async def get_news_incidents(
    hours: int = Query(24),
    category: str = Query(None)
):
    """
    Get safety incidents extracted from news sources.
    """
    detector = NewsIncidentDetector()
    
    incidents = await detector.fetch_incidents(
        since=datetime.now(timezone.utc) - timedelta(hours=hours)
    )
    
    await detector.close()
    
    if category:
        incidents = [i for i in incidents if i.category.value == category]
    
    return {
        "source": "news",
        "hours": hours,
        "count": len(incidents),
        "incidents": [i.to_dict() for i in incidents]
    }


@router.get("/pipeline/stats")
async def get_pipeline_stats():
    """
    Get incident pipeline statistics.
    
    Shows source statuses, sync history, and verification stats.
    """
    pipeline = IncidentPipelineOrchestrator()
    
    stats = pipeline.get_pipeline_stats()
    
    await pipeline.close()
    
    return stats


@router.post("/pipeline/sync")
async def trigger_pipeline_sync(
    full: bool = Query(False, description="Full sync vs incremental")
):
    """
    Manually trigger pipeline sync.
    
    Use full=true for complete sync of all sources.
    """
    pipeline = IncidentPipelineOrchestrator()
    
    if full:
        metrics = await pipeline.run_full_pipeline()
    else:
        metrics = await pipeline.run_incremental()
    
    await pipeline.close()
    
    return metrics.to_dict()
