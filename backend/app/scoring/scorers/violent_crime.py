"""
TravelSafe AI - Violent Crime Scorer

Calculates violent crime risk score based on incident data.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging

from ..base import (
    BaseCategoryScorer, CategoryScore, ScoreFactor, 
    GeoLocation, TimeContext, RiskCategory, ConfidenceLevel
)

logger = logging.getLogger(__name__)


# Severity weights for different violent crime types
VIOLENT_CRIME_SEVERITY = {
    "homicide": 10.0,
    "shooting": 8.0,
    "armed_conflict": 8.0,
    "stabbing": 7.0,
    "assault": 5.0,
    "violent_crime": 5.0,
    "robbery": 4.0,
    "kidnapping": 6.0,
    "terrorism": 10.0,
    "default": 3.0
}

# Baseline violent crime rates per 100k population (sample reference data)
BASELINE_RATES = {
    "global_urban": 15.0,
    "global_rural": 5.0,
    "us_urban": 25.0,
    "us_rural": 10.0,
    "eu_urban": 8.0,
    "latin_america_urban": 40.0,
    "asia_urban": 6.0,
}


class ViolentCrimeScorer(BaseCategoryScorer):
    """
    Violent crime risk scorer.
    
    Considers:
    - Incident density within radius
    - Temporal weighting (recent incidents weighted higher)
    - Severity weighting (homicides > assaults > threats)
    - Comparison to baseline rates
    """
    
    CATEGORY = RiskCategory.VIOLENT_CRIME
    
    def __init__(
        self,
        default_radius_km: float = 5.0,
        time_window_days: int = 365,
        half_life_days: int = 30
    ):
        self.default_radius_km = default_radius_km
        self.time_window_days = time_window_days
        self.half_life_days = half_life_days
        
        # Sample incident data for demo
        self._sample_incidents = self._generate_sample_data()
    
    async def calculate_score(
        self,
        location: GeoLocation,
        time_context: Optional[TimeContext] = None,
        radius_km: float = 5.0
    ) -> CategoryScore:
        """Calculate violent crime risk score."""
        
        factors = []
        
        # Query incidents within radius and time window
        incidents = await self._query_incidents(
            location, 
            radius_km or self.default_radius_km,
            self.time_window_days
        )
        
        if not incidents:
            # No data - return high score (safe) with low confidence
            return CategoryScore(
                category=self.CATEGORY,
                score=90.0,
                factors=[ScoreFactor(
                    category=self.CATEGORY,
                    description="No violent crime data available for this area",
                    impact=0,
                    severity="info"
                )],
                confidence=ConfidenceLevel.LOW,
                data_freshness=timedelta(days=365)
            )
        
        # Calculate weighted incident score
        weighted_score = 0
        recent_count = 0
        severe_count = 0
        
        for incident in incidents:
            # Distance weight (closer = higher impact)
            distance = self._calculate_distance(
                location.latitude, location.longitude,
                incident["lat"], incident["lng"]
            )
            distance_weight = max(0.2, 1 - (distance / radius_km))
            
            # Temporal weight
            temporal_weight = self._temporal_weight(
                incident["time"],
                self.half_life_days
            )
            
            # Severity weight
            severity_weight = VIOLENT_CRIME_SEVERITY.get(
                incident["category"],
                VIOLENT_CRIME_SEVERITY["default"]
            )
            
            # Combined impact
            impact = distance_weight * temporal_weight * severity_weight
            weighted_score += impact
            
            # Count recent and severe
            if (datetime.now(timezone.utc) - incident["time"]).days <= 90:
                recent_count += 1
            if severity_weight >= 7:
                severe_count += 1
        
        # Normalize score (higher weighted_score = higher risk = lower safety score)
        # Use logarithmic scale for better distribution
        import math
        risk_index = math.log1p(weighted_score) * 10
        safety_score = max(0, 100 - risk_index)
        
        # Generate factors
        if recent_count > 0:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"{recent_count} violent incident(s) reported within {radius_km}km in past 90 days",
                impact=-recent_count * 5,
                severity="warning" if recent_count >= 3 else "info",
                source="Incident Database"
            ))
        
        if severe_count > 0:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"{severe_count} severe violent incident(s) in area (homicide, shooting, terrorism)",
                impact=-severe_count * 10,
                severity="critical",
                source="Incident Database"
            ))
        
        # Compare to baseline
        baseline = self._get_baseline_rate(location)
        observed_rate = len(incidents) / (self.time_window_days / 365)  # Annualized
        ratio = observed_rate / baseline if baseline > 0 else 1
        
        if ratio > 2:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"Violent crime rate {ratio:.1f}x national average for urban areas",
                impact=-min(20, (ratio - 1) * 10),
                severity="warning",
                source="Statistical Analysis"
            ))
        elif ratio < 0.5:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"Violent crime rate {ratio:.1f}x below regional average",
                impact=10,
                severity="info",
                source="Statistical Analysis"
            ))
        
        # If no specific factors, add general assessment
        if not factors:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description="Violent crime risk appears typical for the region",
                impact=0,
                severity="info"
            ))
        
        return CategoryScore(
            category=self.CATEGORY,
            score=safety_score,
            factors=factors,
            confidence=self.get_confidence(location),
            data_freshness=self.get_data_freshness(location)
        )
    
    def get_data_freshness(self, location: GeoLocation) -> timedelta:
        """Get age of most recent data."""
        # In production, would query database
        return timedelta(hours=2)
    
    def get_confidence(self, location: GeoLocation) -> ConfidenceLevel:
        """Get confidence level based on data availability."""
        # In production, would check data coverage
        return ConfidenceLevel.MEDIUM
    
    async def _query_incidents(
        self,
        location: GeoLocation,
        radius_km: float,
        days: int
    ) -> List[Dict]:
        """Query violent crime incidents from database."""
        # In production, would query actual database
        # Using sample data for demo
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        
        results = []
        for incident in self._sample_incidents:
            distance = self._calculate_distance(
                location.latitude, location.longitude,
                incident["lat"], incident["lng"]
            )
            if distance <= radius_km and incident["time"] >= cutoff:
                results.append(incident)
        
        return results
    
    def _get_baseline_rate(self, location: GeoLocation) -> float:
        """Get baseline violent crime rate for comparison."""
        # Determine region type
        country = (location.country_code or "").upper()
        
        if country == "US":
            return BASELINE_RATES["us_urban"]
        elif country in ["GB", "DE", "FR", "IT", "ES"]:
            return BASELINE_RATES["eu_urban"]
        elif country in ["BR", "MX", "CO", "VE"]:
            return BASELINE_RATES["latin_america_urban"]
        elif country in ["JP", "KR", "SG", "TH"]:
            return BASELINE_RATES["asia_urban"]
        else:
            return BASELINE_RATES["global_urban"]
    
    def _generate_sample_data(self) -> List[Dict]:
        """Generate sample incident data for demo."""
        now = datetime.now(timezone.utc)
        
        return [
            # NYC area
            {"lat": 40.7580, "lng": -73.9855, "category": "assault", 
             "time": now - timedelta(days=15), "severity": 5},
            {"lat": 40.7484, "lng": -73.9967, "category": "robbery", 
             "time": now - timedelta(days=45), "severity": 4},
            {"lat": 40.7614, "lng": -73.9776, "category": "assault", 
             "time": now - timedelta(days=60), "severity": 5},
            
            # London area
            {"lat": 51.5074, "lng": -0.1278, "category": "assault", 
             "time": now - timedelta(days=30), "severity": 5},
            {"lat": 51.4995, "lng": -0.1247, "category": "violent_crime", 
             "time": now - timedelta(days=90), "severity": 4},
            
            # Higher risk area example
            {"lat": 19.4326, "lng": -99.1332, "category": "homicide", 
             "time": now - timedelta(days=20), "severity": 10},
            {"lat": 19.4510, "lng": -99.1298, "category": "shooting", 
             "time": now - timedelta(days=35), "severity": 8},
            {"lat": 19.4284, "lng": -99.1276, "category": "robbery", 
             "time": now - timedelta(days=10), "severity": 4},
        ]
