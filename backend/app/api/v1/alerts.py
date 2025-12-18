"""
TravelSafe AI - Alerts API v1

Complete alert management endpoints.
"""

from fastapi import APIRouter, Query, HTTPException, WebSocket, WebSocketDisconnect
from typing import Optional, List
from datetime import datetime, timezone, timedelta
from pydantic import BaseModel

from app.alerts import (
    AlertGenerationPipeline,
    DeduplicationService,
    EscalationService,
    GeographicTargetingService,
    RelevanceScoringService,
    DeliveryOrchestrator,
    InteractionService,
    AlertHistoryService,
    PreferencesService,
    SituationRoomService,
    AlertType,
    AlertSeverity,
    UserAlertInstance
)

router = APIRouter()

# Initialize services
generation_pipeline = AlertGenerationPipeline()
dedup_service = DeduplicationService()
escalation_service = EscalationService()
targeting_service = GeographicTargetingService()
relevance_service = RelevanceScoringService()
delivery_service = DeliveryOrchestrator()
interaction_service = InteractionService()
history_service = AlertHistoryService()
preferences_service = PreferencesService()
situation_room = SituationRoomService()


# Request models
class IncidentReport(BaseModel):
    incident_type: str
    severity_score: int
    latitude: float
    longitude: float
    country_code: str
    description: str
    source: str = "user_report"


class PreferencesUpdate(BaseModel):
    frequency: Optional[str] = None
    categories: Optional[dict] = None
    channels: Optional[dict] = None
    quiet_hours: Optional[dict] = None
    relevance_threshold: Optional[float] = None


class InteractionRecord(BaseModel):
    instance_id: str
    alert_id: str
    interaction_type: str


# ============================================================================
# Alert Generation & Management
# ============================================================================

@router.post("/report")
async def report_incident(report: IncidentReport):
    """Report a new safety incident (generates alert if warranted)."""
    alert = await generation_pipeline.process_incident(
        incident_id=f"user_{datetime.now().timestamp()}",
        incident_type=report.incident_type,
        severity_score=report.severity_score,
        latitude=report.latitude,
        longitude=report.longitude,
        country_code=report.country_code.upper(),
        description=report.description,
        source=report.source
    )
    
    if alert:
        return {
            "alert_generated": True,
            "alert_id": alert.id,
            "severity": alert.severity.value
        }
    
    return {"alert_generated": False, "reason": "Below threshold"}


@router.get("/active")
async def get_active_alerts(
    country: Optional[str] = None,
    severity: Optional[str] = None,
    type: Optional[str] = None
):
    """Get all active alerts."""
    alerts = generation_pipeline.get_active_alerts()
    
    # Filter
    if country:
        alerts = [a for a in alerts if a.affected_area and a.affected_area.country_code == country.upper()]
    
    if severity:
        alerts = [a for a in alerts if a.severity.value == severity]
    
    if type:
        alerts = [a for a in alerts if a.alert_type.value == type]
    
    return {
        "count": len(alerts),
        "alerts": [a.to_dict() for a in alerts]
    }


@router.get("/detail/{alert_id}")
async def get_alert(alert_id: str):
    """Get alert details."""
    alert = generation_pipeline.get_alert_by_id(alert_id)
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    return alert.to_dict()


# ============================================================================
# User Alerts & History
# ============================================================================

@router.get("/user/{user_id}/alerts")
async def get_user_alerts(
    user_id: str,
    limit: int = Query(50, le=100),
    type: Optional[str] = None
):
    """Get user's alert history."""
    alert_type = AlertType(type) if type else None
    
    history = history_service.get_history(
        user_id=user_id,
        limit=limit,
        alert_type=alert_type
    )
    
    return {
        "user_id": user_id,
        "count": len(history),
        "alerts": history
    }


@router.get("/user/{user_id}/active")
async def get_user_active_alerts(user_id: str):
    """Get user's active alerts."""
    active = history_service.get_active_alerts(user_id)
    
    return {
        "user_id": user_id,
        "count": len(active),
        "alerts": active
    }


@router.get("/user/{user_id}/unread")
async def get_user_unread_count(user_id: str):
    """Get user's unread alert count."""
    count = history_service.get_unread_count(user_id)
    
    return {"unread_count": count}


# ============================================================================
# Interactions
# ============================================================================

@router.post("/interaction")
async def record_interaction(
    user_id: str,
    interaction: InteractionRecord
):
    """Record user interaction with an alert."""
    from app.alerts.models import InteractionType
    
    await interaction_service.record_interaction(
        user_id=user_id,
        instance_id=interaction.instance_id,
        alert_id=interaction.alert_id,
        interaction_type=InteractionType(interaction.interaction_type)
    )
    
    return {"status": "recorded"}


