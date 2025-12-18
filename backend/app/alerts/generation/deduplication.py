"""
TravelSafe AI - Alert Deduplication and Correlation

Prevents duplicate alerts and tracks situation evolution.
"""

from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
import logging
import math

from ..models.schema import Alert, AlertType, AlertSeverity, AlertStatus

logger = logging.getLogger(__name__)


# Spatiotemporal clustering parameters
SPATIAL_CLUSTER_KM = 5.0      # Events within 5km considered same
TEMPORAL_CLUSTER_HOURS = 6    # Events within 6 hours considered same


@dataclass
class SituationCluster:
    """Cluster of related alerts representing one situation."""
    id: str
    primary_alert_id: str
    alert_ids: List[str] = field(default_factory=list)
    
    # Cluster characteristics
    alert_type: AlertType = AlertType.INCIDENT_ALERT
    center_lat: float = 0.0
    center_lng: float = 0.0
    max_severity: AlertSeverity = AlertSeverity.LOW
    
    # Timeline
    first_report: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_update: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    
    # Status
    status: str = "active"  # active, resolved
    update_count: int = 0
    
    def add_alert(self, alert: Alert):
        """Add alert to cluster."""
        if alert.id not in self.alert_ids:
            self.alert_ids.append(alert.id)
        
        # Update severity if higher
        if self._severity_value(alert.severity) > self._severity_value(self.max_severity):
            self.max_severity = alert.severity
        
        self.last_update = datetime.now(timezone.utc)
        self.update_count += 1
    
    def _severity_value(self, severity: AlertSeverity) -> int:
        return {
            AlertSeverity.LOW: 1,
            AlertSeverity.MODERATE: 2,
            AlertSeverity.HIGH: 3,
            AlertSeverity.CRITICAL: 4
        }.get(severity, 0)


