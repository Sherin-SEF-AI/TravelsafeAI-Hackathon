"""
TravelSafe AI - Canadian Government Travel Advisory Integration

Fetches travel advisories from travel.gc.ca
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


class CanadianGovernmentIntegration(AdvisoryIntegrationBase):
    """
    Canadian Government Travel Advisory Integration.
    
    Data source: travel.gc.ca
    Rating system: 4 levels
    - Take normal security precautions
    - Exercise a high degree of caution
    - Avoid non-essential travel
    - Avoid all travel
    """
    
    SOURCE_NAME = "Canadian Government"
    SOURCE_COUNTRY = "CA"
    BASE_URL = "https://travel.gc.ca"
    # In production, use their JSON feed: https://travel.gc.ca/travelling/advisories
    RATE_LIMIT_PER_MINUTE = 20
    CACHE_TTL_SECONDS = 3600
    
    # Sample advisory data
    COUNTRY_DATA = {
        "AF": {"name": "Afghanistan", "level": 4, "text": "Avoid all travel to Afghanistan. The security situation is extremely volatile. There is an ongoing and very high threat of terrorist attacks throughout the country."},
        "SY": {"name": "Syria", "level": 4, "text": "Avoid all travel to Syria due to ongoing armed conflict and the risk of terrorism, kidnapping and detention."},
        "IQ": {"name": "Iraq", "level": 4, "text": "Avoid all travel to Iraq due to the unstable security situation and the threat of terrorism."},
        "UA": {"name": "Ukraine", "level": 4, "text": "Avoid all travel to Ukraine due to the Russian military invasion."},
        "RU": {"name": "Russia", "level": 4, "text": "Avoid all travel to Russia due to the impacts of armed conflict with Ukraine and risk of arbitrary enforcement of local laws."},
        "YE": {"name": "Yemen", "level": 4, "text": "Avoid all travel to Yemen due to ongoing armed conflict, terrorist activities and risk of kidnapping."},
        "IR": {"name": "Iran", "level": 4, "text": "Avoid all travel to Iran due to the risk of arbitrary detention and lack of consular services."},
        "VE": {"name": "Venezuela", "level": 4, "text": "Avoid all travel to Venezuela due to significant level of violent crime, political instability and the deteriorating economic situation."},
        "NK": {"name": "North Korea", "level": 4, "text": "Avoid all travel to North Korea due to the uncertain security situation."},
        "HT": {"name": "Haiti", "level": 4, "text": "Avoid all travel to Haiti due to kidnapping, violent crime and civil unrest."},
        "PK": {"name": "Pakistan", "level": 3, "text": "Avoid non-essential travel to Pakistan due to the risk of terrorism."},
        "NG": {"name": "Nigeria", "level": 3, "text": "Avoid non-essential travel to Nigeria due to the unpredictable security situation."},
        "MX": {"name": "Mexico", "level": 2, "text": "Exercise a high degree of caution in Mexico due to high levels of criminal activity and kidnapping."},
        "BR": {"name": "Brazil", "level": 2, "text": "Exercise a high degree of caution in Brazil due to high crime rates."},
        "TH": {"name": "Thailand", "level": 2, "text": "Exercise a high degree of caution in Thailand due to ongoing political tensions."},
        "IN": {"name": "India", "level": 2, "text": "Exercise a high degree of caution in India due to the threat of terrorism."},
        "EG": {"name": "Egypt", "level": 2, "text": "Exercise a high degree of caution in Egypt due to the threat of terrorism."},
        "JP": {"name": "Japan", "level": 1, "text": "Take normal security precautions in Japan."},
        "FR": {"name": "France", "level": 2, "text": "Exercise a high degree of caution in France due to the threat of terrorism."},
        "DE": {"name": "Germany", "level": 2, "text": "Exercise a high degree of caution in Germany due to the threat of terrorism."},
        "GB": {"name": "United Kingdom", "level": 2, "text": "Exercise a high degree of caution in the United Kingdom due to the threat of terrorism."},
        "AU": {"name": "Australia", "level": 1, "text": "Take normal security precautions in Australia."},
        "NZ": {"name": "New Zealand", "level": 1, "text": "Take normal security precautions in New Zealand."},
        "SA": {"name": "Saudi Arabia", "level": 2, "text": "Exercise a high degree of caution in Saudi Arabia due to the threat of terrorism."}
    }
    
    async def fetch_all_advisories(self) -> List[NormalizedAdvisory]:
        """Fetch all Canadian Government advisories."""
        logger.info(f"[{self.SOURCE_NAME}] Fetching all advisories")
        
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
        return []
    
    def _parse_response(self, data: Dict) -> List[NormalizedAdvisory]:
        """Parse Canadian Government response."""
        advisories = []
        
        countries = data.get("data", []) or data.get("advisories", [])
        
        for country in countries:
            try:
                code = country.get("country-iso", country.get("iso", ""))
                advisory_data = {
                    "name": country.get("country-eng", country.get("name", "")),
                    "level": self._extract_level(country),
                    "text": country.get("eng-advisory", country.get("advisory", ""))
                }
                advisory = self._create_advisory(code, advisory_data)
                if advisory:
                    advisories.append(advisory)
            except Exception as e:
                logger.error(f"[{self.SOURCE_NAME}] Parse error: {e}")
        
        return advisories
    
    def _extract_level(self, country: Dict) -> int:
        """Extract level from country data."""
        level_text = country.get("advisory-state", "").lower()
        
        if "avoid all travel" in level_text:
            return 4
        elif "avoid non-essential" in level_text:
            return 3
        elif "high degree of caution" in level_text:
            return 2
        return 1
    
    def _create_advisory(self, country_code: str, data: Dict) -> Optional[NormalizedAdvisory]:
        """Create normalized advisory from country data."""
        level = data.get("level", 1)
        text = data.get("text", "")
        name = data.get("name", country_code)
        
        risk_level = self._parse_level(level)
        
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
        """Parse Canadian level to normalized RiskLevel."""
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
            1: "Take normal security precautions",
            2: "Exercise a high degree of caution",
            3: "Avoid non-essential travel",
            4: "Avoid all travel"
        }
        return level_texts.get(level, "Unknown")
    
    def _extract_regional_warnings(self, text: str) -> List[Dict]:
        """Extract regional warnings from advisory text."""
        regions = []
        
        patterns = [
            r"Avoid all travel to\s+([^.]+?)(?:\s+due to|\s+because|\.)",
            r"Avoid non-essential travel to\s+([^.]+?)(?:\s+due to|\s+because|\.)",
            r"Do not travel to\s+([^.]+?)(?:\s+due to|\s+because|\.)"
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                region = match.strip()
                # Filter out country names (looking for regions within)
                if "," in region or "and" in region.lower():
                    continue
                if len(region) > 3 and len(region) < 50:
                    regions.append({
                        "region": region,
                        "level": "elevated",
                        "warning": f"Specific warning for {region}"
                    })
        
        return regions
