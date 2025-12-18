"""
TravelSafe AI - Cache Invalidation System

Triggered invalidation based on data changes.
"""

from typing import Optional, List, Dict, Any, Set
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
import logging
import asyncio

from .caching import ScoreCacheService, CacheKey
from ..base import GeoLocation, RiskCategory

logger = logging.getLogger(__name__)


@dataclass
class InvalidationEvent:
    """Event triggering cache invalidation."""
    event_type: str  # incident, advisory, disaster, health
    timestamp: datetime
    
    # Geographic scope
    country_code: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    radius_km: float = 10.0
    
    # Affected categories
    affected_categories: List[RiskCategory] = field(default_factory=list)
    
    # Priority for recalculation
    priority: str = "normal"  # low, normal, high, critical


class CacheInvalidationService:
    """
    Manages cache invalidation triggered by data changes.
    
    Features:
    - Geographic intersection detection
    - Batch invalidation
    - Priority-based recalculation
    - High-priority zone tracking
    """
    
    def __init__(self, cache_service: ScoreCacheService):
        self.cache = cache_service
        
        # Batch invalidation queue
        self._pending_invalidations: List[InvalidationEvent] = []
        self._batch_interval = timedelta(seconds=5)
        self._last_batch = datetime.now(timezone.utc)
        
        # High-priority zones for immediate recalculation
        self._high_priority_zones: Set[str] = set()
        
        # Invalidation callbacks
        self._callbacks: List[callable] = []
    
    def register_callback(self, callback: callable):
        """Register callback for invalidation events."""
        self._callbacks.append(callback)
    
    async def on_incident_data(
        self,
        latitude: float,
        longitude: float,
        category: RiskCategory,
        severity: int = 3
    ):
        """Handle new incident data."""
        # Calculate impact radius based on severity
        radius_km = 5.0 if severity <= 2 else (10.0 if severity <= 3 else 25.0)
        
        event = InvalidationEvent(
            event_type="incident",
            timestamp=datetime.now(timezone.utc),
            latitude=latitude,
            longitude=longitude,
            radius_km=radius_km,
            affected_categories=[category],
            priority="high" if severity >= 4 else "normal"
        )
        
        await self._queue_invalidation(event)
    
    async def on_advisory_update(self, country_code: str):
        """Handle government advisory update."""
        event = InvalidationEvent(
            event_type="advisory",
            timestamp=datetime.now(timezone.utc),
            country_code=country_code,
            affected_categories=[RiskCategory.POLITICAL_STABILITY],
            priority="high"  # Advisories cascade broadly
        )
        
        # Advisory changes invalidate entire country
        await self.cache.invalidate_by_country(country_code)
        
        # Notify callbacks
        await self._notify_callbacks(event)
    
    async def on_health_alert(
        self,
        country_code: str,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None
    ):
        """Handle health alert update."""
        event = InvalidationEvent(
            event_type="health",
            timestamp=datetime.now(timezone.utc),
            country_code=country_code,
            latitude=latitude,
            longitude=longitude,
            radius_km=50.0,  # Health alerts affect wider area
            affected_categories=[RiskCategory.HEALTH],
            priority="high"
        )
        
        if latitude and longitude:
            await self._queue_invalidation(event)
        else:
            await self.cache.invalidate_by_country(country_code)
        
        await self._notify_callbacks(event)
    
    async def on_disaster_alert(
        self,
        latitude: float,
        longitude: float,
        disaster_type: str,
        severity: int = 3
    ):
        """Handle disaster alert."""
        # Larger radius for disasters
        radius_km = 25.0 if severity <= 2 else (50.0 if severity <= 3 else 100.0)
        
        event = InvalidationEvent(
            event_type="disaster",
            timestamp=datetime.now(timezone.utc),
            latitude=latitude,
            longitude=longitude,
            radius_km=radius_km,
            affected_categories=[RiskCategory.NATURAL_DISASTER],
            priority="critical" if severity >= 4 else "high"
        )
        
        # Critical events bypass batching
        if event.priority == "critical":
            await self._immediate_invalidation(event)
        else:
            await self._queue_invalidation(event)
    
    async def _queue_invalidation(self, event: InvalidationEvent):
        """Queue invalidation for batching."""
        self._pending_invalidations.append(event)
        
        # Check if batch should be processed
        now = datetime.now(timezone.utc)
        if now - self._last_batch >= self._batch_interval:
            await self._process_batch()
    
    async def _process_batch(self):
        """Process pending invalidation batch."""
        if not self._pending_invalidations:
            return
        
        logger.info(f"Processing {len(self._pending_invalidations)} invalidation events")
        
        # Group by geographic area
        location_events = [e for e in self._pending_invalidations if e.latitude]
        country_events = [e for e in self._pending_invalidations if e.country_code and not e.latitude]
        
        # Process location-based invalidations
        for event in location_events:
            location = GeoLocation(
                latitude=event.latitude,
                longitude=event.longitude
            )
            await self.cache.invalidate_by_location(location, event.radius_km)
        
        # Process country-based invalidations
        countries = set(e.country_code for e in country_events if e.country_code)
        for country in countries:
            await self.cache.invalidate_by_country(country)
        
        # Trigger recalculation for high-priority zones
        high_priority = [e for e in self._pending_invalidations if e.priority in ["high", "critical"]]
        if high_priority:
            await self._trigger_recalculation(high_priority)
        
        # Clear queue
        self._pending_invalidations = []
        self._last_batch = datetime.now(timezone.utc)
    
    async def _immediate_invalidation(self, event: InvalidationEvent):
        """Immediately process critical invalidation."""
        logger.info(f"Immediate invalidation: {event.event_type} at {event.latitude}, {event.longitude}")
        
        if event.latitude and event.longitude:
            location = GeoLocation(
                latitude=event.latitude,
                longitude=event.longitude
            )
            await self.cache.invalidate_by_location(location, event.radius_km)
        
        if event.country_code:
            await self.cache.invalidate_by_country(event.country_code)
        
        await self._notify_callbacks(event)
    
    async def _trigger_recalculation(self, events: List[InvalidationEvent]):
        """Trigger background recalculation for high-priority zones."""
        # Group by location
        for event in events:
            if event.latitude and event.longitude:
                zone_key = f"{event.latitude:.2f}_{event.longitude:.2f}"
                self._high_priority_zones.add(zone_key)
        
        # In production, would trigger Celery task for recalculation
        logger.info(f"Triggered recalculation for {len(self._high_priority_zones)} priority zones")
    
    async def _notify_callbacks(self, event: InvalidationEvent):
        """Notify registered callbacks."""
        for callback in self._callbacks:
            try:
                await callback(event)
            except Exception as e:
                logger.error(f"Invalidation callback error: {e}")
    
    async def flush(self):
        """Force process any pending invalidations."""
        await self._process_batch()
    
    def get_stats(self) -> Dict[str, Any]:
        """Get invalidation statistics."""
        return {
            "pending_invalidations": len(self._pending_invalidations),
            "high_priority_zones": len(self._high_priority_zones),
            "last_batch": self._last_batch.isoformat()
        }
