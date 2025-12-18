"""
TravelSafe AI - Incident Verification Workflow

Manages verification status and reputation-based scoring.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from dataclasses import dataclass, field
import logging

from .base import (
    IncidentRecord, VerificationStatus, SourceType, IncidentSeverity
)
from .correlation import CorrelatedIncident

logger = logging.getLogger(__name__)


@dataclass
class VerificationRule:
    """Rule for automatic verification."""
    source_type: SourceType
    initial_status: VerificationStatus
    min_confidence: float
    auto_upgrade_threshold: float  # Confidence needed to auto-verify


# Default verification rules
DEFAULT_RULES = {
    SourceType.OFFICIAL: VerificationRule(
        source_type=SourceType.OFFICIAL,
        initial_status=VerificationStatus.VERIFIED,
        min_confidence=0.9,
        auto_upgrade_threshold=0.0  # Always verified
    ),
    SourceType.CONFLICT_DATA: VerificationRule(
        source_type=SourceType.CONFLICT_DATA,
        initial_status=VerificationStatus.VERIFIED,
        min_confidence=0.9,
        auto_upgrade_threshold=0.0
    ),
    SourceType.NEWS: VerificationRule(
        source_type=SourceType.NEWS,
        initial_status=VerificationStatus.PENDING_REVIEW,
        min_confidence=0.6,
        auto_upgrade_threshold=0.85  # High confidence news auto-verified
    ),
    SourceType.SOCIAL_MEDIA: VerificationRule(
        source_type=SourceType.SOCIAL_MEDIA,
        initial_status=VerificationStatus.UNVERIFIED,
        min_confidence=0.3,
        auto_upgrade_threshold=0.9  # Only very high confidence
    ),
    SourceType.USER_REPORT: VerificationRule(
        source_type=SourceType.USER_REPORT,
        initial_status=VerificationStatus.UNVERIFIED,
        min_confidence=0.4,
        auto_upgrade_threshold=0.95
    ),
}


@dataclass
class UserReputation:
    """User reputation for incident reporting."""
    user_id: str
    reports_submitted: int = 0
    verified_reports: int = 0
    disputed_reports: int = 0
    reputation_score: float = 0.5
    
    def calculate_score(self) -> float:
        """Calculate reputation based on history."""
        if self.reports_submitted == 0:
            return 0.5
        
        verified_ratio = self.verified_reports / self.reports_submitted
        disputed_ratio = self.disputed_reports / self.reports_submitted
        
        score = 0.5 + (verified_ratio * 0.4) - (disputed_ratio * 0.3)
        
        # Bonus for many verified reports
        if self.verified_reports >= 10:
            score += 0.1
        
        return max(0.1, min(1.0, score))


class VerificationWorkflow:
    """
    Manages incident verification workflow.
    
    Features:
    - Rule-based initial verification
    - Reputation-based user scoring
    - Corroboration upgrades
    - Manual review queue
    """
    
    def __init__(self, rules: Optional[Dict[SourceType, VerificationRule]] = None):
        self.rules = rules or DEFAULT_RULES
        
        # User reputation cache
        self._user_reputations: Dict[str, UserReputation] = {}
        
        # Manual review queue
        self._review_queue: List[str] = []  # IncidentRecord IDs
        
        # Verification stats
        self._stats = {
            "auto_verified": 0,
            "pending_review": 0,
            "manually_verified": 0,
            "disputed": 0
        }
    
    def process_incident(
        self,
        incident: IncidentRecord,
        user_id: Optional[str] = None
    ) -> IncidentRecord:
        """
        Process incident through verification workflow.
        
        Returns updated incident with verification status.
        """
        # Get rule for source type
        rule = self.rules.get(incident.source_type)
        
        if not rule:
            incident.verification_status = VerificationStatus.UNVERIFIED
            return incident
        
        # Apply initial status
        incident.verification_status = rule.initial_status
        
        # User reputation adjustment
        if user_id and incident.source_type == SourceType.USER_REPORT:
            reputation = self._get_user_reputation(user_id)
            incident.confidence_score *= reputation.reputation_score
        
        # Auto-upgrade check
        if incident.confidence_score >= rule.auto_upgrade_threshold:
            if incident.verification_status != VerificationStatus.VERIFIED:
                incident.verification_status = VerificationStatus.VERIFIED
                self._stats["auto_verified"] += 1
                logger.info(f"Auto-verified incident {incident.id} (confidence: {incident.confidence_score:.2f})")
        
        # Add to review queue if pending
        if incident.verification_status == VerificationStatus.PENDING_REVIEW:
            self._review_queue.append(incident.id)
            self._stats["pending_review"] += 1
        
        return incident
    
    def process_correlated(self, correlated: CorrelatedIncident) -> CorrelatedIncident:
        """
        Process correlated incident through verification.
        
        Applies corroboration rules.
        """
        # Check for official sources
        source_types = {s.source_type for s in correlated.sources}
        
        if SourceType.OFFICIAL in source_types or SourceType.CONFLICT_DATA in source_types:
            correlated.verification_status = VerificationStatus.VERIFIED
            return correlated
        
        # Corroboration check
        if correlated.source_count >= 3:
            correlated.verification_status = VerificationStatus.VERIFIED
            self._stats["auto_verified"] += 1
        elif correlated.source_count >= 2:
            correlated.verification_status = VerificationStatus.CORROBORATED
        
        # High-confidence news from reputable source
        for source in correlated.sources:
            if source.source_type == SourceType.NEWS and source.confidence_score >= 0.9:
                correlated.verification_status = VerificationStatus.VERIFIED
                break
        
        return correlated
    
    def manual_verify(
        self,
        incident_id: str,
        verified: bool,
        reviewer_notes: str = ""
    ) -> None:
        """
        Manually verify or dispute an incident.
        """
        if incident_id in self._review_queue:
            self._review_queue.remove(incident_id)
        
        if verified:
            self._stats["manually_verified"] += 1
            logger.info(f"Manually verified: {incident_id}")
        else:
            self._stats["disputed"] += 1
            logger.info(f"Disputed: {incident_id}")
    
    def update_user_reputation(
        self,
        user_id: str,
        report_id: str,
        verified: bool
    ):
        """Update user reputation based on report outcome."""
        reputation = self._get_user_reputation(user_id)
        
        if verified:
            reputation.verified_reports += 1
        else:
            reputation.disputed_reports += 1
        
        reputation.reputation_score = reputation.calculate_score()
        
        logger.info(f"User {user_id} reputation updated: {reputation.reputation_score:.2f}")
    
    def _get_user_reputation(self, user_id: str) -> UserReputation:
        """Get or create user reputation."""
        if user_id not in self._user_reputations:
            self._user_reputations[user_id] = UserReputation(user_id=user_id)
        return self._user_reputations[user_id]
    
    def get_review_queue(self) -> List[str]:
        """Get incidents pending manual review."""
        return list(self._review_queue)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get verification workflow statistics."""
        return {
            **self._stats,
            "queue_size": len(self._review_queue),
            "users_tracked": len(self._user_reputations)
        }
