"""Emergency module package."""

from .models import (
    EmergencyContact,
    SOSEvent,
    SOSStatus,
    CheckInSchedule,
    CheckInRecord,
    CheckInStatus,
    LocationShare,
    ShareStatus,
    EmergencyNumber,
    ContactPriority,
    EMERGENCY_NUMBERS,
)

from .services import (
    SOSService,
    sos_service,
    SOSActivationResult,
    CheckInService,
    checkin_service,
    LocationSharingService,
    location_sharing_service,
)

__all__ = [
    # Models
    "EmergencyContact",
    "SOSEvent",
    "SOSStatus",
    "CheckInSchedule",
    "CheckInRecord",
    "CheckInStatus",
    "LocationShare",
    "ShareStatus",
    "EmergencyNumber",
    "ContactPriority",
    "EMERGENCY_NUMBERS",
    # Services
    "SOSService",
    "sos_service",
    "SOSActivationResult",
    "CheckInService",
    "checkin_service",
    "LocationSharingService",
    "location_sharing_service",
]
