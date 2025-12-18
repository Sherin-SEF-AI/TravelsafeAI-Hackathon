"""
TravelSafe AI - AI Chat API v1

Conversational AI endpoints for safety queries.
"""

from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

from app.ai import (
    conversation_service,
    context_builder,
    response_generator,
    vision_service,
)

router = APIRouter(prefix="/ai", tags=["AI Chat"])


# ============ Request/Response Models ============

class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    conversation_id: Optional[str] = None


class ChatResponse(BaseModel):
    conversation_id: str
    message: str
    sources: List[dict]
    topic: Optional[str] = None


class ConversationSummary(BaseModel):
    id: str
    topic: Optional[str]
    message_count: int
    created_at: str
    updated_at: str


class FeedbackRequest(BaseModel):
    conversation_id: str
    message_index: int
    helpful: bool
    feedback_text: Optional[str] = None


# ============ Chat Endpoints ============

@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    user_id: str = Query(default="demo-user"),
):
    """
    Send a message to the AI safety assistant.
    
    If conversation_id is provided, continues that conversation.
    Otherwise, starts a new conversation.
    """
    # Get or create conversation
    if request.conversation_id:
        conversation = conversation_service.get_conversation(request.conversation_id)
        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        conversation = conversation_service.create_conversation(user_id)
    
    # Add user message
    conversation_service.add_user_message(conversation.id, request.message)
    
    # Build context
    user_context = {}
    if conversation.entities:
        user_context = conversation.entities
    
    context = await context_builder.build_context(request.message, user_context)
    
    # Update conversation entities
    if context.destination:
        conversation_service.update_entities(conversation.id, {"destination": context.destination})
    
    # Get conversation history
    history = conversation.get_messages_for_context(max_messages=6)
    
    # Generate response
    result = await response_generator.generate(
        query=request.message,
        context=context,
        conversation_history=history[:-1],  # Exclude the just-added user message
    )
    
    # Add assistant message
    conversation_service.add_assistant_message(
        conversation.id,
        result.content,
        sources=result.sources,
        metadata={"tokens": result.tokens_used, "model": result.model}
    )
    
    # Update conversation topic if detected
    if context.destination and not conversation.topic:
        conversation.topic = f"Safety in {context.destination}"
    
    return ChatResponse(
        conversation_id=conversation.id,
        message=result.content,
        sources=result.sources,
        topic=context.topic,
    )


@router.get("/conversations", response_model=List[ConversationSummary])
async def list_conversations(
    user_id: str = Query(default="demo-user"),
    limit: int = Query(default=10, ge=1, le=50),
):
    """Get recent conversations for a user."""
    conversations = conversation_service.get_user_conversations(user_id, limit)
    
    return [
        ConversationSummary(
            id=c.id,
            topic=c.topic,
            message_count=len(c.messages),
            created_at=c.created_at.isoformat(),
            updated_at=c.updated_at.isoformat(),
        )
        for c in conversations
    ]


@router.get("/conversations/{conversation_id}")
async def get_conversation(conversation_id: str):
    """Get a conversation with all messages."""
    conversation = conversation_service.get_conversation(conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    return {
        "id": conversation.id,
        "topic": conversation.topic,
        "created_at": conversation.created_at.isoformat(),
        "messages": [
            {
                "role": m.role,
                "content": m.content,
                "timestamp": m.timestamp.isoformat(),
                "metadata": m.metadata,
            }
            for m in conversation.messages
        ],
    }


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """Delete a conversation."""
    success = conversation_service.delete_conversation(conversation_id)
    if not success:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    return {"message": "Conversation deleted"}


@router.post("/feedback")
async def submit_feedback(request: FeedbackRequest):
    """Submit feedback on an AI response."""
    conversation = conversation_service.get_conversation(request.conversation_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    
    if request.message_index >= len(conversation.messages):
        raise HTTPException(status_code=400, detail="Invalid message index")
    
    # Store feedback (would go to analytics in production)
    message = conversation.messages[request.message_index]
    message.metadata["feedback"] = {
        "helpful": request.helpful,
        "text": request.feedback_text,
        "submitted_at": datetime.utcnow().isoformat(),
    }
    
    return {"message": "Feedback received. Thank you!"}


# ============ Quick Query Endpoints ============

@router.get("/safety-summary")
async def get_safety_summary(
    destination: str = Query(..., min_length=2),
):
    """Get a quick safety summary for a destination."""
    query = f"Is {destination} safe to travel to right now?"
    
    context = await context_builder.build_context(query, {"destination": destination})
    result = await response_generator.generate(query, context)
    
    return {
        "destination": destination,
        "summary": result.content,
        "safety_score": context.safety_score,
        "sources": result.sources,
    }


@router.get("/trip-analysis")
async def analyze_trip(
    destinations: str = Query(..., description="Comma-separated destinations"),
    start_date: Optional[str] = Query(default=None),
    end_date: Optional[str] = Query(default=None),
):
    """Analyze safety for a multi-destination trip."""
    dest_list = [d.strip() for d in destinations.split(",")]
    
    analyses = []
    for dest in dest_list:
        context = await context_builder.build_context(
            f"Safety analysis for {dest}",
            {"destination": dest}
        )
        analyses.append({
            "destination": dest,
            "safety_score": context.safety_score,
            "advisories": context.advisories,
        })
    
    # Calculate overall trip risk
    scores = [a["safety_score"]["overall"] for a in analyses if a["safety_score"]]
    avg_score = sum(scores) / len(scores) if scores else 0
    
    return {
        "destinations": dest_list,
        "analyses": analyses,
        "overall_score": round(avg_score),
        "recommendation": "Exercise normal precautions" if avg_score >= 70 else "Exercise increased caution",
    }


# ============ Vision Endpoints ============

class VisionRequest(BaseModel):
    image: str = Field(..., description="Base64 encoded image string")

@router.post("/vision")
async def analyze_vision(request: VisionRequest):
    """
    Analyze an uploaded image for safety risks using Computer Vision.
    Returns a safety score and observations.
    """
    try:
        result = await vision_service.analyze_safety(request.image)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

