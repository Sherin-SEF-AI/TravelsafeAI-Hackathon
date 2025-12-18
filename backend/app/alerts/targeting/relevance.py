"""
TravelSafe AI - Alert Relevance Scoring

Calculates personalized relevance scores to avoid fatigue.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass
import logging
import math

from ..models.schema import Alert, AlertSeverity, AlertType, UserAlertInstance

logger = logging.getLogger(__name__)


# Default relevance threshold
DEFAULT_RELEVANCE_THRESHOLD = 0.4


@dataclass
class UserAlertHistory:
    """User's alert interaction history."""
    user_id: str
    recent_alerts: List[Dict] = None  # Last 50 alerts
    dismissed_types: Dict[str, int] = None  # type -> count
    suppressed_patterns: List[str] = None  # Patterns user blocked
    
    def __post_init__(self):
        self.recent_alerts = self.recent_alerts or []
        self.dismissed_types = self.dismissed_types or {}
        self.suppressed_patterns = self.suppressed_patterns or []


@dataclass
class UserAlertPreferences:
    """User's alert preferences."""
    user_id: str
    
    # Overall threshold
    relevance_threshold: float = DEFAULT_RELEVANCE_THRESHOLD
    
    # Frequency preference
    frequency: str = "all"  # all, important_only, critical_only, none
    
    # Per-category toggles
    category_enabled: Dict[str, bool] = None  # alert_type -> enabled
    
    # Quiet hours
    quiet_hours_start: Optional[int] = None  # Hour (0-23)
    quiet_hours_end: Optional[int] = None
    
    # Geographic scope
    geographic_scope: str = "all"  # all, trips_only, current_only
    
    def __post_init__(self):
        if self.category_enabled is None:
            self.category_enabled = {t.value: True for t in AlertType}


