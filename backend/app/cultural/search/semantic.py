"""
TravelSafe AI - Cultural Semantic Search

Semantic and keyword search for cultural content.
"""

from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import logging
import re

from ..models.schema import CulturalContent, SeverityLevel
from .embeddings import ContentEmbeddingService

logger = logging.getLogger(__name__)


# Similarity threshold for confident results
SIMILARITY_THRESHOLD = 0.6
LOW_CONFIDENCE_THRESHOLD = 0.4


class CulturalSearchService:
    """
    Semantic and keyword search for cultural content.
    
    Features:
    - Vector similarity search
    - Keyword fallback
    - Post-retrieval filtering
    - Severity-based ranking
    """
    
    def __init__(self):
        self.embedding_service = ContentEmbeddingService()
        
        # In-memory content store (would be database in production)
        self._content: Dict[str, CulturalContent] = {}
        self._keywords: Dict[str, List[str]] = {}  # content_id -> keywords
        
        # Query logging for gap analysis
        self._poor_result_queries: List[Dict] = []
    
    async def index_content(self, content: CulturalContent):
        """Index content for search."""
        self._content[content.id] = content
        
        # Generate keywords
        keywords = self._extract_keywords(content)
        self._keywords[content.id] = keywords
        
        # Index in vector store
        await self.embedding_service.index_content(
            content_id=content.id,
            title=content.title,
            content=content.content,
            country_code=content.country_code,
            topic_key=content.topic_key,
            severity=content.severity.value
        )
    
    async def search(
        self,
        query: str,
        country_code: Optional[str] = None,
        region_code: Optional[str] = None,
        topic_key: Optional[str] = None,
        max_results: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Search for cultural content.
        
        Args:
            query: Natural language query
            country_code: Filter by country
            region_code: Filter by region
            topic_key: Filter by topic
            max_results: Maximum results to return
            
        Returns:
            List of results with content and relevance scores
        """
        # First, try semantic search
        semantic_results = await self.embedding_service.search(
            query=query,
            country_code=country_code,
            topic_key=topic_key,
            top_k=max_results * 2
        )
        
        # Check confidence
        high_confidence = [r for r in semantic_results if r["score"] >= SIMILARITY_THRESHOLD]
        
        if len(high_confidence) < max_results:
            # Fall back to keyword search
            keyword_results = await self._keyword_search(
                query=query,
                country_code=country_code,
                topic_key=topic_key
            )
            
            # Combine results
            semantic_results = self._combine_results(semantic_results, keyword_results)
        
        # Log poor results for gap analysis
        if not semantic_results or (semantic_results and semantic_results[0]["score"] < LOW_CONFIDENCE_THRESHOLD):
            self._log_poor_query(query, country_code)
        
        # Get full content and apply post-filtering
        final_results = []
        seen_content = set()
        
        for result in semantic_results:
            content_id = result["content_id"]
            
            if content_id in seen_content:
                continue
            seen_content.add(content_id)
            
            content = self._content.get(content_id)
            if not content:
                continue
            
            # Apply region filter
            if region_code and content.region_code and content.region_code != region_code:
                continue
            
            final_results.append({
                "content": content.to_dict(),
                "relevance_score": result["score"],
                "match_type": "semantic" if result["score"] >= SIMILARITY_THRESHOLD else "combined"
            })
        
        # Sort by severity (higher = more important) then relevance
        severity_order = {
            SeverityLevel.DANGER: 4,
            SeverityLevel.WARNING: 3,
            SeverityLevel.ADVISORY: 2,
            SeverityLevel.INFORMATIONAL: 1
        }
        
        final_results.sort(
            key=lambda x: (
                severity_order.get(SeverityLevel(x["content"]["severity"]), 0),
                x["relevance_score"]
            ),
            reverse=True
        )
        
        return final_results[:max_results]
    
    async def _keyword_search(
        self,
        query: str,
        country_code: Optional[str] = None,
        topic_key: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Fallback keyword search."""
        
        # Extract query keywords
        query_keywords = set(self._tokenize(query.lower()))
        
        results = []
        
        for content_id, keywords in self._keywords.items():
            content = self._content.get(content_id)
            if not content:
                continue
            
            # Apply filters
            if country_code and content.country_code != country_code:
                continue
            if topic_key and content.topic_key != topic_key:
                continue
            
            # Calculate keyword match score
            content_keywords = set(k.lower() for k in keywords)
            matches = query_keywords & content_keywords
            
            if matches:
                score = len(matches) / max(len(query_keywords), 1)
                results.append({
                    "content_id": content_id,
                    "score": score * 0.8,  # Scale down keyword matches
                    "metadata": {"match_type": "keyword"}
                })
        
        results.sort(key=lambda x: x["score"], reverse=True)
        return results
    
    def _combine_results(
        self,
        semantic: List[Dict],
        keyword: List[Dict]
    ) -> List[Dict]:
        """Combine semantic and keyword results."""
        
        combined = {}
        
        for result in semantic:
            content_id = result["content_id"]
            combined[content_id] = result
        
        for result in keyword:
            content_id = result["content_id"]
            if content_id in combined:
                # Boost score if found in both
                combined[content_id]["score"] = min(1.0, combined[content_id]["score"] + 0.1)
            else:
                combined[content_id] = result
        
        results = list(combined.values())
        results.sort(key=lambda x: x["score"], reverse=True)
        
        return results
    
    def _extract_keywords(self, content: CulturalContent) -> List[str]:
        """Extract keywords from content."""
        text = f"{content.title} {content.summary} {content.content}"
        
        # Simple keyword extraction
        keywords = []
        
        # Add topic-specific keywords
        keywords.append(content.topic_key)
        keywords.append(content.country_code)
        
        # Extract significant words
        words = self._tokenize(text)
        
        # Filter common words and add significant ones
        stopwords = {"the", "a", "an", "is", "are", "was", "were", "be", "been", 
                    "being", "have", "has", "had", "do", "does", "did", "will",
                    "would", "could", "should", "may", "might", "must", "and",
                    "or", "but", "if", "then", "when", "where", "what", "which",
                    "who", "whom", "this", "that", "these", "those", "to", "of",
                    "in", "for", "on", "with", "at", "by", "from", "as", "into"}
        
        for word in words:
            if len(word) > 3 and word.lower() not in stopwords:
                keywords.append(word.lower())
        
        return list(set(keywords))
    
    def _tokenize(self, text: str) -> List[str]:
        """Tokenize text into words."""
        return re.findall(r'\b\w+\b', text.lower())
    
    def _log_poor_query(self, query: str, country_code: Optional[str]):
        """Log queries with poor results for gap analysis."""
        self._poor_result_queries.append({
            "query": query,
            "country_code": country_code,
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        # Keep only last 1000
        if len(self._poor_result_queries) > 1000:
            self._poor_result_queries = self._poor_result_queries[-1000:]
    
    def get_content_gaps(self) -> List[Dict]:
        """Get queries that had poor results (content gaps)."""
        return self._poor_result_queries[-100:]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get search statistics."""
        return {
            "indexed_content": len(self._content),
            "poor_result_queries": len(self._poor_result_queries),
            "embedding_stats": self.embedding_service.get_stats()
        }
