"""
TravelSafe AI - Alert Interaction Handling

Tracks user interactions and handles suppression.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
import logging

from ..models.schema import (
    Alert, AlertType, AlertSeverity,
    UserAlertInstance, InteractionType
)

logger = logging.getLogger(__name__)


@dataclass
class AlertInteraction:
    """Record of a user interaction with an alert."""
    user_id: str
    instance_id: str
    alert_id: str
    interaction_type: InteractionType
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Dict = field(default_factory=dict)


class InteractionService:
    """
    Tracks and manages user interactions with alerts.
    
    Features:
    - Interaction recording
    - Suppression handling
    - Feedback collection
    """
    
    def __init__(self):
        # Interaction history
        # user_id -> List[AlertInteraction]
        self._interactions: Dict[str, List[AlertInteraction]] = {}
        
        # Suppression patterns
        # user_id -> List[suppression_pattern]
        self._suppressions: Dict[str, List[Dict]] = {}
        
        # Alert instances
        self._instances: Dict[str, UserAlertInstance] = {}
    
    async def record_interaction(
        self,
        user_id: str,
        instance_id: str,
        alert_id: str,
        interaction_type: InteractionType,
        metadata: Dict = None
    ):
        """Record a user interaction."""
        interaction = AlertInteraction(
            user_id=user_id,
            instance_id=instance_id,
            alert_id=alert_id,
            interaction_type=interaction_type,
            metadata=metadata or {}
        )
        
        if user_id not in self._interactions:
            self._interactions[user_id] = []
        
        self._interactions[user_id].append(interaction)
        
        # Keep last 500 interactions
        self._interactions[user_id] = self._interactions[user_id][-500:]
        
        # Update instance
        instance = self._instances.get(instance_id)
        if instance:
            instance.record_interaction(interaction_type, metadata)
        
        logger.debug(f"Recorded {interaction_type.value} for user {user_id}")
    
    async def mark_viewed(
        self,
        user_id: str,
        instance_id: str,
        alert_id: str
    ):
        """Mark alert as viewed."""
        await self.record_interaction(
            user_id, instance_id, alert_id,
            InteractionType.VIEWED
        )
    
    async def mark_acknowledged(
        self,
        user_id: str,
        instance_id: str,
        alert_id: str
    ):
        """Mark alert as acknowledged."""
        await self.record_interaction(
            user_id, instance_id, alert_id,
            InteractionType.ACKNOWLEDGED
        )
    
    async def mark_acted(
        self,
        user_id: str,
        instance_id: str,
        alert_id: str,
        action_taken: str = None
    ):
        """Mark that user acted on alert."""
        await self.record_interaction(
            user_id, instance_id, alert_id,
            InteractionType.ACTED,
            {"action": action_taken}
        )
    
    async def mark_dismissed(
        self,
        user_id: str,
        instance_id: str,
        alert_id: str,
        reason: str = None
    ):
        """Mark alert as dismissed."""
        await self.record_interaction(
            user_id, instance_id, alert_id,
            InteractionType.DISMISSED,
            {"reason": reason}
        )
    
    async def suppress_similar(
        self,
        user_id: str,
        alert: Alert,
        duration_hours: int = 24
    ):
        """Suppress alerts similar to this one."""
        pattern = {
            "type": alert.alert_type.value,
            "severity_max": alert.severity.value,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=duration_hours)).isoformat()
        }
        
        if alert.affected_area:
            pattern["country_code"] = alert.affected_area.country_code
        
        if user_id not in self._suppressions:
            self._suppressions[user_id] = []
        
        self._suppressions[user_id].append(pattern)
        
        logger.info(f"User {user_id} suppressed {alert.alert_type.value} alerts for {duration_hours}h")
    
    def is_suppressed(
        self,
        user_id: str,
        alert: Alert
    ) -> bool:
        """Check if alert should be suppressed for user."""
        patterns = self._suppressions.get(user_id, [])
        now = datetime.now(timezone.utc)
        
        for pattern in patterns:
            # Check expiration
            expires = datetime.fromisoformat(pattern["expires_at"])
            if now > expires:
                continue
            
            # Check type match
            if pattern["type"] != alert.alert_type.value:
                continue
            
            # Check severity (suppress same or lower)
            severity_order = ["low", "moderate", "high", "critical"]
            pattern_idx = severity_order.index(pattern["severity_max"])
            alert_idx = severity_order.index(alert.severity.value)
            
            if alert_idx > pattern_idx:
                continue  # Don't suppress higher severity
            
            # Check country if specified
            if pattern.get("country_code"):
                if alert.affected_area and alert.affected_area.country_code == pattern["country_code"]:
                    return True
            else:
                return True
        
        return False
    
    def get_user_history(
        self,
        user_id: str,
        limit: int = 50
    ) -> List[Dict]:
        """Get user's interaction history."""
        interactions = self._interactions.get(user_id, [])
        
        return [
            {
                "instance_id": i.instance_id,
                "alert_id": i.alert_id,
                "type": i.interaction_type.value,
                "timestamp": i.timestamp.isoformat(),
                "metadata": i.metadata
            }
            for i in interactions[-limit:]
        ]
    
    def get_engagement_stats(self, user_id: str) -> Dict:
        """Get user's alert engagement statistics."""
        interactions = self._interactions.get(user_id, [])
        
        if not interactions:
            return {"total": 0}
        
        type_counts = {}
        for i in interactions:
            t = i.interaction_type.value
            type_counts[t] = type_counts.get(t, 0) + 1
        
        total = len(interactions)
        viewed = type_counts.get("viewed", 0)
        acted = type_counts.get("acted", 0)
        dismissed = type_counts.get("dismissed", 0)
        
        return {
            "total": total,
            "viewed_rate": round(viewed / total, 2) if total else 0,
            "action_rate": round(acted / total, 2) if total else 0,
            "dismiss_rate": round(dismissed / total, 2) if total else 0,
            "by_type": type_counts
        }
    
    def register_instance(self, instance: UserAlertInstance):
        """Register an alert instance for tracking."""
        self._instances[instance.id] = instance


