"""
TravelSafe AI - Incident Data Integration Base

Abstract base class and common types for all incident data sources.
"""

from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any, TypeVar
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
from enum import Enum
import asyncio
import logging
import hashlib
import json

import httpx

logger = logging.getLogger(__name__)


class IncidentCategory(str, Enum):
    """Standardized incident categories across all sources."""
    # Violence
    VIOLENT_CRIME = "violent_crime"
    ASSAULT = "assault"
    HOMICIDE = "homicide"
    SHOOTING = "shooting"
    STABBING = "stabbing"
    
    # Property
    THEFT = "theft"
    BURGLARY = "burglary"
    ROBBERY = "robbery"
    VEHICLE_THEFT = "vehicle_theft"
    VANDALISM = "vandalism"
    
    # Conflict
    ARMED_CONFLICT = "armed_conflict"
    TERRORISM = "terrorism"
    EXPLOSION = "explosion"
    CIVIL_UNREST = "civil_unrest"
    PROTEST = "protest"
    RIOT = "riot"
    
    # Other
    SCAM = "scam"
    HARASSMENT = "harassment"
    DRUG_RELATED = "drug_related"
    NATURAL_DISASTER = "natural_disaster"
    HEALTH_HAZARD = "health_hazard"
    TRAFFIC_ACCIDENT = "traffic_accident"
    KIDNAPPING = "kidnapping"
    OTHER = "other"


class IncidentSeverity(int, Enum):
    """Severity levels for incidents."""
    MINIMAL = 1      # Minor incidents
    LOW = 2          # Notable but not dangerous
    MODERATE = 3     # Exercise caution
    HIGH = 4         # Significant danger
    CRITICAL = 5     # Immediate threat to life


class VerificationStatus(str, Enum):
    """Verification status for incidents."""
    UNVERIFIED = "unverified"
    PENDING_REVIEW = "pending_review"
    CORROBORATED = "corroborated"  # Multiple sources
    VERIFIED = "verified"           # Official source
    DISPUTED = "disputed"


class SourceType(str, Enum):
    """Type of incident data source."""
    OFFICIAL = "official"       # Police, government
    NEWS = "news"               # News articles
    SOCIAL_MEDIA = "social"     # Social platforms
    USER_REPORT = "user"        # User-submitted
    CONFLICT_DATA = "conflict"  # ACLED, etc.
    OTHER = "other"             # Unknown/other source


@dataclass
class GeoLocation:
    """Geographic location with optional details."""
    latitude: float
    longitude: float
    accuracy_meters: Optional[float] = None
    address: Optional[str] = None
    city: Optional[str] = None
    country_code: Optional[str] = None


