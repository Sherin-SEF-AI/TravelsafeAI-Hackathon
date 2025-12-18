"""
TravelSafe AI - Situation Room

Real-time situation tracking and aggregated views.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
import logging

from ..models.schema import Alert, AlertType, AlertSeverity, AlertStatus

logger = logging.getLogger(__name__)


@dataclass
class SituationUpdate:
    """Update to an ongoing situation."""
    timestamp: datetime
    update_type: str  # new_report, escalation, official_statement, resolution
    content: str
    source: str
    severity_change: Optional[str] = None


@dataclass
class Situation:
    """
    An ongoing situation that users can follow.
    
    Aggregates multiple alerts and updates about the same event.
    """
    id: str
    title: str
    description: str
    
    # Status
    status: str = "active"  # active, resolved
    severity: AlertSeverity = AlertSeverity.MODERATE
    
    # Geographic scope
    country_code: Optional[str] = None
    city: Optional[str] = None
    center_lat: float = 0.0
    center_lng: float = 0.0
    radius_km: float = 10.0
    
    # Timeline
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_update: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    resolved_at: Optional[datetime] = None
    
    # Related alerts
    alert_ids: List[str] = field(default_factory=list)
    
    # Updates
    updates: List[SituationUpdate] = field(default_factory=list)
    
    # Following
    followers: List[str] = field(default_factory=list)
    
    # Sources
    sources: List[str] = field(default_factory=list)
    official_statements: List[Dict] = field(default_factory=list)
    news_coverage: List[Dict] = field(default_factory=list)
    
    def add_update(
        self,
        update_type: str,
        content: str,
        source: str,
        severity_change: str = None
    ):
        """Add an update to the situation."""
        update = SituationUpdate(
            timestamp=datetime.now(timezone.utc),
            update_type=update_type,
            content=content,
            source=source,
            severity_change=severity_change
        )
        
        self.updates.append(update)
        self.last_update = datetime.now(timezone.utc)
        
        if source not in self.sources:
            self.sources.append(source)
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "title": self.title,
            "description": self.description,
            "status": self.status,
            "severity": self.severity.value,
            "location": {
                "country": self.country_code,
                "city": self.city,
                "center": {"lat": self.center_lat, "lng": self.center_lng},
                "radius_km": self.radius_km
            },
            "timeline": {
                "started": self.started_at.isoformat(),
                "last_update": self.last_update.isoformat(),
                "resolved": self.resolved_at.isoformat() if self.resolved_at else None
            },
            "alert_count": len(self.alert_ids),
            "update_count": len(self.updates),
            "follower_count": len(self.followers),
            "sources": self.sources
        }


class SituationRoomService:
    """
    Manages the situation room for real-time tracking.
    
    Features:
    - Aggregated situation views
    - User following
    - Real-time updates
    - News/official statement integration
    """
    
    def __init__(self):
        # Active situations
        self._situations: Dict[str, Situation] = {}
        
        # Alert to situation mapping
        self._alert_to_situation: Dict[str, str] = {}
        
        # User follows
        # user_id -> List[situation_id]
        self._user_follows: Dict[str, List[str]] = {}
    
    def create_situation(
        self,
        alert: Alert,
        title: str = None,
        description: str = None
    ) -> Situation:
        """Create a situation from an alert."""
        situation = Situation(
            id=f"sit_{alert.id[:8]}",
            title=title or (alert.content.title if alert.content else "Ongoing Situation"),
            description=description or (alert.content.full_details if alert.content else ""),
            severity=alert.severity,
            country_code=alert.affected_area.country_code if alert.affected_area else None,
            center_lat=alert.affected_area.center_lat if alert.affected_area else 0,
            center_lng=alert.affected_area.center_lng if alert.affected_area else 0,
            radius_km=alert.affected_area.radius_km if alert.affected_area else 10
        )
        
        situation.alert_ids.append(alert.id)
        
        self._situations[situation.id] = situation
        self._alert_to_situation[alert.id] = situation.id
        
        return situation
    
    def add_alert_to_situation(
        self,
        situation_id: str,
        alert: Alert
    ):
        """Add a related alert to an existing situation."""
        situation = self._situations.get(situation_id)
        if not situation:
            return
        
        if alert.id not in situation.alert_ids:
            situation.alert_ids.append(alert.id)
        
        self._alert_to_situation[alert.id] = situation_id
        
        # Update situation based on alert
        if self._severity_value(alert.severity) > self._severity_value(situation.severity):
            situation.severity = alert.severity
            situation.add_update(
                "escalation",
                f"Situation escalated to {alert.severity.value}",
                "system"
            )
    
    def add_update(
        self,
        situation_id: str,
        update_type: str,
        content: str,
        source: str
    ):
        """Add an update to a situation."""
        situation = self._situations.get(situation_id)
        if situation:
            situation.add_update(update_type, content, source)
    
    def add_official_statement(
        self,
        situation_id: str,
        source: str,
        statement: str,
        url: str = None
    ):
        """Add an official statement."""
        situation = self._situations.get(situation_id)
        if situation:
            situation.official_statements.append({
                "source": source,
                "statement": statement,
                "url": url,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
            
            situation.add_update(
                "official_statement",
                f"Official statement from {source}",
                source
            )
    
    def add_news_coverage(
        self,
        situation_id: str,
        title: str,
        source: str,
        url: str
    ):
        """Add news coverage link."""
        situation = self._situations.get(situation_id)
        if situation:
            situation.news_coverage.append({
                "title": title,
                "source": source,
                "url": url,
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
    
    def resolve_situation(
        self,
        situation_id: str,
        resolution_note: str
    ):
        """Mark situation as resolved."""
        situation = self._situations.get(situation_id)
        if situation:
            situation.status = "resolved"
            situation.resolved_at = datetime.now(timezone.utc)
            
            situation.add_update(
                "resolution",
                resolution_note,
                "system"
            )
    
    def follow_situation(self, user_id: str, situation_id: str):
        """User follows a situation for updates."""
        if user_id not in self._user_follows:
            self._user_follows[user_id] = []
        
        if situation_id not in self._user_follows[user_id]:
            self._user_follows[user_id].append(situation_id)
        
        situation = self._situations.get(situation_id)
        if situation and user_id not in situation.followers:
            situation.followers.append(user_id)
    
    def unfollow_situation(self, user_id: str, situation_id: str):
        """User unfollows a situation."""
        if user_id in self._user_follows:
            self._user_follows[user_id] = [
                s for s in self._user_follows[user_id] if s != situation_id
            ]
        
        situation = self._situations.get(situation_id)
        if situation and user_id in situation.followers:
            situation.followers.remove(user_id)
    
    def get_situation(self, situation_id: str) -> Optional[Dict]:
        """Get situation details."""
        situation = self._situations.get(situation_id)
        if not situation:
            return None
        
        return {
            **situation.to_dict(),
            "updates": [
                {
                    "timestamp": u.timestamp.isoformat(),
                    "type": u.update_type,
                    "content": u.content,
                    "source": u.source
                }
                for u in situation.updates[-50:]  # Last 50 updates
            ],
            "official_statements": situation.official_statements,
            "news_coverage": situation.news_coverage[-10:]
        }
    
    def get_active_situations(
        self,
        country_code: str = None,
        severity: AlertSeverity = None
    ) -> List[Dict]:
        """Get all active situations."""
        situations = []
        
        for situation in self._situations.values():
            if situation.status != "active":
                continue
            
            if country_code and situation.country_code != country_code:
                continue
            
            if severity and situation.severity != severity:
                continue
            
            situations.append(situation.to_dict())
        
        # Sort by severity and recency
        situations.sort(
            key=lambda s: (
                self._severity_value(AlertSeverity(s["severity"])),
                s["timeline"]["last_update"]
            ),
            reverse=True
        )
        
        return situations
    
    def get_user_followed_situations(self, user_id: str) -> List[Dict]:
        """Get situations user is following."""
        followed_ids = self._user_follows.get(user_id, [])
        
        return [
            self.get_situation(sid)
            for sid in followed_ids
            if self._situations.get(sid)
        ]
    
    def get_situation_for_alert(self, alert_id: str) -> Optional[str]:
        """Get situation ID for an alert."""
        return self._alert_to_situation.get(alert_id)
    
    def _severity_value(self, severity: AlertSeverity) -> int:
        return {
            AlertSeverity.LOW: 1,
            AlertSeverity.MODERATE: 2,
            AlertSeverity.HIGH: 3,
            AlertSeverity.CRITICAL: 4
        }.get(severity, 0)
