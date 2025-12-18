"""
TravelSafe AI - News Ingestion Worker

Background task to fetch real-time news from NewsAPI.ai.
"""

import logging
from datetime import datetime, timezone, timedelta
import httpx

from app.workers import celery_app
from app.core.config import settings

logger = logging.getLogger(__name__)


@celery_app.task(name="app.workers.tasks.news_ingestion.ingest_travel_news")
def ingest_travel_news():
    """
    Periodic task to ingest travel-related news from NewsAPI.ai.
    Runs every 15 minutes.
    """
    import asyncio
    return asyncio.run(_ingest_news_async())


async def _ingest_news_async():
    """Async implementation of news ingestion."""
    if not settings.newsapi_key:
        logger.warning("NewsAPI key not configured, skipping news ingestion")
        return {"status": "skipped", "reason": "no_api_key"}
    
    base_url = "https://eventregistry.org/api/v1"
    
    # Keywords for travel safety news
    safety_keywords = [
        "travel warning", "travel advisory", "tourist safety",
        "terrorism", "natural disaster", "civil unrest",
        "travel ban", "embassy alert"
    ]
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{base_url}/article/getArticles",
                json={
                    "apiKey": settings.newsapi_key,
                    "keyword": " OR ".join(safety_keywords),
                    "keywordOper": "or",
                    "lang": "eng",
                    "articlesSortBy": "date",
                    "articlesCount": 50,
                    "resultType": "articles",
                    "dataType": ["news"],
                    "dateStart": (datetime.now() - timedelta(hours=1)).strftime("%Y-%m-%d"),
                    "dateEnd": datetime.now().strftime("%Y-%m-%d")
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                articles = data.get("articles", {}).get("results", [])
                
                # Process and store articles
                processed = 0
                for article in articles:
                    try:
                        await _process_news_article(article)
                        processed += 1
                    except Exception as e:
                        logger.error(f"Error processing article: {e}")
                
                logger.info(f"Ingested {processed} news articles")
                return {
                    "status": "success",
                    "articles_processed": processed,
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
            else:
                logger.error(f"NewsAPI error: {response.status_code}")
                return {"status": "error", "code": response.status_code}
                
    except Exception as e:
        logger.error(f"News ingestion error: {e}")
        return {"status": "error", "message": str(e)}


async def _process_news_article(article: dict):
    """Process a single news article and store as incident if relevant."""
    title = article.get("title", "")
    body = article.get("body", "")
    
    # Determine if this is a safety-relevant article
    severity = _assess_article_severity(title, body)
    
    if severity >= 2:  # Only store significant incidents
        # In production, this would store to database
        incident_data = {
            "title": title,
            "description": body[:500] if body else "",
            "source_url": article.get("url", ""),
            "source_type": "news",
            "severity": severity,
            "incident_type": _categorize_incident(title, body),
            "timestamp": article.get("dateTime"),
        }
        
        logger.info(f"Processed safety incident: {title[:100]}")
        return incident_data
    
    return None


def _assess_article_severity(title: str, body: str) -> int:
    """Assess severity of a news article (1-5)."""
    text = f"{title} {body}".lower()
    
    critical_keywords = ["death", "killed", "casualties", "explosion", "terrorist attack"]
    high_keywords = ["warning", "evacuate", "danger", "violence", "armed"]
    medium_keywords = ["protest", "unrest", "strike", "advisory", "alert"]
    
    if any(kw in text for kw in critical_keywords):
        return 5
    elif any(kw in text for kw in high_keywords):
        return 4
    elif any(kw in text for kw in medium_keywords):
        return 3
    else:
        return 2


def _categorize_incident(title: str, body: str) -> str:
    """Categorize incident type from news content."""
    text = f"{title} {body}".lower()
    
    if any(kw in text for kw in ["earthquake", "tsunami", "hurricane", "flood"]):
        return "natural_disaster"
    elif any(kw in text for kw in ["terrorist", "bomb", "attack", "shooting"]):
        return "terrorism"
    elif any(kw in text for kw in ["protest", "riot", "demonstration"]):
        return "civil_unrest"
    elif any(kw in text for kw in ["disease", "outbreak", "virus"]):
        return "health_hazard"
    else:
        return "other"
