"""
TravelSafe AI - Petty Crime Scorer

Calculates petty crime risk focusing on theft, pickpocketing, and scams.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging

from ..base import (
    BaseCategoryScorer, CategoryScore, ScoreFactor, 
    GeoLocation, TimeContext, RiskCategory, ConfidenceLevel
)

logger = logging.getLogger(__name__)


# Known high-risk micro-locations (transit, tourist spots)
HIGH_RISK_LOCATIONS = {
    # NYC
    "times_square": {"lat": 40.7580, "lng": -73.9855, "radius": 0.5, "type": "tourist_area"},
    "penn_station": {"lat": 40.7506, "lng": -73.9935, "radius": 0.3, "type": "transit_hub"},
    
    # London
    "oxford_circus": {"lat": 51.5152, "lng": -0.1418, "radius": 0.3, "type": "shopping"},
    "westminster": {"lat": 51.4995, "lng": -0.1247, "radius": 0.4, "type": "tourist_area"},
    
    # Paris
    "eiffel_tower": {"lat": 48.8584, "lng": 2.2945, "radius": 0.5, "type": "tourist_area"},
    "metro_chatelet": {"lat": 48.8585, "lng": 2.3475, "radius": 0.3, "type": "transit_hub"},
    
    # Barcelona
    "las_ramblas": {"lat": 41.3818, "lng": 2.1733, "radius": 0.5, "type": "tourist_area"},
    
    # Rome
    "colosseum": {"lat": 41.8902, "lng": 12.4922, "radius": 0.4, "type": "tourist_area"},
    "termini": {"lat": 41.9010, "lng": 12.5021, "radius": 0.3, "type": "transit_hub"},
}

# Crime type weights (tourist impact)
PETTY_CRIME_SEVERITY = {
    "pickpocket": 6.0,
    "bag_snatch": 7.0,
    "theft": 5.0,
    "burglary": 4.0,
    "vehicle_theft": 3.0,
    "vandalism": 2.0,
    "scam": 5.0,
    "default": 3.0
}


class PettyCrimeScorer(BaseCategoryScorer):
    """
    Petty crime risk scorer.
    
    Focuses on:
    - Theft, pickpocketing, bag snatching
    - Tourist-targeting indicators
    - High-risk micro-locations (transit, attractions)
    """
    
    CATEGORY = RiskCategory.PETTY_CRIME
    
    def __init__(
        self,
        default_radius_km: float = 2.0,
        time_window_days: int = 180,
        tourist_weight_multiplier: float = 1.5
    ):
        self.default_radius_km = default_radius_km
        self.time_window_days = time_window_days
        self.tourist_weight_multiplier = tourist_weight_multiplier
        
        self._sample_incidents = self._generate_sample_data()
    
    async def calculate_score(
        self,
        location: GeoLocation,
        time_context: Optional[TimeContext] = None,
        radius_km: float = 2.0
    ) -> CategoryScore:
        """Calculate petty crime risk score."""
        
        factors = []
        radius = radius_km or self.default_radius_km
        
        # Query incidents
        incidents = await self._query_incidents(location, radius, self.time_window_days)
        
        # Check for high-risk micro-locations
        nearby_hotspots = self._check_hotspots(location)
        
        # Calculate weighted score
        weighted_score = 0
        pickpocket_count = 0
        
        for incident in incidents:
            distance = self._calculate_distance(
                location.latitude, location.longitude,
                incident["lat"], incident["lng"]
            )
            distance_weight = max(0.2, 1 - (distance / radius))
            
            temporal_weight = self._temporal_weight(incident["time"], 30)
            severity_weight = PETTY_CRIME_SEVERITY.get(
                incident["category"],
                PETTY_CRIME_SEVERITY["default"]
            )
            
            # Tourist targeting multiplier
            tourist_mult = self.tourist_weight_multiplier if incident.get("tourist_target") else 1.0
            
            impact = distance_weight * temporal_weight * severity_weight * tourist_mult
            weighted_score += impact
            
            if incident["category"] == "pickpocket":
                pickpocket_count += 1
        
        # Hotspot penalty
        hotspot_penalty = 0
        for hotspot in nearby_hotspots:
            distance = hotspot["distance"]
            penalty = (1 - distance / hotspot["radius"]) * 15
            hotspot_penalty += penalty
            
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"Near known high-risk {hotspot['type'].replace('_', ' ')}: {hotspot['name']}",
                impact=-penalty,
                severity="warning",
                source="Location Analysis"
            ))
        
        weighted_score += hotspot_penalty
        
        # Calculate safety score
        import math
        risk_index = math.log1p(weighted_score) * 8
        safety_score = max(0, 100 - risk_index)
        
        # Generate factors
        if len(incidents) > 0:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"{len(incidents)} theft/pickpocket incidents in area (past {self.time_window_days} days)",
                impact=-len(incidents) * 3,
                severity="warning" if len(incidents) >= 5 else "info",
                source="Incident Database"
            ))
        
        if pickpocket_count >= 3:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"High pickpocket activity reported ({pickpocket_count} incidents)",
                impact=-pickpocket_count * 4,
                severity="warning",
                source="Incident Database"
            ))
        
        # Check for common crime types
        crime_types = set(i["category"] for i in incidents)
        if crime_types:
            common = list(crime_types)[:3]
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"Common theft types: {', '.join(common)}",
                impact=-5,
                severity="info",
                source="Pattern Analysis"
            ))
        
        if not factors:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description="Low petty crime activity in area",
                impact=5,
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
        return timedelta(hours=4)
    
    def get_confidence(self, location: GeoLocation) -> ConfidenceLevel:
        return ConfidenceLevel.MEDIUM
    
    def _check_hotspots(self, location: GeoLocation) -> List[Dict]:
        """Check if location is near known high-risk areas."""
        nearby = []
        
        for name, hotspot in HIGH_RISK_LOCATIONS.items():
            distance = self._calculate_distance(
                location.latitude, location.longitude,
                hotspot["lat"], hotspot["lng"]
            )
            if distance <= hotspot["radius"]:
                nearby.append({
                    "name": name.replace("_", " ").title(),
                    "type": hotspot["type"],
                    "distance": distance,
                    "radius": hotspot["radius"]
                })
        
        return nearby
    
    async def _query_incidents(
        self,
        location: GeoLocation,
        radius_km: float,
        days: int
    ) -> List[Dict]:
        """Query petty crime incidents."""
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
    
    def _generate_sample_data(self) -> List[Dict]:
        """Generate sample petty crime data."""
        now = datetime.now(timezone.utc)
        
        return [
            # Times Square area (high activity)
            {"lat": 40.7580, "lng": -73.9855, "category": "pickpocket", 
             "time": now - timedelta(days=5), "tourist_target": True},
            {"lat": 40.7590, "lng": -73.9845, "category": "pickpocket", 
             "time": now - timedelta(days=12), "tourist_target": True},
            {"lat": 40.7575, "lng": -73.9862, "category": "bag_snatch", 
             "time": now - timedelta(days=25), "tourist_target": True},
            
            # Paris - Eiffel Tower area
            {"lat": 48.8590, "lng": 2.2950, "category": "pickpocket", 
             "time": now - timedelta(days=3), "tourist_target": True},
            {"lat": 48.8580, "lng": 2.2940, "category": "scam", 
             "time": now - timedelta(days=8), "tourist_target": True},
            
            # Barcelona Las Ramblas
            {"lat": 41.3820, "lng": 2.1740, "category": "pickpocket", 
             "time": now - timedelta(days=2), "tourist_target": True},
            {"lat": 41.3815, "lng": 2.1728, "category": "theft", 
             "time": now - timedelta(days=15), "tourist_target": False},
            
            # Rome Termini
            {"lat": 41.9015, "lng": 12.5025, "category": "pickpocket", 
             "time": now - timedelta(days=7), "tourist_target": True},
            {"lat": 41.9005, "lng": 12.5018, "category": "bag_snatch", 
             "time": now - timedelta(days=20), "tourist_target": True},
        ]
