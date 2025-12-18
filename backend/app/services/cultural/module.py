"""
TravelSafe AI - Cultural Intelligence Module

Provides detailed cultural guidance for international travelers.
Uses OpenAI for AI-powered cultural queries.
"""

from typing import Optional, Dict, Any, List
from datetime import datetime, timezone
import logging
from openai import AsyncOpenAI

from app.core.config import settings

logger = logging.getLogger(__name__)


# Comprehensive cultural data for key destinations
CULTURAL_DATA = {
    "SA": {  # Saudi Arabia
        "name": "Saudi Arabia",
        "code": "SA",
        "dress_code": {
            "general": "Conservative dress required for all genders",
            "men": "Cover knees and shoulders in public. Avoid tight or revealing clothing.",
            "women": "Abaya not mandatory for tourists but modest loose-fitting clothes required. Cover arms, legs, and avoid tight clothing.",
            "religious_sites": "Strict modest dress. Women may need head covering at some mosques."
        },
        "behavior": {
            "greetings": "Handshakes between same gender. Avoid handshaking opposite gender unless offered.",
            "public_conduct": "No public displays of affection. Reserved behavior expected.",
            "religious_practices": "Prayer times are observed. Be respectful during calls to prayer.",
            "photography": "Never photograph people without permission. Avoid photographing government/military buildings."
        },
        "taboos": [
            "Alcohol consumption (illegal)",
            "Public displays of affection",
            "Criticizing the royal family or religion",
            "Eating/drinking in public during Ramadan daylight hours",
            "Using left hand for greetings/eating (considered unclean)"
        ],
        "lgbtq_safety": {
            "legal_status": "Illegal - can be punishable by death",
            "risk_level": "extreme",
            "advice": "Strongly advised to conceal identity. No same-sex relationships allowed."
        },
        "alcohol_drugs": {
            "alcohol": "Completely prohibited. Zero tolerance.",
            "drugs": "Severe penalties including death penalty for drug trafficking."
        },
        "emergency_numbers": {"police": "999", "ambulance": "997", "fire": "998"}
    },
    "JP": {  # Japan
        "name": "Japan",
        "code": "JP",
        "dress_code": {
            "general": "Smart casual widely accepted. Clean, neat appearance valued.",
            "business": "Conservative suits expected in business settings.",
            "temples": "Modest dress. Shoulders and knees should be covered.",
            "tattoos": "May be denied entry to onsen, gyms, and pools. Cover if possible."
        },
        "behavior": {
            "greetings": "Bow when greeting. Depth indicates respect level (15-30 degrees typical).",
            "tipping": "Do NOT tip - it is considered rude and confusing.",
            "public_conduct": "Speak quietly in public. Avoid phone calls on trains.",
            "shoes": "Remove shoes when entering homes, temples, some restaurants."
        },
        "taboos": [
            "Sticking chopsticks upright in rice (funeral ritual)",
            "Passing food chopstick to chopstick",
            "Blowing nose in public",
            "Eating while walking",
            "Pointing with fingers"
        ],
        "lgbtq_safety": {
            "legal_status": "Legal but no marriage equality",
            "risk_level": "low",
            "advice": "Generally safe. Discretion advised as public displays uncommon."
        },
        "alcohol_drugs": {
            "alcohol": "Legal. Drinking age is 20.",
            "drugs": "Extremely strict. Even small amounts can result in imprisonment."
        },
        "emergency_numbers": {"police": "110", "ambulance": "119", "fire": "119"}
    },
    "IN": {  # India
        "name": "India",
        "code": "IN",
        "dress_code": {
            "general": "Conservative dress recommended, especially outside major cities.",
            "women": "Cover shoulders and wear knee-length or longer clothes.",
            "religious_sites": "Cover head in Sikh temples. Remove shoes at Hindu temples.",
            "beaches": "Modest swimwear except in tourist-oriented Goa beaches."
        },
        "behavior": {
            "greetings": "Namaste with hands together is respectful. Avoid touching heads.",
            "feet": "Feet are considered unclean. Never point feet at people or religious items.",
            "eating": "Right hand used for eating. Left hand considered unclean.",
            "public_conduct": "Public displays of affection frowned upon."
        },
        "taboos": [
            "Eating beef (sacred in Hinduism)",
            "Eating pork (offensive to Muslims)",
            "Touching people with left hand",
            "Pointing feet at people or religious icons",
            "Public displays of affection"
        ],
        "lgbtq_safety": {
            "legal_status": "Decriminalized in 2018 but social acceptance varies",
            "risk_level": "moderate",
            "advice": "Urban areas more accepting. Discretion advised in rural areas."
        },
        "alcohol_drugs": {
            "alcohol": "Legal in most states. Some states have prohibition (Gujarat, Bihar).",
            "drugs": "Illegal with severe penalties."
        },
        "emergency_numbers": {"police": "100", "ambulance": "102", "fire": "101"}
    },
    "AE": {  # UAE
        "name": "United Arab Emirates",
        "code": "AE",
        "dress_code": {
            "general": "Conservative but less strict than Saudi Arabia.",
            "malls": "Shoulders and knees should be covered.",
            "beaches": "Swimwear acceptable at beaches and pools only.",
            "mosques": "Women must cover hair, arms, and legs. Men cover knees and shoulders."
        },
        "behavior": {
            "greetings": "Handshakes common. Wait for women to extend hand first.",
            "public_conduct": "No public displays of affection. Holding hands okay for married couples.",
            "photography": "Ask permission before photographing people, especially women.",
            "ramadan": "No eating, drinking, or smoking in public during daylight in Ramadan."
        },
        "taboos": [
            "Drinking alcohol in public (only licensed venues)",
            "Swearing or offensive gestures",
            "Insulting Islam or the royal family",
            "Cohabitation if unmarried (technically illegal)"
        ],
        "lgbtq_safety": {
            "legal_status": "Illegal",
            "risk_level": "high",
            "advice": "Strongly advised to conceal orientation."
        },
        "alcohol_drugs": {
            "alcohol": "Legal in licensed venues only. Drunk in public is illegal.",
            "drugs": "Zero tolerance. Severe penalties including death for trafficking."
        },
        "emergency_numbers": {"police": "999", "ambulance": "998", "fire": "997"}
    },
    "SG": {  # Singapore
        "name": "Singapore",
        "code": "SG",
        "dress_code": {
            "general": "Smart casual. Light clothing due to tropical climate.",
            "business": "Formal dress in business settings.",
            "religious_sites": "Modest dress. Remove shoes at temples."
        },
        "behavior": {
            "cleanliness": "Extremely strict on littering. Fines are enforced.",
            "gum": "Bringing chewing gum into the country is banned.",
            "public_conduct": "Queue properly. Very orderly society."
        },
        "taboos": [
            "Littering (heavy fines)",
            "Jaywalking (fines)",
            "Vandalism (caning possible)",
            "Drug possession (death penalty for trafficking)",
            "Importing chewing gum"
        ],
        "lgbtq_safety": {
            "legal_status": "Male homosexuality was decriminalized in 2022",
            "risk_level": "moderate",
            "advice": "Increasingly accepting but still conservative society."
        },
        "alcohol_drugs": {
            "alcohol": "Legal. Restricted sales after 10:30 PM.",
            "drugs": "Death penalty for drug trafficking. Zero tolerance."
        },
        "emergency_numbers": {"police": "999", "ambulance": "995", "fire": "995"}
    },
    "TH": {  # Thailand
        "name": "Thailand",
        "code": "TH",
        "dress_code": {
            "general": "Casual dress acceptable in most places.",
            "temples": "Cover shoulders and knees. No sleeveless tops or shorts.",
            "palace": "Strict dress code. Long pants, no sandals, covered shoulders."
        },
        "behavior": {
            "monarchy": "NEVER disrespect the King or royal family. It is a serious crime.",
            "head": "The head is sacred. Never touch anyone's head.",
            "feet": "Feet are lowest. Never point feet at Buddha images or people.",
            "monks": "Women should never touch monks or hand things directly to them."
        },
        "taboos": [
            "Disrespecting the monarchy (prison sentence)",
            "Touching anyone's head",
            "Pointing feet at Buddha or people",
            "Women touching monks",
            "Public displays of anger (loss of face)"
        ],
        "lgbtq_safety": {
            "legal_status": "Legal",
            "risk_level": "low",
            "advice": "One of Asia's most LGBTQ-friendly destinations. Kathoey (ladyboys) are culturally recognized."
        },
        "alcohol_drugs": {
            "alcohol": "Legal but sales restricted 2-5 PM and midnight-11 AM.",
            "drugs": "Very strict. Death penalty possible for trafficking."
        },
        "emergency_numbers": {"police": "191", "ambulance": "1669", "tourist_police": "1155"}
    }
}


