"""
TravelSafe AI - Enterprise Backend

Production-ready FastAPI application with:
- Versioned API (v1)
- JWT Authentication
- Real-time WebSocket alerts
- Celery background workers
- PostgreSQL with PostGIS
- Redis caching
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from app.core.config import settings
from app.api.v1 import api_router
from app.api.v1 import ai as ai_router
from app.api import health, safety, cultural, alerts, trips, chat, emergency
from app.api.v1 import external as external_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management."""
    logger.info("🚀 Starting TravelSafe AI Enterprise Backend...")
    logger.info(f"📍 Environment: {settings.environment}")
    logger.info(f"📍 Debug: {settings.debug}")
    yield
    logger.info("👋 Shutting down TravelSafe AI...")


# Create FastAPI application
app = FastAPI(
    title="TravelSafe AI",
    description="""
    **Enterprise Travel Safety Intelligence Platform**
    
    Real-time, AI-powered safety intelligence for global travelers.
    
    ## Features
    
    - 🛡️ **Safety Scoring** - Multi-factor safety analysis for any location
    - 🚨 **Real-time Alerts** - Live news and incident monitoring
    - 🌍 **Cultural Intelligence** - Country-specific guidance and AI queries
    - 💬 **AI Chat Assistant** - GPT-4 powered safety advisor
    - ✈️ **Trip Planning** - Safety briefings and smart packing
    - 🆘 **Emergency Features** - Panic button, check-ins, SOS
    - 🌐 **External APIs** - Weather, flights, news, currency, and more
    
    ## API Versions
    
    - `/api/v1/*` - Current stable API (recommended)
    - `/api/*` - Legacy endpoints (deprecated)
    """,
    version="2.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include versioned API v1
app.include_router(api_router, tags=["v1"])

# Include AI router
app.include_router(ai_router.router, prefix="/api/v1", tags=["AI Chat"])

# Include Guardian router
from app.api.v1 import guardian as guardian_router
app.include_router(guardian_router.router, prefix="/api/v1/guardian", tags=["Guardian AI"])

# Include Simulator router
from app.api.v1 import simulator as simulator_router
app.include_router(simulator_router.router, prefix="/api/v1/simulator", tags=["Simulator AI"])

# Include External APIs router
app.include_router(external_router.router, prefix="/api/v1", tags=["External APIs"])

# Include Emergency Hotline router
from app.api.v1 import emergency_hotline as hotline_router
app.include_router(hotline_router.router, prefix="/api/v1", tags=["Emergency Hotline"])

# Include Scam Database router
from app.api.v1 import scams as scams_router
app.include_router(scams_router.router, prefix="/api/v1", tags=["Scam Database"])

# Include Geofence router
from app.api.v1 import geofence as geofence_router
app.include_router(geofence_router.router, prefix="/api/v1", tags=["Geofence Alerts"])

# Include legacy routes (for backward compatibility)
app.include_router(health.router, prefix="/api", tags=["Health"])
app.include_router(safety.router, prefix="/api/safety", tags=["Safety (Legacy)"])
app.include_router(cultural.router, prefix="/api/cultural", tags=["Cultural (Legacy)"])
app.include_router(alerts.router, prefix="/api/alerts", tags=["Alerts (Legacy)"])
app.include_router(trips.router, prefix="/api/trips", tags=["Trips (Legacy)"])
app.include_router(chat.router, prefix="/api/chat", tags=["Chat (Legacy)"])
app.include_router(emergency.router, prefix="/api/emergency", tags=["Emergency (Legacy)"])


@app.get("/", tags=["Root"])
async def root():
    """Root endpoint with API information."""
    return {
        "service": "TravelSafe AI",
        "version": "2.0.0",
        "status": "operational",
        "docs": "/docs",
        "api": {
            "v1": "/api/v1",
            "legacy": "/api"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )
