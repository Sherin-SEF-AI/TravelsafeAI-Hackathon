"""
TravelSafe AI - Score Caching Package

Redis-based caching with real-time updates and monitoring.
"""

from .caching import (
    ScoreCacheService,
    CacheWarmingService,
    CacheKey,
    TTL_STRATEGY
)
from .invalidation import (
    CacheInvalidationService,
    InvalidationEvent
)
from .realtime import (
    RealTimeUpdateService,
    ActiveSubscription,
    SIGNIFICANCE_THRESHOLD
)
from .incident_stream import (
    IncidentImpactService,
    ActiveIncident,
    INCIDENT_IMPACT_RADIUS
)
from .history import (
    ScoreHistoryService,
    ScoreSnapshot,
    TrendAnalysis
)
from .freshness import (
    DataFreshnessService,
    DataSourceStatus,
    FreshnessAlert,
    EXPECTED_UPDATE_FREQUENCY
)

__all__ = [
    # Caching
    "ScoreCacheService",
    "CacheWarmingService",
    "CacheKey",
    "TTL_STRATEGY",
    # Invalidation
    "CacheInvalidationService",
    "InvalidationEvent",
    # Real-time
    "RealTimeUpdateService",
    "ActiveSubscription",
    "SIGNIFICANCE_THRESHOLD",
    # Incident streaming
    "IncidentImpactService",
    "ActiveIncident",
    "INCIDENT_IMPACT_RADIUS",
    # History
    "ScoreHistoryService",
    "ScoreSnapshot",
    "TrendAnalysis",
    # Freshness
    "DataFreshnessService",
    "DataSourceStatus",
    "FreshnessAlert",
    "EXPECTED_UPDATE_FREQUENCY"
]
