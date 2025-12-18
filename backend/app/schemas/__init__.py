"""
TravelSafe AI - Pydantic Schemas

Request/Response validation schemas.
"""

from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, date
from uuid import UUID
import enum


# =====================
# User Schemas
# =====================

class UserBase(BaseModel):
    email: EmailStr
    full_name: str


class UserCreate(UserBase):
    password: str = Field(min_length=8)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(UserBase):
    id: UUID
    is_active: bool
    is_premium: bool
    created_at: datetime

    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class EmergencyContactCreate(BaseModel):
    contact_name: str
    relationship: str
    phone_number: str
    email: Optional[EmailStr] = None
    priority_order: int = 1


class EmergencyContactResponse(EmergencyContactCreate):
    id: UUID

    class Config:
        from_attributes = True


# =====================
# Safety Schemas
# =====================

class SafetyScoreRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    country_code: Optional[str] = None


class CategoryScores(BaseModel):
    crime: int = Field(ge=0, le=100)
    health: int = Field(ge=0, le=100)
    political_stability: int = Field(ge=0, le=100)
    infrastructure: int = Field(ge=0, le=100)
    natural_disaster: int = Field(ge=0, le=100)


class RiskFactor(BaseModel):
    category: str
    type: str  # positive, negative, warning
    severity: str  # low, medium, high
    description: str


class TemporalAdjustment(BaseModel):
    local_hour: int
    period: str  # day, night, evening
    modifier: int
    message: str


class SafetyScoreResponse(BaseModel):
    location: str
    country: str
    latitude: float
    longitude: float
    overall_score: int = Field(ge=0, le=100)
    risk_level: str  # safe, low, moderate, high, extreme
    scores: CategoryScores
    factors: List[RiskFactor]
    temporal_adjustment: Optional[TemporalAdjustment] = None
    last_updated: datetime


# =====================
# Alert Schemas
# =====================

class AlertSeverity(str, enum.Enum):
    INFO = "info"
    ADVISORY = "advisory"
    WARNING = "warning"
    CRITICAL = "critical"


class AlertResponse(BaseModel):
    id: str
    type: str
    severity: str
    title: str
    description: str
    source: Optional[str] = None
    url: Optional[str] = None
    timestamp: datetime
    location: Optional[Dict[str, Any]] = None


class AlertSubscribeRequest(BaseModel):
    latitude: float
    longitude: float
    radius_km: float = 100
    severity_filter: List[str] = ["critical", "warning", "advisory"]


# =====================
# Trip Schemas
# =====================

class TripLocationCreate(BaseModel):
    name: str
    latitude: float
    longitude: float
    arrival_time: Optional[datetime] = None
    departure_time: Optional[datetime] = None
    location_type: str = "other"
    notes: Optional[str] = None


class TripCreate(BaseModel):
    name: str
    destination_country: str = Field(max_length=3)
    destination_city: Optional[str] = None
    start_date: date
    end_date: date
    locations: Optional[List[TripLocationCreate]] = None


class TripLocationResponse(TripLocationCreate):
    id: UUID
    sequence_order: int
    safety_score: Optional[int] = None

    class Config:
        from_attributes = True


class TripResponse(BaseModel):
    id: UUID
    name: str
    destination_country: str
    destination_city: Optional[str]
    start_date: date
    end_date: date
    status: str
    safety_briefing: Optional[Dict[str, Any]] = None
    locations: List[TripLocationResponse] = []
    created_at: datetime

    class Config:
        from_attributes = True


# =====================
# Chat Schemas
# =====================

class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    user_id: Optional[str] = "anonymous"
    location: Optional[Dict[str, float]] = None
    country_code: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    context_used: bool = False
    is_emergency: bool = False
    timestamp: datetime


# =====================
# Cultural Schemas
# =====================

class CulturalGuideResponse(BaseModel):
    name: str
    code: str
    dress_code: Dict[str, str]
    behavior: Dict[str, str]
    taboos: List[str]
    lgbtq_safety: Dict[str, Any]
    alcohol_drugs: Dict[str, str]
    emergency_numbers: Dict[str, str]


class CulturalQueryRequest(BaseModel):
    question: str
    country_code: Optional[str] = None


class CulturalQueryResponse(BaseModel):
    answer: str
    source: str
    country: Optional[str] = None


# =====================
# Emergency Schemas
# =====================

class EmergencyInfoResponse(BaseModel):
    country: str
    emergency_numbers: Dict[str, str]
    nearest_hospital: Optional[Dict[str, Any]] = None
    nearest_embassy: Optional[Dict[str, Any]] = None
    phrases: List[Dict[str, str]]


class PanicAlertRequest(BaseModel):
    user_id: str
    latitude: float
    longitude: float
    message: Optional[str] = None


class PanicAlertResponse(BaseModel):
    alert_id: str
    status: str
    contacts_notified: int
    timestamp: datetime


class CheckInCreate(BaseModel):
    scheduled_at: datetime
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    trip_id: Optional[UUID] = None
    notes: Optional[str] = None


class CheckInResponse(BaseModel):
    id: UUID
    scheduled_at: datetime
    checked_in_at: Optional[datetime]
    status: str

    class Config:
        from_attributes = True
