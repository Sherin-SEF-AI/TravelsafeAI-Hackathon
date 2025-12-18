"""
Alert System API Endpoints

Real-time safety alerts and notifications.
"""

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import asyncio
import json

from app.services.alerts.system import AlertSystem

router = APIRouter()
alert_system = AlertSystem()


class Alert(BaseModel):
    """Alert model."""
    id: str
    type: str  # incident, advisory, weather, health
    severity: str  # info, warning, critical, emergency
    title: str
    description: str
    location: dict
    distance_km: Optional[float] = None
    direction: Optional[str] = None
    actions: List[str]
    timestamp: datetime
    expires: Optional[datetime] = None


class AlertSubscription(BaseModel):
    """Alert subscription request."""
    user_id: str
    latitude: float
    longitude: float
    radius_km: float = 50
    categories: List[str] = ["all"]
    min_severity: str = "warning"


@router.get("/active")
async def get_active_alerts(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"),
    radius_km: float = Query(50, description="Alert radius in kilometers")
) -> List[Alert]:
    """Get active alerts for a location."""
    alerts = await alert_system.get_active_alerts(
        latitude=lat,
        longitude=lng,
        radius_km=radius_km
    )
    return [Alert(**a) for a in alerts]


@router.get("/history")
async def get_alert_history(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"),
    days: int = Query(7, description="Number of days to look back"),
    limit: int = Query(100, description="Maximum alerts to return")
):
    """Get historical alerts for a location."""
    history = await alert_system.get_alert_history(
        latitude=lat,
        longitude=lng,
        days=days,
        limit=limit
    )
    return {
        "alerts": history,
        "count": len(history),
        "period_days": days
    }


@router.post("/subscribe")
async def subscribe_to_alerts(subscription: AlertSubscription):
    """Subscribe to alerts for a location."""
    result = await alert_system.subscribe(
        user_id=subscription.user_id,
        latitude=subscription.latitude,
        longitude=subscription.longitude,
        radius_km=subscription.radius_km,
        categories=subscription.categories,
        min_severity=subscription.min_severity
    )
    return {
        "status": "subscribed",
        "subscription_id": result["subscription_id"],
        "message": "You will receive alerts for this location"
    }


@router.delete("/subscribe/{subscription_id}")
async def unsubscribe_from_alerts(subscription_id: str):
    """Unsubscribe from alerts."""
    await alert_system.unsubscribe(subscription_id)
    return {"status": "unsubscribed"}


@router.websocket("/ws/{user_id}")
async def websocket_alerts(websocket: WebSocket, user_id: str):
    """
    WebSocket connection for real-time alerts.
    
    Sends alerts as they occur based on user's subscribed locations.
    """
    await websocket.accept()
    
    # Register connection
    await alert_system.register_connection(user_id, websocket)
    
    try:
        while True:
            # Keep connection alive and listen for updates
            data = await websocket.receive_text()
            
            # Handle location updates from client
            try:
                message = json.loads(data)
                if message.get("type") == "location_update":
                    await alert_system.update_user_location(
                        user_id=user_id,
                        latitude=message["lat"],
                        longitude=message["lng"]
                    )
            except json.JSONDecodeError:
                pass
                
    except WebSocketDisconnect:
        await alert_system.unregister_connection(user_id)


@router.get("/situation/{incident_id}")
async def get_situation_room(incident_id: str):
    """
    Get aggregated situation room view for an ongoing incident.
    
    Combines official statements, news coverage, and social media reports.
    """
    situation = await alert_system.get_situation(incident_id)
    if not situation:
        raise HTTPException(status_code=404, detail="Incident not found")
    return situation
