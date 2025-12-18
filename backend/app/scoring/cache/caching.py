"""
TravelSafe AI - Score Caching Infrastructure

Redis-based caching with tiered TTL and cache key structure.
"""

from typing import Optional, List, Dict, Any, Set
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass
import json
import hashlib
import logging
import asyncio

try:
    import redis.asyncio as redis
except ImportError:
    redis = None

from ..base import (
    AggregatedScore, GeoLocation, TimeContext, UserProfile, RiskCategory
)

logger = logging.getLogger(__name__)


# TTL strategy by resolution level
TTL_STRATEGY = {
    "country": timedelta(hours=6),
    "city": timedelta(hours=2),
    "neighborhood": timedelta(minutes=30),
    "point": timedelta(minutes=15),
}

# Time bucket size for cache key (rounds time context)
TIME_BUCKET_MINUTES = 15


@dataclass
class CacheKey:
    """
    Cache key structure encoding all score dimensions.
    
    Format: score:{resolution}:{geo_id}:{time_bucket}:{profile_hash}
    """
    resolution: str
    geo_id: str
    time_bucket: str
    profile_hash: str
    
    def to_string(self) -> str:
        return f"score:{self.resolution}:{self.geo_id}:{self.time_bucket}:{self.profile_hash}"
    
    @classmethod
    def from_params(
        cls,
        location: GeoLocation,
        resolution: str,
        time_context: Optional[TimeContext] = None,
        user_profile: Optional[UserProfile] = None
    ) -> "CacheKey":
        """Create cache key from scoring parameters."""
        
        # Geographic identifier
        if resolution == "country":
            geo_id = location.country_code or "XX"
        elif resolution == "city":
            geo_id = f"{location.country_code}_{location.city or 'default'}"
        elif resolution == "neighborhood":
            geo_id = cls._generate_grid_id(location.latitude, location.longitude, 0.01)
        else:  # point
            geo_id = cls._generate_grid_id(location.latitude, location.longitude, 0.001)
        
        # Time bucket (rounds to TIME_BUCKET_MINUTES)
        if time_context:
            time_bucket = cls._calculate_time_bucket(time_context)
        else:
            time_bucket = "default"
        
        # Profile hash
        profile_hash = cls._hash_profile(user_profile)
        
        return cls(
            resolution=resolution,
            geo_id=geo_id.lower().replace(" ", "_"),
            time_bucket=time_bucket,
            profile_hash=profile_hash
        )
    
    @staticmethod
    def _generate_grid_id(lat: float, lng: float, precision: float) -> str:
        """Generate grid cell ID."""
        grid_lat = int(lat / precision)
        grid_lng = int(lng / precision)
        return f"g{grid_lat}_{grid_lng}"
    
    @staticmethod
    def _calculate_time_bucket(time_context: TimeContext) -> str:
        """Calculate time bucket for caching."""
        if time_context.is_nighttime:
            return "night"
        
        # Round to TIME_BUCKET_MINUTES
        dt = time_context.target_time
        bucket = dt.hour * 4 + dt.minute // TIME_BUCKET_MINUTES
        
        # Include day of week for weekend patterns
        dow = dt.weekday()
        if dow >= 5:
            return f"wknd_{bucket}"
        return f"wkdy_{bucket}"
    
    @staticmethod
    def _hash_profile(profile: Optional[UserProfile]) -> str:
        """Hash user profile for cache key."""
        if not profile:
            return "default"
        
        # Create deterministic hash from profile factors
        profile_str = f"{profile.travel_party_size}_{profile.gender or 'x'}_{profile.age_range or 'x'}"
        
        if profile.medical_conditions:
            profile_str += "_" + "_".join(sorted(profile.medical_conditions))
        
        return hashlib.md5(profile_str.encode()).hexdigest()[:8]


