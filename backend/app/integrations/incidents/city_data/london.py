"""
TravelSafe AI - UK Police Crime Data Integration

Fetches street-level crime data from UK Police API.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging

from .base import CityDataPortalBase
from ..base import (
    IncidentRecord, IncidentCategory, IncidentSeverity,
    VerificationStatus, GeoLocation
)

logger = logging.getLogger(__name__)


# UK Police crime categories mapping
UK_CATEGORY_MAP = {
    "violent-crime": IncidentCategory.VIOLENT_CRIME,
    "robbery": IncidentCategory.ROBBERY,
    "burglary": IncidentCategory.BURGLARY,
    "theft-from-the-person": IncidentCategory.THEFT,
    "vehicle-crime": IncidentCategory.VEHICLE_THEFT,
    "bicycle-theft": IncidentCategory.THEFT,
    "shoplifting": IncidentCategory.THEFT,
    "other-theft": IncidentCategory.THEFT,
    "criminal-damage-arson": IncidentCategory.VANDALISM,
    "drugs": IncidentCategory.DRUG_RELATED,
    "public-order": IncidentCategory.CIVIL_UNREST,
    "anti-social-behaviour": IncidentCategory.OTHER,
    "possession-of-weapons": IncidentCategory.VIOLENT_CRIME,
    "other-crime": IncidentCategory.OTHER,
}


class LondonCrimeDataIntegration(CityDataPortalBase):
    """
    UK Police API - Street-level crime data for London.
    
    Data source: data.police.uk
    Provides monthly street-level crime data.
    """
    
    SOURCE_NAME = "UK Police"
    CITY_NAME = "London"
    COUNTRY_CODE = "GB"
    
    # London geographic bounds
    CITY_BOUNDS = (51.2867, -0.5103, 51.6918, 0.3340)
    
    BASE_URL = "https://data.police.uk/api"
    RATE_LIMIT_PER_MINUTE = 15  # UK Police API is rate limited
    
    async def fetch_incidents(
        self,
        since: Optional[datetime] = None,
        until: Optional[datetime] = None,
        bbox: Optional[tuple] = None,
        country_codes: Optional[List[str]] = None,
        lat: float = 51.5074,  # Default to central London
        lng: float = -0.1278
    ) -> List[IncidentRecord]:
        """
        Fetch UK Police crime data.
        
        Note: UK Police API works by point + radius, not date ranges.
        It returns data for most recent complete month.
        """
        logger.info(f"[{self.SOURCE_NAME}] Fetching incidents")
        
        # Get month for query (API uses YYYY-MM format)
        if since:
            date_str = since.strftime("%Y-%m")
        else:
            # Default to last month (current month may be incomplete)
            last_month = datetime.now() - timedelta(days=30)
            date_str = last_month.strftime("%Y-%m")
        
        # Crimes at location endpoint
        url = f"{self.BASE_URL}/crimes-street/all-crime"
        
        params = {
            "lat": lat,
            "lng": lng,
            "date": date_str
        }
        
        data = await self._make_request(url, params=params)
        
        if not data:
            logger.warning(f"[{self.SOURCE_NAME}] API unavailable, using sample data")
            return self._get_sample_data()
        
        return self._parse_response(data)
    
    async def fetch_area_crimes(
        self,
        poly: List[tuple]  # List of (lat, lng) points
    ) -> List[IncidentRecord]:
        """Fetch crimes within a polygon area."""
        if len(poly) < 3:
            return []
        
        # UK Police API takes poly as space-separated lat,lng pairs
        poly_str = ":".join([f"{p[0]},{p[1]}" for p in poly])
        
        url = f"{self.BASE_URL}/crimes-street/all-crime"
        params = {"poly": poly_str}
        
        data = await self._make_request(url, params=params)
        
        if not data:
            return []
        
        return self._parse_response(data)
    
    def _parse_response(self, data: List[Dict]) -> List[IncidentRecord]:
        """Parse UK Police API response."""
        incidents = []
        
        for record in data:
            try:
                incident = self._parse_record(record)
                if incident:
                    incidents.append(incident)
            except Exception as e:
                logger.error(f"[{self.SOURCE_NAME}] Parse error: {e}")
        
        return incidents
    
    def _parse_record(self, record: Dict) -> Optional[IncidentRecord]:
        """Parse single UK Police crime record."""
        crime_id = str(record.get("id", ""))
        if not crime_id:
            return None
        
        # Category
        category_str = record.get("category", "other-crime")
        category = self._map_category(category_str)
        
        # Location
        location = None
        loc_data = record.get("location", {})
        
        if loc_data:
            try:
                location = GeoLocation(
                    latitude=float(loc_data.get("latitude", 0)),
                    longitude=float(loc_data.get("longitude", 0)),
                    city="London",
                    country_code="GB",
                    address=loc_data.get("street", {}).get("name", "")
                )
            except ValueError:
                pass
        
        # Time (UK Police provides month only)
        incident_time = None
        month_str = record.get("month")
        if month_str:
            try:
                incident_time = datetime.strptime(month_str + "-15", "%Y-%m-%d").replace(tzinfo=timezone.utc)
            except ValueError:
                pass
        
        # Severity
        severity = self._assess_severity(category)
        
        # Title
        street_name = loc_data.get("street", {}).get("name", "Unknown location")
        title = f"{category_str.replace('-', ' ').title()}: {street_name}"
        
        return IncidentRecord(
            id=f"ukpolice_{crime_id}",
            category=category,
            severity=severity,
            title=title,
            description=f"Street-level crime: {category_str}",
            location=location,
            incident_time=incident_time,
            source_type=self.SOURCE_TYPE,
            source_name=self.SOURCE_NAME,
            source_id=crime_id,
            source_url=f"https://data.police.uk/",
            verification_status=VerificationStatus.VERIFIED,
            confidence_score=0.90,
            tags=[category_str, "london"]
        )
    
    def _map_category(self, source_category: str) -> IncidentCategory:
        """Map UK Police category to standard category."""
        return UK_CATEGORY_MAP.get(source_category, IncidentCategory.OTHER)
    
    def _get_sample_data(self) -> List[IncidentRecord]:
        """Sample London crime data for demo."""
        return [
            IncidentRecord(
                id="ukpolice_sample_1",
                category=IncidentCategory.ROBBERY,
                severity=IncidentSeverity.MODERATE,
                title="Robbery: Westminster",
                description="Street robbery near Westminster",
                location=GeoLocation(51.4975, -0.1357, city="London", country_code="GB"),
                incident_time=datetime.now(timezone.utc) - timedelta(days=5),
                source_type=self.SOURCE_TYPE,
                source_name=self.SOURCE_NAME,
                verification_status=VerificationStatus.VERIFIED,
                confidence_score=0.90,
                tags=["robbery", "london"]
            ),
            IncidentRecord(
                id="ukpolice_sample_2",
                category=IncidentCategory.THEFT,
                severity=IncidentSeverity.LOW,
                title="Theft From The Person: Camden",
                description="Pickpocketing incident",
                location=GeoLocation(51.5390, -0.1426, city="London", country_code="GB"),
                incident_time=datetime.now(timezone.utc) - timedelta(days=3),
                source_type=self.SOURCE_TYPE,
                source_name=self.SOURCE_NAME,
                verification_status=VerificationStatus.VERIFIED,
                confidence_score=0.90,
                tags=["theft-from-the-person", "london"]
            )
        ]
