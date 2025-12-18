"""
TravelSafe AI - Cultural Intelligence Data Models

Comprehensive cultural content database schema.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from dataclasses import dataclass, field
from enum import Enum
import uuid


class SeverityLevel(str, Enum):
    """Severity level for cultural guidance."""
    INFORMATIONAL = "informational"  # Nice to know
    ADVISORY = "advisory"            # Important to follow
    WARNING = "warning"              # Could cause problems
    DANGER = "danger"                # Legal/safety risk


class SourceType(str, Enum):
    """Source type for cultural content."""
    OFFICIAL = "official"            # Government, tourism board
    CURATED = "curated"              # Expert compilation
    COMMUNITY = "community"          # Local contributors


class ReviewStatus(str, Enum):
    """Review status for content."""
    DRAFT = "draft"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    NEEDS_UPDATE = "needs_update"
    ARCHIVED = "archived"


# ============================================================================
# Cultural Topics (High-level categories)
# ============================================================================

@dataclass
class CulturalTopic:
    """
    Defines high-level cultural category.
    
    Topics are stable references used across all countries.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    topic_key: str = ""           # Stable key: "dress_code", "lgbtq_safety"
    display_name: str = ""        # Localized display name
    description: str = ""         # What this topic covers
    severity_potential: SeverityLevel = SeverityLevel.ADVISORY  # Max severity
    display_order: int = 0        # UI ordering
    icon: str = ""                # Icon identifier
    
    # Localization
    translations: Dict[str, Dict[str, str]] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "key": self.topic_key,
            "name": self.display_name,
            "description": self.description,
            "severity_potential": self.severity_potential.value,
            "order": self.display_order,
            "icon": self.icon
        }


# Predefined cultural topics
CULTURAL_TOPICS = [
    CulturalTopic(
        id="topic_dress_code",
        topic_key="dress_code",
        display_name="Dress Code & Attire",
        description="Clothing expectations and requirements",
        severity_potential=SeverityLevel.WARNING,
        display_order=1,
        icon="👔"
    ),
    CulturalTopic(
        id="topic_lgbtq_safety",
        topic_key="lgbtq_safety",
        display_name="LGBTQ+ Safety",
        description="Legal status and safety considerations for LGBTQ+ travelers",
        severity_potential=SeverityLevel.DANGER,
        display_order=2,
        icon="🏳️‍🌈"
    ),
    CulturalTopic(
        id="topic_religious_observance",
        topic_key="religious_observance",
        display_name="Religious Observances",
        description="Religious holidays, practices, and site etiquette",
        severity_potential=SeverityLevel.WARNING,
        display_order=3,
        icon="🕌"
    ),
    CulturalTopic(
        id="topic_photography",
        topic_key="photography",
        display_name="Photography Restrictions",
        description="Rules and norms around photography",
        severity_potential=SeverityLevel.DANGER,
        display_order=4,
        icon="📷"
    ),
    CulturalTopic(
        id="topic_substance_regulations",
        topic_key="substance_regulations",
        display_name="Substance Regulations",
        description="Alcohol, drugs, and medication rules",
        severity_potential=SeverityLevel.DANGER,
        display_order=5,
        icon="🍺"
    ),
    CulturalTopic(
        id="topic_gender_norms",
        topic_key="gender_norms",
        display_name="Gender Norms",
        description="Gender-specific expectations and restrictions",
        severity_potential=SeverityLevel.WARNING,
        display_order=6,
        icon="⚤"
    ),
    CulturalTopic(
        id="topic_social_etiquette",
        topic_key="social_etiquette",
        display_name="Social Etiquette",
        description="Greetings, gestures, and social interactions",
        severity_potential=SeverityLevel.ADVISORY,
        display_order=7,
        icon="🤝"
    ),
    CulturalTopic(
        id="topic_business_customs",
        topic_key="business_customs",
        display_name="Business Customs",
        description="Professional conduct and meeting etiquette",
        severity_potential=SeverityLevel.ADVISORY,
        display_order=8,
        icon="💼"
    ),
    CulturalTopic(
        id="topic_dining_customs",
        topic_key="dining_customs",
        display_name="Dining Customs",
        description="Food, dining etiquette, and tipping",
        severity_potential=SeverityLevel.INFORMATIONAL,
        display_order=9,
        icon="🍽️"
    ),
    CulturalTopic(
        id="topic_local_laws",
        topic_key="local_laws",
        display_name="Local Laws",
        description="Important laws that differ from common expectations",
        severity_potential=SeverityLevel.DANGER,
        display_order=10,
        icon="⚖️"
    ),
]


