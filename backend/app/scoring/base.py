"""
TravelSafe AI - Safety Scoring Engine Base

Modular architecture for risk assessment with full explainability.
"""

from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
from enum import Enum
import logging

logger = logging.getLogger(__name__)


class RiskCategory(str, Enum):
    """Risk assessment categories."""
    VIOLENT_CRIME = "violent_crime"
    PETTY_CRIME = "petty_crime"
    HEALTH = "health"
    NATURAL_DISASTER = "natural_disaster"
    POLITICAL_STABILITY = "political_stability"
    INFRASTRUCTURE = "infrastructure"
    SCAMS = "scams"


class ConfidenceLevel(str, Enum):
    """Data confidence levels."""
    HIGH = "high"           # Recent, complete data
    MEDIUM = "medium"       # Somewhat dated or partial data
    LOW = "low"             # Old or sparse data
    INSUFFICIENT = "insufficient"  # Cannot generate reliable score


@dataclass
class ScoreFactor:
    """
    A factor contributing to a risk score.
    Provides explainability for the final score.
    """
    category: RiskCategory
    description: str
    impact: float  # -100 to +100 (positive = increases risk)
    data_age_hours: Optional[float] = None
    source: Optional[str] = None
    severity: str = "info"  # info, warning, critical
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "category": self.category.value,
            "description": self.description,
            "impact": self.impact,
            "severity": self.severity,
            "source": self.source,
            "data_age_hours": self.data_age_hours
        }


@dataclass
class GeoLocation:
    """Geographic location for scoring."""
    latitude: float
    longitude: float
    country_code: Optional[str] = None
    city: Optional[str] = None
    neighborhood: Optional[str] = None


@dataclass
class TimeContext:
    """Time context for scoring."""
    target_time: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    is_nighttime: bool = False
    day_of_week: int = 0  # 0 = Monday
    local_events: List[str] = field(default_factory=list)


@dataclass
class UserProfile:
    """User profile for personalized scoring."""
    user_id: Optional[str] = None
    travel_party_size: int = 1
    gender: Optional[str] = None  # male, female, other
    age_range: Optional[str] = None  # child, adult, elderly
    medical_conditions: List[str] = field(default_factory=list)
    experience_level: str = "intermediate"  # novice, intermediate, experienced


@dataclass
class CategoryScore:
    """Score result for a single category."""
    category: RiskCategory
    score: float  # 0-100 (100 = safest)
    factors: List[ScoreFactor]
    confidence: ConfidenceLevel
    data_freshness: timedelta
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "category": self.category.value,
            "score": round(self.score, 1),
            "factors": [f.to_dict() for f in self.factors],
            "confidence": self.confidence.value,
            "data_freshness_hours": self.data_freshness.total_seconds() / 3600
        }


@dataclass
class AggregatedScore:
    """Complete safety score with all categories."""
    overall_score: float  # 0-100
    category_scores: Dict[RiskCategory, CategoryScore]
    top_factors: List[ScoreFactor]
    overall_confidence: ConfidenceLevel
    location: GeoLocation
    resolution: str  # country, city, neighborhood, point
    timestamp: datetime
    
    # Personal adjustments applied
    personalization_applied: bool = False
    personal_adjustments: List[ScoreFactor] = field(default_factory=list)
    
    # Temporal adjustments
    temporal_adjustments: List[ScoreFactor] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "overall_score": round(self.overall_score, 1),
            "safety_level": self._score_to_level(),
            "categories": {
                k.value: v.to_dict() for k, v in self.category_scores.items()
            },
            "top_factors": [f.to_dict() for f in self.top_factors[:5]],
            "confidence": self.overall_confidence.value,
            "location": {
                "lat": self.location.latitude,
                "lng": self.location.longitude,
                "country": self.location.country_code,
                "city": self.location.city
            },
            "resolution": self.resolution,
            "timestamp": self.timestamp.isoformat(),
            "personalized": self.personalization_applied,
            "personal_adjustments": [f.to_dict() for f in self.personal_adjustments],
            "temporal_adjustments": [f.to_dict() for f in self.temporal_adjustments]
        }
    
    def _score_to_level(self) -> str:
        """Convert numeric score to safety level."""
        if self.overall_score >= 80:
            return "very_safe"
        elif self.overall_score >= 60:
            return "safe"
        elif self.overall_score >= 40:
            return "moderate"
        elif self.overall_score >= 20:
            return "elevated_risk"
        else:
            return "high_risk"


class BaseCategoryScorer(ABC):
    """
    Abstract base class for category-specific scorers.
    
    Each scorer must implement:
    - calculate_score: Generate score for a location
    - get_data_freshness: How recent is the underlying data
    - get_confidence: Confidence level based on data availability
    """
    
    CATEGORY: RiskCategory = None
    
    @abstractmethod
    async def calculate_score(
        self,
        location: GeoLocation,
        time_context: Optional[TimeContext] = None,
        radius_km: float = 5.0
    ) -> CategoryScore:
        """
        Calculate risk score for the category.
        
        Args:
            location: Geographic location to score
            time_context: Optional time context for temporal adjustments
            radius_km: Radius for incident queries
            
        Returns:
            CategoryScore with score, factors, and confidence
        """
        pass
    
    @abstractmethod
    def get_data_freshness(self, location: GeoLocation) -> timedelta:
        """
        Get how recent the underlying data is.
        
        Returns:
            timedelta representing age of most recent relevant data
        """
        pass
    
    @abstractmethod
    def get_confidence(self, location: GeoLocation) -> ConfidenceLevel:
        """
        Get confidence level based on data availability.
        
        Returns:
            ConfidenceLevel enum value
        """
        pass
    
    def _normalize_score(self, raw_score: float, min_val: float = 0, max_val: float = 100) -> float:
        """Normalize score to 0-100 range."""
        return max(0, min(100, ((raw_score - min_val) / (max_val - min_val)) * 100))
    
    def _calculate_distance(self, lat1: float, lng1: float, lat2: float, lng2: float) -> float:
        """Calculate distance in km between two points."""
        from math import radians, sin, cos, sqrt, atan2
        
        R = 6371
        lat1, lng1, lat2, lng2 = map(radians, [lat1, lng1, lat2, lng2])
        dlat = lat2 - lat1
        dlng = lng2 - lng1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlng/2)**2
        return R * 2 * atan2(sqrt(a), sqrt(1-a))
    
    def _temporal_weight(self, incident_time: datetime, half_life_days: int = 30) -> float:
        """
        Calculate temporal weight for an incident.
        Recent incidents have higher weight.
        
        Args:
            incident_time: When the incident occurred
            half_life_days: Days after which weight is halved
            
        Returns:
            Weight between 0 and 1
        """
        age_days = (datetime.now(timezone.utc) - incident_time).days
        # Exponential decay
        from math import exp, log
        decay_rate = log(2) / half_life_days
        return exp(-decay_rate * age_days)
