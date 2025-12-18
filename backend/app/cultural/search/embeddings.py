"""
TravelSafe AI - Vector Embedding System

Generates and stores embeddings for semantic search.
"""

from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, timezone
import logging
import hashlib
import os

logger = logging.getLogger(__name__)


class EmbeddingService:
    """
    Vector embedding service for cultural content.
    
    Supports:
    - OpenAI ada-002
    - Google multilingual embeddings
    - Fallback to local sentence-transformers
    """
    
    def __init__(self, provider: str = "auto"):
        """
        Initialize embedding service.
        
        Args:
            provider: "openai", "google", "local", or "auto"
        """
        self.provider = provider
        self._client = None
        self._model_name = None
        self._dimension = 0
        
        self._initialize_provider()
    
    def _initialize_provider(self):
        """Initialize the embedding provider."""
        if self.provider == "auto":
            # Try providers in order of preference
            if os.environ.get("OPENAI_API_KEY"):
                self._init_openai()
            elif os.environ.get("GOOGLE_API_KEY"):
                self._init_google()
            else:
                self._init_local()
        elif self.provider == "openai":
            self._init_openai()
        elif self.provider == "google":
            self._init_google()
        else:
            self._init_local()
    
    def _init_openai(self):
        """Initialize OpenAI embeddings."""
        try:
            import openai
            self._client = openai.OpenAI()
            self._model_name = "text-embedding-ada-002"
            self._dimension = 1536
            logger.info("Initialized OpenAI embedding provider")
        except Exception as e:
            logger.warning(f"OpenAI init failed: {e}, falling back to local")
            self._init_local()
    
    def _init_google(self):
        """Initialize Google embeddings."""
        try:
            import google.generativeai as genai
            genai.configure()
            self._client = genai
            self._model_name = "models/embedding-001"
            self._dimension = 768
            logger.info("Initialized Google embedding provider")
        except Exception as e:
            logger.warning(f"Google init failed: {e}, falling back to local")
            self._init_local()
    
    def _init_local(self):
        """Initialize local sentence-transformers."""
        try:
            from sentence_transformers import SentenceTransformer
            self._client = SentenceTransformer('all-MiniLM-L6-v2')
            self._model_name = "all-MiniLM-L6-v2"
            self._dimension = 384
            logger.info("Initialized local embedding provider")
        except ImportError:
            logger.warning("sentence-transformers not available, using mock embeddings")
            self._client = None
            self._model_name = "mock"
            self._dimension = 384
    
    async def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for text."""
        if not text:
            return [0.0] * self._dimension
        
        if self._model_name == "mock":
            return self._mock_embedding(text)
        
        try:
            if "ada" in self._model_name:
                return await self._openai_embed(text)
            elif "embedding-001" in self._model_name:
                return await self._google_embed(text)
            else:
                return self._local_embed(text)
        except Exception as e:
            logger.error(f"Embedding generation error: {e}")
            return self._mock_embedding(text)
    
    async def generate_embeddings_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts."""
        embeddings = []
        for text in texts:
            emb = await self.generate_embedding(text)
            embeddings.append(emb)
        return embeddings
    
    async def _openai_embed(self, text: str) -> List[float]:
        """Generate embedding using OpenAI."""
        response = self._client.embeddings.create(
            input=text,
            model=self._model_name
        )
        return response.data[0].embedding
    
    async def _google_embed(self, text: str) -> List[float]:
        """Generate embedding using Google."""
        result = self._client.embed_content(
            model=self._model_name,
            content=text
        )
        return result['embedding']
    
    def _local_embed(self, text: str) -> List[float]:
        """Generate embedding using local model."""
        embedding = self._client.encode(text)
        return embedding.tolist()
    
    def _mock_embedding(self, text: str) -> List[float]:
        """Generate deterministic mock embedding."""
        import hashlib
        hash_bytes = hashlib.sha256(text.encode()).digest()
        # Use hash bytes to seed pseudo-random values
        values = []
        for i in range(self._dimension):
            byte_idx = i % len(hash_bytes)
            values.append((hash_bytes[byte_idx] - 128) / 255.0)
        return values
    
    def get_model_info(self) -> Dict[str, Any]:
        """Get information about current embedding model."""
        return {
            "provider": self.provider,
            "model": self._model_name,
            "dimension": self._dimension
        }


