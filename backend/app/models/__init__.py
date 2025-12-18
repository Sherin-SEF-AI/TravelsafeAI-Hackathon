"""
TravelSafe AI - Database Models

Export all models for easy importing.
"""

from app.models.users import (
    User, UserEmergencyContact, UserTravelProfile,
    TravelExperience, RiskTolerance
)
from app.models.safety import (
    SafetyZone, SafetyScore, SafetyScoreFactor,
    Incident, GovernmentAdvisory, HealthAdvisory
)
from app.models.trips import (
    Trip, TripLocation, TripStatus, LocationType
)
from app.models.alerts import (
    Alert, UserAlert, UserCheckIn, AlertType, DeliveryChannel
)
from app.models.cultural import (
    CulturalGuidance, CulturalGuidanceEmbedding,
    MedicalFacility, UserIncidentReport
)

__all__ = [
    # Users
    "User", "UserEmergencyContact", "UserTravelProfile",
    "TravelExperience", "RiskTolerance",
    # Safety
    "SafetyZone", "SafetyScore", "SafetyScoreFactor",
    "Incident", "GovernmentAdvisory", "HealthAdvisory",
    # Trips
    "Trip", "TripLocation", "TripStatus", "LocationType",
    # Alerts
    "Alert", "UserAlert", "UserCheckIn", "AlertType", "DeliveryChannel",
    # Cultural
    "CulturalGuidance", "CulturalGuidanceEmbedding",
    "MedicalFacility", "UserIncidentReport",
]
