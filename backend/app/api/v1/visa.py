"""
VisaVerse AI - Visa API v1
AI-powered visa requirements, document preparation, and embassy information.
"""

from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel, Field
from typing import List, Optional
from dataclasses import asdict

from app.visa import visa_service, COUNTRY_NAMES

router = APIRouter()


# ============ Request/Response Models ============

class VisaCheckRequest(BaseModel):
    destination: str = Field(..., min_length=2, max_length=5, description="Destination country code (e.g., US, UK, DE)")
    nationality: str = Field(..., min_length=2, max_length=5, description="Nationality country code (e.g., IN, US, UK)")


class DocumentChecklistRequest(BaseModel):
    destination: str = Field(..., min_length=2)
    nationality: str = Field(..., min_length=2)
    visa_category: str = Field(default="tourist", description="tourist, business, work, student")


class EmbassySearchRequest(BaseModel):
    country_for: str = Field(..., description="Country whose embassy you're looking for")
    country_in: str = Field(..., description="Country where the embassy is located")


# ============ Visa Requirements Endpoints ============

@router.get("/check")
async def check_visa_requirement(
    destination: str = Query(..., min_length=2, description="Destination country code"),
    nationality: str = Query(..., min_length=2, description="Your nationality code"),
):
    """
    Check visa requirements for traveling from one country to another.
    
    Returns visa type, requirements, processing time, and costs.
    """
    result = visa_service.check_visa_requirement(destination, nationality)
    return result


@router.post("/check")
async def check_visa_requirement_post(request: VisaCheckRequest):
    """Check visa requirements (POST version for complex queries)."""
    return visa_service.check_visa_requirement(request.destination, request.nationality)


@router.get("/countries")
async def list_countries():
    """Get list of all supported countries with their codes."""
    return {
        "countries": [
            {"code": code, "name": name}
            for code, name in sorted(COUNTRY_NAMES.items(), key=lambda x: x[1])
        ]
    }


# ============ Document Preparation Endpoints ============

@router.get("/documents")
async def get_document_checklist(
    destination: str = Query(..., description="Destination country code"),
    nationality: str = Query(..., description="Your nationality code"),
    visa_category: str = Query(default="tourist", description="Visa category: tourist, business, work, student"),
):
    """
    Generate a comprehensive document checklist for visa application.
    
    Returns required documents, optional documents, tips, and estimated costs.
    """
    checklist = visa_service.generate_document_checklist(
        destination=destination,
        nationality=nationality,
        visa_category=visa_category
    )
    
    return {
        "visa_type": checklist.visa_type,
        "destination": checklist.destination,
        "required_documents": checklist.required_documents,
        "optional_documents": checklist.optional_documents,
        "tips": checklist.tips,
        "estimated_cost_usd": checklist.estimated_cost,
        "processing_time": checklist.processing_time,
    }


@router.post("/documents")
async def generate_document_checklist_post(request: DocumentChecklistRequest):
    """Generate document checklist (POST version)."""
    checklist = visa_service.generate_document_checklist(
        destination=request.destination,
        nationality=request.nationality,
        visa_category=request.visa_category
    )
    
    return {
        "visa_type": checklist.visa_type,
        "destination": checklist.destination,
        "required_documents": checklist.required_documents,
        "optional_documents": checklist.optional_documents,
        "tips": checklist.tips,
        "estimated_cost_usd": checklist.estimated_cost,
        "processing_time": checklist.processing_time,
    }


# ============ Digital Nomad / Work Permit Endpoints ============

@router.get("/digital-nomad")
async def list_digital_nomad_visas():
    """
    Get all countries offering digital nomad/remote work visas.
    
    Returns comprehensive list with income requirements, costs, and tax info.
    """
    options = visa_service.get_digital_nomad_options()
    return {
        "total": len(options),
        "digital_nomad_visas": options
    }


@router.get("/digital-nomad/{country_code}")
async def get_digital_nomad_visa(country_code: str):
    """
    Get detailed digital nomad visa information for a specific country.
    """
    visa = visa_service.get_digital_nomad_visa(country_code)
    if not visa:
        raise HTTPException(
            status_code=404, 
            detail=f"No digital nomad visa available for {country_code}. Try: PT, ES, DE, AE, TH, ID, HR, EE, MX, BR"
        )
    return visa


