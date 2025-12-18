"""
TravelSafe AI - Safety Scoring API v1

Endpoints for safety score calculations at multiple geographic levels.
"""

from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List
from datetime import datetime, timezone
from pydantic import BaseModel

from app.scoring import (
    GeographicResolutionSystem,
    ScoreAggregationService,
    GeoLocation,
    TimeContext,
    UserProfile,
    RiskCategory
)

router = APIRouter()


class ScoreRequest(BaseModel):
    """Request body for score calculation."""
    latitude: float
    longitude: float
    country_code: Optional[str] = None
    city: Optional[str] = None
    resolution: str = "auto"  # auto, country, city, neighborhood, point
    
    # Time context (optional)
    target_time: Optional[datetime] = None
    is_nighttime: Optional[bool] = None
    
    # User profile (optional for personalization)
    travel_party_size: int = 1
    gender: Optional[str] = None
    age_range: Optional[str] = None
    medical_conditions: List[str] = []


class CategoryWeights(BaseModel):
    """Custom category weights."""
    violent_crime: float = 0.25
    petty_crime: float = 0.20
    health: float = 0.15
    natural_disaster: float = 0.10
    political_stability: float = 0.15
    infrastructure: float = 0.05
    scams: float = 0.10


@router.get("/point")
async def get_point_score(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"),
    country_code: Optional[str] = Query(None),
    nighttime: bool = Query(False, description="Is it nighttime?"),
    personalize: bool = Query(False),
    party_size: int = Query(1),
    gender: Optional[str] = Query(None)
):
    """
    Get safety score for a specific point/coordinate.
    
    Returns overall score 0-100 (higher = safer) with category breakdowns.
    """
    system = GeographicResolutionSystem()
    
    location = GeoLocation(
        latitude=lat,
        longitude=lng,
        country_code=country_code
    )
    
    time_context = TimeContext(is_nighttime=nighttime)
    
    user_profile = None
    if personalize:
        user_profile = UserProfile(
            travel_party_size=party_size,
            gender=gender
        )
    
    score = await system.get_score(
        location=location,
        resolution="point",
        time_context=time_context,
        user_profile=user_profile
    )
    
    return score.to_dict()


@router.get("/country/{country_code}")
async def get_country_score(country_code: str):
    """
    Get country-level safety score.
    
    Aggregated score for the entire country.
    """
    system = GeographicResolutionSystem()
    
    score = await system.get_country_score(country_code.upper())
    
    return score.to_dict()


@router.get("/city")
async def get_city_score(
    city: str = Query(..., description="City name"),
    country_code: str = Query(..., description="Country code"),
    nighttime: bool = Query(False)
):
    """
    Get city-level safety score.
    """
    system = GeographicResolutionSystem()
    
    time_context = TimeContext(is_nighttime=nighttime)
    
    score = await system.get_city_score(city, country_code, time_context)
    
    return score.to_dict()


@router.post("/calculate")
async def calculate_score(request: ScoreRequest):
    """
    Calculate comprehensive safety score with full customization.
    
    Supports:
    - Multiple resolution levels
    - Temporal adjustments (nighttime, events)
    - Personal risk adjustments (solo traveler, gender, age, medical)
    """
    system = GeographicResolutionSystem()
    
    location = GeoLocation(
        latitude=request.latitude,
        longitude=request.longitude,
        country_code=request.country_code,
        city=request.city
    )
    
    time_context = TimeContext(
        target_time=request.target_time or datetime.now(timezone.utc),
        is_nighttime=request.is_nighttime or False
    )
    
    user_profile = None
    if request.travel_party_size != 1 or request.gender or request.age_range or request.medical_conditions:
        user_profile = UserProfile(
            travel_party_size=request.travel_party_size,
            gender=request.gender,
            age_range=request.age_range,
            medical_conditions=request.medical_conditions
        )
    
    score = await system.get_score(
        location=location,
        resolution=request.resolution,
        time_context=time_context,
        user_profile=user_profile
    )
    
    return score.to_dict()


