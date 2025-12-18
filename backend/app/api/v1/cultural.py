"""
TravelSafe AI - Cultural Intelligence API v1

Endpoints for cultural guidance and emergency phrases.
"""

from fastapi import APIRouter, Query, HTTPException
from typing import Optional, List
from datetime import datetime, timezone
from pydantic import BaseModel

from app.cultural import (
    CulturalSearchService,
    CulturalQAService,
    ProactiveGuidanceService,
    CulturalBriefingService,
    EmergencyPhraseService,
    ContentContributionService,
    get_seed_content,
    CULTURAL_TOPICS,
    SeverityLevel
)

router = APIRouter()

# Initialize services
search_service = CulturalSearchService()
qa_service = CulturalQAService(search_service)
proactive_service = ProactiveGuidanceService(search_service)
briefing_service = CulturalBriefingService(search_service)
phrase_service = EmergencyPhraseService()
contribution_service = ContentContributionService()


# Request/Response models
class QuestionRequest(BaseModel):
    question: str
    country_code: Optional[str] = None
    home_country: Optional[str] = None


class ContributionRequest(BaseModel):
    contributor_id: str
    contribution_type: str  # addition, correction, update
    country_code: str
    topic_key: str
    title: str
    content: str
    existing_content_id: Optional[str] = None


# Startup: Index seed content
async def index_seed_content():
    """Index seed content on startup."""
    content_list = get_seed_content()
    for content in content_list:
        await search_service.index_content(content)


# ============================================================================
# Topics & Content
# ============================================================================

@router.get("/topics")
async def get_topics():
    """Get all cultural topics."""
    return {
        "topics": [topic.to_dict() for topic in CULTURAL_TOPICS]
    }


@router.get("/content/{country_code}")
async def get_country_content(
    country_code: str,
    topic: Optional[str] = Query(None)
):
    """Get cultural content for a country."""
    results = await search_service.search(
        query=topic or "cultural guidance",
        country_code=country_code.upper(),
        topic_key=topic,
        max_results=20
    )
    
    return {
        "country_code": country_code.upper(),
        "results": results
    }


# ============================================================================
# Search & Q&A
# ============================================================================

@router.get("/search")
async def search_cultural_content(
    q: str = Query(..., min_length=3),
    country: Optional[str] = Query(None),
    topic: Optional[str] = Query(None)
):
    """Search cultural content with semantic matching."""
    results = await search_service.search(
        query=q,
        country_code=country.upper() if country else None,
        topic_key=topic,
        max_results=10
    )
    
    return {
        "query": q,
        "results": results,
        "count": len(results)
    }


@router.post("/ask")
async def ask_cultural_question(request: QuestionRequest):
    """
    Ask a cultural question and get an AI-powered answer.
    
    Example questions:
    - "Is it safe to be gay in Dubai?"
    - "What should women wear in Saudi Arabia?"
    - "Can I take photos at temples in India?"
    """
    response = await qa_service.ask(
        question=request.question,
        country_code=request.country_code.upper() if request.country_code else None,
        user_context={"home_country": request.home_country} if request.home_country else None
    )
    
    return response


@router.get("/qa/stats")
async def get_qa_stats():
    """Get Q&A service statistics."""
    return qa_service.get_interaction_stats()


# ============================================================================
# Proactive Guidance
# ============================================================================

@router.get("/guidance/entry/{country_code}")
async def get_entry_guidance(
    country_code: str,
    user_id: str = Query("anonymous")
):
    """Get proactive guidance when entering a country."""
    cards = await proactive_service.on_country_entry(
        user_id=user_id,
        country_code=country_code.upper()
    )
    
    return {
        "country_code": country_code.upper(),
        "cards": [
            {
                "id": card.id,
                "title": card.title,
                "summary": card.summary,
                "severity": card.severity.value,
                "icon": card.icon,
                "priority": card.priority,
                "dismissable": card.dismissable
            }
            for card in cards
        ]
    }


