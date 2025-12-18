"""
Vision Pipeline for Safety Analysis.
Uses OpenAI GPT-4 Vision to analyze images for safety risks.
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from openai import AsyncOpenAI
import json
from app.core.config import settings

class VisionAnalysis(BaseModel):
    """Structured safety analysis from vision model."""
    safety_score: int
    risk_level: str
    observations: List[str]
    recommendation: str

class VisionService:
    """Service for analyzing images using Computer Vision intelligence."""
    
    def __init__(self):
        self.api_key = settings.openai_api_key
        # Use gpt-4-turbo for stable vision support
        self.model = "gpt-4-turbo" 
        self.client = AsyncOpenAI(api_key=self.api_key) if self.api_key else None

    async def analyze_safety(self, image_base64: str) -> VisionAnalysis:
        """
        Analyze an image (base64) for safety concerns.
        """
        if not self.client:
            return self._generate_fallback("No API Key configured")

        system_prompt = """You are a top-tier security and travel safety expert. 
        Analyze the provided image for travel safety risks. Look for:
        - Lighting conditions (well-lit vs dark corners)
        - Infrastructure condition (broken windows, decay)
        - Crowd behavior (peaceful vs agitated)
        - Security presence (cameras, police, guards)
        - Visibility and exits
        
        Provide an objective safety assessment in JSON format."""

        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": "Analyze this scene for safety. Return JSON."},
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:image/jpeg;base64,{image_base64}",
                                    "detail": "low"
                                }
                            }
                        ]
                    }
                ],
                max_tokens=500,
                response_format={"type": "json_object"}
            )
            
            content = response.choices[0].message.content
            data = json.loads(content)
            
            # Normalize keys just in case
            return VisionAnalysis(
                safety_score=data.get("safety_score", 50),
                risk_level=data.get("risk_level", "Unknown"),
                observations=data.get("observations", ["Analysis completed"]),
                recommendation=data.get("recommendation", "Exercise normal caution.")
            )
            
        except Exception as e:
            print(f"Vision analysis error: {e}")
            return self._generate_fallback(str(e))

    def _generate_fallback(self, error_msg: str = "Unknown error") -> VisionAnalysis:
        return VisionAnalysis(
            safety_score=0,
            risk_level="Error",
            observations=[f"Analysis Failed: {error_msg}"],
            recommendation="Please check system logs or API configuration."
        )

# Global instance
vision_service = VisionService()