class DeduplicationService:
    """
    Deduplicates alerts and correlates related events.
    
    Features:
    - Spatiotemporal clustering
    - Update vs new alert detection
    - Situation evolution tracking
    """
    
    def __init__(self):
        # Active alerts by area
        # (lat_bucket, lng_bucket) -> List[Alert]
        self._spatial_index: Dict[Tuple[int, int], List[Alert]] = {}
        
        # Situation clusters
        self._clusters: Dict[str, SituationCluster] = {}
        
        # Source to alert mapping for updates
        self._source_to_alert: Dict[str, str] = {}
    
    async def check_and_deduplicate(
        self,
        new_alert: Alert
    ) -> Tuple[bool, Optional[Alert], str]:
        """
        Check if alert is duplicate or update of existing.
        
        Returns:
            (is_new, existing_alert, action)
            action: "create", "update", "skip"
        """
        # Check source deduplication
        if new_alert.source_id:
            existing_id = self._source_to_alert.get(new_alert.source_id)
            if existing_id:
                # Same source, this is an update
                return (False, self._get_alert_by_id(existing_id), "update")
        
        # Check spatiotemporal clustering
        if new_alert.affected_area:
            similar = self._find_similar_alerts(new_alert)
            
            if similar:
                best_match = similar[0]
                
                # Check if same situation
                if self._is_same_situation(new_alert, best_match):
                    return (False, best_match, "update")
        
        # New alert
        self._index_alert(new_alert)
        
        return (True, None, "create")
    
    async def update_existing_alert(
        self,
        existing: Alert,
        new_data: Alert
    ) -> Tuple[Alert, bool]:
        """
        Update existing alert with new information.
        
        Returns:
            (updated_alert, should_renotify)
        """
        should_renotify = False
        
        # Check for severity escalation
        if self._severity_value(new_data.severity) > self._severity_value(existing.severity):
            existing.escalate(new_data.severity, "Situation escalated")
            should_renotify = True
        
        # Check for geographic expansion
        if new_data.affected_area and existing.affected_area:
            if new_data.affected_area.radius_km > existing.affected_area.radius_km * 1.2:
                existing.affected_area.radius_km = new_data.affected_area.radius_km
                should_renotify = True
        
        # Update content if more detailed
        if new_data.content and existing.content:
            if len(new_data.content.full_details) > len(existing.content.full_details):
                existing.content.full_details = new_data.content.full_details
        
        existing.updated_at = datetime.now(timezone.utc)
        
        # Update cluster
        self._update_cluster(existing)
        
        return (existing, should_renotify)
    
    def create_cluster(self, alert: Alert) -> SituationCluster:
        """Create a situation cluster for an alert."""
        cluster = SituationCluster(
            id=f"cluster_{alert.id[:8]}",
            primary_alert_id=alert.id,
            alert_ids=[alert.id],
            alert_type=alert.alert_type,
            center_lat=alert.affected_area.center_lat if alert.affected_area else 0,
            center_lng=alert.affected_area.center_lng if alert.affected_area else 0,
            max_severity=alert.severity
        )
        
        self._clusters[cluster.id] = cluster
        
        return cluster
    
    def _find_similar_alerts(self, alert: Alert) -> List[Alert]:
        """Find similar alerts using spatiotemporal clustering."""
        if not alert.affected_area:
            return []
        
        similar = []
        lat_bucket = int(alert.affected_area.center_lat / (SPATIAL_CLUSTER_KM / 111.0))
        lng_bucket = int(alert.affected_area.center_lng / (SPATIAL_CLUSTER_KM / 111.0))
        
        # Check neighboring buckets
        for dlat in [-1, 0, 1]:
            for dlng in [-1, 0, 1]:
                bucket = (lat_bucket + dlat, lng_bucket + dlng)
                alerts_in_bucket = self._spatial_index.get(bucket, [])
                
                for existing in alerts_in_bucket:
                    if existing.id == alert.id:
                        continue
                    
                    if not existing.is_active():
                        continue
                    
                    # Check type match
                    if existing.alert_type != alert.alert_type:
                        continue
                    
                    # Check temporal proximity
                    time_diff = abs((alert.created_at - existing.created_at).total_seconds())
                    if time_diff > TEMPORAL_CLUSTER_HOURS * 3600:
                        continue
                    
                    similar.append(existing)
        
        return similar
    
    def _is_same_situation(self, new_alert: Alert, existing: Alert) -> bool:
        """Determine if two alerts represent the same situation."""
        if not new_alert.affected_area or not existing.affected_area:
            return False
        
        # Calculate distance
        distance = self._haversine_distance(
            new_alert.affected_area.center_lat,
            new_alert.affected_area.center_lng,
            existing.affected_area.center_lat,
            existing.affected_area.center_lng
        )
        
        return distance < SPATIAL_CLUSTER_KM
    
    def _index_alert(self, alert: Alert):
        """Add alert to spatial index."""
        if not alert.affected_area:
            return
        
        lat_bucket = int(alert.affected_area.center_lat / (SPATIAL_CLUSTER_KM / 111.0))
        lng_bucket = int(alert.affected_area.center_lng / (SPATIAL_CLUSTER_KM / 111.0))
        
        bucket = (lat_bucket, lng_bucket)
        if bucket not in self._spatial_index:
            self._spatial_index[bucket] = []
        
        self._spatial_index[bucket].append(alert)
        
        # Track source
        if alert.source_id:
            self._source_to_alert[alert.source_id] = alert.id
    
    def _update_cluster(self, alert: Alert):
        """Update cluster with alert changes."""
        for cluster in self._clusters.values():
            if alert.id in cluster.alert_ids:
                cluster.last_update = datetime.now(timezone.utc)
                cluster.update_count += 1
                
                if self._severity_value(alert.severity) > self._severity_value(cluster.max_severity):
                    cluster.max_severity = alert.severity
                
                break
    
    def _get_alert_by_id(self, alert_id: str) -> Optional[Alert]:
        """Get alert by ID from index."""
        for alerts in self._spatial_index.values():
            for alert in alerts:
                if alert.id == alert_id:
                    return alert
        return None
    
    def _severity_value(self, severity: AlertSeverity) -> int:
        return {
            AlertSeverity.LOW: 1,
            AlertSeverity.MODERATE: 2,
            AlertSeverity.HIGH: 3,
            AlertSeverity.CRITICAL: 4
        }.get(severity, 0)
    
    def _haversine_distance(
        self,
        lat1: float,
        lng1: float,
        lat2: float,
        lng2: float
    ) -> float:
        """Calculate distance in km."""
        R = 6371
        
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lng = math.radians(lng2 - lng1)
        
        a = (math.sin(delta_lat/2)**2 +
             math.cos(lat1_rad) * math.cos(lat2_rad) *
             math.sin(delta_lng/2)**2)
        
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        
        return R * c
    
    def get_active_clusters(self) -> List[Dict]:
        """Get all active situation clusters."""
        return [
            {
                "id": c.id,
                "type": c.alert_type.value,
                "severity": c.max_severity.value,
                "center": {"lat": c.center_lat, "lng": c.center_lng},
                "alert_count": len(c.alert_ids),
                "first_report": c.first_report.isoformat(),
                "last_update": c.last_update.isoformat(),
                "status": c.status
            }
            for c in self._clusters.values()
            if c.status == "active"
        ]