class RelevanceScoringService:
    """
    Calculates personalized alert relevance scores.
    
    Scoring factors:
    - Proximity to alert
    - Temporal relevance
    - Alert severity
    - User history (fatigue prevention)
    - Profile match
    """
    
    def __init__(self):
        # User preference cache
        self._preferences: Dict[str, UserAlertPreferences] = {}
        
        # User history cache
        self._history: Dict[str, UserAlertHistory] = {}
    
    def calculate_relevance(
        self,
        alert: Alert,
        user_id: str,
        proximity_km: float,
        location_type: str,
        interest_priority: float,
        user_profile: Optional[Dict] = None
    ) -> float:
        """
        Calculate relevance score for an alert-user pair.
        
        Returns score 0.0 - 1.0
        """
        scores = {}
        
        # 1. Proximity score (0-1)
        # Closer = higher score
        max_radius = alert.affected_area.radius_km if alert.affected_area else 50
        if proximity_km <= 0:
            scores["proximity"] = 1.0
        elif proximity_km >= max_radius:
            scores["proximity"] = 0.2  # Still relevant if in affected area
        else:
            scores["proximity"] = 1.0 - (proximity_km / max_radius) * 0.8
        
        # 2. Temporal relevance (0-1)
        # Based on when user will be in area
        if location_type == "current":
            scores["temporal"] = 1.0
        elif interest_priority >= 0.8:
            scores["temporal"] = 0.9
        elif interest_priority >= 0.5:
            scores["temporal"] = 0.7
        else:
            scores["temporal"] = 0.5
        
        # 3. Severity score (0-1)
        severity_scores = {
            AlertSeverity.CRITICAL: 1.0,
            AlertSeverity.HIGH: 0.8,
            AlertSeverity.MODERATE: 0.5,
            AlertSeverity.LOW: 0.3
        }
        scores["severity"] = severity_scores.get(alert.severity, 0.5)
        
        # 4. User history factor (0-1)
        # Reduce score if user has dismissed similar alerts recently
        history = self._history.get(user_id)
        if history:
            similar_dismissed = self._count_similar_dismissed(history, alert)
            if similar_dismissed > 5:
                scores["history"] = 0.3  # Heavy fatigue
            elif similar_dismissed > 2:
                scores["history"] = 0.6  # Some fatigue
            else:
                scores["history"] = 1.0
        else:
            scores["history"] = 1.0
        
        # 5. Profile match factor (0-1)
        scores["profile"] = self._calculate_profile_match(alert, user_profile)
        
        # Weighted combination
        weights = {
            "proximity": 0.25,
            "temporal": 0.20,
            "severity": 0.30,
            "history": 0.15,
            "profile": 0.10
        }
        
        final_score = sum(
            scores[key] * weights[key]
            for key in weights
        )
        
        return round(final_score, 3)
    
    def should_deliver(
        self,
        user_id: str,
        alert: Alert,
        relevance_score: float
    ) -> tuple:
        """
        Determine if alert should be delivered to user.
        
        Returns (should_deliver, reason)
        """
        prefs = self._preferences.get(user_id, UserAlertPreferences(user_id))
        
        # Check overall frequency preference
        if prefs.frequency == "none":
            return (False, "User notifications disabled")
        
        if prefs.frequency == "critical_only" and alert.severity != AlertSeverity.CRITICAL:
            return (False, "User only wants critical alerts")
        
        if prefs.frequency == "important_only" and alert.severity == AlertSeverity.LOW:
            return (False, "User only wants important alerts")
        
        # Check category toggle
        if not prefs.category_enabled.get(alert.alert_type.value, True):
            return (False, f"User disabled {alert.alert_type.value} alerts")
        
        # Check relevance threshold
        # Critical alerts bypass threshold
        if alert.severity == AlertSeverity.CRITICAL:
            return (True, "Critical alert - always deliver")
        
        if relevance_score < prefs.relevance_threshold:
            return (False, f"Below relevance threshold ({relevance_score} < {prefs.relevance_threshold})")
        
        # Check quiet hours
        if prefs.quiet_hours_start is not None and alert.severity != AlertSeverity.CRITICAL:
            current_hour = datetime.now(timezone.utc).hour
            if self._in_quiet_hours(current_hour, prefs.quiet_hours_start, prefs.quiet_hours_end):
                return (False, "Quiet hours - will deliver later")
        
        return (True, "Passed all checks")
    
    def _count_similar_dismissed(
        self,
        history: UserAlertHistory,
        alert: Alert
    ) -> int:
        """Count similar alerts user dismissed recently."""
        count = 0
        week_ago = datetime.now(timezone.utc) - timedelta(days=7)
        
        for prev in history.recent_alerts:
            if prev.get("dismissed", False):
                if prev.get("type") == alert.alert_type.value:
                    if prev.get("timestamp", "") > week_ago.isoformat():
                        count += 1
        
        return count
    
    def _calculate_profile_match(
        self,
        alert: Alert,
        profile: Optional[Dict]
    ) -> float:
        """Calculate how relevant alert is to user profile."""
        if not profile:
            return 0.7  # Default medium relevance
        
        # Health alerts more relevant for elderly or those with conditions
        if alert.alert_type == AlertType.HEALTH_ALERT:
            if profile.get("medical_conditions"):
                return 1.0
            if profile.get("age_range") in ["60-69", "70+"]:
                return 0.9
        
        # Civil unrest more relevant for solo travelers
        if alert.alert_type == AlertType.CIVIL_UNREST:
            if profile.get("travel_party_size") == 1:
                return 0.9
        
        return 0.7
    
    def _in_quiet_hours(
        self,
        current_hour: int,
        start: int,
        end: int
    ) -> bool:
        """Check if current time is in quiet hours."""
        if start <= end:
            return start <= current_hour < end
        else:
            # Wraps around midnight
            return current_hour >= start or current_hour < end
    
    def update_user_preferences(
        self,
        user_id: str,
        preferences: Dict
    ):
        """Update user alert preferences."""
        prefs = self._preferences.get(user_id, UserAlertPreferences(user_id))
        
        if "relevance_threshold" in preferences:
            prefs.relevance_threshold = preferences["relevance_threshold"]
        if "frequency" in preferences:
            prefs.frequency = preferences["frequency"]
        if "category_enabled" in preferences:
            prefs.category_enabled.update(preferences["category_enabled"])
        if "quiet_hours" in preferences:
            prefs.quiet_hours_start = preferences["quiet_hours"].get("start")
            prefs.quiet_hours_end = preferences["quiet_hours"].get("end")
        
        self._preferences[user_id] = prefs
    
    def record_interaction(
        self,
        user_id: str,
        alert: Alert,
        interaction_type: str
    ):
        """Record user interaction for history."""
        if user_id not in self._history:
            self._history[user_id] = UserAlertHistory(user_id=user_id)
        
        history = self._history[user_id]
        
        history.recent_alerts.append({
            "alert_id": alert.id,
            "type": alert.alert_type.value,
            "severity": alert.severity.value,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "dismissed": interaction_type == "dismissed"
        })
        
        # Keep only last 50
        history.recent_alerts = history.recent_alerts[-50:]
        
        # Track dismissed types
        if interaction_type == "dismissed":
            current = history.dismissed_types.get(alert.alert_type.value, 0)
            history.dismissed_types[alert.alert_type.value] = current + 1
    
    def get_user_preferences(self, user_id: str) -> Dict:
        """Get user preferences."""
        prefs = self._preferences.get(user_id, UserAlertPreferences(user_id))
        
        return {
            "relevance_threshold": prefs.relevance_threshold,
            "frequency": prefs.frequency,
            "category_enabled": prefs.category_enabled,
            "quiet_hours": {
                "start": prefs.quiet_hours_start,
                "end": prefs.quiet_hours_end
            } if prefs.quiet_hours_start else None,
            "geographic_scope": prefs.geographic_scope
        }
