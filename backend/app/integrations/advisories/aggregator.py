"""
TravelSafe AI - Advisory Aggregation Service

Combines advisories from multiple sources with:
- Weighted averaging
- Consensus detection
- Conflict highlighting
- Comprehensive logging
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from dataclasses import dataclass, field
import logging
import asyncio

from .base import (
    NormalizedAdvisory, RiskLevel, RiskCategory,
    AdvisoryIntegrationBase
)
from .us_state_dept import USStateDepartmentIntegration
from .uk_fcdo import UKFCDOIntegration
from .au_smartraveller import AustralianSmartravellerIntegration
from .ca_government import CanadianGovernmentIntegration

logger = logging.getLogger(__name__)


@dataclass
class SourceWeight:
    """Weight configuration for each advisory source."""
    source_country: str
    weight: float = 1.0
    
    
@dataclass
class AggregatedAdvisory:
    """Combined advisory from multiple sources."""
    target_country_code: str
    target_country_name: str
    
    # Composite assessment
    composite_risk_level: float  # 1.0 - 4.0
    composite_risk_category: RiskLevel
    confidence: float  # 0.0 - 1.0 based on source agreement
    
    # Source details
    source_count: int
    sources: List[str]
    individual_advisories: List[NormalizedAdvisory]
    
    # Consensus analysis
    is_consensus: bool  # Do all sources agree?
    min_level: RiskLevel
    max_level: RiskLevel
    level_variance: float
    
    # Combined categories and regions
    all_risk_categories: List[RiskCategory]
    all_affected_regions: List[str]
    
    # Most severe warnings
    severe_warnings: List[Dict[str, Any]]
    
    # Metadata
    last_updated: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API response."""
        return {
            "country_code": self.target_country_code,
            "country_name": self.target_country_name,
            "composite_risk": self.composite_risk_level,
            "risk_level": self.composite_risk_category.value,
            "risk_level_text": self._get_level_text(),
            "confidence": self.confidence,
            "source_count": self.source_count,
            "sources": self.sources,
            "is_consensus": self.is_consensus,
            "min_level": self.min_level.value,
            "max_level": self.max_level.value,
            "risk_categories": [c.value for c in self.all_risk_categories],
            "affected_regions": self.all_affected_regions,
            "severe_warnings": self.severe_warnings,
            "last_updated": self.last_updated.isoformat(),
            "advisories": [
                {
                    "source": adv.source_country,
                    "level": adv.risk_level.value,
                    "summary": adv.summary,
                    "url": adv.source_url
                }
                for adv in self.individual_advisories
            ]
        }
    
    def _get_level_text(self) -> str:
        """Get human-readable risk level."""
        texts = {
            RiskLevel.LEVEL_1_NORMAL: "Exercise Normal Precautions",
            RiskLevel.LEVEL_2_CAUTION: "Exercise Increased Caution",
            RiskLevel.LEVEL_3_RECONSIDER: "Reconsider Travel",
            RiskLevel.LEVEL_4_DO_NOT_TRAVEL: "Do Not Travel"
        }
        return texts.get(self.composite_risk_category, "Unknown")


