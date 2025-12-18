"""
TravelSafe AI - Trip Planner Service

Generates safety briefings and packing recommendations.
"""

from typing import Optional, Dict, Any, List
from datetime import date
import logging
from openai import AsyncOpenAI

from app.core.config import settings
from app.services.safety.engine import SafetyEngine
from app.services.cultural.module import CulturalModule

logger = logging.getLogger(__name__)


class TripPlanner:
    """
    Trip planning service with AI-powered safety briefings.
    """
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key) if settings.openai_api_key else None
        self.safety_engine = SafetyEngine()
        self.cultural_module = CulturalModule()
    
    async def generate_safety_briefing(
        self,
        country_code: str,
        city: Optional[str] = None,
        start_date: date = None,
        end_date: date = None
    ) -> Dict[str, Any]:
        """
        Generate comprehensive safety briefing for a trip.
        """
        # Get base safety and cultural data
        safety_data = await self.safety_engine.get_country_score(country_code)
        cultural_data = await self.cultural_module.get_cultural_guide(country_code)
        
        briefing = {
            "destination": {
                "country_code": country_code,
                "country_name": safety_data.get("country", country_code),
                "city": city
            },
            "safety_overview": {
                "overall_score": safety_data.get("overall_score", 75),
                "risk_level": safety_data.get("risk_level", "moderate"),
                "summary": self._generate_safety_summary(safety_data)
            },
            "key_risks": self._extract_key_risks(safety_data.get("factors", [])),
            "cultural_alerts": [
                {
                    "category": "dress_code",
                    "importance": "high" if country_code in ["SA", "AE", "IR"] else "medium",
                    "guidance": cultural_data.get("dress_code", {}).get("general", "")
                },
                {
                    "category": "behavior",
                    "importance": "high",
                    "guidance": list(cultural_data.get("behavior", {}).values())[:3]
                },
                {
                    "category": "lgbtq_safety",
                    "importance": cultural_data.get("lgbtq_safety", {}).get("risk_level", "unknown"),
                    "guidance": cultural_data.get("lgbtq_safety", {}).get("advice", "")
                }
            ],
            "taboos": cultural_data.get("taboos", [])[:5],
            "emergency_numbers": cultural_data.get("emergency_numbers", {}),
            "health_recommendations": self._get_health_recommendations(country_code),
            "communication_tips": [
                "Download offline maps before departure",
                "Save emergency contacts in phone",
                "Enable international roaming or get local SIM",
                f"Learn basic phrases in local language"
            ],
            "generated_at": str(date.today())
        }
        
        # Generate AI summary if available
        if self.client:
            try:
                ai_summary = await self._generate_ai_briefing(briefing)
                briefing["ai_summary"] = ai_summary
            except Exception as e:
                logger.error(f"AI briefing generation error: {e}")
        
        return briefing
    
    async def generate_packing_list(
        self,
        country_code: str,
        start_date: date,
        end_date: date
    ) -> Dict[str, Any]:
        """
        Generate smart packing recommendations based on destination.
        """
        cultural_data = await self.cultural_module.get_cultural_guide(country_code)
        
        # Base packing items
        packing = {
            "essentials": [
                "Passport (with 6+ months validity)",
                "Visa (if required)",
                "Travel insurance documents",
                "Emergency contact list",
                "Copies of important documents"
            ],
            "clothing": [],
            "health": [
                "First aid kit",
                "Prescription medications",
                "Hand sanitizer",
                "Masks"
            ],
            "electronics": [
                "Phone with offline maps",
                "Power bank",
                "Universal adapter",
                "Headphones"
            ],
            "destination_specific": []
        }
        
        # Destination-specific clothing
        if country_code in ["SA", "AE", "IR"]:
            packing["clothing"].extend([
                "Loose, modest clothing covering arms and legs",
                "Headscarf for women (required at some sites)",
                "Light fabrics for hot weather"
            ])
            packing["destination_specific"].append("Women: Carry a headscarf/abaya")
        elif country_code == "JP":
            packing["clothing"].extend([
                "Easy-to-remove shoes (for temples)",
                "Modest clothing for religious sites",
                "Layers for variable weather"
            ])
        elif country_code in ["TH", "SG", "IN"]:
            packing["clothing"].extend([
                "Light, breathable fabrics",
                "Modest clothing for temples",
                "Rain gear for monsoon season"
            ])
        else:
            packing["clothing"].extend([
                "Versatile layers",
                "Comfortable walking shoes",
                "Weather-appropriate outerwear"
            ])
        
        return packing
    
    def _generate_safety_summary(self, safety_data: Dict) -> str:
        """Generate a brief safety summary."""
        score = safety_data.get("overall_score", 75)
        
        if score >= 80:
            return f"Generally safe destination with low overall risk. Standard precautions recommended."
        elif score >= 60:
            return f"Moderate risk destination. Exercise increased caution and stay aware of your surroundings."
        elif score >= 40:
            return f"Higher risk destination. Carefully consider necessity of travel and take significant precautions."
        else:
            return f"High-risk destination. Travel only if essential and with comprehensive safety planning."
    
    def _extract_key_risks(self, factors: List[Dict]) -> List[Dict]:
        """Extract top risks from safety factors."""
        negative_factors = [f for f in factors if f.get("type") == "negative"]
        return negative_factors[:5]
    
    def _get_health_recommendations(self, country_code: str) -> List[str]:
        """Get health recommendations for destination."""
        recommendations = ["Check required vaccinations", "Pack prescription medications"]
        
        # Region-specific
        if country_code in ["IN", "TH", "BR", "MX", "EG"]:
            recommendations.extend([
                "Avoid tap water - drink bottled water only",
                "Be cautious with street food",
                "Consider malaria prophylaxis for some regions"
            ])
        
        return recommendations
    
    async def _generate_ai_briefing(self, briefing_data: Dict) -> str:
        """Generate AI-powered summary of the briefing."""
        prompt = f"""Summarize this travel safety briefing in 3-4 sentences for someone traveling to {briefing_data['destination']['country_name']}:
        
Safety Score: {briefing_data['safety_overview']['overall_score']}/100
Risk Level: {briefing_data['safety_overview']['risk_level']}
Key Cultural Points: {briefing_data['taboos'][:3]}

Focus on the most important safety and cultural considerations."""

        response = await self.client.chat.completions.create(
            model=settings.openai_model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=200
        )
        
        return response.choices[0].message.content