class AlertHistoryService:
    """
    Maintains queryable alert history for users.
    """
    
    def __init__(self):
        # User alert history
        # user_id -> List[UserAlertInstance]
        self._history: Dict[str, List[UserAlertInstance]] = {}
        
        # Alert lookup
        self._alerts: Dict[str, Alert] = {}
    
    def add_to_history(
        self,
        user_id: str,
        instance: UserAlertInstance,
        alert: Alert
    ):
        """Add alert to user's history."""
        if user_id not in self._history:
            self._history[user_id] = []
        
        self._history[user_id].append(instance)
        self._alerts[alert.id] = alert
        
        # Limit history size
        self._history[user_id] = self._history[user_id][-200:]
    
    def get_history(
        self,
        user_id: str,
        limit: int = 50,
        alert_type: AlertType = None,
        severity: AlertSeverity = None,
        since: datetime = None
    ) -> List[Dict]:
        """Query user's alert history."""
        instances = self._history.get(user_id, [])
        
        results = []
        
        for instance in reversed(instances):  # Most recent first
            alert = self._alerts.get(instance.alert_id)
            if not alert:
                continue
            
            # Apply filters
            if alert_type and alert.alert_type != alert_type:
                continue
            
            if severity and alert.severity != severity:
                continue
            
            if since and instance.created_at < since:
                continue
            
            results.append({
                "instance": instance.to_dict(),
                "alert": alert.to_dict()
            })
            
            if len(results) >= limit:
                break
        
        return results
    
    def get_active_alerts(self, user_id: str) -> List[Dict]:
        """Get user's active (unresolved) alerts."""
        instances = self._history.get(user_id, [])
        
        active = []
        for instance in instances:
            alert = self._alerts.get(instance.alert_id)
            if alert and alert.is_active():
                active.append({
                    "instance": instance.to_dict(),
                    "alert": alert.to_dict()
                })
        
        return active
    
    def get_unread_count(self, user_id: str) -> int:
        """Get count of unread alerts."""
        instances = self._history.get(user_id, [])
        
        return len([i for i in instances if not i.viewed_at])
