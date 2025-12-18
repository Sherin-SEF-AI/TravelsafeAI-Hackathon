"""
TravelSafe AI - Proactive Cultural Guidance

Context-aware proactive guidance triggers and delivery.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, time
from dataclasses import dataclass, field
import logging

from ..search.semantic import CulturalSearchService
from ..models.schema import SeverityLevel

logger = logging.getLogger(__name__)


@dataclass
class GuidanceCard:
    """Proactive guidance card for user display."""
    id: str
    title: str
    summary: str
    severity: SeverityLevel
    icon: str
    action_text: Optional[str] = None
    full_content_id: Optional[str] = None
    dismissable: bool = True
    priority: int = 1  # 1-5, higher = more urgent


@dataclass
class LocationContext:
    """User's current location context."""
    country_code: str
    city: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    poi_type: Optional[str] = None  # religious_site, government, nightlife


@dataclass
class TriggerEvent:
    """Event that triggers proactive guidance."""
    event_type: str  # country_entry, poi_approach, time_change, activity_start
    location: LocationContext
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Dict[str, Any] = field(default_factory=dict)


class ProactiveGuidanceService:
    """
    Context-aware proactive cultural guidance.
    
    Triggers guidance based on:
    - Country/region entry
    - Approaching significant locations
    - Time-based contexts (nightlife, religious times)
    - Planned activities
    """
    
    def __init__(self, search_service: CulturalSearchService):
        self.search = search_service
        
        # Track dismissed cards to avoid annoyance
        # user_id -> set of dismissed card IDs
        self._dismissed: Dict[str, set] = {}
        
        # Recent triggers per user to avoid repeated triggers
        self._recent_triggers: Dict[str, List[TriggerEvent]] = {}
    
    async def on_country_entry(
        self,
        user_id: str,
        country_code: str,
        home_country: Optional[str] = None
    ) -> List[GuidanceCard]:
        """
        Trigger guidance when user enters a new country.
        """
        cards = []
        
        # Get high-priority content for this country
        critical_topics = ["lgbtq_safety", "local_laws", "substance_regulations"]
        
        for topic in critical_topics:
            results = await self.search.search(
                query=f"{topic} important safety",
                country_code=country_code,
                topic_key=topic,
                max_results=1
            )
            
            if results and results[0]["content"]["severity"] in ["danger", "warning"]:
                content = results[0]["content"]
                
                card = GuidanceCard(
                    id=f"entry_{country_code}_{topic}",
                    title=content["title"],
                    summary=content.get("summary", content["content"][:150] + "..."),
                    severity=SeverityLevel(content["severity"]),
                    icon=self._get_topic_icon(topic),
                    action_text="View Full Guidance",
                    full_content_id=content["id"],
                    priority=5 if content["severity"] == "danger" else 4
                )
                
                if not self._is_dismissed(user_id, card.id):
                    cards.append(card)
        
        # Add general etiquette card
        cards.append(GuidanceCard(
            id=f"welcome_{country_code}",
            title=f"Welcome to {country_code}",
            summary="Tap to view essential cultural guidance for your visit.",
            severity=SeverityLevel.INFORMATIONAL,
            icon="🌍",
            action_text="View Cultural Briefing",
            priority=2
        ))
        
        # Sort by priority
        cards.sort(key=lambda c: c.priority, reverse=True)
        
        return cards
    
    async def on_poi_approach(
        self,
        user_id: str,
        country_code: str,
        poi_type: str,
        poi_name: Optional[str] = None
    ) -> List[GuidanceCard]:
        """
        Trigger guidance when approaching a significant POI.
        
        POI types: religious_site, government_building, cultural_site, 
                   nightlife_district, shopping_area
        """
        cards = []
        
        # Map POI types to relevant contexts
        context_queries = {
            "religious_site": ["dress code religious sites", "photography temples", "religious etiquette"],
            "government_building": ["photography government", "security restrictions"],
            "nightlife_district": ["nightlife safety", "alcohol regulations"],
            "cultural_site": ["photography rules", "cultural etiquette"],
        }
        
        queries = context_queries.get(poi_type, ["cultural etiquette"])
        
        for query in queries:
            results = await self.search.search(
                query=query,
                country_code=country_code,
                max_results=1
            )
            
            if results:
                content = results[0]["content"]
                
                card = GuidanceCard(
                    id=f"poi_{poi_type}_{content['topic_key']}",
                    title=self._format_poi_title(poi_type, content["title"]),
                    summary=content.get("summary", content["content"][:100] + "..."),
                    severity=SeverityLevel(content["severity"]),
                    icon=self._get_poi_icon(poi_type),
                    action_text="Learn More",
                    full_content_id=content["id"],
                    priority=3 if content["severity"] in ["danger", "warning"] else 2
                )
                
                if not self._is_dismissed(user_id, card.id):
                    cards.append(card)
        
        return cards
    
    async def on_time_context_change(
        self,
        user_id: str,
        country_code: str,
        local_time: time,
        is_weekend: bool = False
    ) -> List[GuidanceCard]:
        """
        Trigger guidance based on time context.
        """
        cards = []
        
        # Nighttime (after 10pm, before 6am)
        if local_time.hour >= 22 or local_time.hour < 6:
            results = await self.search.search(
                query="nightlife safety nighttime",
                country_code=country_code,
                max_results=1
            )
            
            if results:
                content = results[0]["content"]
                
                cards.append(GuidanceCard(
                    id=f"night_{country_code}",
                    title="Nighttime Safety Tips",
                    summary=content.get("summary", "Stay safe while out at night")[:100],
                    severity=SeverityLevel.ADVISORY,
                    icon="🌙",
                    priority=2
                ))
        
        return cards
    
    async def on_activity_start(
        self,
        user_id: str,
        country_code: str,
        activity_type: str
    ) -> List[GuidanceCard]:
        """
        Trigger guidance when starting a planned activity.
        
        Activity types: business_meeting, temple_visit, beach, dining, shopping
        """
        cards = []
        
        activity_queries = {
            "business_meeting": ["business customs", "business dress code"],
            "temple_visit": ["religious site etiquette", "temple dress code"],
            "beach": ["beach dress code", "swimming attire"],
            "dining": ["dining customs", "tipping"],
            "shopping": ["bargaining", "scam awareness"],
        }
        
        queries = activity_queries.get(activity_type, [activity_type])
        
        for query in queries[:2]:  # Limit to 2 queries per activity
            results = await self.search.search(
                query=query,
                country_code=country_code,
                max_results=1
            )
            
            if results:
                content = results[0]["content"]
                
                cards.append(GuidanceCard(
                    id=f"activity_{activity_type}_{content['topic_key']}",
                    title=f"Before You Go: {content['title']}",
                    summary=content.get("summary", "")[:120],
                    severity=SeverityLevel(content["severity"]),
                    icon=self._get_activity_icon(activity_type),
                    full_content_id=content["id"],
                    priority=2
                ))
        
        return cards
    
    def dismiss_card(self, user_id: str, card_id: str):
        """Mark a card as dismissed for a user."""
        if user_id not in self._dismissed:
            self._dismissed[user_id] = set()
        self._dismissed[user_id].add(card_id)
    
    def _is_dismissed(self, user_id: str, card_id: str) -> bool:
        """Check if user has dismissed a card."""
        return card_id in self._dismissed.get(user_id, set())
    
    def _get_topic_icon(self, topic_key: str) -> str:
        """Get icon for topic."""
        icons = {
            "lgbtq_safety": "🏳️‍🌈",
            "local_laws": "⚖️",
            "substance_regulations": "🚫",
            "dress_code": "👔",
            "religious_observance": "🕌",
            "photography": "📷",
        }
        return icons.get(topic_key, "ℹ️")
    
    def _get_poi_icon(self, poi_type: str) -> str:
        """Get icon for POI type."""
        icons = {
            "religious_site": "🕌",
            "government_building": "🏛️",
            "nightlife_district": "🌙",
            "cultural_site": "🏛️",
            "shopping_area": "🛍️",
        }
        return icons.get(poi_type, "📍")
    
    def _get_activity_icon(self, activity: str) -> str:
        """Get icon for activity."""
        icons = {
            "business_meeting": "💼",
            "temple_visit": "🙏",
            "beach": "🏖️",
            "dining": "🍽️",
            "shopping": "🛍️",
        }
        return icons.get(activity, "📋")
    
    def _format_poi_title(self, poi_type: str, content_title: str) -> str:
        """Format title for POI guidance."""
        poi_names = {
            "religious_site": "At Religious Sites",
            "government_building": "Near Government Buildings",
            "nightlife_district": "In Nightlife Areas",
        }
        prefix = poi_names.get(poi_type, "Here")
        return f"{prefix}: {content_title}"
