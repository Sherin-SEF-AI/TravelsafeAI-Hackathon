"""
TravelSafe AI - Health Risk Scorer

Calculates health risk based on disease outbreaks and medical infrastructure.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging

from ..base import (
    BaseCategoryScorer, CategoryScore, ScoreFactor, 
    GeoLocation, TimeContext, RiskCategory, ConfidenceLevel
)

logger = logging.getLogger(__name__)


# Medical infrastructure quality by country (sample data)
MEDICAL_QUALITY_SCORES = {
    "US": 0.90, "GB": 0.90, "DE": 0.92, "JP": 0.95, "SG": 0.92,
    "FR": 0.88, "AU": 0.90, "CA": 0.88, "KR": 0.90, "IL": 0.88,
    "TH": 0.75, "IN": 0.60, "BR": 0.65, "MX": 0.70, "ZA": 0.65,
    "NG": 0.40, "ET": 0.35, "KE": 0.50, "EG": 0.60, "MA": 0.60,
    "default": 0.50
}

# Disease risk categories
DISEASE_SEVERITY = {
    "hemorrhagic": 20,  # Ebola, Marburg
    "pandemic": 15,
    "respiratory": 10,
    "vector_borne": 8,  # Malaria, Dengue
    "gastrointestinal": 6,  # Cholera, Typhoid
    "vaccine_preventable": 5,
    "water_borne": 5,
    "default": 4
}


class HealthRiskScorer(BaseCategoryScorer):
    """
    Health risk scorer.
    
    Considers:
    - Disease prevalence and outbreaks
    - Medical infrastructure quality
    - Hospital accessibility
    - Water/food safety
    """
    
    CATEGORY = RiskCategory.HEALTH
    
    def __init__(self):
        self._outbreak_data = self._load_sample_outbreaks()
    
    async def calculate_score(
        self,
        location: GeoLocation,
        time_context: Optional[TimeContext] = None,
        radius_km: float = 50.0
    ) -> CategoryScore:
        """Calculate health risk score."""
        
        factors = []
        country = (location.country_code or "").upper()
        
        # Baseline score from medical infrastructure
        med_quality = MEDICAL_QUALITY_SCORES.get(country, MEDICAL_QUALITY_SCORES["default"])
        baseline_score = med_quality * 100
        
        # Check for active outbreaks
        outbreaks = self._get_outbreaks(country)
        outbreak_penalty = 0
        
        for outbreak in outbreaks:
            severity = DISEASE_SEVERITY.get(
                outbreak["category"],
                DISEASE_SEVERITY["default"]
            )
            
            # Status multiplier
            status_mult = {
                "escalating": 1.5,
                "ongoing": 1.0,
                "declining": 0.5,
                "new": 1.2
            }.get(outbreak.get("status", "ongoing"), 1.0)
            
            penalty = severity * status_mult
            outbreak_penalty += penalty
            
            severity_text = "critical" if severity >= 15 else ("warning" if severity >= 8 else "info")
            
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"Active {outbreak['disease']} outbreak reported in region",
                impact=-penalty,
                severity=severity_text,
                source="WHO/CDC"
            ))
        
        # Hospital accessibility factor
        hospital_distance = await self._estimate_hospital_distance(location)
        
        if hospital_distance > 60:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"Nearest hospital with emergency services estimated {hospital_distance}+ minutes away",
                impact=-15,
                severity="warning",
                source="Medical Infrastructure"
            ))
        elif hospital_distance > 30:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description=f"Nearest emergency hospital approximately {hospital_distance} minutes away",
                impact=-5,
                severity="info",
                source="Medical Infrastructure"
            ))
        
        # Water/food safety (based on CDC guidance)
        water_safety = self._get_water_safety(country)
        if water_safety < 0.7:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description="Tap water not recommended for drinking - use bottled water",
                impact=-8,
                severity="warning",
                source="CDC Travel Health"
            ))
        
        # Medical quality factor
        if med_quality < 0.5:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description="Medical facilities may have limited capabilities and equipment",
                impact=-12,
                severity="warning",
                source="Healthcare Index"
            ))
        elif med_quality >= 0.9:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description="Excellent medical facilities available",
                impact=5,
                severity="info",
                source="Healthcare Index"
            ))
        
        # Calculate final score
        import math
        penalty_reduction = math.log1p(outbreak_penalty) * 10
        final_score = max(0, baseline_score - penalty_reduction)
        
        # Adjust for water safety
        if water_safety < 0.7:
            final_score *= 0.95
        
        if not factors:
            factors.append(ScoreFactor(
                category=self.CATEGORY,
                description="No significant health concerns identified",
                impact=0,
                severity="info"
            ))
        
        return CategoryScore(
            category=self.CATEGORY,
            score=final_score,
            factors=factors,
            confidence=self.get_confidence(location),
            data_freshness=self.get_data_freshness(location)
        )
    
    def get_data_freshness(self, location: GeoLocation) -> timedelta:
        return timedelta(hours=12)
    
    def get_confidence(self, location: GeoLocation) -> ConfidenceLevel:
        country = (location.country_code or "").upper()
        if country in MEDICAL_QUALITY_SCORES:
            return ConfidenceLevel.HIGH
        return ConfidenceLevel.MEDIUM
    
    def _get_outbreaks(self, country: str) -> List[Dict]:
        """Get active disease outbreaks for country."""
        return [o for o in self._outbreak_data if country in o.get("countries", [])]
    
    async def _estimate_hospital_distance(self, location: GeoLocation) -> int:
        """Estimate time to nearest hospital in minutes."""
        # In production, would use medical facility database
        country = (location.country_code or "").upper()
        
        # Urban areas have closer hospitals
        if location.city:
            base_time = 15
        else:
            base_time = 45
        
        # Adjust by country infrastructure
        quality = MEDICAL_QUALITY_SCORES.get(country, 0.5)
        return int(base_time / quality)
    
    def _get_water_safety(self, country: str) -> float:
        """Get water safety score for country."""
        safe_water = {"US", "GB", "DE", "JP", "SG", "AU", "CA", "NZ", "CH", "AT"}
        moderate_water = {"FR", "IT", "ES", "PT", "GR", "KR", "IL"}
        
        if country.upper() in safe_water:
            return 1.0
        elif country.upper() in moderate_water:
            return 0.8
        else:
            return 0.5
    
    def _load_sample_outbreaks(self) -> List[Dict]:
        """Sample outbreak data."""
        return [
            {"disease": "Dengue Fever", "category": "vector_borne", 
             "countries": ["BR", "TH", "PH", "VN", "ID"], "status": "ongoing"},
            {"disease": "Cholera", "category": "gastrointestinal",
             "countries": ["CD", "ET", "NG"], "status": "escalating"},
            {"disease": "Malaria", "category": "vector_borne",
             "countries": ["KE", "TZ", "UG", "GH", "NG"], "status": "ongoing"},
            {"disease": "Mpox", "category": "zoonotic",
             "countries": ["CD"], "status": "new"},
        ]
