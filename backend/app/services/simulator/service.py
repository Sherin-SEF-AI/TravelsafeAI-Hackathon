
from typing import Dict, Optional
from openai import AsyncOpenAI
from app.core.config import settings
import json

class SimulatorService:
    """
    AI Dungeon Master for Travel Safety Scenarios.
    """
    
    def __init__(self):
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.active_scenarios = {} # In-memory storage for demo

    async def start_scenario(self, topic: str = "random") -> Dict:
        """Generates a new crisis scenario."""
        prompt = f"""
        You are a Travel Safety Integration Simulator. 
        Generate a short, high-stakes travel crisis scenario involving: {topic}.
        Ends with a "What do you do?" prompt.
        
        Return JSON format:
        {{
            "title": "Scenario Title",
            "description": "The narrative description...",
            "image_prompt": "A prompt to generate an image for this scene",
            "difficulty": "Hard"
        }}
        """
        
        try:
            response = await self.client.chat.completions.create(
                model="gpt-3.5-turbo", # Turbo is fast enough for this
                messages=[{"role": "system", "content": prompt}],
                temperature=0.8,
                response_format={"type": "json_object"}
            )
            data = json.loads(response.choices[0].message.content)
            return data
        except Exception as e:
            # Fallback
            return {
                "title": "Bangkok Tuk-Tuk Scam", 
                "description": "You are in a Tuk-tuk in Bangkok. The driver takes a wrong turn into a dark alley and demands more money. He looks aggressive. What do you do?",
                "difficulty": "Medium"
            }

    async def evaluate_action(self, scenario: str, action: str) -> Dict:
        """Evaluates the user's action."""
        prompt = f"""
        Scenario: {scenario}
        User Action: {action}
        
        Evaluate this action based on professional travel safety protocols.
        Return JSON:
        {{
            "feedback": "Why it was good or bad",
            "score_change": -10 (or +10),
            "outcome": "Narrative of what happens next...",
            "survived": true/false (did they fail the scenario?)
        }}
        """
        
        response = await self.client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "system", "content": prompt}],
            response_format={"type": "json_object"}
        )
        return json.loads(response.choices[0].message.content)

simulator_service = SimulatorService()
