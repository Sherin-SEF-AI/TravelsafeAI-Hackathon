"""
TravelSafe AI - Streaming Incident Impact System

Real-time incident impact calculation and user notification.
"""

from typing import Optional, List, Dict, Any, Set
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
import logging
import asyncio

from ..base import GeoLocation, RiskCategory
from .realtime import RealTimeUpdateService
from .invalidation import CacheInvalidationService

logger = logging.getLogger(__name__)


# Impact radius by incident type
INCIDENT_IMPACT_RADIUS = {
    # High impact radius
    "terrorism": 50.0,
    "earthquake": 100.0,
    "hurricane": 200.0,
    "tsunami": 150.0,
    
    # Medium impact radius
    "homicide": 10.0,
    "shooting": 15.0,
    "armed_conflict": 25.0,
    "civil_unrest": 20.0,
    "protest": 5.0,
    
    # Low impact radius
    "assault": 5.0,
    "robbery": 3.0,
    "theft": 2.0,
    "pickpocket": 1.0,
    
    "default": 5.0
}


@dataclass
class ActiveIncident:
    """An incident being actively monitored."""
    incident_id: str
    incident_type: str
    severity: int
    location: GeoLocation
    impact_radius_km: float
    
    # Status
    status: str = "active"  # active, monitoring, resolved
    
    # Timeline
    reported_time: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_update: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    resolved_time: Optional[datetime] = None
    
    # Updates
    update_count: int = 0
    affected_users: Set[str] = field(default_factory=set)


