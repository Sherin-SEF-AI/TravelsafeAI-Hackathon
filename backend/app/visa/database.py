"""
VisaVerse AI - Comprehensive Visa Requirements Database
Contains visa policies for major country pairs with detailed requirements.
"""

from dataclasses import dataclass
from typing import Optional, List
from enum import Enum


class VisaType(str, Enum):
    VISA_FREE = "visa_free"
    VISA_ON_ARRIVAL = "visa_on_arrival"
    E_VISA = "e_visa"
    VISA_REQUIRED = "visa_required"
    NOT_ALLOWED = "not_allowed"


class VisaCategory(str, Enum):
    TOURIST = "tourist"
    BUSINESS = "business"
    WORK = "work"
    STUDENT = "student"
    DIGITAL_NOMAD = "digital_nomad"
    TRANSIT = "transit"


@dataclass
class VisaRequirement:
    """Visa requirement for a specific nationality-destination pair."""
    visa_type: VisaType
    max_stay_days: int
    requirements: List[str]
    processing_time: str
    cost_usd: Optional[float]
    notes: Optional[str] = None
    validity_months: Optional[int] = None
    multiple_entry: bool = False
    extension_possible: bool = False
    work_allowed: bool = False


@dataclass
class DigitalNomadVisa:
    """Digital nomad/remote work visa information."""
    available: bool
    name: str
    duration_months: int
    cost_usd: float
    income_requirement_usd: int
    requirements: List[str]
    processing_time: str
    tax_info: str
    renewable: bool


@dataclass
class WorkPermit:
    """Work permit information."""
    available: bool
    types: List[str]
    requirements: List[str]
    processing_time: str
    employer_sponsorship_required: bool
    notes: str


@dataclass
class Embassy:
    """Embassy/Consulate information."""
    country: str
    city: str
    name: str
    address: str
    phone: str
    email: str
    website: str
    hours: str
    services: List[str]
    latitude: float
    longitude: float
    appointment_required: bool
    appointment_url: Optional[str] = None


