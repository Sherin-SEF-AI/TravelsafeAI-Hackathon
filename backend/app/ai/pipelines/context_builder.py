"""
RAG Context Builder with Real Country Data.
Enhanced with comprehensive knowledge base.
"""

from dataclasses import dataclass
from typing import Optional
import re


@dataclass
class QueryContext:
    """Context built for a safety/travel query."""
    query: str
    destination: Optional[str] = None
    country_code: Optional[str] = None
    timeframe: Optional[str] = None
    topic: Optional[str] = None
    
    # Retrieved data
    safety_score: Optional[dict] = None
    recent_incidents: Optional[list] = None
    advisories: Optional[list] = None
    cultural_guidance: Optional[dict] = None
    emergency_info: Optional[dict] = None
    health_info: Optional[dict] = None
    weather_info: Optional[dict] = None
    visa_info: Optional[dict] = None
    
    def to_context_string(self) -> str:
        """Format context for LLM prompt."""
        sections = []
        
        if self.destination:
            sections.append(f"## Destination: {self.destination}")
        
        if self.safety_score:
            score = self.safety_score
            risk_level = "Low" if score.get('overall', 0) >= 70 else "Moderate" if score.get('overall', 0) >= 50 else "High"
            sections.append(f"""
## Current Safety Assessment
Overall Safety Score: {score.get('overall', 'N/A')}/100 ({risk_level} Risk)
- Crime Safety: {score.get('crime', 'N/A')}/100
- Political Stability: {score.get('political', 'N/A')}/100
- Health Infrastructure: {score.get('health', 'N/A')}/100
- Environmental Safety: {score.get('environmental', 'N/A')}/100
- Tourist Infrastructure: {score.get('tourism', 'N/A')}/100
""")
        
        if self.advisories:
            sections.append("## Official Travel Advisories")
            for adv in self.advisories[:5]:
                level = adv.get('level', 'Unknown')
                sections.append(f"- [{level}] {adv.get('source', 'Advisory')}: {adv.get('title', '')}")
                if adv.get('details'):
                    sections.append(f"  Details: {adv.get('details')}")
        
        if self.recent_incidents:
            sections.append("## Recent Safety Incidents")
            for inc in self.recent_incidents[:5]:
                sections.append(f"- [{inc.get('severity', 'Info')}] {inc.get('type', 'Incident')}: {inc.get('description', '')} ({inc.get('date', 'recent')})")
                if inc.get('location'):
                    sections.append(f"  Location: {inc.get('location')}")
        
        if self.cultural_guidance:
            cg = self.cultural_guidance
            sections.append("## Cultural Guidance")
            if cg.get("greetings"):
                sections.append(f"- Greetings: {cg['greetings']}")
            if cg.get("dress_code"):
                sections.append(f"- Dress Code: {cg['dress_code']}")
            if cg.get("customs"):
                sections.append(f"- Key Customs: {'; '.join(cg['customs'][:5])}")
            if cg.get("taboos"):
                sections.append(f"- Avoid: {'; '.join(cg['taboos'][:5])}")
            if cg.get("tipping"):
                sections.append(f"- Tipping: {cg['tipping']}")
            if cg.get("lgbtq_safety"):
                sections.append(f"- LGBTQ+ Safety: {cg['lgbtq_safety']}")
        
        if self.emergency_info:
            sections.append(f"""
## Emergency Information
General Emergency: {self.emergency_info.get('general', 'N/A')}
Police: {self.emergency_info.get('police', 'N/A')}
Ambulance: {self.emergency_info.get('ambulance', 'N/A')}
Fire: {self.emergency_info.get('fire', 'N/A')}
Tourist Police: {self.emergency_info.get('tourist_police', 'N/A')}
Embassy Hotline: {self.emergency_info.get('us_embassy', 'Contact local US Embassy')}
""")
        
        if self.health_info:
            hi = self.health_info
            sections.append("## Health Information")
            if hi.get("vaccinations"):
                sections.append(f"- Required Vaccinations: {', '.join(hi['vaccinations'])}")
            if hi.get("health_risks"):
                sections.append(f"- Health Risks: {', '.join(hi['health_risks'])}")
            if hi.get("tap_water"):
                sections.append(f"- Tap Water: {hi['tap_water']}")
            if hi.get("hospitals"):
                sections.append(f"- International Hospitals: {hi['hospitals']}")
        
        if self.visa_info:
            vi = self.visa_info
            sections.append("## Visa Information")
            if vi.get("required"):
                sections.append(f"- Visa Required: {vi['required']}")
            if vi.get("duration"):
                sections.append(f"- Tourist Duration: {vi['duration']}")
            if vi.get("notes"):
                sections.append(f"- Notes: {vi['notes']}")
        
        return "\n".join(sections) if sections else "No specific context available."


