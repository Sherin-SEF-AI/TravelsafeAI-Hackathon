"""
TravelSafe AI - Emergency API v1 (Extended)

Complete emergency features including SOS system, check-ins, location sharing,
emergency contacts, and emergency resources.
"""

from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel, Field
from datetime import datetime, timezone
from typing import List, Optional
import uuid

from app.schemas import (
    EmergencyInfoResponse, PanicAlertRequest, PanicAlertResponse,
    CheckInCreate, CheckInResponse
)
from app.services.emergency.handler import EmergencyHandler
from app.emergency import (
    sos_service,
    checkin_service,
    location_sharing_service,
    EmergencyContact,
    EmergencyNumber,
    ContactPriority,
    EMERGENCY_NUMBERS,
)

router = APIRouter()
emergency_handler = EmergencyHandler()

# In-memory store for demo
check_ins_db = {}


# ============ Extended Request/Response Models ============

class SOSInitiateRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    country_code: Optional[str] = None


class SOSResolveRequest(BaseModel):
    notes: Optional[str] = None


class EmergencyContactRequest(BaseModel):
    name: str
    relationship: str
    phone: str
    email: Optional[str] = None
    priority: int = Field(default=2, ge=1, le=3)
    share_location: bool = True
    share_trip_details: bool = True
    send_sms_on_sos: bool = True
    send_email_on_sos: bool = True


class CheckInScheduleRequest(BaseModel):
    interval_hours: int = Field(default=24, ge=1, le=168)
    grace_period_minutes: int = Field(default=30, ge=5, le=120)
    alert_delay_minutes: int = Field(default=60, ge=15, le=240)
    trip_id: Optional[str] = None


class CheckInRecordRequest(BaseModel):
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class LocationShareRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    duration_hours: float = Field(default=4.0, ge=0.5, le=72)
    contact_ids: Optional[List[str]] = None


class LocationUpdateRequest(BaseModel):
    latitude: float = Field(..., ge=-90, le=90)
    longitude: float = Field(..., ge=-180, le=180)
    accuracy: Optional[float] = None


# ============ Original Endpoints (Preserved) ============

@router.get("/info", response_model=EmergencyInfoResponse)
async def get_emergency_info(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    country_code: str = Query(None)
):
    """Get comprehensive emergency information for a location."""
    result = await emergency_handler.get_emergency_info(
        latitude=lat,
        longitude=lng,
        country_code=country_code
    )
    return EmergencyInfoResponse(**result)


@router.post("/panic", response_model=PanicAlertResponse)
async def trigger_panic_alert(request: PanicAlertRequest):
    """Trigger a panic alert (legacy - use /sos/initiate for new flow)."""
    result = await emergency_handler.trigger_panic_alert(
        user_id=request.user_id,
        latitude=request.latitude,
        longitude=request.longitude,
        message=request.message
    )
    return PanicAlertResponse(
        alert_id=result.get("alert_id", str(uuid.uuid4())),
        status=result.get("status", "sent"),
        contacts_notified=result.get("contacts_notified", 0),
        timestamp=datetime.now(timezone.utc)
    )


@router.post("/check-in", response_model=CheckInResponse)
async def create_check_in(check_in_data: CheckInCreate, user_id: str = Query("anonymous")):
    """Schedule a safety check-in (legacy)."""
    check_in_id = uuid.uuid4()
    check_in = CheckInResponse(
        id=check_in_id,
        scheduled_at=check_in_data.scheduled_at,
        checked_in_at=None,
        status="pending"
    )
    check_ins_db[str(check_in_id)] = {"user_id": user_id, **check_in.model_dump()}
    return check_in


@router.post("/check-in/{check_in_id}/complete", response_model=CheckInResponse)
async def complete_check_in(check_in_id: str, lat: float = Query(None), lng: float = Query(None)):
    """Mark a check-in as completed (legacy)."""
    check_in = check_ins_db.get(check_in_id)
    if not check_in:
        raise HTTPException(status_code=404, detail="Check-in not found")
    check_in["checked_in_at"] = datetime.now(timezone.utc)
    check_in["status"] = "completed"
    if lat and lng:
        check_in["location"] = {"lat": lat, "lng": lng}
    return CheckInResponse(**check_in)


