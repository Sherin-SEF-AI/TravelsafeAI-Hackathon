"""
Cultural Intelligence API Endpoints

Provides cultural safety guidance specific to each destination.
"""

from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.services.cultural.module import CulturalModule

router = APIRouter()
cultural_module = CulturalModule()


class CulturalGuide(BaseModel):
    """Cultural guidance response."""
    country: str
    region: Optional[str] = None
    dress_code: dict
    behavior: dict
    photography: dict
    religious_sites: dict
    gender_considerations: dict
    lgbtq_safety: dict
    alcohol_drugs: dict
    tipping_customs: dict
    gestures_to_avoid: List[str]
    important_phrases: List[dict]


@router.get("/guide/{country_code}")
async def get_cultural_guide(
    country_code: str,
    region: Optional[str] = Query(None, description="Specific region within country")
) -> CulturalGuide:
    """
    Get comprehensive cultural safety guide for a destination.
    
    Covers dress codes, behavior norms, and safety-relevant cultural practices.
    """
    try:
        guide = await cultural_module.get_guide(
            country_code=country_code.upper(),
            region=region
        )
        return CulturalGuide(**guide)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/context")
async def get_contextual_guidance(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"),
    context: Optional[str] = Query(None, description="Context: mosque, temple, market, nightlife")
):
    """
    Get context-aware cultural guidance based on location.
    
    Automatically surfaces relevant guidance when near religious sites,
    markets, nightlife districts, etc.
    """
    guidance = await cultural_module.get_contextual_guidance(
        latitude=lat,
        longitude=lng,
        context=context
    )
    return {
        "location": {"lat": lat, "lng": lng},
        "context": context,
        "guidance": guidance,
        "timestamp": datetime.utcnow()
    }


@router.post("/query")
async def query_cultural_info(
    question: str,
    country_code: Optional[str] = None
):
    """
    Natural language cultural safety query.
    
    Ask questions like "Can I wear shorts in Saudi Arabia?" or
    "Is it safe to be openly gay in Singapore?"
    """
    answer = await cultural_module.answer_query(
        question=question,
        country_code=country_code
    )
    return {
        "question": question,
        "answer": answer["response"],
        "sources": answer.get("sources", []),
        "confidence": answer.get("confidence", 0.8)
    }


@router.get("/holidays/{country_code}")
async def get_local_holidays(
    country_code: str,
    year: Optional[int] = None
):
    """
    Get local holidays and their impact on travelers.
    
    Includes behavioral expectations during religious observances.
    """
    holidays = await cultural_module.get_holidays(
        country_code=country_code.upper(),
        year=year or datetime.now().year
    )
    return {
        "country_code": country_code.upper(),
        "year": year or datetime.now().year,
        "holidays": holidays
    }
