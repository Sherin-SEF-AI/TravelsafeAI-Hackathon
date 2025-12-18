"""
TravelSafe AI - Chat API v1

AI-powered chat with streaming support.
"""

from fastapi import APIRouter, Query
from fastapi.responses import StreamingResponse
from datetime import datetime, timezone

from app.schemas import ChatRequest, ChatResponse
from app.services.chat.assistant import SafetyAssistant

router = APIRouter()
assistant = SafetyAssistant()


@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Send a message to the AI safety assistant.
    
    The assistant uses RAG (Retrieval-Augmented Generation) to provide
    context-aware responses based on safety and cultural data.
    """
    result = await assistant.chat(
        message=request.message,
        user_id=request.user_id or "anonymous",
        location=request.location,
        country_code=request.country_code
    )
    
    return ChatResponse(
        response=result.get("response", ""),
        context_used=result.get("context_used", False),
        is_emergency=result.get("is_emergency", False),
        timestamp=datetime.fromisoformat(result["timestamp"]) if result.get("timestamp") else datetime.now(timezone.utc)
    )


@router.post("/stream")
async def chat_stream(request: ChatRequest):
    """
    Stream chat response for real-time UI updates.
    
    Returns Server-Sent Events for progressive response rendering.
    """
    async def generate():
        async for chunk in assistant.chat_stream(
            message=request.message,
            user_id=request.user_id or "anonymous",
            location=request.location,
            country_code=request.country_code
        ):
            yield f"data: {chunk}\n\n"
        yield "data: [DONE]\n\n"
    
    return StreamingResponse(
        generate(),
        media_type="text/event-stream"
    )


@router.post("/emergency")
async def handle_emergency(request: ChatRequest):
    """
    Handle emergency-related queries with priority.
    
    Provides immediate emergency information and AI guidance.
    """
    result = await assistant.handle_emergency_query(
        message=request.message,
        location=request.location,
        country_code=request.country_code
    )
    
    return result


@router.get("/history/{user_id}")
async def get_chat_history(user_id: str, limit: int = Query(20, ge=1, le=100)):
    """Get conversation history for a user."""
    history = assistant.get_conversation_history(user_id)
    return {"messages": history[-limit:] if len(history) > limit else history}


@router.delete("/history/{user_id}")
async def clear_chat_history(user_id: str):
    """Clear conversation history for a user."""
    assistant.clear_conversation(user_id)
    return {"success": True, "message": "Conversation history cleared"}
