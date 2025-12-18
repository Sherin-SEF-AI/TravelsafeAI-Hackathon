"""
TravelSafe AI - Social Media Monitoring Integration

Monitors social platforms for real-time safety incident detection.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass
import logging
import re
import hashlib

from ..base import (
    IncidentDataSourceBase, IncidentRecord, IncidentCategory,
    IncidentSeverity, VerificationStatus, SourceType, GeoLocation, SyncState
)

logger = logging.getLogger(__name__)


# Safety keywords for social monitoring
SOCIAL_KEYWORDS = [
    "breaking", "emergency", "shooting", "explosion", "attack",
    "fire", "flood", "earthquake", "tsunami", "evacuation",
    "warning", "danger", "avoid", "stay away", "lockdown",
    "protest", "riot", "clash", "police", "ambulance"
]

# Spam/bot indicators
SPAM_INDICATORS = [
    "follow me", "check my bio", "dm for", "click link",
    "giveaway", "free", "subscribe", "like and share",
    "make money", "crypto", "nft"
]


@dataclass
class SocialPost:
    """Represents a social media post."""
    id: str
    text: str
    author: str
    author_followers: int
    timestamp: datetime
    platform: str
    location: Optional[GeoLocation] = None
    is_verified_account: bool = False
    engagement: int = 0  # likes + retweets/shares
    sentiment_score: float = 0.0  # -1 to 1


class SocialMediaMonitor(IncidentDataSourceBase):
    """
    Social media monitoring for real-time incident detection.
    
    Features:
    - Filtered stream connections
    - Location extraction from geotags and text
    - Spam/bot filtering
    - Sentiment analysis for severity
    """
    
    SOURCE_NAME = "Social Monitor"
    SOURCE_TYPE = SourceType.SOCIAL_MEDIA
    RATE_LIMIT_PER_MINUTE = 60
    
    def __init__(self):
        super().__init__()
        
        # Track processed post IDs for deduplication
        self._processed_ids: set = set()
        
        # Author reputation cache
        self._author_reputation: Dict[str, float] = {}
    
    async def fetch_incidents(
        self,
        since: Optional[datetime] = None,
        until: Optional[datetime] = None,
        bbox: Optional[tuple] = None,
        country_codes: Optional[List[str]] = None,
        keywords: Optional[List[str]] = None
    ) -> List[IncidentRecord]:
        """Fetch and process social media posts for incidents."""
        logger.info(f"[{self.SOURCE_NAME}] Monitoring social feeds")
        
        # Get posts (in production, this would connect to streaming APIs)
        posts = await self._fetch_posts(
            keywords=keywords or SOCIAL_KEYWORDS,
            since=since,
            bbox=bbox
        )
        
        # Filter spam and bots
        filtered = [p for p in posts if not self._is_spam_or_bot(p)]
        
        # Process into incidents
        incidents = []
        for post in filtered:
            incident = self._process_post(post)
            if incident:
                incidents.append(incident)
        
        logger.info(f"[{self.SOURCE_NAME}] Extracted {len(incidents)} incidents from {len(posts)} posts")
        
        return incidents
    
    async def fetch_incremental(self) -> List[IncidentRecord]:
        """Fetch new posts since last check."""
        since = None
        
        if self._last_sync:
            since = self._last_sync.last_sync_time
        else:
            since = datetime.now(timezone.utc) - timedelta(hours=1)
        
        incidents = await self.fetch_incidents(since=since)
        
        self._last_sync = SyncState(
            source_name=self.SOURCE_NAME,
            last_sync_time=datetime.now(timezone.utc),
            records_synced=len(incidents)
        )
        
        return incidents
    
    async def _fetch_posts(
        self,
        keywords: List[str],
        since: Optional[datetime],
        bbox: Optional[tuple]
    ) -> List[SocialPost]:
        """
        Fetch social media posts.
        
        In production, this would:
        - Connect to Twitter/X Filtered Stream API
        - Use Reddit API for location-based subreddits
        - Monitor Telegram channels
        - etc.
        """
        # Return sample data for demo
        return self._get_sample_posts()
    
    def _is_spam_or_bot(self, post: SocialPost) -> bool:
        """Detect spam and bot posts."""
        text_lower = post.text.lower()
        
        # Check spam indicators
        if any(spam in text_lower for spam in SPAM_INDICATORS):
            return True
        
        # Bot patterns
        if post.author_followers < 10 and post.engagement == 0:
            return True
        
        # Excessive hashtags
        hashtag_count = len(re.findall(r'#\w+', post.text))
        if hashtag_count > 10:
            return True
        
        # URL spam
        url_count = len(re.findall(r'https?://', post.text))
        if url_count > 3:
            return True
        
        return False
    
    def _process_post(self, post: SocialPost) -> Optional[IncidentRecord]:
        """Process social post into incident record."""
        # Detect incident type
        category = self._detect_category(post.text)
        if not category:
            return None
        
        # Check for duplicate
        if post.id in self._processed_ids:
            return None
        self._processed_ids.add(post.id)
        
        # Limit processed IDs cache
        if len(self._processed_ids) > 50000:
            self._processed_ids = set(list(self._processed_ids)[-25000:])
        
        # Extract/use location
        location = post.location or self._extract_location_from_text(post.text)
        
        # Calculate confidence
        confidence = self._calculate_confidence(post)
        
        # Assess severity from sentiment
        severity = self._assess_severity_from_sentiment(category, post.sentiment_score, post.text)
        
        return IncidentRecord(
            id=f"social_{post.platform}_{post.id}",
            category=category,
            severity=severity,
            title=self._generate_title(category, location),
            description=post.text[:500],
            location=location,
            incident_time=post.timestamp,
            source_type=self.SOURCE_TYPE,
            source_name=f"{post.platform} ({post.author})",
            source_id=post.id,
            verification_status=VerificationStatus.UNVERIFIED,
            confidence_score=confidence,
            tags=[post.platform, category.value]
        )
    
    def _detect_category(self, text: str) -> Optional[IncidentCategory]:
        """Detect incident category from post text."""
        text_lower = text.lower()
        
        # Priority keywords
        if any(kw in text_lower for kw in ["shooting", "gunfire", "gunshot"]):
            return IncidentCategory.SHOOTING
        if any(kw in text_lower for kw in ["explosion", "blast", "bomb"]):
            return IncidentCategory.EXPLOSION
        if any(kw in text_lower for kw in ["earthquake", "quake"]):
            return IncidentCategory.NATURAL_DISASTER
        if any(kw in text_lower for kw in ["flood", "flooding"]):
            return IncidentCategory.NATURAL_DISASTER
        if any(kw in text_lower for kw in ["fire", "burning", "flames"]):
            return IncidentCategory.NATURAL_DISASTER
        if any(kw in text_lower for kw in ["protest", "demonstration"]):
            return IncidentCategory.PROTEST
        if any(kw in text_lower for kw in ["riot", "clash", "violence"]):
            return IncidentCategory.RIOT
        if any(kw in text_lower for kw in ["attack", "stabbing", "assault"]):
            return IncidentCategory.VIOLENT_CRIME
        
        return None
    
    def _extract_location_from_text(self, text: str) -> Optional[GeoLocation]:
        """Extract location from post text."""
        # Simple location patterns
        patterns = [
            r"(?:in|at|near)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)",
            r"#([A-Z][a-z]+(?:[A-Z][a-z]+)*)",  # Hashtag locations
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return GeoLocation(
                    latitude=0.0,
                    longitude=0.0,
                    city=match.group(1)
                )
        
        return None
    
    def _calculate_confidence(self, post: SocialPost) -> float:
        """Calculate confidence score for post."""
        score = 0.3  # Base for social media
        
        # Verified account boost
        if post.is_verified_account:
            score += 0.3
        
        # Follower count boost
        if post.author_followers > 10000:
            score += 0.15
        elif post.author_followers > 1000:
            score += 0.1
        
        # Engagement boost
        if post.engagement > 100:
            score += 0.1
        
        # Author reputation
        reputation = self._author_reputation.get(post.author, 0.5)
        score += reputation * 0.15
        
        return min(0.8, score)  # Cap at 0.8 for social
    
    def _assess_severity_from_sentiment(
        self,
        category: IncidentCategory,
        sentiment: float,
        text: str
    ) -> IncidentSeverity:
        """Assess severity using sentiment analysis."""
        base_severity = self._assess_severity(category, description=text)
        
        # Very negative sentiment increases severity
        if sentiment < -0.5:
            if base_severity.value < 5:
                return IncidentSeverity(base_severity.value + 1)
        
        # Check urgency words
        urgency_words = ["emergency", "urgent", "help", "danger", "run", "evacuate"]
        if any(word in text.lower() for word in urgency_words):
            if base_severity.value < 4:
                return IncidentSeverity(base_severity.value + 1)
        
        return base_severity
    
    def _generate_title(self, category: IncidentCategory, location: Optional[GeoLocation]) -> str:
        """Generate title for incident."""
        location_str = location.city if location else "Unknown location"
        return f"Social Report: {category.value.replace('_', ' ').title()} near {location_str}"
    
    def _map_category(self, source_category: str) -> IncidentCategory:
        """Map source category."""
        return IncidentCategory.OTHER
    
    def _parse_response(self, data: Any) -> List[IncidentRecord]:
        """Parse response."""
        return []
    
    def _get_sample_posts(self) -> List[SocialPost]:
        """Sample social posts for demo."""
        return [
            SocialPost(
                id="tweet_001",
                text="BREAKING: Large fire reported near downtown Sydney. Multiple fire trucks responding. Stay away from George Street area #Sydney #Fire",
                author="@SydneyNews",
                author_followers=50000,
                timestamp=datetime.now(timezone.utc) - timedelta(minutes=15),
                platform="twitter",
                is_verified_account=True,
                engagement=250,
                sentiment_score=-0.6
            ),
            SocialPost(
                id="tweet_002",
                text="Just witnessed a protest turning violent in central Bangkok. Police using water cannons. #Bangkok #Protest",
                author="@TravelerInAsia",
                author_followers=2500,
                timestamp=datetime.now(timezone.utc) - timedelta(minutes=30),
                platform="twitter",
                is_verified_account=False,
                engagement=45,
                sentiment_score=-0.4
            ),
            SocialPost(
                id="reddit_001",
                text="Earthquake just felt in Tokyo! Building shook for about 10 seconds. Everyone okay in Shibuya?",
                author="u/tokyo_expat",
                author_followers=500,
                timestamp=datetime.now(timezone.utc) - timedelta(minutes=5),
                platform="reddit",
                location=GeoLocation(35.6762, 139.6503, city="Tokyo", country_code="JP"),
                engagement=120,
                sentiment_score=-0.3
            )
        ]