class ScoreCacheService:
    """
    Redis-based score caching service.
    
    Features:
    - Tiered TTL by resolution
    - Efficient key structure
    - Cache warming
    - Bulk operations
    """
    
    def __init__(self, redis_url: str = "redis://localhost:6379"):
        self.redis_url = redis_url
        self._client: Optional[redis.Redis] = None
        self._connected = False
        
        # Metrics
        self._hits = 0
        self._misses = 0
    
    async def connect(self):
        """Connect to Redis."""
        if redis is None:
            logger.warning("Redis not available, caching disabled")
            return
        
        try:
            self._client = redis.from_url(self.redis_url)
            await self._client.ping()
            self._connected = True
            logger.info("Connected to Redis for score caching")
        except Exception as e:
            logger.warning(f"Redis connection failed: {e}, caching disabled")
            self._connected = False
    
    async def disconnect(self):
        """Disconnect from Redis."""
        if self._client:
            await self._client.close()
    
    async def get(
        self,
        location: GeoLocation,
        resolution: str,
        time_context: Optional[TimeContext] = None,
        user_profile: Optional[UserProfile] = None
    ) -> Optional[AggregatedScore]:
        """Get cached score if available."""
        if not self._connected:
            return None
        
        key = CacheKey.from_params(location, resolution, time_context, user_profile)
        
        try:
            data = await self._client.get(key.to_string())
            
            if data:
                self._hits += 1
                return self._deserialize_score(data)
            else:
                self._misses += 1
                return None
                
        except Exception as e:
            logger.error(f"Cache get error: {e}")
            return None
    
    async def set(
        self,
        score: AggregatedScore,
        location: GeoLocation,
        resolution: str,
        time_context: Optional[TimeContext] = None,
        user_profile: Optional[UserProfile] = None
    ):
        """Cache a calculated score."""
        if not self._connected:
            return
        
        key = CacheKey.from_params(location, resolution, time_context, user_profile)
        ttl = TTL_STRATEGY.get(resolution, timedelta(minutes=15))
        
        try:
            data = self._serialize_score(score)
            await self._client.setex(
                key.to_string(),
                int(ttl.total_seconds()),
                data
            )
        except Exception as e:
            logger.error(f"Cache set error: {e}")
    
    async def invalidate_by_location(
        self,
        location: GeoLocation,
        radius_km: float = 10.0
    ):
        """Invalidate cached scores near a location."""
        if not self._connected:
            return
        
        # Generate pattern for affected grid cells
        patterns = self._generate_invalidation_patterns(
            location.latitude, location.longitude, radius_km
        )
        
        try:
            for pattern in patterns:
                cursor = 0
                while True:
                    cursor, keys = await self._client.scan(
                        cursor=cursor,
                        match=pattern,
                        count=100
                    )
                    if keys:
                        await self._client.delete(*keys)
                    if cursor == 0:
                        break
                        
            logger.info(f"Invalidated cache near {location.latitude}, {location.longitude}")
            
        except Exception as e:
            logger.error(f"Cache invalidation error: {e}")
    
    async def invalidate_by_country(self, country_code: str):
        """Invalidate all cached scores for a country."""
        if not self._connected:
            return
        
        pattern = f"score:*:{country_code.lower()}*"
        
        try:
            cursor = 0
            count = 0
            while True:
                cursor, keys = await self._client.scan(
                    cursor=cursor,
                    match=pattern,
                    count=100
                )
                if keys:
                    await self._client.delete(*keys)
                    count += len(keys)
                if cursor == 0:
                    break
            
            logger.info(f"Invalidated {count} cached scores for {country_code}")
            
        except Exception as e:
            logger.error(f"Cache invalidation error: {e}")
    
    async def invalidate_batch(self, keys: List[str]):
        """Batch invalidate multiple cache keys."""
        if not self._connected or not keys:
            return
        
        try:
            await self._client.delete(*keys)
        except Exception as e:
            logger.error(f"Batch invalidation error: {e}")
    
    def _generate_invalidation_patterns(
        self,
        lat: float,
        lng: float,
        radius_km: float
    ) -> List[str]:
        """Generate cache key patterns for affected area."""
        patterns = []
        
        # Approximate degrees per km
        lat_delta = radius_km / 111.0
        lng_delta = radius_km / (111.0 * abs(lat) / 90.0 if abs(lat) < 90 else 111.0)
        
        # Generate patterns for different resolutions
        for precision in [0.01, 0.001]:
            min_lat = int((lat - lat_delta) / precision)
            max_lat = int((lat + lat_delta) / precision)
            min_lng = int((lng - lng_delta) / precision)
            max_lng = int((lng + lng_delta) / precision)
            
            for glat in range(min_lat, max_lat + 1):
                for glng in range(min_lng, max_lng + 1):
                    pattern = f"score:*:g{glat}_{glng}:*"
                    patterns.append(pattern)
        
        return patterns
    
    def _serialize_score(self, score: AggregatedScore) -> str:
        """Serialize score to JSON."""
        return json.dumps(score.to_dict())
    
    def _deserialize_score(self, data: bytes) -> Optional[AggregatedScore]:
        """Deserialize score from JSON."""
        try:
            # Return as dict for simplicity - full reconstruction would need more work
            return json.loads(data)
        except Exception as e:
            logger.error(f"Deserialization error: {e}")
            return None
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        total = self._hits + self._misses
        hit_rate = (self._hits / total * 100) if total > 0 else 0
        
        return {
            "connected": self._connected,
            "hits": self._hits,
            "misses": self._misses,
            "hit_rate": f"{hit_rate:.1f}%"
        }


