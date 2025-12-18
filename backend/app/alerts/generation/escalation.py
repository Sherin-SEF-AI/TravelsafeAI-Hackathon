"""
TravelSafe AI - Alert Escalation and Resolution

Monitors and tracks situation evolution.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging
import asyncio

from ..models.schema import Alert, AlertSeverity, AlertStatus

logger = logging.getLogger(__name__)


# Escalation indicators
ESCALATION_THRESHOLD_UPDATES = 3  # Multiple updates = escalation
GEOGRAPHIC_EXPANSION_FACTOR = 1.5  # 50% expansion = escalation

# Resolution indicators
RESOLUTION_HOURS_NO_UPDATE = 6  # No updates for 6 hours
RESOLUTION_DECREASE_THRESHOLD = 0.3  # 30% decrease in activity


class EscalationService:
    """
    Monitors alerts for escalation and resolution.
    
    Features:
    - Automatic severity upgrades
    - Resolution detection
    - User notification on resolution
    """
    
    def __init__(self):
        # Active alerts being monitored
        self._monitored_alerts: Dict[str, Dict] = {}
        
        # Resolution callbacks
        self._resolution_callbacks: List[callable] = []
    
    async def monitor_alert(self, alert: Alert):
        """Start monitoring an alert for changes."""
        self._monitored_alerts[alert.id] = {
            "alert": alert,
            "update_count": 0,
            "initial_radius": alert.affected_area.radius_km if alert.affected_area else 0,
            "last_check": datetime.now(timezone.utc),
            "peak_severity": alert.severity
        }
    
    async def process_update(
        self,
        alert: Alert,
        update_type: str,
        metadata: Dict = None
    ) -> Optional[AlertSeverity]:
        """
        Process an alert update and check for escalation.
        
        Returns new severity if escalation detected.
        """
        if alert.id not in self._monitored_alerts:
            await self.monitor_alert(alert)
        
        monitor_data = self._monitored_alerts[alert.id]
        monitor_data["update_count"] += 1
        monitor_data["last_check"] = datetime.now(timezone.utc)
        
        # Check escalation indicators
        should_escalate, reason = self._check_escalation_indicators(alert, monitor_data, update_type)
        
        if should_escalate:
            new_severity = self._get_next_severity(alert.severity)
            
            if new_severity and new_severity != alert.severity:
                alert.escalate(new_severity, reason)
                monitor_data["peak_severity"] = new_severity
                logger.info(f"Alert {alert.id} escalated to {new_severity.value}: {reason}")
                return new_severity
        
        return None
    
    async def check_resolution(self, alert: Alert) -> bool:
        """
        Check if alert should be resolved.
        
        Returns True if resolved.
        """
        if not alert.is_active():
            return False
        
        monitor_data = self._monitored_alerts.get(alert.id)
        if not monitor_data:
            return False
        
        now = datetime.now(timezone.utc)
        
        # Check time since last update
        time_since_update = (now - monitor_data["last_check"]).total_seconds() / 3600
        
        if time_since_update >= RESOLUTION_HOURS_NO_UPDATE:
            # Check severity - lower severity resolves faster
            resolution_threshold = {
                AlertSeverity.LOW: 3,
                AlertSeverity.MODERATE: 6,
                AlertSeverity.HIGH: 12,
                AlertSeverity.CRITICAL: 24
            }.get(alert.severity, 6)
            
            if time_since_update >= resolution_threshold:
                await self.resolve_alert(alert, "No new reports - situation appears resolved")
                return True
        
        # Check validity period
        if alert.valid_until and now > alert.valid_until:
            await self.resolve_alert(alert, "Alert validity period expired")
            return True
        
        return False
    
    async def resolve_alert(self, alert: Alert, reason: str):
        """Resolve an alert and notify affected users."""
        alert.resolve(reason)
        
        # Remove from monitoring
        if alert.id in self._monitored_alerts:
            del self._monitored_alerts[alert.id]
        
        # Trigger callbacks
        for callback in self._resolution_callbacks:
            try:
                await callback(alert, reason)
            except Exception as e:
                logger.error(f"Resolution callback error: {e}")
        
        logger.info(f"Alert {alert.id} resolved: {reason}")
    
    def on_resolution(self, callback: callable):
        """Register callback for when alerts are resolved."""
        self._resolution_callbacks.append(callback)
    
    def _check_escalation_indicators(
        self,
        alert: Alert,
        monitor_data: Dict,
        update_type: str
    ) -> tuple:
        """Check for escalation indicators."""
        
        # Multiple rapid updates
        if monitor_data["update_count"] >= ESCALATION_THRESHOLD_UPDATES:
            time_window = (datetime.now(timezone.utc) - alert.created_at).total_seconds() / 3600
            if time_window < 2:  # 3+ updates in 2 hours
                return (True, "Multiple reports in short timeframe")
        
        # Geographic expansion
        if alert.affected_area:
            initial_radius = monitor_data["initial_radius"]
            current_radius = alert.affected_area.radius_km
            
            if initial_radius > 0 and current_radius > initial_radius * GEOGRAPHIC_EXPANSION_FACTOR:
                return (True, "Affected area has expanded significantly")
        
        # Specific update types that indicate escalation
        if update_type in ["violence_reported", "casualties", "official_warning"]:
            return (True, f"Escalation indicator: {update_type}")
        
        return (False, None)
    
    def _get_next_severity(self, current: AlertSeverity) -> Optional[AlertSeverity]:
        """Get next higher severity level."""
        sequence = [
            AlertSeverity.LOW,
            AlertSeverity.MODERATE,
            AlertSeverity.HIGH,
            AlertSeverity.CRITICAL
        ]
        
        try:
            current_idx = sequence.index(current)
            if current_idx < len(sequence) - 1:
                return sequence[current_idx + 1]
        except ValueError:
            pass
        
        return None
    
    async def run_monitoring_loop(self, interval_seconds: int = 300):
        """Run continuous monitoring for resolutions."""
        while True:
            try:
                alerts_to_check = list(self._monitored_alerts.values())
                
                for monitor_data in alerts_to_check:
                    alert = monitor_data["alert"]
                    await self.check_resolution(alert)
                
            except Exception as e:
                logger.error(f"Monitoring loop error: {e}")
            
            await asyncio.sleep(interval_seconds)
    
    def get_monitoring_stats(self) -> Dict:
        """Get monitoring statistics."""
        active = [m for m in self._monitored_alerts.values() if m["alert"].is_active()]
        
        return {
            "total_monitored": len(self._monitored_alerts),
            "active": len(active),
            "escalated": len([m for m in active if m["update_count"] >= ESCALATION_THRESHOLD_UPDATES])
        }
