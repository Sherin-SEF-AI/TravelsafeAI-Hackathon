"""
TravelSafe AI - Environmental Hazard Data Base

Base classes for environmental and natural disaster data.
"""

from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from dataclasses import dataclass, field
from enum import Enum
import logging
import httpx

logger = logging.getLogger(__name__)


class HazardType(str, Enum):
    """Types of environmental hazards."""
    # Geological
    EARTHQUAKE = "earthquake"
    VOLCANIC_ACTIVITY = "volcanic"
    TSUNAMI = "tsunami"
    LANDSLIDE = "landslide"
    
    # Weather
    HURRICANE = "hurricane"
    TYPHOON = "typhoon"
    CYCLONE = "cyclone"
    TORNADO = "tornado"
    SEVERE_STORM = "severe_storm"
    FLOOD = "flood"
    DROUGHT = "drought"
    EXTREME_HEAT = "extreme_heat"
    EXTREME_COLD = "extreme_cold"
    WILDFIRE = "wildfire"
    BLIZZARD = "blizzard"
    
    # Air Quality
    POOR_AIR_QUALITY = "air_quality"
    SMOKE = "smoke"
    
    OTHER = "other"


class HazardSeverity(int, Enum):
    """Severity levels for hazards."""
    MINOR = 1       # Minimal impact
    MODERATE = 2    # Some impact
    SEVERE = 3      # Major impact
    EXTREME = 4     # Critical impact
    CATASTROPHIC = 5  # Life-threatening


class AlertStatus(str, Enum):
    """Alert status."""
    WATCH = "watch"       # Conditions favorable
    WARNING = "warning"   # Event imminent or occurring
    ADVISORY = "advisory" # Minor event
    EMERGENCY = "emergency"  # Immediate threat


@dataclass
class EnvironmentalAlert:
    """Standardized environmental/disaster alert."""
    id: str
    
    # Alert details
    title: str
    description: str
    hazard_type: HazardType
    severity: HazardSeverity
    status: AlertStatus
    
    # Location
    latitude: float
    longitude: float
    affected_radius_km: Optional[float] = None
    affected_areas: List[str] = field(default_factory=list)
    
    # Timing
    event_time: Optional[datetime] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    issued_time: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Hazard-specific data
    magnitude: Optional[float] = None      # Earthquake
    depth_km: Optional[float] = None       # Earthquake
    wind_speed_kmh: Optional[float] = None  # Storm
    category: Optional[int] = None          # Hurricane category
    aqi: Optional[int] = None               # Air quality index
    
    # Impact
    population_affected: Optional[int] = None
    tsunami_warning: bool = False
    
    # Recommendations
    protective_actions: List[str] = field(default_factory=list)
    
    # Source
    source_name: str = ""
    source_url: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "hazard_type": self.hazard_type.value,
            "severity": self.severity.value,
            "severity_text": self.severity.name,
            "status": self.status.value,
            "location": {
                "latitude": self.latitude,
                "longitude": self.longitude,
                "radius_km": self.affected_radius_km,
                "areas": self.affected_areas
            },
            "event_time": self.event_time.isoformat() if self.event_time else None,
            "magnitude": self.magnitude,
            "depth_km": self.depth_km,
            "wind_speed_kmh": self.wind_speed_kmh,
            "category": self.category,
            "aqi": self.aqi,
            "tsunami_warning": self.tsunami_warning,
            "protective_actions": self.protective_actions,
            "source": self.source_name,
            "source_url": self.source_url,
            "issued": self.issued_time.isoformat()
        }
    
    def distance_from(self, lat: float, lng: float) -> float:
        """Calculate distance in km from a point."""
        from math import radians, sin, cos, sqrt, atan2
        
        R = 6371  # Earth's radius in km
        lat1, lon1 = radians(self.latitude), radians(self.longitude)
        lat2, lon2 = radians(lat), radians(lng)
        
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        
        return R * c


class EnvironmentalDataSourceBase(ABC):
    """Abstract base class for environmental data sources."""
    
    SOURCE_NAME: str = "base"
    
    def __init__(self):
        self.client = httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            headers={"User-Agent": "TravelSafe-AI/2.0 (Environmental Data)"}
        )
        self._request_count = 0
    
    async def close(self):
        await self.client.aclose()
    
    @abstractmethod
    async def fetch_alerts(
        self,
        bbox: Optional[tuple] = None,
        min_severity: HazardSeverity = HazardSeverity.MINOR
    ) -> List[EnvironmentalAlert]:
        """Fetch environmental alerts."""
        pass
    
    async def _make_request(
        self,
        url: str,
        params: Optional[Dict] = None
    ) -> Optional[Any]:
        """Make HTTP request."""
        try:
            self._request_count += 1
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"[{self.SOURCE_NAME}] Request error: {e}")
            return None
