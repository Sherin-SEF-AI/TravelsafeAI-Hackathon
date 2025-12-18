"""
TravelSafe AI - NOAA Weather Alerts Integration

Fetches active weather warnings, watches, and advisories from NOAA.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging

from .base import (
    EnvironmentalDataSourceBase, EnvironmentalAlert,
    HazardType, HazardSeverity, AlertStatus
)

logger = logging.getLogger(__name__)


# NOAA event types to hazard type mapping
NOAA_HAZARD_MAP = {
    # Tropical
    "Hurricane Warning": HazardType.HURRICANE,
    "Hurricane Watch": HazardType.HURRICANE,
    "Tropical Storm Warning": HazardType.HURRICANE,
    "Tropical Storm Watch": HazardType.HURRICANE,
    "Hurricane Force Wind Warning": HazardType.HURRICANE,
    
    # Tornado
    "Tornado Warning": HazardType.TORNADO,
    "Tornado Watch": HazardType.TORNADO,
    
    # Severe Weather
    "Severe Thunderstorm Warning": HazardType.SEVERE_STORM,
    "Severe Thunderstorm Watch": HazardType.SEVERE_STORM,
    
    # Flood
    "Flash Flood Warning": HazardType.FLOOD,
    "Flash Flood Watch": HazardType.FLOOD,
    "Flood Warning": HazardType.FLOOD,
    "Flood Watch": HazardType.FLOOD,
    "Coastal Flood Warning": HazardType.FLOOD,
    
    # Winter
    "Blizzard Warning": HazardType.BLIZZARD,
    "Winter Storm Warning": HazardType.BLIZZARD,
    "Winter Storm Watch": HazardType.BLIZZARD,
    "Ice Storm Warning": HazardType.BLIZZARD,
    
    # Temperature
    "Excessive Heat Warning": HazardType.EXTREME_HEAT,
    "Heat Advisory": HazardType.EXTREME_HEAT,
    "Extreme Cold Warning": HazardType.EXTREME_COLD,
    "Wind Chill Warning": HazardType.EXTREME_COLD,
    
    # Fire
    "Red Flag Warning": HazardType.WILDFIRE,
    "Fire Weather Watch": HazardType.WILDFIRE,
    
    # Air Quality
    "Air Quality Alert": HazardType.POOR_AIR_QUALITY,
    
    # Tsunami
    "Tsunami Warning": HazardType.TSUNAMI,
    "Tsunami Watch": HazardType.TSUNAMI,
}


class NOAAWeatherIntegration(EnvironmentalDataSourceBase):
    """
    NOAA Weather Alerts integration.
    
    Provides active weather warnings, watches, and advisories.
    """
    
    SOURCE_NAME = "NOAA"
    ALERTS_URL = "https://api.weather.gov/alerts/active"
    
    def __init__(self):
        super().__init__()
        # Override User-Agent as NOAA requires identification
        self.client.headers["User-Agent"] = "TravelSafe-AI/2.0 (contact@travelsafe.ai)"
    
    async def fetch_alerts(
        self,
        bbox: Optional[tuple] = None,
        min_severity: HazardSeverity = HazardSeverity.MINOR,
        state: Optional[str] = None,
        zone: Optional[str] = None
    ) -> List[EnvironmentalAlert]:
        """
        Fetch active weather alerts.
        
        Args:
            bbox: Bounding box (min_lat, min_lon, max_lat, max_lon)
            min_severity: Minimum severity level
            state: US state code (e.g., "CA", "FL")
            zone: NOAA forecast zone
        """
        logger.info(f"[{self.SOURCE_NAME}] Fetching weather alerts")
        
        params = {"status": "actual"}
        
        if state:
            params["area"] = state
        
        data = await self._make_request(self.ALERTS_URL, params=params)
        
        if not data:
            logger.warning(f"[{self.SOURCE_NAME}] API unavailable, using sample data")
            return self._get_sample_data()
        
        alerts = self._parse_response(data)
        
        # Filter by severity
        alerts = [a for a in alerts if a.severity.value >= min_severity.value]
        
        return alerts
    
    async def fetch_by_point(self, lat: float, lng: float) -> List[EnvironmentalAlert]:
        """Fetch alerts for a specific location."""
        url = f"https://api.weather.gov/alerts/active"
        params = {"point": f"{lat},{lng}"}
        
        data = await self._make_request(url, params=params)
        
        if not data:
            return []
        
        return self._parse_response(data)
    
    def _parse_response(self, data: Dict) -> List[EnvironmentalAlert]:
        """Parse NOAA GeoJSON response."""
        alerts = []
        
        features = data.get("features", [])
        
        for feature in features:
            alert = self._parse_feature(feature)
            if alert:
                alerts.append(alert)
        
        return alerts
    
    def _parse_feature(self, feature: Dict) -> Optional[EnvironmentalAlert]:
        """Parse single alert feature."""
        props = feature.get("properties", {})
        geometry = feature.get("geometry")
        
        # Get event type
        event = props.get("event", "")
        if not event:
            return None
        
        # Map to hazard type
        hazard_type = NOAA_HAZARD_MAP.get(event, HazardType.OTHER)
        
        # Get location (centroid of polygon or first point)
        lat, lng = 0.0, 0.0
        if geometry:
            coords = geometry.get("coordinates", [])
            if coords:
                # Get centroid approximation
                if geometry.get("type") == "Polygon":
                    all_coords = coords[0] if coords else []
                    if all_coords:
                        lng = sum(c[0] for c in all_coords) / len(all_coords)
                        lat = sum(c[1] for c in all_coords) / len(all_coords)
                else:
                    lng, lat = coords[0] if isinstance(coords[0], list) else coords[:2]
        
        # Severity
        noaa_severity = props.get("severity", "").lower()
        severity = self._map_severity(noaa_severity)
        
        # Status (watch vs warning)
        status = AlertStatus.WARNING if "Warning" in event else AlertStatus.WATCH
        if "Advisory" in event:
            status = AlertStatus.ADVISORY
        
        # Times
        effective = props.get("effective")
        expires = props.get("expires")
        
        start_time = None
        end_time = None
        if effective:
            try:
                start_time = datetime.fromisoformat(effective.replace('Z', '+00:00'))
            except ValueError:
                pass
        if expires:
            try:
                end_time = datetime.fromisoformat(expires.replace('Z', '+00:00'))
            except ValueError:
                pass
        
        # Affected areas
        areas = []
        area_desc = props.get("areaDesc", "")
        if area_desc:
            areas = [a.strip() for a in area_desc.split(";")]
        
        # Protective actions
        actions = self._get_protective_actions(event, props.get("instruction", ""))
        
        return EnvironmentalAlert(
            id=f"noaa_{props.get('id', '')}",
            title=f"{event} - {props.get('headline', '')}",
            description=props.get("description", "")[:500],
            hazard_type=hazard_type,
            severity=severity,
            status=status,
            latitude=lat,
            longitude=lng,
            affected_areas=areas,
            start_time=start_time,
            end_time=end_time,
            issued_time=datetime.now(timezone.utc),
            protective_actions=actions,
            source_name=self.SOURCE_NAME,
            source_url=f"https://alerts.weather.gov"
        )
    
    def _map_severity(self, noaa_severity: str) -> HazardSeverity:
        """Map NOAA severity to standard severity."""
        mapping = {
            "extreme": HazardSeverity.CATASTROPHIC,
            "severe": HazardSeverity.EXTREME,
            "moderate": HazardSeverity.SEVERE,
            "minor": HazardSeverity.MODERATE,
            "unknown": HazardSeverity.MINOR
        }
        return mapping.get(noaa_severity, HazardSeverity.MODERATE)
    
    def _get_protective_actions(self, event: str, instruction: str) -> List[str]:
        """Get protective actions for event type."""
        actions = []
        
        if "Tornado" in event:
            actions = [
                "Seek shelter immediately in interior room on lowest floor",
                "Avoid windows",
                "If outdoors, lie flat in a ditch"
            ]
        elif "Hurricane" in event:
            actions = [
                "Follow evacuation orders",
                "Secure outdoor objects",
                "Have emergency supplies ready",
                "Stay away from windows"
            ]
        elif "Flash Flood" in event:
            actions = [
                "Move to higher ground immediately",
                "Never drive through flooded roads",
                "Turn around, don't drown"
            ]
        elif "Excessive Heat" in event:
            actions = [
                "Stay in air-conditioned spaces",
                "Drink plenty of water",
                "Limit outdoor activity during peak heat"
            ]
        elif "Blizzard" in event or "Winter Storm" in event:
            actions = [
                "Stay indoors if possible",
                "Have emergency supplies and warm clothing",
                "Avoid travel until conditions improve"
            ]
        
        # Add any specific instructions
        if instruction and len(instruction) < 200:
            actions.append(instruction)
        
        return actions
    
    def _get_sample_data(self) -> List[EnvironmentalAlert]:
        """Sample weather alerts for demo."""
        return [
            EnvironmentalAlert(
                id="noaa_sample_1",
                title="Hurricane Warning - Florida Gulf Coast",
                description="Hurricane with sustained winds of 110 mph expected to make landfall.",
                hazard_type=HazardType.HURRICANE,
                severity=HazardSeverity.EXTREME,
                status=AlertStatus.WARNING,
                latitude=27.9944,
                longitude=-82.4451,  # Tampa area
                affected_areas=["Tampa Bay", "Pinellas County", "Hillsborough County"],
                wind_speed_kmh=177,
                category=2,
                protective_actions=[
                    "Evacuate if in designated evacuation zone",
                    "Board up windows",
                    "Prepare emergency supplies"
                ],
                source_name=self.SOURCE_NAME
            ),
            EnvironmentalAlert(
                id="noaa_sample_2",
                title="Excessive Heat Warning - Phoenix Area",
                description="Dangerous heat with temperatures reaching 115°F expected.",
                hazard_type=HazardType.EXTREME_HEAT,
                severity=HazardSeverity.SEVERE,
                status=AlertStatus.WARNING,
                latitude=33.4484,
                longitude=-112.0740,
                affected_areas=["Phoenix", "Scottsdale", "Mesa"],
                protective_actions=[
                    "Stay in air-conditioned spaces",
                    "Drink plenty of water",
                    "Avoid outdoor activity 10am-6pm"
                ],
                source_name=self.SOURCE_NAME
            )
        ]