@router.get("/categories/{category}")
async def get_category_score(
    category: str,
    lat: float = Query(...),
    lng: float = Query(...),
    country_code: Optional[str] = Query(None)
):
    """
    Get score for a specific risk category.
    
    Categories: violent_crime, petty_crime, health, natural_disaster, 
    political_stability, infrastructure, scams
    """
    try:
        risk_category = RiskCategory(category)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid category. Choose from: {[c.value for c in RiskCategory]}"
        )
    
    aggregator = ScoreAggregationService()
    
    location = GeoLocation(
        latitude=lat,
        longitude=lng,
        country_code=country_code
    )
    
    scorer = aggregator.scorers.get(risk_category)
    if not scorer:
        raise HTTPException(status_code=404, detail="Category scorer not found")
    
    score = await scorer.calculate_score(location)
    
    return score.to_dict()


@router.post("/weights")
async def set_category_weights(weights: CategoryWeights):
    """
    Preview score with custom category weights.
    
    Weights will be normalized to sum to 1.0.
    """
    custom_weights = {
        RiskCategory.VIOLENT_CRIME: weights.violent_crime,
        RiskCategory.PETTY_CRIME: weights.petty_crime,
        RiskCategory.HEALTH: weights.health,
        RiskCategory.NATURAL_DISASTER: weights.natural_disaster,
        RiskCategory.POLITICAL_STABILITY: weights.political_stability,
        RiskCategory.INFRASTRUCTURE: weights.infrastructure,
        RiskCategory.SCAMS: weights.scams,
    }
    
    # Normalize
    total = sum(custom_weights.values())
    normalized = {k: v/total for k, v in custom_weights.items()}
    
    return {
        "message": "Weights accepted",
        "normalized_weights": {k.value: round(v, 3) for k, v in normalized.items()}
    }


@router.get("/compare")
async def compare_locations(
    locations: str = Query(..., description="Comma-separated lat,lng pairs: lat1,lng1;lat2,lng2")
):
    """
    Compare safety scores for multiple locations.
    """
    system = GeographicResolutionSystem()
    
    pairs = locations.split(";")
    results = []
    
    for pair in pairs[:5]:  # Limit to 5 locations
        try:
            lat, lng = map(float, pair.split(","))
            location = GeoLocation(latitude=lat, longitude=lng)
            score = await system.get_score(location, resolution="point")
            
            results.append({
                "lat": lat,
                "lng": lng,
                "overall_score": score.overall_score,
                "safety_level": score.to_dict()["safety_level"]
            })
        except Exception as e:
            results.append({
                "lat": pair,
                "error": str(e)
            })
    
    # Sort by score (safest first)
    results.sort(key=lambda x: x.get("overall_score", 0), reverse=True)
    
    return {"comparisons": results}


@router.get("/explainability")
async def explain_score(
    lat: float = Query(...),
    lng: float = Query(...),
    country_code: Optional[str] = Query(None)
):
    """
    Get detailed explainability for a safety score.
    
    Shows all contributing factors and their impact.
    """
    system = GeographicResolutionSystem()
    
    location = GeoLocation(latitude=lat, longitude=lng, country_code=country_code)
    score = await system.get_score(location, resolution="point")
    
    # Build detailed explanation
    explanation = {
        "location": {"lat": lat, "lng": lng},
        "overall_score": score.overall_score,
        "safety_level": score.to_dict()["safety_level"],
        "confidence": score.overall_confidence.value,
        "categories": {},
        "all_factors": []
    }
    
    for cat, cat_score in score.category_scores.items():
        explanation["categories"][cat.value] = {
            "score": cat_score.score,
            "confidence": cat_score.confidence.value,
            "data_freshness_hours": cat_score.data_freshness.total_seconds() / 3600,
            "factors": [f.to_dict() for f in cat_score.factors]
        }
        
        for factor in cat_score.factors:
            explanation["all_factors"].append({
                "category": cat.value,
                **factor.to_dict()
            })
    
    # Sort factors by impact
    explanation["all_factors"].sort(key=lambda x: abs(x["impact"]), reverse=True)
    
    return explanation
