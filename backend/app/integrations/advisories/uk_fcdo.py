"""
TravelSafe AI - UK Foreign Commonwealth Development Office Integration

Fetches travel advisories from GOV.UK Content API.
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


# UK uses different risk levels
UK_LEVEL_MAPPING = {
    "advise against all travel": RiskLevel.LEVEL_4_DO_NOT_TRAVEL,
    "advise against all but essential travel": RiskLevel.LEVEL_3_RECONSIDER,
    "advises against all travel": RiskLevel.LEVEL_4_DO_NOT_TRAVEL,
    "advises against all but essential travel": RiskLevel.LEVEL_3_RECONSIDER,
    "see our travel advice": RiskLevel.LEVEL_2_CAUTION,
    "": RiskLevel.LEVEL_1_NORMAL
}


class UKFCDOIntegration(AdvisoryIntegrationBase):
    """
    UK Foreign, Commonwealth & Development Office Integration.
    
    Data source: GOV.UK Content API
    Endpoint pattern: /api/content/foreign-travel-advice/[country-name]
    """
    
    SOURCE_NAME = "UK FCDO"
    SOURCE_COUNTRY = "GB"
    BASE_URL = "https://www.gov.uk"
    API_BASE = "https://www.gov.uk/api/content"
    COUNTRIES_LIST = "https://www.gov.uk/api/content/foreign-travel-advice"
    RATE_LIMIT_PER_MINUTE = 30
    CACHE_TTL_SECONDS = 3600
    
    # Country slug to ISO code mapping
    COUNTRY_CODES = {
        "afghanistan": "AF", "albania": "AL", "algeria": "DZ", "argentina": "AR",
        "australia": "AU", "austria": "AT", "bangladesh": "BD", "belgium": "BE",
        "brazil": "BR", "cambodia": "KH", "canada": "CA", "chile": "CL",
        "china": "CN", "colombia": "CO", "costa-rica": "CR", "cuba": "CU",
        "czech-republic": "CZ", "denmark": "DK", "dominican-republic": "DO",
        "ecuador": "EC", "egypt": "EG", "el-salvador": "SV", "ethiopia": "ET",
        "finland": "FI", "france": "FR", "germany": "DE", "greece": "GR",
        "guatemala": "GT", "haiti": "HT", "honduras": "HN", "hong-kong": "HK",
        "hungary": "HU", "iceland": "IS", "india": "IN", "indonesia": "ID",
        "iran": "IR", "iraq": "IQ", "ireland": "IE", "israel": "IL", "italy": "IT",
        "jamaica": "JM", "japan": "JP", "jordan": "JO", "kenya": "KE",
        "kuwait": "KW", "lebanon": "LB", "libya": "LY", "malaysia": "MY",
        "mexico": "MX", "morocco": "MA", "netherlands": "NL", "new-zealand": "NZ",
        "nicaragua": "NI", "nigeria": "NG", "north-korea": "KP", "norway": "NO",
        "oman": "OM", "pakistan": "PK", "panama": "PA", "peru": "PE",
        "philippines": "PH", "poland": "PL", "portugal": "PT", "qatar": "QA",
        "romania": "RO", "russia": "RU", "saudi-arabia": "SA", "singapore": "SG",
        "south-africa": "ZA", "south-korea": "KR", "spain": "ES", "sri-lanka": "LK",
        "sweden": "SE", "switzerland": "CH", "syria": "SY", "taiwan": "TW",
        "thailand": "TH", "tunisia": "TN", "turkey": "TR", "ukraine": "UA",
        "united-arab-emirates": "AE", "usa": "US", "uruguay": "UY",
        "venezuela": "VE", "vietnam": "VN", "yemen": "YE", "zimbabwe": "ZW"
    }
    
    async def fetch_all_advisories(self) -> List[NormalizedAdvisory]:
        """Fetch all UK FCDO advisories."""
        logger.info(f"[{self.SOURCE_NAME}] Fetching country list")
        
        # First get the list of all countries
        data = await self._make_request(self.COUNTRIES_LIST)
        
        if not data:
            return []
        
        advisories = []
        
        # Extract country links
        links = data.get("links", {}).get("children", [])
        
        # Limit to sample for now (would fetch all in production)
        sample_countries = links[:20]  # Fetch first 20
        
        for link in sample_countries:
            base_path = link.get("base_path", "")
            if "/foreign-travel-advice/" in base_path:
                country_slug = base_path.split("/")[-1]
                advisory = await self._fetch_country_advisory(country_slug)
                if advisory:
                    advisories.append(advisory)
        
        logger.info(f"[{self.SOURCE_NAME}] Fetched {len(advisories)} advisories")
        return advisories
    
    async def fetch_advisory(self, country_code: str) -> Optional[NormalizedAdvisory]:
        """Fetch advisory for a specific country."""
        # Find country slug from code
        country_slug = None
        for slug, code in self.COUNTRY_CODES.items():
            if code == country_code.upper():
                country_slug = slug
                break
        
        if not country_slug:
            logger.warning(f"[{self.SOURCE_NAME}] No slug for country code: {country_code}")
            return None
        
        return await self._fetch_country_advisory(country_slug)
    
    async def _fetch_country_advisory(self, country_slug: str) -> Optional[NormalizedAdvisory]:
        """Fetch detailed advisory for a country."""
        url = f"{self.API_BASE}/foreign-travel-advice/{country_slug}"
        
        data = await self._make_request(url)
        
        if not data:
            return None
        
        return self._parse_country_response(data, country_slug)
    
    async def check_updates(self, since: datetime) -> List[NormalizedAdvisory]:
        """Check for advisories updated since the given timestamp."""
        all_advisories = await self.fetch_all_advisories()
        
        return [
            adv for adv in all_advisories
            if adv.last_updated > since
        ]
    
    def _parse_response(self, data: Dict) -> List[NormalizedAdvisory]:
        """Parse country list response (delegate to individual parsing)."""
        return []  # Not used directly
    
    def _parse_country_response(self, data: Dict, country_slug: str) -> Optional[NormalizedAdvisory]:
        """Parse individual country advisory response."""
        try:
            title = data.get("title", "").replace(" travel advice", "")
            country_name = title or country_slug.replace("-", " ").title()
            
            country_code = self.COUNTRY_CODES.get(country_slug, "")
            if not country_code:
                return None
            
            # Parse content blocks
            details = data.get("details", {})
            
            # Get summary from first part
            summary_parts = details.get("summary", [])
            summary_text = self._extract_text_from_parts(summary_parts)
            
            # Get full body content
            parts = details.get("parts", [])
            full_text = ""
            
            safety_section = None
            for part in parts:
                if part.get("slug") == "safety-and-security" or "safety" in part.get("slug", ""):
                    safety_section = part
                    break
            
            if safety_section:
                full_text = self._extract_text_from_parts(safety_section.get("body", []))
            else:
                full_text = summary_text
            
            # Determine risk level from summary
            risk_level = self._parse_level(summary_text)
            
            # Parse dates
            updated = data.get("updated", datetime.now(timezone.utc).isoformat())
            try:
                last_updated = datetime.fromisoformat(updated.replace('Z', '+00:00'))
            except:
                last_updated = datetime.now(timezone.utc)
            
            # Extract regional warnings
            regional_advisories = self._extract_regional_warnings(full_text)
            affected_regions = [r.get("region", "") for r in regional_advisories]
            
            return NormalizedAdvisory(
                source_country=self.SOURCE_COUNTRY,
                target_country_code=country_code,
                target_country_name=country_name,
                risk_level=risk_level,
                risk_categories=self._extract_risk_categories(full_text),
                full_text=full_text,
                summary=self._truncate_summary(summary_text),
                affected_regions=affected_regions,
                effective_date=last_updated,
                last_updated=last_updated,
                source_url=f"{self.BASE_URL}/foreign-travel-advice/{country_slug}",
                raw_level=self._get_raw_level_text(summary_text),
                regional_advisories=regional_advisories
            )
            
        except Exception as e:
            logger.error(f"[{self.SOURCE_NAME}] Parse error for {country_slug}: {e}")
            return None
    
    def _extract_text_from_parts(self, parts: Any) -> str:
        """Extract plain text from GOV.UK content parts structure."""
        if isinstance(parts, str):
            return self._clean_html(parts)
        
        if isinstance(parts, list):
            texts = []
            for part in parts:
                if isinstance(part, str):
                    texts.append(self._clean_html(part))
                elif isinstance(part, dict):
                    content = part.get("content", "") or part.get("body", "")
                    texts.append(self._clean_html(content))
            return " ".join(texts)
        
        return ""
    
    def _clean_html(self, text: str) -> str:
        """Remove HTML tags from text."""
        clean = re.sub(r'<[^>]+>', ' ', text)
        clean = re.sub(r'\s+', ' ', clean)
        return clean.strip()
    
    def _parse_level(self, text: str) -> RiskLevel:
        """Parse UK FCDO level from text."""
        text_lower = text.lower()
        
        for phrase, level in UK_LEVEL_MAPPING.items():
            if phrase and phrase in text_lower:
                return level
        
        # Check for specific patterns
        if "advise against all travel" in text_lower:
            return RiskLevel.LEVEL_4_DO_NOT_TRAVEL
        if "advise against" in text_lower and "essential" in text_lower:
            return RiskLevel.LEVEL_3_RECONSIDER
        
        return RiskLevel.LEVEL_1_NORMAL
    
    def _get_raw_level_text(self, text: str) -> str:
        """Extract the raw level statement from summary."""
        patterns = [
            r"(FCDO advises against all travel[^.]*\.)",
            r"(FCDO advises against all but essential travel[^.]*\.)",
            r"(The FCDO advises[^.]*\.)"
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return "Standard advisory"
    
    def _extract_regional_warnings(self, text: str) -> List[Dict]:
        """Extract region-specific warnings."""
        regions = []
        
        # Look for regional patterns
        patterns = [
            r"(?:advise against|do not travel to)\s+([^,\.]+?)(?:\s+due to|\s+because|,|\.)",
            r"(?:in|within)\s+([^,\.]+?)\s+(?:there is|there are|you should)"
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for match in matches:
                region = match.strip()
                if len(region) > 3 and len(region) < 100:  # Reasonable region name
                    if region not in [r.get("region") for r in regions]:
                        regions.append({
                            "region": region,
                            "level": "elevated",
                            "warning": f"Specific warning for {region}"
                        })
        
        return regions
