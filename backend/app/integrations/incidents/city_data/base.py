"""
TravelSafe AI - City Crime Data Portal Base

Abstract base class for city-level crime data integrations.
"""

from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging

from ..base import (
    IncidentDataSourceBase, IncidentRecord, IncidentCategory,
    IncidentSeverity, VerificationStatus, SourceType, GeoLocation, SyncState
)

logger = logging.getLogger(__name__)


class CityDataPortalBase(IncidentDataSourceBase):
    """
    Base class for city crime data portal integrations.
    
    Each city implementation handles:
    - Fetching from city's open data API
    - Category mapping to standard categories
    - Geocoding if needed
    - Deduplication
    """
    
    SOURCE_TYPE = SourceType.OFFICIAL
    CITY_NAME: str = ""
    COUNTRY_CODE: str = ""
    
    # City bounds for validation
    CITY_BOUNDS: tuple = (0, 0, 0, 0)  # (min_lat, min_lon, max_lat, max_lon)
    
    # Deduplication
    _seen_ids: set = None
    
    def __init__(self):
        super().__init__()
        self._seen_ids = set()
    
    def _is_within_bounds(self, lat: float, lng: float) -> bool:
        """Check if coordinates are within city bounds."""
        min_lat, min_lon, max_lat, max_lon = self.CITY_BOUNDS
        return min_lat <= lat <= max_lat and min_lon <= lng <= max_lon
    
    def _deduplicate(self, incident: IncidentRecord) -> bool:
        """
        Check if incident is a duplicate.
        Returns True if this is a NEW incident (not duplicate).
        """
        incident_hash = incident.generate_hash()
        
        if incident_hash in self._seen_ids:
            return False
        
        self._seen_ids.add(incident_hash)
        
        # Keep set size manageable
        if len(self._seen_ids) > 100000:
            # Remove oldest entries (convert to list, take last 50k)
            self._seen_ids = set(list(self._seen_ids)[-50000:])
        
        return True
    
    async def fetch_incremental(self) -> List[IncidentRecord]:
        """Fetch new incidents since last sync."""
        since = None
        
        if self._last_sync:
            since = self._last_sync.last_sync_time
        else:
            since = datetime.now(timezone.utc) - timedelta(days=7)
        
        incidents = await self.fetch_incidents(since=since)
        
        # Deduplicate
        new_incidents = [i for i in incidents if self._deduplicate(i)]
        
        self._last_sync = SyncState(
            source_name=self.SOURCE_NAME,
            last_sync_time=datetime.now(timezone.utc),
            records_synced=len(new_incidents)
        )
        
        logger.info(f"[{self.SOURCE_NAME}] {len(new_incidents)} new incidents (filtered from {len(incidents)})")
        
        return new_incidents
