"""
TravelSafe AI - Safety Models

Complete safety zone and scoring models with PostGIS support.
"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    String, Integer, Float, DateTime, Text, ForeignKey,
    ARRAY, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
from geoalchemy2 import Geography
import uuid

from app.core.database import Base


class SafetyZone(Base):
    """Geographic zone with safety characteristics."""
    __tablename__ = "safety_zones"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255))
    
    # PostGIS Geography polygon for zone boundary
    boundary: Mapped[str] = mapped_column(
        Geography(geometry_type='POLYGON', srid=4326),
        nullable=True
    )
    # Center point for simple lookups
    center: Mapped[str] = mapped_column(
        Geography(geometry_type='POINT', srid=4326),
        nullable=True
    )
    
    country_code: Mapped[str] = mapped_column(String(3), index=True)
    region: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    zone_type: Mapped[str] = mapped_column(String(50))  # neighborhood, district, city, region
    
    base_safety_score: Mapped[int] = mapped_column(Integer, default=75)
    last_calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    
    data_sources: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    
    # Relationships
    scores: Mapped[List["SafetyScore"]] = relationship(back_populates="zone")

    __table_args__ = (
        Index('idx_safety_zones_boundary', 'boundary', postgresql_using='gist'),
        Index('idx_safety_zones_center', 'center', postgresql_using='gist'),
        Index('idx_safety_zones_country', 'country_code'),
    )


class SafetyScore(Base):
    """Historical and current safety scores."""
    __tablename__ = "safety_scores"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    zone_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("safety_zones.id", ondelete="CASCADE")
    )
    
    assessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    
    overall_score: Mapped[int] = mapped_column(Integer)  # 0-100
    
    # Category subscores as JSONB
    subscores: Mapped[dict] = mapped_column(
        JSONB,
        default=lambda: {
            "violent_crime": 75,
            "petty_crime": 75,
            "health_risk": 80,
            "natural_disaster": 85,
            "political_stability": 75,
            "infrastructure": 80,
            "scam_prevalence": 70
        }
    )
    
    methodology_version: Mapped[str] = mapped_column(String(20), default="v1.0")
    data_point_count: Mapped[int] = mapped_column(Integer, default=0)
    confidence_level: Mapped[float] = mapped_column(Float, default=0.8)
    
    zone: Mapped["SafetyZone"] = relationship(back_populates="scores")
    factors: Mapped[List["SafetyScoreFactor"]] = relationship(back_populates="score")

    __table_args__ = (
        Index('idx_safety_scores_zone_time', 'zone_id', 'assessed_at'),
    )


class SafetyScoreFactor(Base):
    """Explainability factors for safety scores."""
    __tablename__ = "safety_score_factors"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    score_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("safety_scores.id", ondelete="CASCADE")
    )
    
    category: Mapped[str] = mapped_column(String(50))
    description: Mapped[str] = mapped_column(Text)
    impact_value: Mapped[int] = mapped_column(Integer)  # positive or negative
    source_reference: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    confidence: Mapped[float] = mapped_column(Float, default=0.8)
    
    score: Mapped["SafetyScore"] = relationship(back_populates="factors")


class Incident(Base):
    """Safety-relevant incidents and events."""
    __tablename__ = "incidents"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    
    incident_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    
    # PostGIS location
    location: Mapped[str] = mapped_column(
        Geography(geometry_type='POINT', srid=4326)
    )
    
    incident_type: Mapped[str] = mapped_column(String(50))  # Uses enum from init.sql
    severity: Mapped[int] = mapped_column(Integer)  # 1-5
    
    title: Mapped[str] = mapped_column(String(500))
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    source_type: Mapped[str] = mapped_column(String(50))  # official, news, user_report, social_media
    source_url: Mapped[Optional[str]] = mapped_column(String(1000), nullable=True)
    
    verification_status: Mapped[str] = mapped_column(String(20), default="unverified")
    is_active: Mapped[bool] = mapped_column(default=True)
    
    country_code: Mapped[Optional[str]] = mapped_column(String(3), nullable=True)
    city: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    
    metadata: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    __table_args__ = (
        Index('idx_incidents_location', 'location', postgresql_using='gist'),
        Index('idx_incidents_time', 'incident_timestamp'),
        Index('idx_incidents_type_active', 'incident_type', 'is_active'),
    )


class GovernmentAdvisory(Base):
    """Official travel advisories from governments."""
    __tablename__ = "government_advisories"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    
    issuing_country: Mapped[str] = mapped_column(String(3), index=True)  # Who issued
    target_country: Mapped[str] = mapped_column(String(3), index=True)   # About which country
    
    advisory_level: Mapped[int] = mapped_column(Integer)  # 1-4 standard scale
    title: Mapped[str] = mapped_column(String(500))
    full_text: Mapped[str] = mapped_column(Text)
    
    effective_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expiration_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    regions_affected: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    risk_categories: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    
    source_url: Mapped[str] = mapped_column(String(1000))
    last_updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

    __table_args__ = (
        Index('idx_advisories_target', 'target_country', 'advisory_level'),
    )


class HealthAdvisory(Base):
    """Health-specific travel guidance."""
    __tablename__ = "health_advisories"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    
    affected_countries: Mapped[list] = mapped_column(ARRAY(String))
    
    concern_type: Mapped[str] = mapped_column(String(50))  # disease_outbreak, vaccination_required, etc.
    concern_name: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    
    severity: Mapped[int] = mapped_column(Integer)  # 1-5
    recommended_actions: Mapped[list] = mapped_column(ARRAY(String))
    
    source_org: Mapped[str] = mapped_column(String(255))
    source_url: Mapped[str] = mapped_column(String(1000))
    
    effective_date: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    expiration_date: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
