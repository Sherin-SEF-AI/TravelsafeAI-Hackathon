"""
TravelSafe AI - Trips API v1

Trip planning with safety briefings and itinerary management.
"""

from fastapi import APIRouter, Query, HTTPException
from datetime import datetime, timezone
from typing import List
import uuid

from app.schemas import TripCreate, TripResponse, TripLocationResponse
from app.services.trips.planner import TripPlanner

router = APIRouter()
trip_planner = TripPlanner()

# In-memory store for demo
trips_db = {}


@router.post("/", response_model=TripResponse)
async def create_trip(trip_data: TripCreate, user_id: str = Query("anonymous")):
    """
    Create a new trip with automatic safety analysis.
    
    Returns:
    - Trip details
    - Safety briefing for destination
    - Packing recommendations based on location and dates
    """
    trip_id = uuid.uuid4()
    
    # Generate safety briefing
    safety_briefing = await trip_planner.generate_safety_briefing(
        country_code=trip_data.destination_country,
        city=trip_data.destination_city,
        start_date=trip_data.start_date,
        end_date=trip_data.end_date
    )
    
    # Generate packing recommendations
    packing = await trip_planner.generate_packing_list(
        country_code=trip_data.destination_country,
        start_date=trip_data.start_date,
        end_date=trip_data.end_date
    )
    
    locations = []
    if trip_data.locations:
        for i, loc in enumerate(trip_data.locations):
            locations.append(TripLocationResponse(
                id=uuid.uuid4(),
                name=loc.name,
                latitude=loc.latitude,
                longitude=loc.longitude,
                arrival_time=loc.arrival_time,
                departure_time=loc.departure_time,
                location_type=loc.location_type,
                notes=loc.notes,
                sequence_order=i,
                safety_score=None  # Would calculate
            ))
    
    trip = TripResponse(
        id=trip_id,
        name=trip_data.name,
        destination_country=trip_data.destination_country,
        destination_city=trip_data.destination_city,
        start_date=trip_data.start_date,
        end_date=trip_data.end_date,
        status="planned",
        safety_briefing=safety_briefing,
        locations=locations,
        created_at=datetime.now(timezone.utc)
    )
    
    trips_db[str(trip_id)] = trip
    
    return trip


@router.get("/", response_model=List[TripResponse])
async def get_user_trips(
    user_id: str = Query("anonymous"),
    status: str = Query(None, description="Filter by status: planned, active, completed, cancelled")
):
    """Get all trips for a user."""
    trips = list(trips_db.values())
    
    if status:
        trips = [t for t in trips if t.status == status]
    
    return trips


@router.get("/{trip_id}", response_model=TripResponse)
async def get_trip(trip_id: str):
    """Get a specific trip."""
    trip = trips_db.get(trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    return trip


@router.put("/{trip_id}/status")
async def update_trip_status(trip_id: str, status: str = Query(...)):
    """Update trip status (e.g., mark as active when departing)."""
    trip = trips_db.get(trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    trip.status = status
    return {"success": True, "new_status": status}


@router.delete("/{trip_id}")
async def delete_trip(trip_id: str):
    """Delete a trip."""
    if trip_id not in trips_db:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    del trips_db[trip_id]
    return {"success": True}


@router.post("/{trip_id}/locations")
async def add_trip_location(trip_id: str, location_data: dict):
    """Add a location to the trip itinerary."""
    trip = trips_db.get(trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    location = TripLocationResponse(
        id=uuid.uuid4(),
        name=location_data.get("name"),
        latitude=location_data.get("latitude"),
        longitude=location_data.get("longitude"),
        location_type=location_data.get("location_type", "other"),
        sequence_order=len(trip.locations),
        safety_score=None
    )
    
    trip.locations.append(location)
    return location


@router.get("/{trip_id}/safety-briefing")
async def get_trip_safety_briefing(trip_id: str):
    """Get or regenerate the safety briefing for a trip."""
    trip = trips_db.get(trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    
    if not trip.safety_briefing:
        trip.safety_briefing = await trip_planner.generate_safety_briefing(
            country_code=trip.destination_country,
            city=trip.destination_city,
            start_date=trip.start_date,
            end_date=trip.end_date
        )
    
    return trip.safety_briefing
