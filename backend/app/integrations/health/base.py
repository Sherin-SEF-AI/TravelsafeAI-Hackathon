"""
TravelSafe AI - Health Data Integration Base

Abstract base class and common types for health data sources.
"""

from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
from enum import Enum
import logging
import hashlib

import httpx

logger = logging.getLogger(__name__)


class DiseaseCategory(str, Enum):
    """Standardized disease/health risk categories."""
    # Infectious diseases
    RESPIRATORY = "respiratory"
    GASTROINTESTINAL = "gastrointestinal"
    VECTOR_BORNE = "vector_borne"  # Mosquito, tick, etc.
    WATER_BORNE = "water_borne"
    FOOD_BORNE = "food_borne"
    SEXUALLY_TRANSMITTED = "sexually_transmitted"
    ZOONOTIC = "zoonotic"  # Animal-to-human
    
    # Vaccine-preventable
    VACCINE_PREVENTABLE = "vaccine_preventable"
    
    # Emerging/special
    PANDEMIC = "pandemic"
    EPIDEMIC = "epidemic"
    HEMORRHAGIC = "hemorrhagic"
    NOVEL_PATHOGEN = "novel_pathogen"
    
    # Environmental
    ENVIRONMENTAL = "environmental"
    RADIATION = "radiation"
    CHEMICAL = "chemical"
    
    OTHER = "other"


class HealthRiskLevel(int, Enum):
    """Health risk levels for travelers."""
    MINIMAL = 1      # Normal precautions
    LOW = 2          # Enhanced awareness
    MODERATE = 3     # Enhanced precautions recommended
    HIGH = 4         # Reconsider travel
    CRITICAL = 5     # Avoid travel


class OutbreakStatus(str, Enum):
    """Status of disease outbreak."""
    NEW = "new"
    ONGOING = "ongoing"
    ESCALATING = "escalating"
    DECLINING = "declining"
    RESOLVED = "resolved"


class VaccinationStatus(str, Enum):
    """Vaccination requirement status."""
    REQUIRED = "required"        # Mandatory for entry
    RECOMMENDED = "recommended"  # Strongly advised
    ROUTINE = "routine"          # Standard immunization
    NONE = "none"                # Not needed


