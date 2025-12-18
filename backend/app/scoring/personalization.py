"""
TravelSafe AI - Personal Risk Adjustment Service

Modifies scores based on user profile for personalized risk assessment.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import logging

from .base import (
    AggregatedScore, ScoreFactor, GeoLocation, UserProfile, RiskCategory
)

logger = logging.getLogger(__name__)


# Gender-specific risk adjustments by country (sample data)
# Positive = safer, Negative = less safe
GENDER_ADJUSTMENTS = {
    # Countries with notable gender-specific risks
    "IN": {"female": -10, "male": 0},
    "EG": {"female": -12, "male": 0},
    "MA": {"female": -8, "male": 0},
    "AF": {"female": -20, "male": -5},
    "SA": {"female": -10, "male": 0},
    "PK": {"female": -10, "male": 0},
    # Default (no adjustment)
    "default": {"female": 0, "male": 0}
}

# Age-specific adjustments
AGE_ADJUSTMENTS = {
    "child": {"health": 1.2},           # Health more important for children
    "adult": {},                         # No adjustment
    "elderly": {"health": 1.4, "infrastructure": 1.3}  # Health and infra more important
}

# Solo traveler adjustments
SOLO_ADJUSTMENTS = {
    RiskCategory.VIOLENT_CRIME: -5,     # Slightly higher risk
    RiskCategory.PETTY_CRIME: -3,       # Slightly higher risk
    RiskCategory.SCAMS: -5,             # More likely to be targeted
    RiskCategory.HEALTH: -8,            # No one to help in emergency
}


class PersonalRiskAdjustmentService:
    """
    Adjusts safety scores based on user profile.
    
    Considers:
    - Travel party size (solo vs group)
    - Gender (in destinations with gender-specific risks)
    - Age (elderly travelers, children)
    - Medical conditions
    """
    
    def apply_adjustments(
        self,
        score: AggregatedScore,
        profile: UserProfile
    ) -> AggregatedScore:
        """
        Apply personal risk adjustments.
        
        Args:
            score: Original aggregated score
            profile: User profile
            
        Returns:
            Personalized score with documented adjustments
        """
        adjustments = []
        
        # Solo traveler adjustments
        if profile.travel_party_size == 1:
            solo_adj = self._apply_solo_adjustments(score)
            adjustments.extend(solo_adj)
        
        # Gender-based adjustments
        if profile.gender:
            gender_adj = self._apply_gender_adjustments(score, profile.gender)
            adjustments.extend(gender_adj)
        
        # Age-based adjustments
        if profile.age_range:
            age_adj = self._apply_age_adjustments(score, profile.age_range)
            adjustments.extend(age_adj)
        
        # Medical condition adjustments
        if profile.medical_conditions:
            med_adj = self._apply_medical_adjustments(score, profile.medical_conditions)
            adjustments.extend(med_adj)
        
        # Mark score as personalized
        score.personalization_applied = True
        score.personal_adjustments = adjustments
        
        # Recalculate overall score
        self._recalculate_overall(score)
        
        return score
    
    def _apply_solo_adjustments(self, score: AggregatedScore) -> List[ScoreFactor]:
        """Apply adjustments for solo travelers."""
        adjustments = []
        
        for category, adjustment in SOLO_ADJUSTMENTS.items():
            if category in score.category_scores:
                score.category_scores[category].score += adjustment
                score.category_scores[category].score = max(0, min(100, 
                    score.category_scores[category].score))
        
        adjustments.append(ScoreFactor(
            category=RiskCategory.VIOLENT_CRIME,
            description="Solo traveler - take extra precautions, share itinerary with contacts",
            impact=sum(SOLO_ADJUSTMENTS.values()),
            severity="info",
            source="Personal Profile"
        ))
        
        return adjustments
    
    def _apply_gender_adjustments(
        self,
        score: AggregatedScore,
        gender: str
    ) -> List[ScoreFactor]:
        """Apply gender-based adjustments for specific destinations."""
        adjustments = []
        
        country = (score.location.country_code or "").upper()
        gender_data = GENDER_ADJUSTMENTS.get(country, GENDER_ADJUSTMENTS["default"])
        
        adjustment = gender_data.get(gender.lower(), 0)
        
        if adjustment != 0:
            # Apply to violent crime and petty crime
            if RiskCategory.VIOLENT_CRIME in score.category_scores:
                score.category_scores[RiskCategory.VIOLENT_CRIME].score += adjustment
            
            severity = "warning" if adjustment <= -10 else "info"
            
            if gender.lower() == "female" and adjustment < 0:
                adjustments.append(ScoreFactor(
                    category=RiskCategory.VIOLENT_CRIME,
                    description="Women may face additional safety considerations - dress conservatively, avoid isolated areas",
                    impact=adjustment,
                    severity=severity,
                    source="Gender-Specific Advisory"
                ))
        
        return adjustments
    
    def _apply_age_adjustments(
        self,
        score: AggregatedScore,
        age_range: str
    ) -> List[ScoreFactor]:
        """Apply age-based adjustments."""
        adjustments = []
        
        age_data = AGE_ADJUSTMENTS.get(age_range.lower(), {})
        
        if "health" in age_data:
            # Increase importance of health score
            health_mult = age_data["health"]
            
            if RiskCategory.HEALTH in score.category_scores:
                health_score = score.category_scores[RiskCategory.HEALTH].score
                
                # If health score is low, it's more impactful for this age group
                if health_score < 70:
                    impact = -(100 - health_score) * (health_mult - 1) / 5
                    
                    adjustments.append(ScoreFactor(
                        category=RiskCategory.HEALTH,
                        description=f"Medical infrastructure concerns especially important for {age_range} travelers",
                        impact=impact,
                        severity="warning" if health_score < 50 else "info",
                        source="Age-Specific Advisory"
                    ))
        
        if "infrastructure" in age_data and age_range.lower() == "elderly":
            adjustments.append(ScoreFactor(
                category=RiskCategory.INFRASTRUCTURE,
                description="Consider transportation accessibility and terrain when planning",
                impact=-3,
                severity="info",
                source="Accessibility Advisory"
            ))
        
        return adjustments
    
    def _apply_medical_adjustments(
        self,
        score: AggregatedScore,
        conditions: List[str]
    ) -> List[ScoreFactor]:
        """Apply adjustments for medical conditions."""
        adjustments = []
        
        # Common conditions that affect travel
        respiratory_conditions = ["asthma", "copd", "respiratory"]
        cardiac_conditions = ["heart", "cardiac", "cardiovascular"]
        mobility_conditions = ["wheelchair", "mobility", "walking difficulty"]
        
        conditions_lower = [c.lower() for c in conditions]
        
        # Respiratory conditions - air quality more important
        if any(cond in " ".join(conditions_lower) for cond in respiratory_conditions):
            adjustments.append(ScoreFactor(
                category=RiskCategory.HEALTH,
                description="Monitor air quality - respiratory conditions increase sensitivity",
                impact=-8,
                severity="warning",
                source="Medical Advisory"
            ))
        
        # Cardiac conditions - emergency services more important
        if any(cond in " ".join(conditions_lower) for cond in cardiac_conditions):
            health_score = score.category_scores.get(RiskCategory.HEALTH)
            if health_score and health_score.score < 70:
                adjustments.append(ScoreFactor(
                    category=RiskCategory.HEALTH,
                    description="Verify access to cardiac care facilities before travel",
                    impact=-10,
                    severity="warning",
                    source="Medical Advisory"
                ))
        
        # Mobility conditions
        if any(cond in " ".join(conditions_lower) for cond in mobility_conditions):
            adjustments.append(ScoreFactor(
                category=RiskCategory.INFRASTRUCTURE,
                description="Research accessibility of transportation and attractions",
                impact=-5,
                severity="info",
                source="Accessibility Advisory"
            ))
        
        return adjustments
    
    def _recalculate_overall(self, score: AggregatedScore):
        """Recalculate overall score after adjustments."""
        from .aggregator import DEFAULT_WEIGHTS
        
        weighted_sum = 0
        weight_total = 0
        
        for category, cat_score in score.category_scores.items():
            weight = DEFAULT_WEIGHTS.get(category, 0.1)
            weighted_sum += cat_score.score * weight
            weight_total += weight
        
        if weight_total > 0:
            score.overall_score = weighted_sum / weight_total
