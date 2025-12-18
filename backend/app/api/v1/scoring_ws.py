"""
TravelSafe AI - Real-Time Scoring WebSocket API

WebSocket endpoints for real-time score updates.
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from typing import Optional
import json
import logging

from app.scoring import GeographicResolutionSystem, GeoLocation
from app.scoring.cache import RealTimeUpdateService, ScoreHistoryService, DataFreshnessService

logger = logging.getLogger(__name__)

router = APIRouter()

# Global service instances (would use dependency injection in production)
realtime_service = RealTimeUpdateService()
history_service = ScoreHistoryService()
freshness_service = DataFreshnessService()


@router.websocket("/ws/scores")
async def websocket_score_updates(
    websocket: WebSocket,
    lat: float = Query(...),
    lng: float = Query(...),
    country_code: Optional[str] = Query(None),
    user_id: Optional[str] = Query(None)
):
    """
    WebSocket endpoint for real-time score updates.
    
    Connect to receive score updates for a specific location.
    Updates are pushed when:
    - New incidents occur nearby
    - Advisory changes affect the area
    - Periodic score recalculations detect significant changes
    """
    location = GeoLocation(
        latitude=lat,
        longitude=lng,
        country_code=country_code
    )
    
    sub_id = await realtime_service.subscribe(
        websocket=websocket,
        location=location,
        user_id=user_id
    )
    
    # Send initial score
    try:
        system = GeographicResolutionSystem()
        initial_score = await system.get_score(location, resolution="point")
        
        await websocket.send_json({
            "type": "initial_score",
            "score": initial_score.to_dict(),
            "subscription_id": sub_id
        })
        
        # Record in history
        await history_service.record_snapshot(
            zone_id=f"{lat:.3f}_{lng:.3f}",
            overall_score=initial_score.overall_score,
            category_scores={k.value: v.score for k, v in initial_score.category_scores.items()}
        )
        
    except Exception as e:
        logger.error(f"Error sending initial score: {e}")
    
    # Keep connection alive and handle messages
    try:
        while True:
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                msg_type = message.get("type")
                
                if msg_type == "update_location":
                    # Client moved to new location
                    new_lat = message.get("lat")
                    new_lng = message.get("lng")
                    
                    if new_lat and new_lng:
                        await realtime_service.unsubscribe(sub_id)
                        
                        new_location = GeoLocation(
                            latitude=new_lat,
                            longitude=new_lng,
                            country_code=message.get("country_code")
                        )
                        
                        sub_id = await realtime_service.subscribe(
                            websocket=websocket,
                            location=new_location,
                            user_id=user_id
                        )
                        
                        # Send new score
                        new_score = await system.get_score(new_location, resolution="point")
                        
                        await websocket.send_json({
                            "type": "location_updated",
                            "score": new_score.to_dict(),
                            "subscription_id": sub_id
                        })
                        
                elif msg_type == "ping":
                    await websocket.send_json({"type": "pong"})
                    
                elif msg_type == "get_trend":
                    # Return trend analysis
                    zone_id = f"{lat:.3f}_{lng:.3f}"
                    trend = await history_service.get_trend(zone_id)
                    
                    if trend:
                        await websocket.send_json({
                            "type": "trend",
                            "trend": trend.trend,
                            "strength": trend.trend_strength,
                            "anomaly": trend.anomaly_detected
                        })
                    
            except json.JSONDecodeError:
                pass
                
    except WebSocketDisconnect:
        await realtime_service.unsubscribe(sub_id)
        logger.info(f"WebSocket disconnected: {sub_id}")


@router.get("/realtime/stats")
async def get_realtime_stats():
    """Get real-time service statistics."""
    return {
        "realtime": realtime_service.get_stats(),
        "history": history_service.get_stats(),
        "freshness": freshness_service.get_stats()
    }


@router.get("/realtime/subscriptions")
async def get_active_subscriptions():
    """Get list of active WebSocket subscriptions."""
    return {
        "subscriptions": realtime_service.get_active_subscriptions()
    }


@router.get("/history/{zone_id}")
async def get_score_history(
    zone_id: str,
    hours: int = Query(24, ge=1, le=168)
):
    """Get score history for a zone."""
    history = await history_service.get_history(zone_id, hours)
    trend = await history_service.get_trend(zone_id)
    
    return {
        "zone_id": zone_id,
        "history": history,
        "trend": {
            "direction": trend.trend if trend else "unknown",
            "strength": trend.trend_strength if trend else 0,
            "anomaly": trend.anomaly_detected if trend else False
        } if trend else None,
        "indicator": history_service.get_trend_indicator(zone_id)
    }


@router.get("/freshness")
async def get_data_freshness(region: str = Query("global")):
    """Get data freshness status."""
    return {
        "region": region,
        "score": freshness_service.get_freshness_score(region),
        "indicator": freshness_service.get_user_indicator(region),
        "sources": freshness_service.get_all_sources_status(),
        "alerts": freshness_service.get_active_alerts()
    }


@router.post("/freshness/record")
async def record_data_update(
    source_name: str,
    region: str = "global",
    record_count: int = 1
):
    """Record a data source update (internal API)."""
    await freshness_service.record_update(source_name, region, record_count)
    return {"status": "recorded"}


@router.post("/freshness/check")
async def check_freshness():
    """Check all sources for freshness issues."""
    alerts = await freshness_service.check_freshness()
    return {
        "alerts_generated": len(alerts),
        "alerts": [
            {"source": a.source_name, "region": a.region, "severity": a.severity}
            for a in alerts
        ]
    }