class VectorStore:
    """
    Vector storage and similarity search.
    
    In-memory implementation with production-ready interface
    for swapping to Pinecone, Milvus, or pgvector.
    """
    
    def __init__(self):
        # In-memory storage
        # content_id -> (embedding, metadata)
        self._vectors: Dict[str, Tuple[List[float], Dict]] = {}
    
    async def upsert(
        self,
        content_id: str,
        embedding: List[float],
        metadata: Optional[Dict] = None
    ):
        """Store or update a vector."""
        self._vectors[content_id] = (embedding, metadata or {})
    
    async def upsert_batch(
        self,
        items: List[Tuple[str, List[float], Dict]]
    ):
        """Batch upsert vectors."""
        for content_id, embedding, metadata in items:
            self._vectors[content_id] = (embedding, metadata)
    
    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter_metadata: Optional[Dict] = None
    ) -> List[Tuple[str, float, Dict]]:
        """
        Search for similar vectors.
        
        Returns: List of (content_id, similarity_score, metadata)
        """
        if not self._vectors:
            return []
        
        results = []
        
        for content_id, (embedding, metadata) in self._vectors.items():
            # Apply metadata filter
            if filter_metadata:
                match = True
                for key, value in filter_metadata.items():
                    if metadata.get(key) != value:
                        match = False
                        break
                if not match:
                    continue
            
            # Calculate cosine similarity
            similarity = self._cosine_similarity(query_embedding, embedding)
            results.append((content_id, similarity, metadata))
        
        # Sort by similarity (descending) and return top_k
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:top_k]
    
    async def delete(self, content_id: str):
        """Delete a vector."""
        if content_id in self._vectors:
            del self._vectors[content_id]
    
    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity between two vectors."""
        import math
        
        dot_product = sum(x * y for x, y in zip(a, b))
        magnitude_a = math.sqrt(sum(x * x for x in a))
        magnitude_b = math.sqrt(sum(y * y for y in b))
        
        if magnitude_a == 0 or magnitude_b == 0:
            return 0.0
        
        return dot_product / (magnitude_a * magnitude_b)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get storage statistics."""
        return {
            "total_vectors": len(self._vectors),
            "metadata_keys": list(set(
                key for _, meta in self._vectors.values()
                for key in meta.keys()
            ))
        }


class ContentEmbeddingService:
    """
    Service for generating and managing cultural content embeddings.
    """
    
    def __init__(self):
        self.embedder = EmbeddingService()
        self.vector_store = VectorStore()
    
    async def index_content(
        self,
        content_id: str,
        title: str,
        content: str,
        country_code: str,
        topic_key: str,
        severity: str
    ):
        """Index cultural content with multiple embedding variants."""
        
        # Generate embeddings for different text variants
        variants = [
            ("title", title),
            ("content", content[:2000]),  # Truncate long content
            ("combined", f"{title}\n{content[:1000]}")
        ]
        
        # Generate question forms for better matching
        question_forms = self._generate_question_forms(title, country_code, topic_key)
        for i, question in enumerate(question_forms[:3]):
            variants.append((f"question_{i}", question))
        
        # Store embeddings for each variant
        for variant_name, text in variants:
            embedding = await self.embedder.generate_embedding(text)
            
            await self.vector_store.upsert(
                content_id=f"{content_id}_{variant_name}",
                embedding=embedding,
                metadata={
                    "content_id": content_id,
                    "variant": variant_name,
                    "country_code": country_code,
                    "topic_key": topic_key,
                    "severity": severity,
                    "title": title
                }
            )
        
        logger.debug(f"Indexed content {content_id} with {len(variants)} variants")
    
    async def search(
        self,
        query: str,
        country_code: Optional[str] = None,
        topic_key: Optional[str] = None,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Search for relevant cultural content."""
        
        # Generate query embedding
        query_embedding = await self.embedder.generate_embedding(query)
        
        # Build filter
        filter_metadata = {}
        if country_code:
            filter_metadata["country_code"] = country_code
        if topic_key:
            filter_metadata["topic_key"] = topic_key
        
        # Search
        results = await self.vector_store.search(
            query_embedding=query_embedding,
            top_k=top_k * 3,  # Get more to deduplicate
            filter_metadata=filter_metadata if filter_metadata else None
        )
        
        # Deduplicate by content_id (keep highest scoring variant)
        seen_content = {}
        for content_id, score, metadata in results:
            base_id = metadata.get("content_id", content_id)
            if base_id not in seen_content or score > seen_content[base_id]["score"]:
                seen_content[base_id] = {
                    "content_id": base_id,
                    "score": score,
                    "metadata": metadata
                }
        
        # Return top_k unique results
        unique_results = list(seen_content.values())
        unique_results.sort(key=lambda x: x["score"], reverse=True)
        
        return unique_results[:top_k]
    
    def _generate_question_forms(
        self,
        title: str,
        country_code: str,
        topic_key: str
    ) -> List[str]:
        """Generate question forms for better query matching."""
        
        questions = []
        
        # Generic question templates
        templates = {
            "dress_code": [
                f"What should I wear in {country_code}?",
                f"Can I wear shorts in {country_code}?",
                f"What is the dress code in {country_code}?",
            ],
            "lgbtq_safety": [
                f"Is it safe to be gay in {country_code}?",
                f"LGBTQ+ safety in {country_code}",
                f"Are same-sex relationships legal in {country_code}?",
            ],
            "religious_observance": [
                f"Religious customs in {country_code}",
                f"What should I know about religion in {country_code}?",
            ],
            "photography": [
                f"Can I take photos in {country_code}?",
                f"Photography rules in {country_code}",
            ],
            "substance_regulations": [
                f"Is alcohol legal in {country_code}?",
                f"Drug laws in {country_code}",
            ],
        }
        
        questions.extend(templates.get(topic_key, []))
        questions.append(title)
        
        return questions
    
    def get_stats(self) -> Dict[str, Any]:
        """Get service statistics."""
        return {
            "embedding_model": self.embedder.get_model_info(),
            "vector_store": self.vector_store.get_stats()
        }
