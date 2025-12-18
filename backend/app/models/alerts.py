"""
TravelSafe AI - Alert Models

Alert generation and delivery tracking.
"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    String, Integer, DateTime, Boolean, Text, ForeignKey,
    Enum as SQLEnum, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from geoalchemy2 import Geography
import uuid
import enum

from app.core.database import Base


class AlertType(str, enum.Enum):
    INCIDENT = "incident"
    ADVISORY = "advisory"
    HEALTH = "health"
    WEATHER = "weather"
    CIVIL_UNREST = "civil_unrest"
    OTHER = "other"


class DeliveryChannel(str, enum.Enum):
    PUSH = "push"
    EMAIL = "email"
    SMS = "sms"
    IN_APP = "in_app"


class Alert(Base):
    """Generated safety alert."""
    __tablename__ = "alerts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    
    alert_type: Mapped[str] = mapped_column(SQLEnum(AlertType))
    severity: Mapped[int] = mapped_column(Integer)  # 1-5
    
    # Affected area as PostGIS polygon or point with radius
    affected_area: Mapped[Optional[str]] = mapped_column(
        Geography(geometry_type='GEOMETRY', srid=4326),
        nullable=True
    )
    
    # Country/region for simpler queries
    country_code: Mapped[Optional[str]] = mapped_column(String(3), nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    title: Mapped[str] = mapped_column(String(500))
    message: Mapped[str] = mapped_column(Text)
    
    # Source reference
    source_type: Mapped[str] = mapped_column(String(50))  # incident, advisory, news
    source_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Extra data
    metadata: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    # Delivery tracking
    deliveries: Mapped[List["UserAlert"]] = relationship(back_populates="alert")

    __table_args__ = (
        Index('idx_alerts_area', 'affected_area', postgresql_using='gist'),
        Index('idx_alerts_active', 'is_active', 'severity'),
        Index('idx_alerts_country', 'country_code', 'is_active'),
    )


class UserAlert(Base):
    """Track alert delivery to users."""
    __tablename__ = "user_alerts"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    
    alert_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("alerts.id", ondelete="CASCADE")
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE")
    )
    
    delivered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    channel: Mapped[str] = mapped_column(SQLEnum(DeliveryChannel))
    
    is_read: Mapped[bool] = mapped_column(Boolean, default=False)
    read_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    is_acknowledged: Mapped[bool] = mapped_column(Boolean, default=False)
    acknowledged_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    alert: Mapped["Alert"] = relationship(back_populates="deliveries")

    __table_args__ = (
        Index('idx_user_alerts_user', 'user_id', 'is_read'),
    )


class UserCheckIn(Base):
    """Safety check-in records."""
    __tablename__ = "user_check_ins"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE")
    )
    
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    checked_in_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Location at check-in
    location: Mapped[Optional[str]] = mapped_column(
        Geography(geometry_type='POINT', srid=4326),
        nullable=True
    )
    
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending, completed, missed, escalated
    
    trip_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("trips.id", ondelete="SET NULL"),
        nullable=True
    )
    
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    user: Mapped["User"] = relationship(back_populates="check_ins")

    __table_args__ = (
        Index('idx_check_ins_user_status', 'user_id', 'status'),
        Index('idx_check_ins_scheduled', 'scheduled_at'),
    )
