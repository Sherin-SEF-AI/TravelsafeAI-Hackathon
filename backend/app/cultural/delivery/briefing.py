"""
TravelSafe AI - Cultural Briefing Generator

Comprehensive trip preparation briefings.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from dataclasses import dataclass, field
import logging

from ..search.semantic import CulturalSearchService
from ..models.schema import CulturalContent, SeverityLevel, CULTURAL_TOPICS
from ..content.seed_data import get_emergency_phrases

logger = logging.getLogger(__name__)


@dataclass
class BriefingSection:
    """Section in a cultural briefing."""
    topic_key: str
    topic_name: str
    icon: str
    content: List[Dict[str, Any]]
    severity: SeverityLevel
    order: int


class CulturalBriefingService:
    """
    Generates comprehensive cultural briefings for trip preparation.
    """
    
    def __init__(self, search_service: CulturalSearchService):
        self.search = search_service
        self._topics = {t.topic_key: t for t in CULTURAL_TOPICS}
    
    async def generate_briefing(
        self,
        country_code: str,
        trip_details: Optional[Dict] = None,
        home_country: Optional[str] = None,
        include_phrases: bool = True
    ) -> Dict[str, Any]:
        """
        Generate comprehensive cultural briefing for a destination.
        
        Args:
            country_code: Destination country
            trip_details: Optional trip details (activities, duration)
            home_country: User's home country for comparison
            include_phrases: Include emergency phrases
            
        Returns:
            Complete briefing document
        """
        briefing = {
            "country_code": country_code,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "sections": [],
            "critical_alerts": [],
            "emergency_info": None,
            "common_mistakes": [],
            "confidence": {}
        }
        
        # Generate sections for each topic
        for topic in CULTURAL_TOPICS:
            section = await self._generate_topic_section(country_code, topic)
            if section:
                briefing["sections"].append(section)
                
                # Extract critical alerts
                for item in section["content"]:
                    if item.get("severity") in ["danger", "warning"]:
                        briefing["critical_alerts"].append({
                            "topic": topic.display_name,
                            "title": item["title"],
                            "summary": item.get("summary", ""),
                            "severity": item["severity"]
                        })
        
        # Add activity-specific guidance
        if trip_details and trip_details.get("activities"):
            activity_guidance = await self._generate_activity_guidance(
                country_code, 
                trip_details["activities"]
            )
            if activity_guidance:
                briefing["activity_guidance"] = activity_guidance
        
        # Add cultural comparison
        if home_country and home_country != country_code:
            comparison = await self._generate_comparison(country_code, home_country)
            if comparison:
                briefing["comparison"] = comparison
        
        # Add common mistakes
        briefing["common_mistakes"] = self._get_common_mistakes(country_code)
        
        # Add emergency phrases
        if include_phrases:
            phrases = get_emergency_phrases()
            if country_code in phrases:
                briefing["emergency_info"] = phrases[country_code]
        
        # Calculate confidence
        briefing["confidence"] = self._calculate_confidence(briefing)
        
        return briefing
    
    async def _generate_topic_section(
        self,
        country_code: str,
        topic
    ) -> Optional[Dict]:
        """Generate content section for a topic."""
        
        results = await self.search.search(
            query=topic.topic_key,
            country_code=country_code,
            topic_key=topic.topic_key,
            max_results=5
        )
        
        if not results:
            return None
        
        content_items = []
        max_severity = SeverityLevel.INFORMATIONAL
        
        for result in results:
            item = result["content"]
            content_items.append({
                "title": item["title"],
                "summary": item.get("summary", ""),
                "content": item["content"],
                "context": item.get("context", "everywhere"),
                "severity": item["severity"],
                "source_type": item["source_type"]
            })
            
            if self._severity_value(item["severity"]) > self._severity_value(max_severity):
                max_severity = SeverityLevel(item["severity"])
        
        return {
            "topic_key": topic.topic_key,
            "topic_name": topic.display_name,
            "icon": topic.icon,
            "description": topic.description,
            "content": content_items,
            "severity": max_severity.value,
            "order": topic.display_order
        }
    
    async def _generate_activity_guidance(
        self,
        country_code: str,
        activities: List[str]
    ) -> List[Dict]:
        """Generate guidance for planned activities."""
        
        guidance = []
        
        for activity in activities:
            results = await self.search.search(
                query=activity,
                country_code=country_code,
                max_results=2
            )
            
            if results:
                guidance.append({
                    "activity": activity,
                    "tips": [
                        {
                            "title": r["content"]["title"],
                            "summary": r["content"].get("summary", ""),
                            "severity": r["content"]["severity"]
                        }
                        for r in results
                    ]
                })
        
        return guidance
    
    async def _generate_comparison(
        self,
        destination: str,
        home: str
    ) -> Dict[str, Any]:
        """Generate cultural comparison with home country."""
        
        # This would ideally pull from a comparison database
        # For now, return general comparison structure
        return {
            "home_country": home,
            "destination": destination,
            "significant_differences": [
                "Check specific cultural guidance sections for detailed differences"
            ],
            "note": "Cultural norms can vary significantly. When in doubt, observe local behavior or ask politely."
        }
    
    def _get_common_mistakes(self, country_code: str) -> List[Dict]:
        """Get common tourist mistakes for a country."""
        
        # Country-specific common mistakes
        mistakes = {
            "SA": [
                {"mistake": "Photographing people without permission", "consequence": "May cause offense; can be illegal in some cases"},
                {"mistake": "Public displays of affection", "consequence": "Can lead to arrest"},
                {"mistake": "Bringing prohibited items (alcohol, pork)", "consequence": "Confiscation and potential legal issues"},
            ],
            "JP": [
                {"mistake": "Not removing shoes when required", "consequence": "Considered very rude"},
                {"mistake": "Tipping at restaurants", "consequence": "Can be seen as insulting"},
                {"mistake": "Talking loudly on trains", "consequence": "Will draw negative attention"},
            ],
            "TH": [
                {"mistake": "Disrespecting Buddha images", "consequence": "Illegal and can result in imprisonment"},
                {"mistake": "Touching someone's head", "consequence": "Considered very offensive"},
                {"mistake": "Pointing feet at people or temples", "consequence": "Major cultural offense"},
            ],
            "AE": [
                {"mistake": "Drinking in public", "consequence": "Illegal and can lead to arrest"},
                {"mistake": "Photographing government buildings", "consequence": "Prohibited; may result in arrest"},
                {"mistake": "Using dating apps carelessly", "consequence": "May be monitored; could lead to issues"},
            ],
        }
        
        return mistakes.get(country_code, [
            {"mistake": "Not researching local customs", "consequence": "Missing out on cultural experiences or causing offense"}
        ])
    
    def _severity_value(self, severity) -> int:
        """Convert severity to numeric."""
        if isinstance(severity, SeverityLevel):
            severity = severity.value
        
        return {
            "informational": 1,
            "advisory": 2,
            "warning": 3,
            "danger": 4
        }.get(severity, 0)
    
    def _calculate_confidence(self, briefing: Dict) -> Dict[str, Any]:
        """Calculate confidence indicators for briefing content."""
        
        official_count = 0
        curated_count = 0
        community_count = 0
        total = 0
        
        for section in briefing.get("sections", []):
            for item in section.get("content", []):
                total += 1
                source_type = item.get("source_type", "curated")
                if source_type == "official":
                    official_count += 1
                elif source_type == "curated":
                    curated_count += 1
                else:
                    community_count += 1
        
        return {
            "total_items": total,
            "official_sources": official_count,
            "curated_sources": curated_count,
            "community_sources": community_count,
            "overall": "high" if official_count > curated_count else "medium"
        }
    
    def format_as_document(self, briefing: Dict) -> str:
        """Format briefing as markdown document."""
        
        lines = []
        
        lines.append(f"# Cultural Briefing: {briefing['country_code']}")
        lines.append(f"\n*Generated: {briefing['generated_at']}*\n")
        
        # Critical alerts at top
        if briefing.get("critical_alerts"):
            lines.append("## ⚠️ Critical Information\n")
            for alert in briefing["critical_alerts"]:
                severity_icon = "🔴" if alert["severity"] == "danger" else "🟠"
                lines.append(f"{severity_icon} **{alert['topic']}**: {alert['title']}")
                if alert.get("summary"):
                    lines.append(f"   - {alert['summary']}")
            lines.append("")
        
        # Topic sections
        for section in briefing.get("sections", []):
            lines.append(f"\n## {section['icon']} {section['topic_name']}\n")
            
            for item in section["content"]:
                severity_badge = ""
                if item["severity"] == "danger":
                    severity_badge = "🔴 "
                elif item["severity"] == "warning":
                    severity_badge = "🟠 "
                
                lines.append(f"### {severity_badge}{item['title']}\n")
                lines.append(item["content"])
                lines.append("")
        
        # Common mistakes
        if briefing.get("common_mistakes"):
            lines.append("\n## ❌ Common Tourist Mistakes\n")
            for mistake in briefing["common_mistakes"]:
                lines.append(f"- **{mistake['mistake']}**: {mistake['consequence']}")
            lines.append("")
        
        # Emergency phrases
        if briefing.get("emergency_info"):
            info = briefing["emergency_info"]
            lines.append(f"\n## 🆘 Emergency Phrases ({info['language']})\n")
            lines.append(f"**Emergency Number**: {info['emergency_number']}\n")
            
            for key, phrase in info.get("phrases", {}).items():
                lines.append(f"- **{key.replace('_', ' ').title()}**: {phrase['local']} ({phrase['phonetic']})")
        
        return "\n".join(lines)
