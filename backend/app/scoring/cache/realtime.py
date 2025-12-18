"""
TravelSafe AI - Real-Time Score Updates

WebSocket-based real-time score updates for active users.
"""

from typing import Optional, List, Dict, Any, Set
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass, field
import json
import logging
import asyncio
import hashlib

from fastapi import WebSocket, WebSocketDisconnect

from ..base import AggregatedScore, GeoLocation, RiskCategory

logger = logging.getLogger(__name__)


# Significance threshold for pushing updates (percentage change)
SIGNIFICANCE_THRESHOLD = 5.0


@dataclass
class ActiveSubscription:
    """Active user subscription to score updates."""
    subscription_id: str
    websocket: WebSocket
    location: GeoLocation
    resolution: str
    last_score: Optional[float] = None
    last_update: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    user_id: Optional[str] = None


@dataclass
class ScoreUpdate:
    """Score update message."""
    location: GeoLocation
    resolution: str
    old_score: float
    new_score: float
    change_percent: float
    top_factors: List[Dict]
    triggered_by: str  # incident, advisory, refresh
    timestamp: datetime


class RealTimeUpdateService:
    """
    Real-time score update service using WebSockets.
    
    Features:
    - WebSocket connection management
    - Area-based subscriptions
    - Significance filtering
    - Efficient broadcasting
    """
    
    def __init__(self):
        # Active subscriptions by subscription ID
        self._subscriptions: Dict[str, ActiveSubscription] = {}
        
        # Geographic index for efficient lookup
        # Maps grid cell to subscription IDs
        self._geo_index: Dict[str, Set[str]] = {}
        
        # Grid cell size for indexing
        self._grid_size = 0.1  # ~11km
        
        # Update queue
        self._update_queue: asyncio.Queue = asyncio.Queue()
        
        # Stats
        self._updates_sent = 0
        self._updates_filtered = 0
    
    async def subscribe(
        self,
        websocket: WebSocket,
        location: GeoLocation,
        resolution: str = "point",
        user_id: Optional[str] = None
    ) -> str:
        """Subscribe to score updates for a location."""
        await websocket.accept()
        
        # Generate subscription ID
        sub_id = hashlib.md5(
            f"{id(websocket)}_{location.latitude}_{location.longitude}".encode()
        ).hexdigest()[:12]
        
        subscription = ActiveSubscription(
            subscription_id=sub_id,
            websocket=websocket,
            location=location,
            resolution=resolution,
            user_id=user_id
        )
        
        self._subscriptions[sub_id] = subscription
        
        # Add to geographic index
        grid_key = self._get_grid_key(location.latitude, location.longitude)
        if grid_key not in self._geo_index:
            self._geo_index[grid_key] = set()
        self._geo_index[grid_key].add(sub_id)
        
        logger.info(f"New subscription {sub_id} for {location.latitude}, {location.longitude}")
        
        return sub_id
    
    async def unsubscribe(self, subscription_id: str):
        """Unsubscribe from updates."""
        if subscription_id not in self._subscriptions:
            return
        
        sub = self._subscriptions[subscription_id]
        
        # Remove from geographic index
        grid_key = self._get_grid_key(sub.location.latitude, sub.location.longitude)
        if grid_key in self._geo_index:
            self._geo_index[grid_key].discard(subscription_id)
            if not self._geo_index[grid_key]:
                del self._geo_index[grid_key]
        
        # Close WebSocket
        try:
            await sub.websocket.close()
        except Exception:
            pass
        
        del self._subscriptions[subscription_id]
        logger.info(f"Unsubscribed {subscription_id}")
    
    async def push_score_update(
        self,
        location: GeoLocation,
        new_score: AggregatedScore,
        triggered_by: str = "refresh",
        force: bool = False
    ):
        """Push score update to affected subscribers."""
        # Find affected subscriptions
        affected = self._find_affected_subscriptions(location)
        
        for sub_id in affected:
            sub = self._subscriptions.get(sub_id)
            if not sub:
                continue
            
            # Check significance threshold
            score_value = new_score.overall_score
            
            if sub.last_score is not None and not force:
                change = abs(score_value - sub.last_score)
                change_pct = (change / sub.last_score * 100) if sub.last_score > 0 else 100
                
                if change_pct < SIGNIFICANCE_THRESHOLD:
                    self._updates_filtered += 1
                    continue
            
            # Build update message
            update = {
                "type": "score_update",
                "location": {
                    "lat": location.latitude,
                    "lng": location.longitude
                },
                "score": {
                    "overall": score_value,
                    "level": new_score.to_dict()["safety_level"],
                    "previous": sub.last_score,
                    "change": score_value - (sub.last_score or score_value)
                },
                "top_factors": [f.to_dict() for f in new_score.top_factors[:3]],
                "triggered_by": triggered_by,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
            # Send update
            try:
                await sub.websocket.send_json(update)
                sub.last_score = score_value
                sub.last_update = datetime.now(timezone.utc)
                self._updates_sent += 1
                
            except WebSocketDisconnect:
                await self.unsubscribe(sub_id)
            except Exception as e:
                logger.error(f"Failed to send update to {sub_id}: {e}")
    
    async def push_incident_alert(
        self,
        location: GeoLocation,
        incident_type: str,
        severity: int,
        description: str,
        impact_radius_km: float
    ):
        """Push immediate incident alert to affected users."""
        affected = self._find_affected_subscriptions(location, radius_km=impact_radius_km)
        
        alert = {
            "type": "incident_alert",
            "location": {
                "lat": location.latitude,
                "lng": location.longitude
            },
            "incident": {
                "type": incident_type,
                "severity": severity,
                "description": description,
                "impact_radius_km": impact_radius_km
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "action": "Score update to follow"
        }
        
        for sub_id in affected:
            sub = self._subscriptions.get(sub_id)
            if not sub:
                continue
            
            try:
                await sub.websocket.send_json(alert)
            except Exception as e:
                logger.error(f"Failed to send alert to {sub_id}: {e}")
    
    async def broadcast_to_country(self, country_code: str, message: Dict):
        """Broadcast message to all subscribers in a country."""
        for sub in self._subscriptions.values():
            if sub.location.country_code == country_code:
                try:
                    await sub.websocket.send_json(message)
                except Exception:
                    pass
    
    def _find_affected_subscriptions(
        self,
        location: GeoLocation,
        radius_km: float = 10.0
    ) -> Set[str]:
        """Find subscriptions affected by an update at location."""
        affected = set()
        
        # Calculate grid cells to check
        lat_delta = radius_km / 111.0
        lng_delta = radius_km / 111.0  # Approximate
        
        min_lat = location.latitude - lat_delta
        max_lat = location.latitude + lat_delta
        min_lng = location.longitude - lng_delta
        max_lng = location.longitude + lng_delta
        
        # Check each grid cell
        lat = min_lat
        while lat <= max_lat:
            lng = min_lng
            while lng <= max_lng:
                grid_key = self._get_grid_key(lat, lng)
                if grid_key in self._geo_index:
                    affected.update(self._geo_index[grid_key])
                lng += self._grid_size
            lat += self._grid_size
        
        return affected
    
    def _get_grid_key(self, lat: float, lng: float) -> str:
        """Get grid cell key for coordinates."""
        grid_lat = int(lat / self._grid_size)
        grid_lng = int(lng / self._grid_size)
        return f"{grid_lat}_{grid_lng}"
    
    def get_active_subscriptions(self) -> List[Dict]:
        """Get list of active subscriptions."""
        return [
            {
                "id": sub.subscription_id,
                "location": {"lat": sub.location.latitude, "lng": sub.location.longitude},
                "resolution": sub.resolution,
                "last_score": sub.last_score,
                "last_update": sub.last_update.isoformat(),
                "user_id": sub.user_id
            }
            for sub in self._subscriptions.values()
        ]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get service statistics."""
        return {
            "active_subscriptions": len(self._subscriptions),
            "geographic_cells": len(self._geo_index),
            "updates_sent": self._updates_sent,
            "updates_filtered": self._updates_filtered
        }


# WebSocket endpoint handler
async def websocket_endpoint(
    websocket: WebSocket,
    lat: float,
    lng: float,
    country_code: str = None,
    user_id: str = None
):
    """WebSocket endpoint for real-time score updates."""
    service = RealTimeUpdateService()  # Would use singleton in production
    
    location = GeoLocation(
        latitude=lat,
        longitude=lng,
        country_code=country_code
    )
    
    sub_id = await service.subscribe(websocket, location, user_id=user_id)
    
    try:
        while True:
            # Keep connection alive/handle messages
            data = await websocket.receive_text()
            
            # Handle commands
            try:
                cmd = json.loads(data)
                
                if cmd.get("type") == "update_location":
                    # Update subscription location
                    new_lat = cmd.get("lat")
                    new_lng = cmd.get("lng")
                    if new_lat and new_lng:
                        await service.unsubscribe(sub_id)
                        location = GeoLocation(latitude=new_lat, longitude=new_lng)
                        sub_id = await service.subscribe(websocket, location, user_id=user_id)
                        
            except json.JSONDecodeError:
                pass
                
    except WebSocketDisconnect:
        await service.unsubscribe(sub_id)
