"""
TravelSafe AI - Health Intelligence Synthesis Service

Combines health data from all sources to generate destination health profiles.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
import logging
import asyncio

from .base import (
    HealthAlert, DiseaseCategory, HealthRiskLevel,
    VaccinationRecommendation, MedicalFacility
)
from .who import WHODiseaseOutbreakIntegration
from .cdc import CDCTravelHealthIntegration
from .facilities import MedicalFacilityService

logger = logging.getLogger(__name__)


@dataclass
class DestinationHealthProfile:
    """Comprehensive health profile for a destination."""
    country: str
    country_code: str
    
    # Overall assessment
    overall_risk_level: HealthRiskLevel
    risk_summary: str
    
    # Active alerts
    active_alerts: List[HealthAlert]
    alert_count: int
    
    # Vaccinations
    vaccinations_required: List[Dict]
    vaccinations_recommended: List[Dict]
    
    # Disease risks
    disease_risks: List[Dict]
    
    # Medical infrastructure
    medical_quality_score: float  # 0-1
    emergency_info: Dict
    
    # Specific warnings
    current_warnings: List[str]
    
    # Metadata
    last_updated: datetime
    sources: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "country": self.country,
            "country_code": self.country_code,
            "overall_risk": {
                "level": self.overall_risk_level.value,
                "text": self._risk_text(),
                "summary": self.risk_summary
            },
            "alerts": {
                "count": self.alert_count,
                "active": [a.to_dict() for a in self.active_alerts[:5]]
            },
            "vaccinations": {
                "required": self.vaccinations_required,
                "recommended": self.vaccinations_recommended
            },
            "disease_risks": self.disease_risks,
            "medical_infrastructure": {
                "quality_score": self.medical_quality_score,
                "emergency": self.emergency_info
            },
            "warnings": self.current_warnings,
            "last_updated": self.last_updated.isoformat(),
            "sources": self.sources
        }
    
    def _risk_text(self) -> str:
        texts = {
            HealthRiskLevel.MINIMAL: "Low health risk",
            HealthRiskLevel.LOW: "Minor health concerns",
            HealthRiskLevel.MODERATE: "Moderate health precautions advised",
            HealthRiskLevel.HIGH: "Significant health risks",
            HealthRiskLevel.CRITICAL: "Critical health situation"
        }
        return texts.get(self.overall_risk_level, "Unknown")


class HealthIntelligenceService:
    """
    Health intelligence synthesis service.
    
    Combines data from:
    - WHO Disease Outbreak News
    - CDC Travel Health Notices
    - Medical facility databases
    
    Generates:
    - Destination health profiles
    - Real-time health alerts
    - Vaccination recommendations
    """
    
    def __init__(self, google_api_key: str = ""):
        # Initialize source integrations
        self.who = WHODiseaseOutbreakIntegration()
        self.cdc = CDCTravelHealthIntegration()
        self.facilities = MedicalFacilityService(google_api_key=google_api_key)
        
        # Profile cache
        self._profile_cache: Dict[str, DestinationHealthProfile] = {}
        self._cache_timestamp: Dict[str, datetime] = {}
        self._cache_ttl = timedelta(hours=1)
        
        # Alert callbacks for real-time updates
        self._alert_callbacks: List[callable] = []
    
    async def close(self):
        """Close all source connections."""
        await self.who.close()
        await self.cdc.close()
        await self.facilities.close()
    
    def register_alert_callback(self, callback: callable):
        """Register callback for real-time health alerts."""
        self._alert_callbacks.append(callback)
    
    async def get_destination_profile(
        self,
        country: str,
        country_code: str = "",
        use_cache: bool = True
    ) -> DestinationHealthProfile:
        """
        Get comprehensive health profile for a destination.
        
        Args:
            country: Country name
            country_code: ISO country code
            use_cache: Whether to use cached profile
        """
        cache_key = country.lower()
        
        # Check cache
        if use_cache and cache_key in self._profile_cache:
            if datetime.now(timezone.utc) - self._cache_timestamp[cache_key] < self._cache_ttl:
                return self._profile_cache[cache_key]
        
        logger.info(f"Generating health profile for {country}")
        
        # Fetch from all sources in parallel
        tasks = [
            self.who.fetch_alerts(countries=[country]),
            self.cdc.fetch_alerts(countries=[country]),
            self.cdc.get_destination_health(country)
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        who_alerts = results[0] if isinstance(results[0], list) else []
        cdc_alerts = results[1] if isinstance(results[1], list) else []
        cdc_health = results[2] if isinstance(results[2], dict) else {}
        
        # Combine alerts
        all_alerts = who_alerts + cdc_alerts
        
        # Calculate overall risk
        overall_risk = self._calculate_overall_risk(all_alerts)
        
        # Get vaccination recommendations
        vaccinations = cdc_health.get("vaccinations", [])
        required = [v for v in vaccinations if v.get("status") == "required"]
        recommended = [v for v in vaccinations if v.get("status") in ["recommended", "routine"]]
        
        # Get disease risks
        disease_risks = self._extract_disease_risks(all_alerts, cdc_health)
        
        # Get medical infrastructure info
        medical_score = self._get_medical_quality_score(country)
        
        # Current warnings
        warnings = self._generate_warnings(all_alerts)
        
        # Build profile
        profile = DestinationHealthProfile(
            country=country,
            country_code=country_code,
            overall_risk_level=overall_risk,
            risk_summary=self._generate_risk_summary(all_alerts, overall_risk),
            active_alerts=all_alerts,
            alert_count=len(all_alerts),
            vaccinations_required=required,
            vaccinations_recommended=recommended,
            disease_risks=disease_risks,
            medical_quality_score=medical_score,
            emergency_info=self._get_emergency_info(country),
            current_warnings=warnings,
            last_updated=datetime.now(timezone.utc),
            sources=["WHO", "CDC"]
        )
        
        # Cache
        self._profile_cache[cache_key] = profile
        self._cache_timestamp[cache_key] = datetime.now(timezone.utc)
        
        return profile
    
    async def get_active_alerts(
        self,
        countries: Optional[List[str]] = None
    ) -> List[HealthAlert]:
        """Get all active health alerts."""
        tasks = [
            self.who.fetch_alerts(countries=countries),
            self.cdc.fetch_alerts(countries=countries)
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        all_alerts = []
        for result in results:
            if isinstance(result, list):
                all_alerts.extend(result)
        
        # Sort by risk level
        all_alerts.sort(key=lambda x: x.risk_level.value, reverse=True)
        
        return all_alerts
    
    async def check_for_updates(self, countries: List[str]) -> List[HealthAlert]:
        """
        Check for new health alerts for specified countries.
        
        Called periodically to detect changes.
        """
        current_alerts = await self.get_active_alerts(countries=countries)
        
        # Detect new alerts
        new_alerts = []
        for alert in current_alerts:
            if alert.risk_level.value >= HealthRiskLevel.MODERATE.value:
                # Notify callbacks
                for callback in self._alert_callbacks:
                    try:
                        await callback(alert)
                    except Exception as e:
                        logger.error(f"Alert callback error: {e}")
                
                new_alerts.append(alert)
        
        return new_alerts
    
    def _calculate_overall_risk(self, alerts: List[HealthAlert]) -> HealthRiskLevel:
        """Calculate overall risk from alerts."""
        if not alerts:
            return HealthRiskLevel.MINIMAL
        
        # Get maximum risk level
        max_risk = max(a.risk_level.value for a in alerts)
        
        # Adjust for multiple alerts
        if len(alerts) >= 3:
            max_risk = min(5, max_risk + 1)
        
        return HealthRiskLevel(max_risk)
    
    def _extract_disease_risks(
        self,
        alerts: List[HealthAlert],
        cdc_health: Dict
    ) -> List[Dict]:
        """Extract disease risks from alerts and CDC data."""
        risks = []
        
        # From alerts
        seen_diseases = set()
        for alert in alerts:
            if alert.disease_name and alert.disease_name not in seen_diseases:
                risks.append({
                    "disease": alert.disease_name,
                    "category": alert.disease_category.value,
                    "level": alert.risk_level.value,
                    "status": alert.outbreak_status.value
                })
                seen_diseases.add(alert.disease_name)
        
        # From CDC health risks
        for risk in cdc_health.get("health_risks", []):
            if risk.get("risk") not in seen_diseases:
                risks.append({
                    "disease": risk.get("risk"),
                    "level": 2,  # Default to low
                    "notes": risk.get("notes", "")
                })
        
        return risks
    
    def _generate_warnings(self, alerts: List[HealthAlert]) -> List[str]:
        """Generate warning messages from alerts."""
        warnings = []
        
        for alert in alerts:
            if alert.risk_level.value >= HealthRiskLevel.HIGH.value:
                warnings.append(f"⚠️ {alert.title}")
        
        return warnings[:5]  # Limit to top 5
    
    def _generate_risk_summary(
        self,
        alerts: List[HealthAlert],
        overall_risk: HealthRiskLevel
    ) -> str:
        """Generate human-readable risk summary."""
        if not alerts:
            return "No significant health concerns reported."
        
        if overall_risk == HealthRiskLevel.CRITICAL:
            return "Critical health situation. Avoid travel unless essential."
        elif overall_risk == HealthRiskLevel.HIGH:
            return "Significant health risks present. Enhanced precautions required."
        elif overall_risk == HealthRiskLevel.MODERATE:
            return "Some health concerns. Practice enhanced precautions."
        else:
            return "Minor health concerns. Practice usual precautions."
    
    def _get_medical_quality_score(self, country: str) -> float:
        """Get medical infrastructure quality score."""
        # This would integrate with healthcare quality indices
        # Using simplified scoring for demo
        high_quality = ["japan", "germany", "singapore", "switzerland", "australia"]
        good_quality = ["usa", "uk", "france", "canada", "south korea", "israel"]
        moderate_quality = ["thailand", "india", "brazil", "mexico", "turkey"]
        
        country_lower = country.lower()
        
        if country_lower in high_quality:
            return 0.95
        elif country_lower in good_quality:
            return 0.85
        elif country_lower in moderate_quality:
            return 0.70
        else:
            return 0.50
    
    def _get_emergency_info(self, country: str) -> Dict:
        """Get emergency contact information for country."""
        # Sample emergency numbers (in production, would be comprehensive database)
        emergency_numbers = {
            "usa": {"ambulance": "911", "police": "911"},
            "uk": {"ambulance": "999", "police": "999"},
            "japan": {"ambulance": "119", "police": "110"},
            "india": {"ambulance": "108", "police": "100"},
            "default": {"ambulance": "112", "police": "112"}
        }
        
        return emergency_numbers.get(country.lower(), emergency_numbers["default"])
    
    def get_stats(self) -> Dict[str, Any]:
        """Get service statistics."""
        return {
            "cached_profiles": len(self._profile_cache),
            "sources": ["WHO", "CDC"],
            "who_stats": self.who.get_stats(),
            "cdc_stats": self.cdc.get_stats()
        }
