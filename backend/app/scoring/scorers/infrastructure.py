"""
TravelSafe AI - Infrastructure Scorer

Calculates infrastructure reliability risk.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging

from ..base import (
    BaseCategoryScorer, CategoryScore, ScoreFactor, 
    GeoLocation, TimeContext, RiskCategory, ConfidenceLevel
)

logger = logging.getLogger(__name__)


# Infrastructure quality scores by country (0-1)
INFRASTRUCTURE_SCORES = {
    # Excellent
    "JP": {"transport": 0.98, "utilities": 0.99, "telecom": 0.98},
    "SG": {"transport": 0.97, "utilities": 0.99, "telecom": 0.99},
    "DE": {"transport": 0.92, "utilities": 0.98, "telecom": 0.95},
    "CH": {"transport": 0.95, "utilities": 0.99, "telecom": 0.97},
    
    # Good
    "US": {"transport": 0.85, "utilities": 0.95, "telecom": 0.92},
    "GB": {"transport": 0.88, "utilities": 0.95, "telecom": 0.93},
    "AU": {"transport": 0.82, "utilities": 0.95, "telecom": 0.88},
    "KR": {"transport": 0.95, "utilities": 0.97, "telecom": 0.99},
    
    # Moderate
    "TH": {"transport": 0.75, "utilities": 0.85, "telecom": 0.90},
    "MX": {"transport": 0.65, "utilities": 0.80, "telecom": 0.85},
    "BR": {"transport": 0.60, "utilities": 0.75, "telecom": 0.85},
    "IN": {"transport": 0.55, "utilities": 0.70, "telecom": 0.80},
    
    # Limited
    "KE": {"transport": 0.45, "utilities": 0.55, "telecom": 0.75},
    "NG": {"transport": 0.40, "utilities": 0.45, "telecom": 0.70},
    "ET": {"transport": 0.35, "utilities": 0.40, "telecom": 0.60},
    
    "default": {"transport": 0.60, "utilities": 0.70, "telecom": 0.75}
}

# Traveler impact weights
TRAVELER_WEIGHTS = {
    "transport": 0.40,
    "utilities": 0.35,
    "telecom": 0.25
}


class InfrastructureScorer(BaseCategoryScorer):
    """
    Infrastructure reliability scorer.
    
    Considers:
    - Transportation reliability
    - Utility reliability (power, water)
    - Communication infrastructure
    - Mobile network coverage
    """
    
    CATEGORY = RiskCategory.INFRASTRUCTURE
    
    async def calculate_score(
        self,
        location: GeoLocation,
        time_context: Optional[TimeContext] = None,
        radius_km: float = 10.0
    ) -> CategoryScore:
        """Calculate infrastructure reliability score."""
        
        factors = []
        country = (location.country_code or "").upper()
        
        # Get infrastructure scores
        infra = INFRASTRUCTURE_SCORES.get(country, INFRASTRUCTURE_SCORES["default"])
        
        # Calculate weighted score
        weighted_score = 0
        for component, score in infra.items():
            weight = TRAVELER_WEIGHTS.get(component, 0.33)
            weighted_score += score * weight
        
        base_score = weighted_score * 100
        
        # Generate factors for low scores
        if infra["transport"] < 0.6:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description="Public transportation may be unreliable - plan for delays",
                impact=-15,
                severity="warning",
                source="Infrastructure Index"
            ))
        
        if infra["utilities"] < 0.6:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description="Power outages and water disruptions may occur",
                impact=-12,
                severity="warning",
                source="Infrastructure Index"
            ))
        
        if infra["telecom"] < 0.7:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description="Mobile network coverage may be limited outside urban areas",
                impact=-8,
                severity="info",
                source="Telecom Coverage"
            ))
        
        # Positive factors
        if infra["transport"] >= 0.9:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description="Excellent public transportation system",
                impact=5,
                severity="info"
            ))
        
        if infra["telecom"] >= 0.95:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description="Excellent mobile network coverage and connectivity",
                impact=3,
                severity="info"
            ))
        
        if not factors:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description="Infrastructure is adequate for travelers",
                impact=0,
                severity="info"
            ))
        
        return CategoryScore(
            category=self.CATEGORY,
            score=base_score,
            factors=factors,
            confidence=self.get_confidence(location),
            data_freshness=self.get_data_freshness(location)
        )
    
    def get_data_freshness(self, location: GeoLocation) -> timedelta:
        return timedelta(days=30)  # Infrastructure changes slowly
    
    def get_confidence(self, location: GeoLocation) -> ConfidenceLevel:
        country = (location.country_code or "").upper()
        if country in INFRASTRUCTURE_SCORES:
            return ConfidenceLevel.HIGH
        return ConfidenceLevel.LOW
