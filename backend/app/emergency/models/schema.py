"""Emergency module models."""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Optional
import uuid


class ContactPriority(Enum):
    """Priority levels for emergency contacts."""
    PRIMARY = 1
    SECONDARY = 2
    TERTIARY = 3


class SOSStatus(Enum):
    """Status of an SOS event."""
    INITIATED = "initiated"
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"
    RESOLVED = "resolved"


class CheckInStatus(Enum):
    """Status of a check-in."""
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    MISSED = "missed"
    ALERTED = "alerted"


class ShareStatus(Enum):
    """Status of a location share."""
    ACTIVE = "active"
    EXPIRED = "expired"
    REVOKED = "revoked"


@dataclass
class EmergencyContact:
    """A user's emergency contact."""
    id: str
    user_id: str
    name: str
    relationship: str
    phone: str
    email: Optional[str] = None
    priority: ContactPriority = ContactPriority.SECONDARY
    
    # What to share automatically during emergencies
    share_location: bool = True
    share_trip_details: bool = True
    send_sms_on_sos: bool = True
    send_email_on_sos: bool = True
    
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    @classmethod
    def create(cls, user_id: str, name: str, relationship: str, phone: str, **kwargs) -> "EmergencyContact":
        return cls(
            id=str(uuid.uuid4()),
            user_id=user_id,
            name=name,
            relationship=relationship,
            phone=phone,
            **kwargs
        )


@dataclass
class SOSEvent:
    """Record of an SOS activation."""
    id: str
    user_id: str
    status: SOSStatus
    
    # Location at time of SOS
    latitude: float
    longitude: float
    accuracy: Optional[float] = None
    
    # Context
    country_code: Optional[str] = None
    nearest_hospital_id: Optional[str] = None
    
    # Actions taken
    location_shared: bool = False
    sms_sent: bool = False
    email_sent: bool = False
    contacts_notified: list = field(default_factory=list)
    
    # Timestamps
    initiated_at: datetime = field(default_factory=datetime.utcnow)
    confirmed_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    
    # User notes
    notes: Optional[str] = None
    
    @classmethod
    def create(cls, user_id: str, latitude: float, longitude: float, **kwargs) -> "SOSEvent":
        return cls(
            id=str(uuid.uuid4()),
            user_id=user_id,
            status=SOSStatus.INITIATED,
            latitude=latitude,
            longitude=longitude,
            **kwargs
        )
    
    def confirm(self) -> None:
        """Mark SOS as confirmed (user completed countdown)."""
        self.status = SOSStatus.CONFIRMED
        self.confirmed_at = datetime.utcnow()
    
    def cancel(self) -> None:
        """Cancel the SOS (user pressed cancel during countdown)."""
        self.status = SOSStatus.CANCELLED
    
    def resolve(self, notes: Optional[str] = None) -> None:
        """Mark SOS as resolved."""
        self.status = SOSStatus.RESOLVED
        self.resolved_at = datetime.utcnow()
        self.notes = notes


@dataclass
class CheckInSchedule:
    """A user's check-in schedule."""
    id: str
    user_id: str
    
    # Schedule
    interval_hours: int = 24  # How often to check in
    grace_period_minutes: int = 30  # Time before reminder
    alert_delay_minutes: int = 60  # Time before alerting contacts
    
    # State
    is_active: bool = True
    next_due_at: Optional[datetime] = None
    last_check_in_at: Optional[datetime] = None
    
    # Trip association (optional)
    trip_id: Optional[str] = None
    
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    @classmethod
    def create(cls, user_id: str, interval_hours: int = 24, **kwargs) -> "CheckInSchedule":
        return cls(
            id=str(uuid.uuid4()),
            user_id=user_id,
            interval_hours=interval_hours,
            next_due_at=datetime.utcnow() + timedelta(hours=interval_hours),
            **kwargs
        )
    
    def record_check_in(self) -> None:
        """Record a successful check-in."""
        self.last_check_in_at = datetime.utcnow()
        self.next_due_at = datetime.utcnow() + timedelta(hours=self.interval_hours)
    
    def is_overdue(self) -> bool:
        """Check if check-in is overdue."""
        if not self.next_due_at:
            return False
        return datetime.utcnow() > self.next_due_at
    
    def should_remind(self) -> bool:
        """Check if reminder should be sent."""
        if not self.next_due_at:
            return False
        reminder_time = self.next_due_at + timedelta(minutes=self.grace_period_minutes)
        return datetime.utcnow() > reminder_time
    
    def should_alert_contacts(self) -> bool:
        """Check if contacts should be alerted."""
        if not self.next_due_at:
            return False
        alert_time = self.next_due_at + timedelta(minutes=self.alert_delay_minutes)
        return datetime.utcnow() > alert_time


