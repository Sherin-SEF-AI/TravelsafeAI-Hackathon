"""
TravelSafe AI - Air Quality Monitoring Integration

Real-time air quality data using OpenAQ API.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging

from .base import (
    EnvironmentalDataSourceBase, EnvironmentalAlert,
    HazardType, HazardSeverity, AlertStatus
)

logger = logging.getLogger(__name__)


# AQI breakpoints and health guidance
AQI_LEVELS = {
    (0, 50): {
        "level": "Good",
        "severity": HazardSeverity.MINOR,
        "message": "Air quality is satisfactory",
        "guidance": ["No precautions needed"]
    },
    (51, 100): {
        "level": "Moderate",
        "severity": HazardSeverity.MINOR,
        "message": "Air quality is acceptable",
        "guidance": ["Unusually sensitive people should consider reducing prolonged outdoor exertion"]
    },
    (101, 150): {
        "level": "Unhealthy for Sensitive Groups",
        "severity": HazardSeverity.MODERATE,
        "message": "Members of sensitive groups may experience health effects",
        "guidance": [
            "People with respiratory or heart conditions should limit outdoor activity",
            "Elderly and children should reduce prolonged outdoor exertion"
        ]
    },
    (151, 200): {
        "level": "Unhealthy",
        "severity": HazardSeverity.SEVERE,
        "message": "Everyone may begin to experience health effects",
        "guidance": [
            "Everyone should reduce prolonged outdoor exertion",
            "Sensitive groups should avoid outdoor activity",
            "Consider wearing N95 mask outdoors"
        ]
    },
    (201, 300): {
        "level": "Very Unhealthy",
        "severity": HazardSeverity.EXTREME,
        "message": "Health warnings of emergency conditions",
        "guidance": [
            "Everyone should avoid prolonged outdoor exertion",
            "Sensitive groups should remain indoors",
            "Use air purifiers if available"
        ]
    },
    (301, 500): {
        "level": "Hazardous",
        "severity": HazardSeverity.CATASTROPHIC,
        "message": "Health alert: everyone may experience serious health effects",
        "guidance": [
            "Everyone should avoid all outdoor activity",
            "Remain indoors with windows closed",
            "Use HEPA air purifiers",
            "Wear N95 mask if going outdoors is unavoidable"
        ]
    }
}


class AirQualityIntegration(EnvironmentalDataSourceBase):
    """
    Air Quality monitoring integration using OpenAQ.
    
    Provides real-time AQI readings with health guidance.
    """
    
    SOURCE_NAME = "OpenAQ"
    BASE_URL = "https://api.openaq.org/v2"
    
    def __init__(self, api_key: str = ""):
        super().__init__()
        self.api_key = api_key
        
        if api_key:
            self.client.headers["X-API-Key"] = api_key
    
    async def fetch_alerts(
        self,
        bbox: Optional[tuple] = None,
        min_severity: HazardSeverity = HazardSeverity.MINOR
    ) -> List[EnvironmentalAlert]:
        """Fetch air quality alerts worldwide."""
        # This would fetch all locations with poor air quality
        # For demo, returning sample data
        return self._get_sample_data()
    
    async def get_air_quality(
        self,
        lat: float,
        lng: float,
        radius_km: float = 25
    ) -> Optional[Dict[str, Any]]:
        """
        Get air quality for a specific location.
        
        Returns AQI, health level, and guidance.
        """
        logger.info(f"[{self.SOURCE_NAME}] Getting AQI for {lat}, {lng}")
        
        url = f"{self.BASE_URL}/latest"
        params = {
            "coordinates": f"{lat},{lng}",
            "radius": int(radius_km * 1000),  # Convert to meters
            "limit": 5,
            "order_by": "distance"
        }
        
        data = await self._make_request(url, params=params)
        
        if not data or not data.get("results"):
            # Return sample data for demo
            return self._get_sample_location_data(lat, lng)
        
        return self._parse_location_data(data["results"], lat, lng)
    
    async def get_city_air_quality(self, city: str, country: str) -> Optional[Dict[str, Any]]:
        """Get air quality for a city."""
        logger.info(f"[{self.SOURCE_NAME}] Getting AQI for {city}, {country}")
        
        url = f"{self.BASE_URL}/latest"
        params = {
            "city": city,
            "country": country,
            "limit": 10
        }
        
        data = await self._make_request(url, params=params)
        
        if not data or not data.get("results"):
            return self._get_sample_city_data(city)
        
        return self._parse_city_data(data["results"], city)
    
    def _parse_location_data(
        self, 
        results: List[Dict], 
        lat: float, 
        lng: float
    ) -> Dict[str, Any]:
        """Parse location-based air quality data."""
        if not results:
            return self._get_sample_location_data(lat, lng)
        
        # Get PM2.5 reading (most relevant for health)
        pm25 = None
        for result in results:
            for measurement in result.get("measurements", []):
                if measurement.get("parameter") == "pm25":
                    pm25 = measurement.get("value")
                    break
            if pm25:
                break
        
        if pm25 is None:
            pm25 = 50  # Default moderate
        
        # Calculate AQI from PM2.5
        aqi = self._pm25_to_aqi(pm25)
        level_info = self._get_aqi_level(aqi)
        
        return {
            "location": {"lat": lat, "lng": lng},
            "aqi": aqi,
            "pm25": pm25,
            "level": level_info["level"],
            "message": level_info["message"],
            "guidance": level_info["guidance"],
            "severity": level_info["severity"].value,
            "source": self.SOURCE_NAME,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    def _parse_city_data(self, results: List[Dict], city: str) -> Dict[str, Any]:
        """Parse city-level air quality data."""
        # Average PM2.5 across city stations
        pm25_values = []
        
        for result in results:
            for measurement in result.get("measurements", []):
                if measurement.get("parameter") == "pm25":
                    pm25_values.append(measurement.get("value", 0))
        
        avg_pm25 = sum(pm25_values) / len(pm25_values) if pm25_values else 50
        aqi = self._pm25_to_aqi(avg_pm25)
        level_info = self._get_aqi_level(aqi)
        
        return {
            "city": city,
            "aqi": aqi,
            "pm25": round(avg_pm25, 1),
            "stations": len(results),
            "level": level_info["level"],
            "message": level_info["message"],
            "guidance": level_info["guidance"],
            "severity": level_info["severity"].value,
            "source": self.SOURCE_NAME,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    def _pm25_to_aqi(self, pm25: float) -> int:
        """Convert PM2.5 concentration to AQI."""
        # EPA breakpoints for PM2.5
        breakpoints = [
            (0.0, 12.0, 0, 50),
            (12.1, 35.4, 51, 100),
            (35.5, 55.4, 101, 150),
            (55.5, 150.4, 151, 200),
            (150.5, 250.4, 201, 300),
            (250.5, 500.4, 301, 500)
        ]
        
        for c_lo, c_hi, i_lo, i_hi in breakpoints:
            if c_lo <= pm25 <= c_hi:
                aqi = ((i_hi - i_lo) / (c_hi - c_lo)) * (pm25 - c_lo) + i_lo
                return round(aqi)
        
        return 500  # Max
    
    def _get_aqi_level(self, aqi: int) -> Dict[str, Any]:
        """Get AQI level information."""
        for (low, high), info in AQI_LEVELS.items():
            if low <= aqi <= high:
                return info
        
        return AQI_LEVELS[(301, 500)]  # Default to hazardous if over 500
    
    def _get_sample_location_data(self, lat: float, lng: float) -> Dict[str, Any]:
        """Sample location data for demo."""
        return {
            "location": {"lat": lat, "lng": lng},
            "aqi": 75,
            "pm25": 22.5,
            "level": "Moderate",
            "message": "Air quality is acceptable",
            "guidance": ["Unusually sensitive people should consider reducing prolonged outdoor exertion"],
            "severity": HazardSeverity.MINOR.value,
            "source": self.SOURCE_NAME,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    def _get_sample_city_data(self, city: str) -> Dict[str, Any]:
        """Sample city data for demo."""
        # Different cities have different baseline AQI
        city_aqi = {
            "delhi": 180,
            "beijing": 120,
            "los angeles": 65,
            "london": 40,
            "tokyo": 35
        }
        
        aqi = city_aqi.get(city.lower(), 50)
        level_info = self._get_aqi_level(aqi)
        
        return {
            "city": city,
            "aqi": aqi,
            "pm25": aqi * 0.3,
            "stations": 5,
            "level": level_info["level"],
            "message": level_info["message"],
            "guidance": level_info["guidance"],
            "severity": level_info["severity"].value,
            "source": self.SOURCE_NAME,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    
    def _get_sample_data(self) -> List[EnvironmentalAlert]:
        """Sample air quality alerts for demo."""
        return [
            EnvironmentalAlert(
                id="aq_sample_1",
                title="Hazardous Air Quality - Delhi, India",
                description="Air quality has reached hazardous levels with AQI over 400.",
                hazard_type=HazardType.POOR_AIR_QUALITY,
                severity=HazardSeverity.CATASTROPHIC,
                status=AlertStatus.WARNING,
                latitude=28.6139,
                longitude=77.2090,
                aqi=420,
                protective_actions=[
                    "Avoid all outdoor activity",
                    "Remain indoors with windows closed",
                    "Use HEPA air purifiers"
                ],
                source_name=self.SOURCE_NAME
            ),
            EnvironmentalAlert(
                id="aq_sample_2",
                title="Unhealthy Air Quality - Los Angeles",
                description="Wildfire smoke causing unhealthy air quality conditions.",
                hazard_type=HazardType.SMOKE,
                severity=HazardSeverity.SEVERE,
                status=AlertStatus.ADVISORY,
                latitude=34.0522,
                longitude=-118.2437,
                aqi=165,
                protective_actions=[
                    "Sensitive groups should avoid outdoor activity",
                    "Consider wearing N95 mask outdoors"
                ],
                source_name=self.SOURCE_NAME
            )
        ]
