"""
TravelSafe AI - Data Freshness Monitoring

Tracks and monitors data source freshness.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
from collections import defaultdict
import logging

from ..base import RiskCategory, ConfidenceLevel

logger = logging.getLogger(__name__)


# Expected update frequency by data source
EXPECTED_UPDATE_FREQUENCY = {
    # Fast-updating sources
    "usgs_earthquakes": timedelta(minutes=5),
    "noaa_weather": timedelta(minutes=15),
    "social_media": timedelta(minutes=10),
    
    # Medium update sources
    "news_incidents": timedelta(hours=1),
    "crime_reports": timedelta(hours=2),
    "health_alerts": timedelta(hours=4),
    
    # Slow-updating sources
    "government_advisories": timedelta(hours=12),
    "infrastructure_data": timedelta(days=7),
    "medical_facilities": timedelta(days=7),
    
    "default": timedelta(hours=4)
}


@dataclass
class DataSourceStatus:
    """Status of a data source."""
    source_name: str
    region: str  # country code or "global"
    last_update: datetime
    expected_frequency: timedelta
    status: str  # fresh, stale, critical
    records_count: int = 0


@dataclass
class FreshnessAlert:
    """Alert for stale data."""
    source_name: str
    region: str
    hours_stale: float
    severity: str  # warning, critical
    message: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class DataFreshnessService:
    """
    Monitors data source freshness and generates alerts.
    
    Features:
    - Per-source update tracking
    - Confidence adjustment for stale data
    - Internal alerting
    - User-facing freshness indicators
    """
    
    def __init__(self):
        # Last update times per source per region
        # source_name -> region -> timestamp
        self._last_updates: Dict[str, Dict[str, datetime]] = defaultdict(dict)
        
        # Record counts per source per region
        self._record_counts: Dict[str, Dict[str, int]] = defaultdict(dict)
        
        # Active alerts
        self._alerts: List[FreshnessAlert] = []
        
        # Alert callbacks
        self._alert_callbacks: List[callable] = []
    
    def register_alert_callback(self, callback: callable):
        """Register callback for freshness alerts."""
        self._alert_callbacks.append(callback)
    
    async def record_update(
        self,
        source_name: str,
        region: str = "global",
        record_count: int = 1
    ):
        """Record a data source update."""
        self._last_updates[source_name][region] = datetime.now(timezone.utc)
        
        current = self._record_counts[source_name].get(region, 0)
        self._record_counts[source_name][region] = current + record_count
        
        # Clear any active alerts for this source/region
        self._alerts = [
            a for a in self._alerts
            if not (a.source_name == source_name and a.region == region)
        ]
    
    async def check_freshness(self) -> List[FreshnessAlert]:
        """Check all data sources for freshness issues."""
        now = datetime.now(timezone.utc)
        new_alerts = []
        
        for source_name, regions in self._last_updates.items():
            expected = EXPECTED_UPDATE_FREQUENCY.get(
                source_name,
                EXPECTED_UPDATE_FREQUENCY["default"]
            )
            
            for region, last_update in regions.items():
                age = now - last_update
                
                if age > expected * 3:
                    # Critical - more than 3x expected
                    alert = FreshnessAlert(
                        source_name=source_name,
                        region=region,
                        hours_stale=age.total_seconds() / 3600,
                        severity="critical",
                        message=f"{source_name} data for {region} is critically stale ({age})"
                    )
                    new_alerts.append(alert)
                    
                elif age > expected * 1.5:
                    # Warning - more than 1.5x expected
                    alert = FreshnessAlert(
                        source_name=source_name,
                        region=region,
                        hours_stale=age.total_seconds() / 3600,
                        severity="warning",
                        message=f"{source_name} data for {region} is stale ({age})"
                    )
                    new_alerts.append(alert)
        
        # Store and notify
        self._alerts = new_alerts
        
        for alert in new_alerts:
            for callback in self._alert_callbacks:
                try:
                    await callback(alert)
                except Exception as e:
                    logger.error(f"Alert callback error: {e}")
        
        return new_alerts
    
    def get_source_status(
        self,
        source_name: str,
        region: str = "global"
    ) -> Optional[DataSourceStatus]:
        """Get status of a specific data source."""
        if source_name not in self._last_updates:
            return None
        
        if region not in self._last_updates[source_name]:
            return None
        
        last_update = self._last_updates[source_name][region]
        expected = EXPECTED_UPDATE_FREQUENCY.get(
            source_name,
            EXPECTED_UPDATE_FREQUENCY["default"]
        )
        
        age = datetime.now(timezone.utc) - last_update
        
        if age > expected * 3:
            status = "critical"
        elif age > expected * 1.5:
            status = "stale"
        else:
            status = "fresh"
        
        return DataSourceStatus(
            source_name=source_name,
            region=region,
            last_update=last_update,
            expected_frequency=expected,
            status=status,
            records_count=self._record_counts[source_name].get(region, 0)
        )
    
    def get_freshness_score(self, region: str = "global") -> float:
        """Calculate overall freshness score for a region (0-1)."""
        now = datetime.now(timezone.utc)
        total_weight = 0
        freshness_sum = 0
        
        # Weight by source importance
        source_weights = {
            "government_advisories": 3.0,
            "crime_reports": 2.0,
            "health_alerts": 2.0,
            "usgs_earthquakes": 1.5,
            "noaa_weather": 1.5,
            "default": 1.0
        }
        
        for source_name, regions in self._last_updates.items():
            if region != "global" and region not in regions:
                continue
            
            check_region = region if region in regions else "global"
            if check_region not in regions:
                continue
            
            last_update = regions[check_region]
            expected = EXPECTED_UPDATE_FREQUENCY.get(
                source_name,
                EXPECTED_UPDATE_FREQUENCY["default"]
            )
            
            age = now - last_update
            
            # Calculate freshness (1 = fresh, 0 = very stale)
            ratio = age / expected
            freshness = max(0, 1 - (ratio - 1) / 2) if ratio > 1 else 1.0
            
            weight = source_weights.get(source_name, source_weights["default"])
            freshness_sum += freshness * weight
            total_weight += weight
        
        return freshness_sum / total_weight if total_weight > 0 else 0.5
    
    def adjust_confidence(
        self,
        base_confidence: ConfidenceLevel,
        region: str = "global"
    ) -> ConfidenceLevel:
        """Adjust confidence level based on data freshness."""
        freshness_score = self.get_freshness_score(region)
        
        # Map current confidence to numeric
        confidence_map = {
            ConfidenceLevel.HIGH: 3,
            ConfidenceLevel.MEDIUM: 2,
            ConfidenceLevel.LOW: 1,
            ConfidenceLevel.INSUFFICIENT: 0
        }
        reverse_map = {v: k for k, v in confidence_map.items()}
        
        current = confidence_map[base_confidence]
        
        # Reduce confidence for stale data
        if freshness_score < 0.3:
            current = max(0, current - 2)
        elif freshness_score < 0.6:
            current = max(0, current - 1)
        
        return reverse_map[current]
    
    def get_user_indicator(self, region: str = "global") -> Dict[str, Any]:
        """Get user-facing freshness indicator."""
        freshness = self.get_freshness_score(region)
        
        if freshness >= 0.8:
            return {
                "status": "current",
                "color": "green",
                "message": "Data is current",
                "icon": "✓"
            }
        elif freshness >= 0.5:
            return {
                "status": "recent",
                "color": "yellow",
                "message": "Some data may be delayed",
                "icon": "⏳"
            }
        else:
            return {
                "status": "stale",
                "color": "red",
                "message": "Data may be outdated",
                "icon": "⚠️"
            }
    
    def get_all_sources_status(self) -> List[Dict[str, Any]]:
        """Get status of all tracked data sources."""
        results = []
        
        for source_name in self._last_updates:
            for region in self._last_updates[source_name]:
                status = self.get_source_status(source_name, region)
                if status:
                    results.append({
                        "source": status.source_name,
                        "region": status.region,
                        "last_update": status.last_update.isoformat(),
                        "status": status.status,
                        "records": status.records_count
                    })
        
        return results
    
    def get_active_alerts(self) -> List[Dict[str, Any]]:
        """Get active freshness alerts."""
        return [
            {
                "source": a.source_name,
                "region": a.region,
                "hours_stale": a.hours_stale,
                "severity": a.severity,
                "message": a.message
            }
            for a in self._alerts
        ]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get service statistics."""
        return {
            "sources_tracked": len(self._last_updates),
            "alert_count": len(self._alerts),
            "critical_alerts": len([a for a in self._alerts if a.severity == "critical"])
        }