@router.get("/check-ins", response_model=List[CheckInResponse])
async def get_user_check_ins(user_id: str = Query("anonymous"), status: str = Query(None)):
    """Get all check-ins for a user (legacy)."""
    check_ins = [v for v in check_ins_db.values() if v.get("user_id") == user_id]
    if status:
        check_ins = [c for c in check_ins if c.get("status") == status]
    return [CheckInResponse(**c) for c in check_ins]


@router.get("/hospitals")
async def get_nearby_hospitals(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    radius_km: float = Query(10, ge=1, le=50)
):
    """Get nearby hospitals and medical facilities."""
    return await emergency_handler.get_nearby_hospitals(latitude=lat, longitude=lng, radius_km=radius_km)


@router.get("/embassy")
async def get_nearest_embassy(
    lat: float = Query(..., ge=-90, le=90),
    lng: float = Query(..., ge=-180, le=180),
    nationality: str = Query("US")
):
    """Get nearest embassy or consulate for user's nationality."""
    return await emergency_handler.get_nearest_embassy(latitude=lat, longitude=lng, nationality=nationality.upper())


# ============ SOS System Endpoints ============

@router.post("/sos/initiate")
async def initiate_sos(request: SOSInitiateRequest, user_id: str = Query(...)):
    """Initiate an SOS event. User has countdown period to cancel."""
    sos_event = await sos_service.initiate_sos(
        user_id=user_id,
        latitude=request.latitude,
        longitude=request.longitude,
        country_code=request.country_code,
    )
    return {
        "sos_id": sos_event.id,
        "status": sos_event.status.value,
        "initiated_at": sos_event.initiated_at.isoformat(),
        "message": "SOS initiated. Confirm within countdown to notify contacts.",
    }


@router.post("/sos/{sos_id}/confirm")
async def confirm_sos(sos_id: str):
    """Confirm SOS after countdown. Triggers all emergency actions."""
    try:
        result = await sos_service.confirm_sos(sos_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    response = {
        "sos_id": result.sos_event.id,
        "status": result.sos_event.status.value,
        "confirmed_at": result.sos_event.confirmed_at.isoformat() if result.sos_event.confirmed_at else None,
        "actions_taken": {
            "location_shared": result.sos_event.location_shared,
            "contacts_notified": len(result.contacts_notified),
            "sms_sent": result.sms_sent_count,
            "email_sent": result.email_sent_count,
        },
    }
    if result.location_share:
        response["location_share_url"] = result.location_share.get_share_url()
    if result.emergency_numbers:
        response["emergency_numbers"] = {
            "police": result.emergency_numbers.police,
            "ambulance": result.emergency_numbers.ambulance,
            "general": result.emergency_numbers.general_emergency,
        }
    return response


@router.post("/sos/{sos_id}/cancel")
async def cancel_sos(sos_id: str):
    """Cancel SOS during countdown period."""
    try:
        sos_event = await sos_service.cancel_sos(sos_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"sos_id": sos_event.id, "status": sos_event.status.value, "message": "SOS cancelled."}


@router.post("/sos/{sos_id}/resolve")
async def resolve_sos(sos_id: str, request: SOSResolveRequest):
    """Mark SOS as resolved."""
    try:
        sos_event = await sos_service.resolve_sos(sos_id, request.notes)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"sos_id": sos_event.id, "status": sos_event.status.value}


@router.get("/sos/history")
async def get_sos_history(user_id: str = Query(...)):
    """Get SOS history for a user."""
    events = sos_service.get_user_sos_history(user_id)
    return {"events": [{"id": e.id, "status": e.status.value, "initiated_at": e.initiated_at.isoformat()} for e in events]}


# ============ Emergency Contact Endpoints ============

@router.get("/contacts")
async def get_contacts(user_id: str = Query(...)):
    """Get all emergency contacts for a user."""
    contacts = sos_service.get_contacts(user_id)
    return {"contacts": [{"id": c.id, "name": c.name, "phone": c.phone, "priority": c.priority.value} for c in contacts]}


