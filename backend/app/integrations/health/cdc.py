"""
TravelSafe AI - CDC Travel Health Notices Integration

Fetches CDC travel health notices and destination health information.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging
import hashlib

from .base import (
    HealthDataSourceBase, HealthAlert, DiseaseCategory,
    HealthRiskLevel, OutbreakStatus, VaccinationStatus,
    VaccinationRecommendation
)

logger = logging.getLogger(__name__)


# CDC Watch Levels
CDC_WATCH_LEVELS = {
    1: {"name": "Watch", "risk": HealthRiskLevel.LOW, "action": "Practice usual precautions"},
    2: {"name": "Alert", "risk": HealthRiskLevel.MODERATE, "action": "Practice enhanced precautions"},
    3: {"name": "Warning", "risk": HealthRiskLevel.HIGH, "action": "Avoid nonessential travel"},
}


class CDCTravelHealthIntegration(HealthDataSourceBase):
    """
    CDC Travel Health Notices integration.
    
    Provides:
    - Travel health notices (Watch/Alert/Warning)
    - Destination-specific health information
    - Vaccination recommendations
    """
    
    SOURCE_NAME = "CDC"
    NOTICES_URL = "https://www.cdc.gov/travel/notices"
    DESTINATIONS_URL = "https://wwwnc.cdc.gov/travel/destinations/list"
    
    def __init__(self):
        super().__init__()
        
        # Cache vaccination recommendations by country
        self._vaccination_cache: Dict[str, List[VaccinationRecommendation]] = {}
    
    async def fetch_alerts(
        self,
        countries: Optional[List[str]] = None
    ) -> List[HealthAlert]:
        """Fetch CDC travel health notices."""
        logger.info(f"[{self.SOURCE_NAME}] Fetching travel health notices")
        
        # In production, would scrape CDC website or use their API
        # Using sample data for demo
        alerts = self._get_sample_notices()
        
        if countries:
            countries_lower = [c.lower() for c in countries]
            alerts = [
                a for a in alerts
                if any(c.lower() in countries_lower for c in a.affected_countries)
            ]
        
        return alerts
    
    async def get_destination_health(self, country: str) -> Dict[str, Any]:
        """
        Get comprehensive health information for a destination.
        
        Returns vaccinations, health risks, and precautions.
        """
        logger.info(f"[{self.SOURCE_NAME}] Getting health info for {country}")
        
        # Check cache
        if country in self._vaccination_cache:
            vaccinations = self._vaccination_cache[country]
        else:
            vaccinations = self._get_vaccination_recommendations(country)
            self._vaccination_cache[country] = vaccinations
        
        # Get country-specific risks
        risks = self._get_country_risks(country)
        
        return {
            "country": country,
            "vaccinations": [
                {
                    "vaccine": v.vaccine_name,
                    "disease": v.disease,
                    "status": v.status.value,
                    "notes": v.notes,
                    "timing": v.timing
                }
                for v in vaccinations
            ],
            "health_risks": risks,
            "general_precautions": self._get_general_precautions(country),
            "source": self.SOURCE_NAME
        }
    
    def _get_vaccination_recommendations(self, country: str) -> List[VaccinationRecommendation]:
        """Get vaccination recommendations for country."""
        recommendations = []
        
        # Routine vaccines (all destinations)
        recommendations.extend([
            VaccinationRecommendation(
                vaccine_name="Measles-Mumps-Rubella (MMR)",
                disease="Measles, Mumps, Rubella",
                status=VaccinationStatus.ROUTINE,
                notes="Make sure you are up-to-date"
            ),
            VaccinationRecommendation(
                vaccine_name="Tetanus-Diphtheria-Pertussis (Tdap)",
                disease="Tetanus, Diphtheria, Pertussis",
                status=VaccinationStatus.ROUTINE,
                timing="Every 10 years"
            ),
            VaccinationRecommendation(
                vaccine_name="COVID-19",
                disease="COVID-19",
                status=VaccinationStatus.RECOMMENDED,
                notes="Stay up to date with boosters"
            )
        ])
        
        # Region-specific vaccines
        country_lower = country.lower()
        
        # Yellow Fever belt (Africa/South America)
        yellow_fever_countries = [
            "brazil", "colombia", "peru", "ecuador", "kenya", 
            "ethiopia", "uganda", "congo", "nigeria", "cameroon"
        ]
        if country_lower in yellow_fever_countries:
            recommendations.append(VaccinationRecommendation(
                vaccine_name="Yellow Fever",
                disease="Yellow Fever",
                status=VaccinationStatus.REQUIRED,
                notes="Required for entry. Certificate valid for life.",
                timing="At least 10 days before travel"
            ))
        
        # Hepatitis A (most developing countries)
        if country_lower not in ["usa", "canada", "japan", "australia", "new zealand"]:
            recommendations.append(VaccinationRecommendation(
                vaccine_name="Hepatitis A",
                disease="Hepatitis A",
                status=VaccinationStatus.RECOMMENDED,
                notes="Especially if eating/drinking outside major hotels",
                timing="At least 2 weeks before travel"
            ))
        
        # Malaria areas
        malaria_countries = [
            "india", "kenya", "tanzania", "uganda", "nigeria",
            "cameroon", "congo", "ghana", "mozambique", "zambia"
        ]
        if country_lower in malaria_countries:
            recommendations.append(VaccinationRecommendation(
                vaccine_name="Malaria Prophylaxis",
                disease="Malaria",
                status=VaccinationStatus.RECOMMENDED,
                notes="Not a vaccine - antimalarial medication required",
                timing="Start before travel, continue after return"
            ))
        
        return recommendations
    
    def _get_country_risks(self, country: str) -> List[Dict]:
        """Get health risks for country."""
        risks = []
        country_lower = country.lower()
        
        # Tropical disease risks
        tropical_countries = [
            "brazil", "thailand", "vietnam", "india", "indonesia",
            "philippines", "malaysia", "kenya", "tanzania"
        ]
        if country_lower in tropical_countries:
            risks.extend([
                {"risk": "Dengue", "level": "high", "season": "Rainy season"},
                {"risk": "Travelers' Diarrhea", "level": "moderate"}
            ])
        
        # High altitude
        high_altitude = ["peru", "bolivia", "nepal", "tibet", "ecuador"]
        if country_lower in high_altitude:
            risks.append({
                "risk": "Altitude Sickness",
                "level": "moderate",
                "notes": "Acclimatize gradually above 2500m"
            })
        
        return risks
    
    def _get_general_precautions(self, country: str) -> List[str]:
        """Get general health precautions."""
        precautions = [
            "Wash hands frequently with soap and water",
            "Use hand sanitizer when soap unavailable",
            "Ensure food is thoroughly cooked",
            "Drink only bottled or purified water",
            "Carry basic first aid and medications"
        ]
        
        return precautions
    
    def _parse_response(self, data: Any) -> List[HealthAlert]:
        """Parse CDC response."""
        return []
    
    def _get_sample_notices(self) -> List[HealthAlert]:
        """Sample CDC travel health notices."""
        return [
            HealthAlert(
                id="cdc_notice_1",
                title="Level 3 Warning: Avoid Nonessential Travel",
                description="Due to outbreak of Mpox in the Democratic Republic of the Congo, CDC recommends avoiding nonessential travel.",
                disease_name="Mpox",
                disease_category=DiseaseCategory.ZOONOTIC,
                risk_level=HealthRiskLevel.HIGH,
                outbreak_status=OutbreakStatus.ONGOING,
                affected_countries=["Democratic Republic of the Congo"],
                recommendations=[
                    "Avoid nonessential travel",
                    "If travel is essential, avoid close contact with sick people",
                    "Seek medical care immediately if symptoms develop"
                ],
                traveler_relevant=True,
                source_name=self.SOURCE_NAME,
                source_url="https://www.cdc.gov/travel/notices",
                published_date=datetime.now(timezone.utc) - timedelta(days=5)
            ),
            HealthAlert(
                id="cdc_notice_2",
                title="Level 2 Alert: Enhanced Precautions - Japan",
                description="Increased cases of measles reported in Japan. Ensure MMR vaccination is up to date before travel.",
                disease_name="Measles",
                disease_category=DiseaseCategory.VACCINE_PREVENTABLE,
                risk_level=HealthRiskLevel.MODERATE,
                outbreak_status=OutbreakStatus.ONGOING,
                affected_countries=["Japan"],
                case_count=150,
                recommendations=[
                    "Ensure MMR vaccination is up to date",
                    "Practice enhanced hygiene",
                    "Monitor for symptoms for 21 days after return"
                ],
                vaccination_required=VaccinationStatus.RECOMMENDED,
                traveler_relevant=True,
                source_name=self.SOURCE_NAME,
                published_date=datetime.now(timezone.utc) - timedelta(days=3)
            ),
            HealthAlert(
                id="cdc_notice_3",
                title="Level 1 Watch: Dengue - Southeast Asia",
                description="Dengue is common in Southeast Asia. Take precautions against mosquito bites.",
                disease_name="Dengue",
                disease_category=DiseaseCategory.VECTOR_BORNE,
                risk_level=HealthRiskLevel.LOW,
                outbreak_status=OutbreakStatus.ONGOING,
                affected_countries=["Thailand", "Vietnam", "Indonesia", "Philippines"],
                recommendations=[
                    "Use insect repellent",
                    "Wear protective clothing",
                    "Stay in air-conditioned spaces"
                ],
                traveler_relevant=True,
                source_name=self.SOURCE_NAME,
                published_date=datetime.now(timezone.utc) - timedelta(days=10)
            )
        ]
