"""
TravelSafe AI - ACLED Integration

Armed Conflict Location & Event Data Project integration
for conflict and political violence tracking.

https://acleddata.com/
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging

from .base import (
    IncidentDataSourceBase, IncidentRecord, IncidentCategory,
    IncidentSeverity, VerificationStatus, SourceType, GeoLocation, SyncState
)

logger = logging.getLogger(__name__)


# ACLED event type to category mapping
ACLED_CATEGORY_MAP = {
    # Battles
    "Battles": IncidentCategory.ARMED_CONFLICT,
    "Armed clash": IncidentCategory.ARMED_CONFLICT,
    "Government regains territory": IncidentCategory.ARMED_CONFLICT,
    "Non-state actor overtakes territory": IncidentCategory.ARMED_CONFLICT,
    
    # Explosions/Remote violence
    "Explosions/Remote violence": IncidentCategory.EXPLOSION,
    "Chemical weapon": IncidentCategory.EXPLOSION,
    "Air/drone strike": IncidentCategory.EXPLOSION,
    "Suicide bomb": IncidentCategory.TERRORISM,
    "Shelling/artillery/missile attack": IncidentCategory.EXPLOSION,
    "Remote explosive/landmine/IED": IncidentCategory.EXPLOSION,
    "Grenade": IncidentCategory.EXPLOSION,
    
    # Violence against civilians
    "Violence against civilians": IncidentCategory.VIOLENT_CRIME,
    "Sexual violence": IncidentCategory.VIOLENT_CRIME,
    "Attack": IncidentCategory.VIOLENT_CRIME,
    "Abduction/forced disappearance": IncidentCategory.VIOLENT_CRIME,
    
    # Protests
    "Protests": IncidentCategory.PROTEST,
    "Peaceful protest": IncidentCategory.PROTEST,
    "Protest with intervention": IncidentCategory.CIVIL_UNREST,
    "Excessive force against protesters": IncidentCategory.CIVIL_UNREST,
    
    # Riots
    "Riots": IncidentCategory.RIOT,
    "Violent demonstration": IncidentCategory.RIOT,
    "Mob violence": IncidentCategory.RIOT,
    
    # Strategic developments
    "Strategic developments": IncidentCategory.OTHER,
    "Agreement": IncidentCategory.OTHER,
    "Arrests": IncidentCategory.OTHER,
    "Change to group/activity": IncidentCategory.OTHER,
    "Disrupted weapons use": IncidentCategory.OTHER,
    "Headquarters or base established": IncidentCategory.OTHER,
    "Looting/property destruction": IncidentCategory.VANDALISM,
    "Non-violent transfer of territory": IncidentCategory.OTHER,
    "Other": IncidentCategory.OTHER,
}


class ACLEDIntegration(IncidentDataSourceBase):
    """
    ACLED - Armed Conflict Location & Event Data integration.
    
    Provides:
    - Conflict and political violence tracking
    - Precise geocoding with lat/lng
    - Fatality counts
    - Actor information
    
    Requires API key for access.
    """
    
    SOURCE_NAME = "ACLED"
    SOURCE_TYPE = SourceType.CONFLICT_DATA
    BASE_URL = "https://api.acleddata.com/acled/read"
    RATE_LIMIT_PER_MINUTE = 30
    
    def __init__(self, api_key: str = "", email: str = ""):
        super().__init__()
        self.api_key = api_key
        self.email = email
        
        # Countries to track (user travel destinations)
        self.tracked_countries: List[str] = []
    
    def set_tracked_countries(self, country_codes: List[str]):
        """Set countries to track for incident data."""
        self.tracked_countries = country_codes
    
    async def fetch_incidents(
        self,
        since: Optional[datetime] = None,
        until: Optional[datetime] = None,
        bbox: Optional[tuple] = None,
        country_codes: Optional[List[str]] = None
    ) -> List[IncidentRecord]:
        """
        Fetch ACLED conflict events.
        
        Args:
            since: Start date for events
            until: End date for events
            bbox: Bounding box (min_lat, min_lon, max_lat, max_lon)
            country_codes: ISO country codes to filter
        """
        logger.info(f"[{self.SOURCE_NAME}] Fetching incidents")
        
        # Build query parameters
        params = {
            "key": self.api_key,
            "email": self.email,
            "limit": 1000,
            "terms": "accept"
        }
        
        # Date filtering
        if since:
            params["event_date"] = since.strftime("%Y-%m-%d")
            params["event_date_where"] = ">="
        
        if until:
            # ACLED uses separate params for date ranges
            params["event_date_to"] = until.strftime("%Y-%m-%d")
        
        # Country filtering
        countries = country_codes or self.tracked_countries
        if countries:
            # Map codes to ACLED country names
            params["iso"] = "|".join(str(self._country_code_to_iso3(c)) for c in countries)
        
        # Make request (simulated if no API key)
        if not self.api_key:
            return self._get_sample_data()
        
        data = await self._make_request(self.BASE_URL, params=params)
        
        if not data:
            return []
        
        return self._parse_response(data)
    
    async def fetch_incremental(self) -> List[IncidentRecord]:
        """Fetch new events since last sync."""
        since = None
        
        if self._last_sync:
            since = self._last_sync.last_sync_time
        else:
            # Default to last 7 days
            since = datetime.now(timezone.utc) - timedelta(days=7)
        
        incidents = await self.fetch_incidents(since=since)
        
        # Update sync state
        self._last_sync = SyncState(
            source_name=self.SOURCE_NAME,
            last_sync_time=datetime.now(timezone.utc),
            records_synced=len(incidents)
        )
        
        return incidents
    
    def _parse_response(self, data: Dict) -> List[IncidentRecord]:
        """Parse ACLED API response."""
        incidents = []
        
        events = data.get("data", [])
        
        for event in events:
            try:
                incident = self._parse_event(event)
                if incident:
                    incidents.append(incident)
            except Exception as e:
                logger.error(f"[{self.SOURCE_NAME}] Parse error: {e}")
        
        logger.info(f"[{self.SOURCE_NAME}] Parsed {len(incidents)} incidents")
        return incidents
    
    def _parse_event(self, event: Dict) -> Optional[IncidentRecord]:
        """Parse single ACLED event."""
        event_id = str(event.get("event_id_cnty", event.get("data_id", "")))
        
        # Event type and sub-type
        event_type = event.get("event_type", "")
        sub_event_type = event.get("sub_event_type", "")
        
        # Map to category
        category = self._map_category(sub_event_type) or self._map_category(event_type)
        
        # Location
        lat = event.get("latitude")
        lng = event.get("longitude")
        
        location = None
        if lat and lng:
            try:
                location = GeoLocation(
                    latitude=float(lat),
                    longitude=float(lng),
                    city=event.get("admin1", event.get("location")),
                    country_code=event.get("iso3", "")[:2] if event.get("iso3") else None,
                    address=event.get("location")
                )
            except ValueError:
                pass
        
        # Time
        event_date = event.get("event_date")
        incident_time = None
        if event_date:
            try:
                incident_time = datetime.strptime(event_date, "%Y-%m-%d").replace(tzinfo=timezone.utc)
            except ValueError:
                pass
        
        # Fatalities
        fatalities = 0
        try:
            fatalities = int(event.get("fatalities", 0))
        except (ValueError, TypeError):
            pass
        
        # Actors
        actors = []
        if event.get("actor1"):
            actors.append(event["actor1"])
        if event.get("actor2"):
            actors.append(event["actor2"])
        
        # Assess severity
        severity = self._assess_severity(category, fatalities, event.get("notes", ""))
        
        # Title and description
        title = f"{event_type}: {event.get('location', 'Unknown location')}"
        description = event.get("notes", "")
        
        # ACLED is verified conflict data
        verification = VerificationStatus.VERIFIED
        
        return IncidentRecord(
            id=f"acled_{event_id}",
            category=category,
            severity=severity,
            title=title,
            description=description,
            location=location,
            incident_time=incident_time,
            reported_time=datetime.now(timezone.utc),
            source_type=self.SOURCE_TYPE,
            source_name=self.SOURCE_NAME,
            source_id=event_id,
            source_url=f"https://acleddata.com/data-export-tool/",
            verification_status=verification,
            confidence_score=0.95,
            fatalities=fatalities,
            actors=actors,
            raw_data=event,
            tags=[event_type, sub_event_type, event.get("country", "")]
        )
    
    def _map_category(self, source_category: str) -> IncidentCategory:
        """Map ACLED event type to standard category."""
        return ACLED_CATEGORY_MAP.get(source_category, IncidentCategory.OTHER)
    
    def _country_code_to_iso3(self, code: str) -> int:
        """Convert country code to ACLED ISO number."""
        # Simplified mapping - in production use full ISO mapping
        iso_map = {
            "AF": 4, "SY": 760, "IQ": 368, "YE": 887, "UA": 804,
            "RU": 643, "NG": 566, "ET": 231, "SD": 729, "SO": 706,
            "CD": 180, "MX": 484, "CO": 170, "BR": 76, "VE": 862
        }
        return iso_map.get(code.upper(), 0)
    
    def _get_sample_data(self) -> List[IncidentRecord]:
        """Return sample ACLED data for demo purposes."""
        sample_events = [
            {
                "event_id_cnty": "SYR12345",
                "event_type": "Battles",
                "sub_event_type": "Armed clash",
                "location": "Idlib",
                "admin1": "Idlib Governorate",
                "country": "Syria",
                "iso3": "SYR",
                "latitude": "35.9310",
                "longitude": "36.6318",
                "event_date": "2025-12-13",
                "fatalities": 5,
                "actor1": "Syrian Armed Forces",
                "actor2": "Rebel Groups",
                "notes": "Clashes between government forces and rebel groups in rural Idlib."
            },
            {
                "event_id_cnty": "UKR67890",
                "event_type": "Explosions/Remote violence",
                "sub_event_type": "Shelling/artillery/missile attack",
                "location": "Kharkiv",
                "admin1": "Kharkiv Oblast",
                "country": "Ukraine",
                "iso3": "UKR",
                "latitude": "49.9935",
                "longitude": "36.2304",
                "event_date": "2025-12-14",
                "fatalities": 2,
                "actor1": "Russia",
                "actor2": "Civilians (Ukraine)",
                "notes": "Missile strike on residential area causing civilian casualties."
            },
            {
                "event_id_cnty": "ETH11111",
                "event_type": "Violence against civilians",
                "sub_event_type": "Attack",
                "location": "Mekelle",
                "admin1": "Tigray",
                "country": "Ethiopia",
                "iso3": "ETH",
                "latitude": "13.4967",
                "longitude": "39.4753",
                "event_date": "2025-12-12",
                "fatalities": 0,
                "notes": "Armed group attacked civilian population."
            }
        ]
        
        return [self._parse_event(e) for e in sample_events if e]
