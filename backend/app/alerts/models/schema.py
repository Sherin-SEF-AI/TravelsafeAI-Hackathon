"""
TravelSafe AI - Alert Type Taxonomy and Models

Comprehensive alert classification and data structures.
"""

from typing import Optional, List, Dict, Any, Set
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
from enum import Enum
import uuid


# ============================================================================
# Alert Type Taxonomy
# ============================================================================

class AlertType(str, Enum):
    """Types of safety alerts."""
    INCIDENT_ALERT = "incident_alert"           # New safety incidents
    ADVISORY_CHANGE = "advisory_change"         # Government advisory updates
    HEALTH_ALERT = "health_alert"               # Disease outbreaks/health warnings
    WEATHER_ALERT = "weather_alert"             # Severe weather/natural disasters
    CIVIL_UNREST = "civil_unrest"               # Protests/political instability
    TRAVEL_DISRUPTION = "travel_disruption"     # Transportation/infrastructure issues


class AlertSeverity(str, Enum):
    """Alert severity levels."""
    CRITICAL = "critical"    # Immediate action required, potential danger
    HIGH = "high"            # Significant safety concern requiring attention
    MODERATE = "moderate"    # Notable situation to be aware of
    LOW = "low"              # Informational awareness only


class AlertStatus(str, Enum):
    """Alert lifecycle status."""
    PENDING = "pending"        # Generated but not yet delivered
    ACTIVE = "active"          # Currently active situation
    ESCALATED = "escalated"    # Situation has worsened
    RESOLVING = "resolving"    # Situation improving
    RESOLVED = "resolved"      # All-clear, situation over
    EXPIRED = "expired"        # No longer relevant


class DeliveryChannel(str, Enum):
    """Alert delivery channels."""
    IN_APP = "in_app"
    PUSH = "push"
    EMAIL = "email"
    SMS = "sms"


class InteractionType(str, Enum):
    """User interaction types with alerts."""
    DELIVERED = "delivered"       # Successfully delivered
    VIEWED = "viewed"             # User saw the alert
    ACKNOWLEDGED = "acknowledged" # Explicitly marked as seen
    ACTED = "acted"               # Clicked for more info
    DISMISSED = "dismissed"       # Closed without interaction
    SUPPRESSED = "suppressed"     # User blocked similar alerts


# ============================================================================
# Core Alert Models
# ============================================================================

@dataclass
class GeoArea:
    """Geographic area affected by an alert."""
    center_lat: float
    center_lng: float
    radius_km: float
    
    # Optional polygon for precise areas
    polygon: Optional[List[tuple]] = None
    
    # Country/region info
    country_code: Optional[str] = None
    region_code: Optional[str] = None
    city: Optional[str] = None
    
    def contains_point(self, lat: float, lng: float) -> bool:
        """Check if a point is within the alert area."""
        import math
        
        # Simple distance check for circular area
        lat_diff = abs(lat - self.center_lat)
        lng_diff = abs(lng - self.center_lng)
        
        # Convert to approximate km
        lat_km = lat_diff * 111
        lng_km = lng_diff * 111 * math.cos(math.radians(self.center_lat))
        
        distance = math.sqrt(lat_km**2 + lng_km**2)
        return distance <= self.radius_km
    
    def to_dict(self) -> Dict:
        return {
            "center": {"lat": self.center_lat, "lng": self.center_lng},
            "radius_km": self.radius_km,
            "country_code": self.country_code,
            "city": self.city
        }


@dataclass
class AlertContent:
    """Generated content for an alert."""
    title: str                    # Max 80 chars
    summary: str                  # 1-2 sentences for preview
    full_details: str             # Complete description
    recommended_actions: List[str] # Specific guidance
    source_attribution: List[str] # Data sources
    
    # Localization
    language: str = "en"
    translations: Dict[str, Dict] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        return {
            "title": self.title,
            "summary": self.summary,
            "full_details": self.full_details,
            "recommended_actions": self.recommended_actions,
            "sources": self.source_attribution,
            "language": self.language
        }