# ============================================================================
# Cultural Content (Actual guidance)
# ============================================================================

@dataclass
class CulturalContent:
    """
    Stores actual cultural guidance for a country/region.
    """
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # Geographic scope
    country_code: str = ""
    region_code: Optional[str] = None  # None = country-wide
    
    # Topic reference
    topic_id: str = ""
    topic_key: str = ""
    
    # Context
    context: str = "everywhere"  # "religious_sites", "business_meetings", etc.
    
    # Content
    title: str = ""
    content: str = ""  # Full guidance text (markdown supported)
    summary: str = ""  # Brief version
    
    # Metadata
    severity: SeverityLevel = SeverityLevel.ADVISORY
    source_type: SourceType = SourceType.CURATED
    source_references: List[str] = field(default_factory=list)
    
    # Status
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_reviewed: Optional[datetime] = None
    review_status: ReviewStatus = ReviewStatus.APPROVED
    
    # Vector embedding (for semantic search)
    embedding: Optional[List[float]] = None
    embedding_model: Optional[str] = None
    
    # Localization
    language: str = "en"
    translations: Dict[str, Dict[str, str]] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "country_code": self.country_code,
            "region_code": self.region_code,
            "topic_id": self.topic_id,
            "topic_key": self.topic_key,
            "context": self.context,
            "title": self.title,
            "content": self.content,
            "summary": self.summary,
            "severity": self.severity.value,
            "source_type": self.source_type.value,
            "sources": self.source_references,
            "review_status": self.review_status.value,
            "language": self.language,
            "updated_at": self.updated_at.isoformat()
        }


# ============================================================================
# Cultural Keywords (For traditional search)
# ============================================================================

@dataclass
class CulturalKeyword:
    """Keyword entry for fallback search."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    content_id: str = ""
    keyword: str = ""
    relevance_weight: float = 1.0  # 0-1


# ============================================================================
# Content Versions (Audit trail)
# ============================================================================

@dataclass
class ContentVersion:
    """Version history for content auditing."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    content_id: str = ""
    version_number: int = 1
    content_snapshot: Dict[str, Any] = field(default_factory=dict)
    changed_by: str = ""
    changed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    change_reason: str = ""


# ============================================================================
# Content Contribution
# ============================================================================

@dataclass
class ContentContribution:
    """User-submitted content contribution."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    contributor_id: str = ""
    content_id: Optional[str] = None  # None for new content
    contribution_type: str = "addition"  # addition, correction, update
    
    # Proposed content
    proposed_changes: Dict[str, Any] = field(default_factory=dict)
    
    # Review
    status: str = "pending"  # pending, approved, rejected
    reviewer_id: Optional[str] = None
    review_notes: str = ""
    
    submitted_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    reviewed_at: Optional[datetime] = None


@dataclass
class Contributor:
    """Verified local contributor."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = ""
    name: str = ""
    country_expertise: List[str] = field(default_factory=list)
    
    # Reputation
    contributions_submitted: int = 0
    contributions_accepted: int = 0
    reputation_score: float = 0.0
    
    # Verification
    is_verified: bool = False
    verified_at: Optional[datetime] = None
    verification_notes: str = ""


# ============================================================================
# Emergency Phrases
# ============================================================================

@dataclass
class EmergencyPhrase:
    """Essential safety phrase with translations."""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    phrase_key: str = ""          # "help", "police", "hospital"
    english_text: str = ""
    
    # Translations by language code
    translations: Dict[str, str] = field(default_factory=dict)
    
    # Phonetic guides by language code
    phonetics: Dict[str, str] = field(default_factory=dict)
    
    # Audio file URLs by language
    audio_urls: Dict[str, str] = field(default_factory=dict)
    
    category: str = "emergency"   # emergency, medical, general


# Predefined emergency phrases
EMERGENCY_PHRASES = [
    {"key": "help", "en": "Help!", "category": "emergency"},
    {"key": "police", "en": "Police!", "category": "emergency"},
    {"key": "hospital", "en": "Hospital", "category": "medical"},
    {"key": "doctor", "en": "I need a doctor", "category": "medical"},
    {"key": "fire", "en": "Fire!", "category": "emergency"},
    {"key": "no_understand", "en": "I don't understand", "category": "general"},
    {"key": "embassy", "en": "I need to call my embassy", "category": "emergency"},
    {"key": "emergency_call", "en": "Please call emergency services", "category": "emergency"},
    {"key": "ambulance", "en": "Ambulance!", "category": "medical"},
    {"key": "stop", "en": "Stop!", "category": "emergency"},
]
