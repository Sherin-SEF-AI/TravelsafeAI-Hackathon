"""
TravelSafe AI - Geographic Alert Targeting

Efficient spatial queries for alert targeting.
"""

from typing import Optional, List, Dict, Any, Set, Tuple
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
import logging
import math

from ..models.schema import Alert, GeoArea, UserAlertInstance, DeliveryChannel

logger = logging.getLogger(__name__)


@dataclass
class UserLocationInterest:
    """User's location interest for targeting."""
    user_id: str
    location_type: str  # current, trip, saved_place, home
    latitude: float
    longitude: float
    
    # Timing relevance
    valid_from: Optional[datetime] = None
    valid_until: Optional[datetime] = None
    
    # Interest decay
    priority: float = 1.0  # 1.0 = high, 0.0 = low
    
    # Country/region
    country_code: Optional[str] = None
    city: Optional[str] = None


class GeographicTargetingService:
    """
    Efficient geographic targeting for alert delivery.
    
    Features:
    - Spatial intersection queries
    - Location interest decay
    - Cached user interests
    - Country-level targeting
    """
    
    def __init__(self):
        # User location interests cache
        # user_id -> List[UserLocationInterest]
        self._user_interests: Dict[str, List[UserLocationInterest]] = {}
        
        # Spatial index (simple grid-based for in-memory)
        # grid_key -> Set[user_id]
        self._spatial_index: Dict[str, Set[str]] = {}
        self._grid_size = 1.0  # degrees (~111km at equator)
        
        # Country index
        # country_code -> Set[user_id]
        self._country_index: Dict[str, Set[str]] = {}
    
    def update_user_location(
        self,
        user_id: str,
        location_type: str,
        latitude: float,
        longitude: float,
        country_code: str = None,
        valid_from: datetime = None,
        valid_until: datetime = None
    ):
        """Update user's location interest."""
        
        interest = UserLocationInterest(
            user_id=user_id,
            location_type=location_type,
            latitude=latitude,
            longitude=longitude,
            country_code=country_code,
            valid_from=valid_from,
            valid_until=valid_until
        )
        
        # Calculate priority based on time
        if location_type == "current":
            interest.priority = 1.0
        elif valid_from and valid_until:
            # Decay based on how far in future
            now = datetime.now(timezone.utc)
            if valid_from > now:
                days_away = (valid_from - now).days
                interest.priority = max(0.3, 1.0 - (days_away * 0.1))
        
        # Add to user interests
        if user_id not in self._user_interests:
            self._user_interests[user_id] = []
        
        # Remove old interests of same type
        self._user_interests[user_id] = [
            i for i in self._user_interests[user_id]
            if i.location_type != location_type
        ]
        
        self._user_interests[user_id].append(interest)
        
        # Update spatial index
        grid_key = self._get_grid_key(latitude, longitude)
        if grid_key not in self._spatial_index:
            self._spatial_index[grid_key] = set()
        self._spatial_index[grid_key].add(user_id)
        
        # Update country index
        if country_code:
            if country_code not in self._country_index:
                self._country_index[country_code] = set()
            self._country_index[country_code].add(user_id)
    
    async def find_affected_users(
        self,
        alert: Alert
    ) -> List[Tuple[str, UserLocationInterest]]:
        """
        Find users affected by an alert.
        
        Returns list of (user_id, matching_interest) tuples.
        """
        affected = []
        area = alert.affected_area
        
        if not area:
            return affected
        
        # Country-wide alerts (advisory changes)
        if area.radius_km == 0 and area.country_code:
            users = self._country_index.get(area.country_code, set())
            
            for user_id in users:
                interests = self._user_interests.get(user_id, [])
                for interest in interests:
                    if interest.country_code == area.country_code:
                        affected.append((user_id, interest))
            
            return affected
        
        # Geographic radius queries
        grid_cells = self._get_affected_grid_cells(
            area.center_lat,
            area.center_lng,
            area.radius_km
        )
        
        candidate_users = set()
        for cell in grid_cells:
            candidate_users.update(self._spatial_index.get(cell, set()))
        
        # Check actual distance for each candidate
        for user_id in candidate_users:
            interests = self._user_interests.get(user_id, [])
            
            for interest in interests:
                # Check if interest is currently valid
                if not self._is_interest_valid(interest):
                    continue
                
                # Calculate distance
                distance = self._haversine_distance(
                    interest.latitude, interest.longitude,
                    area.center_lat, area.center_lng
                )
                
                if distance <= area.radius_km:
                    affected.append((user_id, interest))
        
        return affected
    
    def calculate_proximity(
        self,
        user_lat: float,
        user_lng: float,
        alert: Alert
    ) -> float:
        """Calculate distance from user to alert center."""
        if not alert.affected_area:
            return float('inf')
        
        return self._haversine_distance(
            user_lat, user_lng,
            alert.affected_area.center_lat,
            alert.affected_area.center_lng
        )
    
    def _get_grid_key(self, lat: float, lng: float) -> str:
        """Get grid cell key for coordinates."""
        grid_lat = int(lat / self._grid_size)
        grid_lng = int(lng / self._grid_size)
        return f"{grid_lat}_{grid_lng}"
    
    def _get_affected_grid_cells(
        self,
        center_lat: float,
        center_lng: float,
        radius_km: float
    ) -> List[str]:
        """Get all grid cells that might be affected."""
        cells = []
        
        # Convert radius to degrees (approximate)
        lat_delta = radius_km / 111.0
        lng_delta = radius_km / (111.0 * math.cos(math.radians(center_lat)))
        
        min_lat = int((center_lat - lat_delta) / self._grid_size)
        max_lat = int((center_lat + lat_delta) / self._grid_size) + 1
        min_lng = int((center_lng - lng_delta) / self._grid_size)
        max_lng = int((center_lng + lng_delta) / self._grid_size) + 1
        
        for glat in range(min_lat, max_lat + 1):
            for glng in range(min_lng, max_lng + 1):
                cells.append(f"{glat}_{glng}")
        
        return cells
    
    def _is_interest_valid(self, interest: UserLocationInterest) -> bool:
        """Check if interest is currently valid."""
        now = datetime.now(timezone.utc)
        
        if interest.valid_from and now < interest.valid_from:
            # Future trip - still valid for alerting
            days_ahead = (interest.valid_from - now).days
            return days_ahead <= 30  # Alert up to 30 days before
        
        if interest.valid_until and now > interest.valid_until:
            return False
        
        return True
    
    def _haversine_distance(
        self,
        lat1: float,
        lng1: float,
        lat2: float,
        lng2: float
    ) -> float:
        """Calculate distance in km between two points."""
        R = 6371  # Earth radius in km
        
        lat1_rad = math.radians(lat1)
        lat2_rad = math.radians(lat2)
        delta_lat = math.radians(lat2 - lat1)
        delta_lng = math.radians(lng2 - lng1)
        
        a = (math.sin(delta_lat/2)**2 +
             math.cos(lat1_rad) * math.cos(lat2_rad) *
             math.sin(delta_lng/2)**2)
        
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
        
        return R * c
    
    def get_stats(self) -> Dict[str, Any]:
        """Get targeting service statistics."""
        return {
            "tracked_users": len(self._user_interests),
            "grid_cells": len(self._spatial_index),
            "countries_tracked": len(self._country_index)
        }
