"""
TravelSafe AI - Score Aggregation Service

Combines category scores into overall safety score with full explainability.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta
import logging
import asyncio

from .base import (
    BaseCategoryScorer, CategoryScore, ScoreFactor, AggregatedScore,
    GeoLocation, TimeContext, UserProfile, RiskCategory, ConfidenceLevel
)
from .scorers import (
    ViolentCrimeScorer,
    PettyCrimeScorer,
    HealthRiskScorer,
    NaturalDisasterScorer,
    PoliticalStabilityScorer,
    InfrastructureScorer,
    ScamPrevalenceScorer
)

logger = logging.getLogger(__name__)


# Default category weights
DEFAULT_WEIGHTS = {
    RiskCategory.VIOLENT_CRIME: 0.25,
    RiskCategory.PETTY_CRIME: 0.20,
    RiskCategory.HEALTH: 0.15,
    RiskCategory.NATURAL_DISASTER: 0.10,
    RiskCategory.POLITICAL_STABILITY: 0.15,
    RiskCategory.INFRASTRUCTURE: 0.05,
    RiskCategory.SCAMS: 0.10,
}


class ScoreAggregationService:
    """
    Aggregates category scores into overall safety score.
    
    Features:
    - Configurable category weights
    - Top factor extraction
    - Confidence calculation
    - Full explainability
    """
    
    def __init__(self, weights: Optional[Dict[RiskCategory, float]] = None):
        self.weights = weights or DEFAULT_WEIGHTS
        
        # Initialize scorers
        self.scorers: Dict[RiskCategory, BaseCategoryScorer] = {
            RiskCategory.VIOLENT_CRIME: ViolentCrimeScorer(),
            RiskCategory.PETTY_CRIME: PettyCrimeScorer(),
            RiskCategory.HEALTH: HealthRiskScorer(),
            RiskCategory.NATURAL_DISASTER: NaturalDisasterScorer(),
            RiskCategory.POLITICAL_STABILITY: PoliticalStabilityScorer(),
            RiskCategory.INFRASTRUCTURE: InfrastructureScorer(),
            RiskCategory.SCAMS: ScamPrevalenceScorer(),
        }
    
    async def calculate_aggregated_score(
        self,
        location: GeoLocation,
        time_context: Optional[TimeContext] = None,
        user_profile: Optional[UserProfile] = None,
        resolution: str = "point"
    ) -> AggregatedScore:
        """
        Calculate aggregated safety score for a location.
        
        Args:
            location: Target location
            time_context: Time context for temporal adjustments
            user_profile: User profile for personalization
            resolution: Geographic resolution
            
        Returns:
            AggregatedScore with all details
        """
        logger.info(f"Calculating aggregated score for {location.latitude}, {location.longitude}")
        
        # Calculate all category scores in parallel
        tasks = []
        for category, scorer in self.scorers.items():
            tasks.append(self._score_category(scorer, location, time_context))
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Collect category scores
        category_scores: Dict[RiskCategory, CategoryScore] = {}
        
        for i, (category, _) in enumerate(self.scorers.items()):
            if isinstance(results[i], CategoryScore):
                category_scores[category] = results[i]
            elif isinstance(results[i], Exception):
                logger.error(f"Scorer error for {category}: {results[i]}")
                # Create fallback score
                category_scores[category] = CategoryScore(
                    category=category,
                    score=50.0,
                    factors=[ScoreFactor(
                        category=category,
                        description="Unable to calculate score - using baseline",
                        impact=0,
                        severity="info"
                    )],
                    confidence=ConfidenceLevel.INSUFFICIENT,
                    data_freshness=timedelta(days=365)
                )
        
        # Calculate weighted average
        overall_score = self._calculate_weighted_average(category_scores)
        
        # Extract top factors
        top_factors = self._extract_top_factors(category_scores)
        
        # Calculate overall confidence
        overall_confidence = self._calculate_overall_confidence(category_scores)
        
        # Build aggregated score
        aggregated = AggregatedScore(
            overall_score=overall_score,
            category_scores=category_scores,
            top_factors=top_factors,
            overall_confidence=overall_confidence,
            location=location,
            resolution=resolution,
            timestamp=datetime.now(timezone.utc)
        )
        
        return aggregated
    
    async def _score_category(
        self,
        scorer: BaseCategoryScorer,
        location: GeoLocation,
        time_context: Optional[TimeContext]
    ) -> CategoryScore:
        """Score a single category."""
        return await scorer.calculate_score(location, time_context)
    
    def _calculate_weighted_average(
        self,
        category_scores: Dict[RiskCategory, CategoryScore]
    ) -> float:
        """Calculate weighted average of category scores."""
        weighted_sum = 0
        weight_total = 0
        
        for category, score in category_scores.items():
            weight = self.weights.get(category, 0.1)
            
            # Reduce weight for low confidence scores
            if score.confidence == ConfidenceLevel.LOW:
                weight *= 0.7
            elif score.confidence == ConfidenceLevel.INSUFFICIENT:
                weight *= 0.3
            
            weighted_sum += score.score * weight
            weight_total += weight
        
        if weight_total == 0:
            return 50.0
        
        return weighted_sum / weight_total
    
    def _extract_top_factors(
        self,
        category_scores: Dict[RiskCategory, CategoryScore],
        max_factors: int = 5
    ) -> List[ScoreFactor]:
        """Extract top impactful factors across all categories."""
        all_factors = []
        
        for score in category_scores.values():
            all_factors.extend(score.factors)
        
        # Sort by absolute impact (most impactful first)
        all_factors.sort(key=lambda f: abs(f.impact), reverse=True)
        
        # Take top factors, preferring negative (risk) factors
        negative = [f for f in all_factors if f.impact < 0]
        positive = [f for f in all_factors if f.impact >= 0]
        
        # Mix: prioritize negative factors
        result = negative[:max_factors]
        remaining_slots = max_factors - len(result)
        if remaining_slots > 0:
            result.extend(positive[:remaining_slots])
        
        return result[:max_factors]
    
    def _calculate_overall_confidence(
        self,
        category_scores: Dict[RiskCategory, CategoryScore]
    ) -> ConfidenceLevel:
        """Calculate overall confidence based on category confidences."""
        confidence_values = {
            ConfidenceLevel.HIGH: 3,
            ConfidenceLevel.MEDIUM: 2,
            ConfidenceLevel.LOW: 1,
            ConfidenceLevel.INSUFFICIENT: 0
        }
        
        total = 0
        count = 0
        
        for score in category_scores.values():
            total += confidence_values.get(score.confidence, 1)
            count += 1
        
        avg = total / count if count > 0 else 1
        
        # Check if any critical category has insufficient data
        critical_categories = [
            RiskCategory.VIOLENT_CRIME,
            RiskCategory.POLITICAL_STABILITY,
            RiskCategory.HEALTH
        ]
        
        for cat in critical_categories:
            if cat in category_scores:
                if category_scores[cat].confidence == ConfidenceLevel.INSUFFICIENT:
                    return ConfidenceLevel.LOW
        
        if avg >= 2.5:
            return ConfidenceLevel.HIGH
        elif avg >= 1.5:
            return ConfidenceLevel.MEDIUM
        else:
            return ConfidenceLevel.LOW
    
    def set_weights(self, weights: Dict[RiskCategory, float]):
        """Update category weights."""
        # Normalize weights to sum to 1
        total = sum(weights.values())
        self.weights = {k: v/total for k, v in weights.items()}
