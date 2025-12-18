"""
TravelSafe AI - Political Stability Scorer

Calculates political stability risk based on advisories and conflict data.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging

from ..base import (
    BaseCategoryScorer, CategoryScore, ScoreFactor, 
    GeoLocation, TimeContext, RiskCategory, ConfidenceLevel
)

logger = logging.getLogger(__name__)


# Government advisory risk levels (normalized)
ADVISORY_LEVELS = {
    1: {"score": 90, "text": "Exercise normal precautions"},
    2: {"score": 70, "text": "Exercise increased caution"},
    3: {"score": 40, "text": "Reconsider travel"},
    4: {"score": 10, "text": "Do not travel"},
}

# Sample advisory data by country
COUNTRY_ADVISORIES = {
    "AF": 4, "SY": 4, "YE": 4, "LY": 4, "SO": 4,
    "IQ": 3, "VE": 3, "NK": 4, "SS": 4, "ML": 3,
    "MX": 2, "PK": 2, "EG": 2, "NG": 2, "KE": 2,
    "RU": 3, "BY": 3, "IR": 3, "MM": 3,
    "default": 1
}


class PoliticalStabilityScorer(BaseCategoryScorer):
    """
    Political stability risk scorer.
    
    Considers:
    - Government travel advisories
    - Recent protests and unrest
    - Elections and political transitions
    - Conflict data
    """
    
    CATEGORY = RiskCategory.POLITICAL_STABILITY
    
    def __init__(self):
        self._recent_events = self._load_sample_events()
    
    async def calculate_score(
        self,
        location: GeoLocation,
        time_context: Optional[TimeContext] = None,
        radius_km: float = 50.0
    ) -> CategoryScore:
        """Calculate political stability risk score."""
        
        factors = []
        country = (location.country_code or "").upper()
        
        # Get baseline from government advisories
        advisory_level = COUNTRY_ADVISORIES.get(country, COUNTRY_ADVISORIES["default"])
        advisory_info = ADVISORY_LEVELS.get(advisory_level, ADVISORY_LEVELS[1])
        baseline_score = advisory_info["score"]
        
        # Add advisory factor
        if advisory_level >= 3:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"Multiple government advisories warn: {advisory_info['text']}",
                impact=-(4 - advisory_level) * 10 - 20,
                severity="critical" if advisory_level == 4 else "warning",
                source="Government Advisories"
            ))
        elif advisory_level == 2:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"Advisory level: {advisory_info['text']}",
                impact=-10,
                severity="info",
                source="Government Advisories"
            ))
        
        # Check for recent incidents
        incidents = await self._get_recent_incidents(location, radius_km)
        incident_penalty = 0
        
        protest_count = 0
        unrest_count = 0
        
        for incident in incidents:
            itype = incident.get("type", "")
            
            if itype == "protest":
                protest_count += 1
                incident_penalty += 3
            elif itype in ["riot", "civil_unrest"]:
                unrest_count += 1
                incident_penalty += 8
            elif itype in ["armed_conflict", "terrorism"]:
                incident_penalty += 15
                factors.append(ScoreFactor(
                    category=self.CATEGORY,
                    description=incident.get("description", "Armed conflict incident reported"),
                    impact=-15,
                    severity="critical",
                    source="Conflict Data"
                ))
        
        if protest_count > 0:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"Elevated protest activity in past 30 days ({protest_count} events)",
                impact=-protest_count * 3,
                severity="warning" if protest_count >= 3 else "info",
                source="Incident Reports"
            ))
        
        if unrest_count > 0:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"Civil unrest incidents reported ({unrest_count} events)",
                impact=-unrest_count * 8,
                severity="warning",
                source="Incident Reports"
            ))
        
        # Check for upcoming risk events (elections, anniversaries)
        temporal_risks = self._check_temporal_risks(country, time_context)
        for risk in temporal_risks:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=risk["description"],
                impact=risk["impact"],
                severity="info",
                source="Political Calendar"
            ))
            incident_penalty += abs(risk["impact"])
        
        # Calculate final score
        final_score = max(0, baseline_score - incident_penalty)
        
        if not factors:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description="Stable political environment",
                impact=5,
                severity="info"
            ))
        
        return CategoryScore(
            category=self.CATEGORY,
            score=final_score,
            factors=factors,
            confidence=self.get_confidence(location),
            data_freshness=self.get_data_freshness(location)
        )
    
    def get_data_freshness(self, location: GeoLocation) -> timedelta:
        return timedelta(hours=6)
    
    def get_confidence(self, location: GeoLocation) -> ConfidenceLevel:
        country = (location.country_code or "").upper()
        if country in COUNTRY_ADVISORIES:
            return ConfidenceLevel.HIGH
        return ConfidenceLevel.MEDIUM
    
    async def _get_recent_incidents(
        self,
        location: GeoLocation,
        radius_km: float
    ) -> List[Dict]:
        """Get recent political incidents."""
        results = []
        
        for event in self._recent_events:
            distance = self._calculate_distance(
                location.latitude, location.longitude,
                event["lat"], event["lng"]
            )
            if distance <= radius_km:
                results.append(event)
        
        return results
    
    def _check_temporal_risks(
        self,
        country: str,
        time_context: Optional[TimeContext]
    ) -> List[Dict]:
        """Check for upcoming political risk events."""
        risks = []
        
        if not time_context:
            return risks
        
        # Sample known risk dates (elections, anniversaries)
        known_events = {
            "HK": {"month": 6, "day_range": (1, 10), 
                   "description": "Anniversary period - increased security presence expected"},
            "TH": {"month": 5, "day_range": (1, 15),
                   "description": "Political anniversary period"},
        }
        
        if country in known_events:
            event = known_events[country]
            target_month = time_context.target_time.month
            target_day = time_context.target_time.day
            
            if target_month == event["month"]:
                if event["day_range"][0] <= target_day <= event["day_range"][1]:
                    risks.append({
                        "description": event["description"],
                        "impact": -10
                    })
        
        return risks
    
    def _load_sample_events(self) -> List[Dict]:
        """Sample recent political events."""
        now = datetime.now(timezone.utc)
        
        return [
            {"type": "protest", "lat": 48.8566, "lng": 2.3522,  # Paris
             "description": "Worker's protest", "time": now - timedelta(days=5)},
            {"type": "civil_unrest", "lat": 19.4326, "lng": -99.1332,  # Mexico City
             "description": "Political demonstration", "time": now - timedelta(days=10)},
            {"type": "protest", "lat": 22.3193, "lng": 114.1694,  # Hong Kong
             "description": "Public gathering", "time": now - timedelta(days=3)},
        ]
