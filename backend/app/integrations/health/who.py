"""
TravelSafe AI - WHO Disease Outbreak News Integration

Parses WHO Disease Outbreak News RSS feed for global health alerts.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging
import re
import xml.etree.ElementTree as ET
import hashlib

from .base import (
    HealthDataSourceBase, HealthAlert, DiseaseCategory,
    HealthRiskLevel, OutbreakStatus, VaccinationStatus
)

logger = logging.getLogger(__name__)


# Disease name to category mapping
DISEASE_CATEGORY_MAP = {
    # Respiratory
    "influenza": DiseaseCategory.RESPIRATORY,
    "covid": DiseaseCategory.RESPIRATORY,
    "coronavirus": DiseaseCategory.RESPIRATORY,
    "sars": DiseaseCategory.RESPIRATORY,
    "mers": DiseaseCategory.RESPIRATORY,
    "tuberculosis": DiseaseCategory.RESPIRATORY,
    "pneumonia": DiseaseCategory.RESPIRATORY,
    
    # Vector-borne
    "malaria": DiseaseCategory.VECTOR_BORNE,
    "dengue": DiseaseCategory.VECTOR_BORNE,
    "zika": DiseaseCategory.VECTOR_BORNE,
    "yellow fever": DiseaseCategory.VECTOR_BORNE,
    "chikungunya": DiseaseCategory.VECTOR_BORNE,
    "west nile": DiseaseCategory.VECTOR_BORNE,
    "japanese encephalitis": DiseaseCategory.VECTOR_BORNE,
    "tick": DiseaseCategory.VECTOR_BORNE,
    
    # Hemorrhagic
    "ebola": DiseaseCategory.HEMORRHAGIC,
    "marburg": DiseaseCategory.HEMORRHAGIC,
    "lassa": DiseaseCategory.HEMORRHAGIC,
    
    # Gastrointestinal
    "cholera": DiseaseCategory.GASTROINTESTINAL,
    "typhoid": DiseaseCategory.GASTROINTESTINAL,
    "hepatitis a": DiseaseCategory.GASTROINTESTINAL,
    "norovirus": DiseaseCategory.GASTROINTESTINAL,
    
    # Vaccine-preventable
    "measles": DiseaseCategory.VACCINE_PREVENTABLE,
    "polio": DiseaseCategory.VACCINE_PREVENTABLE,
    "diphtheria": DiseaseCategory.VACCINE_PREVENTABLE,
    "pertussis": DiseaseCategory.VACCINE_PREVENTABLE,
    "meningitis": DiseaseCategory.VACCINE_PREVENTABLE,
    
    # Zoonotic
    "mpox": DiseaseCategory.ZOONOTIC,
    "monkeypox": DiseaseCategory.ZOONOTIC,
    "avian influenza": DiseaseCategory.ZOONOTIC,
    "rabies": DiseaseCategory.ZOONOTIC,
    "plague": DiseaseCategory.ZOONOTIC,
    "anthrax": DiseaseCategory.ZOONOTIC,
}


class WHODiseaseOutbreakIntegration(HealthDataSourceBase):
    """
    WHO Disease Outbreak News integration.
    
    Parses the WHO DON RSS feed for disease outbreak alerts worldwide.
    """
    
    SOURCE_NAME = "WHO"
    RSS_URL = "https://www.who.int/feeds/entity/csr/don/en/rss.xml"
    
    def __init__(self):
        super().__init__()
    
    async def fetch_alerts(
        self,
        countries: Optional[List[str]] = None
    ) -> List[HealthAlert]:
        """Fetch WHO disease outbreak news."""
        logger.info(f"[{self.SOURCE_NAME}] Fetching disease outbreak news")
        
        data = await self._make_request(self.RSS_URL)
        
        if not data:
            logger.warning(f"[{self.SOURCE_NAME}] Feed unavailable, using sample data")
            return self._get_sample_alerts()
        
        alerts = self._parse_response(data)
        
        # Filter by country if specified
        if countries:
            countries_lower = [c.lower() for c in countries]
            alerts = [
                a for a in alerts 
                if any(c.lower() in countries_lower for c in a.affected_countries)
            ]
        
        return alerts
    
    def _parse_response(self, xml_data: str) -> List[HealthAlert]:
        """Parse WHO RSS feed."""
        alerts = []
        
        try:
            root = ET.fromstring(xml_data)
            
            # Handle RSS format
            for item in root.findall(".//item"):
                alert = self._parse_item(item)
                if alert:
                    alerts.append(alert)
            
        except ET.ParseError as e:
            logger.error(f"[{self.SOURCE_NAME}] XML parse error: {e}")
        
        return alerts
    
    def _parse_item(self, item: ET.Element) -> Optional[HealthAlert]:
        """Parse single RSS item."""
        title = item.findtext("title", "")
        description = item.findtext("description", "")
        link = item.findtext("link", "")
        pub_date = item.findtext("pubDate", "")
        
        if not title:
            return None
        
        # Extract disease name
        disease = self._extract_disease(title, description)
        category = self._get_category(disease)
        
        # Extract countries
        countries = self._extract_countries(title, description)
        
        # Extract case/death counts
        cases, deaths = self._extract_counts(description)
        
        # Determine outbreak status
        status = self._determine_status(description)
        
        # Assess risk
        risk_level = self._assess_risk_level(cases, deaths, category)
        
        # Check traveler relevance
        traveler_relevant = self._is_traveler_relevant(description, category)
        
        # Parse date
        published = None
        if pub_date:
            try:
                # RSS date format: Day, DD Mon YYYY HH:MM:SS +0000
                published = datetime.strptime(pub_date[:25], "%a, %d %b %Y %H:%M:%S")
                published = published.replace(tzinfo=timezone.utc)
            except ValueError:
                pass
        
        # Generate ID
        alert_id = hashlib.md5(f"{title}{pub_date}".encode()).hexdigest()[:12]
        
        return HealthAlert(
            id=f"who_{alert_id}",
            title=title,
            description=description[:500],
            disease_name=disease,
            disease_category=category,
            risk_level=risk_level,
            outbreak_status=status,
            affected_countries=countries,
            case_count=cases,
            death_count=deaths,
            recommendations=self._get_recommendations(category, risk_level),
            vaccination_required=self._get_vaccination_status(disease),
            traveler_relevant=traveler_relevant,
            source_name=self.SOURCE_NAME,
            source_url=link,
            published_date=published
        )
    
    def _extract_disease(self, title: str, description: str) -> str:
        """Extract disease name from text."""
        text = f"{title} {description}".lower()
        
        for disease in DISEASE_CATEGORY_MAP.keys():
            if disease in text:
                return disease.title()
        
        # Try to extract from title pattern "Disease - Country"
        if " - " in title:
            return title.split(" - ")[0].strip()
        
        return "Unknown"
    
    def _get_category(self, disease: str) -> DiseaseCategory:
        """Get category for disease."""
        disease_lower = disease.lower()
        
        for key, category in DISEASE_CATEGORY_MAP.items():
            if key in disease_lower:
                return category
        
        return DiseaseCategory.OTHER
    
    def _extract_countries(self, title: str, description: str) -> List[str]:
        """Extract country names from text."""
        # Common country patterns in WHO alerts
        countries = []
        
        # Country at end of title: "Disease - Country"
        if " - " in title:
            parts = title.split(" - ")
            if len(parts) >= 2:
                countries.append(parts[-1].strip())
        
        return countries or ["Global"]
    
    def _extract_counts(self, text: str) -> tuple:
        """Extract case and death counts."""
        cases = 0
        deaths = 0
        
        # Pattern: "X cases" or "X confirmed cases"
        case_match = re.search(r'(\d+)\s+(?:confirmed\s+)?cases?', text, re.I)
        if case_match:
            cases = int(case_match.group(1))
        
        # Pattern: "X deaths" or "X fatalities"
        death_match = re.search(r'(\d+)\s+(?:deaths?|fatalities)', text, re.I)
        if death_match:
            deaths = int(death_match.group(1))
        
        return cases, deaths
    
    def _determine_status(self, text: str) -> OutbreakStatus:
        """Determine outbreak status from description."""
        text_lower = text.lower()
        
        if "new outbreak" in text_lower or "first case" in text_lower:
            return OutbreakStatus.NEW
        elif "escalating" in text_lower or "increasing" in text_lower:
            return OutbreakStatus.ESCALATING
        elif "declining" in text_lower or "decreasing" in text_lower:
            return OutbreakStatus.DECLINING
        elif "resolved" in text_lower or "ended" in text_lower:
            return OutbreakStatus.RESOLVED
        
        return OutbreakStatus.ONGOING
    
    def _get_recommendations(
        self, 
        category: DiseaseCategory, 
        risk_level: HealthRiskLevel
    ) -> List[str]:
        """Get health recommendations."""
        recommendations = []
        
        if category == DiseaseCategory.VECTOR_BORNE:
            recommendations.extend([
                "Use insect repellent with DEET",
                "Wear long sleeves and pants",
                "Sleep under insecticide-treated bed nets"
            ])
        elif category == DiseaseCategory.GASTROINTESTINAL:
            recommendations.extend([
                "Drink only bottled or purified water",
                "Avoid ice in drinks",
                "Eat only thoroughly cooked foods"
            ])
        elif category == DiseaseCategory.RESPIRATORY:
            recommendations.extend([
                "Wear a face mask in crowded areas",
                "Practice frequent hand hygiene",
                "Avoid close contact with sick individuals"
            ])
        
        if risk_level >= HealthRiskLevel.HIGH:
            recommendations.append("Consider postponing non-essential travel")
        
        return recommendations
    
    def _get_vaccination_status(self, disease: str) -> VaccinationStatus:
        """Get vaccination requirement for disease."""
        disease_lower = disease.lower()
        
        required_vaccines = ["yellow fever"]
        recommended_vaccines = ["measles", "polio", "diphtheria", "typhoid", 
                                "hepatitis a", "hepatitis b", "japanese encephalitis",
                                "meningitis", "rabies"]
        
        if any(v in disease_lower for v in required_vaccines):
            return VaccinationStatus.REQUIRED
        elif any(v in disease_lower for v in recommended_vaccines):
            return VaccinationStatus.RECOMMENDED
        
        return VaccinationStatus.NONE
    
    def _get_sample_alerts(self) -> List[HealthAlert]:
        """Sample WHO alerts for demo."""
        return [
            HealthAlert(
                id="who_sample_1",
                title="Cholera - Democratic Republic of the Congo",
                description="An outbreak of cholera has been reported in eastern DRC with 500 confirmed cases and 15 deaths.",
                disease_name="Cholera",
                disease_category=DiseaseCategory.GASTROINTESTINAL,
                risk_level=HealthRiskLevel.HIGH,
                outbreak_status=OutbreakStatus.ONGOING,
                affected_countries=["Democratic Republic of the Congo"],
                case_count=500,
                death_count=15,
                recommendations=[
                    "Drink only bottled or purified water",
                    "Avoid ice in drinks",
                    "Eat only thoroughly cooked foods"
                ],
                traveler_relevant=True,
                source_name=self.SOURCE_NAME,
                source_url="https://www.who.int/csr/don",
                published_date=datetime.now(timezone.utc) - timedelta(days=2)
            ),
            HealthAlert(
                id="who_sample_2",
                title="Dengue - Brazil",
                description="Brazil reports increased dengue activity with over 2 million cases in 2025.",
                disease_name="Dengue",
                disease_category=DiseaseCategory.VECTOR_BORNE,
                risk_level=HealthRiskLevel.MODERATE,
                outbreak_status=OutbreakStatus.ESCALATING,
                affected_countries=["Brazil"],
                case_count=2000000,
                death_count=500,
                recommendations=[
                    "Use insect repellent with DEET",
                    "Wear long sleeves and pants",
                    "Stay in air-conditioned accommodations"
                ],
                traveler_relevant=True,
                source_name=self.SOURCE_NAME,
                published_date=datetime.now(timezone.utc) - timedelta(days=1)
            )
        ]
