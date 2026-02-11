"""Authentication utilities"""
import logging
from datetime import datetime, timezone
from fastapi import Request, HTTPException
from database import db
from models.user import User

logger = logging.getLogger(__name__)


async def verify_session(session_token: str) -> User:
    """Verify a session token and return the user"""
    session = await db.sessions.find_one(
        {"session_token": session_token},
        {"_id": 0}
    )
    
    if not session:
        raise HTTPException(status_code=401, detail="Invalid session")
    
    if datetime.fromisoformat(session["expires_at"].replace("Z", "+00:00")) < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Session expired")
    
    user = await db.users.find_one(
        {"user_id": session["user_id"]},
        {"_id": 0}
    )
    
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    
    return User(**user)


async def require_auth(request: Request) -> User:
    """Require authentication for a request"""
    auth_header = request.headers.get("Authorization")
    
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Authorization required")
    
    session_token = auth_header.replace("Bearer ", "")
    return await verify_session(session_token)


async def require_admin(request: Request) -> User:
    """Require admin authentication"""
    user = await require_auth(request)
    
    user_data = await db.users.find_one({"user_id": user.user_id}, {"_id": 0})
    if not user_data or user_data.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    return user
