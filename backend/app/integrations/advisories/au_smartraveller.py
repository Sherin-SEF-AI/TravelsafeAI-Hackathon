"""
TravelSafe AI - Australian Smartraveller Integration

Fetches travel advisories from Smartraveller.gov.au
4-level advisory system.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import logging
import re

from .base import (
    AdvisoryIntegrationBase, NormalizedAdvisory, 
    RiskLevel, RiskCategory
)

logger = logging.getLogger(__name__)


class AustralianSmartravellerIntegration(AdvisoryIntegrationBase):
    """
    Australian Smartraveller Integration.
    
    Data source: smartraveller.gov.au
    Rating system: 4 levels
    - Exercise normal safety precautions
    - Exercise a high degree of caution
    - Reconsider your need to travel
    - Do not travel
    """
    
    SOURCE_NAME = "Australian Smartraveller"
    SOURCE_COUNTRY = "AU"
    BASE_URL = "https://www.smartraveller.gov.au"
    # In production, use their actual API/feed endpoint
    # This is a simulation of the structure
    RATE_LIMIT_PER_MINUTE = 20
    CACHE_TTL_SECONDS = 3600
    
    # Sample country data (in production, fetch from API)
    COUNTRY_DATA = {
        "AF": {"name": "Afghanistan", "level": 4, "text": "Do not travel to Afghanistan due to the extremely dangerous security situation, including the threat of terrorism, armed conflict, civil unrest and kidnapping."},
        "SY": {"name": "Syria", "level": 4, "text": "Do not travel to Syria due to the extremely dangerous security situation due to ongoing armed conflict, the threat of terrorism and kidnapping."},
        "IQ": {"name": "Iraq", "level": 4, "text": "Do not travel to Iraq due to the volatile security situation and the threat of terrorism, armed conflict, kidnapping and violent crime."},
        "YE": {"name": "Yemen", "level": 4, "text": "Do not travel to Yemen due to the ongoing armed conflict, the very high threat of terrorist attack and kidnapping, and the extremely dangerous security situation."},
        "UA": {"name": "Ukraine", "level": 4, "text": "Do not travel to Ukraine due to armed conflict."},
        "RU": {"name": "Russia", "level": 4, "text": "Do not travel to Russia due to the security environment and impacts of the armed conflict with Ukraine."},
        "IR": {"name": "Iran", "level": 3, "text": "Reconsider your need to travel to Iran due to risk of arbitrary arrest and detention."},
        "PK": {"name": "Pakistan", "level": 3, "text": "Reconsider your need to travel to Pakistan overall due to the threat of terrorism and kidnapping."},
        "VE": {"name": "Venezuela", "level": 3, "text": "Reconsider your need to travel to Venezuela due to high levels of violent crime, the unstable political and economic situation."},
        "MX": {"name": "Mexico", "level": 2, "text": "Exercise a high degree of caution in Mexico due to the threat of violent crime."},
        "TH": {"name": "Thailand", "level": 2, "text": "Exercise a high degree of caution in Thailand due to ongoing political tensions."},
        "IN": {"name": "India", "level": 2, "text": "Exercise a high degree of caution in India due to the threat of terrorism."},
        "EG": {"name": "Egypt", "level": 2, "text": "Exercise a high degree of caution in Egypt due to the threat of terrorism."},
        "JP": {"name": "Japan", "level": 1, "text": "Exercise normal safety precautions in Japan."},
        "SG": {"name": "Singapore", "level": 1, "text": "Exercise normal safety precautions in Singapore."},
        "NZ": {"name": "New Zealand", "level": 1, "text": "Exercise normal safety precautions in New Zealand."},
        "FR": {"name": "France", "level": 2, "text": "Exercise a high degree of caution in France due to the threat of terrorism."},
        "DE": {"name": "Germany", "level": 2, "text": "Exercise a high degree of caution in Germany due to the threat of terrorism."},
        "GB": {"name": "United Kingdom", "level": 2, "text": "Exercise a high degree of caution in the United Kingdom due to the threat of terrorism."},
        "SA": {"name": "Saudi Arabia", "level": 2, "text": "Exercise a high degree of caution in Saudi Arabia due to the threat of terrorism."}
    }
    
    async def fetch_all_advisories(self) -> List[NormalizedAdvisory]:
        """Fetch all Australian Smartraveller advisories."""
        logger.info(f"[{self.SOURCE_NAME}] Fetching all advisories")
        
        # In production, this would fetch from the actual API
        # For now, use curated data
        advisories = []
        
        for country_code, data in self.COUNTRY_DATA.items():
            advisory = self._create_advisory(country_code, data)
            if advisory:
                advisories.append(advisory)
        
        logger.info(f"[{self.SOURCE_NAME}] Parsed {len(advisories)} advisories")
        return advisories
    
    async def fetch_advisory(self, country_code: str) -> Optional[NormalizedAdvisory]:
        """Fetch advisory for a specific country."""
        code = country_code.upper()
        
        if code in self.COUNTRY_DATA:
            return self._create_advisory(code, self.COUNTRY_DATA[code])
        
        return None
    
    async def check_updates(self, since: datetime) -> List[NormalizedAdvisory]:
        """Check for advisories updated since the given timestamp."""
        # Without real API, return empty (no updates)
        return []
    
    def _parse_response(self, data: Dict) -> List[NormalizedAdvisory]:
        """Parse Smartraveller response."""
        advisories = []
        
        # Handle various response structures
        countries = data.get("countries", []) or data.get("advisories", [])
        
        for country in countries:
            try:
                code = country.get("country_code", "")
                advisory_data = {
                    "name": country.get("name", ""),
                    "level": country.get("level", 1),
                    "text": country.get("advisory", country.get("text", ""))
                }
                advisory = self._create_advisory(code, advisory_data)
                if advisory:
                    advisories.append(advisory)
            except Exception as e:
                logger.error(f"[{self.SOURCE_NAME}] Parse error: {e}")
        
        return advisories
    
    def _create_advisory(self, country_code: str, data: Dict) -> Optional[NormalizedAdvisory]:
        """Create normalized advisory from country data."""
        level = data.get("level", 1)
        text = data.get("text", "")
        name = data.get("name", country_code)
        
        risk_level = self._parse_level(level)
        
        # Extract regional warnings from text
        regional_advisories = self._extract_regional_warnings(text)
        
        return NormalizedAdvisory(
            source_country=self.SOURCE_COUNTRY,
            target_country_code=country_code,
            target_country_name=name,
            risk_level=risk_level,
            risk_categories=self._extract_risk_categories(text),
            full_text=text,
            summary=self._truncate_summary(text),
            affected_regions=[r.get("region", "") for r in regional_advisories],
            effective_date=datetime.now(timezone.utc),
            last_updated=datetime.now(timezone.utc),
            source_url=f"{self.BASE_URL}/destinations/{name.lower().replace(' ', '-')}",
            raw_level=self._get_level_text(level),
            regional_advisories=regional_advisories
        )
    
    def _parse_level(self, level: int) -> RiskLevel:
        """Parse Smartraveller level to normalized RiskLevel."""
        if level >= 4:
            return RiskLevel.LEVEL_4_DO_NOT_TRAVEL
        elif level == 3:
            return RiskLevel.LEVEL_3_RECONSIDER
        elif level == 2:
            return RiskLevel.LEVEL_2_CAUTION
        else:
            return RiskLevel.LEVEL_1_NORMAL
    
    def _get_level_text(self, level: int) -> str:
        """Get the text description for a level."""
        level_texts = {
            1: "Exercise normal safety precautions",
            2: "Exercise a high degree of caution",
            3: "Reconsider your need to travel",
            4: "Do not travel"
        }
        return level_texts.get(level, "Unknown")
    
    def _extract_regional_warnings(self, text: str) -> List[Dict]:
        """Extract regional warnings from advisory text."""
        regions = []
        
        # Look for "Do not travel to [region]" patterns
        patterns = [
            r"Do not travel to\s+([^.]+?)(?:\s+due to|\s+because|\.)",
            r"Reconsider your need to travel to\s+([^.]+?)(?:\s+due to|\s+because|\.)",
            r"Higher levels apply in\s+([^.]+)"
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                regions.append({
                    "region": match.strip(),
                    "level": "elevated",
                    "warning": f"Specific warning applies to {match.strip()}"
                })
        
        return regions
