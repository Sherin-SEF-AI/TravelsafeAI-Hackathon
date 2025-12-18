"""
TravelSafe AI - Advisory Integration Base

Abstract base class with production-ready infrastructure:
- Retry logic with exponential backoff
- Circuit breaker pattern
- Rate limiting
- Response caching
"""

from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any, TypeVar, Generic
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
from enum import Enum
import asyncio
import logging
import time
import hashlib
import json

import httpx

logger = logging.getLogger(__name__)

T = TypeVar('T')


class RiskLevel(int, Enum):
    """Normalized risk levels across all advisory sources."""
    LEVEL_1_NORMAL = 1      # Exercise Normal Precautions
    LEVEL_2_CAUTION = 2     # Exercise Increased Caution
    LEVEL_3_RECONSIDER = 3  # Reconsider Travel
    LEVEL_4_DO_NOT_TRAVEL = 4  # Do Not Travel


class RiskCategory(str, Enum):
    """Standardized risk categories."""
    CRIME = "crime"
    TERRORISM = "terrorism"
    CIVIL_UNREST = "civil_unrest"
    HEALTH = "health"
    NATURAL_DISASTER = "natural_disaster"
    KIDNAPPING = "kidnapping"
    ARMED_CONFLICT = "armed_conflict"
    POLITICAL_INSTABILITY = "political_instability"
    INFRASTRUCTURE = "infrastructure"
    WRONGFUL_DETENTION = "wrongful_detention"
    OTHER = "other"


@dataclass
class NormalizedAdvisory:
    """Unified advisory format across all sources."""
    source_country: str          # Which government issued (US, UK, AU, CA)
    target_country_code: str     # ISO 3166-1 alpha-2
    target_country_name: str
    risk_level: RiskLevel
    risk_categories: List[RiskCategory]
    full_text: str
    summary: str                 # Max 500 chars
    affected_regions: List[str]  # Specific regions within country
    effective_date: datetime
    last_updated: datetime
    source_url: str
    raw_level: str               # Original source's level text
    regional_advisories: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class CacheEntry(Generic[T]):
    """Cache entry with TTL."""
    data: T
    expires_at: datetime
    etag: Optional[str] = None


class CircuitState(Enum):
    """Circuit breaker states."""
    CLOSED = "closed"       # Normal operation
    OPEN = "open"           # Failing, reject requests
    HALF_OPEN = "half_open" # Testing if recovered


@dataclass
class CircuitBreaker:
    """Circuit breaker for failing APIs."""
    failure_threshold: int = 5
    recovery_timeout: int = 60  # seconds
    half_open_requests: int = 3
    
    _failures: int = 0
    _state: CircuitState = CircuitState.CLOSED
    _last_failure_time: Optional[float] = None
    _half_open_successes: int = 0
    
    def record_success(self):
        """Record a successful request."""
        if self._state == CircuitState.HALF_OPEN:
            self._half_open_successes += 1
            if self._half_open_successes >= self.half_open_requests:
                self._state = CircuitState.CLOSED
                self._failures = 0
                logger.info("Circuit breaker closed - API recovered")
        else:
            self._failures = 0
    
    def record_failure(self):
        """Record a failed request."""
        self._failures += 1
        self._last_failure_time = time.time()
        self._half_open_successes = 0
        
        if self._failures >= self.failure_threshold:
            self._state = CircuitState.OPEN
            logger.warning(f"Circuit breaker opened after {self._failures} failures")
    
    def can_execute(self) -> bool:
        """Check if request can be executed."""
        if self._state == CircuitState.CLOSED:
            return True
        
        if self._state == CircuitState.OPEN:
            if self._last_failure_time and \
               time.time() - self._last_failure_time > self.recovery_timeout:
                self._state = CircuitState.HALF_OPEN
                self._half_open_successes = 0
                logger.info("Circuit breaker half-open - testing recovery")
                return True
            return False
        
        return True  # HALF_OPEN


