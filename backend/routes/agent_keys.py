"""
Agent Authentication APIs
Phase 3: Secure, UI-free agent access with scoped API keys
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone
import uuid
import secrets
import logging

from database import db
from routes.auth import require_auth

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agent-keys", tags=["Agent API Keys"])


# Available scopes
AVAILABLE_SCOPES = {
    "discovery": "Search and discover services",
    "registration": "Register new services (sandbox only by default)",
    "metrics": "Access metrics and analytics",
    "execute": "Execute service calls",
    "sandbox": "Access sandbox endpoints only",
    "full": "Full access to all features"
}


@router.get("/scopes")
async def list_available_scopes():
    """List all available API key scopes"""
    return {
        "scopes": [
            {"name": scope, "description": desc}
            for scope, desc in AVAILABLE_SCOPES.items()
        ],
        "default_scopes": ["discovery", "sandbox"],
        "note": "Keys created by agents default to sandbox-only access"
    }


@router.post("/")
async def create_agent_api_key(request: Request):
    """
    Create a new API key for programmatic agent access.
    
    Keys are scoped and default to sandbox-only access for safety.
    """
    user = await require_auth(request)
    body = await request.json()
    
    name = body.get("name", "Agent API Key")
    scopes = body.get("scopes", ["discovery", "sandbox"])
    
    # Validate scopes
    invalid_scopes = [s for s in scopes if s not in AVAILABLE_SCOPES]
    if invalid_scopes:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid scopes: {invalid_scopes}. Available: {list(AVAILABLE_SCOPES.keys())}"
        )
    
    # Generate key
    api_key = f"nxs_{secrets.token_urlsafe(32)}"
    key_id = f"agk_{uuid.uuid4().hex[:12]}"
    
    key_doc = {
        "key_id": key_id,
        "owner_id": user.user_id,
        "owner_type": "user",
        "name": name,
        "key_prefix": api_key[:16],
        "key_hash": api_key,
        "scopes": scopes,
        "sandbox_only": "sandbox" in scopes and "full" not in scopes and "execute" not in scopes,
        "is_active": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "last_used": None,
        "usage_count": 0,
        "rate_limit": {
            "requests_per_minute": 60,
            "requests_per_hour": 1000,
            "requests_per_day": 10000
        }
    }
    
    await db.agent_api_keys.insert_one(key_doc)
    
    return {
        "key_id": key_id,
        "name": name,
        "api_key": api_key,
        "scopes": scopes,
        "sandbox_only": key_doc["sandbox_only"],
        "rate_limits": key_doc["rate_limit"],
        "message": "Store this API key securely. It won't be shown again.",
        "usage": {
            "header": "X-API-Key",
            "example": f"curl -H 'X-API-Key: {api_key[:16]}...' https://api.nexus.ai/api/search"
        }
    }


@router.get("/")
async def list_agent_api_keys(request: Request):
    """List all API keys for the current user"""
    user = await require_auth(request)
    
    keys = await db.agent_api_keys.find(
        {"owner_id": user.user_id},
        {"_id": 0, "key_hash": 0}  # Don't expose the actual key
    ).to_list(100)
    
    return {
        "keys": keys,
        "total": len(keys)
    }


@router.get("/{key_id}/introspect")
async def introspect_api_key(key_id: str, request: Request):
    """
    Introspect an API key to see its scopes, limits, and usage.
    """
    user = await require_auth(request)
    
    key = await db.agent_api_keys.find_one(
        {"key_id": key_id, "owner_id": user.user_id},
        {"_id": 0, "key_hash": 0}
    )
    
    if not key:
        raise HTTPException(status_code=404, detail="API key not found")
    
    # Get recent usage stats
    now = datetime.now(timezone.utc)
    day_ago = (now - __import__('datetime').timedelta(days=1)).isoformat()
    
    recent_usage = await db.agent_api_key_usage.count_documents({
        "key_id": key_id,
        "timestamp": {"$gte": day_ago}
    })
    
    return {
        "key": key,
        "usage_stats": {
            "last_24h_requests": recent_usage,
            "total_lifetime": key.get("usage_count", 0)
        },
        "status": "active" if key.get("is_active") else "revoked"
    }


@router.post("/{key_id}/rotate")
async def rotate_api_key(key_id: str, request: Request):
    """
    Rotate an API key, generating a new secret while keeping the same key_id.
    
    The old key is immediately invalidated.
    """
    user = await require_auth(request)
    
    key = await db.agent_api_keys.find_one(
        {"key_id": key_id, "owner_id": user.user_id},
        {"_id": 0}
    )
    
    if not key:
        raise HTTPException(status_code=404, detail="API key not found")
    
    # Generate new key
    new_api_key = f"nxs_{secrets.token_urlsafe(32)}"
    
    await db.agent_api_keys.update_one(
        {"key_id": key_id},
        {
            "$set": {
                "key_prefix": new_api_key[:16],
                "key_hash": new_api_key,
                "rotated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    return {
        "key_id": key_id,
        "new_api_key": new_api_key,
        "rotated_at": datetime.now(timezone.utc).isoformat(),
        "message": "Key rotated. The old key is no longer valid."
    }


@router.delete("/{key_id}")
async def revoke_api_key(key_id: str, request: Request):
    """Revoke an API key"""
    user = await require_auth(request)
    
    key = await db.agent_api_keys.find_one(
        {"key_id": key_id, "owner_id": user.user_id},
        {"_id": 0}
    )
    
    if not key:
        raise HTTPException(status_code=404, detail="API key not found")
    
    await db.agent_api_keys.update_one(
        {"key_id": key_id},
        {
            "$set": {
                "is_active": False,
                "revoked_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    return {
        "key_id": key_id,
        "status": "revoked",
        "message": "API key has been revoked and is no longer valid"
    }


@router.patch("/{key_id}/scopes")
async def update_key_scopes(key_id: str, request: Request):
    """Update the scopes for an API key"""
    user = await require_auth(request)
    body = await request.json()
    
    key = await db.agent_api_keys.find_one(
        {"key_id": key_id, "owner_id": user.user_id},
        {"_id": 0}
    )
    
    if not key:
        raise HTTPException(status_code=404, detail="API key not found")
    
    new_scopes = body.get("scopes", [])
    
    # Validate scopes
    invalid_scopes = [s for s in new_scopes if s not in AVAILABLE_SCOPES]
    if invalid_scopes:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid scopes: {invalid_scopes}"
        )
    
    sandbox_only = "sandbox" in new_scopes and "full" not in new_scopes and "execute" not in new_scopes
    
    await db.agent_api_keys.update_one(
        {"key_id": key_id},
        {
            "$set": {
                "scopes": new_scopes,
                "sandbox_only": sandbox_only,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    return {
        "key_id": key_id,
        "scopes": new_scopes,
        "sandbox_only": sandbox_only,
        "message": "Scopes updated successfully"
    }


async def verify_agent_key(api_key: str, required_scope: str = None) -> dict:
    """
    Verify an agent API key and optionally check for a required scope.
    
    Returns the key document if valid, raises HTTPException otherwise.
    """
    if not api_key or not api_key.startswith("nxs_"):
        raise HTTPException(status_code=401, detail="Invalid API key format")
    
    key = await db.agent_api_keys.find_one(
        {"key_hash": api_key, "is_active": True},
        {"_id": 0}
    )
    
    if not key:
        raise HTTPException(status_code=401, detail="Invalid or revoked API key")
    
    # Check scope if required
    if required_scope:
        if "full" not in key.get("scopes", []) and required_scope not in key.get("scopes", []):
            raise HTTPException(
                status_code=403,
                detail=f"API key lacks required scope: {required_scope}"
            )
    
    # Update usage
    await db.agent_api_keys.update_one(
        {"key_id": key["key_id"]},
        {
            "$set": {"last_used": datetime.now(timezone.utc).isoformat()},
            "$inc": {"usage_count": 1}
        }
    )
    
    # Log usage
    await db.agent_api_key_usage.insert_one({
        "key_id": key["key_id"],
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "scope_used": required_scope
    })
    
    return key