@router.get("/work-permits/{country_code}")
async def get_work_permit_info(country_code: str):
    """
    Get work permit requirements for a country.
    """
    # For now, return generic work permit info - can be expanded
    country_name = COUNTRY_NAMES.get(country_code.upper(), country_code)
    
    return {
        "country": country_name,
        "country_code": country_code.upper(),
        "work_permit_types": [
            {"type": "Skilled Worker Visa", "description": "For professionals with job offers"},
            {"type": "Intra-company Transfer", "description": "For employees transferring within company"},
            {"type": "Self-Employment Visa", "description": "For entrepreneurs and freelancers"},
        ],
        "general_requirements": [
            "Valid job offer from employer in destination country",
            "Employer sponsorship (most countries)",
            "Proof of qualifications",
            "Clean criminal record",
            "Health insurance",
        ],
        "tip": "Requirements vary significantly by country. Check specific embassy requirements.",
        "digital_nomad_available": visa_service.get_digital_nomad_visa(country_code) is not None,
    }


# ============ Embassy Finder Endpoints ============

@router.get("/embassies")
async def find_embassies(
    country_for: str = Query(..., description="Country whose embassy you need (e.g., US)"),
    country_in: str = Query(..., description="Country where you are located (e.g., IN)"),
):
    """
    Find embassies and consulates for a country in another country.
    
    Returns addresses, contact info, services, and appointment booking links.
    """
    embassies = visa_service.find_embassies(country_for, country_in)
    
    if not embassies:
        return {
            "country_for": COUNTRY_NAMES.get(country_for.upper(), country_for),
            "country_in": COUNTRY_NAMES.get(country_in.upper(), country_in),
            "embassies": [],
            "message": "Embassy information not in database. Please search online for the official embassy website.",
            "search_tip": f"Search: '{COUNTRY_NAMES.get(country_for.upper(), country_for)} embassy in {COUNTRY_NAMES.get(country_in.upper(), country_in)}'"
        }
    
    return {
        "country_for": COUNTRY_NAMES.get(country_for.upper(), country_for),
        "country_in": COUNTRY_NAMES.get(country_in.upper(), country_in),
        "embassies": embassies,
        "total": len(embassies),
    }


# ============ AI-Powered Visa Assistant ============

@router.get("/ai-guide")
async def get_ai_visa_guidance(
    destination: str = Query(...),
    nationality: str = Query(...),
    purpose: str = Query(default="tourist", description="travel purpose"),
):
    """
    Get AI-generated visa guidance with personalized recommendations.
    """
    # Get base visa info
    visa_info = visa_service.check_visa_requirement(destination, nationality)
    checklist = visa_service.generate_document_checklist(destination, nationality, purpose)
    
    # Check for digital nomad option
    dn_visa = visa_service.get_digital_nomad_visa(destination)
    
    # Generate guidance
    guidance = {
        "destination": visa_info["destination"],
        "nationality": visa_info["nationality"],
        "summary": f"{'✅ Good news!' if visa_info['visa_type'] == 'visa_free' else '📋'} {visa_info['visa_type_display']} for {visa_info['nationality']} citizens visiting {visa_info['destination']}.",
        "visa_details": visa_info,
        "document_checklist": {
            "required": checklist.required_documents,
            "optional": checklist.optional_documents,
        },
        "application_tips": checklist.tips,
        "estimated_cost": checklist.estimated_cost,
        "processing_time": checklist.processing_time,
        "digital_nomad_option": dn_visa,
        "next_steps": _generate_next_steps(visa_info, purpose),
    }
    
    return guidance


def _generate_next_steps(visa_info: dict, purpose: str) -> List[str]:
    """Generate next steps based on visa type."""
    visa_type = visa_info["visa_type"]
    
    if visa_type == "visa_free":
        return [
            "Book your flights and accommodation",
            "Ensure passport has 6 months validity",
            "Print any required authorization (ESTA/ETA if applicable)",
            "Prepare proof of return ticket and funds for immigration",
        ]
    elif visa_type == "e_visa":
        return [
            "Visit the official e-Visa portal for the destination country",
            "Fill out the online application form",
            "Pay the application fee online",
            "Download and print your approved e-Visa",
            "Carry the printed e-Visa when traveling",
        ]
    elif visa_type == "visa_on_arrival":
        return [
            "Prepare required documents before travel",
            "Carry sufficient cash for visa fee",
            "Have passport photos ready",
            "Expect queues at immigration - budget extra time",
        ]
    else:  # visa_required
        return [
            "Gather all required documents from the checklist",
            "Book an appointment at the embassy/visa center",
            "Complete visa application form accurately",
            "Attend biometrics appointment if required",
            "Wait for processing (can take weeks)",
            "Collect passport with visa or have it delivered",
        ]