@dataclass
class RateLimiter:
    """Token bucket rate limiter."""
    requests_per_minute: int = 30
    
    _tokens: float = 0
    _last_refill: float = field(default_factory=time.time)
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    
    async def acquire(self):
        """Acquire a token, waiting if necessary."""
        async with self._lock:
            now = time.time()
            elapsed = now - self._last_refill
            
            # Refill tokens
            self._tokens = min(
                self.requests_per_minute,
                self._tokens + elapsed * (self.requests_per_minute / 60)
            )
            self._last_refill = now
            
            if self._tokens < 1:
                wait_time = (1 - self._tokens) * (60 / self.requests_per_minute)
                logger.debug(f"Rate limit: waiting {wait_time:.2f}s")
                await asyncio.sleep(wait_time)
                self._tokens = 1
            
            self._tokens -= 1


class AdvisoryIntegrationBase(ABC):
    """
    Abstract base class for all advisory source integrations.
    
    Provides:
    - HTTP client with retry logic
    - Exponential backoff
    - Circuit breaker pattern
    - Rate limiting
    - Response caching
    - Comprehensive logging
    """
    
    # Override in subclasses
    SOURCE_NAME: str = "base"
    SOURCE_COUNTRY: str = "XX"
    BASE_URL: str = ""
    RATE_LIMIT_PER_MINUTE: int = 30
    CACHE_TTL_SECONDS: int = 3600  # 1 hour default
    
    def __init__(self):
        self.client = httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            headers={"User-Agent": "TravelSafe-AI/2.0 (Safety Advisory Aggregator)"}
        )
        
        self.cache: Dict[str, CacheEntry] = {}
        self.circuit_breaker = CircuitBreaker()
        self.rate_limiter = RateLimiter(requests_per_minute=self.RATE_LIMIT_PER_MINUTE)
        
        self._request_count = 0
        self._error_count = 0
        self._last_successful_fetch: Optional[datetime] = None
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
    
    # ===================
    # Abstract Methods
    # ===================
    
    @abstractmethod
    async def fetch_all_advisories(self) -> List[NormalizedAdvisory]:
        """Fetch all current advisories from this source."""
        pass
    
    @abstractmethod
    async def fetch_advisory(self, country_code: str) -> Optional[NormalizedAdvisory]:
        """Fetch advisory for a specific country."""
        pass
    
    @abstractmethod
    async def check_updates(self, since: datetime) -> List[NormalizedAdvisory]:
        """Check for advisories updated since the given timestamp."""
        pass
    
    @abstractmethod
    def _parse_response(self, data: Dict) -> List[NormalizedAdvisory]:
        """Parse source-specific response into normalized format."""
        pass
    
    # ===================
    # Core Infrastructure
    # ===================
    
    async def _make_request(
        self,
        url: str,
        method: str = "GET",
        params: Optional[Dict] = None,
        max_retries: int = 3,
        use_cache: bool = True
    ) -> Optional[Dict]:
        """
        Make HTTP request with retry, circuit breaker, rate limiting, and caching.
        """
        cache_key = self._get_cache_key(url, params)
        
        # Check cache first
        if use_cache and cache_key in self.cache:
            entry = self.cache[cache_key]
            if datetime.now(timezone.utc) < entry.expires_at:
                logger.debug(f"[{self.SOURCE_NAME}] Cache hit for {url}")
                return entry.data
        
        # Check circuit breaker
        if not self.circuit_breaker.can_execute():
            logger.warning(f"[{self.SOURCE_NAME}] Circuit breaker open, skipping request")
            return None
        
        # Rate limiting
        await self.rate_limiter.acquire()
        
        # Retry with exponential backoff
        last_exception = None
        for attempt in range(max_retries):
            try:
                start_time = time.time()
                self._request_count += 1
                
                logger.info(f"[{self.SOURCE_NAME}] Request {url} (attempt {attempt + 1}/{max_retries})")
                
                response = await self.client.request(method, url, params=params)
                
                elapsed = time.time() - start_time
                logger.info(f"[{self.SOURCE_NAME}] Response {response.status_code} in {elapsed:.2f}s")
                
                response.raise_for_status()
                
                data = response.json()
                
                # Cache the response
                if use_cache:
                    self.cache[cache_key] = CacheEntry(
                        data=data,
                        expires_at=datetime.now(timezone.utc) + timedelta(seconds=self.CACHE_TTL_SECONDS),
                        etag=response.headers.get("ETag")
                    )
                
                self.circuit_breaker.record_success()
                self._last_successful_fetch = datetime.now(timezone.utc)
                
                return data
                
            except httpx.HTTPStatusError as e:
                self._error_count += 1
                logger.warning(f"[{self.SOURCE_NAME}] HTTP error {e.response.status_code}: {e}")
                last_exception = e
                
                if e.response.status_code in [429, 503]:
                    # Rate limit or service unavailable - wait longer
                    wait_time = 2 ** (attempt + 2)
                elif e.response.status_code >= 500:
                    wait_time = 2 ** attempt
                else:
                    # Client error - don't retry
                    self.circuit_breaker.record_failure()
                    break
                    
            except (httpx.RequestError, httpx.TimeoutException) as e:
                self._error_count += 1
                logger.warning(f"[{self.SOURCE_NAME}] Request error: {e}")
                last_exception = e
                wait_time = 2 ** attempt
            
            if attempt < max_retries - 1:
                logger.info(f"[{self.SOURCE_NAME}] Retrying in {wait_time}s...")
                await asyncio.sleep(wait_time)
        
        self.circuit_breaker.record_failure()
        logger.error(f"[{self.SOURCE_NAME}] All retries failed for {url}: {last_exception}")
        return None
    
    def _get_cache_key(self, url: str, params: Optional[Dict]) -> str:
        """Generate cache key from URL and params."""
        key_data = url + json.dumps(params or {}, sort_keys=True)
        return hashlib.md5(key_data.encode()).hexdigest()
    
    def _normalize_country_code(self, code: str) -> str:
        """Normalize country code to ISO 3166-1 alpha-2."""
        return code.upper()[:2]
    
    def _truncate_summary(self, text: str, max_length: int = 500) -> str:
        """Truncate text to summary length."""
        if len(text) <= max_length:
            return text
        return text[:max_length - 3] + "..."
    
    def _extract_risk_categories(self, text: str) -> List[RiskCategory]:
        """Extract risk categories from advisory text."""
        categories = []
        text_lower = text.lower()
        
        keyword_mapping = {
            RiskCategory.CRIME: ["crime", "theft", "robbery", "assault", "violent crime"],
            RiskCategory.TERRORISM: ["terrorism", "terrorist", "terror attack"],
            RiskCategory.CIVIL_UNREST: ["civil unrest", "protest", "demonstration", "riot"],
            RiskCategory.HEALTH: ["health", "disease", "outbreak", "medical"],
            RiskCategory.NATURAL_DISASTER: ["earthquake", "tsunami", "hurricane", "flood", "natural disaster"],
            RiskCategory.KIDNAPPING: ["kidnapping", "kidnap", "hostage"],
            RiskCategory.ARMED_CONFLICT: ["armed conflict", "war", "military conflict"],
            RiskCategory.POLITICAL_INSTABILITY: ["political instability", "coup", "government instability"],
            RiskCategory.WRONGFUL_DETENTION: ["wrongful detention", "arbitrary detention", "detained"],
        }
        
        for category, keywords in keyword_mapping.items():
            if any(kw in text_lower for kw in keywords):
                categories.append(category)
        
        return categories if categories else [RiskCategory.OTHER]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get integration statistics."""
        return {
            "source": self.SOURCE_NAME,
            "request_count": self._request_count,
            "error_count": self._error_count,
            "cache_entries": len(self.cache),
            "circuit_state": self.circuit_breaker._state.value,
            "last_successful_fetch": self._last_successful_fetch.isoformat() if self._last_successful_fetch else None
        }