@dataclass
class HealthAlert:
    """Standardized health alert from any source."""
    id: str
    
    # Alert details
    title: str
    description: str
    disease_name: Optional[str] = None
    disease_category: DiseaseCategory = DiseaseCategory.OTHER
    
    # Risk assessment
    risk_level: HealthRiskLevel = HealthRiskLevel.LOW
    outbreak_status: OutbreakStatus = OutbreakStatus.ONGOING
    
    # Geographic scope
    affected_countries: List[str] = field(default_factory=list)
    affected_regions: List[str] = field(default_factory=list)
    
    # Statistics
    case_count: Optional[int] = None
    death_count: Optional[int] = None
    recovery_count: Optional[int] = None
    
    # Recommendations
    recommendations: List[str] = field(default_factory=list)
    vaccination_required: VaccinationStatus = VaccinationStatus.NONE
    
    # Traveler relevance
    traveler_relevant: bool = True
    affected_groups: List[str] = field(default_factory=list)  # e.g., "elderly", "immunocompromised"
    
    # Source
    source_name: str = ""
    source_url: Optional[str] = None
    published_date: Optional[datetime] = None
    last_updated: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Metadata
    raw_data: Optional[Dict] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API responses."""
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "disease_name": self.disease_name,
            "disease_category": self.disease_category.value,
            "risk_level": self.risk_level.value,
            "risk_level_text": self._risk_text(),
            "outbreak_status": self.outbreak_status.value,
            "affected_countries": self.affected_countries,
            "affected_regions": self.affected_regions,
            "case_count": self.case_count,
            "death_count": self.death_count,
            "recommendations": self.recommendations,
            "vaccination_required": self.vaccination_required.value,
            "traveler_relevant": self.traveler_relevant,
            "source_name": self.source_name,
            "source_url": self.source_url,
            "published_date": self.published_date.isoformat() if self.published_date else None,
            "last_updated": self.last_updated.isoformat()
        }
    
    def _risk_text(self) -> str:
        texts = {
            HealthRiskLevel.MINIMAL: "Practice usual precautions",
            HealthRiskLevel.LOW: "Be aware",
            HealthRiskLevel.MODERATE: "Practice enhanced precautions",
            HealthRiskLevel.HIGH: "Reconsider travel",
            HealthRiskLevel.CRITICAL: "Avoid all travel"
        }
        return texts.get(self.risk_level, "Unknown")


@dataclass
class VaccinationRecommendation:
    """Vaccination recommendation for a destination."""
    vaccine_name: str
    disease: str
    status: VaccinationStatus
    notes: Optional[str] = None
    timing: Optional[str] = None  # e.g., "2 weeks before travel"


@dataclass 
class MedicalFacility:
    """Medical facility information."""
    id: str
    name: str
    facility_type: str  # hospital, clinic, pharmacy, dentist
    
    # Location
    latitude: float
    longitude: float
    address: str
    city: str
    country_code: str
    
    # Contact
    phone: Optional[str] = None
    website: Optional[str] = None
    
    # Quality indicators
    accredited: bool = False
    accreditation_body: Optional[str] = None  # JCI, etc.
    rating: Optional[float] = None
    
    # Services
    emergency_services: bool = False
    english_speaking: bool = False
    specialties: List[str] = field(default_factory=list)
    
    # Metadata
    verified: bool = False
    last_verified: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "type": self.facility_type,
            "location": {
                "latitude": self.latitude,
                "longitude": self.longitude,
                "address": self.address,
                "city": self.city,
                "country": self.country_code
            },
            "phone": self.phone,
            "website": self.website,
            "accredited": self.accredited,
            "accreditation_body": self.accreditation_body,
            "emergency_services": self.emergency_services,
            "english_speaking": self.english_speaking,
            "specialties": self.specialties,
            "verified": self.verified
        }


class HealthDataSourceBase(ABC):
    """Abstract base class for health data sources."""
    
    SOURCE_NAME: str = "base"
    RATE_LIMIT_PER_MINUTE: int = 30
    
    def __init__(self):
        self.client = httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            headers={"User-Agent": "TravelSafe-AI/2.0 (Health Data Collector)"}
        )
        self._request_count = 0
    
    async def close(self):
        await self.client.aclose()
    
    @abstractmethod
    async def fetch_alerts(
        self,
        countries: Optional[List[str]] = None
    ) -> List[HealthAlert]:
        """Fetch health alerts."""
        pass
    
    @abstractmethod
    def _parse_response(self, data: Any) -> List[HealthAlert]:
        """Parse source-specific response."""
        pass
    
    async def _make_request(
        self,
        url: str,
        params: Optional[Dict] = None,
        headers: Optional[Dict] = None
    ) -> Optional[Any]:
        """Make HTTP request with error handling."""
        try:
            self._request_count += 1
            response = await self.client.get(url, params=params, headers=headers)
            response.raise_for_status()
            
            content_type = response.headers.get("content-type", "")
            if "xml" in content_type or "rss" in content_type:
                return response.text
            return response.json()
            
        except Exception as e:
            logger.error(f"[{self.SOURCE_NAME}] Request error: {e}")
            return None
    
    def _assess_risk_level(
        self,
        case_count: int = 0,
        death_count: int = 0,
        category: DiseaseCategory = DiseaseCategory.OTHER
    ) -> HealthRiskLevel:
        """Assess risk level based on outbreak data."""
        # High-risk categories
        if category in [DiseaseCategory.HEMORRHAGIC, DiseaseCategory.PANDEMIC]:
            return HealthRiskLevel.CRITICAL
        
        if category == DiseaseCategory.NOVEL_PATHOGEN:
            return HealthRiskLevel.HIGH
        
        # Calculate based on numbers
        if death_count >= 100:
            return HealthRiskLevel.CRITICAL
        elif death_count >= 10 or case_count >= 1000:
            return HealthRiskLevel.HIGH
        elif death_count > 0 or case_count >= 100:
            return HealthRiskLevel.MODERATE
        elif case_count >= 10:
            return HealthRiskLevel.LOW
        
        return HealthRiskLevel.MINIMAL
    
    def _is_traveler_relevant(self, description: str, category: DiseaseCategory) -> bool:
        """Determine if outbreak is relevant to travelers."""
        # Non-traveler indicators
        occupational = ["healthcare workers", "laboratory", "occupational", "nosocomial"]
        local_only = ["local transmission only", "contained", "single facility"]
        
        desc_lower = description.lower()
        
        for indicator in occupational + local_only:
            if indicator in desc_lower:
                return False
        
        # Generally relevant categories
        if category in [DiseaseCategory.VECTOR_BORNE, DiseaseCategory.FOOD_BORNE, 
                       DiseaseCategory.WATER_BORNE, DiseaseCategory.RESPIRATORY]:
            return True
        
        return True
    
    def get_stats(self) -> Dict[str, Any]:
        return {
            "source": self.SOURCE_NAME,
            "request_count": self._request_count
        }
