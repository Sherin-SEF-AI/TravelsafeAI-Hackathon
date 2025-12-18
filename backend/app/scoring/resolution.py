"""
TravelSafe AI - Geographic Resolution System

Provides safety scores at multiple geographic levels.
"""

from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, timezone
import logging
import asyncio

from .base import (
    AggregatedScore, CategoryScore, GeoLocation, TimeContext, 
    UserProfile, RiskCategory, ConfidenceLevel
)
from .aggregator import ScoreAggregationService
from .temporal import TemporalAdjustmentService
from .personalization import PersonalRiskAdjustmentService

logger = logging.getLogger(__name__)


class GeographicResolutionSystem:
    """
    Provides safety scores at multiple geographic levels.
    
    Resolutions:
    - country: Aggregated country-wide score
    - city: City-level score
    - neighborhood: Neighborhood or grid cell score
    - point: Specific coordinate score
    
    Automatically selects optimal resolution based on data confidence.
    """
    
    def __init__(self):
        self.aggregator = ScoreAggregationService()
        self.temporal = TemporalAdjustmentService()
        self.personalization = PersonalRiskAdjustmentService()
        
        # Grid cell size for neighborhood fallback (in degrees)
        self.grid_cell_size = 0.01  # ~1.1 km
    
    async def get_score(
        self,
        location: GeoLocation,
        resolution: str = "auto",
        time_context: Optional[TimeContext] = None,
        user_profile: Optional[UserProfile] = None
    ) -> AggregatedScore:
        """
        Get safety score at specified resolution.
        
        Args:
            location: Target location
            resolution: "auto", "country", "city", "neighborhood", "point"
            time_context: Optional time context
            user_profile: Optional user profile for personalization
            
        Returns:
            Aggregated score at appropriate resolution
        """
        if resolution == "auto":
            resolution = await self._select_optimal_resolution(location)
        
        # Calculate base score
        if resolution == "country":
            score = await self._country_score(location, time_context)
        elif resolution == "city":
            score = await self._city_score(location, time_context)
        elif resolution == "neighborhood":
            score = await self._neighborhood_score(location, time_context)
        else:  # point
            score = await self._point_score(location, time_context)
        
        # Apply temporal adjustments
        if time_context:
            score = self.temporal.apply_adjustments(score, time_context)
        
        # Apply personal adjustments
        if user_profile:
            score = self.personalization.apply_adjustments(score, user_profile)
        
        return score
    
    async def get_country_score(
        self,
        country_code: str,
        time_context: Optional[TimeContext] = None
    ) -> AggregatedScore:
        """Get country-level safety score."""
        # Use capital city as reference point
        coords = self._get_country_capital(country_code)
        
        location = GeoLocation(
            latitude=coords[0],
            longitude=coords[1],
            country_code=country_code
        )
        
        return await self._country_score(location, time_context)
    
    async def get_city_score(
        self,
        city: str,
        country_code: str,
        time_context: Optional[TimeContext] = None
    ) -> AggregatedScore:
        """Get city-level safety score."""
        coords = self._get_city_coords(city, country_code)
        
        location = GeoLocation(
            latitude=coords[0],
            longitude=coords[1],
            country_code=country_code,
            city=city
        )
        
        return await self._city_score(location, time_context)
    
    async def get_neighborhood_score(
        self,
        location: GeoLocation,
        neighborhood: Optional[str] = None,
        time_context: Optional[TimeContext] = None
    ) -> AggregatedScore:
        """Get neighborhood-level safety score."""
        if neighborhood:
            location.neighborhood = neighborhood
        
        return await self._neighborhood_score(location, time_context)
    
    async def get_point_score(
        self,
        lat: float,
        lng: float,
        country_code: Optional[str] = None,
        time_context: Optional[TimeContext] = None,
        user_profile: Optional[UserProfile] = None
    ) -> AggregatedScore:
        """Get point-level safety score for specific coordinates."""
        location = GeoLocation(
            latitude=lat,
            longitude=lng,
            country_code=country_code
        )
        
        return await self.get_score(
            location, 
            resolution="point",
            time_context=time_context,
            user_profile=user_profile
        )
    
    async def get_heat_map_data(
        self,
        bbox: Tuple[float, float, float, float],
        grid_size: float = 0.01
    ) -> List[Dict[str, Any]]:
        """
        Generate heat map data for a bounding box.
        
        Args:
            bbox: (min_lat, min_lng, max_lat, max_lng)
            grid_size: Grid cell size in degrees
            
        Returns:
            List of grid cells with scores
        """
        min_lat, min_lng, max_lat, max_lng = bbox
        
        cells = []
        lat = min_lat
        
        while lat < max_lat:
            lng = min_lng
            while lng < max_lng:
                location = GeoLocation(latitude=lat, longitude=lng)
                
                try:
                    score = await self.aggregator.calculate_aggregated_score(
                        location, resolution="neighborhood"
                    )
                    
                    cells.append({
                        "lat": lat,
                        "lng": lng,
                        "score": score.overall_score,
                        "level": score.to_dict()["safety_level"]
                    })
                except Exception as e:
                    logger.error(f"Error scoring cell {lat},{lng}: {e}")
                
                lng += grid_size
            lat += grid_size
        
        return cells
    
    async def _select_optimal_resolution(self, location: GeoLocation) -> str:
        """Select optimal resolution based on data confidence."""
        # Try point-level first
        point_score = await self.aggregator.calculate_aggregated_score(
            location, resolution="point"
        )
        
        if point_score.overall_confidence in [ConfidenceLevel.HIGH, ConfidenceLevel.MEDIUM]:
            return "point"
        
        # Fall back to neighborhood
        if location.neighborhood:
            return "neighborhood"
        
        # Fall back to city
        if location.city:
            return "city"
        
        # Fall back to country
        return "country"
    
    async def _country_score(
        self,
        location: GeoLocation,
        time_context: Optional[TimeContext]
    ) -> AggregatedScore:
        """Calculate country-level score."""
        # Use larger radius for country aggregation
        score = await self.aggregator.calculate_aggregated_score(
            location, time_context, resolution="country"
        )
        score.resolution = "country"
        return score
    
    async def _city_score(
        self,
        location: GeoLocation,
        time_context: Optional[TimeContext]
    ) -> AggregatedScore:
        """Calculate city-level score."""
        score = await self.aggregator.calculate_aggregated_score(
            location, time_context, resolution="city"
        )
        score.resolution = "city"
        return score
    
    async def _neighborhood_score(
        self,
        location: GeoLocation,
        time_context: Optional[TimeContext]
    ) -> AggregatedScore:
        """Calculate neighborhood-level score."""
        # If no neighborhood name, generate grid cell ID
        if not location.neighborhood:
            location.neighborhood = self._generate_grid_id(
                location.latitude, location.longitude
            )
        
        score = await self.aggregator.calculate_aggregated_score(
            location, time_context, resolution="neighborhood"
        )
        score.resolution = "neighborhood"
        return score
    
    async def _point_score(
        self,
        location: GeoLocation,
        time_context: Optional[TimeContext]
    ) -> AggregatedScore:
        """Calculate point-level score."""
        score = await self.aggregator.calculate_aggregated_score(
            location, time_context, resolution="point"
        )
        score.resolution = "point"
        return score
    
    def _generate_grid_id(self, lat: float, lng: float) -> str:
        """Generate grid cell ID for a coordinate."""
        grid_lat = int(lat / self.grid_cell_size)
        grid_lng = int(lng / self.grid_cell_size)
        return f"grid_{grid_lat}_{grid_lng}"
    
    def _get_country_capital(self, country_code: str) -> Tuple[float, float]:
        """Get capital city coordinates."""
        capitals = {
            "US": (38.9072, -77.0369),  # Washington DC
            "GB": (51.5074, -0.1278),   # London
            "FR": (48.8566, 2.3522),    # Paris
            "DE": (52.5200, 13.4050),   # Berlin
            "JP": (35.6762, 139.6503),  # Tokyo
            "AU": (-35.2809, 149.1300), # Canberra
            "IN": (28.6139, 77.2090),   # New Delhi
            "BR": (-15.7975, -47.8919), # Brasilia
            "MX": (19.4326, -99.1332),  # Mexico City
        }
        return capitals.get(country_code.upper(), (0.0, 0.0))
    
    def _get_city_coords(self, city: str, country_code: str) -> Tuple[float, float]:
        """Get city coordinates."""
        cities = {
            "new york": (40.7128, -74.0060),
            "los angeles": (34.0522, -118.2437),
            "london": (51.5074, -0.1278),
            "paris": (48.8566, 2.3522),
            "tokyo": (35.6762, 139.6503),
            "sydney": (-33.8688, 151.2093),
            "rome": (41.9028, 12.4964),
            "barcelona": (41.3851, 2.1734),
            "bangkok": (13.7563, 100.5018),
        }
        return cities.get(city.lower(), (0.0, 0.0))
