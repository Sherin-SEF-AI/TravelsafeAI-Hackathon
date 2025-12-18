"""
TravelSafe AI - Celery Application

Background task processing with scheduled jobs.
"""

from celery import Celery
from celery.schedules import crontab

from app.core.config import settings

# Create Celery app
celery_app = Celery(
    "travelsafe",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=[
        "app.workers.tasks.safety_scoring",
        "app.workers.tasks.news_ingestion",
        "app.workers.tasks.alert_generation",
        "app.workers.tasks.check_in_monitor",
        "app.workers.tasks.advisory_sync",
        "app.workers.tasks.incident_pipeline",
    ]
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutes max per task
    worker_prefetch_multiplier=2,
    result_expires=3600,
)

# Beat schedule for periodic tasks
celery_app.conf.beat_schedule = {
    # Ingest news every 15 minutes
    "ingest-news-every-15-min": {
        "task": "app.workers.tasks.news_ingestion.ingest_travel_news",
        "schedule": crontab(minute="*/15"),
    },
    # Recalculate safety scores every hour
    "recalculate-scores-hourly": {
        "task": "app.workers.tasks.safety_scoring.recalculate_all_scores",
        "schedule": crontab(minute=0),
    },
    # Check for missed check-ins every 5 minutes
    "check-ins-monitor": {
        "task": "app.workers.tasks.check_in_monitor.process_missed_check_ins",
        "schedule": crontab(minute="*/5"),
    },
    # Generate alerts from new incidents every 10 minutes
    "generate-alerts": {
        "task": "app.workers.tasks.alert_generation.generate_alerts_from_incidents",
        "schedule": crontab(minute="*/10"),
    },
    # Sync government advisories every hour
    "sync-advisories-hourly": {
        "task": "app.workers.tasks.advisory_sync.sync_all_advisories",
        "schedule": crontab(minute=30),
    },
    # Check for advisory updates hourly
    "check-advisory-updates": {
        "task": "app.workers.tasks.advisory_sync.check_advisory_updates",
        "schedule": crontab(minute=45),
    },
    # Full incident pipeline sync every 2 hours
    "incident-full-sync": {
        "task": "app.workers.tasks.incident_pipeline.run_full_sync",
        "schedule": crontab(minute=0, hour="*/2"),
    },
    # Incremental incident sync every 15 minutes
    "incident-incremental-sync": {
        "task": "app.workers.tasks.incident_pipeline.run_incremental_sync",
        "schedule": crontab(minute="*/15"),
    },
    # News incident monitoring every 15 minutes
    "news-incident-monitor": {
        "task": "app.workers.tasks.incident_pipeline.monitor_news",
        "schedule": crontab(minute="5,20,35,50"),
    },
}
