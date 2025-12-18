
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from app.services.guardian.service import guardian_service
import asyncio

router = APIRouter()

@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await guardian_service.connect(websocket)
    try:
        # Start monitoring loop when client connects (for this demo)
        # In a real app, this might be a background worker sharing state
        monitor_task = asyncio.create_task(guardian_service.start_monitoring())
        
        while True:
            # Keep keeping connection alive, maybe wait for user configuration
            data = await websocket.receive_text() 
            # If user sends "STOP", we could stop, etc.
            
    except WebSocketDisconnect:
        guardian_service.disconnect(websocket)
        monitor_task.cancel()
    except Exception as e:
        print(f"Guardian WS Error: {e}")
        guardian_service.disconnect(websocket)
