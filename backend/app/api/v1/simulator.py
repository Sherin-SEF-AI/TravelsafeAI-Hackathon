
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from app.services.simulator.service import simulator_service

router = APIRouter()

class StartRequest(BaseModel):
    topic: str = "random"

class ActRequest(BaseModel):
    scenario: str
    action: str

@router.post("/start")
async def start_scenario(req: StartRequest):
    return await simulator_service.start_scenario(req.topic)

@router.post("/act")
async def evaluate_action(req: ActRequest):
    return await simulator_service.evaluate_action(req.scenario, req.action)
