"""
Trip Planning API Endpoints

Trip management with integrated safety intelligence.
"""

from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date

from app.services.trips.planner import TripPlanner

router = APIRouter()
trip_planner = TripPlanner()


class TripCreate(BaseModel):
    """Create trip request."""
    user_id: str
    name: str
    destinations: List[dict]  # [{country, city, lat, lng, arrival, departure}]
    travelers: int = 1
    traveler_profile: Optional[dict] = None  # {gender, age, solo, medical_conditions}


class Trip(BaseModel):
    """Trip model."""
    id: str
    user_id: str
    name: str
    destinations: List[dict]
    travelers: int
    status: str
    created_at: datetime
    safety_briefing: Optional[dict] = None


class ItineraryItem(BaseModel):
    """Itinerary item."""
    date: date
    time: Optional[str] = None
    activity: str
    location: dict
    notes: Optional[str] = None


@router.post("/")
async def create_trip(trip: TripCreate) -> Trip:
    """Create a new trip and generate safety briefing."""
    result = await trip_planner.create_trip(
        user_id=trip.user_id,
        name=trip.name,
        destinations=trip.destinations,
        travelers=trip.travelers,
        traveler_profile=trip.traveler_profile
    )
    return Trip(**result)


@router.get("/{trip_id}")
async def get_trip(trip_id: str) -> Trip:
    """Get trip details."""
    trip = await trip_planner.get_trip(trip_id)
    if not trip:
        raise HTTPException(status_code=404, detail="Trip not found")
    return Trip(**trip)


@router.get("/{trip_id}/briefing")
async def get_safety_briefing(trip_id: str):
    """
    Get comprehensive pre-trip safety briefing.
    
    Includes advisories, vaccinations, visa info, insurance recommendations,
    and emergency contacts.
    """
    briefing = await trip_planner.generate_briefing(trip_id)
    if not briefing:
        raise HTTPException(status_code=404, detail="Trip not found")
    return {
        "trip_id": trip_id,
        "briefing": briefing,
        "generated_at": datetime.utcnow()
    }


@router.post("/{trip_id}/itinerary")
async def add_itinerary_item(trip_id: str, item: ItineraryItem):
    """Add an itinerary item and get safety considerations."""
    result = await trip_planner.add_itinerary_item(
        trip_id=trip_id,
        item=item.dict()
    )
    return {
        "item": result["item"],
        "safety_considerations": result["safety_considerations"],
        "recommendations": result["recommendations"]
    }


@router.get("/{trip_id}/itinerary/analyze")
async def analyze_itinerary(trip_id: str):
    """
    Analyze full itinerary for safety considerations.
    
    Identifies potential risks for each activity and provides guidance.
    """
    analysis = await trip_planner.analyze_itinerary(trip_id)
    return {
        "trip_id": trip_id,
        "analysis": analysis,
        "risk_summary": analysis.get("summary"),
        "recommendations": analysis.get("recommendations")
    }


@router.get("/{trip_id}/packing")
async def get_packing_recommendations(trip_id: str):
    """
    Get smart packing recommendations based on destination risks.
    
    Suggests safety-relevant items: medications, water purification,
    appropriate clothing, etc.
    """
    recommendations = await trip_planner.get_packing_list(trip_id)
    return {
        "trip_id": trip_id,
        "essential": recommendations.get("essential", []),
        "recommended": recommendations.get("recommended", []),
        "optional": recommendations.get("optional", []),
        "destination_specific": recommendations.get("destination_specific", [])
    }


@router.get("/user/{user_id}")
async def get_user_trips(
    user_id: str,
    status: Optional[str] = Query(None, description="Filter by status: upcoming, active, completed")
):
    """Get all trips for a user."""
    trips = await trip_planner.get_user_trips(user_id, status)
    return {
        "user_id": user_id,
        "trips": trips,
        "count": len(trips)
    }
