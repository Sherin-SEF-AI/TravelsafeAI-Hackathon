"""
VisaVerse AI - Visa Service
Handles visa checks, document preparation, and embassy information.
"""

from typing import Optional, List
from dataclasses import dataclass, asdict

from .database import (
    get_visa_requirement, 
    get_digital_nomad_visa,
    list_digital_nomad_countries,
    COUNTRY_NAMES,
    VisaType,
    VisaRequirement,
    DigitalNomadVisa,
)


@dataclass
class DocumentChecklist:
    """Generated document checklist for visa application."""
    visa_type: str
    destination: str
    required_documents: List[dict]
    optional_documents: List[dict]
    tips: List[str]
    estimated_cost: float
    processing_time: str


@dataclass 
class EmbassyInfo:
    """Embassy/Consulate information."""
    name: str
    country: str
    city: str
    address: str
    phone: str
    email: str
    website: str
    hours: str
    services: List[str]
    appointment_required: bool
    appointment_url: Optional[str] = None


# Embassy database
EMBASSIES = {
    "US": {
        "IN": [
            EmbassyInfo(
                name="U.S. Embassy New Delhi",
                country="India",
                city="New Delhi",
                address="Shantipath, Chanakyapuri, New Delhi 110021",
                phone="+91-11-2419-8000",
                email="aikitnewdelhi@state.gov",
                website="https://in.usembassy.gov",
                hours="Mon-Fri 8:30 AM - 5:30 PM",
                services=["Visa Services", "Passport Services", "Notarial Services", "Emergency Assistance"],
                appointment_required=True,
                appointment_url="https://www.ustraveldocs.com/in/"
            ),
            EmbassyInfo(
                name="U.S. Consulate Mumbai",
                country="India", 
                city="Mumbai",
                address="C-49, G-Block, Bandra Kurla Complex, Mumbai 400051",
                phone="+91-22-2672-4000",
                email="MumbaiACS@state.gov",
                website="https://in.usembassy.gov/embassy-consulates/mumbai/",
                hours="Mon-Fri 8:30 AM - 5:00 PM",
                services=["Visa Services", "Passport Services", "Notarial Services"],
                appointment_required=True,
                appointment_url="https://www.ustraveldocs.com/in/"
            ),
        ],
        "UK": [
            EmbassyInfo(
                name="U.S. Embassy London",
                country="United Kingdom",
                city="London",
                address="33 Nine Elms Lane, London SW11 7US",
                phone="+44-20-7499-9000",
                email="SCSLondon@state.gov",
                website="https://uk.usembassy.gov",
                hours="Mon-Fri 8:30 AM - 5:30 PM",
                services=["Visa Services", "Passport Services", "Notarial Services"],
                appointment_required=True,
                appointment_url="https://www.ustraveldocs.com/gb/"
            ),
        ],
    },
    "UK": {
        "IN": [
            EmbassyInfo(
                name="British High Commission New Delhi",
                country="India",
                city="New Delhi", 
                address="Shantipath, Chanakyapuri, New Delhi 110021",
                phone="+91-11-2419-2100",
                email="web.newdelhi@fco.gov.uk",
                website="https://www.gov.uk/world/india",
                hours="Mon-Fri 8:30 AM - 5:00 PM",
                services=["Visa Services", "Passport Services", "Consular Assistance"],
                appointment_required=True,
                appointment_url="https://www.vfsglobal.co.uk/in/en"
            ),
        ],
        "US": [
            EmbassyInfo(
                name="British Embassy Washington",
                country="United States",
                city="Washington DC",
                address="3100 Massachusetts Avenue NW, Washington DC 20008",
                phone="+1-202-588-6500",
                email="ukinusa@fco.gov.uk",
                website="https://www.gov.uk/world/usa",
                hours="Mon-Fri 9:00 AM - 5:00 PM",
                services=["Passport Services", "Consular Assistance", "Notarial Services"],
                appointment_required=True,
            ),
        ],
    },
    "SCHENGEN": {
        "IN": [
            EmbassyInfo(
                name="VFS Global - Schengen Visa Applications",
                country="India",
                city="New Delhi",
                address="Multiple centers across India",
                phone="+91-11-4064-8160",
                email="info.blrin@vfshelpline.com",
                website="https://www.vfsglobal.com",
                hours="Mon-Fri 8:00 AM - 3:00 PM",
                services=["Schengen Visa Processing", "Document Verification", "Biometrics"],
                appointment_required=True,
                appointment_url="https://www.vfsglobal.com"
            ),
        ],
    },
}


