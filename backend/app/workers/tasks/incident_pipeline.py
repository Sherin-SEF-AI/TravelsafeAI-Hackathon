"""
TravelSafe AI - Incident Pipeline Celery Tasks

Scheduled tasks for incident data ingestion.
"""

from datetime import datetime, timezone
import logging

from app.workers import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.workers.tasks.incident_pipeline.run_full_sync")
def run_full_sync():
    """
    Full sync of all incident sources.
    Runs every 2 hours.
    """
    import asyncio
    return asyncio.run(_full_sync_async())


async def _full_sync_async():
    """Async full sync implementation."""
    from app.integrations.incidents.pipeline import IncidentPipelineOrchestrator
    from app.core.config import settings
    
    logger.info("Starting full incident pipeline sync...")
    
    try:
        pipeline = IncidentPipelineOrchestrator(
            news_api_key=getattr(settings, 'newsapi_key', ''),
        )
        
        metrics = await pipeline.run_full_pipeline()
        
        await pipeline.close()
        
        logger.info(f"Full sync complete: {metrics.total_fetched} incidents")
        
        return metrics.to_dict()
        
    except Exception as e:
        logger.error(f"Full sync failed: {e}")
        return {"status": "error", "error": str(e)}


@celery_app.task(name="app.workers.tasks.incident_pipeline.run_incremental_sync")
def run_incremental_sync():
    """
    Incremental sync of sources due for update.
    Runs every 15 minutes.
    """
    import asyncio
    return asyncio.run(_incremental_sync_async())


async def _incremental_sync_async():
    """Async incremental sync implementation."""
    from app.integrations.incidents.pipeline import IncidentPipelineOrchestrator
    from app.core.config import settings
    
    logger.info("Starting incremental incident sync...")
    
    try:
        pipeline = IncidentPipelineOrchestrator(
            news_api_key=getattr(settings, 'newsapi_key', ''),
        )
        
        metrics = await pipeline.run_incremental()
        
        await pipeline.close()
        
        logger.info(f"Incremental sync: {metrics.total_fetched} incidents, {metrics.total_correlated} correlated")
        
        return metrics.to_dict()
        
    except Exception as e:
        logger.error(f"Incremental sync failed: {e}")
        return {"status": "error", "error": str(e)}


@celery_app.task(name="app.workers.tasks.incident_pipeline.fetch_conflict_data")
def fetch_conflict_data():
    """
    Fetch ACLED conflict data.
    Runs every hour.
    """
    import asyncio
    return asyncio.run(_fetch_acled_async())


async def _fetch_acled_async():
    """Fetch ACLED data."""
    from app.integrations.incidents.acled import ACLEDIntegration
    
    logger.info("Fetching ACLED conflict data...")
    
    try:
        acled = ACLEDIntegration()
        incidents = await acled.fetch_incremental()
        await acled.close()
        
        return {
            "status": "success",
            "incidents": len(incidents),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"ACLED fetch failed: {e}")
        return {"status": "error", "error": str(e)}


@celery_app.task(name="app.workers.tasks.incident_pipeline.fetch_city_crime")
def fetch_city_crime(city: str = "all"):
    """
    Fetch city crime data.
    """
    import asyncio
    return asyncio.run(_fetch_city_async(city))


async def _fetch_city_async(city: str):
    """Fetch city crime data."""
    from app.integrations.incidents.city_data import (
        NYCCrimeDataIntegration,
        LondonCrimeDataIntegration
    )
    
    sources = {
        "nyc": NYCCrimeDataIntegration,
        "london": LondonCrimeDataIntegration,
    }
    
    results = {}
    
    cities = sources.keys() if city == "all" else [city]
    
    for city_name in cities:
        if city_name not in sources:
            continue
            
        try:
            source = sources[city_name]()
            incidents = await source.fetch_incremental()
            await source.close()
            
            results[city_name] = {"incidents": len(incidents), "status": "success"}
            
        except Exception as e:
            logger.error(f"City {city_name} fetch failed: {e}")
            results[city_name] = {"status": "error", "error": str(e)}
    
    return results


@celery_app.task(name="app.workers.tasks.incident_pipeline.monitor_news")
def monitor_news():
    """
    Monitor news for safety incidents.
    Runs every 15 minutes.
    """
    import asyncio
    return asyncio.run(_monitor_news_async())


async def _monitor_news_async():
    """Monitor news sources."""
    from app.integrations.incidents.news.detector import NewsIncidentDetector
    from app.core.config import settings
    
    logger.info("Monitoring news for safety incidents...")
    
    try:
        detector = NewsIncidentDetector(news_api_key=getattr(settings, 'newsapi_key', ''))
        incidents = await detector.fetch_incremental()
        await detector.close()
        
        logger.info(f"News monitoring: {len(incidents)} incidents detected")
        
        return {
            "status": "success",
            "incidents": len(incidents),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"News monitoring failed: {e}")
        return {"status": "error", "error": str(e)}
