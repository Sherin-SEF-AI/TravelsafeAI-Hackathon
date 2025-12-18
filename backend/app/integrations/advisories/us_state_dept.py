"""
TravelSafe AI - US State Department Integration

Fetches travel advisories from travel.state.gov
Uses their JSON endpoint with 4-level rating system.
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


# Country code mapping for State Department names
STATE_DEPT_COUNTRY_CODES = {
    "Afghanistan": "AF", "Albania": "AL", "Algeria": "DZ", "Argentina": "AR",
    "Australia": "AU", "Austria": "AT", "Bangladesh": "BD", "Belgium": "BE",
    "Brazil": "BR", "Cambodia": "KH", "Canada": "CA", "Chile": "CL",
    "China": "CN", "Colombia": "CO", "Costa Rica": "CR", "Cuba": "CU",
    "Czech Republic": "CZ", "Denmark": "DK", "Dominican Republic": "DO",
    "Ecuador": "EC", "Egypt": "EG", "El Salvador": "SV", "Ethiopia": "ET",
    "Finland": "FI", "France": "FR", "Germany": "DE", "Greece": "GR",
    "Guatemala": "GT", "Haiti": "HT", "Honduras": "HN", "Hong Kong": "HK",
    "Hungary": "HU", "Iceland": "IS", "India": "IN", "Indonesia": "ID",
    "Iran": "IR", "Iraq": "IQ", "Ireland": "IE", "Israel": "IL", "Italy": "IT",
    "Jamaica": "JM", "Japan": "JP", "Jordan": "JO", "Kenya": "KE",
    "Kuwait": "KW", "Lebanon": "LB", "Libya": "LY", "Malaysia": "MY",
    "Mexico": "MX", "Morocco": "MA", "Netherlands": "NL", "New Zealand": "NZ",
    "Nicaragua": "NI", "Nigeria": "NG", "North Korea": "KP", "Norway": "NO",
    "Oman": "OM", "Pakistan": "PK", "Panama": "PA", "Peru": "PE",
    "Philippines": "PH", "Poland": "PL", "Portugal": "PT", "Qatar": "QA",
    "Romania": "RO", "Russia": "RU", "Saudi Arabia": "SA", "Singapore": "SG",
    "South Africa": "ZA", "South Korea": "KR", "Spain": "ES", "Sri Lanka": "LK",
    "Sweden": "SE", "Switzerland": "CH", "Syria": "SY", "Taiwan": "TW",
    "Thailand": "TH", "Tunisia": "TN", "Turkey": "TR", "Ukraine": "UA",
    "United Arab Emirates": "AE", "United Kingdom": "GB", "Uruguay": "UY",
    "Venezuela": "VE", "Vietnam": "VN", "Yemen": "YE", "Zimbabwe": "ZW"
}


class USStateDepartmentIntegration(AdvisoryIntegrationBase):
    """
    US State Department Travel Advisory Integration.
    
    Data source: travel.state.gov
    Rating system: 4 levels
    - Level 1: Exercise Normal Precautions
    - Level 2: Exercise Increased Caution
    - Level 3: Reconsider Travel
    - Level 4: Do Not Travel
    """
    
    SOURCE_NAME = "US State Department"
    SOURCE_COUNTRY = "US"
    BASE_URL = "https://travel.state.gov"
    ADVISORIES_JSON = "https://travel.state.gov/content/travel/en/traveladvisories/traveladvisories.json"
    RATE_LIMIT_PER_MINUTE = 20
    CACHE_TTL_SECONDS = 3600  # 1 hour
    
    async def fetch_all_advisories(self) -> List[NormalizedAdvisory]:
        """Fetch all current US State Department advisories."""
        logger.info(f"[{self.SOURCE_NAME}] Fetching all advisories")
        
        data = await self._make_request(self.ADVISORIES_JSON)
        
        if not data:
            logger.error(f"[{self.SOURCE_NAME}] Failed to fetch advisories")
            return []
        
        return self._parse_response(data)
    
    async def fetch_advisory(self, country_code: str) -> Optional[NormalizedAdvisory]:
        """Fetch advisory for a specific country."""
        advisories = await self.fetch_all_advisories()
        
        for advisory in advisories:
            if advisory.target_country_code == country_code.upper():
                return advisory
        
        return None
    
    async def check_updates(self, since: datetime) -> List[NormalizedAdvisory]:
        """Check for advisories updated since the given timestamp."""
        all_advisories = await self.fetch_all_advisories()
        
        return [
            adv for adv in all_advisories
            if adv.last_updated > since
        ]
    
    def _parse_response(self, data: Dict) -> List[NormalizedAdvisory]:
        """Parse State Department JSON response."""
        advisories = []
        
        # The response has different possible structures
        advisory_list = data.get("data", []) or data.get("advisories", [])
        
        if not advisory_list and isinstance(data, list):
            advisory_list = data
        
        for item in advisory_list:
            try:
                advisory = self._parse_single_advisory(item)
                if advisory:
                    advisories.append(advisory)
            except Exception as e:
                logger.error(f"[{self.SOURCE_NAME}] Error parsing advisory: {e}")
                continue
        
        logger.info(f"[{self.SOURCE_NAME}] Parsed {len(advisories)} advisories")
        return advisories
    
    def _parse_single_advisory(self, item: Dict) -> Optional[NormalizedAdvisory]:
        """Parse a single advisory entry."""
        country_name = item.get("country") or item.get("title", "")
        
        if not country_name:
            return None
        
        # Clean country name
        country_name = re.sub(r'\s*Travel Advisory.*', '', country_name).strip()
        country_name = re.sub(r'\s*-\s*Level\s+\d.*', '', country_name).strip()
        
        # Get country code
        country_code = STATE_DEPT_COUNTRY_CODES.get(country_name)
        if not country_code:
            # Try to extract from the data
            country_code = item.get("iso_code", "")[:2].upper()
        
        if not country_code:
            logger.warning(f"[{self.SOURCE_NAME}] Unknown country: {country_name}")
            return None
        
        # Parse level
        level_text = item.get("travel_advisory", {}).get("level", "") or \
                     item.get("level", "") or \
                     self._extract_level_from_text(item.get("title", ""))
        
        risk_level = self._parse_level(level_text)
        
        # Get advisory text
        full_text = item.get("travel_advisory", {}).get("advisory", "") or \
                    item.get("advisory_text", "") or \
                    item.get("description", "") or ""
        
        # Parse dates
        date_str = item.get("date_published") or item.get("published_date") or \
                   item.get("date") or datetime.now(timezone.utc).isoformat()
        
        try:
            if isinstance(date_str, str):
                effective_date = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            else:
                effective_date = datetime.now(timezone.utc)
        except:
            effective_date = datetime.now(timezone.utc)
        
        # Extract regional warnings
        regional_advisories = self._extract_regional_warnings(item)
        affected_regions = [r.get("region", "") for r in regional_advisories if r.get("region")]
        
        # Source URL
        source_url = item.get("url") or item.get("link") or \
                     f"{self.BASE_URL}/content/travel/en/traveladvisories/{country_name.lower().replace(' ', '-')}.html"
        
        return NormalizedAdvisory(
            source_country=self.SOURCE_COUNTRY,
            target_country_code=country_code,
            target_country_name=country_name,
            risk_level=risk_level,
            risk_categories=self._extract_risk_categories(full_text),
            full_text=full_text,
            summary=self._truncate_summary(full_text),
            affected_regions=affected_regions,
            effective_date=effective_date,
            last_updated=effective_date,
            source_url=source_url,
            raw_level=level_text,
            regional_advisories=regional_advisories
        )
    
    def _parse_level(self, level_text: str) -> RiskLevel:
        """Parse State Department level to normalized RiskLevel."""
        level_str = str(level_text).lower()
        
        if "4" in level_str or "do not travel" in level_str:
            return RiskLevel.LEVEL_4_DO_NOT_TRAVEL
        elif "3" in level_str or "reconsider" in level_str:
            return RiskLevel.LEVEL_3_RECONSIDER
        elif "2" in level_str or "increased caution" in level_str:
            return RiskLevel.LEVEL_2_CAUTION
        else:
            return RiskLevel.LEVEL_1_NORMAL
    
    def _extract_level_from_text(self, text: str) -> str:
        """Extract level number from text like 'Country - Level 3: Reconsider'."""
        match = re.search(r'Level\s*(\d)', text, re.IGNORECASE)
        return match.group(1) if match else "1"
    
    def _extract_regional_warnings(self, item: Dict) -> List[Dict]:
        """Extract region-specific warnings from advisory."""
        regions = []
        
        # Check for nested regional data
        regional_data = item.get("regions", []) or item.get("regional_advisories", [])
        
        for region in regional_data:
            if isinstance(region, dict):
                regions.append({
                    "region": region.get("name", ""),
                    "level": region.get("level", ""),
                    "warning": region.get("advisory", region.get("warning", ""))
                })
        
        # Also try to extract from text
        full_text = item.get("travel_advisory", {}).get("advisory", "") or item.get("advisory_text", "")
        
        # Look for patterns like "Do not travel to [region] due to..."
        pattern = r"(?:Do not travel to|Reconsider travel to|Exercise increased caution in)\s+([^.]+?)(?:\s+due to|\s+because)"
        matches = re.findall(pattern, full_text, re.IGNORECASE)
        
        for match in matches:
            if match not in [r.get("region") for r in regions]:
                regions.append({
                    "region": match.strip(),
                    "level": "elevated",
                    "warning": f"Specific warning for {match}"
                })
        
        return regions