# Comprehensive visa database
# Format: VISA_POLICIES[destination_country][origin_country]
VISA_POLICIES = {
    # ===== UNITED STATES =====
    "US": {
        "default": VisaRequirement(
            visa_type=VisaType.VISA_REQUIRED,
            max_stay_days=180,
            requirements=["Valid passport (6 months)", "DS-160 form", "Interview appointment", "Photo", "Proof of ties to home country", "Financial documents"],
            processing_time="2-8 weeks",
            cost_usd=185,
            notes="B1/B2 visa required for most nationalities"
        ),
        "UK": VisaRequirement(
            visa_type=VisaType.VISA_FREE,
            max_stay_days=90,
            requirements=["Valid passport", "ESTA authorization ($21)", "Return ticket", "Proof of funds"],
            processing_time="Usually instant (ESTA)",
            cost_usd=21,
            notes="VWP - Visa Waiver Program. Apply for ESTA at least 72 hours before travel."
        ),
        "DE": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=90, requirements=["Valid passport", "ESTA ($21)"], processing_time="Instant", cost_usd=21),
        "FR": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=90, requirements=["Valid passport", "ESTA ($21)"], processing_time="Instant", cost_usd=21),
        "JP": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=90, requirements=["Valid passport", "ESTA ($21)"], processing_time="Instant", cost_usd=21),
        "AU": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=90, requirements=["Valid passport", "ESTA ($21)"], processing_time="Instant", cost_usd=21),
        "CA": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=180, requirements=["Valid passport", "Return ticket"], processing_time="N/A", cost_usd=0, notes="Canadian citizens don't need ESTA"),
        "IN": VisaRequirement(
            visa_type=VisaType.VISA_REQUIRED,
            max_stay_days=180,
            requirements=["Valid passport", "DS-160", "Interview", "Photos", "Financial proof", "Employment letter", "Itinerary"],
            processing_time="3-8 weeks",
            cost_usd=185,
            notes="Wait times vary by consulate. Book interview early."
        ),
        "CN": VisaRequirement(
            visa_type=VisaType.VISA_REQUIRED,
            max_stay_days=180,
            requirements=["Valid passport", "DS-160", "Interview", "Photos", "Financial proof", "Travel history"],
            processing_time="4-12 weeks",
            cost_usd=185,
            notes="Additional scrutiny possible. Book interview well in advance."
        ),
    },
    
    # ===== SCHENGEN AREA =====
    "SCHENGEN": {
        "default": VisaRequirement(
            visa_type=VisaType.VISA_REQUIRED,
            max_stay_days=90,
            requirements=["Valid passport", "Schengen visa application", "Photos", "Travel insurance (€30,000)", "Proof of accommodation", "Flight itinerary", "Bank statements (3 months)", "Employment letter"],
            processing_time="15-45 days",
            cost_usd=90,
            notes="90 days within any 180-day period. Apply at embassy of main destination."
        ),
        "US": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=90, requirements=["Valid passport", "ETIAS (from 2025)"], processing_time="N/A", cost_usd=0),
        "UK": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=90, requirements=["Valid passport"], processing_time="N/A", cost_usd=0, notes="Post-Brexit: 90 days in 180"),
        "CA": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=90, requirements=["Valid passport"], processing_time="N/A", cost_usd=0),
        "AU": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=90, requirements=["Valid passport"], processing_time="N/A", cost_usd=0),
        "JP": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=90, requirements=["Valid passport"], processing_time="N/A", cost_usd=0),
        "IN": VisaRequirement(
            visa_type=VisaType.VISA_REQUIRED,
            max_stay_days=90,
            requirements=["Valid passport", "Application form", "Photos", "Travel insurance", "Hotel bookings", "Flight tickets", "Bank statements", "Employment proof", "Cover letter"],
            processing_time="15-30 days",
            cost_usd=90,
        ),
    },
    
    # ===== UNITED KINGDOM =====
    "UK": {
        "default": VisaRequirement(
            visa_type=VisaType.VISA_REQUIRED,
            max_stay_days=180,
            requirements=["Valid passport", "Online application", "Biometrics appointment", "Photos", "Financial documents", "Accommodation proof", "TB test (some countries)"],
            processing_time="3-8 weeks",
            cost_usd=130,
        ),
        "US": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=180, requirements=["Valid passport", "ETA (from 2025)"], processing_time="N/A", cost_usd=0),
        "EU": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=180, requirements=["Valid passport"], processing_time="N/A", cost_usd=0),
        "CA": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=180, requirements=["Valid passport"], processing_time="N/A", cost_usd=0),
        "AU": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=180, requirements=["Valid passport"], processing_time="N/A", cost_usd=0),
        "IN": VisaRequirement(
            visa_type=VisaType.VISA_REQUIRED,
            max_stay_days=180,
            requirements=["Valid passport", "Online application", "Biometrics", "Financial proof", "Employment letter", "Accommodation booking"],
            processing_time="3-8 weeks",
            cost_usd=130,
        ),
    },
    
    # ===== UNITED ARAB EMIRATES (Dubai) =====
    "AE": {
        "default": VisaRequirement(
            visa_type=VisaType.VISA_ON_ARRIVAL,
            max_stay_days=30,
            requirements=["Valid passport (6 months)", "Hotel booking", "Return ticket"],
            processing_time="On arrival",
            cost_usd=0,
        ),
        "US": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=30, requirements=["Valid passport"], processing_time="N/A", cost_usd=0),
        "UK": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=30, requirements=["Valid passport"], processing_time="N/A", cost_usd=0),
        "IN": VisaRequirement(
            visa_type=VisaType.VISA_ON_ARRIVAL,
            max_stay_days=14,
            requirements=["Valid passport", "Confirmed return ticket", "Hotel booking", "Sufficient funds"],
            processing_time="On arrival",
            cost_usd=0,
            notes="14 days on arrival, extendable"
        ),
    },
    
    # ===== JAPAN =====
    "JP": {
        "default": VisaRequirement(
            visa_type=VisaType.VISA_REQUIRED,
            max_stay_days=90,
            requirements=["Valid passport", "Visa application", "Photo", "Itinerary", "Financial proof", "Guarantor in Japan"],
            processing_time="5-10 days",
            cost_usd=25,
        ),
        "US": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=90, requirements=["Valid passport", "Return ticket"], processing_time="N/A", cost_usd=0),
        "UK": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=90, requirements=["Valid passport"], processing_time="N/A", cost_usd=0),
        "AU": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=90, requirements=["Valid passport"], processing_time="N/A", cost_usd=0),
        "DE": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=90, requirements=["Valid passport"], processing_time="N/A", cost_usd=0),
        "IN": VisaRequirement(
            visa_type=VisaType.VISA_REQUIRED,
            max_stay_days=90,
            requirements=["Valid passport", "Visa application", "Photo", "Itinerary", "Financial proof", "Employment letter"],
            processing_time="5-7 days",
            cost_usd=25,
        ),
    },
    
    # ===== THAILAND =====
    "TH": {
        "default": VisaRequirement(
            visa_type=VisaType.VISA_ON_ARRIVAL,
            max_stay_days=15,
            requirements=["Valid passport (6 months)", "Photo", "Return ticket", "10,000 THB cash"],
            processing_time="On arrival",
            cost_usd=35,
        ),
        "US": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=30, requirements=["Valid passport"], processing_time="N/A", cost_usd=0, extension_possible=True),
        "UK": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=30, requirements=["Valid passport"], processing_time="N/A", cost_usd=0),
        "IN": VisaRequirement(
            visa_type=VisaType.VISA_ON_ARRIVAL,
            max_stay_days=15,
            requirements=["Valid passport", "Photo", "Return ticket within 15 days", "10,000 THB or equivalent"],
            processing_time="On arrival",
            cost_usd=35,
        ),
    },
    
    # ===== INDIA =====
    "IN": {
        "default": VisaRequirement(
            visa_type=VisaType.E_VISA,
            max_stay_days=30,
            requirements=["Valid passport", "Online e-Visa application", "Photo", "Passport scan"],
            processing_time="3-5 days",
            cost_usd=25,
        ),
        "US": VisaRequirement(
            visa_type=VisaType.E_VISA,
            max_stay_days=90,
            requirements=["Valid passport", "e-Visa online", "Photo", "Passport copy"],
            processing_time="3-5 days",
            cost_usd=25,
            notes="e-Tourist visa allows double entry"
        ),
        "UK": VisaRequirement(visa_type=VisaType.E_VISA, max_stay_days=90, requirements=["e-Visa online"], processing_time="3-5 days", cost_usd=25),
    },
    
    # ===== AUSTRALIA =====
    "AU": {
        "default": VisaRequirement(
            visa_type=VisaType.E_VISA,
            max_stay_days=90,
            requirements=["Valid passport", "Online ETA application", "Health declaration"],
            processing_time="1-3 days",
            cost_usd=20,
        ),
        "US": VisaRequirement(visa_type=VisaType.E_VISA, max_stay_days=90, requirements=["ETA online or via app"], processing_time="Minutes-24hrs", cost_usd=20),
        "UK": VisaRequirement(visa_type=VisaType.E_VISA, max_stay_days=90, requirements=["ETA online"], processing_time="Minutes", cost_usd=20),
    },
    
    # ===== CANADA =====
    "CA": {
        "default": VisaRequirement(
            visa_type=VisaType.VISA_REQUIRED,
            max_stay_days=180,
            requirements=["Valid passport", "Online application", "Biometrics", "Photos", "Financial proof", "Purpose of visit"],
            processing_time="2-8 weeks",
            cost_usd=100,
        ),
        "US": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=180, requirements=["Valid passport"], processing_time="N/A", cost_usd=0),
        "UK": VisaRequirement(visa_type=VisaType.E_VISA, max_stay_days=180, requirements=["eTA ($7 CAD)"], processing_time="Minutes", cost_usd=5),
        "AU": VisaRequirement(visa_type=VisaType.E_VISA, max_stay_days=180, requirements=["eTA"], processing_time="Minutes", cost_usd=5),
    },
    
    # ===== SINGAPORE =====
    "SG": {
        "default": VisaRequirement(
            visa_type=VisaType.VISA_REQUIRED,
            max_stay_days=30,
            requirements=["Valid passport", "Visa application", "Photo", "Return ticket", "Financial proof"],
            processing_time="3-5 days",
            cost_usd=30,
        ),
        "US": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=90, requirements=["Valid passport"], processing_time="N/A", cost_usd=0),
        "UK": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=90, requirements=["Valid passport"], processing_time="N/A", cost_usd=0),
        "IN": VisaRequirement(visa_type=VisaType.VISA_REQUIRED, max_stay_days=30, requirements=["E-visa or sticker visa"], processing_time="3-5 days", cost_usd=30),
    },
    
    # ===== BRAZIL =====
    "BR": {
        "default": VisaRequirement(
            visa_type=VisaType.VISA_REQUIRED,
            max_stay_days=90,
            requirements=["Valid passport", "Visa application", "Photo", "Financial proof"],
            processing_time="5-10 days",
            cost_usd=80,
        ),
        "US": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=90, requirements=["Valid passport"], processing_time="N/A", cost_usd=0),
        "UK": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=90, requirements=["Valid passport"], processing_time="N/A", cost_usd=0),
    },
    
    # ===== MEXICO =====
    "MX": {
        "default": VisaRequirement(
            visa_type=VisaType.VISA_FREE,
            max_stay_days=180,
            requirements=["Valid passport", "FMM form (free)", "Return ticket"],
            processing_time="N/A",
            cost_usd=0,
        ),
        "US": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=180, requirements=["Valid passport", "FMM form"], processing_time="N/A", cost_usd=0),
        "UK": VisaRequirement(visa_type=VisaType.VISA_FREE, max_stay_days=180, requirements=["Valid passport"], processing_time="N/A", cost_usd=0),
    },
}


