"""
TravelSafe AI - Natural Disaster Scorer

Calculates natural disaster risk based on environmental data.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging

from ..base import (
    BaseCategoryScorer, CategoryScore, ScoreFactor, 
    GeoLocation, TimeContext, RiskCategory, ConfidenceLevel
)

logger = logging.getLogger(__name__)


# Historical disaster risk by region (annual average events)
DISASTER_BASELINES = {
    # Earthquake prone
    "JP": {"earthquake": 30, "typhoon": 8, "tsunami": 0.5},
    "ID": {"earthquake": 20, "tsunami": 0.3, "flood": 10},
    "PH": {"typhoon": 20, "earthquake": 5, "flood": 15},
    "MX": {"earthquake": 10, "hurricane": 3},
    "TR": {"earthquake": 5},
    
    # Hurricane/Cyclone prone
    "US_FL": {"hurricane": 2, "tornado": 3, "flood": 5},
    "US_CA": {"earthquake": 5, "wildfire": 8},
    "US_OK": {"tornado": 30},
    
    # Flood prone
    "BD": {"flood": 15, "cyclone": 2},
    "IN": {"flood": 10, "cyclone": 3},
    "TH": {"flood": 8},
    
    # Default
    "default": {"earthquake": 0.5, "flood": 1, "storm": 2}
}

# Disaster severity weights
DISASTER_SEVERITY = {
    "earthquake": 15,
    "tsunami": 20,
    "hurricane": 12,
    "typhoon": 12,
    "cyclone": 12,
    "tornado": 10,
    "flood": 8,
    "wildfire": 10,
    "volcano": 15,
    "severe_storm": 5,
    "extreme_heat": 6,
    "extreme_cold": 6,
    "default": 5
}


class NaturalDisasterScorer(BaseCategoryScorer):
    """
    Natural disaster risk scorer.
    
    Considers:
    - Historical disaster frequency
    - Current active warnings
    - Seasonal patterns
    - Disaster preparedness
    """
    
    CATEGORY = RiskCategory.NATURAL_DISASTER
    
    def __init__(self):
        self._active_warnings = self._load_sample_warnings()
    
    async def calculate_score(
        self,
        location: GeoLocation,
        time_context: Optional[TimeContext] = None,
        radius_km: float = 100.0
    ) -> CategoryScore:
        """Calculate natural disaster risk score."""
        
        factors = []
        country = (location.country_code or "").upper()
        
        # Get baseline disaster risk
        baseline = self._get_baseline_risk(location)
        baseline_score = 100 - (baseline * 3)  # Higher risk = lower score
        
        # Check for active warnings
        warnings = await self._get_active_warnings(location, radius_km)
        warning_penalty = 0
        
        for warning in warnings:
            severity = warning.get("severity", 3)
            disaster_weight = DISASTER_SEVERITY.get(
                warning["type"],
                DISASTER_SEVERITY["default"]
            )
            
            penalty = severity * disaster_weight / 5
            warning_penalty += penalty
            
            severity_text = "critical" if severity >= 4 else ("warning" if severity >= 3 else "info")
            
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=warning["description"],
                impact=-penalty,
                severity=severity_text,
                source=warning.get("source", "Weather Service")
            ))
        
        # Seasonal adjustments
        seasonal_factor = self._get_seasonal_factor(location, time_context)
        if seasonal_factor > 1.2:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description="Currently in peak season for natural hazards in region",
                impact=-10,
                severity="info",
                source="Seasonal Analysis"
            ))
        
        # Historical baseline factor
        if baseline >= 10:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"Region experiences average of {baseline:.0f}+ significant natural events annually",
                impact=-baseline / 2,
                severity="warning",
                source="Historical Data"
            ))
        
        # Calculate final score
        final_score = max(0, baseline_score - warning_penalty * 2)
        final_score *= (1 / seasonal_factor)  # Reduce during peak season
        
        if not factors:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description="Low natural disaster risk for this location",
                impact=5,
                severity="info"
            ))
        
        return CategoryScore(
            category=self.CATEGORY,
            score=max(0, min(100, final_score)),
            factors=factors,
            confidence=self.get_confidence(location),
            data_freshness=self.get_data_freshness(location)
        )
    
    def get_data_freshness(self, location: GeoLocation) -> timedelta:
        return timedelta(hours=1)  # Weather data updates frequently
    
    def get_confidence(self, location: GeoLocation) -> ConfidenceLevel:
        return ConfidenceLevel.HIGH
    
    def _get_baseline_risk(self, location: GeoLocation) -> float:
        """Calculate baseline annual disaster frequency."""
        country = (location.country_code or "").upper()
        
        risks = DISASTER_BASELINES.get(country, DISASTER_BASELINES["default"])
        
        # Sum all disaster types
        return sum(risks.values())
    
    async def _get_active_warnings(
        self,
        location: GeoLocation,
        radius_km: float
    ) -> List[Dict]:
        """Get active disaster warnings for location."""
        warnings = []
        
        for warning in self._active_warnings:
            distance = self._calculate_distance(
                location.latitude, location.longitude,
                warning["lat"], warning["lng"]
            )
            if distance <= radius_km:
                warnings.append(warning)
        
        return warnings
    
    def _get_seasonal_factor(
        self,
        location: GeoLocation,
        time_context: Optional[TimeContext]
    ) -> float:
        """Get seasonal risk multiplier."""
        if not time_context:
            time_context = TimeContext()
        
        month = time_context.target_time.month
        country = (location.country_code or "").upper()
        
        # Hurricane/Typhoon seasons
        if country in ["US", "MX", "CU", "JM"] and 6 <= month <= 11:
            return 1.5  # Atlantic hurricane season
        elif country in ["JP", "PH", "TW", "VN"] and 5 <= month <= 10:
            return 1.5  # Pacific typhoon season
        elif country in ["AU", "FJ"] and 11 <= month or month <= 4:
            return 1.3  # Australia cyclone season
        
        return 1.0
    
    def _load_sample_warnings(self) -> List[Dict]:
        """Sample active warnings."""
        return [
            {
                "type": "earthquake",
                "description": "M6.2 earthquake aftershock potential - remain alert",
                "lat": 27.7172, "lng": 85.3240,  # Nepal
                "severity": 3,
                "source": "USGS"
            },
            {
                "type": "hurricane",
                "description": "Currently in tropical storm warning zone",
                "lat": 25.7617, "lng": -80.1918,  # Miami
                "severity": 4,
                "source": "NOAA"
            },
            {
                "type": "extreme_heat",
                "description": "Extreme heat advisory - temperatures above 110°F expected",
                "lat": 33.4484, "lng": -112.0740,  # Phoenix
                "severity": 3,
                "source": "NOAA"
            },
        ]
