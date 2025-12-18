"""
TravelSafe AI - Advisory Integrations Package

Government travel advisory integrations from:
- US State Department
- UK Foreign, Commonwealth & Development Office
- Australian Smartraveller
- Canadian Government
"""

from .base import (
    AdvisoryIntegrationBase,
    NormalizedAdvisory,
    RiskLevel,
    RiskCategory,
    CircuitBreaker,
    RateLimiter,
    CacheEntry
)
from .us_state_dept import USStateDepartmentIntegration
from .uk_fcdo import UKFCDOIntegration
from .au_smartraveller import AustralianSmartravellerIntegration
from .ca_government import CanadianGovernmentIntegration
from .aggregator import AdvisoryAggregationService, AggregatedAdvisory, SourceWeight

__all__ = [
    # Base
    "AdvisoryIntegrationBase",
    "NormalizedAdvisory",
    "RiskLevel",
    "RiskCategory",
    "CircuitBreaker",
    "RateLimiter",
    "CacheEntry",
    # Integrations
    "USStateDepartmentIntegration",
    "UKFCDOIntegration",
    "AustralianSmartravellerIntegration", 
    "CanadianGovernmentIntegration",
    # Aggregator
    "AdvisoryAggregationService",
    "AggregatedAdvisory",
    "SourceWeight"
]