# Digital Nomad Visa Database
DIGITAL_NOMAD_VISAS = {
    "PT": DigitalNomadVisa(
        available=True,
        name="Portugal Digital Nomad Visa (D8)",
        duration_months=12,
        cost_usd=75,
        income_requirement_usd=3500,
        requirements=["Proof of remote work/self-employment", "Income proof (4x min wage)", "Health insurance", "Criminal background check", "Accommodation proof"],
        processing_time="2-3 months",
        tax_info="NHR regime: 20% flat rate for 10 years",
        renewable=True
    ),
    "ES": DigitalNomadVisa(
        available=True,
        name="Spain Digital Nomad Visa",
        duration_months=12,
        cost_usd=80,
        income_requirement_usd=2500,
        requirements=["Remote work contract (3 months+)", "Income 200% of minimum wage", "Health insurance", "Criminal record", "No Spanish employer"],
        processing_time="1-2 months",
        tax_info="15% flat rate for first 4 years (Beckham Law)",
        renewable=True
    ),
    "DE": DigitalNomadVisa(
        available=True,
        name="Germany Freelancer Visa",
        duration_months=36,
        cost_usd=100,
        income_requirement_usd=0,
        requirements=["Business plan", "Portfolio/contracts", "Health insurance", "Sufficient funds", "Professional qualifications"],
        processing_time="2-4 months",
        tax_info="Progressive tax 14-45%",
        renewable=True
    ),
    "AE": DigitalNomadVisa(
        available=True,
        name="UAE Remote Work Visa (Dubai)",
        duration_months=12,
        cost_usd=287,
        income_requirement_usd=5000,
        requirements=["Employment contract or business ownership", "Salary proof $5000+/month", "Health insurance", "Passport copy"],
        processing_time="5 days",
        tax_info="0% income tax",
        renewable=True
    ),
    "TH": DigitalNomadVisa(
        available=True,
        name="Thailand Long-Term Resident (LTR) Visa",
        duration_months=120,
        cost_usd=50000,
        income_requirement_usd=80000,
        requirements=["$80k annual income OR $250k investment", "Health insurance", "No work for Thai companies"],
        processing_time="3-4 weeks",
        tax_info="17% flat rate (vs normal 35%)",
        renewable=True
    ),
    "ID": DigitalNomadVisa(
        available=True,
        name="Indonesia Digital Nomad Visa (B211A)",
        duration_months=12,
        cost_usd=500,
        income_requirement_usd=0,
        requirements=["Valid passport", "Proof of remote work", "Hotel booking", "Return ticket"],
        processing_time="3-5 days",
        tax_info="No local income tax if not working for Indonesian companies",
        renewable=True
    ),
    "HR": DigitalNomadVisa(
        available=True,
        name="Croatia Digital Nomad Permit",
        duration_months=12,
        cost_usd=100,
        income_requirement_usd=2500,
        requirements=["Proof of remote work", "Health insurance", "Income proof", "Accommodation", "Criminal record"],
        processing_time="2-3 weeks",
        tax_info="Not liable for Croatian tax if <183 days",
        renewable=True
    ),
    "EE": DigitalNomadVisa(
        available=True,
        name="Estonia Digital Nomad Visa",
        duration_months=12,
        cost_usd=100,
        income_requirement_usd=4500,
        requirements=["Remote work proof", "€4500/month income", "Health insurance"],
        processing_time="15-30 days",
        tax_info="e-Residency available for online business",
        renewable=False
    ),
    "MX": DigitalNomadVisa(
        available=True,
        name="Mexico Temporary Resident Visa",
        duration_months=48,
        cost_usd=50,
        income_requirement_usd=2600,
        requirements=["$2600/month income for 6 months OR $43k savings", "Passport", "Application form"],
        processing_time="2-4 weeks",
        tax_info="Tax resident if >183 days; progressive rates",
        renewable=True
    ),
    "BR": DigitalNomadVisa(
        available=True,
        name="Brazil Digital Nomad Visa",
        duration_months=12,
        cost_usd=100,
        income_requirement_usd=1500,
        requirements=["$1500/month income", "Health insurance", "No criminal record", "Remote work proof"],
        processing_time="1-2 weeks",
        tax_info="Tax-free if no Brazilian source income",
        renewable=True
    ),
}


