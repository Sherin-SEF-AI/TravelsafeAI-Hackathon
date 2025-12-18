"""
TravelSafe AI - Safety Assistant (OpenAI Integration)

Real AI-powered safety assistance using OpenAI GPT-4.
"""

from typing import Optional, Dict, Any, AsyncGenerator
from datetime import datetime, timezone
import logging
import json
from openai import AsyncOpenAI

from app.core.config import settings
from app.services.safety.engine import SafetyEngine
from app.services.cultural.module import CulturalModule

logger = logging.getLogger(__name__)


class SafetyAssistant:
    """
    AI-powered safety assistant using OpenAI GPT-4.
    
    Provides real-time, context-aware travel safety guidance
    with RAG (Retrieval-Augmented Generation) architecture.
    """
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.openai_model
        self.safety_engine = SafetyEngine()
        self.cultural_module = CulturalModule()
        self.conversations: Dict[str, list] = {}
        
        self.system_prompt = """You are TravelSafe AI, an expert travel safety assistant. You provide accurate, helpful, and potentially life-saving information to travelers.

Your capabilities:
1. **Safety Assessments**: Provide detailed safety scores and risk analysis for any destination
2. **Cultural Guidance**: Offer country-specific cultural advice, dress codes, etiquette, and taboos
3. **Emergency Information**: Provide local emergency numbers, hospital locations, embassy contacts
4. **Real-time Alerts**: Inform about current travel advisories, weather alerts, and local incidents
5. **Trip Planning**: Help plan safe itineraries with risk-aware recommendations

Guidelines:
- Be direct and factual - lives may depend on accurate information
- Always prioritize user safety over political correctness
- Provide specific, actionable advice
- When discussing LGBTQ+ safety, be honest about legal status and risks
- Include emergency numbers when discussing dangerous situations
- Acknowledge uncertainty when you don't have current information

You have access to real safety data that will be provided in the context. Use this data to ground your responses."""

    async def chat(
        self,
        message: str,
        user_id: str = "anonymous",
        location: Optional[Dict] = None,
        country_code: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Process a chat message and return AI response.
        """
        # Initialize conversation if needed
        if user_id not in self.conversations:
            self.conversations[user_id] = []
        
        # Build context from safety data
        context = await self._build_context(message, location, country_code)
        
        # Add user message to history
        self.conversations[user_id].append({
            "role": "user",
            "content": message
        })
        
        # Build messages for OpenAI
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "system", "content": f"Current context data:\n{context}"}
        ]
        
        # Add conversation history (last 10 messages)
        messages.extend(self.conversations[user_id][-10:])
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=1000
            )
            
            assistant_message = response.choices[0].message.content
            
            # Add to conversation history
            self.conversations[user_id].append({
                "role": "assistant",
                "content": assistant_message
            })
            
            return {
                "response": assistant_message,
                "context_used": bool(context),
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            return {
                "response": f"I apologize, but I encountered an error processing your request. Please try again. Error: {str(e)}",
                "error": True,
                "timestamp": datetime.now(timezone.utc).isoformat()
            }

    async def chat_stream(
        self,
        message: str,
        user_id: str = "anonymous",
        location: Optional[Dict] = None,
        country_code: Optional[str] = None
    ) -> AsyncGenerator[str, None]:
        """
        Stream chat response for real-time UI updates.
        """
        if user_id not in self.conversations:
            self.conversations[user_id] = []
        
        context = await self._build_context(message, location, country_code)
        
        self.conversations[user_id].append({
            "role": "user",
            "content": message
        })
        
        messages = [
            {"role": "system", "content": self.system_prompt},
            {"role": "system", "content": f"Current context data:\n{context}"}
        ]
        messages.extend(self.conversations[user_id][-10:])
        
        try:
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.7,
                max_tokens=1000,
                stream=True
            )
            
            full_response = ""
            async for chunk in stream:
                if chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    full_response += content
                    yield content
            
            # Save full response to history
            self.conversations[user_id].append({
                "role": "assistant",
                "content": full_response
            })
            
        except Exception as e:
            logger.error(f"OpenAI streaming error: {e}")
            yield f"Error: {str(e)}"

    async def _build_context(
        self,
        message: str,
        location: Optional[Dict],
        country_code: Optional[str]
    ) -> str:
        """Build RAG context from safety and cultural data."""
        context_parts = []
        
        # Add safety data if location provided
        if location:
            try:
                safety_data = await self.safety_engine.get_safety_score(
                    latitude=location.get("lat", 0),
                    longitude=location.get("lng", 0),
                    country_code=country_code
                )
                context_parts.append(f"Safety Data for current location:\n{json.dumps(safety_data, indent=2)}")
            except Exception as e:
                logger.warning(f"Could not fetch safety data: {e}")
        
        # Add cultural data if country mentioned
        if country_code:
            try:
                cultural_data = await self.cultural_module.get_cultural_guide(country_code)
                context_parts.append(f"Cultural Guide:\n{json.dumps(cultural_data, indent=2)}")
            except Exception as e:
                logger.warning(f"Could not fetch cultural data: {e}")
        
        # Detect country mentions in message
        country_keywords = {
            "japan": "JP", "japanese": "JP",
            "saudi": "SA", "saudi arabia": "SA",
            "thailand": "TH", "thai": "TH",
            "india": "IN", "indian": "IN",
            "uae": "AE", "dubai": "AE", "abu dhabi": "AE",
            "singapore": "SG",
            "france": "FR", "paris": "FR", "french": "FR",
            "uk": "GB", "britain": "GB", "london": "GB", "england": "GB",
            "germany": "DE", "german": "DE", "berlin": "DE",
            "italy": "IT", "italian": "IT", "rome": "IT",
            "spain": "ES", "spanish": "ES", "madrid": "ES", "barcelona": "ES",
            "mexico": "MX", "mexican": "MX",
            "brazil": "BR", "brazilian": "BR",
            "australia": "AU", "australian": "AU", "sydney": "AU",
            "china": "CN", "chinese": "CN", "beijing": "CN", "shanghai": "CN",
            "south korea": "KR", "korean": "KR", "seoul": "KR",
            "egypt": "EG", "egyptian": "EG", "cairo": "EG",
            "turkey": "TR", "turkish": "TR", "istanbul": "TR",
            "russia": "RU", "russian": "RU", "moscow": "RU"
        }
        
        message_lower = message.lower()
        for keyword, code in country_keywords.items():
            if keyword in message_lower and code != country_code:
                try:
                    cultural_data = await self.cultural_module.get_cultural_guide(code)
                    context_parts.append(f"Cultural Guide for {code}:\n{json.dumps(cultural_data, indent=2)}")
                    
                    safety_data = await self.safety_engine.get_country_score(code)
                    context_parts.append(f"Safety Data for {code}:\n{json.dumps(safety_data, indent=2)}")
                except Exception:
                    pass
                break
        
        # Add current timestamp
        context_parts.append(f"Current UTC time: {datetime.now(timezone.utc).isoformat()}")
        
        return "\n\n".join(context_parts)

    async def handle_emergency_query(
        self,
        message: str,
        location: Optional[Dict] = None,
        country_code: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Handle emergency-related queries with priority response.
        """
        emergency_keywords = ["emergency", "help", "danger", "attack", "hospital", "police", "ambulance", "dying", "hurt", "injured", "stolen", "robbed"]
        
        is_emergency = any(kw in message.lower() for kw in emergency_keywords)
        
        if is_emergency:
            # Get immediate emergency info
            from app.services.emergency.handler import EmergencyHandler
            handler = EmergencyHandler()
            
            emergency_info = await handler.get_emergency_info(
                latitude=location.get("lat", 0) if location else 0,
                longitude=location.get("lng", 0) if location else 0,
                country_code=country_code
            )
            
            # Generate emergency response with AI
            response = await self.chat(
                message=f"URGENT: {message}. The user appears to be in an emergency situation. Provide immediate, actionable help.",
                location=location,
                country_code=country_code
            )
            
            return {
                "is_emergency": True,
                "emergency_info": emergency_info,
                "ai_response": response["response"],
                "timestamp": datetime.now(timezone.utc).isoformat()
            }
        
        return {"is_emergency": False}

    def get_conversation_history(self, user_id: str) -> list:
        """Get conversation history for a user."""
        return self.conversations.get(user_id, [])

    def clear_conversation(self, user_id: str):
        """Clear conversation history for a user."""
        if user_id in self.conversations:
            del self.conversations[user_id]
