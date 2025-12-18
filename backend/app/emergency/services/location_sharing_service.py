"""Location sharing service."""

from datetime import datetime, timedelta
from typing import Optional
import logging

from ..models import LocationShare, ShareStatus

logger = logging.getLogger(__name__)


class LocationSharingService:
    """Service for managing location sharing."""
    
    def __init__(self):
        # In-memory storage
        self.shares: dict[str, LocationShare] = {}  # share_id -> share
        self.shares_by_token: dict[str, str] = {}  # token -> share_id
        self.user_shares: dict[str, list[str]] = {}  # user_id -> list of share_ids
    
    async def create_share(
        self,
        user_id: str,
        latitude: float,
        longitude: float,
        duration_hours: float = 4.0,
        contact_ids: Optional[list[str]] = None,
        sos_event_id: Optional[str] = None,
    ) -> LocationShare:
        """Create a new location share."""
        share = LocationShare.create(
            user_id=user_id,
            latitude=latitude,
            longitude=longitude,
            duration_hours=duration_hours,
            shared_with_contact_ids=contact_ids or [],
            sos_event_id=sos_event_id,
        )
        
        self.shares[share.id] = share
        self.shares_by_token[share.share_token] = share.id
        
        if user_id not in self.user_shares:
            self.user_shares[user_id] = []
        self.user_shares[user_id].append(share.id)
        
        logger.info(f"Location share created: {share.id} for user {user_id}")
        
        return share
    
    async def get_share_by_token(self, token: str) -> Optional[LocationShare]:
        """Get a location share by its public token."""
        share_id = self.shares_by_token.get(token)
        if not share_id:
            return None
        
        share = self.shares.get(share_id)
        if not share:
            return None
        
        # Check expiry
        if share.is_expired():
            share.status = ShareStatus.EXPIRED
            return None
        
        return share
    
    async def view_share(self, token: str, viewer_contact_id: Optional[str] = None) -> Optional[dict]:
        """
        View a shared location. Records the view and returns location data.
        """
        share = await self.get_share_by_token(token)
        if not share or share.status != ShareStatus.ACTIVE:
            return None
        
        # Record the view
        share.record_view(viewer_contact_id)
        
        return {
            "latitude": share.latitude,
            "longitude": share.longitude,
            "accuracy": share.accuracy,
            "last_updated": share.last_updated_at.isoformat(),
            "expires_at": share.expires_at.isoformat(),
            "created_at": share.created_at.isoformat(),
        }
    
    async def update_location(
        self,
        share_id: str,
        latitude: float,
        longitude: float,
        accuracy: Optional[float] = None,
    ) -> Optional[LocationShare]:
        """Update the location for an active share."""
        share = self.shares.get(share_id)
        if not share or share.status != ShareStatus.ACTIVE:
            return None
        
        if share.is_expired():
            share.status = ShareStatus.EXPIRED
            return None
        
        share.update_location(latitude, longitude, accuracy)
        
        return share
    
    async def revoke_share(self, share_id: str, user_id: str) -> bool:
        """Revoke a location share."""
        share = self.shares.get(share_id)
        if not share:
            return False
        
        # Verify ownership
        if share.user_id != user_id:
            return False
        
        share.revoke()
        logger.info(f"Location share revoked: {share_id}")
        
        return True
    
    async def extend_share(
        self,
        share_id: str,
        user_id: str,
        additional_hours: float = 4.0,
    ) -> Optional[LocationShare]:
        """Extend the duration of a location share."""
        share = self.shares.get(share_id)
        if not share or share.user_id != user_id:
            return None
        
        if share.status != ShareStatus.ACTIVE:
            return None
        
        share.expires_at = share.expires_at + timedelta(hours=additional_hours)
        
        logger.info(f"Location share extended: {share_id} by {additional_hours} hours")
        
        return share
    
    async def get_user_shares(
        self,
        user_id: str,
        active_only: bool = True,
    ) -> list[LocationShare]:
        """Get all location shares for a user."""
        share_ids = self.user_shares.get(user_id, [])
        shares = []
        
        for share_id in share_ids:
            share = self.shares.get(share_id)
            if not share:
                continue
            
            # Update expired status
            if share.is_expired() and share.status == ShareStatus.ACTIVE:
                share.status = ShareStatus.EXPIRED
            
            if active_only and share.status != ShareStatus.ACTIVE:
                continue
            
            shares.append(share)
        
        return sorted(shares, key=lambda s: s.created_at, reverse=True)
    
    async def get_share_stats(self, share_id: str, user_id: str) -> Optional[dict]:
        """Get statistics for a location share."""
        share = self.shares.get(share_id)
        if not share or share.user_id != user_id:
            return None
        
        return {
            "view_count": share.view_count,
            "last_viewed_at": share.last_viewed_at.isoformat() if share.last_viewed_at else None,
            "viewers": share.viewers,
            "status": share.status.value,
            "expires_at": share.expires_at.isoformat(),
            "time_remaining_seconds": max(0, (share.expires_at - datetime.utcnow()).total_seconds()),
        }
    
    async def cleanup_expired_shares(self) -> int:
        """Clean up expired shares. Should be called periodically."""
        cleaned = 0
        
        for share in self.shares.values():
            if share.status == ShareStatus.ACTIVE and share.is_expired():
                share.status = ShareStatus.EXPIRED
                cleaned += 1
        
        if cleaned > 0:
            logger.info(f"Cleaned up {cleaned} expired location shares")
        
        return cleaned


# Global service instance
location_sharing_service = LocationSharingService()
