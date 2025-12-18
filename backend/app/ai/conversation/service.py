"""
AI Conversation Service.
Manages conversation sessions, history, and context.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import uuid
import json


@dataclass
class Message:
    """A single message in a conversation."""
    role: str  # 'user', 'assistant', 'system'
    content: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    metadata: dict = field(default_factory=dict)


@dataclass
class Conversation:
    """A conversation session."""
    id: str
    user_id: str
    messages: list[Message] = field(default_factory=list)
    
    # Metadata
    topic: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    # Context tracking
    entities: dict = field(default_factory=dict)  # Extracted entities (locations, dates, etc.)
    
    def add_message(self, role: str, content: str, metadata: Optional[dict] = None) -> Message:
        """Add a message to the conversation."""
        message = Message(
            role=role,
            content=content,
            metadata=metadata or {}
        )
        self.messages.append(message)
        self.updated_at = datetime.utcnow()
        return message
    
    def get_messages_for_context(self, max_messages: int = 10) -> list[dict]:
        """Get recent messages formatted for LLM context."""
        recent = self.messages[-max_messages:]
        return [
            {"role": m.role, "content": m.content}
            for m in recent
            if m.role in ("user", "assistant")  # Exclude system messages from history
        ]
    
    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "user_id": self.user_id,
            "topic": self.topic,
            "message_count": len(self.messages),
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }


class ConversationService:
    """Service for managing conversations."""
    
    def __init__(self):
        # In-memory storage (would use Redis/DB in production)
        self.conversations: dict[str, Conversation] = {}
        self.user_conversations: dict[str, list[str]] = {}  # user_id -> conversation_ids
    
    def create_conversation(self, user_id: str, topic: Optional[str] = None) -> Conversation:
        """Create a new conversation."""
        conversation = Conversation(
            id=str(uuid.uuid4()),
            user_id=user_id,
            topic=topic,
        )
        
        self.conversations[conversation.id] = conversation
        
        if user_id not in self.user_conversations:
            self.user_conversations[user_id] = []
        self.user_conversations[user_id].append(conversation.id)
        
        return conversation
    
    def get_conversation(self, conversation_id: str) -> Optional[Conversation]:
        """Get a conversation by ID."""
        return self.conversations.get(conversation_id)
    
    def get_user_conversations(self, user_id: str, limit: int = 10) -> list[Conversation]:
        """Get recent conversations for a user."""
        conv_ids = self.user_conversations.get(user_id, [])
        conversations = [
            self.conversations[cid]
            for cid in conv_ids[-limit:]
            if cid in self.conversations
        ]
        return sorted(conversations, key=lambda c: c.updated_at, reverse=True)
    
    def add_user_message(
        self, 
        conversation_id: str, 
        content: str,
        metadata: Optional[dict] = None
    ) -> Optional[Message]:
        """Add a user message to a conversation."""
        conversation = self.get_conversation(conversation_id)
        if not conversation:
            return None
        
        return conversation.add_message("user", content, metadata)
    
    def add_assistant_message(
        self,
        conversation_id: str,
        content: str,
        sources: Optional[list[dict]] = None,
        metadata: Optional[dict] = None
    ) -> Optional[Message]:
        """Add an assistant message to a conversation."""
        conversation = self.get_conversation(conversation_id)
        if not conversation:
            return None
        
        meta = metadata or {}
        if sources:
            meta["sources"] = sources
        
        return conversation.add_message("assistant", content, meta)
    
    def update_entities(self, conversation_id: str, entities: dict) -> None:
        """Update extracted entities for context tracking."""
        conversation = self.get_conversation(conversation_id)
        if conversation:
            conversation.entities.update(entities)
    
    def get_conversation_summary(self, conversation_id: str) -> str:
        """Generate a summary of the conversation for context."""
        conversation = self.get_conversation(conversation_id)
        if not conversation:
            return ""
        
        # Simple summary: list of topics discussed
        topics = []
        for msg in conversation.messages:
            if msg.role == "user":
                # Extract key phrases (simplified)
                words = msg.content.lower().split()
                for keyword in ["safety", "travel", "destination", "emergency", "culture"]:
                    if keyword in words:
                        topics.append(keyword)
        
        if conversation.entities:
            if "destination" in conversation.entities:
                topics.append(f"destination: {conversation.entities['destination']}")
        
        return f"Topics discussed: {', '.join(set(topics))}" if topics else ""
    
    def delete_conversation(self, conversation_id: str) -> bool:
        """Delete a conversation."""
        conversation = self.conversations.pop(conversation_id, None)
        if conversation:
            user_convs = self.user_conversations.get(conversation.user_id, [])
            if conversation_id in user_convs:
                user_convs.remove(conversation_id)
            return True
        return False


# Global service instance
conversation_service = ConversationService()