@router.get("/guidance/poi")
async def get_poi_guidance(
    country_code: str = Query(...),
    poi_type: str = Query(...),
    user_id: str = Query("anonymous")
):
    """Get guidance when approaching a POI."""
    cards = await proactive_service.on_poi_approach(
        user_id=user_id,
        country_code=country_code.upper(),
        poi_type=poi_type
    )
    
    return {"cards": [
        {"id": card.id, "title": card.title, "summary": card.summary, "icon": card.icon}
        for card in cards
    ]}


@router.post("/guidance/dismiss")
async def dismiss_guidance_card(
    user_id: str,
    card_id: str
):
    """Dismiss a guidance card for a user."""
    proactive_service.dismiss_card(user_id, card_id)
    return {"status": "dismissed"}


# ============================================================================
# Briefings
# ============================================================================

@router.get("/briefing/{country_code}")
async def get_cultural_briefing(
    country_code: str,
    format: str = Query("json", regex="^(json|markdown)$"),
    include_phrases: bool = Query(True)
):
    """
    Generate comprehensive cultural briefing for trip preparation.
    """
    briefing = await briefing_service.generate_briefing(
        country_code=country_code.upper(),
        include_phrases=include_phrases
    )
    
    if format == "markdown":
        return {
            "format": "markdown",
            "content": briefing_service.format_as_document(briefing)
        }
    
    return briefing


@router.get("/briefing/{country_code}/critical")
async def get_critical_alerts(country_code: str):
    """Get only critical safety alerts for a country."""
    briefing = await briefing_service.generate_briefing(
        country_code=country_code.upper(),
        include_phrases=False
    )
    
    return {
        "country_code": country_code.upper(),
        "critical_alerts": briefing.get("critical_alerts", [])
    }


# ============================================================================
# Emergency Phrases
# ============================================================================

@router.get("/phrases/{country_code}")
async def get_emergency_phrases(
    country_code: str,
    category: Optional[str] = Query(None)
):
    """Get emergency phrases for a country."""
    return phrase_service.get_phrases_for_country(
        country_code.upper(),
        category=category
    )


@router.get("/phrases/{country_code}/quick")
async def get_quick_access_phrases(country_code: str):
    """Get quick-access emergency phrases for one-tap use."""
    return {
        "phrases": phrase_service.get_quick_access_phrases(country_code.upper())
    }


@router.get("/phrases/{country_code}/card")
async def get_phrase_card(
    country_code: str,
    format: str = Query("text", regex="^(text|html)$")
):
    """Get downloadable phrase card."""
    card = phrase_service.get_phrase_card(country_code.upper(), format)
    
    return {
        "format": format,
        "content": card
    }


@router.get("/phrases/search")
async def search_phrases(
    q: str = Query(...),
    country: Optional[str] = Query(None)
):
    """Search for a phrase by meaning."""
    results = phrase_service.search_phrase(
        q,
        country_code=country.upper() if country else None
    )
    return {"results": results}


# ============================================================================
# Contributions
# ============================================================================

@router.post("/contributions/submit")
async def submit_contribution(request: ContributionRequest):
    """Submit a cultural content contribution."""
    try:
        contribution = await contribution_service.submit_contribution(
            contributor_id=request.contributor_id,
            contribution_type=request.contribution_type,
            country_code=request.country_code.upper(),
            topic_key=request.topic_key,
            title=request.title,
            content=request.content,
            existing_content_id=request.existing_content_id
        )
        
        return {
            "contribution_id": contribution.id,
            "status": contribution.status,
            "message": "Contribution submitted for review"
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/contributions/queue")
async def get_review_queue(
    limit: int = Query(20),
    country: Optional[str] = Query(None)
):
    """Get pending contributions in review queue (admin)."""
    return {
        "items": contribution_service.get_review_queue(
            limit=limit,
            country_code=country.upper() if country else None
        )
    }


# ============================================================================
# Statistics
# ============================================================================

@router.get("/stats")
async def get_cultural_stats():
    """Get cultural module statistics."""
    return {
        "search": search_service.get_stats(),
        "qa": qa_service.get_interaction_stats(),
        "content_gaps": search_service.get_content_gaps()[:10]
    }
