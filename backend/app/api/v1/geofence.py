"""
Geofence Alerts API
Auto-notify when entering dangerous zones
"""
from fastapi import APIRouter, Query
from pydantic import BaseModel
from typing import List, Optional
import math

router = APIRouter(prefix="/geofence", tags=["Geofence Alerts"])

# Danger zones (lat, lng, radius in km, severity, description)
DANGER_ZONES = [
    {
        "id": "1",
        "name": "High Crime District",
        "lat": 40.7580,
        "lng": -73.9855,
        "radius": 0.5,
        "severity": "high",
        "description": "Elevated pickpocket activity. Keep valuables secure.",
        "type": "crime"
    },
    {
        "id": "2",
        "name": "Tourist Scam Hotspot",
        "lat": 48.8584,
        "lng": 2.2945,
        "radius": 0.3,
        "severity": "medium",
        "description": "Common bracelet and petition scams. Avoid eye contact with aggressive sellers.",
        "type": "scam"
    },
    {
        "id": "3",
        "name": "Political Protest Zone",
        "lat": 51.5074,
        "lng": -0.1278,
        "radius": 0.4,
        "severity": "medium",
        "description": "Ongoing protests. Avoid area if possible.",
        "type": "protest"
    },
    {
        "id": "4",
        "name": "Unsafe After Dark",
        "lat": 41.9028,
        "lng": 12.4964,
        "radius": 0.6,
        "severity": "low",
        "description": "Area becomes unsafe after 10 PM. Use caution at night.",
        "type": "night"
    },
    {
        "id": "5",
        "name": "Known Drug Activity",
        "lat": 52.3676,
        "lng": 4.9041,
        "radius": 0.2,
        "severity": "high",
        "description": "Drug dealing activity reported. Avoid this area.",
        "type": "crime"
    },
    {
        "id": "6",
        "name": "Natural Hazard Zone",
        "lat": 35.6762,
        "lng": 139.6503,
        "radius": 1.0,
        "severity": "low",
        "description": "Flood-prone area during rainy season.",
        "type": "natural"
    },
]

class DangerZone(BaseModel):
    id: str
    name: str
    lat: float
    lng: float
    radius: float
    severity: str
    description: str
    type: str

class CheckRequest(BaseModel):
    lat: float
    lng: float

def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculate distance between two points in km"""
    R = 6371  # Earth radius in km
    
    lat1_rad = math.radians(lat1)
    lat2_rad = math.radians(lat2)
    delta_lat = math.radians(lat2 - lat1)
    delta_lon = math.radians(lon2 - lon1)
    
    a = math.sin(delta_lat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(delta_lon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
    return R * c

@router.get("/zones", response_model=List[DangerZone])
async def get_zones(
    lat: Optional[float] = Query(None),
    lng: Optional[float] = Query(None),
    radius: float = Query(50, description="Search radius in km")
):
    """Get danger zones, optionally filtered by proximity"""
    if lat is not None and lng is not None:
        nearby = []
        for zone in DANGER_ZONES:
            distance = haversine(lat, lng, zone["lat"], zone["lng"])
            if distance <= radius:
                nearby.append(zone)
        return nearby
    return DANGER_ZONES

@router.post("/check")
async def check_location(req: CheckRequest):
    """Check if a location is inside any danger zone"""
    alerts = []
    
    for zone in DANGER_ZONES:
        distance = haversine(req.lat, req.lng, zone["lat"], zone["lng"])
        
        if distance <= zone["radius"]:
            alerts.append({
                "zone": zone,
                "distance": round(distance * 1000),  # meters
                "status": "inside"
            })
        elif distance <= zone["radius"] * 2:
            alerts.append({
                "zone": zone,
                "distance": round(distance * 1000),
                "status": "approaching"
            })
    
    return {
        "lat": req.lat,
        "lng": req.lng,
        "is_safe": len(alerts) == 0,
        "alerts": alerts
    }

@router.get("/stats")
async def get_stats():
    """Get geofence statistics"""
    severity_counts = {"high": 0, "medium": 0, "low": 0}
    type_counts = {}
    
    for zone in DANGER_ZONES:
        severity_counts[zone["severity"]] = severity_counts.get(zone["severity"], 0) + 1
        type_counts[zone["type"]] = type_counts.get(zone["type"], 0) + 1
    
    return {
        "total_zones": len(DANGER_ZONES),
        "by_severity": severity_counts,
        "by_type": type_counts
    }