class CulturalModule:
    """
    Cultural intelligence module with OpenAI integration.
    
    Provides detailed cultural guidance to help travelers
    avoid cultural missteps and stay safe.
    """
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None
        self.model = settings.openai_model
    
    async def get_cultural_guide(self, country_code: str) -> Dict[str, Any]:
        """Get comprehensive cultural guide for a country."""
        code = country_code.upper()
        
        if code in CULTURAL_DATA:
            return CULTURAL_DATA[code]
        
        # Return basic template for unknown countries
        return {
            "name": country_code,
            "code": code,
            "dress_code": {"general": "Research local customs before visiting."},
            "behavior": {"general": "Be respectful and observe local customs."},
            "taboos": ["Research local taboos before visiting."],
            "lgbtq_safety": {
                "legal_status": "Research local laws",
                "risk_level": "unknown",
                "advice": "Check current travel advisories."
            },
            "alcohol_drugs": {"note": "Research local laws."},
            "emergency_numbers": {"general": "Research before traveling."}
        }
    
    async def get_context_guidance(
        self,
        country_code: str,
        context: str,
        situation: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get context-aware cultural guidance."""
        base_guide = await self.get_cultural_guide(country_code)
        
        context_lower = context.lower()
        relevant_guidance = {}
        
        if "dress" in context_lower or "wear" in context_lower or "cloth" in context_lower:
            relevant_guidance["dress_code"] = base_guide.get("dress_code", {})
        
        if "behavior" in context_lower or "conduct" in context_lower:
            relevant_guidance["behavior"] = base_guide.get("behavior", {})
        
        if "lgbtq" in context_lower or "gay" in context_lower or "lesbian" in context_lower:
            relevant_guidance["lgbtq_safety"] = base_guide.get("lgbtq_safety", {})
        
        if "alcohol" in context_lower or "drink" in context_lower or "drug" in context_lower:
            relevant_guidance["alcohol_drugs"] = base_guide.get("alcohol_drugs", {})
        
        if not relevant_guidance:
            relevant_guidance = base_guide
        
        return {
            "country": base_guide.get("name", country_code),
            "context": context,
            "guidance": relevant_guidance
        }
    
    async def query_cultural_ai(
        self,
        question: str,
        country_code: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        AI-powered cultural query using OpenAI GPT-4.
        """
        if not self.client:
            return {
                "answer": "AI service not configured. Please check your OpenAI API key.",
                "source": "system"
            }
        
        # Build context from cultural data
        context = ""
        if country_code and country_code.upper() in CULTURAL_DATA:
            country_data = CULTURAL_DATA[country_code.upper()]
            context = f"Cultural information for {country_data['name']}:\n"
            context += f"- Dress code: {country_data.get('dress_code', {})}\n"
            context += f"- Behavior: {country_data.get('behavior', {})}\n"
            context += f"- Taboos: {country_data.get('taboos', [])}\n"
            context += f"- LGBTQ+ safety: {country_data.get('lgbtq_safety', {})}\n"
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": """You are a cultural advisor for international travelers. 
                        Provide accurate, practical, and safety-focused cultural guidance.
                        Be direct about risks, especially regarding LGBTQ+ safety and legal issues.
                        Always prioritize traveler safety over political correctness."""
                    },
                    {
                        "role": "user",
                        "content": f"{context}\n\nQuestion: {question}"
                    }
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            return {
                "answer": response.choices[0].message.content,
                "source": "openai",
                "country": country_code
            }
            
        except Exception as e:
            logger.error(f"OpenAI cultural query error: {e}")
            return {
                "answer": f"Error processing query: {str(e)}",
                "source": "error"
            }
    
    async def get_holidays(
        self,
        country_code: str,
        month: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        """Get important holidays that might affect travel."""
        # This would integrate with a real holidays API in production
        holidays = {
            "SA": [
                {"name": "Ramadan", "type": "religious", "note": "No eating/drinking in public during daylight"},
                {"name": "Eid al-Fitr", "type": "religious", "note": "End of Ramadan. Many businesses closed."},
                {"name": "Eid al-Adha", "type": "religious", "note": "Feast of Sacrifice. Many businesses closed."}
            ],
            "JP": [
                {"name": "Golden Week", "dates": "Apr 29 - May 5", "note": "Extremely crowded. Book ahead."},
                {"name": "Obon", "dates": "Mid-August", "note": "Many return to hometowns. Crowded travel."},
                {"name": "New Year", "dates": "Dec 31 - Jan 3", "note": "Most businesses closed."}
            ],
            "TH": [
                {"name": "Songkran", "dates": "Apr 13-15", "note": "Water festival. Expect to get wet!"},
                {"name": "Loy Krathong", "dates": "November full moon", "note": "Beautiful lantern festival."}
            ]
        }
        
        return holidays.get(country_code.upper(), [])