@router.post("/suppress")
async def suppress_alerts(
    user_id: str,
    alert_id: str,
    duration_hours: int = Query(24, ge=1, le=168)
):
    """Suppress similar alerts for a duration."""
    alert = generation_pipeline.get_alert_by_id(alert_id)
    
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    
    await interaction_service.suppress_similar(user_id, alert, duration_hours)
    
    return {"status": "suppressed", "duration_hours": duration_hours}


@router.get("/user/{user_id}/engagement")
async def get_engagement_stats(user_id: str):
    """Get user's alert engagement statistics."""
    return interaction_service.get_engagement_stats(user_id)


# ============================================================================
# Preferences
# ============================================================================

@router.get("/preferences/{user_id}")
async def get_preferences(user_id: str):
    """Get user's notification preferences."""
    return preferences_service.export_preferences(user_id)


@router.put("/preferences/{user_id}")
async def update_preferences(user_id: str, updates: PreferencesUpdate):
    """Update user's notification preferences."""
    update_dict = updates.dict(exclude_none=True)
    
    preferences_service.update_preferences(user_id, update_dict)
    
    return preferences_service.export_preferences(user_id)


@router.post("/preferences/{user_id}/sms/verify")
async def verify_sms(
    user_id: str,
    phone: str,
    verification_code: str = None
):
    """Verify phone number for SMS alerts."""
    # In production, would send/verify SMS code
    if verification_code == "123456":  # Mock verification
        preferences_service.set_sms_opt_in(user_id, True, True)
        return {"verified": True}
    
    return {"verified": False, "message": "Code sent to phone"}


# ============================================================================
# Situation Room
# ============================================================================

@router.get("/situations")
async def get_active_situations(
    country: Optional[str] = None,
    severity: Optional[str] = None
):
    """Get all active situations."""
    sev = AlertSeverity(severity) if severity else None
    
    situations = situation_room.get_active_situations(
        country_code=country.upper() if country else None,
        severity=sev
    )
    
    return {"count": len(situations), "situations": situations}


@router.get("/situations/{situation_id}")
async def get_situation(situation_id: str):
    """Get situation details with updates."""
    situation = situation_room.get_situation(situation_id)
    
    if not situation:
        raise HTTPException(status_code=404, detail="Situation not found")
    
    return situation


@router.post("/situations/{situation_id}/follow")
async def follow_situation(situation_id: str, user_id: str):
    """Follow a situation for updates."""
    situation_room.follow_situation(user_id, situation_id)
    return {"status": "following"}


@router.delete("/situations/{situation_id}/follow")
async def unfollow_situation(situation_id: str, user_id: str):
    """Unfollow a situation."""
    situation_room.unfollow_situation(user_id, situation_id)
    return {"status": "unfollowed"}


@router.get("/user/{user_id}/followed")
async def get_followed_situations(user_id: str):
    """Get situations user is following."""
    situations = situation_room.get_user_followed_situations(user_id)
    return {"count": len(situations), "situations": situations}


# ============================================================================
# Location Tracking
# ============================================================================

@router.post("/location/update")
async def update_user_location(
    user_id: str,
    latitude: float,
    longitude: float,
    country_code: str = None,
    location_type: str = "current"
):
    """Update user's location for alert targeting."""
    targeting_service.update_user_location(
        user_id=user_id,
        location_type=location_type,
        latitude=latitude,
        longitude=longitude,
        country_code=country_code.upper() if country_code else None
    )
    
    return {"status": "updated"}


# ============================================================================
# WebSocket Real-time Alerts
# ============================================================================

@router.websocket("/ws/{user_id}")
async def websocket_alerts(websocket: WebSocket, user_id: str):
    """WebSocket endpoint for real-time alerts."""
    await websocket.accept()
    
    # Register connection
    delivery_service._websocket_service.register_connection(user_id, websocket)
    
    # Send missed notifications
    missed = await delivery_service._websocket_service.get_missed_notifications(user_id)
    for notification in missed:
        await websocket.send_json(notification)
    
    try:
        while True:
            # Keep connection alive and handle messages
            data = await websocket.receive_json()
            
            msg_type = data.get("type")
            
            if msg_type == "ping":
                await websocket.send_json({"type": "pong"})
            
            elif msg_type == "ack":
                # Acknowledge alert
                await interaction_service.mark_acknowledged(
                    user_id=user_id,
                    instance_id=data.get("instance_id"),
                    alert_id=data.get("alert_id")
                )
                
    except WebSocketDisconnect:
        delivery_service._websocket_service.unregister_connection(user_id)


# ============================================================================
# Statistics
# ============================================================================

@router.get("/stats")
async def get_alert_stats():
    """Get alert system statistics."""
    return {
        "active_alerts": len(generation_pipeline.get_active_alerts()),
        "targeting": targeting_service.get_stats(),
        "escalation": escalation_service.get_monitoring_stats(),
        "clusters": len(dedup_service.get_active_clusters())
    }
