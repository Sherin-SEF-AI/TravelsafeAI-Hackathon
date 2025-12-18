"""
TravelSafe AI - GDACS Global Disaster Alert Integration

Global Disaster Alert and Coordination System integration.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging
import xml.etree.ElementTree as ET
import hashlib

from .base import (
    EnvironmentalDataSourceBase, EnvironmentalAlert,
    HazardType, HazardSeverity, AlertStatus
)

logger = logging.getLogger(__name__)


class GDACSIntegration(EnvironmentalDataSourceBase):
    """
    GDACS - Global Disaster Alert and Coordination System integration.
    
    Provides alerts for earthquakes, tropical cyclones, floods, and volcanoes.
    """
    
    SOURCE_NAME = "GDACS"
    
    # GDACS RSS feeds
    FEEDS = {
        "all": "https://www.gdacs.org/xml/rss.xml",
        "earthquakes": "https://www.gdacs.org/xml/rss_eq.xml",
        "cyclones": "https://www.gdacs.org/xml/rss_tc.xml",
        "floods": "https://www.gdacs.org/xml/rss_fl.xml",
        "volcanoes": "https://www.gdacs.org/xml/rss_vo.xml"
    }
    
    # GDACS alert levels to severity
    ALERT_LEVEL_MAP = {
        "Green": HazardSeverity.MINOR,
        "Orange": HazardSeverity.MODERATE,
        "Red": HazardSeverity.SEVERE
    }
    
    # Event types to hazard types
    EVENT_TYPE_MAP = {
        "EQ": HazardType.EARTHQUAKE,
        "TC": HazardType.HURRICANE,
        "FL": HazardType.FLOOD,
        "VO": HazardType.VOLCANIC_ACTIVITY,
        "DR": HazardType.DROUGHT,
        "WF": HazardType.WILDFIRE
    }
    
    async def fetch_alerts(
        self,
        bbox: Optional[tuple] = None,
        min_severity: HazardSeverity = HazardSeverity.MINOR,
        event_type: str = "all"
    ) -> List[EnvironmentalAlert]:
        """
        Fetch GDACS disaster alerts.
        
        Args:
            bbox: Bounding box filter
            min_severity: Minimum severity level
            event_type: "all", "earthquakes", "cyclones", "floods", "volcanoes"
        """
        logger.info(f"[{self.SOURCE_NAME}] Fetching {event_type} alerts")
        
        url = self.FEEDS.get(event_type, self.FEEDS["all"])
        
        data = await self._make_request(url)
        
        if not data:
            logger.warning(f"[{self.SOURCE_NAME}] Feed unavailable, using sample data")
            return self._get_sample_data()
        
        alerts = self._parse_response(data)
        
        # Filter by severity
        alerts = [a for a in alerts if a.severity.value >= min_severity.value]
        
        # Filter by bbox
        if bbox:
            min_lat, min_lon, max_lat, max_lon = bbox
            alerts = [
                a for a in alerts
                if min_lat <= a.latitude <= max_lat and min_lon <= a.longitude <= max_lon
            ]
        
        return alerts
    
    async def _make_request(self, url: str, params: Optional[Dict] = None) -> Optional[str]:
        """Override to handle XML response."""
        try:
            self._request_count += 1
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            return response.text
        except Exception as e:
            logger.error(f"[{self.SOURCE_NAME}] Request error: {e}")
            return None
    
    def _parse_response(self, xml_data: str) -> List[EnvironmentalAlert]:
        """Parse GDACS RSS feed."""
        alerts = []
        
        try:
            root = ET.fromstring(xml_data)
            
            # GDACS uses custom namespace
            ns = {
                "gdacs": "http://www.gdacs.org",
                "georss": "http://www.georss.org/georss"
            }
            
            for item in root.findall(".//item"):
                alert = self._parse_item(item, ns)
                if alert:
                    alerts.append(alert)
                    
        except ET.ParseError as e:
            logger.error(f"[{self.SOURCE_NAME}] XML parse error: {e}")
        
        return alerts
    
    def _parse_item(self, item: ET.Element, ns: Dict) -> Optional[EnvironmentalAlert]:
        """Parse single RSS item."""
        title = item.findtext("title", "")
        description = item.findtext("description", "")
        link = item.findtext("link", "")
        pub_date = item.findtext("pubDate", "")
        
        if not title:
            return None
        
        # Get GDACS-specific data
        event_type = item.findtext("gdacs:eventtype", "", ns)
        alert_level = item.findtext("gdacs:alertlevel", "Green", ns)
        severity_score = item.findtext("gdacs:severity", "", ns)
        population = item.findtext("gdacs:population", "", ns)
        
        # Get location
        point = item.findtext("georss:point", "", ns)
        lat, lng = 0.0, 0.0
        if point:
            try:
                parts = point.strip().split()
                lat, lng = float(parts[0]), float(parts[1])
            except (ValueError, IndexError):
                pass
        
        # Determine hazard type
        hazard_type = self.EVENT_TYPE_MAP.get(event_type, HazardType.OTHER)
        
        # Determine severity
        severity = self.ALERT_LEVEL_MAP.get(alert_level, HazardSeverity.MODERATE)
        
        # Get magnitude for earthquakes
        magnitude = None
        if event_type == "EQ" and severity_score:
            try:
                magnitude = float(severity_score.split()[0])
            except (ValueError, IndexError):
                pass
        
        # Parse population affected
        pop_affected = None
        if population:
            try:
                pop_affected = int(population.replace(",", ""))
            except ValueError:
                pass
        
        # Parse date
        event_time = None
        if pub_date:
            try:
                event_time = datetime.strptime(pub_date[:25], "%a, %d %b %Y %H:%M:%S")
                event_time = event_time.replace(tzinfo=timezone.utc)
            except ValueError:
                pass
        
        # Generate ID
        alert_id = hashlib.md5(f"{title}{pub_date}".encode()).hexdigest()[:12]
        
        return EnvironmentalAlert(
            id=f"gdacs_{alert_id}",
            title=title,
            description=description[:500] if description else "",
            hazard_type=hazard_type,
            severity=severity,
            status=AlertStatus.WARNING if severity.value >= 3 else AlertStatus.WATCH,
            latitude=lat,
            longitude=lng,
            event_time=event_time,
            magnitude=magnitude,
            population_affected=pop_affected,
            protective_actions=self._get_protective_actions(hazard_type, severity),
            source_name=self.SOURCE_NAME,
            source_url=link
        )
    
    def _get_protective_actions(
        self, 
        hazard_type: HazardType, 
        severity: HazardSeverity
    ) -> List[str]:
        """Get protective actions based on hazard type."""
        actions = {
            HazardType.EARTHQUAKE: [
                "Be prepared for aftershocks",
                "Check for damage before entering buildings",
                "Have emergency supplies ready"
            ],
            HazardType.HURRICANE: [
                "Monitor official updates",
                "Follow evacuation orders",
                "Prepare emergency supplies"
            ],
            HazardType.FLOOD: [
                "Move to higher ground if necessary",
                "Avoid flood waters",
                "Do not drive through flooded areas"
            ],
            HazardType.VOLCANIC_ACTIVITY: [
                "Monitor volcanic activity alerts",
                "Be prepared to evacuate",
                "Avoid areas near volcano"
            ]
        }
        
        return actions.get(hazard_type, ["Monitor official updates"])
    
    def _get_sample_data(self) -> List[EnvironmentalAlert]:
        """Sample GDACS alerts for demo."""
        return [
            EnvironmentalAlert(
                id="gdacs_sample_1",
                title="Tropical Cyclone DANA - Philippines",
                description="Tropical cyclone with maximum sustained winds of 130 km/h approaching Philippines.",
                hazard_type=HazardType.HURRICANE,
                severity=HazardSeverity.SEVERE,
                status=AlertStatus.WARNING,
                latitude=14.5995,
                longitude=120.9842,
                wind_speed_kmh=130,
                population_affected=5000000,
                protective_actions=[
                    "Follow evacuation orders",
                    "Secure loose outdoor items",
                    "Stock emergency supplies"
                ],
                source_name=self.SOURCE_NAME
            ),
            EnvironmentalAlert(
                id="gdacs_sample_2",
                title="Flood - Bangladesh",
                description="Major flooding along Brahmaputra River affecting multiple districts.",
                hazard_type=HazardType.FLOOD,
                severity=HazardSeverity.MODERATE,
                status=AlertStatus.WARNING,
                latitude=23.8103,
                longitude=90.4125,
                population_affected=2000000,
                protective_actions=[
                    "Move to higher ground",
                    "Avoid flooded areas",
                    "Boil drinking water"
                ],
                source_name=self.SOURCE_NAME
            )
        ]
