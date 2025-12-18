"""
TravelSafe AI - Score History Service

Stores and analyzes score trends over time.
"""

from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
from collections import defaultdict
import logging
import json
import statistics

logger = logging.getLogger(__name__)


@dataclass
class ScoreSnapshot:
    """Hourly score snapshot."""
    timestamp: datetime
    overall_score: float
    category_scores: Dict[str, float]
    confidence: str
    data_freshness_hours: float


@dataclass 
class TrendAnalysis:
    """Score trend analysis result."""
    zone_id: str
    current_score: float
    avg_24h: float
    avg_7d: float
    trend: str  # improving, stable, declining
    trend_strength: float  # 0-1
    anomaly_detected: bool
    anomaly_reason: Optional[str] = None


class ScoreHistoryService:
    """
    Score history storage and trend analysis.
    
    Features:
    - Hourly snapshots per zone
    - Trend calculation (improving/stable/declining)
    - Anomaly detection
    - Historical data for analysis
    """
    
    def __init__(self, max_history_days: int = 30):
        self.max_history_days = max_history_days
        
        # In-memory storage (would use database in production)
        # zone_id -> list of snapshots
        self._history: Dict[str, List[ScoreSnapshot]] = defaultdict(list)
        
        # Trend thresholds
        self._trend_threshold = 3.0  # Change needed for non-stable
        self._anomaly_threshold = 2.5  # Standard deviations for anomaly
    
    async def record_snapshot(
        self,
        zone_id: str,
        overall_score: float,
        category_scores: Dict[str, float],
        confidence: str = "medium",
        data_freshness_hours: float = 1.0
    ):
        """Record an hourly score snapshot."""
        snapshot = ScoreSnapshot(
            timestamp=datetime.now(timezone.utc),
            overall_score=overall_score,
            category_scores=category_scores,
            confidence=confidence,
            data_freshness_hours=data_freshness_hours
        )
        
        self._history[zone_id].append(snapshot)
        
        # Prune old data
        self._prune_old_data(zone_id)
        
        logger.debug(f"Recorded snapshot for {zone_id}: {overall_score}")
    
    async def get_trend(self, zone_id: str) -> Optional[TrendAnalysis]:
        """Get trend analysis for a zone."""
        snapshots = self._history.get(zone_id, [])
        
        if len(snapshots) < 2:
            return None
        
        current = snapshots[-1]
        
        # Calculate averages
        now = datetime.now(timezone.utc)
        
        scores_24h = [
            s.overall_score for s in snapshots
            if now - s.timestamp <= timedelta(hours=24)
        ]
        
        scores_7d = [
            s.overall_score for s in snapshots
            if now - s.timestamp <= timedelta(days=7)
        ]
        
        avg_24h = statistics.mean(scores_24h) if scores_24h else current.overall_score
        avg_7d = statistics.mean(scores_7d) if scores_7d else current.overall_score
        
        # Calculate trend
        trend, strength = self._calculate_trend(scores_24h, scores_7d)
        
        # Check for anomalies
        anomaly, anomaly_reason = self._detect_anomaly(current.overall_score, scores_7d)
        
        return TrendAnalysis(
            zone_id=zone_id,
            current_score=current.overall_score,
            avg_24h=avg_24h,
            avg_7d=avg_7d,
            trend=trend,
            trend_strength=strength,
            anomaly_detected=anomaly,
            anomaly_reason=anomaly_reason
        )
    
    async def get_history(
        self,
        zone_id: str,
        hours: int = 24
    ) -> List[Dict[str, Any]]:
        """Get score history for a zone."""
        snapshots = self._history.get(zone_id, [])
        cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
        
        return [
            {
                "timestamp": s.timestamp.isoformat(),
                "score": s.overall_score,
                "categories": s.category_scores,
                "confidence": s.confidence
            }
            for s in snapshots
            if s.timestamp >= cutoff
        ]
    
    async def get_comparison(
        self,
        zone_ids: List[str],
        hours: int = 24
    ) -> Dict[str, TrendAnalysis]:
        """Compare trends across multiple zones."""
        results = {}
        
        for zone_id in zone_ids:
            trend = await self.get_trend(zone_id)
            if trend:
                results[zone_id] = trend
        
        return results
    
    def get_trend_indicator(self, zone_id: str) -> Dict[str, Any]:
        """Get trend indicator for user display."""
        snapshots = self._history.get(zone_id, [])
        
        if len(snapshots) < 2:
            return {
                "indicator": "stable",
                "symbol": "→",
                "color": "gray",
                "message": "Not enough data for trend"
            }
        
        scores_24h = [
            s.overall_score for s in snapshots
            if datetime.now(timezone.utc) - s.timestamp <= timedelta(hours=24)
        ]
        
        if len(scores_24h) < 2:
            return {
                "indicator": "stable",
                "symbol": "→",
                "color": "gray"
            }
        
        change = scores_24h[-1] - scores_24h[0]
        
        if change > self._trend_threshold:
            return {
                "indicator": "improving",
                "symbol": "↑",
                "color": "green",
                "message": f"Safety improving ({change:+.1f} in 24h)"
            }
        elif change < -self._trend_threshold:
            return {
                "indicator": "declining",
                "symbol": "↓",
                "color": "red",
                "message": f"Safety declining ({change:+.1f} in 24h)"
            }
        else:
            return {
                "indicator": "stable",
                "symbol": "→",
                "color": "gray",
                "message": "Safety stable"
            }
    
    def _calculate_trend(
        self,
        scores_24h: List[float],
        scores_7d: List[float]
    ) -> Tuple[str, float]:
        """Calculate trend direction and strength."""
        if len(scores_24h) < 2:
            return "stable", 0.0
        
        # Linear regression approach
        recent_avg = statistics.mean(scores_24h[-6:]) if len(scores_24h) >= 6 else scores_24h[-1]
        earlier_avg = statistics.mean(scores_24h[:6]) if len(scores_24h) >= 6 else scores_24h[0]
        
        change = recent_avg - earlier_avg
        
        # Calculate strength (normalized 0-1)
        max_possible_change = 20.0  # Calibration
        strength = min(1.0, abs(change) / max_possible_change)
        
        if change > self._trend_threshold:
            return "improving", strength
        elif change < -self._trend_threshold:
            return "declining", strength
        else:
            return "stable", strength
    
    def _detect_anomaly(
        self,
        current: float,
        historical: List[float]
    ) -> Tuple[bool, Optional[str]]:
        """Detect anomalous score changes."""
        if len(historical) < 10:
            return False, None
        
        mean = statistics.mean(historical)
        stdev = statistics.stdev(historical)
        
        if stdev == 0:
            return False, None
        
        z_score = abs(current - mean) / stdev
        
        if z_score > self._anomaly_threshold:
            direction = "higher" if current > mean else "lower"
            return True, f"Score unusually {direction} than historical average (z={z_score:.1f})"
        
        return False, None
    
    def _prune_old_data(self, zone_id: str):
        """Remove data older than max_history_days."""
        cutoff = datetime.now(timezone.utc) - timedelta(days=self.max_history_days)
        
        self._history[zone_id] = [
            s for s in self._history[zone_id]
            if s.timestamp >= cutoff
        ]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get service statistics."""
        total_snapshots = sum(len(v) for v in self._history.values())
        
        return {
            "zones_tracked": len(self._history),
            "total_snapshots": total_snapshots,
            "max_history_days": self.max_history_days
        }