class IncidentImpactService:
    """
    Streaming incident impact calculation and notification.
    
    Features:
    - Real-time impact radius calculation
    - User notification
    - Ongoing incident monitoring
    - Score recalculation triggers
    """
    
    def __init__(
        self,
        realtime_service: RealTimeUpdateService,
        invalidation_service: CacheInvalidationService,
        score_service  # GeographicResolutionSystem
    ):
        self.realtime = realtime_service
        self.invalidation = invalidation_service
        self.scorer = score_service
        
        # Active incidents being monitored
        self._active_incidents: Dict[str, ActiveIncident] = {}
        
        # Monitoring interval
        self._monitor_interval = timedelta(minutes=5)
    
    async def process_new_incident(
        self,
        incident_id: str,
        incident_type: str,
        severity: int,
        latitude: float,
        longitude: float,
        description: str,
        evolving: bool = False
    ):
        """
        Process a significant new incident.
        
        1. Calculate impact radius
        2. Find affected users
        3. Push initial alert
        4. Recalculate scores
        5. Push updated scores
        6. Track for monitoring if evolving
        """
        logger.info(f"Processing new incident {incident_id}: {incident_type} at {latitude}, {longitude}")
        
        # Calculate impact radius
        base_radius = INCIDENT_IMPACT_RADIUS.get(
            incident_type.lower(),
            INCIDENT_IMPACT_RADIUS["default"]
        )
        impact_radius = base_radius * (1 + (severity - 3) * 0.25)
        
        location = GeoLocation(latitude=latitude, longitude=longitude)
        
        # Create incident record
        incident = ActiveIncident(
            incident_id=incident_id,
            incident_type=incident_type,
            severity=severity,
            location=location,
            impact_radius_km=impact_radius,
            status="active" if evolving else "monitoring"
        )
        
        # Step 1: Send preliminary alert to affected users
        await self.realtime.push_incident_alert(
            location=location,
            incident_type=incident_type,
            severity=severity,
            description=description,
            impact_radius_km=impact_radius
        )
        
        # Step 2: Invalidate affected cache entries
        await self.invalidation.on_incident_data(
            latitude=latitude,
            longitude=longitude,
            category=self._incident_to_category(incident_type),
            severity=severity
        )
        
        # Step 3: Recalculate and push updated scores
        await self._recalculate_affected_scores(location, impact_radius, "incident")
        
        # Step 4: Track for ongoing monitoring if evolving
        if evolving:
            self._active_incidents[incident_id] = incident
            logger.info(f"Incident {incident_id} added to active monitoring")
    
    async def update_incident(
        self,
        incident_id: str,
        new_severity: Optional[int] = None,
        new_description: Optional[str] = None,
        resolved: bool = False
    ):
        """Update an actively monitored incident."""
        if incident_id not in self._active_incidents:
            logger.warning(f"Incident {incident_id} not found in active incidents")
            return
        
        incident = self._active_incidents[incident_id]
        incident.update_count += 1
        incident.last_update = datetime.now(timezone.utc)
        
        if resolved:
            incident.status = "resolved"
            incident.resolved_time = datetime.now(timezone.utc)
        
        if new_severity:
            incident.severity = new_severity
            incident.impact_radius_km = INCIDENT_IMPACT_RADIUS.get(
                incident.incident_type.lower(),
                INCIDENT_IMPACT_RADIUS["default"]
            ) * (1 + (new_severity - 3) * 0.25)
        
        # Push update to affected users
        update_msg = {
            "type": "incident_update",
            "incident_id": incident_id,
            "severity": incident.severity,
            "status": incident.status,
            "description": new_description,
            "update_count": incident.update_count,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        # Find affected subscriptions and send update
        # Would implement via realtime service
        
        # Recalculate scores if significant update
        if new_severity or resolved:
            await self._recalculate_affected_scores(
                incident.location,
                incident.impact_radius_km,
                "incident_update"
            )
        
        # Remove from active monitoring if resolved
        if resolved:
            del self._active_incidents[incident_id]
    
    async def monitor_active_incidents(self):
        """Background task to monitor active incidents."""
        while True:
            for incident_id, incident in list(self._active_incidents.items()):
                # Check if incident should be auto-resolved
                age = datetime.now(timezone.utc) - incident.reported_time
                
                if age > timedelta(hours=24) and incident.status == "monitoring":
                    # Auto-resolve old incidents
                    await self.update_incident(incident_id, resolved=True)
                    continue
                
                # Log monitoring status
                logger.debug(f"Monitoring incident {incident_id}: {incident.status}")
            
            await asyncio.sleep(self._monitor_interval.total_seconds())
    
    async def _recalculate_affected_scores(
        self,
        location: GeoLocation,
        radius_km: float,
        triggered_by: str
    ):
        """Recalculate scores for affected area and push updates."""
        # Get affected subscriptions from realtime service
        affected_subs = self.realtime._find_affected_subscriptions(location, radius_km)
        
        for sub_id in affected_subs:
            sub = self.realtime._subscriptions.get(sub_id)
            if not sub:
                continue
            
            try:
                # Recalculate score for subscriber's location
                new_score = await self.scorer.get_score(
                    location=sub.location,
                    resolution=sub.resolution
                )
                
                # Push update
                await self.realtime.push_score_update(
                    location=sub.location,
                    new_score=new_score,
                    triggered_by=triggered_by
                )
                
            except Exception as e:
                logger.error(f"Score recalculation error for {sub_id}: {e}")
    
    def _incident_to_category(self, incident_type: str) -> RiskCategory:
        """Map incident type to risk category."""
        mapping = {
            "homicide": RiskCategory.VIOLENT_CRIME,
            "shooting": RiskCategory.VIOLENT_CRIME,
            "assault": RiskCategory.VIOLENT_CRIME,
            "robbery": RiskCategory.VIOLENT_CRIME,
            "terrorism": RiskCategory.VIOLENT_CRIME,
            "pickpocket": RiskCategory.PETTY_CRIME,
            "theft": RiskCategory.PETTY_CRIME,
            "scam": RiskCategory.SCAMS,
            "protest": RiskCategory.POLITICAL_STABILITY,
            "civil_unrest": RiskCategory.POLITICAL_STABILITY,
            "earthquake": RiskCategory.NATURAL_DISASTER,
            "hurricane": RiskCategory.NATURAL_DISASTER,
            "flood": RiskCategory.NATURAL_DISASTER,
        }
        return mapping.get(incident_type.lower(), RiskCategory.VIOLENT_CRIME)
    
    def get_active_incidents(self) -> List[Dict]:
        """Get list of actively monitored incidents."""
        return [
            {
                "id": inc.incident_id,
                "type": inc.incident_type,
                "severity": inc.severity,
                "location": {"lat": inc.location.latitude, "lng": inc.location.longitude},
                "radius_km": inc.impact_radius_km,
                "status": inc.status,
                "reported": inc.reported_time.isoformat(),
                "updates": inc.update_count
            }
            for inc in self._active_incidents.values()
        ]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get service statistics."""
        return {
            "active_incidents": len(self._active_incidents),
            "monitoring_interval_min": self._monitor_interval.total_seconds() / 60
        }
