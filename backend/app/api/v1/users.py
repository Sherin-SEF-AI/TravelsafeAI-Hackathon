"""
TravelSafe AI - Users API

Authentication and user management endpoints.
"""

from fastapi import APIRouter, HTTPException, Depends, status
from datetime import datetime, timezone, timedelta
from typing import List
from jose import jwt
from passlib.context import CryptContext
import uuid

from app.core.config import settings
from app.schemas import (
    UserCreate, UserLogin, UserResponse, TokenResponse,
    EmergencyContactCreate, EmergencyContactResponse
)

router = APIRouter()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# In-memory store for demo (use database in production)
users_db = {}
tokens_db = {}


def create_access_token(data: dict, expires_delta: timedelta = None):
    """Create JWT access token."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, settings.secret_key, algorithm=settings.algorithm)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def register_user(user_data: UserCreate):
    """Register a new user."""
    if user_data.email in users_db:
        raise HTTPException(status_code=400, detail="Email already registered")
    
    user_id = str(uuid.uuid4())
    hashed_password = pwd_context.hash(user_data.password)
    
    user = {
        "id": user_id,
        "email": user_data.email,
        "full_name": user_data.full_name,
        "hashed_password": hashed_password,
        "is_active": True,
        "is_premium": False,
        "created_at": datetime.now(timezone.utc),
        "emergency_contacts": []
    }
    
    users_db[user_data.email] = user
    
    return UserResponse(
        id=user_id,
        email=user_data.email,
        full_name=user_data.full_name,
        is_active=True,
        is_premium=False,
        created_at=user["created_at"]
    )


@router.post("/login", response_model=TokenResponse)
async def login(credentials: UserLogin):
    """Authenticate user and return tokens."""
    user = users_db.get(credentials.email)
    
    if not user or not pwd_context.verify(credentials.password, user["hashed_password"]):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    access_token = create_access_token({"sub": user["email"], "user_id": user["id"]})
    refresh_token = create_access_token(
        {"sub": user["email"], "type": "refresh"},
        expires_delta=timedelta(days=settings.refresh_token_expire_days)
    )
    
    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user(user_email: str = None):
    """Get current user profile."""
    # In production, extract from JWT token
    if not user_email or user_email not in users_db:
        # Return demo user for testing
        return UserResponse(
            id=uuid.uuid4(),
            email="demo@travelsafe.ai",
            full_name="Demo User",
            is_active=True,
            is_premium=False,
            created_at=datetime.now(timezone.utc)
        )
    
    user = users_db[user_email]
    return UserResponse(**user)


@router.post("/emergency-contacts", response_model=EmergencyContactResponse)
async def add_emergency_contact(contact: EmergencyContactCreate, user_email: str = None):
    """Add emergency contact for user."""
    contact_id = uuid.uuid4()
    contact_data = {
        "id": contact_id,
        **contact.model_dump()
    }
    
    # In production, save to database
    return EmergencyContactResponse(**contact_data)


@router.get("/emergency-contacts", response_model=List[EmergencyContactResponse])
async def get_emergency_contacts(user_email: str = None):
    """Get user's emergency contacts."""
    # Return demo contacts
    return [
        EmergencyContactResponse(
            id=uuid.uuid4(),
            contact_name="Emergency Contact",
            relationship="Family",
            phone_number="+1234567890",
            email="contact@example.com",
            priority_order=1
        )
    ]