@dataclass
class CheckInRecord:
    """Record of a check-in event."""
    id: str
    user_id: str
    schedule_id: str
    status: CheckInStatus
    
    # Location at check-in
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    
    # Timestamps
    scheduled_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    
    # If missed and alerted
    reminder_sent_at: Optional[datetime] = None
    contacts_alerted_at: Optional[datetime] = None
    
    @classmethod
    def create(cls, user_id: str, schedule_id: str, scheduled_at: datetime) -> "CheckInRecord":
        return cls(
            id=str(uuid.uuid4()),
            user_id=user_id,
            schedule_id=schedule_id,
            status=CheckInStatus.SCHEDULED,
            scheduled_at=scheduled_at
        )


@dataclass
class LocationShare:
    """A shared location link."""
    id: str
    user_id: str
    share_token: str  # Unique token for the share link
    status: ShareStatus
    
    # Current location (updated periodically while active)
    latitude: float
    longitude: float
    accuracy: Optional[float] = None
    last_updated_at: datetime = field(default_factory=datetime.utcnow)
    
    # Settings
    expires_at: datetime = field(default_factory=lambda: datetime.utcnow() + timedelta(hours=4))
    
    # Who it's shared with
    shared_with_contact_ids: list = field(default_factory=list)
    
    # Tracking
    view_count: int = 0
    last_viewed_at: Optional[datetime] = None
    viewers: list = field(default_factory=list)  # List of {contact_id, viewed_at}
    
    # SOS association (if created during SOS)
    sos_event_id: Optional[str] = None
    
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    @classmethod
    def create(
        cls, 
        user_id: str, 
        latitude: float, 
        longitude: float,
        duration_hours: float = 4.0,
        **kwargs
    ) -> "LocationShare":
        return cls(
            id=str(uuid.uuid4()),
            user_id=user_id,
            share_token=str(uuid.uuid4()).replace("-", "")[:16],
            status=ShareStatus.ACTIVE,
            latitude=latitude,
            longitude=longitude,
            expires_at=datetime.utcnow() + timedelta(hours=duration_hours),
            **kwargs
        )
    
    def update_location(self, latitude: float, longitude: float, accuracy: Optional[float] = None) -> None:
        """Update the shared location."""
        self.latitude = latitude
        self.longitude = longitude
        self.accuracy = accuracy
        self.last_updated_at = datetime.utcnow()
    
    def record_view(self, contact_id: Optional[str] = None) -> None:
        """Record that someone viewed the shared location."""
        self.view_count += 1
        self.last_viewed_at = datetime.utcnow()
        if contact_id:
            self.viewers.append({
                "contact_id": contact_id,
                "viewed_at": datetime.utcnow().isoformat()
            })
    
    def is_expired(self) -> bool:
        """Check if share has expired."""
        return datetime.utcnow() > self.expires_at
    
    def revoke(self) -> None:
        """Revoke the location share."""
        self.status = ShareStatus.REVOKED
    
    def get_share_url(self, base_url: str = "https://travelsafe.ai") -> str:
        """Get the shareable URL."""
        return f"{base_url}/share/{self.share_token}"