# Country code to name mapping
COUNTRY_NAMES = {
    "US": "United States",
    "UK": "United Kingdom", 
    "GB": "United Kingdom",
    "DE": "Germany",
    "FR": "France",
    "ES": "Spain",
    "IT": "Italy",
    "PT": "Portugal",
    "NL": "Netherlands",
    "BE": "Belgium",
    "AT": "Austria",
    "CH": "Switzerland",
    "JP": "Japan",
    "CN": "China",
    "IN": "India",
    "AU": "Australia",
    "NZ": "New Zealand",
    "CA": "Canada",
    "MX": "Mexico",
    "BR": "Brazil",
    "AR": "Argentina",
    "TH": "Thailand",
    "VN": "Vietnam",
    "ID": "Indonesia",
    "MY": "Malaysia",
    "SG": "Singapore",
    "PH": "Philippines",
    "KR": "South Korea",
    "AE": "United Arab Emirates",
    "SA": "Saudi Arabia",
    "EG": "Egypt",
    "ZA": "South Africa",
    "NG": "Nigeria",
    "KE": "Kenya",
    "RU": "Russia",
    "UA": "Ukraine",
    "PL": "Poland",
    "CZ": "Czech Republic",
    "HU": "Hungary",
    "GR": "Greece",
    "TR": "Turkey",
    "IL": "Israel",
    "HR": "Croatia",
    "EE": "Estonia",
    "SCHENGEN": "Schengen Area",
}


