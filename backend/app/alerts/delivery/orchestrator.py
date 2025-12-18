"""
TravelSafe AI - Multi-Channel Alert Delivery

Orchestrates delivery across in-app, push, email, and SMS.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from dataclasses import dataclass, field
import logging
import asyncio

from ..models.schema import (
    Alert, AlertSeverity, DeliveryChannel,
    UserAlertInstance, InteractionType
)

logger = logging.getLogger(__name__)


# Channel selection by severity
CHANNEL_MATRIX = {
    AlertSeverity.CRITICAL: [DeliveryChannel.IN_APP, DeliveryChannel.PUSH, DeliveryChannel.EMAIL, DeliveryChannel.SMS],
    AlertSeverity.HIGH: [DeliveryChannel.IN_APP, DeliveryChannel.PUSH],
    AlertSeverity.MODERATE: [DeliveryChannel.IN_APP],  # Push optional based on prefs
    AlertSeverity.LOW: [DeliveryChannel.IN_APP],
}


@dataclass
class DeliveryResult:
    """Result of delivery attempt."""
    channel: DeliveryChannel
    success: bool
    message_id: Optional[str] = None
    error: Optional[str] = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class DeliveryOrchestrator:
    """
    Orchestrates multi-channel alert delivery.
    
    Handles:
    - Channel selection based on severity and preferences
    - Delivery routing to appropriate services
    - Retry logic for failures
    """
    
    def __init__(self):
        # Service instances (would be injected in production)
        self._push_service = PushNotificationService()
        self._email_service = EmailAlertService()
        self._sms_service = SMSAlertService()
        self._websocket_service = WebSocketNotificationService()
        
        # Delivery queue
        self._delivery_queue: asyncio.Queue = asyncio.Queue()
        
        # User device tokens
        self._user_devices: Dict[str, Dict] = {}  # user_id -> {push_token, email, phone}
        
        # Delivery history
        self._delivery_history: Dict[str, List[DeliveryResult]] = {}
    
    async def deliver(
        self,
        alert: Alert,
        user_instance: UserAlertInstance,
        user_preferences: Dict
    ) -> List[DeliveryResult]:
        """
        Deliver alert to user via appropriate channels.
        """
        results = []
        
        # Determine channels
        channels = self._select_channels(alert.severity, user_preferences)
        user_instance.delivery_channels = channels
        
        # Get user contact info
        user_contacts = self._user_devices.get(user_instance.user_id, {})
        
        for channel in channels:
            try:
                if channel == DeliveryChannel.IN_APP:
                    result = await self._websocket_service.send(
                        user_id=user_instance.user_id,
                        alert=alert,
                        instance=user_instance
                    )
                
                elif channel == DeliveryChannel.PUSH:
                    push_token = user_contacts.get("push_token")
                    if push_token:
                        result = await self._push_service.send(
                            token=push_token,
                            alert=alert,
                            platform=user_contacts.get("platform", "android")
                        )
                    else:
                        result = DeliveryResult(
                            channel=channel,
                            success=False,
                            error="No push token"
                        )
                
                elif channel == DeliveryChannel.EMAIL:
                    email = user_contacts.get("email")
                    if email:
                        result = await self._email_service.send(
                            email=email,
                            alert=alert
                        )
                    else:
                        result = DeliveryResult(
                            channel=channel,
                            success=False,
                            error="No email"
                        )
                
                elif channel == DeliveryChannel.SMS:
                    phone = user_contacts.get("phone")
                    if phone and user_contacts.get("sms_verified"):
                        result = await self._sms_service.send(
                            phone=phone,
                            alert=alert
                        )
                    else:
                        result = DeliveryResult(
                            channel=channel,
                            success=False,
                            error="No verified phone"
                        )
                
                results.append(result)
                user_instance.delivery_status[channel.value] = "delivered" if result.success else "failed"
                
            except Exception as e:
                logger.error(f"Delivery error on {channel}: {e}")
                results.append(DeliveryResult(
                    channel=channel,
                    success=False,
                    error=str(e)
                ))
        
        # Update instance
        if any(r.success for r in results):
            user_instance.delivered_at = datetime.now(timezone.utc)
            user_instance.record_interaction(InteractionType.DELIVERED)
        
        # Store history
        self._delivery_history[user_instance.id] = results
        
        return results
    
    def _select_channels(
        self,
        severity: AlertSeverity,
        preferences: Dict
    ) -> List[DeliveryChannel]:
        """Select delivery channels based on severity and preferences."""
        base_channels = CHANNEL_MATRIX.get(severity, [DeliveryChannel.IN_APP])
        
        # Apply preferences
        selected = []
        
        for channel in base_channels:
            channel_enabled = preferences.get(f"{channel.value}_enabled", True)
            
            if channel == DeliveryChannel.SMS:
                # SMS only for critical and if opted in
                if not preferences.get("sms_opt_in", False):
                    continue
            
            if channel == DeliveryChannel.PUSH:
                # Push optional for moderate
                if severity == AlertSeverity.MODERATE:
                    if not preferences.get("push_for_moderate", False):
                        continue
            
            if channel_enabled:
                selected.append(channel)
        
        # Always include in-app
        if DeliveryChannel.IN_APP not in selected:
            selected.insert(0, DeliveryChannel.IN_APP)
        
        return selected
    
    def register_user_device(
        self,
        user_id: str,
        push_token: str = None,
        platform: str = None,
        email: str = None,
        phone: str = None,
        sms_verified: bool = False
    ):
        """Register user device/contact info."""
        self._user_devices[user_id] = {
            "push_token": push_token,
            "platform": platform,
            "email": email,
            "phone": phone,
            "sms_verified": sms_verified
        }


class PushNotificationService:
    """
    Firebase Cloud Messaging integration.
    """
    
    def __init__(self):
        self._fcm_initialized = False
        # Would initialize Firebase here
    
    async def send(
        self,
        token: str,
        alert: Alert,
        platform: str
    ) -> DeliveryResult:
        """Send push notification."""
        try:
            # Build notification payload
            payload = self._build_payload(alert, platform)
            
            # In production, would use firebase_admin
            # message = messaging.Message(
            #     notification=messaging.Notification(
            #         title=payload["title"],
            #         body=payload["body"]
            #     ),
            #     data=payload["data"],
            #     token=token
            # )
            # response = messaging.send(message)
            
            # Mock success
            return DeliveryResult(
                channel=DeliveryChannel.PUSH,
                success=True,
                message_id=f"push_{alert.id[:8]}"
            )
            
        except Exception as e:
            logger.error(f"Push send error: {e}")
            return DeliveryResult(
                channel=DeliveryChannel.PUSH,
                success=False,
                error=str(e)
            )
    
    def _build_payload(self, alert: Alert, platform: str) -> Dict:
        """Build platform-specific payload."""
        content = alert.content
        
        payload = {
            "title": content.title if content else "Safety Alert",
            "body": content.summary if content else "",
            "data": {
                "alert_id": alert.id,
                "type": alert.alert_type.value,
                "severity": alert.severity.value
            }
        }
        
        # Platform-specific adjustments
        if platform == "ios":
            payload["sound"] = "default"
            if alert.severity == AlertSeverity.CRITICAL:
                payload["interruption_level"] = "critical"
        
        return payload


class EmailAlertService:
    """
    Email alert delivery via SendGrid/SES.
    """
    
    async def send(self, email: str, alert: Alert) -> DeliveryResult:
        """Send email alert."""
        try:
            # Build email
            subject = f"TravelSafe Alert: {alert.content.title}" if alert.content else "Safety Alert"
            html = self._build_html(alert)
            
            # In production, would use sendgrid/ses
            # response = sendgrid.send(to=email, subject=subject, html=html)
            
            return DeliveryResult(
                channel=DeliveryChannel.EMAIL,
                success=True,
                message_id=f"email_{alert.id[:8]}"
            )
            
        except Exception as e:
            return DeliveryResult(
                channel=DeliveryChannel.EMAIL,
                success=False,
                error=str(e)
            )
    
    def _build_html(self, alert: Alert) -> str:
        """Build HTML email."""
        content = alert.content
        
        severity_colors = {
            AlertSeverity.CRITICAL: "#dc3545",
            AlertSeverity.HIGH: "#fd7e14",
            AlertSeverity.MODERATE: "#ffc107",
            AlertSeverity.LOW: "#17a2b8"
        }
        
        color = severity_colors.get(alert.severity, "#6c757d")
        
        return f"""
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
            <div style="background: {color}; color: white; padding: 20px; text-align: center;">
                <h1 style="margin: 0;">⚠️ Safety Alert</h1>
            </div>
            <div style="padding: 20px; background: #f8f9fa;">
                <h2>{content.title if content else 'Alert'}</h2>
                <p>{content.full_details if content else ''}</p>
                <h3>Recommended Actions:</h3>
                <ul>
                    {''.join(f'<li>{action}</li>' for action in (content.recommended_actions if content else []))}
                </ul>
                <p><a href="https://travelsafe.ai/alerts/{alert.id}">View Full Details</a></p>
            </div>
        </div>
        """


class SMSAlertService:
    """
    SMS alert delivery via Twilio.
    """
    
    # Rate limiting
    _user_sms_counts: Dict[str, int] = {}
    MAX_SMS_PER_DAY = 5
    
    async def send(self, phone: str, alert: Alert) -> DeliveryResult:
        """Send SMS alert."""
        try:
            # Build concise message
            content = alert.content
            message = f"TravelSafe Alert: {content.title if content else 'Safety Alert'}. "
            message += f"Details: travelsafe.ai/a/{alert.id[:8]}"
            
            # Ensure under 160 chars
            if len(message) > 160:
                message = message[:157] + "..."
            
            # In production, would use twilio
            # client.messages.create(to=phone, from_=TWILIO_NUMBER, body=message)
            
            return DeliveryResult(
                channel=DeliveryChannel.SMS,
                success=True,
                message_id=f"sms_{alert.id[:8]}"
            )
            
        except Exception as e:
            return DeliveryResult(
                channel=DeliveryChannel.SMS,
                success=False,
                error=str(e)
            )


class WebSocketNotificationService:
    """
    Real-time in-app notifications via WebSocket.
    """
    
    def __init__(self):
        # Active connections
        self._connections: Dict[str, Any] = {}  # user_id -> websocket
        
        # Missed notifications queue
        self._missed_queue: Dict[str, List] = {}
    
    async def send(
        self,
        user_id: str,
        alert: Alert,
        instance: UserAlertInstance
    ) -> DeliveryResult:
        """Send in-app notification."""
        try:
            notification = {
                "type": "alert",
                "alert": alert.to_dict(),
                "instance_id": instance.id,
                "relevance_score": instance.relevance_score,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
            ws = self._connections.get(user_id)
            
            if ws:
                # Send directly
                await ws.send_json(notification)
                
                return DeliveryResult(
                    channel=DeliveryChannel.IN_APP,
                    success=True,
                    message_id=instance.id
                )
            else:
                # Queue for when user reconnects
                if user_id not in self._missed_queue:
                    self._missed_queue[user_id] = []
                
                self._missed_queue[user_id].append(notification)
                
                return DeliveryResult(
                    channel=DeliveryChannel.IN_APP,
                    success=True,  # Queued counts as success
                    message_id=f"queued_{instance.id}"
                )
                
        except Exception as e:
            return DeliveryResult(
                channel=DeliveryChannel.IN_APP,
                success=False,
                error=str(e)
            )
    
    def register_connection(self, user_id: str, websocket):
        """Register WebSocket connection."""
        self._connections[user_id] = websocket
    
    def unregister_connection(self, user_id: str):
        """Remove WebSocket connection."""
        if user_id in self._connections:
            del self._connections[user_id]
    
    async def get_missed_notifications(self, user_id: str) -> List[Dict]:
        """Get and clear missed notifications."""
        missed = self._missed_queue.get(user_id, [])
        self._missed_queue[user_id] = []
        return missed
