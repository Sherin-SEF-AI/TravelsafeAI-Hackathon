"""
TravelSafe AI - Temporal Adjustment Service

Modifies scores based on time of day and local events.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging

from .base import (
    AggregatedScore, ScoreFactor, GeoLocation, TimeContext, RiskCategory
)

logger = logging.getLogger(__name__)


# Nighttime crime multipliers by category
NIGHTTIME_MULTIPLIERS = {
    RiskCategory.VIOLENT_CRIME: 1.4,      # 40% higher risk at night
    RiskCategory.PETTY_CRIME: 1.3,        # 30% higher
    RiskCategory.SCAMS: 0.8,              # Lower (most scams during day)
    RiskCategory.HEALTH: 1.1,             # Slightly higher (delayed response)
    RiskCategory.NATURAL_DISASTER: 1.0,   # No change
    RiskCategory.POLITICAL_STABILITY: 1.0,
    RiskCategory.INFRASTRUCTURE: 1.1,     # Night travel concerns
}

# Weekend multipliers (some areas safer/riskier on weekends)
WEEKEND_ADJUSTMENTS = {
    "party_district": 1.3,   # Higher risk on weekends
    "business_district": 0.9,  # Lower risk (less activity)
    "tourist_area": 1.1,     # Slightly higher (more targets)
}


class TemporalAdjustmentService:
    """
    Applies temporal adjustments to safety scores.
    
    Considers:
    - Time of day (nighttime penalties)
    - Day of week (weekend patterns)
    - Local events
    """
    
    def __init__(self):
        # Event calendar (sample data)
        self._events = self._load_event_calendar()
    
    def apply_adjustments(
        self,
        score: AggregatedScore,
        time_context: TimeContext
    ) -> AggregatedScore:
        """
        Apply temporal adjustments to an aggregated score.
        
        Args:
            score: Original aggregated score
            time_context: Time context for adjustments
            
        Returns:
            Adjusted score with documented changes
        """
        adjustments = []
        
        # Nighttime adjustments
        if time_context.is_nighttime:
            night_adj = self._apply_nighttime_adjustment(score)
            adjustments.extend(night_adj)
        
        # Weekend adjustments
        if time_context.day_of_week >= 5:  # Saturday (5) or Sunday (6)
            weekend_adj = self._apply_weekend_adjustment(score, time_context)
            adjustments.extend(weekend_adj)
        
        # Event-based adjustments
        if time_context.local_events:
            event_adj = self._apply_event_adjustments(score, time_context.local_events)
            adjustments.extend(event_adj)
        
        # Additional events from calendar
        calendar_events = self._check_event_calendar(score.location, time_context.target_time)
        if calendar_events:
            time_context.local_events.extend(calendar_events)
            event_adj = self._apply_event_adjustments(score, calendar_events)
            adjustments.extend(event_adj)
        
        # Store adjustments
        score.temporal_adjustments = adjustments
        
        return score
    
    def _apply_nighttime_adjustment(self, score: AggregatedScore) -> List[ScoreFactor]:
        """Apply nighttime crime pattern adjustments."""
        adjustments = []
        total_adjustment = 0
        
        for category, cat_score in score.category_scores.items():
            multiplier = NIGHTTIME_MULTIPLIERS.get(category, 1.0)
            
            if multiplier != 1.0:
                # Adjust category score
                adjustment = cat_score.score * (1 - multiplier)
                cat_score.score = max(0, cat_score.score + adjustment)
                total_adjustment += abs(adjustment) * score.weights.get(category, 0.1) if hasattr(score, 'weights') else abs(adjustment) * 0.1
        
        if total_adjustment > 0:
            adjustments.append(ScoreFactor(
                category=RiskCategory.VIOLENT_CRIME,
                description="Nighttime assessment - some categories have elevated risk after dark",
                impact=-total_adjustment,
                severity="info",
                source="Temporal Analysis"
            ))
        
        return adjustments
    
    def _apply_weekend_adjustment(
        self,
        score: AggregatedScore,
        time_context: TimeContext
    ) -> List[ScoreFactor]:
        """Apply weekend pattern adjustments."""
        adjustments = []
        
        # Determine area type (would use actual data in production)
        area_type = self._determine_area_type(score.location)
        
        adjustment_factor = WEEKEND_ADJUSTMENTS.get(area_type, 1.0)
        
        if adjustment_factor != 1.0:
            impact = (1 - adjustment_factor) * 10
            
            if adjustment_factor > 1.0:
                desc = f"Weekend night in {area_type.replace('_', ' ')} - exercise extra caution"
                severity = "info"
            else:
                desc = f"Weekend in {area_type.replace('_', ' ')} - lower activity levels"
                severity = "info"
                impact = abs(impact)
            
            adjustments.append(ScoreFactor(
                category=RiskCategory.PETTY_CRIME,
                description=desc,
                impact=-impact if adjustment_factor > 1 else impact,
                severity=severity,
                source="Pattern Analysis"
            ))
        
        return adjustments
    
    def _apply_event_adjustments(
        self,
        score: AggregatedScore,
        events: List[str]
    ) -> List[ScoreFactor]:
        """Apply adjustments for local events."""
        adjustments = []
        
        for event in events:
            event_lower = event.lower()
            
            # Concerts, festivals - increased petty crime
            if any(word in event_lower for word in ["concert", "festival", "match", "game"]):
                adjustments.append(ScoreFactor(
                    category=RiskCategory.PETTY_CRIME,
                    description=f"Local event ({event}) - increased crowds, watch belongings",
                    impact=-8,
                    severity="info",
                    source="Event Calendar"
                ))
            
            # Protests, demonstrations
            if any(word in event_lower for word in ["protest", "demonstration", "march"]):
                adjustments.append(ScoreFactor(
                    category=RiskCategory.POLITICAL_STABILITY,
                    description=f"Planned protest/demonstration - avoid area if possible",
                    impact=-15,
                    severity="warning",
                    source="Event Calendar"
                ))
            
            # Holidays - mixed effect
            if any(word in event_lower for word in ["holiday", "celebration", "new year"]):
                adjustments.append(ScoreFactor(
                    category=RiskCategory.SCAMS,
                    description=f"Holiday period - tourist scams more common",
                    impact=-5,
                    severity="info",
                    source="Seasonal Pattern"
                ))
        
        return adjustments
    
    def _determine_area_type(self, location: GeoLocation) -> str:
        """Determine area type for weekend adjustments."""
        # In production, would use actual zoning/POI data
        return "tourist_area"
    
    def _check_event_calendar(
        self,
        location: GeoLocation,
        target_time: datetime
    ) -> List[str]:
        """Check event calendar for relevant events."""
        events = []
        
        target_date = target_time.date()
        
        for event in self._events:
            if event["date"] == target_date:
                # Check if near location
                distance = self._calculate_distance(
                    location.latitude, location.longitude,
                    event["lat"], event["lng"]
                )
                if distance <= event.get("radius_km", 5):
                    events.append(event["name"])
        
        return events
    
    def _calculate_distance(self, lat1, lng1, lat2, lng2) -> float:
        from math import radians, sin, cos, sqrt, atan2
        R = 6371
        lat1, lng1, lat2, lng2 = map(radians, [lat1, lng1, lat2, lng2])
        dlat, dlng = lat2 - lat1, lng2 - lng1
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlng/2)**2
        return R * 2 * atan2(sqrt(a), sqrt(1-a))
    
    def _load_event_calendar(self) -> List[Dict]:
        """Load sample event calendar."""
        from datetime import date
        
        today = date.today()
        
        return [
            {"name": "Annual Music Festival", "date": today, 
             "lat": 40.7614, "lng": -73.9776, "radius_km": 3},
            {"name": "Soccer Match", "date": today,
             "lat": 51.5560, "lng": -0.2795, "radius_km": 2},
        ]
