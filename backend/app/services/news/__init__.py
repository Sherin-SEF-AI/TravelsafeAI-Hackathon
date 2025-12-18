"""
TravelSafe AI - News Service (Real NewsAPI.ai Integration)

Real-time travel news and alerts from NewsAPI.ai.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging
import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class NewsService:
    """
    Real news service using NewsAPI.ai.
    
    Fetches real-time travel-related news, safety alerts,
    and incident reports for any destination.
    """
    
    def __init__(self):
        self.api_key = settings.newsapi_key
        self.base_url = "https://eventregistry.org/api/v1"
        
    async def get_travel_news(
        self,
        country: Optional[str] = None,
        city: Optional[str] = None,
        keywords: Optional[List[str]] = None,
        limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Fetch travel-related news for a destination.
        """
        if not self.api_key:
            logger.warning("NewsAPI key not configured")
            return []
        
        # Build search query
        search_keywords = keywords or []
        search_keywords.extend(["travel", "safety", "tourism"])
        
        if country:
            search_keywords.append(country)
        if city:
            search_keywords.append(city)
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.base_url}/article/getArticles",
                    json={
                        "apiKey": self.api_key,
                        "keyword": " OR ".join(search_keywords[:5]),
                        "keywordOper": "or",
                        "lang": "eng",
                        "articlesSortBy": "date",
                        "articlesCount": limit,
                        "resultType": "articles",
                        "dataType": ["news"],
                        "dateStart": (datetime.now() - timedelta(days=7)).strftime("%Y-%m-%d"),
                        "dateEnd": datetime.now().strftime("%Y-%m-%d")
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    articles = data.get("articles", {}).get("results", [])
                    
                    return [
                        {
                            "id": article.get("uri", ""),
                            "title": article.get("title", ""),
                            "summary": article.get("body", "")[:300] + "..." if article.get("body") else "",
                            "source": article.get("source", {}).get("title", "Unknown"),
                            "url": article.get("url", ""),
                            "published_at": article.get("dateTime", ""),
                            "image": article.get("image", ""),
                            "relevance": self._calculate_relevance(article, country, city)
                        }
                        for article in articles
                    ]
                else:
                    logger.error(f"NewsAPI error: {response.status_code} - {response.text}")
                    return []
                    
        except Exception as e:
            logger.error(f"Error fetching news: {e}")
            return []
    
    async def get_safety_alerts(
        self,
        country: Optional[str] = None,
        city: Optional[str] = None,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Fetch safety-related alerts and warnings.
        """
        safety_keywords = [
            "travel warning", "travel advisory", "security alert",
            "terrorist attack", "protest", "civil unrest", "natural disaster",
            "earthquake", "tsunami", "hurricane", "flood", "outbreak"
        ]
        
        if country:
            safety_keywords.append(country)
        if city:
            safety_keywords.append(city)
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.base_url}/article/getArticles",
                    json={
                        "apiKey": self.api_key,
                        "keyword": " OR ".join(safety_keywords[:8]),
                        "keywordOper": "or",
                        "lang": "eng",
                        "articlesSortBy": "date",
                        "articlesCount": limit,
                        "resultType": "articles",
                        "dataType": ["news"],
                        "dateStart": (datetime.now() - timedelta(days=3)).strftime("%Y-%m-%d"),
                        "dateEnd": datetime.now().strftime("%Y-%m-%d")
                    }
                )
                
                if response.status_code == 200:
                    data = response.json()
                    articles = data.get("articles", {}).get("results", [])
                    
                    alerts = []
                    for article in articles:
                        severity = self._assess_severity(article)
                        alerts.append({
                            "id": article.get("uri", ""),
                            "type": self._categorize_alert(article),
                            "severity": severity,
                            "title": article.get("title", ""),
                            "description": article.get("body", "")[:200] + "..." if article.get("body") else "",
                            "source": article.get("source", {}).get("title", "Unknown"),
                            "url": article.get("url", ""),
                            "timestamp": article.get("dateTime", ""),
                            "location": {
                                "country": country,
                                "city": city
                            }
                        })
                    
                    return sorted(alerts, key=lambda x: {"critical": 0, "warning": 1, "advisory": 2, "info": 3}.get(x["severity"], 4))
                else:
                    return []
                    
        except Exception as e:
            logger.error(f"Error fetching safety alerts: {e}")
            return []
    
    async def get_country_news_summary(
        self,
        country_code: str,
        country_name: str
    ) -> Dict[str, Any]:
        """
        Get a comprehensive news summary for a country.
        """
        news = await self.get_travel_news(country=country_name, limit=5)
        alerts = await self.get_safety_alerts(country=country_name, limit=3)
        
        # Determine overall sentiment
        alert_count = len([a for a in alerts if a["severity"] in ["critical", "warning"]])
        
        if alert_count >= 2:
            sentiment = "concerning"
        elif alert_count == 1:
            sentiment = "cautious"
        else:
            sentiment = "stable"
        
        return {
            "country_code": country_code,
            "country_name": country_name,
            "sentiment": sentiment,
            "alert_count": len(alerts),
            "recent_news": news[:3],
            "active_alerts": alerts,
            "last_updated": datetime.now(timezone.utc).isoformat()
        }
    
    def _calculate_relevance(
        self,
        article: Dict,
        country: Optional[str],
        city: Optional[str]
    ) -> float:
        """Calculate relevance score for an article."""
        score = 0.5
        
        title = article.get("title", "").lower()
        body = article.get("body", "").lower()
        
        if country and country.lower() in title:
            score += 0.3
        elif country and country.lower() in body:
            score += 0.1
        
        if city and city.lower() in title:
            score += 0.2
        elif city and city.lower() in body:
            score += 0.1
        
        travel_terms = ["travel", "tourist", "tourism", "traveler", "visitor"]
        if any(term in title for term in travel_terms):
            score += 0.2
        
        return min(score, 1.0)
    
    def _assess_severity(self, article: Dict) -> str:
        """Assess the severity of a news article for alerts."""
        title = article.get("title", "").lower()
        body = article.get("body", "").lower()
        text = title + " " + body
        
        critical_keywords = ["death", "killed", "explosion", "attack", "terrorist", "war", "earthquake", "tsunami"]
        warning_keywords = ["warning", "danger", "violence", "protest", "unrest", "riot", "storm", "flood"]
        advisory_keywords = ["advisory", "caution", "alert", "concern", "issue", "problem"]
        
        if any(kw in text for kw in critical_keywords):
            return "critical"
        elif any(kw in text for kw in warning_keywords):
            return "warning"
        elif any(kw in text for kw in advisory_keywords):
            return "advisory"
        else:
            return "info"
    
    def _categorize_alert(self, article: Dict) -> str:
        """Categorize the type of alert."""
        title = article.get("title", "").lower()
        body = article.get("body", "").lower()
        text = title + " " + body
        
        if any(kw in text for kw in ["earthquake", "tsunami", "hurricane", "flood", "storm", "volcano"]):
            return "natural_disaster"
        elif any(kw in text for kw in ["terrorist", "attack", "bomb", "shooting"]):
            return "security"
        elif any(kw in text for kw in ["protest", "riot", "unrest", "demonstration"]):
            return "civil_unrest"
        elif any(kw in text for kw in ["outbreak", "disease", "virus", "epidemic", "pandemic"]):
            return "health"
        elif any(kw in text for kw in ["travel warning", "advisory", "ban"]):
            return "travel_advisory"
        else:
            return "general"
