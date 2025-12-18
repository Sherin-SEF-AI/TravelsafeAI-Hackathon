"""
TravelSafe AI - Conversational Cultural Q&A

LLM-powered cultural guidance with context grounding.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import logging
import os

from ..search.semantic import CulturalSearchService
from ..models.schema import SeverityLevel

logger = logging.getLogger(__name__)


class CulturalQAService:
    """
    Conversational Q&A interface for cultural questions.
    
    Uses semantic search to retrieve relevant content,
    then LLM to generate contextual responses.
    """
    
    def __init__(self, search_service: CulturalSearchService):
        self.search = search_service
        self._llm_client = None
        self._init_llm()
        
        # Interaction logging
        self._interactions: List[Dict] = []
    
    def _init_llm(self):
        """Initialize LLM client."""
        # Try different providers
        if os.environ.get("OPENAI_API_KEY"):
            try:
                import openai
                self._llm_client = openai.OpenAI()
                self._llm_provider = "openai"
                logger.info("Initialized OpenAI for cultural Q&A")
                return
            except Exception as e:
                logger.warning(f"OpenAI init failed: {e}")
        
        if os.environ.get("GOOGLE_API_KEY"):
            try:
                import google.generativeai as genai
                genai.configure()
                self._llm_client = genai.GenerativeModel('gemini-pro')
                self._llm_provider = "google"
                logger.info("Initialized Google Gemini for cultural Q&A")
                return
            except Exception as e:
                logger.warning(f"Gemini init failed: {e}")
        
        # Fallback to template-based responses
        self._llm_provider = "template"
        logger.info("Using template-based cultural Q&A (no LLM configured)")
    
    async def ask(
        self,
        question: str,
        country_code: Optional[str] = None,
        user_context: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """
        Answer a cultural question.
        
        Args:
            question: User's natural language question
            country_code: Country context if known
            user_context: Additional context (home country, trip purpose, etc.)
            
        Returns:
            Answer with citations and severity indicators
        """
        # Retrieve relevant content
        search_results = await self.search.search(
            query=question,
            country_code=country_code,
            max_results=5
        )
        
        if not search_results:
            return {
                "answer": "I don't have specific cultural guidance for this question. Please consult local tourism resources or your embassy for accurate information.",
                "confidence": "low",
                "citations": [],
                "severity": None
            }
        
        # Extract context from search results
        context_docs = []
        citations = []
        max_severity = SeverityLevel.INFORMATIONAL
        
        for result in search_results:
            content = result["content"]
            context_docs.append({
                "title": content["title"],
                "content": content["content"],
                "severity": content["severity"],
                "source_type": content["source_type"]
            })
            
            citations.append({
                "title": content["title"],
                "relevance": result["relevance_score"],
                "source_type": content["source_type"]
            })
            
            # Track highest severity
            result_severity = SeverityLevel(content["severity"])
            if self._severity_level(result_severity) > self._severity_level(max_severity):
                max_severity = result_severity
        
        # Generate response
        if self._llm_provider == "template":
            answer = self._template_response(question, context_docs)
        else:
            answer = await self._llm_response(question, context_docs, user_context)
        
        # Log interaction
        self._log_interaction(question, country_code, search_results, answer)
        
        return {
            "answer": answer,
            "confidence": "high" if search_results[0]["relevance_score"] > 0.7 else "medium",
            "citations": citations,
            "severity": max_severity.value,
            "severity_warning": self._severity_warning(max_severity),
            "country_code": country_code
        }
    
    async def _llm_response(
        self,
        question: str,
        context_docs: List[Dict],
        user_context: Optional[Dict]
    ) -> str:
        """Generate LLM response with retrieved context."""
        
        # Build context string
        context_text = "\n\n".join([
            f"**{doc['title']}** (Severity: {doc['severity']})\n{doc['content']}"
            for doc in context_docs
        ])
        
        # Build prompt
        prompt = f"""You are a cultural advisor helping travelers understand local customs and safety.

CULTURAL INFORMATION:
{context_text}

USER QUESTION: {question}

INSTRUCTIONS:
1. Provide a direct, helpful answer grounded in the provided cultural information
2. If the information mentions any DANGER or WARNING level concerns, clearly highlight them
3. Be specific and actionable
4. If the information may be incomplete, advise the user to verify with local sources
5. Keep the response concise but comprehensive

{"USER CONTEXT: " + str(user_context) if user_context else ""}

RESPONSE:"""
        
        try:
            if self._llm_provider == "openai":
                response = self._llm_client.chat.completions.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=500,
                    temperature=0.7
                )
                return response.choices[0].message.content
            
            elif self._llm_provider == "google":
                response = self._llm_client.generate_content(prompt)
                return response.text
                
        except Exception as e:
            logger.error(f"LLM generation error: {e}")
            return self._template_response(question, context_docs)
    
    def _template_response(
        self,
        question: str,
        context_docs: List[Dict]
    ) -> str:
        """Generate template-based response without LLM."""
        
        if not context_docs:
            return "I couldn't find specific information about this topic."
        
        # Use the most relevant document
        primary = context_docs[0]
        
        response_parts = []
        
        # Add severity warning if applicable
        if primary["severity"] in ["danger", "warning"]:
            response_parts.append(f"⚠️ **{primary['severity'].upper()}**: This is an important safety consideration.\n")
        
        # Add title and summary
        response_parts.append(f"**{primary['title']}**\n")
        
        # Add content (truncated)
        content = primary["content"]
        if len(content) > 800:
            # Find a good breaking point
            content = content[:800].rsplit("\n", 1)[0] + "\n\n*[See full guidance for more details]*"
        
        response_parts.append(content)
        
        # Add source info
        if primary["source_type"] == "official":
            response_parts.append("\n\n*Source: Official government/tourism guidance*")
        
        return "\n".join(response_parts)
    
    def _severity_level(self, severity: SeverityLevel) -> int:
        """Convert severity to numeric for comparison."""
        return {
            SeverityLevel.INFORMATIONAL: 1,
            SeverityLevel.ADVISORY: 2,
            SeverityLevel.WARNING: 3,
            SeverityLevel.DANGER: 4
        }.get(severity, 0)
    
    def _severity_warning(self, severity: SeverityLevel) -> Optional[str]:
        """Get user-facing severity warning."""
        warnings = {
            SeverityLevel.DANGER: "⚠️ This involves serious legal or safety risks. Please take this information very seriously.",
            SeverityLevel.WARNING: "⚠️ Be aware that violating these norms could have significant consequences.",
            SeverityLevel.ADVISORY: "ℹ️ Following these guidelines will help you have a better experience.",
            SeverityLevel.INFORMATIONAL: None
        }
        return warnings.get(severity)
    
    def _log_interaction(
        self,
        question: str,
        country_code: Optional[str],
        results: List[Dict],
        answer: str
    ):
        """Log interaction for quality monitoring."""
        self._interactions.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "question": question,
            "country_code": country_code,
            "result_count": len(results),
            "top_relevance": results[0]["relevance_score"] if results else 0,
            "answer_length": len(answer)
        })
        
        # Keep only last 1000
        if len(self._interactions) > 1000:
            self._interactions = self._interactions[-1000:]
    
    def get_interaction_stats(self) -> Dict[str, Any]:
        """Get Q&A interaction statistics."""
        if not self._interactions:
            return {"total": 0}
        
        total = len(self._interactions)
        avg_relevance = sum(i["top_relevance"] for i in self._interactions) / total
        
        return {
            "total": total,
            "average_top_relevance": round(avg_relevance, 3),
            "llm_provider": self._llm_provider
        }
