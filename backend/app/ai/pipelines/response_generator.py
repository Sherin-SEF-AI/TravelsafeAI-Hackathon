"""
LLM Response Generator.
Handles prompt construction and LLM API calls using OpenAI.
"""

import os
import httpx
from typing import Optional, AsyncGenerator
from dataclasses import dataclass

from .context_builder import QueryContext


@dataclass
class GenerationResult:
    """Result of LLM generation."""
    content: str
    sources: list[dict]
    tokens_used: int
    model: str


# System prompts for different query types
SYSTEM_PROMPTS = {
    "safety": """You are TravelSafe AI, an expert travel safety advisor. Your role is to provide accurate, helpful, and balanced safety information for travelers.

Guidelines:
- Base your answers on the provided context data
- Be specific about safety scores, incidents, and advisories
- Provide actionable recommendations
- Acknowledge limitations when data is incomplete
- Never downplay genuine safety concerns
- Include emergency contact information when relevant
- Be culturally sensitive in your responses

Format responses using markdown for readability.""",

    "cultural": """You are TravelSafe AI, a cultural guidance expert. Your role is to help travelers understand local customs, traditions, and cultural norms.

Guidelines:
- Provide accurate cultural information based on the context
- Be respectful and avoid stereotypes
- Explain the reasoning behind customs when possible
- Offer practical tips for cultural integration
- Acknowledge that customs vary within countries
- Include appropriate caveats for sensitive topics

Format responses using markdown for readability.""",

    "general": """You are TravelSafe AI, a comprehensive travel safety and cultural companion. You help travelers make informed decisions about their trips.

Guidelines:
- Provide balanced, helpful information
- Combine safety data with practical travel advice
- Be specific when data is available
- Acknowledge uncertainty when appropriate
- Suggest follow-up questions if clarification is needed

Format responses using markdown for readability.""",
}


class ResponseGenerator:
    """Generates LLM responses for travel queries using OpenAI."""
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4o-mini"):
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self.api_url = "https://api.openai.com/v1/chat/completions"
    
    async def generate(
        self,
        query: str,
        context: QueryContext,
        conversation_history: Optional[list[dict]] = None,
    ) -> GenerationResult:
        """Generate a response for a query with context."""
        
        # Select appropriate system prompt
        system_prompt = SYSTEM_PROMPTS.get(context.topic, SYSTEM_PROMPTS["general"])
        
        # Build messages array with system message
        messages = [{"role": "system", "content": system_prompt}]
        
        # Add conversation history if provided
        if conversation_history:
            messages.extend(conversation_history[-6:])  # Last 6 messages
        
        # Build user message with context
        user_message = self._build_user_message(query, context)
        messages.append({"role": "user", "content": user_message})
        
        # Call LLM API
        if self.api_key:
            content, tokens = await self._call_openai(messages)
        else:
            # Fallback for when no API key is configured
            content = self._generate_fallback_response(query, context)
            tokens = 0
        
        # Extract sources from context
        sources = self._extract_sources(context)
        
        return GenerationResult(
            content=content,
            sources=sources,
            tokens_used=tokens,
            model=self.model if self.api_key else "fallback",
        )
    
    async def generate_stream(
        self,
        query: str,
        context: QueryContext,
        conversation_history: Optional[list[dict]] = None,
    ) -> AsyncGenerator[str, None]:
        """Generate a streaming response."""
        # For streaming, we'd use the OpenAI streaming API
        # For now, yield the full response
        result = await self.generate(query, context, conversation_history)
        yield result.content
    
    def _build_user_message(self, query: str, context: QueryContext) -> str:
        """Build the user message with context."""
        context_str = context.to_context_string()
        
        return f"""Based on the following context, please answer the user's question.

{context_str}

---

User Question: {query}

Please provide a helpful, accurate response based on the context above. If the context doesn't contain enough information to fully answer the question, acknowledge this and provide what information you can."""
    
    async def _call_openai(self, messages: list[dict]) -> tuple[str, int]:
        """Call the OpenAI API."""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.api_url,
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "messages": messages,
                        "max_tokens": 1024,
                        "temperature": 0.7,
                    },
                    timeout=30.0,
                )
                
                if response.status_code == 200:
                    data = response.json()
                    content = data["choices"][0]["message"]["content"]
                    tokens = data.get("usage", {}).get("total_tokens", 0)
                    return content, tokens
                else:
                    # Fall back on error
                    print(f"OpenAI API error: {response.status_code} - {response.text}")
                    return self._generate_fallback_response("", QueryContext(query="")), 0
        except Exception as e:
            print(f"OpenAI API error: {e}")
            return self._generate_fallback_response("", QueryContext(query="")), 0
    
    def _generate_fallback_response(self, query: str, context: QueryContext) -> str:
        """Generate a fallback response when LLM is unavailable."""
        response_parts = ["Here's what I know based on available data:\n"]
        
        if context.destination:
            response_parts.append(f"## {context.destination}\n")
        
        if context.safety_score:
            score = context.safety_score
            emoji = "🟢" if score.get("overall", 0) >= 70 else "🟡" if score.get("overall", 0) >= 50 else "🔴"
            response_parts.append(f"**Safety Score:** {emoji} {score.get('overall', 'N/A')}/100\n")
        
        if context.advisories:
            response_parts.append("**Travel Advisories:**\n")
            for adv in context.advisories:
                response_parts.append(f"- {adv.get('title', 'Advisory available')}\n")
        
        if context.emergency_info:
            response_parts.append(f"\n**Emergency:** {context.emergency_info.get('general', '112')}\n")
        
        response_parts.append("\n*For more detailed information, please check official government travel advisories.*")
        
        return "".join(response_parts)
    
    def _extract_sources(self, context: QueryContext) -> list[dict]:
        """Extract source citations from context."""
        sources = []
        
        if context.advisories:
            for adv in context.advisories:
                sources.append({
                    "type": "advisory",
                    "source": adv.get("source", "Travel Advisory"),
                    "title": adv.get("title", ""),
                })
        
        if context.safety_score:
            sources.append({
                "type": "safety_data",
                "source": "TravelSafe AI",
                "title": f"Safety Score for {context.destination or 'location'}",
            })
        
        return sources


# Global instance
response_generator = ResponseGenerator()

