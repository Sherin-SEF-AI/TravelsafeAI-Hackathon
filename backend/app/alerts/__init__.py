"""
TravelSafe AI - Alert Intelligence System

Complete alert generation, targeting, and delivery.
"""

from .models import (
    AlertType,
    AlertSeverity,
    AlertStatus,
    DeliveryChannel,
    InteractionType,
    GeoArea,
    AlertContent,
    Alert,
    UserAlertInstance,
    ALERT_IMPACT_RADIUS,
    get_impact_radius
)
from .generation import (
    AlertGenerationPipeline,
    DeduplicationService,
    SituationCluster,
    EscalationService
)
from .targeting import (
    GeographicTargetingService,
    UserLocationInterest,
    RelevanceScoringService,
    UserAlertPreferences
)
from .delivery import (
    DeliveryOrchestrator,
    DeliveryResult,
    PushNotificationService,
    EmailAlertService,
    SMSAlertService,
    WebSocketNotificationService
)
from .interaction import (
    InteractionService,
    AlertHistoryService,
    AlertInteraction,
    PreferencesService,
    NotificationPreferences,
    SituationRoomService,
    Situation,
    SituationUpdate
)

__all__ = [
    # Models
    "AlertType",
    "AlertSeverity",
    "AlertStatus",
    "DeliveryChannel",
    "InteractionType",
    "GeoArea",
    "AlertContent",
    "Alert",
    "UserAlertInstance",
    "ALERT_IMPACT_RADIUS",
    "get_impact_radius",
    # Generation
    "AlertGenerationPipeline",
    "DeduplicationService",
    "SituationCluster",
    "EscalationService",
    # Targeting
    "GeographicTargetingService",
    "UserLocationInterest",
    "RelevanceScoringService",
    "UserAlertPreferences",
    # Delivery
    "DeliveryOrchestrator",
    "DeliveryResult",
    "PushNotificationService",
    "EmailAlertService",
    "SMSAlertService",
    "WebSocketNotificationService",
    # Interaction
    "InteractionService",
    "AlertHistoryService",
    "AlertInteraction",
    "PreferencesService",
    "NotificationPreferences",
    "SituationRoomService",
    "Situation",
    "SituationUpdate"
]