# Comprehensive country data
COUNTRY_DATA = {
    "france": {
        "name": "France",
        "capital": "Paris",
        "code": "FR",
        "safety_score": {"overall": 75, "crime": 70, "political": 80, "health": 85, "environmental": 72, "tourism": 90},
        "emergency": {"general": "112", "police": "17", "ambulance": "15", "fire": "18", "tourist_police": "N/A"},
        "advisories": [
            {"source": "US State Dept", "level": "Level 2", "title": "Exercise Increased Caution", "details": "Due to terrorism and civil unrest"},
            {"source": "UK FCDO", "level": "Standard", "title": "Most visits are trouble-free", "details": "Be aware of pickpockets in tourist areas"}
        ],
        "incidents": [
            {"type": "Pickpocketing", "description": "Common around Eiffel Tower and Metro", "severity": "Low", "date": "Ongoing", "location": "Paris tourist areas"},
            {"type": "Protest Activity", "description": "Occasional demonstrations in city centers", "severity": "Moderate", "date": "Weekly", "location": "Major cities"}
        ],
        "cultural": {
            "greetings": "Handshake or 'la bise' (cheek kisses) for friends; say 'Bonjour' before any interaction",
            "dress_code": "Smart casual; no shorts in upscale restaurants; cover shoulders in churches",
            "customs": ["Greet shopkeepers when entering/leaving stores", "Keep voice low in public", "Lunch is 12-2pm, dinner after 7:30pm", "Tipping included in service (optional small tip appreciated)"],
            "taboos": ["Don't speak loudly in public", "Avoid discussing money/salaries", "Don't cut in line", "Never skip proper greetings"],
            "tipping": "Service included (15%); round up or leave 5-10% for exceptional service",
            "lgbtq_safety": "Very LGBTQ+ friendly, especially in Paris and major cities. Same-sex marriage legal since 2013."
        },
        "health": {
            "vaccinations": ["Routine vaccines recommended", "Hepatitis A/B for some travelers"],
            "health_risks": ["Tick-borne encephalitis in rural areas", "Standard European health precautions"],
            "tap_water": "Safe to drink throughout the country",
            "hospitals": "Excellent healthcare system; American Hospital of Paris for English speakers"
        },
        "visa": {"required": "No for US/EU citizens (90 days)", "duration": "90 days within 180 days (Schengen)", "notes": "Passport valid 3 months beyond stay"}
    },
    "japan": {
        "name": "Japan",
        "capital": "Tokyo",
        "code": "JP",
        "safety_score": {"overall": 92, "crime": 95, "political": 90, "health": 95, "environmental": 75, "tourism": 95},
        "emergency": {"general": "110 (Police) / 119 (Fire/Ambulance)", "police": "110", "ambulance": "119", "fire": "119", "tourist_police": "03-3501-0110"},
        "advisories": [
            {"source": "US State Dept", "level": "Level 1", "title": "Exercise Normal Precautions", "details": "One of the safest countries to visit"},
            {"source": "UK FCDO", "level": "Standard", "title": "No specific warnings", "details": "Low crime rate, excellent infrastructure"}
        ],
        "incidents": [
            {"type": "Natural Disasters", "description": "Earthquakes and typhoons occur", "severity": "Variable", "date": "Seasonal", "location": "Nationwide"},
            {"type": "Minor Crime", "description": "Bicycle theft occasionally reported", "severity": "Low", "date": "Ongoing", "location": "Urban areas"}
        ],
        "cultural": {
            "greetings": "Bow (the deeper the more respectful); handshakes accepted for foreigners",
            "dress_code": "Conservative and neat; remove shoes when entering homes/some restaurants",
            "customs": ["Remove shoes before entering homes/temples", "Don't tip (considered rude)", "Be quiet on trains", "Queue orderly", "Two hands when giving/receiving items"],
            "taboos": ["Don't eat while walking", "No talking on phones on trains", "Don't blow your nose in public", "Never stick chopsticks upright in rice", "Don't point with fingers"],
            "tipping": "Never tip - it can be considered insulting. Service charges included.",
            "lgbtq_safety": "Generally safe but PDA uncommon. No legal same-sex marriage but some partnership recognition in cities."
        },
        "health": {
            "vaccinations": ["Routine vaccines", "Japanese Encephalitis for rural travelers"],
            "health_risks": ["Earthquakes - know emergency procedures", "High pollen in spring"],
            "tap_water": "Excellent quality, safe to drink everywhere",
            "hospitals": "World-class healthcare; St. Luke's International Hospital in Tokyo for English speakers"
        },
        "visa": {"required": "No for US/EU citizens (90 days)", "duration": "90 days visa-free", "notes": "Return ticket required; funds may be verified"}
    },
    "thailand": {
        "name": "Thailand",
        "capital": "Bangkok",
        "code": "TH",
        "safety_score": {"overall": 68, "crime": 65, "political": 60, "health": 70, "environmental": 65, "tourism": 85},
        "emergency": {"general": "191 (Police) / 1669 (Medical)", "police": "191", "ambulance": "1669", "fire": "199", "tourist_police": "1155"},
        "advisories": [
            {"source": "US State Dept", "level": "Level 1", "title": "Exercise Normal Precautions", "details": "Be aware of scams targeting tourists"},
            {"source": "UK FCDO", "level": "Caution", "title": "Some risks in border areas", "details": "Avoid Cambodia/Myanmar border regions"}
        ],
        "incidents": [
            {"type": "Scams", "description": "Tuk-tuk and gem scams common in tourist areas", "severity": "Moderate", "date": "Ongoing", "location": "Bangkok, Phuket, Pattaya"},
            {"type": "Road Safety", "description": "High rate of motorcycle accidents", "severity": "High", "date": "Ongoing", "location": "Nationwide"},
            {"type": "Petty Crime", "description": "Bag snatching on motorbikes", "severity": "Moderate", "date": "Ongoing", "location": "Tourist areas"}
        ],
        "cultural": {
            "greetings": "Wai (palms together, bow head); return the wai when offered",
            "dress_code": "Cover shoulders and knees at temples; remove shoes before entering temples/homes",
            "customs": ["Don't touch anyone's head (sacred)", "Feet are considered low - don't point with them", "Stand for royal anthem", "Respect monks (women shouldn't touch)", "Show respect to images of the King"],
            "taboos": ["NEVER disrespect the monarchy (serious crime)", "Don't point feet at Buddha images", "Don't touch monks if you're female", "Avoid public displays of anger"],
            "tipping": "Not expected but appreciated (20-50 baht for small services, 10% at upscale restaurants)",
            "lgbtq_safety": "Generally tolerant but conservative. Bangkok has vibrant LGBTQ+ scene. No same-sex marriage."
        },
        "health": {
            "vaccinations": ["Hepatitis A & B", "Typhoid", "Japanese Encephalitis for rural areas", "Rabies if contact with animals likely"],
            "health_risks": ["Dengue fever (use mosquito repellent)", "Traveler's diarrhea", "Rabies from street dogs"],
            "tap_water": "NOT safe to drink - use bottled water",
            "hospitals": "Bumrungrad International Hospital in Bangkok - world-class and affordable"
        },
        "visa": {"required": "No for US/EU citizens (30-45 days)", "duration": "30 days (by air), 15 days (by land)", "notes": "Extensions possible at immigration offices"}
    },
    "dubai": {
        "name": "United Arab Emirates (Dubai)",
        "capital": "Abu Dhabi",
        "code": "AE",
        "safety_score": {"overall": 88, "crime": 95, "political": 85, "health": 90, "environmental": 75, "tourism": 92},
        "emergency": {"general": "999", "police": "999", "ambulance": "998", "fire": "997", "tourist_police": "800 4438 (800 HELP)"},
        "advisories": [
            {"source": "US State Dept", "level": "Level 2", "title": "Exercise Increased Caution", "details": "Due to regional tensions"},
            {"source": "UK FCDO", "level": "Standard", "title": "Generally safe for tourists", "details": "Respect local laws and customs"}
        ],
        "incidents": [
            {"type": "Regional Tensions", "description": "Occasional drone/missile threats from region", "severity": "Low for tourists", "date": "Occasional", "location": "Rare"},
            {"type": "Traffic", "description": "Aggressive driving common", "severity": "Moderate", "date": "Ongoing", "location": "Roads"}
        ],
        "cultural": {
            "greetings": "Handshake for same gender; wait for woman to extend hand first; 'Salaam Alaikum' is respectful",
            "dress_code": "Modest clothing (cover shoulders/knees); swimwear only at pools/beaches; abaya not required but dress conservatively",
            "customs": ["Friday is the holy day", "Ramadan: no eating/drinking in public during day", "Use right hand for eating/greeting", "Accept coffee when offered"],
            "taboos": ["Public displays of affection", "Alcohol only in licensed venues", "Photography of government buildings", "Cohabitation of unmarried couples", "Drug use (zero tolerance)"],
            "tipping": "10-15% at restaurants; 5-10 AED for parking/bellboys",
            "lgbtq_safety": "LGBTQ+ activity is ILLEGAL. Same-sex relationships can result in imprisonment. Exercise extreme discretion."
        },
        "health": {
            "vaccinations": ["Routine vaccines", "Hepatitis A/B recommended"],
            "health_risks": ["Extreme heat (40°C+ in summer)", "Sun exposure"],
            "tap_water": "Desalinated - safe but may taste odd; bottled water common",
            "hospitals": "Excellent private healthcare - Dubai Healthcare City has many international hospitals"
        },
        "visa": {"required": "No for US/UK (30-90 days)", "duration": "30 days (US) / 90 days (UK)", "notes": "Extension possible; no Israeli stamps in passport"}
    },
    "paris": {
        "name": "Paris, France",
        "capital": "Paris (City)",
        "code": "FR",
        "safety_score": {"overall": 72, "crime": 65, "political": 75, "health": 85, "environmental": 70, "tourism": 95},
        "emergency": {"general": "112", "police": "17", "ambulance": "15", "fire": "18", "tourist_police": "N/A"},
        "advisories": [
            {"source": "US State Dept", "level": "Level 2", "title": "Exercise Increased Caution", "details": "Due to terrorism and civil unrest"},
            {"source": "Local", "level": "Standard", "title": "Tourist precautions", "details": "High pickpocket risk in tourist areas and metro"}
        ],
        "incidents": [
            {"type": "Pickpocketing", "description": "Very common at Eiffel Tower, Louvre, Champs-Élysées, and Metro Line 1", "severity": "Moderate", "date": "Daily", "location": "Major tourist sites"},
            {"type": "Scams", "description": "Petition signers, bracelet tricksters at Sacré-Cœur", "severity": "Low", "date": "Ongoing", "location": "Montmartre, major attractions"},
            {"type": "Protests", "description": "Yellow vest and other demonstrations", "severity": "Moderate", "date": "Occasional", "location": "Central Paris, Champs-Élysées"}
        ],
        "cultural": {
            "greetings": "Bonjour is essential - always greet before any transaction",
            "dress_code": "Parisians dress stylishly; avoid obvious tourist clothing; cover shoulders in churches",
            "customs": ["Greet with 'Bonjour/Bonsoir'", "Speak softly in public", "Lunch 12-2pm (many places close)", "Table manners: hands on table, not lap"],
            "taboos": ["Don't be loud in cafes", "Don't rush meals", "Avoid discussing money", "Don't skip formalities"],
            "tipping": "Service compris (included) but round up or add 2-5€ for great service",
            "lgbtq_safety": "Very LGBTQ+ friendly. Le Marais is the famous gay district. Paris Pride in June."
        },
        "health": {
            "vaccinations": ["Routine vaccines"],
            "health_risks": ["Air pollution occasionally high", "Crowds at tourist sites"],
            "tap_water": "Excellent quality, safe to drink",
            "hospitals": "American Hospital of Paris (English-speaking)"
        },
        "visa": {"required": "No for US/EU citizens", "duration": "90 days Schengen", "notes": "Part of Schengen zone"}
    },
    "tokyo": {
        "name": "Tokyo, Japan",
        "capital": "Tokyo (City)",
        "code": "JP",
        "safety_score": {"overall": 93, "crime": 97, "political": 90, "health": 95, "environmental": 80, "tourism": 95},
        "emergency": {"general": "110/119", "police": "110", "ambulance": "119", "fire": "119", "tourist_police": "03-3503-8484"},
        "advisories": [
            {"source": "US State Dept", "level": "Level 1", "title": "Exercise Normal Precautions", "details": "One of the world's safest major cities"},
        ],
        "incidents": [
            {"type": "Earthquakes", "description": "Small tremors common; buildings earthquake-proof", "severity": "Preparedness needed", "date": "Frequent minor", "location": "Citywide"},
            {"type": "Crowding", "description": "Rush hour trains extremely crowded", "severity": "Inconvenience", "date": "Daily", "location": "Train stations"}
        ],
        "cultural": {
            "greetings": "Bow with the phrase 'Yoroshiku onegaishimasu' for formal introductions",
            "dress_code": "Business areas: formal; General: neat and clean; Remove shoes as indicated",
            "customs": ["Be quiet on trains", "Stand on correct side of escalator", "Don't eat while walking", "Cash still widely used"],
            "taboos": ["No phone calls on trains", "No tipping anywhere", "Don't be late", "Don't stick chopsticks in rice"],
            "tipping": "Never tip - may cause confusion or offense",
            "lgbtq_safety": "Safe but conservative. Shinjuku 2-chome is the LGBTQ+ district. Discreet PDA recommended."
        },
        "health": {
            "vaccinations": ["Routine vaccines"],
            "health_risks": ["Allergies - high pollen in spring"],
            "tap_water": "Among the world's best - completely safe",
            "hospitals": "St. Luke's International Hospital; many clinics in Roppongi for foreigners"
        },
        "visa": {"required": "No for most nationalities", "duration": "90 days", "notes": "Residency card required if staying longer"}
    },
    "mexico": {
        "name": "Mexico",
        "capital": "Mexico City",
        "code": "MX",
        "safety_score": {"overall": 58, "crime": 45, "political": 65, "health": 70, "environmental": 60, "tourism": 75},
        "emergency": {"general": "911", "police": "911", "ambulance": "911", "fire": "911", "tourist_police": "078 or 55-5250-8221"},
        "advisories": [
            {"source": "US State Dept", "level": "Level 2-4", "title": "Exercise Increased Caution to Do Not Travel", "details": "Varies by state - some areas extremely dangerous"},
            {"source": "UK FCDO", "level": "Caution", "title": "High crime levels", "details": "Avoid certain states; cartel violence in some areas"}
        ],
        "incidents": [
            {"type": "Cartel Violence", "description": "Drug-related violence in certain states", "severity": "High", "date": "Ongoing", "location": "Border areas, Sinaloa, Guerrero, Tamaulipas, Michoacán"},
            {"type": "Express Kidnapping", "description": "Victims taken to ATMs to withdraw money", "severity": "Moderate", "date": "Ongoing", "location": "Urban areas at night"},
        ],
        "cultural": {
            "greetings": "Handshake; women may receive cheek kiss; 'Buenos días/Buenas tardes'",
            "dress_code": "Generally casual; cover up at churches; beach wear at beaches only",
            "customs": ["Family is very important", "Punctuality is flexible ('Mexican time')", "Haggling expected at markets"],
            "taboos": ["Don't discuss the Mexican-American War", "Avoid politics/religion discussions"],
            "tipping": "10-20% at restaurants; tip bag handlers, gas station attendants",
            "lgbtq_safety": "Legal and increasingly accepted, especially in Mexico City."
        },
        "health": {
            "vaccinations": ["Hepatitis A", "Typhoid", "Routine vaccines"],
            "health_risks": ["Traveler's diarrhea common", "Zika in some areas", "Altitude sickness in Mexico City"],
            "tap_water": "NOT safe - always drink bottled water",
            "hospitals": "Hospital ABC in Mexico City"
        },
        "visa": {"required": "No for US/EU (180 days)", "duration": "180 days", "notes": "Fill out immigration form (FMM)"}
    },
    "italy": {
        "name": "Italy",
        "capital": "Rome",
        "code": "IT",
        "safety_score": {"overall": 78, "crime": 72, "political": 80, "health": 88, "environmental": 75, "tourism": 95},
        "emergency": {"general": "112", "police": "113", "ambulance": "118", "fire": "115", "tourist_police": "N/A"},
        "advisories": [
            {"source": "US State Dept", "level": "Level 2", "title": "Exercise Increased Caution", "details": "Due to terrorism"},
            {"source": "UK FCDO", "level": "Standard", "title": "Most visits are trouble-free", "details": "Be aware of petty crime"}
        ],
        "incidents": [
            {"type": "Pickpocketing", "description": "Common at tourist sites and public transport", "severity": "Moderate", "date": "Ongoing", "location": "Rome, Florence, Naples, Venice"},
            {"type": "Scams", "description": "Overcharging at restaurants, fake designer goods", "severity": "Low", "date": "Ongoing", "location": "Tourist areas"}
        ],
        "cultural": {
            "greetings": "Handshake or cheek kisses (2) for friends; 'Buongiorno/Buonasera'",
            "dress_code": "Stylish casual; cover shoulders/knees in churches",
            "customs": ["Coffee at the bar is cheaper", "Dinner starts late (8-9pm)", "Sunday is family day", "Gestures are important"],
            "taboos": ["Don't order cappuccino after 11am", "Don't put cheese on seafood pasta", "Don't rush meals"],
            "tipping": "Not expected (coperto charge); round up for great service",
            "lgbtq_safety": "Legal and generally accepted. Milan and Rome have vibrant scenes."
        },
        "health": {
            "vaccinations": ["Routine vaccines"],
            "health_risks": ["Standard European precautions", "Sun exposure in summer"],
            "tap_water": "Safe to drink",
            "hospitals": "Excellent healthcare; Rome American Hospital for English speakers"
        },
        "visa": {"required": "No for US/EU", "duration": "90 days Schengen", "notes": "Part of Schengen zone"}
    },
    "united kingdom": {
        "name": "United Kingdom",
        "capital": "London",
        "code": "GB",
        "safety_score": {"overall": 82, "crime": 78, "political": 85, "health": 90, "environmental": 80, "tourism": 92},
        "emergency": {"general": "999", "police": "999", "ambulance": "999", "fire": "999", "tourist_police": "N/A"},
        "advisories": [
            {"source": "US State Dept", "level": "Level 2", "title": "Exercise Increased Caution", "details": "Due to terrorism"},
        ],
        "incidents": [
            {"type": "Pickpocketing", "description": "Common in central London tourist areas", "severity": "Moderate", "date": "Ongoing", "location": "Westminster, Oxford Street, transport hubs"},
            {"type": "Knife Crime", "description": "Increasing in some urban areas", "severity": "Moderate", "date": "Ongoing", "location": "Certain London boroughs"}
        ],
        "cultural": {
            "greetings": "Handshake; 'Hello' or 'How do you do' for formal",
            "dress_code": "Smart casual; more formal for business; layers for weather",
            "customs": ["Queue properly", "Say please and thank you", "Don't jump queues", "Respect personal space"],
            "taboos": ["Don't talk about money", "Avoid asking personal questions", "Don't be too loud"],
            "tipping": "10-15% at restaurants if service not included; optional for taxis",
            "lgbtq_safety": "Very LGBTQ+ friendly. Same-sex marriage legal. Vibrant scenes in major cities."
        },
        "health": {
            "vaccinations": ["Routine vaccines"],
            "health_risks": ["Standard precautions"],
            "tap_water": "Excellent quality, safe to drink",
            "hospitals": "NHS provides emergency care; private hospitals available"
        },
        "visa": {"required": "No for US (6 months)", "duration": "6 months visa-free", "notes": "ETA may be required"}
    },
    "germany": {
        "name": "Germany",
        "capital": "Berlin",
        "code": "DE",
        "safety_score": {"overall": 85, "crime": 82, "political": 88, "health": 92, "environmental": 85, "tourism": 88},
        "emergency": {"general": "112", "police": "110", "ambulance": "112", "fire": "112", "tourist_police": "N/A"},
        "advisories": [
            {"source": "US State Dept", "level": "Level 2", "title": "Exercise Increased Caution", "details": "Due to terrorism"},
        ],
        "incidents": [
            {"type": "Petty Crime", "description": "Pickpocketing at tourist sites and transport", "severity": "Low", "date": "Ongoing", "location": "Major cities, train stations"},
        ],
        "cultural": {
            "greetings": "Firm handshake; 'Guten Tag' for formal; use titles (Herr/Frau)",
            "dress_code": "Conservative and practical; casual in most settings",
            "customs": ["Punctuality is very important", "Quiet on Sundays (Ruhetag)", "Recycling is taken seriously"],
            "taboos": ["Don't be late", "Avoid Nazi references or jokes", "Don't jaywalk"],
            "tipping": "5-10% at restaurants, round up taxis",
            "lgbtq_safety": "Very LGBTQ+ friendly. Berlin is a major LGBTQ+ destination."
        },
        "health": {
            "vaccinations": ["Routine vaccines", "Tick-borne encephalitis for rural areas"],
            "health_risks": ["Standard European precautions"],
            "tap_water": "Excellent quality, safe to drink",
            "hospitals": "Excellent healthcare system"
        },
        "visa": {"required": "No for US/EU", "duration": "90 days Schengen", "notes": "Part of Schengen zone"}
    },
    "india": {
        "name": "India",
        "capital": "New Delhi",
        "code": "IN",
        "safety_score": {"overall": 55, "crime": 50, "political": 60, "health": 55, "environmental": 45, "tourism": 70},
        "emergency": {"general": "112", "police": "100", "ambulance": "102", "fire": "101", "tourist_police": "1800-11-1363"},
        "advisories": [
            {"source": "US State Dept", "level": "Level 2", "title": "Exercise Increased Caution", "details": "Due to crime, terrorism, and civil unrest"},
            {"source": "UK FCDO", "level": "Caution", "title": "Check regional advisories", "details": "Some border areas restricted"}
        ],
        "incidents": [
            {"type": "Scams", "description": "Tourist scams common (fake guides, gem scams)", "severity": "Moderate", "date": "Ongoing", "location": "Tourist areas, train stations"},
            {"type": "Sexual Harassment", "description": "Women travelers should exercise caution", "severity": "Moderate", "date": "Ongoing", "location": "Crowded areas"},
            {"type": "Petty Crime", "description": "Pickpocketing in crowded areas", "severity": "Moderate", "date": "Ongoing", "location": "Markets, transport hubs"}
        ],
        "cultural": {
            "greetings": "Namaste with palms together; handshake common in business",
            "dress_code": "Modest dress recommended; cover shoulders/knees at temples",
            "customs": ["Remove shoes before entering homes/temples", "Use right hand for eating/giving", "Respect cows (sacred)", "Head wobble means yes"],
            "taboos": ["Don't touch with feet", "Avoid public displays of affection", "Don't point with finger"],
            "tipping": "10% at restaurants; small tips for services",
            "lgbtq_safety": "Decriminalized in 2018 but society still conservative. Discretion advised."
        },
        "health": {
            "vaccinations": ["Hepatitis A & B", "Typhoid", "Malaria prophylaxis for some areas", "Rabies recommended"],
            "health_risks": ["Delhi belly common", "Dengue and malaria in some areas", "Air pollution in cities"],
            "tap_water": "NOT safe - drink bottled water only",
            "hospitals": "Good private hospitals in major cities; Max Healthcare, Apollo"
        },
        "visa": {"required": "Yes - e-Visa available", "duration": "30-90 days on e-Visa", "notes": "Apply online before travel"}
    },
    "brazil": {
        "name": "Brazil",
        "capital": "Brasília",
        "code": "BR",
        "safety_score": {"overall": 52, "crime": 40, "political": 60, "health": 65, "environmental": 55, "tourism": 75},
        "emergency": {"general": "190 (Police)", "police": "190", "ambulance": "192", "fire": "193", "tourist_police": "Varies by city"},
        "advisories": [
            {"source": "US State Dept", "level": "Level 2", "title": "Exercise Increased Caution", "details": "Due to crime"},
            {"source": "UK FCDO", "level": "Caution", "title": "Be vigilant", "details": "High crime in urban areas"}
        ],
        "incidents": [
            {"type": "Armed Robbery", "description": "Street crime common, especially at night", "severity": "High", "date": "Ongoing", "location": "Major cities, beaches"},
            {"type": "Favela Violence", "description": "Avoid favelas unless with trusted guide", "severity": "High", "date": "Ongoing", "location": "Rio, São Paulo"},
            {"type": "Express Kidnapping", "description": "Victims taken to ATMs", "severity": "Moderate", "date": "Ongoing", "location": "Urban areas"}
        ],
        "cultural": {
            "greetings": "Cheek kisses (2-3 depending on region); warm handshakes",
            "dress_code": "Casual; beach cities very relaxed; smart casual for business",
            "customs": ["Personal space is smaller", "Brazilians are very friendly", "Soccer is religion", "Late dinners (9pm+)"],
            "taboos": ["Don't make OK sign (offensive)", "Avoid discussing Argentina rivalry", "Don't be uptight"],
            "tipping": "10% usually included; small tips appreciated",
            "lgbtq_safety": "Legal but violence exists. São Paulo has large Pride. Exercise caution in rural areas."
        },
        "health": {
            "vaccinations": ["Yellow Fever required for Amazon", "Hepatitis A & B", "Typhoid"],
            "health_risks": ["Dengue", "Zika", "Yellow Fever in Amazon region"],
            "tap_water": "NOT safe in most areas",
            "hospitals": "Good private hospitals; Hospital Sírio-Libanês in São Paulo"
        },
        "visa": {"required": "No for US (90 days)", "duration": "90 days", "notes": "Can extend once"}
    },
    "egypt": {
        "name": "Egypt",
        "capital": "Cairo",
        "code": "EG",
        "safety_score": {"overall": 58, "crime": 60, "political": 50, "health": 60, "environmental": 55, "tourism": 80},
        "emergency": {"general": "122", "police": "122", "ambulance": "123", "fire": "180", "tourist_police": "126"},
        "advisories": [
            {"source": "US State Dept", "level": "Level 3", "title": "Reconsider Travel", "details": "Due to terrorism; Level 4 for Sinai"},
            {"source": "UK FCDO", "level": "Caution", "title": "Some areas restricted", "details": "Avoid Sinai except resorts"}
        ],
        "incidents": [
            {"type": "Terrorism", "description": "Attacks have occurred", "severity": "High", "date": "Occasional", "location": "Sinai, some tourist sites"},
            {"type": "Harassment", "description": "Persistent vendors and tour guides", "severity": "Low", "date": "Ongoing", "location": "Tourist sites"},
            {"type": "Scams", "description": "Overcharging, fake antiquities", "severity": "Moderate", "date": "Ongoing", "location": "Cairo, Luxor, Aswan"}
        ],
        "cultural": {
            "greetings": "'As-salamu alaykum'; handshake, may touch heart after",
            "dress_code": "Modest dress essential; cover shoulders/knees; women may want headscarf for mosques",
            "customs": ["Friday is holy day", "Ramadan: no eating in public during day", "Haggling expected", "Use right hand"],
            "taboos": ["No alcohol in public (except tourist areas)", "Don't photograph military", "Respect mosques"],
            "tipping": "Baksheesh expected everywhere (10-50 EGP)",
            "lgbtq_safety": "Effectively ILLEGAL. Arrests occur. Exercise extreme discretion."
        },
        "health": {
            "vaccinations": ["Hepatitis A & B", "Typhoid", "Polio booster"],
            "health_risks": ["Traveler's diarrhea", "Heat exhaustion", "Bilharzia in Nile water"],
            "tap_water": "NOT safe - bottled water only",
            "hospitals": "As-Salam International Hospital in Cairo"
        },
        "visa": {"required": "Yes - e-Visa or on arrival", "duration": "30 days", "notes": "e-Visa recommended before travel"}
    },
    "australia": {
        "name": "Australia",
        "capital": "Canberra",
        "code": "AU",
        "safety_score": {"overall": 88, "crime": 85, "political": 92, "health": 95, "environmental": 75, "tourism": 92},
        "emergency": {"general": "000", "police": "000", "ambulance": "000", "fire": "000", "tourist_police": "N/A"},
        "advisories": [
            {"source": "US State Dept", "level": "Level 1", "title": "Exercise Normal Precautions", "details": "One of the safest destinations"},
        ],
        "incidents": [
            {"type": "Wildlife", "description": "Dangerous animals (snakes, spiders, jellyfish, crocodiles)", "severity": "Variable", "date": "Year-round", "location": "Various habitats"},
            {"type": "Environmental", "description": "Bushfires, floods, extreme heat", "severity": "Seasonal", "date": "Summer", "location": "Various regions"}
        ],
        "cultural": {
            "greetings": "'G'day mate'; firm handshake",
            "dress_code": "Very casual; sun protection essential",
            "customs": ["Laid-back attitude", "Shout rounds at the pub", "Aussie slang is common", "Mate = friend"],
            "taboos": ["Don't criticize the outback", "Don't compare to British", "Don't skip sun protection"],
            "tipping": "Not expected but appreciated for exceptional service",
            "lgbtq_safety": "Very LGBTQ+ friendly. Same-sex marriage legal since 2017. Sydney Mardi Gras famous."
        },
        "health": {
            "vaccinations": ["Routine vaccines"],
            "health_risks": ["Sun exposure (high UV)", "Dangerous wildlife", "Rip currents at beaches"],
            "tap_water": "Excellent quality, safe everywhere",
            "hospitals": "World-class healthcare system"
        },
        "visa": {"required": "Yes - ETA required", "duration": "3 months per visit", "notes": "Apply for ETA online before travel"}
    },
}

