"""
API Keys routes
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone
import uuid
import secrets

from database import db
from routes.auth import require_auth

router = APIRouter(prefix="/apikeys", tags=["API Keys"])


@router.post("/")
async def create_api_key(request: Request):
    """Create a new API key for the provider"""
    user = await require_auth(request)
    body = await request.json()
    
    name = body.get("name", "Unnamed Key")
    scopes = body.get("scopes", ["read", "write"])
    
    api_key = f"nxs_{secrets.token_urlsafe(32)}"
    key_id = f"key_{uuid.uuid4().hex[:12]}"
    
    key_doc = {
        "key_id": key_id,
        "provider_id": user.user_id,
        "name": name,
        "key_prefix": api_key[:12],
        "key_hash": api_key,
        "scopes": scopes,
        "is_active": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "last_used": None,
        "usage_count": 0
    }
    
    await db.api_keys.insert_one(key_doc)
    
    return {
        "key_id": key_id,
        "name": name,
        "api_key": api_key,
        "scopes": scopes,
        "message": "Store this API key securely. It won't be shown again."
    }


@router.get("/")
async def list_api_keys(request: Request):
    """List provider's API keys"""
    user = await require_auth(request)
    keys = await db.api_keys.find(
        {"provider_id": user.user_id},
        {"_id": 0, "key_hash": 0}
    ).to_list(100)
    return {"keys": keys}


@router.delete("/{key_id}")
async def revoke_api_key(key_id: str, request: Request):
    """Revoke an API key"""
    user = await require_auth(request)
    
    key = await db.api_keys.find_one({"key_id": key_id}, {"_id": 0})
    if not key:
        raise HTTPException(status_code=404, detail="API key not found")
    if key["provider_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.api_keys.delete_one({"key_id": key_id})
    return {"message": "API key revoked"}


@router.patch("/{key_id}/toggle")
async def toggle_api_key(key_id: str, request: Request):
    """Toggle API key active status"""
    user = await require_auth(request)
    
    key = await db.api_keys.find_one({"key_id": key_id}, {"_id": 0})
    if not key:
        raise HTTPException(status_code=404, detail="API key not found")
    if key["provider_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    new_status = not key["is_active"]
    await db.api_keys.update_one(
        {"key_id": key_id},
        {"$set": {"is_active": new_status}}
    )
    
    return {"key_id": key_id, "is_active": new_status}
