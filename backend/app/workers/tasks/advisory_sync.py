"""
TravelSafe AI - Advisory Scheduled Jobs

Celery tasks for periodic advisory updates.
"""

from datetime import datetime, timezone, timedelta
import logging

from app.workers import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(name="app.workers.tasks.advisory_sync.sync_all_advisories")
def sync_all_advisories():
    """
    Periodic task to sync all advisory sources.
    Runs every hour.
    """
    import asyncio
    return asyncio.run(_sync_advisories_async())


async def _sync_advisories_async():
    """Async implementation of advisory sync."""
    from app.integrations.advisories.aggregator import AdvisoryAggregationService
    
    logger.info("Starting advisory synchronization...")
    start_time = datetime.now(timezone.utc)
    
    try:
        service = AdvisoryAggregationService()
        
        # Fetch all advisories (bypass cache)
        aggregated = await service.fetch_all_aggregated(use_cache=False)
        
        # Get service stats
        stats = service.get_stats()
        
        # Close connections
        await service.close()
        
        elapsed = (datetime.now(timezone.utc) - start_time).total_seconds()
        
        logger.info(f"Advisory sync complete: {len(aggregated)} countries in {elapsed:.2f}s")
        
        return {
            "status": "success",
            "countries_synced": len(aggregated),
            "elapsed_seconds": elapsed,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "source_stats": stats.get("sources", {})
        }
        
    except Exception as e:
        logger.error(f"Advisory sync failed: {e}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }


@celery_app.task(name="app.workers.tasks.advisory_sync.check_advisory_updates")
def check_advisory_updates():
    """
    Check for advisory updates and generate alerts.
    Runs every hour.
    """
    import asyncio
    return asyncio.run(_check_updates_async())


async def _check_updates_async():
    """Async implementation of update checking."""
    from app.integrations.advisories.aggregator import AdvisoryAggregationService
    
    logger.info("Checking for advisory updates...")
    
    try:
        service = AdvisoryAggregationService()
        
        # Check for updates in the last hour
        since = datetime.now(timezone.utc) - timedelta(hours=1)
        updated = await service.check_for_updates(since)
        
        # Process updates
        alerts_generated = 0
        elevated_destinations = []
        
        for advisory in updated:
            # Check if risk level increased
            if advisory.composite_risk_category.value >= 3:  # Level 3 or 4
                elevated_destinations.append({
                    "country_code": advisory.target_country_code,
                    "country_name": advisory.target_country_name,
                    "risk_level": advisory.composite_risk_category.value,
                    "sources": advisory.sources
                })
                alerts_generated += 1
                
                logger.warning(
                    f"ELEVATED ADVISORY: {advisory.target_country_name} "
                    f"at Level {advisory.composite_risk_category.value}"
                )
        
        await service.close()
        
        logger.info(f"Update check complete: {len(updated)} updates, {alerts_generated} alerts")
        
        return {
            "status": "success",
            "updates_found": len(updated),
            "alerts_generated": alerts_generated,
            "elevated_destinations": elevated_destinations,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
    except Exception as e:
        logger.error(f"Update check failed: {e}")
        return {
            "status": "error",
            "error": str(e),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }


@celery_app.task(name="app.workers.tasks.advisory_sync.alert_users_for_elevated_destinations")
def alert_users_for_elevated_destinations(country_code: str, new_level: int):
    """
    Send alerts to users with trips to a newly elevated destination.
    """
    logger.info(f"Generating alerts for users with trips to {country_code} (Level {new_level})")
    
    # In production, this would:
    # 1. Query database for users with upcoming trips to country_code
    # 2. Check each user's notification preferences
    # 3. Send appropriate alerts (push, email, SMS)
    
    return {
        "country_code": country_code,
        "new_level": new_level,
        "users_alerted": 0,  # Would be actual count
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
