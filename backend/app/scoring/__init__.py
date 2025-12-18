"""
TravelSafe AI - Safety Scoring Engine Package

Complete safety scoring system with:
- 7 category scorers
- Score aggregation
- Temporal adjustments
- Personal risk adjustments
- Multi-resolution geographic scoring
- Redis caching with tiered TTL
- Real-time WebSocket updates
- Score history and trend analysis
"""

from .base import (
    BaseCategoryScorer,
    CategoryScore,
    AggregatedScore,
    ScoreFactor,
    GeoLocation,
    TimeContext,
    UserProfile,
    RiskCategory,
    ConfidenceLevel
)
from .aggregator import ScoreAggregationService, DEFAULT_WEIGHTS
from .temporal import TemporalAdjustmentService
from .personalization import PersonalRiskAdjustmentService
from .resolution import GeographicResolutionSystem
from .scorers import (
    ViolentCrimeScorer,
    PettyCrimeScorer,
    HealthRiskScorer,
    NaturalDisasterScorer,
    PoliticalStabilityScorer,
    InfrastructureScorer,
    ScamPrevalenceScorer
)
from .cache import (
    ScoreCacheService,
    CacheWarmingService,
    CacheInvalidationService,
    RealTimeUpdateService,
    IncidentImpactService,
    ScoreHistoryService,
    DataFreshnessService,
    TTL_STRATEGY
)

__all__ = [
    # Base types
    "BaseCategoryScorer",
    "CategoryScore",
    "AggregatedScore",
    "ScoreFactor",
    "GeoLocation",
    "TimeContext",
    "UserProfile",
    "RiskCategory",
    "ConfidenceLevel",
    # Core Services
    "ScoreAggregationService",
    "TemporalAdjustmentService",
    "PersonalRiskAdjustmentService",
    "GeographicResolutionSystem",
    "DEFAULT_WEIGHTS",
    # Scorers
    "ViolentCrimeScorer",
    "PettyCrimeScorer",
    "HealthRiskScorer",
    "NaturalDisasterScorer",
    "PoliticalStabilityScorer",
    "InfrastructureScorer",
    "ScamPrevalenceScorer",
    # Cache Services
    "ScoreCacheService",
    "CacheWarmingService",
    "CacheInvalidationService",
    "RealTimeUpdateService",
    "IncidentImpactService",
    "ScoreHistoryService",
    "DataFreshnessService",
    "TTL_STRATEGY"
]