class VisaService:
    """Service for visa-related operations."""
    
    def check_visa_requirement(
        self, 
        destination: str, 
        nationality: str
    ) -> dict:
        """Check visa requirements for a destination and nationality."""
        requirement = get_visa_requirement(destination, nationality)
        
        dest_name = COUNTRY_NAMES.get(destination.upper(), destination)
        nat_name = COUNTRY_NAMES.get(nationality.upper(), nationality)
        
        return {
            "destination": dest_name,
            "destination_code": destination.upper(),
            "nationality": nat_name,
            "nationality_code": nationality.upper(),
            "visa_type": requirement.visa_type.value,
            "visa_type_display": self._format_visa_type(requirement.visa_type),
            "max_stay_days": requirement.max_stay_days,
            "requirements": requirement.requirements,
            "processing_time": requirement.processing_time,
            "cost_usd": requirement.cost_usd,
            "notes": requirement.notes,
            "extension_possible": requirement.extension_possible,
            "work_allowed": requirement.work_allowed,
        }
    
    def _format_visa_type(self, visa_type: VisaType) -> str:
        """Format visa type for display."""
        formats = {
            VisaType.VISA_FREE: "✅ Visa Free",
            VisaType.VISA_ON_ARRIVAL: "🛂 Visa on Arrival",
            VisaType.E_VISA: "💻 E-Visa Available",
            VisaType.VISA_REQUIRED: "📋 Visa Required",
            VisaType.NOT_ALLOWED: "❌ Entry Not Permitted",
        }
        return formats.get(visa_type, "Unknown")
    
    def generate_document_checklist(
        self,
        destination: str,
        nationality: str,
        visa_category: str = "tourist"
    ) -> DocumentChecklist:
        """Generate a document checklist for visa application."""
        requirement = get_visa_requirement(destination, nationality)
        
        # Base required documents
        required_docs = [
            {"name": "Valid Passport", "description": "With at least 6 months validity and 2 blank pages", "priority": 1},
            {"name": "Passport Photos", "description": "Recent photos meeting destination country specifications", "priority": 2},
        ]
        
        # Add specific requirements
        for i, req in enumerate(requirement.requirements):
            if req.lower() not in ["valid passport"]:
                required_docs.append({
                    "name": req,
                    "description": f"Required for {COUNTRY_NAMES.get(destination.upper(), destination)} visa",
                    "priority": i + 3
                })
        
        # Add category-specific documents
        if visa_category == "business":
            required_docs.extend([
                {"name": "Business Invitation Letter", "description": "From the company/partner in destination country", "priority": 10},
                {"name": "Company Registration Documents", "description": "Your company's registration/incorporation certificate", "priority": 11},
            ])
        elif visa_category == "work":
            required_docs.extend([
                {"name": "Work Contract", "description": "Signed employment contract from employer", "priority": 10},
                {"name": "Work Permit Approval", "description": "If required by destination country", "priority": 11},
            ])
        
        # Optional documents
        optional_docs = [
            {"name": "Travel History", "description": "Copies of previous visas/stamps", "priority": 1},
            {"name": "Cover Letter", "description": "Explaining purpose and itinerary of visit", "priority": 2},
            {"name": "Detailed Itinerary", "description": "Day-by-day travel plan", "priority": 3},
            {"name": "Hotel Reservations", "description": "Confirmed bookings (use free cancellation)", "priority": 4},
        ]
        
        # Tips based on visa type
        tips = [
            "Apply at least 4-6 weeks before travel date",
            "Ensure all documents are in English or officially translated",
            "Keep copies of all submitted documents",
        ]
        
        if requirement.visa_type == VisaType.VISA_REQUIRED:
            tips.append("Book visa appointment as early as possible - slots fill quickly")
            tips.append("Prepare strong ties to home country (property, job, family)")
        elif requirement.visa_type == VisaType.E_VISA:
            tips.append("Apply online through official government portal only")
            tips.append("Print e-Visa confirmation to show at immigration")
        
        return DocumentChecklist(
            visa_type=requirement.visa_type.value,
            destination=COUNTRY_NAMES.get(destination.upper(), destination),
            required_documents=required_docs,
            optional_documents=optional_docs,
            tips=tips,
            estimated_cost=requirement.cost_usd or 0,
            processing_time=requirement.processing_time
        )
    
    def get_digital_nomad_options(self) -> list:
        """Get all available digital nomad visa options."""
        countries = list_digital_nomad_countries()
        return [
            {
                "country": c["name"],
                "country_code": c["code"],
                "visa_name": c["visa"].name,
                "duration_months": c["visa"].duration_months,
                "cost_usd": c["visa"].cost_usd,
                "income_requirement_usd": c["visa"].income_requirement_usd,
                "requirements": c["visa"].requirements,
                "processing_time": c["visa"].processing_time,
                "tax_info": c["visa"].tax_info,
                "renewable": c["visa"].renewable,
            }
            for c in countries
        ]
    
    def get_digital_nomad_visa(self, country: str) -> Optional[dict]:
        """Get digital nomad visa details for a specific country."""
        visa = get_digital_nomad_visa(country)
        if not visa:
            return None
        
        return {
            "country": COUNTRY_NAMES.get(country.upper(), country),
            "country_code": country.upper(),
            "visa_name": visa.name,
            "duration_months": visa.duration_months,
            "cost_usd": visa.cost_usd,
            "income_requirement_usd": visa.income_requirement_usd,
            "requirements": visa.requirements,
            "processing_time": visa.processing_time,
            "tax_info": visa.tax_info,
            "renewable": visa.renewable,
        }
    
    def find_embassies(
        self,
        country_for: str,
        country_in: str
    ) -> List[dict]:
        """Find embassies/consulates for a country in another country."""
        country_embassies = EMBASSIES.get(country_for.upper(), {})
        embassies = country_embassies.get(country_in.upper(), [])
        
        return [
            {
                "name": e.name,
                "city": e.city,
                "address": e.address,
                "phone": e.phone,
                "email": e.email,
                "website": e.website,
                "hours": e.hours,
                "services": e.services,
                "appointment_required": e.appointment_required,
                "appointment_url": e.appointment_url,
            }
            for e in embassies
        ]


# Global instance
visa_service = VisaService()
