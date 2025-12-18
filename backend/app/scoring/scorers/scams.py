"""
TravelSafe AI - Scam Prevalence Scorer

Calculates scam risk based on incident reports and cultural data.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging

from ..base import (
    BaseCategoryScorer, CategoryScore, ScoreFactor, 
    GeoLocation, TimeContext, RiskCategory, ConfidenceLevel
)

logger = logging.getLogger(__name__)


# Common scam types by region
REGIONAL_SCAMS = {
    "TH": ["gem scam", "tuk-tuk tour scam", "jet ski rental scam", "tailor scam"],
    "IN": ["fake tour guide", "taxi meter manipulation", "fake currency", "overly helpful stranger"],
    "FR": ["friendship bracelet", "petition scam", "gold ring scam", "shell game"],
    "IT": ["fake designer goods", "restaurant overcharging", "ATM skimming"],
    "ES": ["pickpocket diversions", "fake police", "bird droppings scam"],
    "MX": ["taxi overcharging", "ATM fraud", "timeshare pressure sales"],
    "EG": ["aggressive tour guides", "baksheesh requests", "fake antiquities"],
    "MA": ["medina maze scam", "fake guides", "carpet shop pressure"],
    "TR": ["shoe shine scam", "tea house overcharging", "fake carpet exports"],
    "CN": ["tea ceremony scam", "art student scam", "fake massage parlor"],
    "VN": ["cyclo overcharging", "fake motorbike rental damage", "currency confusion"],
    "default": ["taxi overcharging", "tourist pricing", "fake tickets"]
}

# Scam prevalence scores by country (higher = more scams)
SCAM_PREVALENCE = {
    "TH": 0.6, "IN": 0.7, "EG": 0.7, "MA": 0.65, "VN": 0.5,
    "FR": 0.4, "IT": 0.45, "ES": 0.45, "MX": 0.5, "TR": 0.55,
    "CN": 0.5, "BR": 0.5, "PH": 0.45, "ID": 0.45,
    "US": 0.2, "GB": 0.2, "DE": 0.15, "JP": 0.1, "SG": 0.1,
    "default": 0.3
}


class ScamPrevalenceScorer(BaseCategoryScorer):
    """
    Scam prevalence scorer.
    
    Considers:
    - Reported scam incidents
    - Known scam typologies for destination
    - ATM and payment card fraud rates
    """
    
    CATEGORY = RiskCategory.SCAMS
    
    def __init__(self):
        self._recent_incidents = self._load_sample_incidents()
    
    async def calculate_score(
        self,
        location: GeoLocation,
        time_context: Optional[TimeContext] = None,
        radius_km: float = 5.0
    ) -> CategoryScore:
        """Calculate scam prevalence score."""
        
        factors = []
        country = (location.country_code or "").upper()
        
        # Get baseline prevalence
        prevalence = SCAM_PREVALENCE.get(country, SCAM_PREVALENCE["default"])
        base_score = (1 - prevalence) * 100
        
        # Get regional scam types
        scams = REGIONAL_SCAMS.get(country, REGIONAL_SCAMS["default"])
        
        if scams:
            scam_list = ", ".join(scams[:3])
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"Common scams: {scam_list}",
                impact=-prevalence * 15,
                severity="info",
                source="Traveler Reports"
            ))
        
        # Check for recent scam incidents
        incidents = await self._get_recent_incidents(location, radius_km)
        
        if len(incidents) >= 5:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"High scam activity reported in area ({len(incidents)} recent reports)",
                impact=-15,
                severity="warning",
                source="Incident Database"
            ))
            base_score -= 10
        elif len(incidents) >= 2:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"Scam incidents reported in area ({len(incidents)} reports)",
                impact=-8,
                severity="info",
                source="Incident Database"
            ))
        
        # ATM fraud warning for high-risk areas
        if prevalence > 0.5:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description="Use ATMs inside banks; card skimming has been reported",
                impact=-5,
                severity="info",
                source="Financial Safety"
            ))
        
        # Tourist area warning
        if location.city and self._is_tourist_hotspot(location):
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description="Popular tourist area - be extra vigilant against scams",
                impact=-5,
                severity="info"
            ))
        
        if not factors:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description="Low reported scam activity",
                impact=5,
                severity="info"
            ))
        
        return CategoryScore(
            category=self.CATEGORY,
            score=max(0, min(100, base_score)),
            factors=factors,
            confidence=self.get_confidence(location),
            data_freshness=self.get_data_freshness(location)
        )
    
    def get_data_freshness(self, location: GeoLocation) -> timedelta:
        return timedelta(hours=24)
    
    def get_confidence(self, location: GeoLocation) -> ConfidenceLevel:
        return ConfidenceLevel.MEDIUM
    
    async def _get_recent_incidents(
        self,
        location: GeoLocation,
        radius_km: float
    ) -> List[Dict]:
        """Get recent scam incidents."""
        results = []
        
        for incident in self._recent_incidents:
            distance = self._calculate_distance(
                location.latitude, location.longitude,
                incident["lat"], incident["lng"]
            )
            if distance <= radius_km:
                results.append(incident)
        
        return results
    
    def _is_tourist_hotspot(self, location: GeoLocation) -> bool:
        """Check if location is a tourist hotspot."""
        # Sample tourist cities
        hotspots = ["paris", "rome", "barcelona", "bangkok", "cairo", "marrakech"]
        return (location.city or "").lower() in hotspots
    
    def _load_sample_incidents(self) -> List[Dict]:
        """Sample scam incidents."""
        now = datetime.now(timezone.utc)
        
        return [
            {"lat": 48.8584, "lng": 2.2945, "type": "friendship_bracelet",
             "time": now - timedelta(days=3)},  # Eiffel Tower
            {"lat": 41.3818, "lng": 2.1733, "type": "pickpocket_diversion",
             "time": now - timedelta(days=7)},  # Las Ramblas
            {"lat": 13.7563, "lng": 100.5018, "type": "tuk_tuk_scam",
             "time": now - timedelta(days=5)},  # Bangkok
        ]
