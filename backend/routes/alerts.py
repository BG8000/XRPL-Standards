"""
Alerts routes
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone
import uuid

from database import db
from routes.auth import require_auth

router = APIRouter(prefix="/alerts", tags=["Alerts"])


@router.get("/config")
async def get_alert_config(request: Request):
    """Get provider's alert configuration"""
    user = await require_auth(request)
    
    config = await db.alert_configs.find_one(
        {"provider_id": user.user_id},
        {"_id": 0}
    )
    
    if not config:
        config = {
            "provider_id": user.user_id,
            "email_enabled": True,
            "webhook_enabled": True,
            "alert_types": {
                "tier_limit": True,
                "rate_limit": True,
                "payment_failure": True,
                "service_error": True
            },
            "email_address": user.email if hasattr(user, 'email') else None
        }
        await db.alert_configs.insert_one({**config})
    
    return config


@router.put("/config")
async def update_alert_config(request: Request):
    """Update provider's alert configuration"""
    user = await require_auth(request)
    body = await request.json()
    
    update = {
        "email_enabled": body.get("email_enabled", True),
        "webhook_enabled": body.get("webhook_enabled", True),
        "alert_types": body.get("alert_types", {
            "tier_limit": True,
            "rate_limit": True,
            "payment_failure": True,
            "service_error": True
        }),
        "email_address": body.get("email_address"),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.alert_configs.update_one(
        {"provider_id": user.user_id},
        {"$set": update},
        upsert=True
    )
    
    return {"message": "Alert configuration updated", **update}


@router.get("/history")
async def get_alert_history(request: Request, limit: int = 50):
    """Get recent alerts for the provider"""
    user = await require_auth(request)
    
    alerts = await db.alert_history.find(
        {"provider_id": user.user_id},
        {"_id": 0}
    ).sort("created_at", -1).limit(limit).to_list(limit)
    
    return {"alerts": alerts}


@router.post("/test")
async def send_test_alert(request: Request):
    """Send a test alert to verify configuration"""
    user = await require_auth(request)
    
    config = await db.alert_configs.find_one(
        {"provider_id": user.user_id},
        {"_id": 0}
    )
    
    if not config:
        raise HTTPException(status_code=400, detail="Alert configuration not found. Set up alerts first.")
    
    from services.alerts import send_test_email_alert
    
    result = await send_test_email_alert(
        provider_id=user.user_id,
        email=config.get("email_address") or (user.email if hasattr(user, 'email') else None)
    )
    
    return result


@router.get("/email-templates")
async def get_email_templates():
    """Get available email alert templates"""
    return {
        "templates": [
            {
                "type": "tier_limit",
                "subject": "Tier Limit Warning",
                "description": "Sent when an agent approaches or hits tier limits"
            },
            {
                "type": "rate_limit",
                "subject": "Rate Limit Exceeded",
                "description": "Sent when an agent hits rate limits on your service"
            },
            {
                "type": "payment_failure",
                "subject": "Payment Issue Alert",
                "description": "Sent when payment verification fails for a request"
            },
            {
                "type": "service_error",
                "subject": "Service Error Detected",
                "description": "Sent when errors occur in your service"
            }
        ]
    }
