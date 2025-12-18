"""
TravelSafe AI - Alert Preferences Management

User notification preferences and settings.
"""

from typing import Optional, List, Dict, Any
from datetime import time
from dataclasses import dataclass, field
import logging

from ..models.schema import AlertType, DeliveryChannel

logger = logging.getLogger(__name__)


@dataclass
class NotificationPreferences:
    """User's comprehensive notification preferences."""
    user_id: str
    
    # Overall frequency
    frequency: str = "all"  # all, important_only, critical_only, none
    
    # Per-category toggles
    categories: Dict[str, bool] = None
    
    # Quiet hours (UTC)
    quiet_hours_enabled: bool = False
    quiet_hours_start: Optional[int] = None  # 0-23
    quiet_hours_end: Optional[int] = None
    
    # Channel preferences
    channels: Dict[str, bool] = None
    
    # SMS opt-in (requires verification)
    sms_opt_in: bool = False
    sms_verified: bool = False
    
    # Geographic scope
    geographic_scope: str = "all"  # all, trips_current, current_only
    
    # Sensitivity adjustments
    relevance_threshold: float = 0.4  # 0-1
    
    # Push notification settings
    push_for_moderate: bool = True
    push_sound: bool = True
    push_vibrate: bool = True
    
    # Email settings
    email_digest: bool = False  # Batch low-priority into digest
    email_frequency: str = "realtime"  # realtime, daily, weekly
    
    # Special settings
    critical_override: bool = True  # Always receive critical, even with restrictions
    
    def __post_init__(self):
        if self.categories is None:
            self.categories = {
                AlertType.INCIDENT_ALERT.value: True,
                AlertType.ADVISORY_CHANGE.value: True,
                AlertType.HEALTH_ALERT.value: True,
                AlertType.WEATHER_ALERT.value: True,
                AlertType.CIVIL_UNREST.value: True,
                AlertType.TRAVEL_DISRUPTION.value: True,
            }
        
        if self.channels is None:
            self.channels = {
                DeliveryChannel.IN_APP.value: True,
                DeliveryChannel.PUSH.value: True,
                DeliveryChannel.EMAIL.value: True,
                DeliveryChannel.SMS.value: False,  # Opt-in required
            }


class PreferencesService:
    """
    Manages user notification preferences.
    """
    
    def __init__(self):
        # User preferences
        self._preferences: Dict[str, NotificationPreferences] = {}
    
    def get_preferences(self, user_id: str) -> NotificationPreferences:
        """Get user preferences, creating defaults if needed."""
        if user_id not in self._preferences:
            self._preferences[user_id] = NotificationPreferences(user_id=user_id)
        
        return self._preferences[user_id]
    
    def update_preferences(
        self,
        user_id: str,
        updates: Dict
    ) -> NotificationPreferences:
        """Update user preferences."""
        prefs = self.get_preferences(user_id)
        
        # Simple fields
        if "frequency" in updates:
            prefs.frequency = updates["frequency"]
        
        if "geographic_scope" in updates:
            prefs.geographic_scope = updates["geographic_scope"]
        
        if "relevance_threshold" in updates:
            prefs.relevance_threshold = max(0, min(1, updates["relevance_threshold"]))
        
        # Category toggles
        if "categories" in updates:
            prefs.categories.update(updates["categories"])
        
        # Quiet hours
        if "quiet_hours" in updates:
            qh = updates["quiet_hours"]
            prefs.quiet_hours_enabled = qh.get("enabled", False)
            prefs.quiet_hours_start = qh.get("start")
            prefs.quiet_hours_end = qh.get("end")
        
        # Channel preferences
        if "channels" in updates:
            prefs.channels.update(updates["channels"])
        
        # Push settings
        if "push_settings" in updates:
            ps = updates["push_settings"]
            prefs.push_for_moderate = ps.get("for_moderate", prefs.push_for_moderate)
            prefs.push_sound = ps.get("sound", prefs.push_sound)
            prefs.push_vibrate = ps.get("vibrate", prefs.push_vibrate)
        
        # Email settings
        if "email_settings" in updates:
            es = updates["email_settings"]
            prefs.email_digest = es.get("digest", prefs.email_digest)
            prefs.email_frequency = es.get("frequency", prefs.email_frequency)
        
        # Special
        if "critical_override" in updates:
            prefs.critical_override = updates["critical_override"]
        
        logger.info(f"Updated preferences for user {user_id}")
        
        return prefs
    
    def set_sms_opt_in(
        self,
        user_id: str,
        opt_in: bool,
        verified: bool = False
    ):
        """Set SMS opt-in status."""
        prefs = self.get_preferences(user_id)
        prefs.sms_opt_in = opt_in
        prefs.sms_verified = verified
        prefs.channels[DeliveryChannel.SMS.value] = opt_in and verified
    
    def is_category_enabled(
        self,
        user_id: str,
        alert_type: AlertType
    ) -> bool:
        """Check if category is enabled for user."""
        prefs = self.get_preferences(user_id)
        return prefs.categories.get(alert_type.value, True)
    
    def is_channel_enabled(
        self,
        user_id: str,
        channel: DeliveryChannel
    ) -> bool:
        """Check if channel is enabled for user."""
        prefs = self.get_preferences(user_id)
        return prefs.channels.get(channel.value, True)
    
    def is_in_quiet_hours(self, user_id: str, hour: int) -> bool:
        """Check if user is in quiet hours."""
        prefs = self.get_preferences(user_id)
        
        if not prefs.quiet_hours_enabled:
            return False
        
        if prefs.quiet_hours_start is None:
            return False
        
        start = prefs.quiet_hours_start
        end = prefs.quiet_hours_end or start
        
        if start <= end:
            return start <= hour < end
        else:
            # Wraps midnight
            return hour >= start or hour < end
    
    def export_preferences(self, user_id: str) -> Dict:
        """Export preferences as dictionary."""
        prefs = self.get_preferences(user_id)
        
        return {
            "frequency": prefs.frequency,
            "geographic_scope": prefs.geographic_scope,
            "relevance_threshold": prefs.relevance_threshold,
            "categories": prefs.categories,
            "channels": prefs.channels,
            "quiet_hours": {
                "enabled": prefs.quiet_hours_enabled,
                "start": prefs.quiet_hours_start,
                "end": prefs.quiet_hours_end
            },
            "push_settings": {
                "for_moderate": prefs.push_for_moderate,
                "sound": prefs.push_sound,
                "vibrate": prefs.push_vibrate
            },
            "email_settings": {
                "digest": prefs.email_digest,
                "frequency": prefs.email_frequency
            },
            "sms": {
                "opt_in": prefs.sms_opt_in,
                "verified": prefs.sms_verified
            },
            "critical_override": prefs.critical_override
        }
