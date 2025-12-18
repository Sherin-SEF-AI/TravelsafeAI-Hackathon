"""
TravelSafe AI - Advisories API v1

Government travel advisory endpoints with aggregated data.
"""

from fastapi import APIRouter, Query, HTTPException
from datetime import datetime, timezone, timedelta
from typing import List, Optional

from app.integrations.advisories import (
    AdvisoryAggregationService,
    AggregatedAdvisory
)

router = APIRouter()

# Singleton aggregation service
_aggregation_service: Optional[AdvisoryAggregationService] = None


def get_aggregation_service() -> AdvisoryAggregationService:
    """Get or create aggregation service."""
    global _aggregation_service
    if _aggregation_service is None:
        _aggregation_service = AdvisoryAggregationService()
    return _aggregation_service


@router.get("/")
async def list_all_advisories(
    min_level: int = Query(1, ge=1, le=4, description="Minimum risk level to return"),
    source: str = Query(None, description="Filter by source country (US, GB, AU, CA)")
):
    """
    Get all aggregated travel advisories.
    
    Returns advisories from all 4 government sources:
    - US State Department
    - UK FCDO
    - Australian Smartraveller
    - Canadian Government
    
    Advisories are aggregated with weighted averaging and consensus analysis.
    """
    service = get_aggregation_service()
    
    aggregated = await service.fetch_all_aggregated()
    
    # Filter by level
    results = [
        adv.to_dict() for adv in aggregated.values()
        if adv.composite_risk_category.value >= min_level
    ]
    
    # Filter by source if specified
    if source:
        results = [r for r in results if source.upper() in r.get("sources", [])]
    
    # Sort by risk level descending
    results.sort(key=lambda x: x.get("composite_risk", 0), reverse=True)
    
    return {
        "count": len(results),
        "sources": ["US", "GB", "AU", "CA"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "advisories": results
    }


@router.get("/country/{country_code}")
async def get_country_advisory(country_code: str):
    """
    Get aggregated advisory for a specific country.
    
    Returns:
    - Composite risk level (weighted average from all sources)
    - Individual advisories from each government
    - Consensus analysis
    - Severe warnings highlighted
    """
    service = get_aggregation_service()
    
    advisory = await service.get_aggregated_advisory(country_code.upper())
    
    if not advisory:
        raise HTTPException(status_code=404, detail=f"No advisories found for {country_code}")
    
    return advisory.to_dict()


@router.get("/high-risk")
async def get_high_risk_destinations():
    """
    Get all destinations with Level 3+ advisories (Reconsider Travel / Do Not Travel).
    
    Useful for trip validation and safety alerts.
    """
    service = get_aggregation_service()
    
    aggregated = await service.fetch_all_aggregated()
    
    high_risk = [
        adv.to_dict() for adv in aggregated.values()
        if adv.composite_risk_category.value >= 3
    ]
    
    high_risk.sort(key=lambda x: x.get("composite_risk", 0), reverse=True)
    
    return {
        "count": len(high_risk),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "destinations": high_risk
    }


@router.get("/conflicts")
async def get_advisory_conflicts():
    """
    Get countries where government sources disagree significantly.
    
    Useful for identifying nuanced situations where different governments
    have different assessments.
    """
    service = get_aggregation_service()
    
    aggregated = await service.fetch_all_aggregated()
    
    conflicts = [
        adv.to_dict() for adv in aggregated.values()
        if not adv.is_consensus and adv.level_variance > 0.5
    ]
    
    conflicts.sort(key=lambda x: x.get("level_variance", 0), reverse=True)
    
    return {
        "count": len(conflicts),
        "description": "Countries where government sources have significantly different assessments",
        "conflicts": conflicts
    }


@router.get("/by-category/{category}")
async def get_advisories_by_risk_category(
    category: str,
    min_level: int = Query(1, ge=1, le=4)
):
    """
    Get advisories filtered by risk category.
    
    Categories: crime, terrorism, civil_unrest, health, natural_disaster,
    kidnapping, armed_conflict, political_instability
    """
    service = get_aggregation_service()
    
    aggregated = await service.fetch_all_aggregated()
    
    results = []
    for adv in aggregated.values():
        if adv.composite_risk_category.value >= min_level:
            categories = [c.value for c in adv.all_risk_categories]
            if category.lower() in categories:
                results.append(adv.to_dict())
    
    results.sort(key=lambda x: x.get("composite_risk", 0), reverse=True)
    
    return {
        "category": category,
        "count": len(results),
        "advisories": results
    }


@router.get("/stats")
async def get_advisory_stats():
    """
    Get statistics about the advisory integration system.
    
    Includes fetch counts, cache status, and per-source statistics.
    """
    service = get_aggregation_service()
    
    return service.get_stats()


@router.post("/refresh")
async def refresh_advisories():
    """
    Force refresh of all advisory data (bypasses cache).
    
    Use sparingly to avoid rate limiting.
    """
    service = get_aggregation_service()
    
    aggregated = await service.fetch_all_aggregated(use_cache=False)
    
    return {
        "status": "refreshed",
        "countries": len(aggregated),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
