"""
AI Chat API Endpoints

Conversational interface for safety queries using Gemini.
"""

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import json

from app.services.chat.assistant import SafetyAssistant

router = APIRouter()
assistant = SafetyAssistant()


class ChatMessage(BaseModel):
    """Chat message model."""
    role: str  # user, assistant
    content: str
    timestamp: Optional[datetime] = None


class ChatRequest(BaseModel):
    """Chat request model."""
    message: str
    conversation_id: Optional[str] = None
    location: Optional[dict] = None  # {lat, lng, country}
    context: Optional[dict] = None  # Additional context


class ChatResponse(BaseModel):
    """Chat response model."""
    conversation_id: str
    response: str
    sources: List[dict]
    suggested_actions: List[str]
    safety_data: Optional[dict] = None


@router.post("/")
async def chat(request: ChatRequest) -> ChatResponse:
    """
    Send a message to the AI safety assistant.
    
    The assistant uses RAG to ground responses in real safety data.
    """
    try:
        result = await assistant.chat(
            message=request.message,
            conversation_id=request.conversation_id,
            location=request.location,
            context=request.context
        )
        return ChatResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stream")
async def chat_stream(request: ChatRequest):
    """
    Stream a response from the AI assistant.
    
    Uses server-sent events for real-time streaming.
    """
    async def generate():
        try:
            async for chunk in assistant.chat_stream(
                message=request.message,
                conversation_id=request.conversation_id,
                location=request.location,
                context=request.context
            ):
                yield f"data: {json.dumps(chunk)}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream"
    )


@router.get("/history/{conversation_id}")
async def get_chat_history(conversation_id: str) -> List[ChatMessage]:
    """Get conversation history."""
    history = await assistant.get_history(conversation_id)
    return [ChatMessage(**m) for m in history]


@router.delete("/history/{conversation_id}")
async def clear_chat_history(conversation_id: str):
    """Clear conversation history."""
    await assistant.clear_history(conversation_id)
    return {"status": "cleared"}


@router.post("/emergency")
async def emergency_query(
    message: str,
    lat: Optional[float] = None,
    lng: Optional[float] = None
):
    """
    Handle emergency queries with immediate response.
    
    Optimized for fragmented, panicked queries like "help attacked".
    Returns immediate actionable guidance.
    """
    result = await assistant.emergency_response(
        message=message,
        latitude=lat,
        longitude=lng
    )
    return {
        "response": result["response"],
        "emergency_numbers": result.get("emergency_numbers"),
        "nearest_help": result.get("nearest_help"),
        "immediate_actions": result.get("immediate_actions", [])
    }
