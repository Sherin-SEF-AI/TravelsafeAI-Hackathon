"""
TravelSafe AI - Alert Generation Pipeline

Generates alerts from data source updates.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging
import asyncio

from ..models.schema import (
    Alert, AlertType, AlertSeverity, AlertStatus,
    GeoArea, AlertContent, get_impact_radius
)

logger = logging.getLogger(__name__)


# Alert thresholds by incident type
INCIDENT_ALERT_THRESHOLDS = {
    "terrorism": (AlertSeverity.CRITICAL, 1),      # Any terrorism = critical
    "mass_shooting": (AlertSeverity.CRITICAL, 1),
    "homicide": (AlertSeverity.HIGH, 3),           # 3+ in area = high
    "shooting": (AlertSeverity.HIGH, 2),
    "armed_robbery": (AlertSeverity.HIGH, 3),
    "assault": (AlertSeverity.MODERATE, 5),
    "robbery": (AlertSeverity.MODERATE, 5),
    "protest": (AlertSeverity.MODERATE, 1),
    "civil_unrest": (AlertSeverity.HIGH, 1),
    "theft": (AlertSeverity.LOW, 10),
}


class AlertGenerationPipeline:
    """
    Generates alerts from incoming data source updates.
    
    Handles:
    - Incident data
    - Advisory changes
    - Health alerts
    - Weather alerts
    - Civil unrest
    - Travel disruptions
    """
    
    def __init__(self):
        # Alert queue for delivery
        self._alert_queue: asyncio.Queue = asyncio.Queue()
        
        # Active alerts index
        self._active_alerts: Dict[str, Alert] = {}
        
        # Correlation tracking
        self._source_to_alert: Dict[str, str] = {}  # source_id -> alert_id
    
    async def process_incident(
        self,
        incident_id: str,
        incident_type: str,
        severity_score: int,
        latitude: float,
        longitude: float,
        country_code: str,
        description: str,
        source: str,
        timestamp: Optional[datetime] = None
    ) -> Optional[Alert]:
        """
        Process incoming incident data and generate alert if warranted.
        """
        # Check against thresholds
        threshold_config = INCIDENT_ALERT_THRESHOLDS.get(
            incident_type.lower(),
            (AlertSeverity.LOW, 5)
        )
        threshold_severity, threshold_count = threshold_config
        
        # For now, single incident triggers (would aggregate in production)
        if severity_score < 2:
            return None  # Too minor
        
        # Determine alert severity
        if severity_score >= 5:
            alert_severity = AlertSeverity.CRITICAL
        elif severity_score >= 4:
            alert_severity = AlertSeverity.HIGH
        elif severity_score >= 3:
            alert_severity = AlertSeverity.MODERATE
        else:
            alert_severity = AlertSeverity.LOW
        
        # Use threshold severity if higher
        if self._severity_value(threshold_severity) > self._severity_value(alert_severity):
            alert_severity = threshold_severity
        
        # Calculate impact radius
        radius = get_impact_radius(AlertType.INCIDENT_ALERT, alert_severity)
        
        # Create alert
        alert = Alert(
            alert_type=AlertType.INCIDENT_ALERT,
            severity=alert_severity,
            status=AlertStatus.ACTIVE,
            affected_area=GeoArea(
                center_lat=latitude,
                center_lng=longitude,
                radius_km=radius,
                country_code=country_code
            ),
            source_id=incident_id,
            source_type=f"incident:{incident_type}",
            created_at=timestamp or datetime.now(timezone.utc)
        )
        
        # Generate content
        alert.content = await self._generate_incident_content(
            incident_type, description, country_code, alert_severity
        )
        
        # Track
        self._active_alerts[alert.id] = alert
        self._source_to_alert[incident_id] = alert.id
        
        # Queue for delivery
        await self._alert_queue.put(alert)
        
        logger.info(f"Generated incident alert {alert.id} - {alert_severity.value}")
        
        return alert
    
    async def process_advisory_change(
        self,
        country_code: str,
        old_level: int,
        new_level: int,
        change_reason: str,
        source: str
    ) -> Optional[Alert]:
        """Process government advisory level change."""
        
        # Only alert on increases
        if new_level <= old_level:
            return None
        
        # Determine severity
        if new_level >= 4:
            severity = AlertSeverity.CRITICAL
        elif new_level >= 3:
            severity = AlertSeverity.HIGH
        else:
            severity = AlertSeverity.MODERATE
        
        alert = Alert(
            alert_type=AlertType.ADVISORY_CHANGE,
            severity=severity,
            status=AlertStatus.ACTIVE,
            affected_area=GeoArea(
                center_lat=0,
                center_lng=0,
                radius_km=0,  # Country-wide
                country_code=country_code
            ),
            source_type=f"advisory:{source}"
        )
        
        alert.content = AlertContent(
            title=f"Travel Advisory Raised for {country_code}",
            summary=f"Government advisory level increased from {old_level} to {new_level}. {change_reason}",
            full_details=f"The travel advisory for {country_code} has been raised from level {old_level} to level {new_level}.\n\n{change_reason}",
            recommended_actions=[
                "Review your travel plans",
                "Check with your embassy for latest guidance",
                "Consider travel insurance coverage",
                "Register with your embassy if traveling"
            ],
            source_attribution=[source]
        )
        
        self._active_alerts[alert.id] = alert
        await self._alert_queue.put(alert)
        
        logger.info(f"Generated advisory alert for {country_code}")
        
        return alert
    
    async def process_health_alert(
        self,
        disease: str,
        severity: str,
        country_code: str,
        regions: List[str],
        description: str,
        source: str
    ) -> Optional[Alert]:
        """Process health/disease outbreak alert."""
        
        # Map severity
        severity_map = {
            "outbreak": AlertSeverity.HIGH,
            "endemic": AlertSeverity.MODERATE,
            "watch": AlertSeverity.LOW,
            "warning": AlertSeverity.HIGH,
            "emergency": AlertSeverity.CRITICAL
        }
        alert_severity = severity_map.get(severity.lower(), AlertSeverity.MODERATE)
        
        alert = Alert(
            alert_type=AlertType.HEALTH_ALERT,
            severity=alert_severity,
            status=AlertStatus.ACTIVE,
            affected_area=GeoArea(
                center_lat=0,
                center_lng=0,
                radius_km=0,
                country_code=country_code
            ),
            source_type=f"health:{source}"
        )
        
        # Generate health-specific content
        actions = [
            "Consult a travel health specialist before your trip",
            "Check vaccination requirements",
            "Pack appropriate medications",
        ]
        
        if alert_severity in [AlertSeverity.CRITICAL, AlertSeverity.HIGH]:
            actions.insert(0, "Consider postponing non-essential travel")
        
        alert.content = AlertContent(
            title=f"Health Alert: {disease} in {country_code}",
            summary=description[:200],
            full_details=description,
            recommended_actions=actions,
            source_attribution=[source]
        )
        
        self._active_alerts[alert.id] = alert
        await self._alert_queue.put(alert)
        
        return alert
    
    async def process_weather_alert(
        self,
        event_type: str,
        severity: str,
        latitude: float,
        longitude: float,
        radius_km: float,
        description: str,
        valid_until: datetime,
        source: str
    ) -> Optional[Alert]:
        """Process severe weather/natural disaster alert."""
        
        severity_map = {
            "extreme": AlertSeverity.CRITICAL,
            "severe": AlertSeverity.HIGH,
            "moderate": AlertSeverity.MODERATE,
            "minor": AlertSeverity.LOW
        }
        alert_severity = severity_map.get(severity.lower(), AlertSeverity.MODERATE)
        
        alert = Alert(
            alert_type=AlertType.WEATHER_ALERT,
            severity=alert_severity,
            status=AlertStatus.ACTIVE,
            affected_area=GeoArea(
                center_lat=latitude,
                center_lng=longitude,
                radius_km=radius_km
            ),
            source_type=f"weather:{source}",
            valid_until=valid_until
        )
        
        # Weather-specific actions
        actions = self._get_weather_actions(event_type, alert_severity)
        
        alert.content = AlertContent(
            title=f"Weather Alert: {event_type.title()}",
            summary=description[:200],
            full_details=description,
            recommended_actions=actions,
            source_attribution=[source]
        )
        
        self._active_alerts[alert.id] = alert
        await self._alert_queue.put(alert)
        
        return alert
    
    async def process_civil_unrest(
        self,
        event_type: str,
        latitude: float,
        longitude: float,
        description: str,
        expected_duration_hours: int,
        source: str
    ) -> Optional[Alert]:
        """Process civil unrest/protest alert."""
        
        # Determine severity based on event type
        if "violence" in event_type.lower() or "riot" in event_type.lower():
            severity = AlertSeverity.HIGH
        elif "protest" in event_type.lower():
            severity = AlertSeverity.MODERATE
        else:
            severity = AlertSeverity.MODERATE
        
        radius = get_impact_radius(AlertType.CIVIL_UNREST, severity)
        
        alert = Alert(
            alert_type=AlertType.CIVIL_UNREST,
            severity=severity,
            status=AlertStatus.ACTIVE,
            affected_area=GeoArea(
                center_lat=latitude,
                center_lng=longitude,
                radius_km=radius
            ),
            source_type=f"unrest:{source}",
            valid_until=datetime.now(timezone.utc) + timedelta(hours=expected_duration_hours)
        )
        
        alert.content = AlertContent(
            title=f"Civil Unrest: {event_type.title()}",
            summary=description[:200],
            full_details=description,
            recommended_actions=[
                "Avoid the affected area",
                "Monitor local news for updates",
                "Have an alternative route planned",
                "Keep embassy contact information handy"
            ],
            source_attribution=[source]
        )
        
        self._active_alerts[alert.id] = alert
        await self._alert_queue.put(alert)
        
        return alert
    
    async def _generate_incident_content(
        self,
        incident_type: str,
        description: str,
        country_code: str,
        severity: AlertSeverity
    ) -> AlertContent:
        """Generate content for an incident alert."""
        
        # Title templates
        title_templates = {
            "terrorism": f"⚠️ Security Incident in {country_code}",
            "shooting": f"⚠️ Shooting Incident Reported",
            "assault": f"Safety Alert: Assault Reported",
            "robbery": f"Crime Alert: Robbery Reported",
            "protest": f"Civil Activity: Protest Underway",
        }
        
        title = title_templates.get(
            incident_type.lower(),
            f"Safety Alert in {country_code}"
        )[:80]
        
        # Recommended actions based on severity
        actions = []
        if severity == AlertSeverity.CRITICAL:
            actions = [
                "Seek immediate shelter if in the area",
                "Follow instructions from local authorities",
                "Contact your embassy",
                "Avoid the affected area entirely"
            ]
        elif severity == AlertSeverity.HIGH:
            actions = [
                "Avoid the affected area",
                "Stay alert and aware of surroundings",
                "Monitor local news for updates",
                "Have embassy contact ready"
            ]
        else:
            actions = [
                "Exercise increased caution in the area",
                "Be aware of your surroundings",
                "Report suspicious activity to authorities"
            ]
        
        return AlertContent(
            title=title,
            summary=f"{incident_type.title()} reported. {description[:100]}",
            full_details=description,
            recommended_actions=actions,
            source_attribution=["Local incident reports"]
        )
    
    def _get_weather_actions(
        self,
        event_type: str,
        severity: AlertSeverity
    ) -> List[str]:
        """Get recommended actions for weather events."""
        
        event_lower = event_type.lower()
        
        if "hurricane" in event_lower or "typhoon" in event_lower:
            return [
                "Seek sturdy shelter immediately",
                "Stay away from windows",
                "Have emergency supplies ready",
                "Follow evacuation orders if issued"
            ]
        elif "earthquake" in event_lower:
            return [
                "Drop, cover, and hold on during shaking",
                "Move away from buildings when safe",
                "Expect aftershocks",
                "Check for injuries and damage"
            ]
        elif "flood" in event_lower:
            return [
                "Move to higher ground immediately",
                "Do not attempt to cross flooded areas",
                "Avoid driving through water",
                "Follow evacuation routes"
            ]
        else:
            return [
                "Monitor weather updates",
                "Stay indoors if possible",
                "Have emergency supplies ready",
                "Follow local authority guidance"
            ]
    
    def _severity_value(self, severity: AlertSeverity) -> int:
        """Convert severity to numeric value."""
        return {
            AlertSeverity.LOW: 1,
            AlertSeverity.MODERATE: 2,
            AlertSeverity.HIGH: 3,
            AlertSeverity.CRITICAL: 4
        }.get(severity, 0)
    
    async def get_pending_alerts(self) -> List[Alert]:
        """Get alerts pending delivery."""
        alerts = []
        while not self._alert_queue.empty():
            try:
                alert = self._alert_queue.get_nowait()
                alerts.append(alert)
            except asyncio.QueueEmpty:
                break
        return alerts
    
    def get_active_alerts(self) -> List[Alert]:
        """Get all active alerts."""
        return [a for a in self._active_alerts.values() if a.is_active()]
    
    def get_alert_by_id(self, alert_id: str) -> Optional[Alert]:
        """Get alert by ID."""
        return self._active_alerts.get(alert_id)
