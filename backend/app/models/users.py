"""
TravelSafe AI - User Models

Complete user management with profiles, emergency contacts, and settings.
"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    String, Boolean, DateTime, Integer, Text, ForeignKey, 
    Enum as SQLEnum, ARRAY, JSON
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
import enum

from app.core.database import Base


class TravelExperience(str, enum.Enum):
    NOVICE = "novice"
    INTERMEDIATE = "intermediate"
    EXPERIENCED = "experienced"
    EXPERT = "expert"


class RiskTolerance(str, enum.Enum):
    CONSERVATIVE = "conservative"
    MODERATE = "moderate"
    ADVENTUROUS = "adventurous"


class User(Base):
    """User account model."""
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(255))
    
    # Status
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    is_premium: Mapped[bool] = mapped_column(Boolean, default=False)
    premium_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    last_login_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Preferences
    language_code: Mapped[str] = mapped_column(String(10), default="en")
    timezone: Mapped[str] = mapped_column(String(50), default="UTC")
    
    # Settings JSONB for flexibility
    settings: Mapped[dict] = mapped_column(
        JSONB, 
        default=lambda: {
            "notifications": {
                "push": True,
                "email": True,
                "sms": False,
                "alert_severity_threshold": "warning"
            },
            "display": {
                "units": "metric",
                "theme": "dark"
            },
            "privacy": {
                "share_location": True,
                "anonymous_reports": False
            }
        }
    )
    
    # Relationships
    emergency_contacts: Mapped[List["UserEmergencyContact"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    travel_profile: Mapped[Optional["UserTravelProfile"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", uselist=False
    )
    trips: Mapped[List["Trip"]] = relationship(back_populates="user")
    check_ins: Mapped[List["UserCheckIn"]] = relationship(back_populates="user")


class UserEmergencyContact(Base):
    """Emergency contact for user."""
    __tablename__ = "user_emergency_contacts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE")
    )
    
    contact_name: Mapped[str] = mapped_column(String(255))
    relationship: Mapped[str] = mapped_column(String(100))
    phone_number: Mapped[str] = mapped_column(String(50))
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    priority_order: Mapped[int] = mapped_column(Integer, default=1)
    include_in_auto_alerts: Mapped[bool] = mapped_column(Boolean, default=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    
    user: Mapped["User"] = relationship(back_populates="emergency_contacts")


class UserTravelProfile(Base):
    """Travel profile with personal factors affecting safety."""
    __tablename__ = "user_travel_profiles"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True
    )
    
    experience_level: Mapped[str] = mapped_column(
        SQLEnum(TravelExperience), default=TravelExperience.INTERMEDIATE
    )
    risk_tolerance: Mapped[str] = mapped_column(
        SQLEnum(RiskTolerance), default=RiskTolerance.MODERATE
    )
    
    nationality: Mapped[Optional[str]] = mapped_column(String(3), nullable=True)  # ISO 3166-1 alpha-3
    gender: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    age_range: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    languages_spoken: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    
    # Encrypted medical conditions
    medical_conditions: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    
    user: Mapped["User"] = relationship(back_populates="travel_profile")


# Import here to avoid circular imports
from app.models.trips import Trip
from app.models.checkins import UserCheckIn
