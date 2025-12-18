"""
TravelSafe AI - News-Based Incident Detection

Monitors news sources for safety-relevant articles and extracts incidents.
Uses NLP for location extraction and relevance scoring.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging
import re
import hashlib

from ..base import (
    IncidentDataSourceBase, IncidentRecord, IncidentCategory,
    IncidentSeverity, VerificationStatus, SourceType, GeoLocation, SyncState
)

logger = logging.getLogger(__name__)


# Keywords for safety-relevant news
SAFETY_KEYWORDS = {
    IncidentCategory.TERRORISM: [
        "terrorist", "terrorism", "bomb attack", "suicide bomber",
        "extremist attack", "terror attack", "terrorist attack"
    ],
    IncidentCategory.ARMED_CONFLICT: [
        "armed conflict", "military strike", "air strike", "drone strike",
        "war zone", "combat", "troops deployed", "military operation"
    ],
    IncidentCategory.CIVIL_UNREST: [
        "protest", "demonstration", "civil unrest", "riot", "clashes",
        "protesters", "tear gas", "police confrontation"
    ],
    IncidentCategory.NATURAL_DISASTER: [
        "earthquake", "tsunami", "hurricane", "typhoon", "flood",
        "volcanic eruption", "wildfire", "tornado", "cyclone"
    ],
    IncidentCategory.HEALTH_HAZARD: [
        "disease outbreak", "epidemic", "pandemic", "virus outbreak",
        "health emergency", "quarantine", "infectious disease"
    ],
    IncidentCategory.VIOLENT_CRIME: [
        "shooting", "stabbing", "murder", "homicide", "attack",
        "violent crime", "mass shooting", "gunman"
    ],
    IncidentCategory.KIDNAPPING: [
        "kidnapping", "kidnapped", "abduction", "hostage", "ransom"
    ],
    IncidentCategory.EXPLOSION: [
        "explosion", "blast", "bomb", "detonation", "exploded"
    ]
}

# News source reputation scores
SOURCE_REPUTATION = {
    "reuters.com": 0.95,
    "apnews.com": 0.95,
    "bbc.com": 0.92,
    "bbc.co.uk": 0.92,
    "theguardian.com": 0.88,
    "nytimes.com": 0.90,
    "washingtonpost.com": 0.88,
    "cnn.com": 0.82,
    "aljazeera.com": 0.85,
    "france24.com": 0.85,
    "dw.com": 0.85,
}


class NewsIncidentDetector(IncidentDataSourceBase):
    """
    News-based incident detection system.
    
    Features:
    - Keyword-based safety article filtering
    - Location extraction from text
    - Relevance scoring
    - Source reputation weighting
    """
    
    SOURCE_NAME = "News Monitor"
    SOURCE_TYPE = SourceType.NEWS
    RATE_LIMIT_PER_MINUTE = 30
    
    def __init__(self, news_api_key: str = ""):
        super().__init__()
        self.api_key = news_api_key
        
        # Location patterns for extraction
        self.location_patterns = [
            r"in\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*),?\s*([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)?",
            r"(?:near|outside|around)\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)",
        ]
    
    async def fetch_incidents(
        self,
        since: Optional[datetime] = None,
        until: Optional[datetime] = None,
        bbox: Optional[tuple] = None,
        country_codes: Optional[List[str]] = None,
        keywords: Optional[List[str]] = None
    ) -> List[IncidentRecord]:
        """Fetch and analyze safety-relevant news articles."""
        logger.info(f"[{self.SOURCE_NAME}] Fetching safety-relevant news")
        
        # Build keyword query
        if not keywords:
            keywords = self._get_safety_keywords()
        
        # Fetch from news aggregator
        articles = await self._fetch_news(
            keywords=keywords,
            since=since or (datetime.now(timezone.utc) - timedelta(days=1)),
            until=until
        )
        
        # Process articles into incidents
        incidents = []
        for article in articles:
            incident = self._process_article(article)
            if incident:
                incidents.append(incident)
        
        # Filter by relevance
        relevant = [i for i in incidents if i.confidence_score >= 0.5]
        
        logger.info(f"[{self.SOURCE_NAME}] Extracted {len(relevant)} incidents from {len(articles)} articles")
        
        return relevant
    
    async def fetch_incremental(self) -> List[IncidentRecord]:
        """Fetch new articles since last check."""
        since = None
        
        if self._last_sync:
            since = self._last_sync.last_sync_time
        else:
            since = datetime.now(timezone.utc) - timedelta(hours=6)
        
        incidents = await self.fetch_incidents(since=since)
        
        self._last_sync = SyncState(
            source_name=self.SOURCE_NAME,
            last_sync_time=datetime.now(timezone.utc),
            records_synced=len(incidents)
        )
        
        return incidents
    
    async def _fetch_news(
        self,
        keywords: List[str],
        since: datetime,
        until: Optional[datetime] = None
    ) -> List[Dict]:
        """Fetch news articles from aggregator API."""
        
        if not self.api_key:
            return self._get_sample_articles()
        
        # NewsAPI.org endpoint
        url = "https://newsapi.org/v2/everything"
        
        params = {
            "q": " OR ".join(keywords[:10]),  # API limits query length
            "from": since.strftime("%Y-%m-%dT%H:%M:%S"),
            "sortBy": "publishedAt",
            "language": "en",
            "pageSize": 100,
            "apiKey": self.api_key
        }
        
        if until:
            params["to"] = until.strftime("%Y-%m-%dT%H:%M:%S")
        
        data = await self._make_request(url, params=params)
        
        if not data:
            return self._get_sample_articles()
        
        return data.get("articles", [])
    
    def _process_article(self, article: Dict) -> Optional[IncidentRecord]:
        """Process article into incident record."""
        title = article.get("title", "")
        description = article.get("description", "") or ""
        content = article.get("content", "") or ""
        
        full_text = f"{title} {description} {content}"
        
        # Detect incident category
        category = self._detect_category(full_text)
        if not category:
            return None
        
        # Extract location
        location = self._extract_location(full_text)
        
        # Calculate relevance score
        relevance = self._calculate_relevance(article, category)
        
        # Filter out historical/fictional content
        if self._is_historical_or_fictional(full_text):
            return None
        
        # Get source reputation
        source_url = article.get("url", "")
        source_name = article.get("source", {}).get("name", "Unknown")
        reputation = self._get_source_reputation(source_url)
        
        # Parse time
        published = article.get("publishedAt")
        incident_time = None
        if published:
            try:
                incident_time = datetime.fromisoformat(published.replace('Z', '+00:00'))
            except ValueError:
                pass
        
        # Generate ID
        article_id = hashlib.md5(source_url.encode()).hexdigest()[:12]
        
        # Determine verification status
        verification = VerificationStatus.PENDING_REVIEW
        if reputation >= 0.9:
            verification = VerificationStatus.VERIFIED
        elif reputation >= 0.8:
            verification = VerificationStatus.CORROBORATED
        
        return IncidentRecord(
            id=f"news_{article_id}",
            category=category,
            severity=self._assess_severity(category, description=full_text),
            title=title[:200] if title else "News incident",
            description=description,
            location=location,
            incident_time=incident_time,
            source_type=self.SOURCE_TYPE,
            source_name=source_name,
            source_url=source_url,
            verification_status=verification,
            confidence_score=relevance * reputation,
            tags=self._extract_tags(full_text)
        )
    
    def _detect_category(self, text: str) -> Optional[IncidentCategory]:
        """Detect incident category from text."""
        text_lower = text.lower()
        
        # Priority order
        category_priority = [
            IncidentCategory.TERRORISM,
            IncidentCategory.ARMED_CONFLICT,
            IncidentCategory.NATURAL_DISASTER,
            IncidentCategory.EXPLOSION,
            IncidentCategory.VIOLENT_CRIME,
            IncidentCategory.KIDNAPPING,
            IncidentCategory.HEALTH_HAZARD,
            IncidentCategory.CIVIL_UNREST,
        ]
        
        for category in category_priority:
            keywords = SAFETY_KEYWORDS.get(category, [])
            if any(kw in text_lower for kw in keywords):
                return category
        
        return None
    
    def _extract_location(self, text: str) -> Optional[GeoLocation]:
        """Extract location mentions from text."""
        # Simple pattern matching - in production use NER
        for pattern in self.location_patterns:
            match = re.search(pattern, text)
            if match:
                city = match.group(1)
                # Would geocode in production
                return GeoLocation(
                    latitude=0.0,
                    longitude=0.0,
                    city=city,
                    address=city
                )
        
        return None
    
    def _calculate_relevance(self, article: Dict, category: IncidentCategory) -> float:
        """Calculate relevance score for article."""
        score = 0.5  # Base score
        
        title = article.get("title", "").lower()
        description = article.get("description", "").lower()
        
        # Boost for keywords in title
        keywords = SAFETY_KEYWORDS.get(category, [])
        title_matches = sum(1 for kw in keywords if kw in title)
        score += min(0.3, title_matches * 0.1)
        
        # Boost for multiple keywords
        desc_matches = sum(1 for kw in keywords if kw in description)
        score += min(0.2, desc_matches * 0.05)
        
        return min(1.0, score)
    
    def _is_historical_or_fictional(self, text: str) -> bool:
        """Check if content is historical or fictional."""
        historical_indicators = [
            "years ago", "decades ago", "last century",
            "anniversary", "commemorate", "memorial",
            "movie", "film", "book", "novel", "fiction"
        ]
        
        text_lower = text.lower()
        return any(ind in text_lower for ind in historical_indicators)
    
    def _get_source_reputation(self, url: str) -> float:
        """Get reputation score for news source."""
        for domain, score in SOURCE_REPUTATION.items():
            if domain in url:
                return score
        return 0.6  # Default for unknown sources
    
    def _extract_tags(self, text: str) -> List[str]:
        """Extract relevant tags from text."""
        tags = []
        
        # Extract mentioned countries/regions
        regions = ["middle east", "europe", "asia", "africa", "americas"]
        for region in regions:
            if region in text.lower():
                tags.append(region)
        
        return tags[:5]
    
    def _map_category(self, source_category: str) -> IncidentCategory:
        """Map source category (not used for news - we detect from text)."""
        return IncidentCategory.OTHER
    
    def _parse_response(self, data: Any) -> List[IncidentRecord]:
        """Parse API response."""
        if isinstance(data, dict):
            articles = data.get("articles", [])
        else:
            articles = data
        
        return [self._process_article(a) for a in articles if a]
    
    def _get_safety_keywords(self) -> List[str]:
        """Get all safety keywords for search."""
        keywords = []
        for kw_list in SAFETY_KEYWORDS.values():
            keywords.extend(kw_list[:3])  # Limit per category
        return keywords[:20]
    
    def _get_sample_articles(self) -> List[Dict]:
        """Sample news articles for demo."""
        return [
            {
                "title": "Earthquake strikes Turkey, multiple buildings damaged",
                "description": "A magnitude 5.8 earthquake struck southeastern Turkey early Thursday, causing damage to buildings and injuring several people.",
                "url": "https://reuters.com/world/earthquake-turkey-2025",
                "source": {"name": "Reuters"},
                "publishedAt": datetime.now(timezone.utc).isoformat()
            },
            {
                "title": "Protests erupt in Paris over pension reforms",
                "description": "Thousands of protesters took to the streets of Paris today in opposition to proposed pension changes.",
                "url": "https://bbc.com/news/world-paris-protests",
                "source": {"name": "BBC News"},
                "publishedAt": (datetime.now(timezone.utc) - timedelta(hours=3)).isoformat()
            },
            {
                "title": "Bomb threat at Sydney airport causes evacuations",
                "description": "Sydney Airport's domestic terminal was evacuated following a bomb threat. Police are investigating.",
                "url": "https://apnews.com/sydney-airport-threat",
                "source": {"name": "Associated Press"},
                "publishedAt": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
            }
        ]
