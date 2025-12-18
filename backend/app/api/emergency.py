"""
Emergency Features API Endpoints

One-tap emergency access and check-in system.
"""

from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.services.emergency.handler import EmergencyHandler

router = APIRouter()
emergency_handler = EmergencyHandler()


class EmergencyContact(BaseModel):
    """Emergency contact model."""
    name: str
    phone: str
    email: Optional[str] = None
    relationship: str
    notify_on_panic: bool = True
    notify_on_checkin_miss: bool = True


class CheckIn(BaseModel):
    """Check-in model."""
    user_id: str
    expected_time: datetime
    message: Optional[str] = None
    location: Optional[dict] = None


@router.get("/info")
async def get_emergency_info(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"),
    country_code: Optional[str] = Query(None, description="Country code")
):
    """
    Get all emergency information for current location.
    
    Returns local emergency numbers, nearest hospital, embassy contacts.
    One-tap access optimized for emergencies.
    """
    info = await emergency_handler.get_emergency_info(
        latitude=lat,
        longitude=lng,
        country_code=country_code
    )
    return {
        "location": {"lat": lat, "lng": lng},
        "emergency_numbers": info["emergency_numbers"],
        "nearest_hospital": info["nearest_hospital"],
        "nearest_police": info.get("nearest_police"),
        "embassy": info.get("embassy"),
        "phrases": info.get("phrases", [])
    }


@router.get("/numbers/{country_code}")
async def get_emergency_numbers(country_code: str):
    """Get emergency numbers for a country."""
    numbers = await emergency_handler.get_emergency_numbers(country_code.upper())
    return {
        "country_code": country_code.upper(),
        "numbers": numbers
    }


@router.get("/hospitals")
async def get_nearby_hospitals(
    lat: float = Query(..., description="Latitude"),
    lng: float = Query(..., description="Longitude"),
    radius_km: float = Query(10, description="Search radius"),
    limit: int = Query(5, description="Maximum results")
):
    """Get nearby hospitals and medical facilities."""
    hospitals = await emergency_handler.get_nearby_hospitals(
        latitude=lat,
        longitude=lng,
        radius_km=radius_km,
        limit=limit
    )
    return {
        "hospitals": hospitals,
        "count": len(hospitals)
    }


@router.get("/embassy/{country_code}")
async def get_embassy_info(
    country_code: str,
    nationality: str = Query("US", description="User's nationality for embassy lookup")
):
    """Get embassy/consulate information for a country."""
    embassy = await emergency_handler.get_embassy(
        country_code=country_code.upper(),
        nationality=nationality.upper()
    )
    return embassy


@router.post("/panic")
async def trigger_panic(
    user_id: str,
    lat: float,
    lng: float,
    message: Optional[str] = None
):
    """
    Trigger panic alert.
    
    Immediately notifies all emergency contacts with location.
    """
    result = await emergency_handler.trigger_panic(
        user_id=user_id,
        latitude=lat,
        longitude=lng,
        message=message
    )
    return {
        "status": "alerts_sent",
        "contacts_notified": result["contacts_notified"],
        "emergency_info": result["emergency_info"],
        "timestamp": datetime.utcnow()
    }


@router.post("/checkin")
async def create_checkin(checkin: CheckIn):
    """
    Set expected check-in time.
    
    If user fails to check in, emergency contacts are notified.
    """
    result = await emergency_handler.create_checkin(
        user_id=checkin.user_id,
        expected_time=checkin.expected_time,
        message=checkin.message,
        location=checkin.location
    )
    return {
        "checkin_id": result["checkin_id"],
        "expected_time": checkin.expected_time,
        "status": "active"
    }


@router.post("/checkin/{checkin_id}/confirm")
async def confirm_checkin(checkin_id: str):
    """Confirm check-in (user is safe)."""
    await emergency_handler.confirm_checkin(checkin_id)
    return {"status": "confirmed", "checkin_id": checkin_id}


@router.delete("/checkin/{checkin_id}")
async def cancel_checkin(checkin_id: str):
    """Cancel a pending check-in."""
    await emergency_handler.cancel_checkin(checkin_id)
    return {"status": "cancelled"}


@router.get("/phrases/{language_code}")
async def get_emergency_phrases(language_code: str):
    """
    Get emergency phrases in local language.
    
    Includes: help, police, hospital, embassy contact request.
    """
    phrases = await emergency_handler.get_phrases(language_code.lower())
    return {
        "language": language_code.lower(),
        "phrases": phrases
    }


@router.post("/contacts")
async def set_emergency_contacts(
    user_id: str,
    contacts: List[EmergencyContact]
):
    """Set user's emergency contacts."""
    result = await emergency_handler.set_contacts(
        user_id=user_id,
        contacts=[c.dict() for c in contacts]
    )
    return {
        "user_id": user_id,
        "contacts_saved": len(contacts),
        "status": "saved"
    }


@router.get("/contacts/{user_id}")
async def get_emergency_contacts(user_id: str):
    """Get user's emergency contacts."""
    contacts = await emergency_handler.get_contacts(user_id)
    return {
        "user_id": user_id,
        "contacts": contacts
    }