# City to country mapping
CITY_TO_COUNTRY = {
    "paris": "paris",
    "tokyo": "tokyo",
    "bangkok": "thailand",
    "dubai": "dubai",
    "rome": "italy",
    "london": "united kingdom",
    "berlin": "germany",
    "sydney": "australia",
    "melbourne": "australia",
    "new york": "united states",
    "cancun": "mexico",
    "mexico city": "mexico",
    "cairo": "egypt",
    "mumbai": "india",
    "delhi": "india",
    "new delhi": "india",
    "rio de janeiro": "brazil",
    "sao paulo": "brazil",
    "florence": "italy",
    "venice": "italy",
    "milan": "italy",
    "manchester": "united kingdom",
    "edinburgh": "united kingdom",
    "munich": "germany",
    "frankfurt": "germany",
    "osaka": "japan",
    "kyoto": "japan",
    "phuket": "thailand",
    "chiang mai": "thailand",
}


class ContextBuilder:
    """Builds context for RAG queries with real data."""
    
    def __init__(self, safety_service=None, cultural_service=None, advisory_service=None):
        self.safety_service = safety_service
        self.cultural_service = cultural_service
        self.advisory_service = advisory_service
    
    async def build_context(self, query: str, user_context: Optional[dict] = None) -> QueryContext:
        """Build context for a user query."""
        # Parse query to extract entities
        destination = self._extract_destination(query)
        timeframe = self._extract_timeframe(query)
        topic = self._classify_topic(query)
        
        # Override with user context if provided
        if user_context:
            destination = user_context.get("destination", destination)
        
        context = QueryContext(
            query=query,
            destination=destination,
            timeframe=timeframe,
            topic=topic,
        )
        
        # Retrieve relevant data based on topic
        if destination:
            await self._enrich_with_destination_data(context, destination)
        
        if topic in ("safety", "travel", "general"):
            await self._enrich_with_safety_data(context)
        
        if topic == "cultural":
            await self._enrich_with_cultural_data(context)
        
        return context
    
    def _extract_destination(self, query: str) -> Optional[str]:
        """Extract destination from query."""
        query_lower = query.lower()
        
        # Check for known destinations first
        for dest in COUNTRY_DATA.keys():
            if dest in query_lower:
                return COUNTRY_DATA[dest]["name"]
        
        for city, country in CITY_TO_COUNTRY.items():
            if city in query_lower:
                if city in COUNTRY_DATA:
                    return COUNTRY_DATA[city]["name"]
                return COUNTRY_DATA.get(country, {}).get("name", city.title())
        
        # Common patterns
        patterns = [
            r"(?:travel(?:ing)?|go(?:ing)?|visit(?:ing)?|trip) to ([A-Za-z\s]+?)(?:\?|\.|$|,|\s+safe)",
            r"([A-Za-z\s]+?) (?:safe|dangerous|risky)",
            r"in ([A-Za-z\s]+?)\??$",
            r"about ([A-Za-z\s]+?) safety",
            r"^is ([A-Za-z\s]+?) safe",
        ]
        
        for pattern in patterns:
            match = re.search(pattern, query, re.IGNORECASE)
            if match:
                destination = match.group(1).strip()
                # Capitalize properly
                return destination.title()
        
        return None
    
    def _extract_timeframe(self, query: str) -> Optional[str]:
        """Extract timeframe from query."""
        query_lower = query.lower()
        
        if "right now" in query_lower or "currently" in query_lower or "today" in query_lower:
            return "now"
        if "next month" in query_lower:
            return "next_month"
        if "next week" in query_lower:
            return "next_week"
        
        months = ["january", "february", "march", "april", "may", "june", 
                  "july", "august", "september", "october", "november", "december"]
        for month in months:
            if month in query_lower:
                return month
        
        if "summer" in query_lower:
            return "summer"
        if "winter" in query_lower:
            return "winter"
        if "spring" in query_lower:
            return "spring"
        if "fall" in query_lower or "autumn" in query_lower:
            return "fall"
        
        return None
    
    def _classify_topic(self, query: str) -> str:
        """Classify the query topic."""
        query_lower = query.lower()
        
        if any(w in query_lower for w in ["safe", "danger", "risk", "security", "crime", "threat", "warning"]):
            return "safety"
        if any(w in query_lower for w in ["culture", "custom", "tradition", "etiquette", "dress", "respect", "taboo", "religion"]):
            return "cultural"
        if any(w in query_lower for w in ["emergency", "hospital", "police", "help", "ambulance", "911", "112"]):
            return "emergency"
        if any(w in query_lower for w in ["visa", "passport", "entry", "requirements"]):
            return "visa"
        if any(w in query_lower for w in ["health", "vaccine", "vaccination", "water", "food", "medical"]):
            return "health"
        if any(w in query_lower for w in ["lgbtq", "gay", "lesbian", "transgender", "queer"]):
            return "lgbtq"
        if any(w in query_lower for w in ["travel", "trip", "visit", "go"]):
            return "travel"
        
        return "general"
    
    async def _enrich_with_destination_data(self, context: QueryContext, destination: str) -> None:
        """Fetch destination-specific data from knowledge base."""
        # Find matching country data
        dest_lower = destination.lower()
        country_data = None
        
        # Direct match
        if dest_lower in COUNTRY_DATA:
            country_data = COUNTRY_DATA[dest_lower]
        else:
            # Search in country names
            for key, data in COUNTRY_DATA.items():
                if dest_lower in data["name"].lower() or data["name"].lower() in dest_lower:
                    country_data = data
                    break
            
            # Check city mapping
            if not country_data and dest_lower in CITY_TO_COUNTRY:
                country_key = CITY_TO_COUNTRY[dest_lower]
                if country_key in COUNTRY_DATA:
                    country_data = COUNTRY_DATA[country_key]
        
        if country_data:
            context.safety_score = country_data.get("safety_score")
            context.emergency_info = country_data.get("emergency")
            context.advisories = country_data.get("advisories")
            context.recent_incidents = country_data.get("incidents")
            context.cultural_guidance = country_data.get("cultural")
            context.health_info = country_data.get("health")
            context.visa_info = country_data.get("visa")
            context.country_code = country_data.get("code")
        else:
            # Generic data for unknown destinations
            context.safety_score = {
                "overall": 65,
                "crime": 60,
                "political": 70,
                "health": 65,
                "environmental": 65,
                "tourism": 60,
            }
            context.advisories = [
                {"source": "TravelSafe AI", "level": "Unknown", "title": f"Limited data available for {destination}", "details": "Check official government travel advisories for the most current information."}
            ]
            context.emergency_info = {
                "general": "Check local emergency numbers",
                "police": "Varies by country",
                "ambulance": "Varies by country",
            }
    
    async def _enrich_with_safety_data(self, context: QueryContext) -> None:
        """Add any additional safety-related context."""
        pass  # Data already enriched from destination
    
    async def _enrich_with_cultural_data(self, context: QueryContext) -> None:
        """Add any additional cultural context."""
        pass  # Data already enriched from destination


# Global instance
context_builder = ContextBuilder()