@dataclass
class IncidentRecord:
    """Standardized incident record from any source."""
    id: str  # Unique ID (source-specific or generated)
    
    # Core data
    category: IncidentCategory
    severity: IncidentSeverity
    title: str
    description: Optional[str] = None
    
    # Location
    location: Optional[GeoLocation] = None
    
    # Time
    incident_time: Optional[datetime] = None
    reported_time: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Source
    source_type: SourceType = SourceType.OTHER
    source_name: str = ""
    source_id: Optional[str] = None
    source_url: Optional[str] = None
    
    # Verification
    verification_status: VerificationStatus = VerificationStatus.UNVERIFIED
    confidence_score: float = 0.5
    
    # Conflict specific
    fatalities: Optional[int] = None
    injuries: Optional[int] = None
    actors: Optional[List[str]] = None
    
    # Metadata
    raw_data: Optional[Dict] = None
    tags: List[str] = field(default_factory=list)
    correlated_incident_ids: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for storage/API."""
        return {
            "id": self.id,
            "category": self.category.value,
            "severity": self.severity.value,
            "title": self.title,
            "description": self.description,
            "location": {
                "latitude": self.location.latitude,
                "longitude": self.location.longitude,
                "accuracy": self.location.accuracy_meters,
                "address": self.location.address,
                "city": self.location.city,
                "country_code": self.location.country_code
            } if self.location else None,
            "incident_time": self.incident_time.isoformat() if self.incident_time else None,
            "reported_time": self.reported_time.isoformat(),
            "source_type": self.source_type.value,
            "source_name": self.source_name,
            "source_url": self.source_url,
            "verification_status": self.verification_status.value,
            "confidence_score": self.confidence_score,
            "fatalities": self.fatalities,
            "injuries": self.injuries,
            "tags": self.tags
        }
    
    def generate_hash(self) -> str:
        """Generate deduplication hash based on key attributes."""
        key_data = f"{self.category.value}|{self.location.latitude if self.location else ''}|{self.location.longitude if self.location else ''}|{self.incident_time.date() if self.incident_time else ''}|{self.title[:50]}"
        return hashlib.md5(key_data.encode()).hexdigest()


@dataclass
class SyncState:
    """Track sync state for incremental fetching."""
    source_name: str
    last_sync_time: datetime
    last_event_id: Optional[str] = None
    records_synced: int = 0
    errors: List[str] = field(default_factory=list)


class IncidentDataSourceBase(ABC):
    """
    Abstract base class for incident data sources.
    
    Provides:
    - HTTP client with retry logic
    - Rate limiting
    - Caching
    - Incremental sync support
    """
    
    SOURCE_NAME: str = "base"
    SOURCE_TYPE: SourceType = SourceType.OTHER
    RATE_LIMIT_PER_MINUTE: int = 30
    
    def __init__(self):
        self.client = httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            headers={"User-Agent": "TravelSafe-AI/2.0 (Incident Data Collector)"}
        )
        
        self._request_count = 0
        self._last_sync: Optional[SyncState] = None
        self._rate_limit_tokens = self.RATE_LIMIT_PER_MINUTE
        self._last_rate_reset = datetime.now(timezone.utc)
    
    async def close(self):
        """Close HTTP client."""
        await self.client.aclose()
    
    @abstractmethod
    async def fetch_incidents(
        self,
        since: Optional[datetime] = None,
        until: Optional[datetime] = None,
        bbox: Optional[tuple] = None,  # (min_lat, min_lon, max_lat, max_lon)
        country_codes: Optional[List[str]] = None
    ) -> List[IncidentRecord]:
        """Fetch incidents with optional filters."""
        pass
    
    @abstractmethod
    async def fetch_incremental(self) -> List[IncidentRecord]:
        """Fetch only new incidents since last sync."""
        pass
    
    @abstractmethod
    def _parse_response(self, data: Any) -> List[IncidentRecord]:
        """Parse source-specific response."""
        pass
    
    @abstractmethod
    def _map_category(self, source_category: str) -> IncidentCategory:
        """Map source-specific category to standard category."""
        pass
    
    async def _make_request(
        self,
        url: str,
        method: str = "GET",
        params: Optional[Dict] = None,
        json_data: Optional[Dict] = None,
        max_retries: int = 3
    ) -> Optional[Any]:
        """Make HTTP request with rate limiting and retries."""
        
        # Rate limiting
        await self._wait_for_rate_limit()
        
        for attempt in range(max_retries):
            try:
                self._request_count += 1
                
                logger.info(f"[{self.SOURCE_NAME}] Request {url} (attempt {attempt + 1})")
                
                if method == "GET":
                    response = await self.client.get(url, params=params)
                else:
                    response = await self.client.post(url, params=params, json=json_data)
                
                response.raise_for_status()
                
                return response.json()
                
            except httpx.HTTPStatusError as e:
                logger.warning(f"[{self.SOURCE_NAME}] HTTP {e.response.status_code}: {e}")
                if e.response.status_code == 429:
                    await asyncio.sleep(60)  # Rate limited
                elif e.response.status_code >= 500:
                    await asyncio.sleep(2 ** attempt)
                else:
                    break  # Client error, don't retry
                    
            except Exception as e:
                logger.error(f"[{self.SOURCE_NAME}] Error: {e}")
                await asyncio.sleep(2 ** attempt)
        
        return None
    
    async def _wait_for_rate_limit(self):
        """Wait if rate limit exceeded."""
        now = datetime.now(timezone.utc)
        
        # Reset tokens every minute
        if (now - self._last_rate_reset).total_seconds() >= 60:
            self._rate_limit_tokens = self.RATE_LIMIT_PER_MINUTE
            self._last_rate_reset = now
        
        if self._rate_limit_tokens <= 0:
            wait_time = 60 - (now - self._last_rate_reset).total_seconds()
            if wait_time > 0:
                logger.debug(f"[{self.SOURCE_NAME}] Rate limited, waiting {wait_time:.1f}s")
                await asyncio.sleep(wait_time)
                self._rate_limit_tokens = self.RATE_LIMIT_PER_MINUTE
                self._last_rate_reset = datetime.now(timezone.utc)
        
        self._rate_limit_tokens -= 1
    
    def _assess_severity(
        self,
        category: IncidentCategory,
        fatalities: int = 0,
        description: str = ""
    ) -> IncidentSeverity:
        """Assess incident severity based on category and details."""
        
        # Critical categories
        if category in [IncidentCategory.TERRORISM, IncidentCategory.ARMED_CONFLICT]:
            return IncidentSeverity.CRITICAL
        
        if fatalities > 0:
            if fatalities >= 10:
                return IncidentSeverity.CRITICAL
            elif fatalities >= 3:
                return IncidentSeverity.HIGH
            else:
                return IncidentSeverity.MODERATE
        
        # Category-based defaults
        severity_map = {
            IncidentCategory.HOMICIDE: IncidentSeverity.HIGH,
            IncidentCategory.SHOOTING: IncidentSeverity.HIGH,
            IncidentCategory.EXPLOSION: IncidentSeverity.HIGH,
            IncidentCategory.RIOT: IncidentSeverity.MODERATE,
            IncidentCategory.VIOLENT_CRIME: IncidentSeverity.MODERATE,
            IncidentCategory.ROBBERY: IncidentSeverity.MODERATE,
            IncidentCategory.ASSAULT: IncidentSeverity.MODERATE,
            IncidentCategory.THEFT: IncidentSeverity.LOW,
            IncidentCategory.BURGLARY: IncidentSeverity.LOW,
            IncidentCategory.PROTEST: IncidentSeverity.LOW,
            IncidentCategory.VANDALISM: IncidentSeverity.MINIMAL,
        }
        
        return severity_map.get(category, IncidentSeverity.LOW)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get source statistics."""
        return {
            "source": self.SOURCE_NAME,
            "request_count": self._request_count,
            "last_sync": self._last_sync.last_sync_time.isoformat() if self._last_sync else None,
            "records_synced": self._last_sync.records_synced if self._last_sync else 0
        }
