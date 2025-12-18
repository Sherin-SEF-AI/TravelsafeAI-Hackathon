"""
TravelSafe AI - Health Integrations Package

Health data integrations including:
- WHO Disease Outbreak News
- CDC Travel Health Notices
- Medical facility database
- Health intelligence synthesis
"""

from .base import (
    HealthDataSourceBase,
    HealthAlert,
    DiseaseCategory,
    HealthRiskLevel,
    OutbreakStatus,
    VaccinationStatus,
    VaccinationRecommendation,
    MedicalFacility
)
from .who import WHODiseaseOutbreakIntegration
from .cdc import CDCTravelHealthIntegration
from .facilities import MedicalFacilityService, FacilitySearchResult
from .synthesis import HealthIntelligenceService, DestinationHealthProfile

__all__ = [
    # Base types
    "HealthDataSourceBase",
    "HealthAlert",
    "DiseaseCategory",
    "HealthRiskLevel",
    "OutbreakStatus",
    "VaccinationStatus",
    "VaccinationRecommendation",
    "MedicalFacility",
    # Integrations
    "WHODiseaseOutbreakIntegration",
    "CDCTravelHealthIntegration",
    # Services
    "MedicalFacilityService",
    "FacilitySearchResult",
    "HealthIntelligenceService",
    "DestinationHealthProfile"
]
