"""
Webhook routes
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone
import uuid

from database import db
from routes.auth import require_auth

router = APIRouter(prefix="/webhooks", tags=["Webhooks"])


@router.post("/")
async def create_webhook(request: Request):
    """Create a new webhook endpoint"""
    user = await require_auth(request)
    body = await request.json()
    
    url = body.get("url")
    events = body.get("events", [])
    
    if not url:
        raise HTTPException(status_code=400, detail="url is required")
    if not events:
        raise HTTPException(status_code=400, detail="At least one event type is required")
    
    valid_events = ["service.called", "payment.received", "service.status_changed", 
                    "tier.limit_warning", "tier.upgraded", "agent.rate_limited",
                    "acp.message", "a2a.call", "anp.broadcast", "sandbox.conversion"]
    
    invalid_events = [e for e in events if e not in valid_events]
    if invalid_events:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid events: {invalid_events}. Valid: {valid_events}"
        )
    
    webhook_id = f"wh_{uuid.uuid4().hex[:12]}"
    webhook_doc = {
        "webhook_id": webhook_id,
        "provider_id": user.user_id,
        "url": url,
        "events": events,
        "secret": f"whsec_{uuid.uuid4().hex}",
        "is_active": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "last_triggered": None,
        "success_count": 0,
        "failure_count": 0
    }
    
    await db.webhooks.insert_one(webhook_doc)
    del webhook_doc["_id"]
    
    return webhook_doc


@router.get("/")
async def list_webhooks(request: Request):
    """List provider's webhooks"""
    user = await require_auth(request)
    webhooks = await db.webhooks.find(
        {"provider_id": user.user_id},
        {"_id": 0}
    ).to_list(100)
    return {"webhooks": webhooks}


@router.delete("/{webhook_id}")
async def delete_webhook(webhook_id: str, request: Request):
    """Delete a webhook"""
    user = await require_auth(request)
    
    webhook = await db.webhooks.find_one({"webhook_id": webhook_id}, {"_id": 0})
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    if webhook["provider_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.webhooks.delete_one({"webhook_id": webhook_id})
    return {"message": "Webhook deleted"}


@router.post("/{webhook_id}/test")
async def test_webhook(webhook_id: str, request: Request):
    """Send a test webhook delivery"""
    user = await require_auth(request)
    
    webhook = await db.webhooks.find_one({"webhook_id": webhook_id}, {"_id": 0})
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    if webhook["provider_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    test_payload = {
        "event": "test.webhook",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "data": {
            "message": "This is a test webhook delivery",
            "webhook_id": webhook_id
        }
    }
    
    # Import here to avoid circular import
    from utils.webhooks import deliver_webhook
    result = await deliver_webhook(webhook, test_payload)
    
    return {
        "success": result.get("success", False),
        "status_code": result.get("status_code"),
        "response_time_ms": result.get("response_time_ms"),
        "error": result.get("error")
    }


@router.get("/{webhook_id}/deliveries")
async def list_webhook_deliveries(webhook_id: str, request: Request, limit: int = 20):
    """Get recent webhook deliveries"""
    user = await require_auth(request)
    
    webhook = await db.webhooks.find_one({"webhook_id": webhook_id}, {"_id": 0})
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    if webhook["provider_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    deliveries = await db.webhook_deliveries.find(
        {"webhook_id": webhook_id},
        {"_id": 0}
    ).sort("delivered_at", -1).limit(limit).to_list(limit)
    
    return {"deliveries": deliveries}
