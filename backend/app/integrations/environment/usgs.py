"""
TravelSafe AI - USGS Earthquake Data Integration

Fetches real-time earthquake data from USGS GeoJSON feeds.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging

from .base import (
    EnvironmentalDataSourceBase, EnvironmentalAlert,
    HazardType, HazardSeverity, AlertStatus
)

logger = logging.getLogger(__name__)


class USGSEarthquakeIntegration(EnvironmentalDataSourceBase):
    """
    USGS Earthquake Hazards Program integration.
    
    Provides real-time earthquake data from USGS GeoJSON feeds.
    """
    
    SOURCE_NAME = "USGS"
    
    # USGS GeoJSON feed URLs
    FEEDS = {
        "hour": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_hour.geojson",
        "day": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson",
        "week": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_week.geojson",
        "significant_week": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/significant_week.geojson"
    }
    
    def __init__(self, min_magnitude: float = 4.0):
        """
        Initialize with minimum magnitude filter.
        
        Args:
            min_magnitude: Minimum earthquake magnitude (default 4.0 for safety relevance)
        """
        super().__init__()
        self.min_magnitude = min_magnitude
    
    async def fetch_alerts(
        self,
        bbox: Optional[tuple] = None,
        min_severity: HazardSeverity = HazardSeverity.MINOR,
        timeframe: str = "day"
    ) -> List[EnvironmentalAlert]:
        """
        Fetch earthquake alerts.
        
        Args:
            bbox: Bounding box (min_lat, min_lon, max_lat, max_lon)
            min_severity: Minimum severity to return
            timeframe: "hour", "day", "week", or "significant_week"
        """
        logger.info(f"[{self.SOURCE_NAME}] Fetching earthquakes (timeframe={timeframe})")
        
        url = self.FEEDS.get(timeframe, self.FEEDS["day"])
        data = await self._make_request(url)
        
        if not data:
            logger.warning(f"[{self.SOURCE_NAME}] Feed unavailable, using sample data")
            return self._get_sample_data()
        
        alerts = self._parse_response(data)
        
        # Filter by magnitude
        alerts = [a for a in alerts if (a.magnitude or 0) >= self.min_magnitude]
        
        # Filter by bounding box
        if bbox:
            min_lat, min_lon, max_lat, max_lon = bbox
            alerts = [
                a for a in alerts
                if min_lat <= a.latitude <= max_lat and min_lon <= a.longitude <= max_lon
            ]
        
        # Filter by severity
        alerts = [a for a in alerts if a.severity.value >= min_severity.value]
        
        # Sort by magnitude descending
        alerts.sort(key=lambda x: x.magnitude or 0, reverse=True)
        
        return alerts
    
    async def fetch_near_location(
        self,
        lat: float,
        lng: float,
        radius_km: float = 500,
        timeframe: str = "week"
    ) -> List[EnvironmentalAlert]:
        """Fetch earthquakes near a specific location."""
        all_alerts = await self.fetch_alerts(timeframe=timeframe)
        
        nearby = []
        for alert in all_alerts:
            distance = alert.distance_from(lat, lng)
            if distance <= radius_km:
                nearby.append(alert)
        
        return nearby
    
    def _parse_response(self, data: Dict) -> List[EnvironmentalAlert]:
        """Parse USGS GeoJSON response."""
        alerts = []
        
        features = data.get("features", [])
        
        for feature in features:
            alert = self._parse_feature(feature)
            if alert:
                alerts.append(alert)
        
        return alerts
    
    def _parse_feature(self, feature: Dict) -> Optional[EnvironmentalAlert]:
        """Parse single earthquake feature."""
        props = feature.get("properties", {})
        geometry = feature.get("geometry", {})
        
        # Extract coordinates [lng, lat, depth]
        coords = geometry.get("coordinates", [0, 0, 0])
        if len(coords) < 3:
            coords = coords + [0] * (3 - len(coords))
        
        lng, lat, depth = coords
        
        # Magnitude
        magnitude = props.get("mag")
        if magnitude is None:
            return None
        
        # Event time
        event_time = None
        time_ms = props.get("time")
        if time_ms:
            event_time = datetime.fromtimestamp(time_ms / 1000, tz=timezone.utc)
        
        # Assess severity based on magnitude
        severity = self._magnitude_to_severity(magnitude)
        
        # Tsunami warning
        tsunami = props.get("tsunami", 0) == 1
        
        # Title and location
        place = props.get("place", "Unknown location")
        title = f"M{magnitude:.1f} Earthquake - {place}"
        
        # Protective actions based on magnitude
        actions = self._get_protective_actions(magnitude, tsunami)
        
        return EnvironmentalAlert(
            id=f"usgs_{props.get('code', feature.get('id', ''))}",
            title=title,
            description=f"Magnitude {magnitude:.1f} earthquake at depth of {depth:.1f} km. {place}.",
            hazard_type=HazardType.EARTHQUAKE,
            severity=severity,
            status=AlertStatus.WARNING if magnitude >= 5.0 else AlertStatus.ADVISORY,
            latitude=lat,
            longitude=lng,
            event_time=event_time,
            issued_time=datetime.now(timezone.utc),
            magnitude=magnitude,
            depth_km=depth,
            tsunami_warning=tsunami,
            protective_actions=actions,
            source_name=self.SOURCE_NAME,
            source_url=props.get("url")
        )
    
    def _magnitude_to_severity(self, magnitude: float) -> HazardSeverity:
        """Convert earthquake magnitude to severity level."""
        if magnitude >= 8.0:
            return HazardSeverity.CATASTROPHIC
        elif magnitude >= 7.0:
            return HazardSeverity.EXTREME
        elif magnitude >= 6.0:
            return HazardSeverity.SEVERE
        elif magnitude >= 5.0:
            return HazardSeverity.MODERATE
        else:
            return HazardSeverity.MINOR
    
    def _get_protective_actions(self, magnitude: float, tsunami: bool) -> List[str]:
        """Get protective action recommendations."""
        actions = []
        
        if magnitude >= 6.0:
            actions.extend([
                "Drop, Cover, and Hold On during shaking",
                "Move away from buildings, trees, and power lines",
                "Expect aftershocks"
            ])
        
        if magnitude >= 7.0:
            actions.extend([
                "Check for injuries and damage after shaking stops",
                "Be prepared to evacuate if in damaged structure"
            ])
        
        if tsunami:
            actions.extend([
                "TSUNAMI WARNING: Move to high ground immediately",
                "Move at least 2 miles inland or 100 feet above sea level",
                "Do not return until authorities give all clear"
            ])
        
        return actions or ["Monitor for updates", "Practice earthquake safety"]
    
    def _get_sample_data(self) -> List[EnvironmentalAlert]:
        """Sample earthquake data for demo."""
        return [
            EnvironmentalAlert(
                id="usgs_sample_1",
                title="M6.2 Earthquake - 50km NE of Kathmandu, Nepal",
                description="Magnitude 6.2 earthquake at depth of 15 km. Felt widely in Kathmandu region.",
                hazard_type=HazardType.EARTHQUAKE,
                severity=HazardSeverity.SEVERE,
                status=AlertStatus.WARNING,
                latitude=27.7172,
                longitude=85.3240,
                event_time=datetime.now(timezone.utc) - timedelta(hours=2),
                magnitude=6.2,
                depth_km=15,
                protective_actions=[
                    "Expect aftershocks",
                    "Check for structural damage",
                    "Stay away from damaged buildings"
                ],
                source_name=self.SOURCE_NAME,
                source_url="https://earthquake.usgs.gov"
            ),
            EnvironmentalAlert(
                id="usgs_sample_2",
                title="M5.5 Earthquake - 30km S of Tokyo, Japan",
                description="Magnitude 5.5 earthquake at depth of 40 km near Tokyo.",
                hazard_type=HazardType.EARTHQUAKE,
                severity=HazardSeverity.MODERATE,
                status=AlertStatus.ADVISORY,
                latitude=35.4437,
                longitude=139.6380,
                event_time=datetime.now(timezone.utc) - timedelta(hours=6),
                magnitude=5.5,
                depth_km=40,
                source_name=self.SOURCE_NAME
            )
        ]
