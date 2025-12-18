"""
TravelSafe AI - Incident Integrations Package

Crime and incident data integrations including:
- ACLED conflict data
- City crime portals (NYC, London, etc.)
- News monitoring
- Social media monitoring
- Correlation engine
- Verification workflow
- Pipeline orchestrator
"""

from .base import (
    IncidentDataSourceBase,
    IncidentRecord,
    IncidentCategory,
    IncidentSeverity,
    VerificationStatus,
    SourceType,
    GeoLocation,
    SyncState
)
from .acled import ACLEDIntegration
from .city_data import (
    CityDataPortalBase,
    NYCCrimeDataIntegration,
    LondonCrimeDataIntegration
)
from .news import NewsIncidentDetector
from .social import SocialMediaMonitor
from .correlation import IncidentCorrelationEngine, CorrelatedIncident
from .verification import VerificationWorkflow
from .pipeline import IncidentPipelineOrchestrator

__all__ = [
    # Base types
    "IncidentDataSourceBase",
    "IncidentRecord",
    "IncidentCategory",
    "IncidentSeverity",
    "VerificationStatus",
    "SourceType",
    "GeoLocation",
    "SyncState",
    # Sources
    "ACLEDIntegration",
    "CityDataPortalBase",
    "NYCCrimeDataIntegration",
    "LondonCrimeDataIntegration",
    "NewsIncidentDetector",
    "SocialMediaMonitor",
    # Processing
    "IncidentCorrelationEngine",
    "CorrelatedIncident",
    "VerificationWorkflow",
    "IncidentPipelineOrchestrator",
]
