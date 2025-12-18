"""
TravelSafe AI - API v1 Router

Versioned API with all endpoints.
"""

from fastapi import APIRouter

from app.api.v1 import (
    safety, alerts, cultural, chat, trips, emergency, 
    users, advisories, incidents, health, environment, scoring, scoring_ws,
    visa
)

api_router = APIRouter(prefix="/api/v1")

# Include all routers
api_router.include_router(users.router, prefix="/users", tags=["Users"])
api_router.include_router(safety.router, prefix="/safety", tags=["Safety"])
api_router.include_router(alerts.router, prefix="/alerts", tags=["Alerts"])
api_router.include_router(cultural.router, prefix="/cultural", tags=["Cultural"])
api_router.include_router(chat.router, prefix="/chat", tags=["Chat"])
api_router.include_router(trips.router, prefix="/trips", tags=["Trips"])
api_router.include_router(emergency.router, prefix="/emergency", tags=["Emergency"])
api_router.include_router(advisories.router, prefix="/advisories", tags=["Government Advisories"])
api_router.include_router(incidents.router, prefix="/incidents", tags=["Incidents & Crime"])
api_router.include_router(health.router, prefix="/health", tags=["Health Intelligence"])
api_router.include_router(environment.router, prefix="/environment", tags=["Environmental Hazards"])
api_router.include_router(scoring.router, prefix="/scoring", tags=["Safety Scoring"])
api_router.include_router(scoring_ws.router, prefix="/scoring", tags=["Real-Time Scoring"])
api_router.include_router(visa.router, prefix="/visa", tags=["Visa & Immigration"])