@router.post("/contacts")
async def add_contact(request: EmergencyContactRequest, user_id: str = Query(...)):
    """Add an emergency contact."""
    contact = EmergencyContact.create(
        user_id=user_id, name=request.name, relationship=request.relationship, phone=request.phone,
        email=request.email, priority=ContactPriority(request.priority),
        share_location=request.share_location, send_sms_on_sos=request.send_sms_on_sos,
    )
    sos_service.add_contact(contact)
    return {"id": contact.id, "message": "Contact added."}


@router.delete("/contacts/{contact_id}")
async def delete_contact(contact_id: str):
    """Delete an emergency contact."""
    if not sos_service.delete_contact(contact_id):
        raise HTTPException(status_code=404, detail="Contact not found")
    return {"message": "Contact deleted."}


# ============ Advanced Check-In Endpoints ============

@router.get("/checkin/schedule")
async def get_checkin_schedule(user_id: str = Query(...)):
    """Get check-in schedule for a user."""
    schedule = await checkin_service.get_schedule(user_id)
    if not schedule:
        return {"schedule": None}
    return {"schedule": {"id": schedule.id, "interval_hours": schedule.interval_hours, "is_active": schedule.is_active, "next_due_at": schedule.next_due_at.isoformat() if schedule.next_due_at else None}}


@router.post("/checkin/schedule")
async def create_checkin_schedule(request: CheckInScheduleRequest, user_id: str = Query(...)):
    """Create check-in schedule."""
    schedule = await checkin_service.create_schedule(user_id=user_id, interval_hours=request.interval_hours)
    return {"schedule_id": schedule.id, "next_due_at": schedule.next_due_at.isoformat() if schedule.next_due_at else None}


@router.post("/checkin/record")
async def record_checkin(request: CheckInRecordRequest, user_id: str = Query(...)):
    """Record a check-in."""
    record = await checkin_service.record_check_in(user_id, request.latitude, request.longitude)
    if not record:
        raise HTTPException(status_code=400, detail="No active schedule")
    schedule = await checkin_service.get_schedule(user_id)
    return {"message": "Check-in recorded.", "next_due_at": schedule.next_due_at.isoformat() if schedule and schedule.next_due_at else None}


# ============ Location Sharing Endpoints ============

@router.post("/share-location")
async def create_location_share(request: LocationShareRequest, user_id: str = Query(...)):
    """Create a location share link."""
    share = await location_sharing_service.create_share(user_id=user_id, latitude=request.latitude, longitude=request.longitude, duration_hours=request.duration_hours)
    return {"share_id": share.id, "share_url": share.get_share_url(), "expires_at": share.expires_at.isoformat()}


@router.get("/share/{token}")
async def view_location_share(token: str, viewer_id: Optional[str] = Query(None)):
    """View a shared location (public endpoint)."""
    data = await location_sharing_service.view_share(token, viewer_id)
    if not data:
        raise HTTPException(status_code=404, detail="Share not found or expired")
    return data


@router.post("/share/{share_id}/revoke")
async def revoke_location_share(share_id: str, user_id: str = Query(...)):
    """Revoke a location share."""
    if not await location_sharing_service.revoke_share(share_id, user_id):
        raise HTTPException(status_code=404, detail="Share not found")
    return {"message": "Share revoked."}


# ============ Emergency Numbers Endpoints ============

@router.get("/numbers/{country_code}")
async def get_emergency_numbers(country_code: str):
    """Get emergency numbers for a country."""
    numbers = EmergencyNumber.from_country_code(country_code)
    if not numbers:
        raise HTTPException(status_code=404, detail=f"No numbers for {country_code}")
    return {"country": numbers.country_name, "police": numbers.police, "ambulance": numbers.ambulance, "general": numbers.general_emergency}


@router.get("/numbers")
async def list_emergency_numbers():
    """List all emergency numbers."""
    return {"countries": [{"code": c, "name": d["country_name"], "general": d["general_emergency"]} for c, d in EMERGENCY_NUMBERS.items()]}


@router.get("/phrases/{country_code}")
async def get_emergency_phrases(country_code: str):
    """Get essential emergency phrases in local language."""
    return await emergency_handler.get_emergency_phrases(country_code.upper())
