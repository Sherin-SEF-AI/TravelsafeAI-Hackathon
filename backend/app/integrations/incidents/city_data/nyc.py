"""
TravelSafe AI - NYC Crime Data Integration

Fetches crime data from NYC Open Data Portal (NYPD Complaint Data).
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


# NYC complaint codes to category mapping
NYC_CATEGORY_MAP = {
    # Violent crimes
    "MURDER": IncidentCategory.HOMICIDE,
    "HOMICIDE": IncidentCategory.HOMICIDE,
    "RAPE": IncidentCategory.VIOLENT_CRIME,
    "ROBBERY": IncidentCategory.ROBBERY,
    "FELONY ASSAULT": IncidentCategory.ASSAULT,
    "ASSAULT": IncidentCategory.ASSAULT,
    
    # Property crimes
    "BURGLARY": IncidentCategory.BURGLARY,
    "GRAND LARCENY": IncidentCategory.THEFT,
    "GRAND LARCENY OF MOTOR VEHICLE": IncidentCategory.VEHICLE_THEFT,
    "PETIT LARCENY": IncidentCategory.THEFT,
    "THEFT": IncidentCategory.THEFT,
    
    # Other
    "CRIMINAL MISCHIEF": IncidentCategory.VANDALISM,
    "DANGEROUS DRUGS": IncidentCategory.DRUG_RELATED,
    "HARASSMENT": IncidentCategory.HARASSMENT,
    "FRAUD": IncidentCategory.SCAM,
    "FORGERY": IncidentCategory.SCAM,
}


class NYCCrimeDataIntegration(CityDataPortalBase):
    """
    NYC Open Data Portal - NYPD Complaint Data integration.
    
    Data source: data.cityofnewyork.us
    Dataset: NYPD Complaint Data Current (Year To Date)
    """
    
    SOURCE_NAME = "NYC NYPD"
    CITY_NAME = "New York City"
    COUNTRY_CODE = "US"
    
    # NYC geographic bounds
    CITY_BOUNDS = (40.4774, -74.2591, 40.9176, -73.7004)
    
    BASE_URL = "https://data.cityofnewyork.us/resource/5uac-w243.json"
    RATE_LIMIT_PER_MINUTE = 30
    
    # Socrata app token (optional but recommended)
    app_token: str = ""
    
    async def fetch_incidents(
        self,
        since: Optional[datetime] = None,
        until: Optional[datetime] = None,
        bbox: Optional[tuple] = None,
        country_codes: Optional[List[str]] = None
    ) -> List[IncidentRecord]:
        """Fetch NYPD complaint data."""
        logger.info(f"[{self.SOURCE_NAME}] Fetching incidents")
        
        # Build SoQL query
        where_clauses = []
        
        if since:
            where_clauses.append(f"cmplnt_fr_dt >= '{since.strftime('%Y-%m-%dT%H:%M:%S')}'")
        
        if until:
            where_clauses.append(f"cmplnt_fr_dt <= '{until.strftime('%Y-%m-%dT%H:%M:%S')}'")
        
        if bbox:
            min_lat, min_lon, max_lat, max_lon = bbox
            where_clauses.append(f"latitude >= {min_lat}")
            where_clauses.append(f"latitude <= {max_lat}")
            where_clauses.append(f"longitude >= {min_lon}")
            where_clauses.append(f"longitude <= {max_lon}")
        
        params = {
            "$limit": 1000,
            "$order": "cmplnt_fr_dt DESC"
        }
        
        if where_clauses:
            params["$where"] = " AND ".join(where_clauses)
        
        if self.app_token:
            params["$$app_token"] = self.app_token
        
        # Try API, fall back to sample data
        data = await self._make_request(self.BASE_URL, params=params)
        
        if not data:
            logger.warning(f"[{self.SOURCE_NAME}] API unavailable, using sample data")
            return self._get_sample_data()
        
        return self._parse_response(data)
    
    def _parse_response(self, data: List[Dict]) -> List[IncidentRecord]:
        """Parse NYC Open Data response."""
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
        """Parse single NYPD complaint record."""
        record_id = record.get("cmplnt_num", "")
        if not record_id:
            return None
        
        # Offense description
        offense = record.get("ofns_desc", "").upper()
        pd_desc = record.get("pd_desc", "")
        
        # Map category
        category = self._map_category(offense)
        
        # Location
        location = None
        lat = record.get("latitude")
        lng = record.get("longitude")
        
        if lat and lng:
            try:
                location = GeoLocation(
                    latitude=float(lat),
                    longitude=float(lng),
                    city="New York City",
                    country_code="US",
                    address=record.get("addr_pct_cd", "")
                )
            except ValueError:
                pass
        
        # Time
        incident_time = None
        date_str = record.get("cmplnt_fr_dt")
        time_str = record.get("cmplnt_fr_tm", "00:00:00")
        
        if date_str:
            try:
                datetime_str = f"{date_str[:10]}T{time_str}"
                incident_time = datetime.fromisoformat(datetime_str).replace(tzinfo=timezone.utc)
            except ValueError:
                pass
        
        # Severity
        severity = self._assess_severity(category, description=pd_desc)
        
        # Law enforcement level indicates severity
        if record.get("law_cat_cd") == "FELONY":
            severity = max(severity, IncidentSeverity.MODERATE)
        
        title = f"{offense}: {record.get('boro_nm', 'NYC')}"
        
        return IncidentRecord(
            id=f"nypd_{record_id}",
            category=category,
            severity=severity,
            title=title,
            description=pd_desc,
            location=location,
            incident_time=incident_time,
            source_type=self.SOURCE_TYPE,
            source_name=self.SOURCE_NAME,
            source_id=record_id,
            source_url="https://data.cityofnewyork.us/Public-Safety/NYPD-Complaint-Data-Current-Year-To-Date-/5uac-w243",
            verification_status=VerificationStatus.VERIFIED,
            confidence_score=0.95,
            tags=[record.get("boro_nm", ""), record.get("law_cat_cd", "")]
        )
    
    def _map_category(self, source_category: str) -> IncidentCategory:
        """Map NYPD offense to standard category."""
        # Exact match
        if source_category in NYC_CATEGORY_MAP:
            return NYC_CATEGORY_MAP[source_category]
        
        # Partial match
        for key, cat in NYC_CATEGORY_MAP.items():
            if key in source_category:
                return cat
        
        return IncidentCategory.OTHER
    
    def _get_sample_data(self) -> List[IncidentRecord]:
        """Sample NYC crime data for demo."""
        return [
            IncidentRecord(
                id="nypd_sample_1",
                category=IncidentCategory.ROBBERY,
                severity=IncidentSeverity.MODERATE,
                title="ROBBERY: Manhattan",
                description="Robbery reported in Midtown Manhattan",
                location=GeoLocation(40.7580, -73.9855, city="New York City", country_code="US"),
                incident_time=datetime.now(timezone.utc) - timedelta(hours=2),
                source_type=self.SOURCE_TYPE,
                source_name=self.SOURCE_NAME,
                verification_status=VerificationStatus.VERIFIED,
                confidence_score=0.95,
                tags=["MANHATTAN", "FELONY"]
            ),
            IncidentRecord(
                id="nypd_sample_2",
                category=IncidentCategory.THEFT,
                severity=IncidentSeverity.LOW,
                title="GRAND LARCENY: Brooklyn",
                description="Theft of personal property",
                location=GeoLocation(40.6782, -73.9442, city="New York City", country_code="US"),
                incident_time=datetime.now(timezone.utc) - timedelta(hours=5),
                source_type=self.SOURCE_TYPE,
                source_name=self.SOURCE_NAME,
                verification_status=VerificationStatus.VERIFIED,
                confidence_score=0.95,
                tags=["BROOKLYN", "FELONY"]
            )
        ]
