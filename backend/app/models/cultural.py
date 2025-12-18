"""
TravelSafe AI - Cultural Guidance Models

Cultural intelligence with embeddings for semantic search.
"""

from datetime import datetime
from typing import Optional, List
from sqlalchemy import (
    String, Integer, DateTime, Text, ForeignKey, ARRAY, Index
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid

from app.core.database import Base


class CulturalGuidance(Base):
    """Cultural safety guidance entries."""
    __tablename__ = "cultural_guidance"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    
    country_code: Mapped[str] = mapped_column(String(3), index=True)
    region_code: Mapped[Optional[str]] = mapped_column(String(10), nullable=True)
    
    category: Mapped[str] = mapped_column(String(50))  # dress_code, behavior, lgbtq_safety, etc.
    title: Mapped[str] = mapped_column(String(255))
    guidance_text: Mapped[str] = mapped_column(Text)
    
    severity: Mapped[str] = mapped_column(String(20))  # informational, important, serious_consequences
    applicable_contexts: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    
    source_references: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    
    # Embedding for semantic search
    embedding: Mapped[Optional["CulturalGuidanceEmbedding"]] = relationship(
        back_populates="guidance", uselist=False
    )

    __table_args__ = (
        Index('idx_cultural_country_cat', 'country_code', 'category'),
    )


class CulturalGuidanceEmbedding(Base):
    """Vector embeddings for semantic search."""
    __tablename__ = "cultural_guidance_embeddings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    guidance_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("cultural_guidance.id", ondelete="CASCADE"), unique=True
    )
    
    # Store embedding as JSONB (array of floats)
    # In production, use pgvector extension for proper vector ops
    embedding_vector: Mapped[list] = mapped_column(JSONB)
    embedding_model: Mapped[str] = mapped_column(String(50))
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    
    guidance: Mapped["CulturalGuidance"] = relationship(back_populates="embedding")


class MedicalFacility(Base):
    """Healthcare facilities worldwide."""
    __tablename__ = "medical_facilities"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    
    name: Mapped[str] = mapped_column(String(255))
    facility_type: Mapped[str] = mapped_column(String(50))  # hospital, clinic, pharmacy, emergency_room
    
    # Location stored as lat/lng in JSONB for simplicity without PostGIS in some deployments
    location: Mapped[dict] = mapped_column(JSONB)  # {lat, lng}
    address: Mapped[str] = mapped_column(Text)
    
    country_code: Mapped[str] = mapped_column(String(3), index=True)
    city: Mapped[str] = mapped_column(String(255))
    
    phone_numbers: Mapped[list] = mapped_column(ARRAY(String))
    operating_hours: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)
    
    has_emergency: Mapped[bool] = mapped_column(default=False)
    english_speaking: Mapped[bool] = mapped_column(default=False)
    accepts_international_insurance: Mapped[bool] = mapped_column(default=False)
    
    specialties: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    quality_rating: Mapped[Optional[float]] = mapped_column(nullable=True)
    
    last_verified_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index('idx_medical_country_city', 'country_code', 'city'),
    )


class UserIncidentReport(Base):
    """Crowdsourced safety reports."""
    __tablename__ = "user_incident_reports"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True  # Allow anonymous
    )
    
    reported_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    incident_time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    
    location: Mapped[dict] = mapped_column(JSONB)  # {lat, lng}
    
    incident_type: Mapped[str] = mapped_column(String(50))
    severity: Mapped[int] = mapped_column(Integer)  # 1-5
    
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text)
    
    photo_urls: Mapped[Optional[list]] = mapped_column(ARRAY(String), nullable=True)
    
    verification_status: Mapped[str] = mapped_column(String(20), default="unverified")
    helpful_count: Mapped[int] = mapped_column(Integer, default=0)
    flag_count: Mapped[int] = mapped_column(Integer, default=0)
    
    is_visible: Mapped[bool] = mapped_column(default=True)
