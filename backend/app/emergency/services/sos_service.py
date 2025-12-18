"""SOS activation and management service."""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional
import asyncio
import logging

from ..models import (
    EmergencyContact,
    SOSEvent,
    SOSStatus,
    LocationShare,
    EmergencyNumber,
)

logger = logging.getLogger(__name__)


@dataclass
class SOSActivationResult:
    """Result of an SOS activation."""
    sos_event: SOSEvent
    location_share: Optional[LocationShare]
    emergency_numbers: Optional[EmergencyNumber]
    contacts_notified: list
    sms_sent_count: int
    email_sent_count: int


class SOSService:
    """Service for handling SOS activations."""
    
    def __init__(self):
        # In-memory storage (would be database in production)
        self.sos_events: dict[str, SOSEvent] = {}
        self.location_shares: dict[str, LocationShare] = {}
        self.emergency_contacts: dict[str, list[EmergencyContact]] = {}  # user_id -> contacts
    
    async def initiate_sos(
        self,
        user_id: str,
        latitude: float,
        longitude: float,
        country_code: Optional[str] = None,
    ) -> SOSEvent:
        """
        Initiate an SOS event. This creates the event but doesn't notify contacts yet.
        The user has a countdown period to cancel.
        """
        sos_event = SOSEvent.create(
            user_id=user_id,
            latitude=latitude,
            longitude=longitude,
            country_code=country_code,
        )
        
        self.sos_events[sos_event.id] = sos_event
        logger.info(f"SOS initiated: {sos_event.id} for user {user_id}")
        
        return sos_event
    
    async def confirm_sos(self, sos_id: str) -> SOSActivationResult:
        """
        Confirm an SOS after the countdown period.
        This triggers all emergency actions.
        """
        sos_event = self.sos_events.get(sos_id)
        if not sos_event:
            raise ValueError(f"SOS event {sos_id} not found")
        
        if sos_event.status != SOSStatus.INITIATED:
            raise ValueError(f"SOS event {sos_id} cannot be confirmed (status: {sos_event.status})")
        
        # Confirm the SOS
        sos_event.confirm()
        
        # Get user's emergency contacts
        contacts = self.emergency_contacts.get(sos_event.user_id, [])
        contacts_notified = []
        sms_sent = 0
        email_sent = 0
        
        # Create location share
        location_share = await self._create_sos_location_share(sos_event)
        if location_share:
            sos_event.location_shared = True
        
        # Notify each contact
        for contact in sorted(contacts, key=lambda c: c.priority.value):
            try:
                notified = await self._notify_contact(contact, sos_event, location_share)
                if notified:
                    contacts_notified.append(contact.id)
                    if contact.send_sms_on_sos:
                        sms_sent += 1
                    if contact.send_email_on_sos:
                        email_sent += 1
            except Exception as e:
                logger.error(f"Failed to notify contact {contact.id}: {e}")
        
        sos_event.contacts_notified = contacts_notified
        sos_event.sms_sent = sms_sent > 0
        sos_event.email_sent = email_sent > 0
        
        # Get emergency numbers for location
        emergency_numbers = None
        if sos_event.country_code:
            emergency_numbers = EmergencyNumber.from_country_code(sos_event.country_code)
        
        logger.info(f"SOS confirmed: {sos_id}, notified {len(contacts_notified)} contacts")
        
        return SOSActivationResult(
            sos_event=sos_event,
            location_share=location_share,
            emergency_numbers=emergency_numbers,
            contacts_notified=contacts_notified,
            sms_sent_count=sms_sent,
            email_sent_count=email_sent,
        )
    
    async def cancel_sos(self, sos_id: str) -> SOSEvent:
        """Cancel an SOS during the countdown period."""
        sos_event = self.sos_events.get(sos_id)
        if not sos_event:
            raise ValueError(f"SOS event {sos_id} not found")
        
        if sos_event.status != SOSStatus.INITIATED:
            raise ValueError(f"SOS event {sos_id} cannot be cancelled (status: {sos_event.status})")
        
        sos_event.cancel()
        logger.info(f"SOS cancelled: {sos_id}")
        
        return sos_event
    
    async def resolve_sos(self, sos_id: str, notes: Optional[str] = None) -> SOSEvent:
        """Mark an SOS as resolved."""
        sos_event = self.sos_events.get(sos_id)
        if not sos_event:
            raise ValueError(f"SOS event {sos_id} not found")
        
        sos_event.resolve(notes)
        
        # Revoke location share if active
        for share in self.location_shares.values():
            if share.sos_event_id == sos_id:
                share.revoke()
        
        logger.info(f"SOS resolved: {sos_id}")
        
        return sos_event
    
    async def _create_sos_location_share(self, sos_event: SOSEvent) -> Optional[LocationShare]:
        """Create a location share for an SOS event."""
        # Get contact IDs that should receive location
        contacts = self.emergency_contacts.get(sos_event.user_id, [])
        contact_ids = [c.id for c in contacts if c.share_location]
        
        if not contact_ids:
            return None
        
        location_share = LocationShare.create(
            user_id=sos_event.user_id,
            latitude=sos_event.latitude,
            longitude=sos_event.longitude,
            duration_hours=24.0,  # Longer duration for SOS
            shared_with_contact_ids=contact_ids,
            sos_event_id=sos_event.id,
        )
        
        self.location_shares[location_share.id] = location_share
        
        return location_share
    
    async def _notify_contact(
        self,
        contact: EmergencyContact,
        sos_event: SOSEvent,
        location_share: Optional[LocationShare],
    ) -> bool:
        """Notify an emergency contact about an SOS."""
        # Build message
        share_url = location_share.get_share_url() if location_share else None
        
        message = (
            f"EMERGENCY ALERT from TravelSafe: {contact.name} has activated an SOS. "
            f"Location: {sos_event.latitude:.6f}, {sos_event.longitude:.6f}"
        )
        
        if share_url:
            message += f" | Track location: {share_url}"
        
        # Send SMS (stubbed)
        if contact.send_sms_on_sos and contact.phone:
            await self._send_sms(contact.phone, message)
        
        # Send email (stubbed)
        if contact.send_email_on_sos and contact.email:
            await self._send_email(
                contact.email,
                "EMERGENCY: SOS Alert from TravelSafe",
                message,
            )
        
        return True
    
    async def _send_sms(self, phone: str, message: str) -> bool:
        """Send SMS notification (stubbed - would use Twilio)."""
        logger.info(f"[STUB] Sending SMS to {phone}: {message[:50]}...")
        # Would integrate with Twilio here
        await asyncio.sleep(0.1)  # Simulate network delay
        return True
    
    async def _send_email(self, email: str, subject: str, body: str) -> bool:
        """Send email notification (stubbed - would use SendGrid)."""
        logger.info(f"[STUB] Sending email to {email}: {subject}")
        # Would integrate with SendGrid here
        await asyncio.sleep(0.1)  # Simulate network delay
        return True
    
    # Emergency contact management
    
    def add_contact(self, contact: EmergencyContact) -> EmergencyContact:
        """Add an emergency contact for a user."""
        if contact.user_id not in self.emergency_contacts:
            self.emergency_contacts[contact.user_id] = []
        
        self.emergency_contacts[contact.user_id].append(contact)
        return contact
    
    def get_contacts(self, user_id: str) -> list[EmergencyContact]:
        """Get all emergency contacts for a user."""
        return sorted(
            self.emergency_contacts.get(user_id, []),
            key=lambda c: c.priority.value
        )
    
    def update_contact(self, contact_id: str, updates: dict) -> Optional[EmergencyContact]:
        """Update an emergency contact."""
        for user_id, contacts in self.emergency_contacts.items():
            for i, contact in enumerate(contacts):
                if contact.id == contact_id:
                    for key, value in updates.items():
                        if hasattr(contact, key):
                            setattr(contact, key, value)
                    contact.updated_at = datetime.utcnow()
                    return contact
        return None
    
    def delete_contact(self, contact_id: str) -> bool:
        """Delete an emergency contact."""
        for user_id, contacts in self.emergency_contacts.items():
            for i, contact in enumerate(contacts):
                if contact.id == contact_id:
                    contacts.pop(i)
                    return True
        return False
    
    def get_user_sos_history(self, user_id: str) -> list[SOSEvent]:
        """Get SOS history for a user."""
        return [
            e for e in self.sos_events.values()
            if e.user_id == user_id
        ]


# Global service instance
sos_service = SOSService()
