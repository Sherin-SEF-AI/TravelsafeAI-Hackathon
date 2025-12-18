"""
Scam Pattern Database API
Crowdsourced scam reports with AI-powered pattern detection
"""
from fastapi import APIRouter, Query
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime
import random
from openai import AsyncOpenAI
from app.core.config import settings

router = APIRouter(prefix="/scams", tags=["Scam Database"])

# In-memory storage for hackathon demo
SCAM_REPORTS: List[dict] = [
    {
        "id": "1",
        "type": "taxi",
        "title": "Rigged Taxi Meter in Bangkok",
        "description": "Driver claimed meter was broken and charged 5x the normal fare from airport.",
        "location": "Bangkok, Thailand",
        "country_code": "TH",
        "votes": 42,
        "verified": True,
        "timestamp": "2025-12-15T10:30:00Z"
    },
    {
        "id": "2",
        "type": "atm",
        "title": "ATM Skimmer at Tourist Area",
        "description": "Found card skimming device on ATM near Eiffel Tower. Lost $2000.",
        "location": "Paris, France",
        "country_code": "FR",
        "votes": 89,
        "verified": True,
        "timestamp": "2025-12-14T15:45:00Z"
    },
    {
        "id": "3",
        "type": "street",
        "title": "Friendship Bracelet Scam",
        "description": "People tie bracelet on your wrist then demand payment. Very aggressive near Colosseum.",
        "location": "Rome, Italy",
        "country_code": "IT",
        "votes": 156,
        "verified": True,
        "timestamp": "2025-12-13T09:20:00Z"
    },
    {
        "id": "4",
        "type": "restaurant",
        "title": "Tourist Menu Price Manipulation",
        "description": "Restaurant showed one price on menu, charged double on bill. No itemized receipt.",
        "location": "Barcelona, Spain",
        "country_code": "ES",
        "votes": 67,
        "verified": False,
        "timestamp": "2025-12-12T20:15:00Z"
    },
    {
        "id": "5",
        "type": "fake",
        "title": "Fake Police Officer",
        "description": "Person in fake uniform asked to see wallet to 'check for counterfeit money', stole cash.",
        "location": "Prague, Czech Republic",
        "country_code": "CZ",
        "votes": 203,
        "verified": True,
        "timestamp": "2025-12-11T14:00:00Z"
    },
]

SCAM_TYPES = ["taxi", "atm", "street", "restaurant", "fake", "hotel", "tour", "online", "other"]

class ScamReport(BaseModel):
    type: str
    title: str
    description: str
    location: str
    country_code: str

class ScamResponse(BaseModel):
    id: str
    type: str
    title: str
    description: str
    location: str
    country_code: str
    votes: int
    verified: bool
    timestamp: str

@router.get("/types")
async def get_scam_types():
    """Get list of scam categories"""
    return [
        {"id": "taxi", "label": "🚕 Taxi/Transport", "icon": "car"},
        {"id": "atm", "label": "💳 ATM/Card", "icon": "credit-card"},
        {"id": "street", "label": "🚶 Street Scam", "icon": "user"},
        {"id": "restaurant", "label": "🍽️ Restaurant", "icon": "utensils"},
        {"id": "fake", "label": "👮 Fake Official", "icon": "shield"},
        {"id": "hotel", "label": "🏨 Accommodation", "icon": "building"},
        {"id": "tour", "label": "🎫 Tour/Ticket", "icon": "ticket"},
        {"id": "online", "label": "💻 Online/Booking", "icon": "globe"},
        {"id": "other", "label": "❓ Other", "icon": "help-circle"},
    ]

@router.get("/list", response_model=List[ScamResponse])
async def get_scams(
    country: Optional[str] = Query(None),
    type: Optional[str] = Query(None),
    limit: int = Query(20, le=100)
):
    """Get scam reports, optionally filtered"""
    results = SCAM_REPORTS.copy()
    
    if country:
        results = [s for s in results if s["country_code"].upper() == country.upper()]
    if type:
        results = [s for s in results if s["type"] == type]
    
    # Sort by votes
    results.sort(key=lambda x: x["votes"], reverse=True)
    
    return results[:limit]

@router.post("/report")
async def report_scam(report: ScamReport):
    """Submit a new scam report"""
    new_report = {
        "id": str(len(SCAM_REPORTS) + 1),
        "type": report.type,
        "title": report.title,
        "description": report.description,
        "location": report.location,
        "country_code": report.country_code,
        "votes": 1,
        "verified": False,
        "timestamp": datetime.utcnow().isoformat() + "Z"
    }
    SCAM_REPORTS.insert(0, new_report)
    return {"status": "success", "report": new_report}

@router.post("/vote/{scam_id}")
async def vote_scam(scam_id: str):
    """Upvote a scam report"""
    for scam in SCAM_REPORTS:
        if scam["id"] == scam_id:
            scam["votes"] += 1
            return {"status": "success", "votes": scam["votes"]}
    return {"status": "error", "message": "Scam not found"}

@router.get("/analyze")
async def analyze_patterns(country: Optional[str] = Query(None)):
    """AI-powered pattern analysis using OpenAI"""
    try:
        # Filter scams
        scams = SCAM_REPORTS
        if country:
            scams = [s for s in scams if s["country_code"].upper() == country.upper()]
        
        if not scams:
            return {"patterns": [], "insights": "No scam data available for analysis."}
        
        # Prepare data for AI
        scam_summary = "\n".join([f"- {s['type']}: {s['title']} ({s['location']})" for s in scams[:10]])
        
        client = AsyncOpenAI(api_key=settings.openai_api_key)
        
        response = await client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {"role": "system", "content": "You are a travel safety analyst. Analyze scam patterns and provide actionable safety tips. Be concise."},
                {"role": "user", "content": f"Analyze these scam reports and identify patterns:\n{scam_summary}\n\nProvide: 1) Top 3 patterns, 2) Risk level (low/medium/high), 3) Prevention tips"}
            ],
            max_tokens=300
        )
        
        ai_insights = response.choices[0].message.content
        
        # Extract patterns
        type_counts = {}
        for s in scams:
            type_counts[s["type"]] = type_counts.get(s["type"], 0) + 1
        
        patterns = [
            {"type": t, "count": c, "percentage": round(c / len(scams) * 100)}
            for t, c in sorted(type_counts.items(), key=lambda x: -x[1])[:5]
        ]
        
        return {
            "total_reports": len(scams),
            "patterns": patterns,
            "insights": ai_insights
        }
        
    except Exception as e:
        print(f"AI Analysis Error: {e}")
        return {
            "total_reports": len(scams) if scams else 0,
            "patterns": [],
            "insights": "AI analysis temporarily unavailable. Review individual reports for safety tips."
        }
