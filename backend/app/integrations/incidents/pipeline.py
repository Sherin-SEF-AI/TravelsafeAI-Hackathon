"""
TravelSafe AI - Incident Data Pipeline Orchestrator

Manages data ingestion from all incident sources with:
- Scheduled fetching
- Rate limit management
- Database transactions
- Metric logging
- Failure alerting
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
import logging
import asyncio

from .base import IncidentRecord, IncidentDataSourceBase, SyncState
from .acled import ACLEDIntegration
from .city_data import NYCCrimeDataIntegration, LondonCrimeDataIntegration
from .news.detector import NewsIncidentDetector
from .social.monitor import SocialMediaMonitor
from .correlation import IncidentCorrelationEngine, CorrelatedIncident
from .verification import VerificationWorkflow

logger = logging.getLogger(__name__)


@dataclass
class PipelineMetrics:
    """Metrics for pipeline monitoring."""
    run_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    
    # Source metrics
    sources_processed: int = 0
    sources_failed: int = 0
    source_errors: List[Dict[str, str]] = field(default_factory=list)
    
    # Incident metrics
    total_fetched: int = 0
    total_new: int = 0
    total_correlated: int = 0
    total_verified: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "run_id": self.run_id,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "duration_seconds": (self.end_time - self.start_time).total_seconds() if self.end_time else None,
            "sources_processed": self.sources_processed,
            "sources_failed": self.sources_failed,
            "total_fetched": self.total_fetched,
            "total_new": self.total_new,
            "total_correlated": self.total_correlated,
            "errors": self.source_errors
        }


@dataclass
class SourceConfig:
    """Configuration for an incident source."""
    name: str
    enabled: bool = True
    fetch_interval_minutes: int = 30
    priority: int = 1  # 1 = highest
    last_fetch: Optional[datetime] = None
    

class IncidentPipelineOrchestrator:
    """
    Orchestrates incident data ingestion from all sources.
    
    Features:
    - Source scheduling with configurable intervals
    - Parallel fetching with rate limit awareness
    - Automatic correlation and verification
    - Comprehensive metrics and logging
    - Failure alerting
    """
    
    def __init__(
        self,
        news_api_key: str = "",
        acled_api_key: str = "",
        acled_email: str = ""
    ):
        # Initialize sources
        self.sources: Dict[str, IncidentDataSourceBase] = {
            "acled": ACLEDIntegration(api_key=acled_api_key, email=acled_email),
            "nyc": NYCCrimeDataIntegration(),
            "london": LondonCrimeDataIntegration(),
            "news": NewsIncidentDetector(news_api_key=news_api_key),
            "social": SocialMediaMonitor(),
        }
        
        # Source configurations
        self.configs: Dict[str, SourceConfig] = {
            "acled": SourceConfig(name="ACLED", fetch_interval_minutes=60, priority=1),
            "nyc": SourceConfig(name="NYC Crime", fetch_interval_minutes=30, priority=2),
            "london": SourceConfig(name="London Crime", fetch_interval_minutes=30, priority=2),
            "news": SourceConfig(name="News Monitor", fetch_interval_minutes=15, priority=1),
            "social": SourceConfig(name="Social Media", fetch_interval_minutes=10, priority=3),
        }
        
        # Correlation and verification
        self.correlator = IncidentCorrelationEngine()
        self.verifier = VerificationWorkflow()
        
        # Metrics history
        self._metrics_history: List[PipelineMetrics] = []
        
        # Processing state
        self._is_running = False
        self._last_full_sync: Optional[datetime] = None
        
        # Alert callbacks
        self._failure_callbacks: List[callable] = []
    
    async def close(self):
        """Close all source connections."""
        for source in self.sources.values():
            await source.close()
    
    def register_failure_callback(self, callback: callable):
        """Register callback for failure alerts."""
        self._failure_callbacks.append(callback)
    
    async def run_full_pipeline(self) -> PipelineMetrics:
        """
        Run complete data ingestion pipeline.
        
        1. Fetch from all enabled sources
        2. Correlate incidents
        3. Apply verification
        4. Log metrics
        """
        import uuid
        
        metrics = PipelineMetrics(
            run_id=str(uuid.uuid4())[:8],
            start_time=datetime.now(timezone.utc)
        )
        
        logger.info(f"[Pipeline {metrics.run_id}] Starting full pipeline run")
        self._is_running = True
        
        try:
            # Fetch from all sources
            all_incidents = await self._fetch_all_sources(metrics)
            
            # Correlate
            correlated = self.correlator.correlate(all_incidents)
            metrics.total_correlated = len(correlated)
            
            # Verify
            verified = 0
            for corr in correlated:
                self.verifier.process_correlated(corr)
                if corr.verification_status.value in ["verified", "corroborated"]:
                    verified += 1
            
            metrics.total_verified = verified
            
            logger.info(f"[Pipeline {metrics.run_id}] Correlated {len(correlated)} incidents, {verified} verified")
            
        except Exception as e:
            logger.error(f"[Pipeline {metrics.run_id}] Pipeline error: {e}")
            metrics.source_errors.append({"source": "pipeline", "error": str(e)})
            await self._handle_failure("Pipeline", str(e))
        
        finally:
            self._is_running = False
            metrics.end_time = datetime.now(timezone.utc)
            self._metrics_history.append(metrics)
            self._last_full_sync = metrics.end_time
            
            # Log summary
            logger.info(f"[Pipeline {metrics.run_id}] Complete: {metrics.total_fetched} fetched, {metrics.total_correlated} correlated, {metrics.sources_failed} failures")
        
        return metrics
    
    async def run_incremental(self) -> PipelineMetrics:
        """Run incremental sync (only sources due for update)."""
        import uuid
        
        metrics = PipelineMetrics(
            run_id=str(uuid.uuid4())[:8],
            start_time=datetime.now(timezone.utc)
        )
        
        logger.info(f"[Pipeline {metrics.run_id}] Starting incremental sync")
        
        now = datetime.now(timezone.utc)
        sources_to_fetch = []
        
        for name, config in self.configs.items():
            if not config.enabled:
                continue
            
            if config.last_fetch is None:
                sources_to_fetch.append(name)
            else:
                time_since = (now - config.last_fetch).total_seconds() / 60
                if time_since >= config.fetch_interval_minutes:
                    sources_to_fetch.append(name)
        
        # Sort by priority
        sources_to_fetch.sort(key=lambda n: self.configs[n].priority)
        
        all_incidents = []
        
        for source_name in sources_to_fetch:
            incidents = await self._fetch_source(source_name, metrics)
            all_incidents.extend(incidents)
            self.configs[source_name].last_fetch = now
        
        # Correlate and verify
        if all_incidents:
            correlated = self.correlator.correlate(all_incidents)
            metrics.total_correlated = len(correlated)
            
            for corr in correlated:
                self.verifier.process_correlated(corr)
        
        metrics.end_time = datetime.now(timezone.utc)
        self._metrics_history.append(metrics)
        
        return metrics
    
    async def _fetch_all_sources(self, metrics: PipelineMetrics) -> List[IncidentRecord]:
        """Fetch from all enabled sources in parallel."""
        all_incidents = []
        
        # Create tasks for each enabled source
        tasks = []
        for name, config in self.configs.items():
            if config.enabled:
                tasks.append(self._fetch_source_with_timeout(name, metrics))
        
        # Run in parallel
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, Exception):
                continue
            if isinstance(result, list):
                all_incidents.extend(result)
        
        return all_incidents
    
    async def _fetch_source_with_timeout(
        self,
        source_name: str,
        metrics: PipelineMetrics,
        timeout: int = 120
    ) -> List[IncidentRecord]:
        """Fetch from source with timeout."""
        try:
            return await asyncio.wait_for(
                self._fetch_source(source_name, metrics),
                timeout=timeout
            )
        except asyncio.TimeoutError:
            logger.error(f"[{source_name}] Fetch timeout")
            metrics.sources_failed += 1
            metrics.source_errors.append({"source": source_name, "error": "timeout"})
            return []
    
    async def _fetch_source(
        self,
        source_name: str,
        metrics: PipelineMetrics
    ) -> List[IncidentRecord]:
        """Fetch incidents from a single source."""
        source = self.sources.get(source_name)
        
        if not source:
            return []
        
        try:
            logger.info(f"[{source_name}] Fetching...")
            
            incidents = await source.fetch_incremental()
            
            metrics.sources_processed += 1
            metrics.total_fetched += len(incidents)
            
            logger.info(f"[{source_name}] Fetched {len(incidents)} incidents")
            
            return incidents
            
        except Exception as e:
            logger.error(f"[{source_name}] Fetch error: {e}")
            metrics.sources_failed += 1
            metrics.source_errors.append({"source": source_name, "error": str(e)})
            await self._handle_failure(source_name, str(e))
            return []
    
    async def _handle_failure(self, source: str, error: str):
        """Handle source failure with alerting."""
        alert = {
            "source": source,
            "error": error,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        for callback in self._failure_callbacks:
            try:
                await callback(alert)
            except Exception as e:
                logger.error(f"Failure callback error: {e}")
    
    def get_source_stats(self) -> Dict[str, Any]:
        """Get statistics for all sources."""
        stats = {}
        
        for name, source in self.sources.items():
            stats[name] = {
                **source.get_stats(),
                "config": {
                    "enabled": self.configs[name].enabled,
                    "interval_minutes": self.configs[name].fetch_interval_minutes,
                    "last_fetch": self.configs[name].last_fetch.isoformat() if self.configs[name].last_fetch else None
                }
            }
        
        return stats
    
    def get_pipeline_stats(self) -> Dict[str, Any]:
        """Get overall pipeline statistics."""
        recent = self._metrics_history[-10:] if self._metrics_history else []
        
        return {
            "is_running": self._is_running,
            "last_full_sync": self._last_full_sync.isoformat() if self._last_full_sync else None,
            "total_runs": len(self._metrics_history),
            "recent_runs": [m.to_dict() for m in recent],
            "verification_stats": self.verifier.get_stats(),
            "sources": self.get_source_stats()
        }