class AdvisoryAggregationService:
    """
    Aggregates travel advisories from multiple government sources.
    
    Features:
    - Weighted averaging of risk levels
    - Consensus detection
    - Conflict highlighting
    - Regional warning surfacing
    - Comprehensive logging
    """
    
    def __init__(self, source_weights: Optional[List[SourceWeight]] = None):
        """
        Initialize with optional source weights.
        
        Args:
            source_weights: List of SourceWeight objects. Defaults to equal weights.
        """
        # Initialize all integrations
        self.integrations: Dict[str, AdvisoryIntegrationBase] = {
            "US": USStateDepartmentIntegration(),
            "GB": UKFCDOIntegration(),
            "AU": AustralianSmartravellerIntegration(),
            "CA": CanadianGovernmentIntegration()
        }
        
        # Set weights (default to equal)
        self.weights = {
            w.source_country: w.weight
            for w in (source_weights or [])
        } or {"US": 1.0, "GB": 1.0, "AU": 1.0, "CA": 1.0}
        
        # Cache for aggregated advisories
        self._cache: Dict[str, AggregatedAdvisory] = {}
        self._cache_timestamp: Optional[datetime] = None
        self._cache_ttl_seconds = 1800  # 30 minutes
        
        # Statistics
        self._fetch_count = 0
        self._last_fetch_time: Optional[datetime] = None
        self._source_stats: Dict[str, Dict] = {}
    
    async def close(self):
        """Close all integration clients."""
        for integration in self.integrations.values():
            await integration.close()
    
    async def fetch_all_aggregated(self, use_cache: bool = True) -> Dict[str, AggregatedAdvisory]:
        """
        Fetch and aggregate advisories from all sources.
        
        Returns:
            Dict mapping country codes to aggregated advisories.
        """
        # Check cache
        if use_cache and self._is_cache_valid():
            logger.info("Returning cached aggregated advisories")
            return self._cache
        
        logger.info("Fetching advisories from all sources...")
        start_time = datetime.now(timezone.utc)
        
        # Fetch from all sources in parallel
        all_advisories: Dict[str, List[NormalizedAdvisory]] = {}
        
        tasks = []
        for source_name, integration in self.integrations.items():
            tasks.append(self._fetch_from_source(source_name, integration))
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Combine results by country
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Source fetch error: {result}")
                continue
            
            source_name, advisories = result
            for advisory in advisories:
                code = advisory.target_country_code
                if code not in all_advisories:
                    all_advisories[code] = []
                all_advisories[code].append(advisory)
        
        # Aggregate for each country
        aggregated = {}
        for country_code, advisories in all_advisories.items():
            aggregated[country_code] = self._aggregate_advisories(country_code, advisories)
        
        # Update cache
        self._cache = aggregated
        self._cache_timestamp = datetime.now(timezone.utc)
        self._fetch_count += 1
        self._last_fetch_time = start_time
        
        elapsed = (datetime.now(timezone.utc) - start_time).total_seconds()
        logger.info(f"Aggregated {len(aggregated)} countries from {len(self.integrations)} sources in {elapsed:.2f}s")
        
        return aggregated
    
    async def get_aggregated_advisory(self, country_code: str) -> Optional[AggregatedAdvisory]:
        """Get aggregated advisory for a specific country."""
        aggregated = await self.fetch_all_aggregated()
        return aggregated.get(country_code.upper())
    
    async def check_for_updates(self, since: datetime) -> List[AggregatedAdvisory]:
        """
        Check all sources for updates since the given timestamp.
        
        Returns list of countries with updated advisories.
        """
        logger.info(f"Checking for updates since {since.isoformat()}")
        
        updated_countries = set()
        
        for source_name, integration in self.integrations.items():
            try:
                updates = await integration.check_updates(since)
                for advisory in updates:
                    updated_countries.add(advisory.target_country_code)
                    logger.info(f"[{source_name}] Update for {advisory.target_country_code}")
            except Exception as e:
                logger.error(f"[{source_name}] Update check failed: {e}")
        
        # Re-fetch aggregated data for updated countries
        if updated_countries:
            self._cache = {}  # Invalidate cache
            await self.fetch_all_aggregated(use_cache=False)
        
        return [
            self._cache[code] for code in updated_countries
            if code in self._cache
        ]
    
    async def _fetch_from_source(
        self, 
        source_name: str, 
        integration: AdvisoryIntegrationBase
    ) -> tuple:
        """Fetch advisories from a single source."""
        try:
            advisories = await integration.fetch_all_advisories()
            
            # Update stats
            self._source_stats[source_name] = integration.get_stats()
            
            logger.info(f"[{source_name}] Fetched {len(advisories)} advisories")
            return (source_name, advisories)
            
        except Exception as e:
            logger.error(f"[{source_name}] Fetch error: {e}")
            self._source_stats[source_name] = {
                "error": str(e),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            return (source_name, [])
    
    def _aggregate_advisories(
        self, 
        country_code: str, 
        advisories: List[NormalizedAdvisory]
    ) -> AggregatedAdvisory:
        """
        Aggregate advisories from multiple sources for a single country.
        """
        if not advisories:
            raise ValueError(f"No advisories to aggregate for {country_code}")
        
        # Calculate weighted average risk level
        total_weight = 0
        weighted_sum = 0
        
        for adv in advisories:
            weight = self.weights.get(adv.source_country, 1.0)
            weighted_sum += adv.risk_level.value * weight
            total_weight += weight
        
        composite_level = weighted_sum / total_weight if total_weight > 0 else 1.0
        
        # Determine composite category
        composite_category = self._level_to_category(composite_level)
        
        # Analyze consensus
        levels = [adv.risk_level for adv in advisories]
        min_level = min(levels, key=lambda x: x.value)
        max_level = max(levels, key=lambda x: x.value)
        is_consensus = min_level == max_level
        
        # Calculate variance
        level_values = [l.value for l in levels]
        mean = sum(level_values) / len(level_values)
        variance = sum((v - mean) ** 2 for v in level_values) / len(level_values)
        
        # Confidence based on agreement (1.0 = perfect agreement)
        confidence = 1.0 - (variance / 9.0)  # Max variance is 9 (4-1)^2
        
        # Combine risk categories
        all_categories = set()
        for adv in advisories:
            all_categories.update(adv.risk_categories)
        
        # Combine affected regions
        all_regions = set()
        for adv in advisories:
            all_regions.update(adv.affected_regions)
        
        # Extract severe warnings
        severe_warnings = self._extract_severe_warnings(advisories)
        
        return AggregatedAdvisory(
            target_country_code=country_code,
            target_country_name=advisories[0].target_country_name,
            composite_risk_level=round(composite_level, 2),
            composite_risk_category=composite_category,
            confidence=round(confidence, 2),
            source_count=len(advisories),
            sources=[adv.source_country for adv in advisories],
            individual_advisories=advisories,
            is_consensus=is_consensus,
            min_level=min_level,
            max_level=max_level,
            level_variance=round(variance, 2),
            all_risk_categories=list(all_categories),
            all_affected_regions=list(all_regions),
            severe_warnings=severe_warnings,
            last_updated=max(adv.last_updated for adv in advisories)
        )
    
    def _level_to_category(self, level: float) -> RiskLevel:
        """Convert float level to RiskLevel category."""
        if level >= 3.5:
            return RiskLevel.LEVEL_4_DO_NOT_TRAVEL
        elif level >= 2.5:
            return RiskLevel.LEVEL_3_RECONSIDER
        elif level >= 1.5:
            return RiskLevel.LEVEL_2_CAUTION
        else:
            return RiskLevel.LEVEL_1_NORMAL
    
    def _extract_severe_warnings(self, advisories: List[NormalizedAdvisory]) -> List[Dict]:
        """Extract the most severe specific warnings from all sources."""
        warnings = []
        
        for adv in advisories:
            # Check for level 4 advisories
            if adv.risk_level == RiskLevel.LEVEL_4_DO_NOT_TRAVEL:
                warnings.append({
                    "source": adv.source_country,
                    "type": "country_wide",
                    "level": 4,
                    "text": adv.summary,
                    "url": adv.source_url
                })
            
            # Check regional advisories
            for regional in adv.regional_advisories:
                if "do not" in regional.get("level", "").lower() or \
                   regional.get("level") == "4":
                    warnings.append({
                        "source": adv.source_country,
                        "type": "regional",
                        "region": regional.get("region"),
                        "level": 4,
                        "text": regional.get("warning", ""),
                        "url": adv.source_url
                    })
        
        # Sort by severity
        warnings.sort(key=lambda x: x.get("level", 0), reverse=True)
        
        return warnings[:10]  # Return top 10
    
    def _is_cache_valid(self) -> bool:
        """Check if cache is still valid."""
        if not self._cache or not self._cache_timestamp:
            return False
        
        age = (datetime.now(timezone.utc) - self._cache_timestamp).total_seconds()
        return age < self._cache_ttl_seconds
    
    def get_stats(self) -> Dict[str, Any]:
        """Get aggregation service statistics."""
        return {
            "fetch_count": self._fetch_count,
            "last_fetch": self._last_fetch_time.isoformat() if self._last_fetch_time else None,
            "cache_valid": self._is_cache_valid(),
            "cached_countries": len(self._cache),
            "sources": self._source_stats,
            "weights": self.weights
        }
