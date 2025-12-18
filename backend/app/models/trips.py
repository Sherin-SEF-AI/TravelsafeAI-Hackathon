"""
TravelSafe AI - Trip Models

Travel itinerary management with location tracking.
"""

from datetime import datetime, date
from typing import Optional, List
from sqlalchemy import (
    String, Integer, DateTime, Date, Text, ForeignKey,
    Enum as SQLEnum, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from geoalchemy2 import Geography
import uuid
import enum

from app.core.database import Base


class TripStatus(str, enum.Enum):
    PLANNED = "planned"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class LocationType(str, enum.Enum):
    ACCOMMODATION = "accommodation"
    ATTRACTION = "attraction"
    RESTAURANT = "restaurant"
    TRANSPORTATION = "transportation"
    OTHER = "other"


class Trip(Base):
    """Travel itinerary."""
    __tablename__ = "trips"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE")
    )
    
    name: Mapped[str] = mapped_column(String(255))
    
    destination_country: Mapped[str] = mapped_column(String(3))
    destination_city: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)
    
    status: Mapped[str] = mapped_column(
        SQLEnum(TripStatus), default=TripStatus.PLANNED
    )
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    
    # Safety briefing data
    safety_briefing: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    packing_recommendations: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    # Relationships
    user: Mapped["User"] = relationship(back_populates="trips")
    locations: Mapped[List["TripLocation"]] = relationship(
        back_populates="trip", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index('idx_trips_user_status', 'user_id', 'status'),
        Index('idx_trips_dates', 'start_date', 'end_date'),
    )


class TripLocation(Base):
    """Specific location within a trip itinerary."""
    __tablename__ = "trip_locations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    trip_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("trips.id", ondelete="CASCADE")
    )
    
    name: Mapped[str] = mapped_column(String(255))
    
    # PostGIS location
    coordinates: Mapped[str] = mapped_column(
        Geography(geometry_type='POINT', srid=4326)
    )
    
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    arrival_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    departure_time: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    location_type: Mapped[str] = mapped_column(
        SQLEnum(LocationType), default=LocationType.OTHER
    )
    
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    sequence_order: Mapped[int] = mapped_column(Integer, default=0)
    
    # Safety data for this location
    safety_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    safety_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    trip: Mapped["Trip"] = relationship(back_populates="locations")

    __table_args__ = (
        Index('idx_trip_locations_coords', 'coordinates', postgresql_using='gist'),
    )


# Import to avoid circular
from app.models.users import User
