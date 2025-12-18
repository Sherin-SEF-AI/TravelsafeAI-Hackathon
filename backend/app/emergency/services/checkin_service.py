"""Check-in scheduling and monitoring service."""

from datetime import datetime, timedelta
from typing import Optional
import asyncio
import logging

from ..models import (
    CheckInSchedule,
    CheckInRecord,
    CheckInStatus,
    EmergencyContact,
)

logger = logging.getLogger(__name__)


class CheckInService:
    """Service for managing check-in schedules and monitoring."""
    
    def __init__(self):
        # In-memory storage
        self.schedules: dict[str, CheckInSchedule] = {}  # schedule_id -> schedule
        self.records: dict[str, list[CheckInRecord]] = {}  # schedule_id -> records
        self.user_schedules: dict[str, str] = {}  # user_id -> active schedule_id
        
        # Contacts reference (would share with SOS service in production)
        self.emergency_contacts: dict[str, list[EmergencyContact]] = {}
        
        # Track alerts sent to avoid duplicates
        self.reminders_sent: set[str] = set()  # record_ids
        self.alerts_sent: set[str] = set()  # record_ids
    
    async def create_schedule(
        self,
        user_id: str,
        interval_hours: int = 24,
        grace_period_minutes: int = 30,
        alert_delay_minutes: int = 60,
        trip_id: Optional[str] = None,
    ) -> CheckInSchedule:
        """Create a new check-in schedule for a user."""
        # Deactivate any existing schedule
        if user_id in self.user_schedules:
            old_schedule_id = self.user_schedules[user_id]
            if old_schedule_id in self.schedules:
                self.schedules[old_schedule_id].is_active = False
        
        schedule = CheckInSchedule.create(
            user_id=user_id,
            interval_hours=interval_hours,
            grace_period_minutes=grace_period_minutes,
            alert_delay_minutes=alert_delay_minutes,
            trip_id=trip_id,
        )
        
        self.schedules[schedule.id] = schedule
        self.user_schedules[user_id] = schedule.id
        self.records[schedule.id] = []
        
        # Create first check-in record
        first_record = CheckInRecord.create(
            user_id=user_id,
            schedule_id=schedule.id,
            scheduled_at=schedule.next_due_at,
        )
        self.records[schedule.id].append(first_record)
        
        logger.info(f"Check-in schedule created: {schedule.id} for user {user_id}")
        
        return schedule
    
    async def record_check_in(
        self,
        user_id: str,
        latitude: Optional[float] = None,
        longitude: Optional[float] = None,
    ) -> Optional[CheckInRecord]:
        """Record a user check-in."""
        schedule_id = self.user_schedules.get(user_id)
        if not schedule_id or schedule_id not in self.schedules:
            return None
        
        schedule = self.schedules[schedule_id]
        if not schedule.is_active:
            return None
        
        # Update schedule
        schedule.record_check_in()
        
        # Find current record and mark complete
        current_record = None
        for record in reversed(self.records.get(schedule_id, [])):
            if record.status == CheckInStatus.SCHEDULED:
                current_record = record
                break
        
        if current_record:
            current_record.status = CheckInStatus.COMPLETED
            current_record.completed_at = datetime.utcnow()
            current_record.latitude = latitude
            current_record.longitude = longitude
        
        # Create next check-in record
        next_record = CheckInRecord.create(
            user_id=user_id,
            schedule_id=schedule_id,
            scheduled_at=schedule.next_due_at,
        )
        self.records[schedule_id].append(next_record)
        
        logger.info(f"Check-in recorded for user {user_id}")
        
        return current_record
    
    async def get_schedule(self, user_id: str) -> Optional[CheckInSchedule]:
        """Get the active check-in schedule for a user."""
        schedule_id = self.user_schedules.get(user_id)
        if not schedule_id:
            return None
        return self.schedules.get(schedule_id)
    
    async def update_schedule(
        self,
        user_id: str,
        interval_hours: Optional[int] = None,
        grace_period_minutes: Optional[int] = None,
        alert_delay_minutes: Optional[int] = None,
    ) -> Optional[CheckInSchedule]:
        """Update a user's check-in schedule."""
        schedule_id = self.user_schedules.get(user_id)
        if not schedule_id or schedule_id not in self.schedules:
            return None
        
        schedule = self.schedules[schedule_id]
        
        if interval_hours is not None:
            schedule.interval_hours = interval_hours
            # Update next due time
            schedule.next_due_at = datetime.utcnow() + timedelta(hours=interval_hours)
        
        if grace_period_minutes is not None:
            schedule.grace_period_minutes = grace_period_minutes
        
        if alert_delay_minutes is not None:
            schedule.alert_delay_minutes = alert_delay_minutes
        
        return schedule
    
    async def pause_schedule(self, user_id: str) -> Optional[CheckInSchedule]:
        """Pause a user's check-in schedule."""
        schedule_id = self.user_schedules.get(user_id)
        if not schedule_id or schedule_id not in self.schedules:
            return None
        
        schedule = self.schedules[schedule_id]
        schedule.is_active = False
        
        logger.info(f"Check-in schedule paused for user {user_id}")
        
        return schedule
    
    async def resume_schedule(self, user_id: str) -> Optional[CheckInSchedule]:
        """Resume a user's check-in schedule."""
        schedule_id = self.user_schedules.get(user_id)
        if not schedule_id or schedule_id not in self.schedules:
            return None
        
        schedule = self.schedules[schedule_id]
        schedule.is_active = True
        schedule.next_due_at = datetime.utcnow() + timedelta(hours=schedule.interval_hours)
        
        logger.info(f"Check-in schedule resumed for user {user_id}")
        
        return schedule
    
    async def check_missed_check_ins(self) -> list[dict]:
        """
        Check for missed check-ins and handle reminders/alerts.
        This should be called periodically by a background task.
        """
        actions = []
        
        for schedule_id, schedule in self.schedules.items():
            if not schedule.is_active:
                continue
            
            records = self.records.get(schedule_id, [])
            current_record = None
            for record in reversed(records):
                if record.status == CheckInStatus.SCHEDULED:
                    current_record = record
                    break
            
            if not current_record:
                continue
            
            record_id = current_record.id
            
            # Check if we should send reminder
            if schedule.should_remind() and record_id not in self.reminders_sent:
                await self._send_reminder(schedule, current_record)
                current_record.reminder_sent_at = datetime.utcnow()
                self.reminders_sent.add(record_id)
                actions.append({
                    "action": "reminder_sent",
                    "user_id": schedule.user_id,
                    "schedule_id": schedule_id,
                })
            
            # Check if we should alert contacts
            if schedule.should_alert_contacts() and record_id not in self.alerts_sent:
                await self._alert_contacts(schedule, current_record)
                current_record.status = CheckInStatus.ALERTED
                current_record.contacts_alerted_at = datetime.utcnow()
                self.alerts_sent.add(record_id)
                actions.append({
                    "action": "contacts_alerted",
                    "user_id": schedule.user_id,
                    "schedule_id": schedule_id,
                })
        
        return actions
    
    async def _send_reminder(self, schedule: CheckInSchedule, record: CheckInRecord) -> None:
        """Send a reminder notification to the user."""
        logger.info(f"[STUB] Sending check-in reminder to user {schedule.user_id}")
        # Would send push notification here
    
    async def _alert_contacts(self, schedule: CheckInSchedule, record: CheckInRecord) -> None:
        """Alert emergency contacts about a missed check-in."""
        contacts = self.emergency_contacts.get(schedule.user_id, [])
        
        message = (
            f"TravelSafe Alert: Your contact has missed their scheduled check-in. "
            f"Last check-in was at {schedule.last_check_in_at or 'never'}."
        )
        
        for contact in contacts:
            logger.info(f"[STUB] Alerting contact {contact.name} about missed check-in")
            # Would send SMS/email here
        
        logger.warning(f"Alerted {len(contacts)} contacts about missed check-in for user {schedule.user_id}")
    
    def get_check_in_history(
        self,
        user_id: str,
        limit: int = 10,
    ) -> list[CheckInRecord]:
        """Get check-in history for a user."""
        schedule_id = self.user_schedules.get(user_id)
        if not schedule_id:
            return []
        
        records = self.records.get(schedule_id, [])
        return sorted(records, key=lambda r: r.scheduled_at, reverse=True)[:limit]


# Global service instance
checkin_service = CheckInService()