@dataclass
class Alert:
    """
    Core alert model representing a safety situation.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # Classification
    alert_type: AlertType = AlertType.INCIDENT_ALERT
    severity: AlertSeverity = AlertSeverity.MODERATE
    status: AlertStatus = AlertStatus.PENDING
    
    # Geographic scope
    affected_area: Optional[GeoArea] = None
    
    # Content
    content: Optional[AlertContent] = None
    
    # Source data
    source_id: Optional[str] = None          # Original incident/data ID
    source_type: str = ""                     # Type of source data
    related_alerts: List[str] = field(default_factory=list)
    
    # Timing
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    
    # Escalation tracking
    escalation_history: List[Dict] = field(default_factory=list)
    last_escalation_check: Optional[datetime] = None
    
    # Resolution tracking
    resolved_at: Optional[datetime] = None
    resolution_reason: Optional[str] = None
    
    # Metrics
    users_notified: int = 0
    interactions: Dict[str, int] = field(default_factory=dict)
    
    def escalate(self, new_severity: AlertSeverity, reason: str):
        """Escalate alert to higher severity."""
        self.escalation_history.append({
            "from": self.severity.value,
            "to": new_severity.value,
            "reason": reason,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        self.severity = new_severity
        self.status = AlertStatus.ESCALATED
        self.updated_at = datetime.now(timezone.utc)
    
    def resolve(self, reason: str):
        """Mark alert as resolved."""
        self.status = AlertStatus.RESOLVED
        self.resolved_at = datetime.now(timezone.utc)
        self.resolution_reason = reason
        self.updated_at = datetime.now(timezone.utc)
    
    def is_active(self) -> bool:
        """Check if alert is currently active."""
        if self.status in [AlertStatus.RESOLVED, AlertStatus.EXPIRED]:
            return False
        
        now = datetime.now(timezone.utc)
        
        if self.valid_until and now > self.valid_until:
            return False
        
        return True
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "type": self.alert_type.value,
            "severity": self.severity.value,
            "status": self.status.value,
            "content": self.content.to_dict() if self.content else None,
            "affected_area": self.affected_area.to_dict() if self.affected_area else None,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "is_active": self.is_active(),
            "users_notified": self.users_notified
        }


@dataclass
class UserAlertInstance:
    """
    Personalized alert instance for a specific user.
    
    The same Alert can generate multiple UserAlertInstances,
    one per affected user.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # References
    alert_id: str = ""
    user_id: str = ""
    
    # Personalization
    relevance_score: float = 0.0      # 0-1, higher = more relevant
    proximity_km: Optional[float] = None
    location_type: str = "current"     # current, trip, saved_place
    
    # Delivery
    delivery_channels: List[DeliveryChannel] = field(default_factory=list)
    delivery_status: Dict[str, str] = field(default_factory=dict)
    
    # Interaction
    interactions: List[Dict] = field(default_factory=list)
    
    # Timing
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    delivered_at: Optional[datetime] = None
    viewed_at: Optional[datetime] = None
    
    # Suppression
    suppressed: bool = False
    suppression_reason: Optional[str] = None
    
    def record_interaction(self, interaction_type: InteractionType, metadata: Dict = None):
        """Record user interaction with alert."""
        self.interactions.append({
            "type": interaction_type.value,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "metadata": metadata or {}
        })
        
        if interaction_type == InteractionType.VIEWED:
            self.viewed_at = datetime.now(timezone.utc)
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "alert_id": self.alert_id,
            "relevance_score": self.relevance_score,
            "proximity_km": self.proximity_km,
            "location_type": self.location_type,
            "delivery_channels": [c.value for c in self.delivery_channels],
            "delivery_status": self.delivery_status,
            "created_at": self.created_at.isoformat(),
            "viewed_at": self.viewed_at.isoformat() if self.viewed_at else None
        }


# ============================================================================
# Alert Impact Radius Configuration
# ============================================================================

# Base impact radius by incident type (km)
ALERT_IMPACT_RADIUS = {
    # Critical - wide area
    AlertType.WEATHER_ALERT: {
        AlertSeverity.CRITICAL: 200,
        AlertSeverity.HIGH: 100,
        AlertSeverity.MODERATE: 50,
        AlertSeverity.LOW: 25
    },
    AlertType.CIVIL_UNREST: {
        AlertSeverity.CRITICAL: 50,
        AlertSeverity.HIGH: 25,
        AlertSeverity.MODERATE: 10,
        AlertSeverity.LOW: 5
    },
    AlertType.INCIDENT_ALERT: {
        AlertSeverity.CRITICAL: 25,  # Terrorism, major violence
        AlertSeverity.HIGH: 10,      # Serious crime
        AlertSeverity.MODERATE: 5,   # Notable incident
        AlertSeverity.LOW: 2         # Minor incident
    },
    AlertType.HEALTH_ALERT: {
        AlertSeverity.CRITICAL: 100,
        AlertSeverity.HIGH: 50,
        AlertSeverity.MODERATE: 25,
        AlertSeverity.LOW: 10
    },
    AlertType.ADVISORY_CHANGE: {
        AlertSeverity.CRITICAL: None,  # Country-wide
        AlertSeverity.HIGH: None,
        AlertSeverity.MODERATE: None,
        AlertSeverity.LOW: None
    },
    AlertType.TRAVEL_DISRUPTION: {
        AlertSeverity.CRITICAL: 50,
        AlertSeverity.HIGH: 25,
        AlertSeverity.MODERATE: 10,
        AlertSeverity.LOW: 5
    }
}


def get_impact_radius(alert_type: AlertType, severity: AlertSeverity) -> Optional[float]:
    """Get impact radius for an alert type and severity."""
    type_config = ALERT_IMPACT_RADIUS.get(alert_type, {})
    return type_config.get(severity, 10)  # Default 10km
