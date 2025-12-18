"""
TravelSafe AI - Content Contribution Workflow

Review system for community contributions.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from dataclasses import dataclass, field
import logging
import uuid

from ..models.schema import (
    CulturalContent, ContentContribution, Contributor,
    SeverityLevel, SourceType, ReviewStatus
)

logger = logging.getLogger(__name__)


@dataclass
class ReviewQueueItem:
    """Item in the review queue."""
    contribution: ContentContribution
    contributor: Contributor
    existing_content: Optional[CulturalContent] = None
    priority: int = 1  # 1-5, higher = more urgent
    review_deadline: Optional[datetime] = None


class ContentContributionService:
    """
    Manages community content contributions and expert review.
    
    Features:
    - Contribution submission
    - Review queue management
    - Contributor reputation tracking
    - Version control for changes
    """
    
    def __init__(self):
        # In-memory storage (would be database in production)
        self._contributions: Dict[str, ContentContribution] = {}
        self._contributors: Dict[str, Contributor] = {}
        self._review_queue: List[ReviewQueueItem] = []
        
        # Content versions for audit trail
        self._versions: Dict[str, List[Dict]] = {}  # content_id -> version history
    
    async def submit_contribution(
        self,
        contributor_id: str,
        contribution_type: str,
        country_code: str,
        topic_key: str,
        title: str,
        content: str,
        existing_content_id: Optional[str] = None,
        context: str = "everywhere"
    ) -> ContentContribution:
        """
        Submit a content contribution.
        
        Args:
            contributor_id: ID of the contributor
            contribution_type: "addition", "correction", or "update"
            country_code: Target country
            topic_key: Topic being addressed
            title: Title of the guidance
            content: Full content text
            existing_content_id: If correcting/updating existing content
            context: Where guidance applies
            
        Returns:
            Created contribution record
        """
        # Verify contributor
        contributor = self._contributors.get(contributor_id)
        if not contributor:
            raise ValueError("Contributor not found")
        
        contribution = ContentContribution(
            id=str(uuid.uuid4()),
            contributor_id=contributor_id,
            content_id=existing_content_id,
            contribution_type=contribution_type,
            proposed_changes={
                "country_code": country_code,
                "topic_key": topic_key,
                "title": title,
                "content": content,
                "context": context
            },
            status="pending",
            submitted_at=datetime.now(timezone.utc)
        )
        
        self._contributions[contribution.id] = contribution
        
        # Add to review queue
        priority = 3  # Default priority
        if contributor.reputation_score > 0.8:
            priority = 4  # Higher priority for reputable contributors
        
        queue_item = ReviewQueueItem(
            contribution=contribution,
            contributor=contributor,
            priority=priority
        )
        
        self._review_queue.append(queue_item)
        self._review_queue.sort(key=lambda x: x.priority, reverse=True)
        
        # Update contributor stats
        contributor.contributions_submitted += 1
        
        logger.info(f"Contribution {contribution.id} submitted by {contributor_id}")
        
        return contribution
    
    async def review_contribution(
        self,
        contribution_id: str,
        reviewer_id: str,
        approved: bool,
        notes: str = ""
    ) -> ContentContribution:
        """
        Review a pending contribution.
        
        Args:
            contribution_id: ID of contribution to review
            reviewer_id: ID of the reviewer
            approved: Whether to approve
            notes: Review notes
            
        Returns:
            Updated contribution
        """
        contribution = self._contributions.get(contribution_id)
        if not contribution:
            raise ValueError("Contribution not found")
        
        if contribution.status != "pending":
            raise ValueError(f"Contribution already {contribution.status}")
        
        contribution.status = "approved" if approved else "rejected"
        contribution.reviewer_id = reviewer_id
        contribution.review_notes = notes
        contribution.reviewed_at = datetime.now(timezone.utc)
        
        # Update contributor reputation
        contributor = self._contributors.get(contribution.contributor_id)
        if contributor:
            if approved:
                contributor.contributions_accepted += 1
            
            # Recalculate reputation
            if contributor.contributions_submitted > 0:
                contributor.reputation_score = (
                    contributor.contributions_accepted / contributor.contributions_submitted
                )
        
        # Remove from queue
        self._review_queue = [
            item for item in self._review_queue
            if item.contribution.id != contribution_id
        ]
        
        logger.info(f"Contribution {contribution_id} {'approved' if approved else 'rejected'}")
        
        return contribution
    
    async def apply_contribution(
        self,
        contribution_id: str,
        content_store: Dict[str, CulturalContent]
    ) -> CulturalContent:
        """
        Apply an approved contribution to the content store.
        """
        contribution = self._contributions.get(contribution_id)
        if not contribution or contribution.status != "approved":
            raise ValueError("Contribution not approved")
        
        changes = contribution.proposed_changes
        
        if contribution.contribution_type == "addition":
            # Create new content
            new_content = CulturalContent(
                id=str(uuid.uuid4()),
                country_code=changes["country_code"],
                topic_key=changes["topic_key"],
                topic_id=f"topic_{changes['topic_key']}",
                context=changes.get("context", "everywhere"),
                title=changes["title"],
                content=changes["content"],
                severity=SeverityLevel.ADVISORY,
                source_type=SourceType.COMMUNITY,
                review_status=ReviewStatus.APPROVED
            )
            
            content_store[new_content.id] = new_content
            return new_content
        
        elif contribution.contribution_type in ["correction", "update"]:
            # Update existing content
            existing = content_store.get(contribution.content_id)
            if not existing:
                raise ValueError("Original content not found")
            
            # Save version before updating
            self._save_version(existing, contribution.contributor_id)
            
            # Apply changes
            if "title" in changes:
                existing.title = changes["title"]
            if "content" in changes:
                existing.content = changes["content"]
            if "context" in changes:
                existing.context = changes["context"]
            
            existing.updated_at = datetime.now(timezone.utc)
            existing.last_reviewed = datetime.now(timezone.utc)
            
            return existing
    
    def _save_version(self, content: CulturalContent, changed_by: str):
        """Save a version snapshot before modification."""
        
        if content.id not in self._versions:
            self._versions[content.id] = []
        
        version_num = len(self._versions[content.id]) + 1
        
        self._versions[content.id].append({
            "version": version_num,
            "snapshot": content.to_dict(),
            "changed_by": changed_by,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
    
    def get_version_history(self, content_id: str) -> List[Dict]:
        """Get version history for a content item."""
        return self._versions.get(content_id, [])
    
    def revert_to_version(
        self,
        content_id: str,
        version_number: int,
        content_store: Dict[str, CulturalContent]
    ) -> CulturalContent:
        """Revert content to a previous version."""
        
        versions = self._versions.get(content_id, [])
        target_version = next(
            (v for v in versions if v["version"] == version_number),
            None
        )
        
        if not target_version:
            raise ValueError(f"Version {version_number} not found")
        
        existing = content_store.get(content_id)
        if existing:
            self._save_version(existing, "system_revert")
        
        # Reconstruct from snapshot
        snapshot = target_version["snapshot"]
        restored = CulturalContent(
            id=content_id,
            country_code=snapshot["country_code"],
            topic_key=snapshot["topic_key"],
            topic_id=f"topic_{snapshot['topic_key']}",
            context=snapshot.get("context", "everywhere"),
            title=snapshot["title"],
            content=snapshot["content"],
            summary=snapshot.get("summary", ""),
            severity=SeverityLevel(snapshot["severity"]),
            source_type=SourceType(snapshot["source_type"]),
            review_status=ReviewStatus.APPROVED
        )
        
        content_store[content_id] = restored
        return restored
    
    async def register_contributor(
        self,
        user_id: str,
        name: str,
        country_expertise: List[str]
    ) -> Contributor:
        """Register a new content contributor."""
        
        contributor = Contributor(
            id=str(uuid.uuid4()),
            user_id=user_id,
            name=name,
            country_expertise=country_expertise,
            is_verified=False
        )
        
        self._contributors[contributor.id] = contributor
        return contributor
    
    async def verify_contributor(
        self,
        contributor_id: str,
        verifier_notes: str = ""
    ) -> Contributor:
        """Verify a contributor (admin action)."""
        
        contributor = self._contributors.get(contributor_id)
        if not contributor:
            raise ValueError("Contributor not found")
        
        contributor.is_verified = True
        contributor.verified_at = datetime.now(timezone.utc)
        contributor.verification_notes = verifier_notes
        
        return contributor
    
    def get_review_queue(
        self,
        limit: int = 20,
        country_code: Optional[str] = None
    ) -> List[Dict]:
        """Get pending items in review queue."""
        
        items = self._review_queue[:limit]
        
        if country_code:
            items = [
                item for item in items
                if item.contribution.proposed_changes.get("country_code") == country_code
            ]
        
        return [
            {
                "contribution_id": item.contribution.id,
                "type": item.contribution.contribution_type,
                "country": item.contribution.proposed_changes.get("country_code"),
                "topic": item.contribution.proposed_changes.get("topic_key"),
                "title": item.contribution.proposed_changes.get("title"),
                "contributor": item.contributor.name,
                "reputation": item.contributor.reputation_score,
                "priority": item.priority,
                "submitted": item.contribution.submitted_at.isoformat()
            }
            for item in items
        ]
    
    def get_contributor_stats(self, contributor_id: str) -> Dict:
        """Get statistics for a contributor."""
        
        contributor = self._contributors.get(contributor_id)
        if not contributor:
            return {}
        
        return {
            "id": contributor.id,
            "name": contributor.name,
            "is_verified": contributor.is_verified,
            "submissions": contributor.contributions_submitted,
            "accepted": contributor.contributions_accepted,
            "reputation": contributor.reputation_score,
            "expertise": contributor.country_expertise
        }