class CacheWarmingService:
    """
    Pre-calculates and caches scores for popular destinations.
    """
    
    # Popular destinations to pre-warm
    POPULAR_DESTINATIONS = [
        ("US", "New York", 40.7128, -74.0060),
        ("US", "Los Angeles", 34.0522, -118.2437),
        ("GB", "London", 51.5074, -0.1278),
        ("FR", "Paris", 48.8566, 2.3522),
        ("JP", "Tokyo", 35.6762, 139.6503),
        ("TH", "Bangkok", 13.7563, 100.5018),
        ("ES", "Barcelona", 41.3851, 2.1734),
        ("IT", "Rome", 41.9028, 12.4964),
        ("MX", "Mexico City", 19.4326, -99.1332),
        ("AU", "Sydney", -33.8688, 151.2093),
    ]
    
    def __init__(
        self,
        cache_service: ScoreCacheService,
        score_service  # GeographicResolutionSystem
    ):
        self.cache = cache_service
        self.scorer = score_service
    
    async def warm_popular_destinations(self):
        """Pre-calculate scores for popular destinations."""
        logger.info("Starting cache warming for popular destinations")
        
        for country, city, lat, lng in self.POPULAR_DESTINATIONS:
            try:
                location = GeoLocation(
                    latitude=lat,
                    longitude=lng,
                    country_code=country,
                    city=city
                )
                
                # Calculate and cache at multiple resolutions
                for resolution in ["country", "city", "point"]:
                    score = await self.scorer.get_score(
                        location=location,
                        resolution=resolution
                    )
                    
                    await self.cache.set(
                        score=score,
                        location=location,
                        resolution=resolution
                    )
                
                logger.info(f"Warmed cache for {city}, {country}")
                
            except Exception as e:
                logger.error(f"Cache warming error for {city}: {e}")
        
        logger.info("Cache warming complete")
    
    async def warm_active_user_areas(self, user_locations: List[GeoLocation]):
        """Pre-calculate scores for areas with active users."""
        for location in user_locations:
            try:
                score = await self.scorer.get_score(
                    location=location,
                    resolution="point"
                )
                
                await self.cache.set(
                    score=score,
                    location=location,
                    resolution="point"
                )
                
            except Exception as e:
                logger.error(f"Cache warming error: {e}")
