"""
TravelSafe AI - Alert System (Real News Integration)

Real-time alert system powered by NewsAPI.ai.
"""

from typing import Optional, Dict, Any, List, Set
from datetime import datetime, timezone
import logging
import asyncio
import json

from app.services.news import NewsService

logger = logging.getLogger(__name__)


class AlertSystem:
    """
    Real-time alert system with news integration.
    
    Provides:
    - Real alerts from NewsAPI.ai
    - User subscription management
    - WebSocket broadcasting for live updates
    """
    
    def __init__(self):
        self.news_service = NewsService()
        self.subscriptions: Dict[str, Dict] = {}
        self.active_connections: Set = set()
        self.alert_cache: Dict[str, List[Dict]] = {}
        self.cache_ttl = 300  # 5 minutes
        self.last_cache_update: Dict[str, datetime] = {}
    
    async def get_alerts(
        self,
        latitude: float,
        longitude: float,
        radius_km: float = 50,
        country_code: Optional[str] = None,
        country_name: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get real-time alerts for a location.
        """
        cache_key = f"{country_code or 'global'}_{latitude:.2f}_{longitude:.2f}"
        
        # Check cache
        if cache_key in self.alert_cache:
            last_update = self.last_cache_update.get(cache_key)
            if last_update and (datetime.now(timezone.utc) - last_update).seconds < self.cache_ttl:
                return self.alert_cache[cache_key]
        
        # Fetch real alerts from news service
        alerts = await self.news_service.get_safety_alerts(
            country=country_name,
            limit=10
        )
        
        # Add distance and relevance for location
        for alert in alerts:
            alert["distance_km"] = None  # Would calculate if we had geocoding
            alert["direction"] = ""
        
        # Cache results
        self.alert_cache[cache_key] = alerts
        self.last_cache_update[cache_key] = datetime.now(timezone.utc)
        
        return alerts
    
    async def get_alerts_by_country(
        self,
        country_code: str,
        country_name: str
    ) -> Dict[str, Any]:
        """
        Get comprehensive alert summary for a country.
        """
        summary = await self.news_service.get_country_news_summary(
            country_code=country_code,
            country_name=country_name
        )
        
        return summary
    
    async def subscribe(
        self,
        user_id: str,
        latitude: float,
        longitude: float,
        radius_km: float = 100,
        severity_filter: List[str] = None
    ) -> Dict[str, Any]:
        """
        Subscribe user to alerts for a location.
        """
        self.subscriptions[user_id] = {
            "location": {"lat": latitude, "lng": longitude},
            "radius_km": radius_km,
            "severity_filter": severity_filter or ["critical", "warning", "advisory"],
            "created_at": datetime.now(timezone.utc),
            "active": True
        }
        
        return {
            "subscription_id": user_id,
            "status": "active",
            "location": {"lat": latitude, "lng": longitude},
            "radius_km": radius_km
        }
    
    async def unsubscribe(self, user_id: str) -> bool:
        """Unsubscribe user from alerts."""
        if user_id in self.subscriptions:
            del self.subscriptions[user_id]
            return True
        return False
    
    async def get_subscription(self, user_id: str) -> Optional[Dict]:
        """Get user's subscription details."""
        return self.subscriptions.get(user_id)
    
    async def refresh_alerts(self, country_name: str = None) -> int:
        """
        Refresh alerts cache. Returns count of new alerts.
        """
        alerts = await self.news_service.get_safety_alerts(
            country=country_name,
            limit=20
        )
        
        # Clear old cache
        self.alert_cache.clear()
        self.last_cache_update.clear()
        
        return len(alerts)
    
    async def get_historical_alerts(
        self,
        country_code: Optional[str] = None,
        days: int = 7,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Get historical news/alerts for trend analysis.
        """
        # Get extended news coverage
        news = await self.news_service.get_travel_news(
            country=country_code,
            limit=limit
        )
        
        return news