@dataclass
class EmergencyNumber:
    """Emergency number for a country."""
    country_code: str
    country_name: str
    
    # Emergency numbers
    police: str
    ambulance: str
    fire: str
    general_emergency: str  # Universal number like 112
    
    # Tourist-specific
    tourist_police: Optional[str] = None
    
    # Additional info
    notes: Optional[str] = None
    
    @classmethod
    def from_country_code(cls, country_code: str) -> Optional["EmergencyNumber"]:
        """Get emergency numbers for a country."""
        numbers = EMERGENCY_NUMBERS.get(country_code.upper())
        if not numbers:
            return None
        return cls(country_code=country_code.upper(), **numbers)


# Emergency numbers database (subset - would be complete in production)
EMERGENCY_NUMBERS = {
    "US": {
        "country_name": "United States",
        "police": "911",
        "ambulance": "911",
        "fire": "911",
        "general_emergency": "911",
    },
    "GB": {
        "country_name": "United Kingdom",
        "police": "999",
        "ambulance": "999",
        "fire": "999",
        "general_emergency": "112",
    },
    "FR": {
        "country_name": "France",
        "police": "17",
        "ambulance": "15",
        "fire": "18",
        "general_emergency": "112",
    },
    "DE": {
        "country_name": "Germany",
        "police": "110",
        "ambulance": "112",
        "fire": "112",
        "general_emergency": "112",
    },
    "JP": {
        "country_name": "Japan",
        "police": "110",
        "ambulance": "119",
        "fire": "119",
        "general_emergency": "110",
        "tourist_police": "03-3501-0110",
        "notes": "English-speaking police available at tourist police number",
    },
    "IN": {
        "country_name": "India",
        "police": "100",
        "ambulance": "102",
        "fire": "101",
        "general_emergency": "112",
        "tourist_police": "1363",
    },
    "SA": {
        "country_name": "Saudi Arabia",
        "police": "999",
        "ambulance": "997",
        "fire": "998",
        "general_emergency": "911",
    },
    "AE": {
        "country_name": "United Arab Emirates",
        "police": "999",
        "ambulance": "998",
        "fire": "997",
        "general_emergency": "999",
        "tourist_police": "800-2438",
    },
    "TH": {
        "country_name": "Thailand",
        "police": "191",
        "ambulance": "1669",
        "fire": "199",
        "general_emergency": "191",
        "tourist_police": "1155",
        "notes": "Tourist police available 24/7 with English speakers",
    },
    "AU": {
        "country_name": "Australia",
        "police": "000",
        "ambulance": "000",
        "fire": "000",
        "general_emergency": "000",
    },
    "BR": {
        "country_name": "Brazil",
        "police": "190",
        "ambulance": "192",
        "fire": "193",
        "general_emergency": "190",
    },
    "MX": {
        "country_name": "Mexico",
        "police": "911",
        "ambulance": "911",
        "fire": "911",
        "general_emergency": "911",
    },
    "EG": {
        "country_name": "Egypt",
        "police": "122",
        "ambulance": "123",
        "fire": "180",
        "general_emergency": "122",
        "tourist_police": "126",
    },
    "ZA": {
        "country_name": "South Africa",
        "police": "10111",
        "ambulance": "10177",
        "fire": "10177",
        "general_emergency": "112",
    },
    "CN": {
        "country_name": "China",
        "police": "110",
        "ambulance": "120",
        "fire": "119",
        "general_emergency": "110",
    },
    "IT": {
        "country_name": "Italy",
        "police": "113",
        "ambulance": "118",
        "fire": "115",
        "general_emergency": "112",
    },
    "ES": {
        "country_name": "Spain",
        "police": "091",
        "ambulance": "061",
        "fire": "080",
        "general_emergency": "112",
    },
}