def get_visa_requirement(destination: str, nationality: str) -> VisaRequirement:
    """Get visa requirement for a specific destination and nationality."""
    dest_upper = destination.upper()
    nat_upper = nationality.upper()
    
    # Handle Schengen countries
    schengen_countries = {"DE", "FR", "ES", "IT", "PT", "NL", "BE", "AT", "GR", "PL", "CZ", "HU", "HR", "EE"}
    if dest_upper in schengen_countries:
        dest_upper = "SCHENGEN"
    
    # Get destination policies
    dest_policies = VISA_POLICIES.get(dest_upper, {})
    
    # Try specific nationality first, then default
    return dest_policies.get(nat_upper, dest_policies.get("default", VisaRequirement(
        visa_type=VisaType.VISA_REQUIRED,
        max_stay_days=30,
        requirements=["Valid passport", "Visa application", "Contact embassy for details"],
        processing_time="Varies",
        cost_usd=None,
        notes="Please check with the embassy for specific requirements."
    )))


def get_digital_nomad_visa(country: str) -> Optional[DigitalNomadVisa]:
    """Get digital nomad visa info for a country."""
    return DIGITAL_NOMAD_VISAS.get(country.upper())


def list_digital_nomad_countries() -> list:
    """List all countries with digital nomad visas."""
    return [
        {"code": code, "name": COUNTRY_NAMES.get(code, code), "visa": visa}
        for code, visa in DIGITAL_NOMAD_VISAS.items()
    ]
