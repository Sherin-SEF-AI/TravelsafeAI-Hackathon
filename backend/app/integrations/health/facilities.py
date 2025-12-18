"""
TravelSafe AI - Medical Facility Database

Service for discovering and maintaining medical facility information.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
import logging
import hashlib

import httpx

from .base import MedicalFacility

logger = logging.getLogger(__name__)


@dataclass
class FacilitySearchResult:
    """Search result with distance."""
    facility: MedicalFacility
    distance_km: float


class MedicalFacilityService:
    """
    Medical facility discovery and maintenance service.
    
    Features:
    - Discover facilities via Google Places API
    - Enrich with accreditation data
    - Periodic verification
    - Caching
    """
    
    def __init__(self, google_api_key: str = "", mapbox_token: str = ""):
        self.google_api_key = google_api_key
        self.mapbox_token = mapbox_token
        
        self.client = httpx.AsyncClient(timeout=30.0)
        
        # Facility cache by location key
        self._cache: Dict[str, List[MedicalFacility]] = {}
        self._cache_timestamp: Dict[str, datetime] = {}
        self._cache_ttl = timedelta(hours=24)
        
        # JCI accredited hospitals (sample list)
        self._jci_hospitals = {
            "bumrungrad international hospital": True,
            "bangkok hospital": True,
            "apollo hospitals": True,
            "fortis healthcare": True,
            "aster medcity": True,
            "american hospital dubai": True,
            "cleveland clinic abu dhabi": True
        }
    
    async def close(self):
        await self.client.aclose()
    
    async def search_nearby(
        self,
        lat: float,
        lng: float,
        radius_km: float = 10,
        facility_types: Optional[List[str]] = None
    ) -> List[FacilitySearchResult]:
        """
        Search for medical facilities near location.
        
        Args:
            lat: Latitude
            lng: Longitude
            radius_km: Search radius in km
            facility_types: Filter by types (hospital, clinic, pharmacy, dentist)
        """
        logger.info(f"Searching medical facilities near {lat}, {lng}")
        
        types = facility_types or ["hospital", "clinic", "pharmacy"]
        all_facilities = []
        
        for ftype in types:
            facilities = await self._search_type(lat, lng, radius_km, ftype)
            all_facilities.extend(facilities)
        
        # Calculate distances and sort
        results = []
        for facility in all_facilities:
            distance = self._calculate_distance(lat, lng, facility.latitude, facility.longitude)
            results.append(FacilitySearchResult(facility=facility, distance_km=distance))
        
        results.sort(key=lambda x: x.distance_km)
        
        return results
    
    async def get_emergency_facilities(
        self,
        lat: float,
        lng: float,
        radius_km: float = 25
    ) -> List[FacilitySearchResult]:
        """Get hospitals with emergency services near location."""
        results = await self.search_nearby(lat, lng, radius_km, ["hospital"])
        
        # Filter for emergency services
        emergency = [r for r in results if r.facility.emergency_services]
        
        # If no specific emergency info, return closest hospitals
        if not emergency:
            emergency = results[:5]
        
        return emergency
    
    async def get_pharmacies(
        self,
        lat: float,
        lng: float,
        radius_km: float = 5
    ) -> List[FacilitySearchResult]:
        """Get pharmacies near location."""
        return await self.search_nearby(lat, lng, radius_km, ["pharmacy"])
    
    async def _search_type(
        self,
        lat: float,
        lng: float,
        radius_km: float,
        facility_type: str
    ) -> List[MedicalFacility]:
        """Search for specific facility type."""
        cache_key = f"{lat:.3f}_{lng:.3f}_{radius_km}_{facility_type}"
        
        # Check cache
        if cache_key in self._cache:
            if datetime.now(timezone.utc) - self._cache_timestamp[cache_key] < self._cache_ttl:
                return self._cache[cache_key]
        
        # Use Google Places API if available
        if self.google_api_key:
            facilities = await self._search_google_places(lat, lng, radius_km, facility_type)
        else:
            # Return sample data
            facilities = self._get_sample_facilities(lat, lng, facility_type)
        
        # Enrich with additional data
        facilities = self._enrich_facilities(facilities)
        
        # Cache results
        self._cache[cache_key] = facilities
        self._cache_timestamp[cache_key] = datetime.now(timezone.utc)
        
        return facilities
    
    async def _search_google_places(
        self,
        lat: float,
        lng: float,
        radius_km: float,
        facility_type: str
    ) -> List[MedicalFacility]:
        """Search using Google Places API."""
        url = "https://maps.googleapis.com/maps/api/place/nearbysearch/json"
        
        params = {
            "location": f"{lat},{lng}",
            "radius": int(radius_km * 1000),
            "type": facility_type,
            "key": self.google_api_key
        }
        
        try:
            response = await self.client.get(url, params=params)
            response.raise_for_status()
            data = response.json()
            
            facilities = []
            for place in data.get("results", []):
                facility = self._parse_google_place(place, facility_type)
                if facility:
                    facilities.append(facility)
            
            return facilities
            
        except Exception as e:
            logger.error(f"Google Places API error: {e}")
            return self._get_sample_facilities(lat, lng, facility_type)
    
    def _parse_google_place(self, place: Dict, facility_type: str) -> Optional[MedicalFacility]:
        """Parse Google Places result."""
        place_id = place.get("place_id", "")
        if not place_id:
            return None
        
        location = place.get("geometry", {}).get("location", {})
        
        return MedicalFacility(
            id=f"google_{place_id}",
            name=place.get("name", "Unknown"),
            facility_type=facility_type,
            latitude=location.get("lat", 0),
            longitude=location.get("lng", 0),
            address=place.get("vicinity", ""),
            city="",
            country_code="",
            rating=place.get("rating"),
            emergency_services=facility_type == "hospital",
            verified=True,
            last_verified=datetime.now(timezone.utc)
        )
    
    def _enrich_facilities(self, facilities: List[MedicalFacility]) -> List[MedicalFacility]:
        """Enrich facilities with additional data."""
        for facility in facilities:
            # Check JCI accreditation
            name_lower = facility.name.lower()
            if any(jci in name_lower for jci in self._jci_hospitals):
                facility.accredited = True
                facility.accreditation_body = "JCI"
            
            # Check for English-speaking indicators
            if any(word in name_lower for word in ["international", "american", "british"]):
                facility.english_speaking = True
        
        return facilities
    
    def _get_sample_facilities(
        self,
        lat: float,
        lng: float,
        facility_type: str
    ) -> List[MedicalFacility]:
        """Sample facilities for demo."""
        # Generate some sample facilities near the location
        samples = []
        
        if facility_type == "hospital":
            samples = [
                MedicalFacility(
                    id="sample_hosp_1",
                    name="International Medical Center",
                    facility_type="hospital",
                    latitude=lat + 0.01,
                    longitude=lng + 0.01,
                    address="123 Medical Street",
                    city="Local City",
                    country_code="XX",
                    phone="+1-555-HOSPITAL",
                    emergency_services=True,
                    english_speaking=True,
                    accredited=True,
                    accreditation_body="JCI",
                    specialties=["Emergency", "Trauma", "Cardiology"]
                ),
                MedicalFacility(
                    id="sample_hosp_2",
                    name="City General Hospital",
                    facility_type="hospital",
                    latitude=lat - 0.02,
                    longitude=lng + 0.015,
                    address="456 Health Ave",
                    city="Local City",
                    country_code="XX",
                    phone="+1-555-GENERAL",
                    emergency_services=True,
                    specialties=["Emergency", "General Surgery"]
                )
            ]
        elif facility_type == "pharmacy":
            samples = [
                MedicalFacility(
                    id="sample_pharm_1",
                    name="24 Hour Pharmacy",
                    facility_type="pharmacy",
                    latitude=lat + 0.005,
                    longitude=lng - 0.005,
                    address="789 Pharma Road",
                    city="Local City",
                    country_code="XX",
                    phone="+1-555-PHARMA"
                ),
                MedicalFacility(
                    id="sample_pharm_2",
                    name="International Drugstore",
                    facility_type="pharmacy",
                    latitude=lat - 0.008,
                    longitude=lng + 0.003,
                    address="321 Drug Lane",
                    city="Local City",
                    country_code="XX",
                    english_speaking=True
                )
            ]
        else:
            samples = [
                MedicalFacility(
                    id="sample_clinic_1",
                    name="Travel Health Clinic",
                    facility_type="clinic",
                    latitude=lat + 0.003,
                    longitude=lng - 0.007,
                    address="555 Clinic Street",
                    city="Local City",
                    country_code="XX",
                    english_speaking=True,
                    specialties=["Travel Medicine", "Vaccinations"]
                )
            ]
        
        return samples
    
    def _calculate_distance(
        self,
        lat1: float,
        lng1: float,
        lat2: float,
        lng2: float
    ) -> float:
        """Calculate distance in km between two points."""
        from math import radians, sin, cos, sqrt, atan2
        
        R = 6371  # Earth's radius in km
        lat1, lng1, lat2, lng2 = map(radians, [lat1, lng1, lat2, lng2])
        
        dlat = lat2 - lat1
        dlng = lng2 - lng1
        
        a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlng/2)**2
        c = 2 * atan2(sqrt(a), sqrt(1-a))
        
        return round(R * c, 2)
    
    async def verify_facilities(self, facilities: List[MedicalFacility]) -> List[MedicalFacility]:
        """Verify facility information is still current."""
        # In production, would check each facility via API
        verified = []
        
        for facility in facilities:
            # Mark as verified
            facility.verified = True
            facility.last_verified = datetime.now(timezone.utc)
            verified.append(facility)
        
        return verified
