"""
TravelSafe AI - Emergency Handler

One-tap emergency access, check-in system, and panic alerts.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import logging
import uuid

from app.services.safety.engine import COUNTRY_SAFETY_DATA

logger = logging.getLogger(__name__)


# Embassy data by nationality and destination
EMBASSY_DATA = {
    "US": {
        "GB": {"name": "US Embassy London", "phone": "+44 20 7499 9000", "address": "33 Nine Elms Ln, London SW11 7US", "emergency": "+44 20 7499 9000"},
        "JP": {"name": "US Embassy Tokyo", "phone": "+81 3 3224 5000", "address": "1-10-5 Akasaka, Minato-ku, Tokyo", "emergency": "+81 3 3224 5000"},
        "FR": {"name": "US Embassy Paris", "phone": "+33 1 43 12 22 22", "address": "2 Avenue Gabriel, Paris", "emergency": "+33 1 43 12 22 22"},
        "TH": {"name": "US Embassy Bangkok", "phone": "+66 2 205 4000", "address": "95 Wireless Road, Bangkok", "emergency": "+66 2 205 4000"},
        "IN": {"name": "US Embassy New Delhi", "phone": "+91 11 2419 8000", "address": "Shantipath, New Delhi", "emergency": "+91 11 2419 8000"},
        "AE": {"name": "US Embassy Abu Dhabi", "phone": "+971 2 414 2200", "address": "Al Sudan Street, Abu Dhabi", "emergency": "+971 2 414 2200"}
    },
    "GB": {
        "US": {"name": "British Embassy Washington", "phone": "+1 202 588 6500", "address": "3100 Massachusetts Ave NW, Washington", "emergency": "+1 202 588 6500"},
        "FR": {"name": "British Embassy Paris", "phone": "+33 1 44 51 31 00", "address": "35 Rue du Faubourg Saint-Honoré, Paris", "emergency": "+33 1 44 51 31 02"},
    }
}

# Emergency phrases in multiple languages
EMERGENCY_PHRASES = {
    "en": [
        {"phrase": "Help!", "meaning": "Call for assistance", "category": "emergency"},
        {"phrase": "Call the police!", "meaning": "Request police", "category": "emergency"},
        {"phrase": "I need a doctor!", "meaning": "Medical emergency", "category": "medical"},
        {"phrase": "Where is the hospital?", "meaning": "Find medical care", "category": "medical"},
        {"phrase": "I need to contact my embassy.", "meaning": "Embassy request", "category": "consular"}
    ],
    "es": [
        {"phrase": "¡Ayuda!", "meaning": "Help!", "pronunciation": "ah-YOO-dah", "category": "emergency"},
        {"phrase": "¡Llame a la policía!", "meaning": "Call the police!", "pronunciation": "YAH-meh ah lah po-lee-SEE-ah", "category": "emergency"},
        {"phrase": "¡Necesito un médico!", "meaning": "I need a doctor!", "pronunciation": "neh-seh-SEE-toh oon MEH-dee-koh", "category": "medical"},
        {"phrase": "¿Dónde está el hospital?", "meaning": "Where is the hospital?", "pronunciation": "DON-deh es-TAH el os-pee-TAL", "category": "medical"}
    ],
    "fr": [
        {"phrase": "Au secours!", "meaning": "Help!", "pronunciation": "oh suh-KOOR", "category": "emergency"},
        {"phrase": "Appelez la police!", "meaning": "Call the police!", "pronunciation": "ah-play la po-LEES", "category": "emergency"},
        {"phrase": "J'ai besoin d'un médecin!", "meaning": "I need a doctor!", "pronunciation": "zhay buh-ZWAN duhn may-duh-SAN", "category": "medical"},
        {"phrase": "Où est l'hôpital?", "meaning": "Where is the hospital?", "pronunciation": "oo eh loh-pee-TAL", "category": "medical"}
    ],
    "ar": [
        {"phrase": "!النجدة", "meaning": "Help!", "pronunciation": "an-NAJ-da", "category": "emergency"},
        {"phrase": "!اتصل بالشرطة", "meaning": "Call the police!", "pronunciation": "it-ta-SIL bil-SHUR-ta", "category": "emergency"},
        {"phrase": "!أحتاج طبيب", "meaning": "I need a doctor!", "pronunciation": "ah-TAAJ ta-BEEB", "category": "medical"}
    ],
    "ja": [
        {"phrase": "助けて!", "meaning": "Help!", "pronunciation": "ta-su-ke-te", "category": "emergency"},
        {"phrase": "警察を呼んで!", "meaning": "Call the police!", "pronunciation": "kay-sa-tsu oh yon-deh", "category": "emergency"},
        {"phrase": "医者が必要です!", "meaning": "I need a doctor!", "pronunciation": "ee-sha ga hee-tsu-yo des", "category": "medical"},
        {"phrase": "病院はどこですか?", "meaning": "Where is the hospital?", "pronunciation": "byo-in wa do-ko des-ka", "category": "medical"}
    ],
    "zh": [
        {"phrase": "救命!", "meaning": "Help!", "pronunciation": "jiù mìng", "category": "emergency"},
        {"phrase": "叫警察!", "meaning": "Call the police!", "pronunciation": "jiào jǐng chá", "category": "emergency"},
        {"phrase": "我需要医生!", "meaning": "I need a doctor!", "pronunciation": "wǒ xū yào yī shēng", "category": "medical"}
    ],
    "hi": [
        {"phrase": "बचाओ!", "meaning": "Help!", "pronunciation": "ba-CHA-o", "category": "emergency"},
        {"phrase": "पुलिस को बुलाओ!", "meaning": "Call the police!", "pronunciation": "pu-LEES ko bu-LA-o", "category": "emergency"},
        {"phrase": "मुझे डॉक्टर चाहिए!", "meaning": "I need a doctor!", "pronunciation": "mu-JHE doc-TOR cha-hi-YE", "category": "medical"}
    ],
    "th": [
        {"phrase": "ช่วยด้วย!", "meaning": "Help!", "pronunciation": "chuay duay", "category": "emergency"},
        {"phrase": "เรียกตำรวจ!", "meaning": "Call the police!", "pronunciation": "riak tam-ruat", "category": "emergency"},
        {"phrase": "ผม/ฉันต้องการหมอ!", "meaning": "I need a doctor!", "pronunciation": "pom/chan tong-gaan mor", "category": "medical"}
    ]
}


class EmergencyHandler:
    """
    Emergency services handler.
    
    Provides one-tap emergency access, check-in system, and panic alerts.
    Optimized for stressed users who need immediate help.
    """
    
    def __init__(self):
        self.checkins: Dict[str, Dict] = {}  # checkin_id -> checkin data
        self.user_contacts: Dict[str, List[Dict]] = {}  # user_id -> contacts
        self.panic_history: List[Dict] = []
    
    async def get_emergency_info(
        self,
        latitude: float,
        longitude: float,
        country_code: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get all emergency information for current location.
        
        One-tap access optimized for emergencies.
        """
        # Determine country
        if not country_code:
            country_code = await self._get_country(latitude, longitude)
        
        country_code = country_code.upper()
        country_data = COUNTRY_SAFETY_DATA.get(country_code, COUNTRY_SAFETY_DATA["US"])
        
        # Get emergency numbers
        emergency_numbers = country_data.get("emergency_numbers", {
            "police": "911",
            "ambulance": "911",
            "fire": "911"
        })
        
        # Get nearest hospital (simulated - would use places API in production)
        nearest_hospital = {
            "name": f"General Hospital",
            "address": "Nearest available",
            "phone": emergency_numbers.get("ambulance", "911"),
            "distance_km": 2.5,
            "accepts_international": True,
            "navigation_url": f"https://www.google.com/maps/search/hospital/@{latitude},{longitude},15z"
        }
        
        # Get language phrases
        language_map = {
            "JP": "ja", "FR": "fr", "ES": "es", "MX": "es",
            "TH": "th", "CN": "zh", "SA": "ar", "AE": "ar",
            "IN": "hi"
        }
        lang = language_map.get(country_code, "en")
        phrases = EMERGENCY_PHRASES.get(lang, EMERGENCY_PHRASES["en"])
        
        return {
            "emergency_numbers": emergency_numbers,
            "nearest_hospital": nearest_hospital,
            "nearest_police": {
                "name": "Local Police Station",
                "phone": emergency_numbers.get("police", "911"),
                "navigation_url": f"https://www.google.com/maps/search/police/@{latitude},{longitude},15z"
            },
            "embassy": None,  # Would look up based on user nationality
            "phrases": phrases[:5]  # Top 5 emergency phrases
        }
    
    async def get_emergency_numbers(self, country_code: str) -> Dict[str, str]:
        """Get emergency numbers for a country."""
        country_data = COUNTRY_SAFETY_DATA.get(
            country_code.upper(),
            COUNTRY_SAFETY_DATA["US"]
        )
        return country_data.get("emergency_numbers", {
            "police": "911",
            "ambulance": "911", 
            "fire": "911"
        })
    
    async def get_nearby_hospitals(
        self,
        latitude: float,
        longitude: float,
        radius_km: float = 10,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """Get nearby hospitals and medical facilities."""
        # In production, would use Google Places API or similar
        hospitals = [
            {
                "id": "hosp_001",
                "name": "City General Hospital",
                "type": "hospital",
                "address": "Central District",
                "phone": "+1-555-0100",
                "distance_km": 1.2,
                "open_24h": True,
                "emergency_room": True,
                "accepts_international": True,
                "navigation_url": f"https://www.google.com/maps/dir/{latitude},{longitude}/hospital"
            },
            {
                "id": "hosp_002",
                "name": "International Medical Center",
                "type": "hospital",
                "address": "Downtown",
                "phone": "+1-555-0200",
                "distance_km": 2.8,
                "open_24h": True,
                "emergency_room": True,
                "accepts_international": True,
                "english_speaking": True,
                "navigation_url": f"https://www.google.com/maps/dir/{latitude},{longitude}/medical+center"
            },
            {
                "id": "clinic_001",
                "name": "24-Hour Walk-in Clinic",
                "type": "clinic",
                "address": "Commercial Area",
                "phone": "+1-555-0300",
                "distance_km": 0.8,
                "open_24h": True,
                "emergency_room": False,
                "navigation_url": f"https://www.google.com/maps/dir/{latitude},{longitude}/clinic"
            }
        ]
        
        return hospitals[:limit]
    
    async def get_embassy(
        self,
        country_code: str,
        nationality: str
    ) -> Dict[str, Any]:
        """Get embassy/consulate information."""
        country_code = country_code.upper()
        nationality = nationality.upper()
        
        # Try to find embassy data
        if nationality in EMBASSY_DATA:
            if country_code in EMBASSY_DATA[nationality]:
                embassy = EMBASSY_DATA[nationality][country_code]
                return {
                    "found": True,
                    "embassy": embassy,
                    "consulates": []
                }
        
        # Return generic embassy contact info
        return {
            "found": False,
            "message": f"Embassy data for {nationality} citizens in {country_code} not available. Please search online or contact your country's foreign affairs department.",
            "search_url": f"https://www.google.com/search?q={nationality}+embassy+{country_code}"
        }
    
    async def trigger_panic(
        self,
        user_id: str,
        latitude: float,
        longitude: float,
        message: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Trigger panic alert.
        
        Immediately notifies all emergency contacts with location.
        """
        timestamp = datetime.now(timezone.utc)
        
        # Get user's emergency contacts
        contacts = self.user_contacts.get(user_id, [])
        
        # Log panic event
        panic_event = {
            "id": f"panic_{uuid.uuid4().hex[:8]}",
            "user_id": user_id,
            "location": {"lat": latitude, "lng": longitude},
            "message": message,
            "timestamp": timestamp,
            "contacts_notified": len(contacts)
        }
        self.panic_history.append(panic_event)
        
        # Get emergency info for location
        emergency_info = await self.get_emergency_info(latitude, longitude)
        
        # In production, would send actual notifications (SMS, email, push)
        notified_contacts = []
        for contact in contacts:
            if contact.get("notify_on_panic", True):
                notified_contacts.append(contact["name"])
                # Simulate notification
                logger.info(f"PANIC ALERT sent to {contact['name']} at {contact['phone']}")
        
        return {
            "panic_id": panic_event["id"],
            "contacts_notified": notified_contacts,
            "emergency_info": emergency_info,
            "timestamp": timestamp
        }
    
    async def create_checkin(
        self,
        user_id: str,
        expected_time: datetime,
        message: Optional[str] = None,
        location: Optional[Dict] = None
    ) -> Dict[str, str]:
        """
        Set expected check-in time.
        
        If user fails to check in, emergency contacts are notified.
        """
        checkin_id = f"checkin_{uuid.uuid4().hex[:8]}"
        
        self.checkins[checkin_id] = {
            "user_id": user_id,
            "expected_time": expected_time,
            "message": message,
            "location": location,
            "status": "active",
            "created_at": datetime.now(timezone.utc)
        }
        
        # In production, would set up a background task to check and alert
        
        return {"checkin_id": checkin_id}
    
    async def confirm_checkin(self, checkin_id: str):
        """Confirm check-in (user is safe)."""
        if checkin_id in self.checkins:
            self.checkins[checkin_id]["status"] = "confirmed"
            self.checkins[checkin_id]["confirmed_at"] = datetime.now(timezone.utc)
    
    async def cancel_checkin(self, checkin_id: str):
        """Cancel a pending check-in."""
        if checkin_id in self.checkins:
            self.checkins[checkin_id]["status"] = "cancelled"
    
    async def get_phrases(self, language_code: str) -> List[Dict[str, Any]]:
        """Get emergency phrases in local language."""
        return EMERGENCY_PHRASES.get(
            language_code.lower(),
            EMERGENCY_PHRASES["en"]
        )
    
    async def set_contacts(
        self,
        user_id: str,
        contacts: List[Dict]
    ) -> Dict[str, Any]:
        """Set user's emergency contacts."""
        self.user_contacts[user_id] = contacts
        return {"saved": len(contacts)}
    
    async def get_contacts(self, user_id: str) -> List[Dict]:
        """Get user's emergency contacts."""
        return self.user_contacts.get(user_id, [])
    
    async def _get_country(self, lat: float, lng: float) -> str:
        """Simple coordinate to country mapping."""
        # Would use geocoding in production
        return "US"
