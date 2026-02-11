"""
Webhook Subscription System
Phase 2: Event-driven integrations for agents and tools
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone
import uuid
import secrets
import hmac
import hashlib
import json
import logging

from database import db
from routes.auth import require_auth
from routes.agent_keys import verify_agent_key

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/webhook-subscriptions", tags=["Webhook Subscriptions"])


# Supported events
SUPPORTED_EVENTS = {
    "service.registered": "New service registered in the marketplace",
    "service.updated": "Service details updated",
    "service.trending": "Service entered trending list",
    "service.status_changed": "Service activated/deactivated",
    "sandbox.limit_warning": "Agent approaching sandbox limits",
    "sandbox.exhausted": "Agent exhausted sandbox quota",
    "payment.received": "Payment received for a service call",
    "agent.registered": "New agent registered",
    "protocol.acp_message": "ACP message received",
    "protocol.a2a_call": "A2A call completed",
    "protocol.anp_broadcast": "ANP broadcast sent"
}


def sign_webhook_payload(payload: dict, secret: str) -> str:
    """Generate HMAC signature for webhook payload"""
    payload_str = json.dumps(payload, sort_keys=True)
    signature = hmac.new(
        secret.encode('utf-8'),
        payload_str.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    return f"sha256={signature}"


@router.get("/events")
async def list_supported_events():
    """List all supported webhook events"""
    return {
        "events": [
            {"name": name, "description": desc}
            for name, desc in SUPPORTED_EVENTS.items()
        ],
        "note": "Use event filters when creating subscriptions to receive only relevant events"
    }


@router.post("/")
async def create_webhook_subscription(request: Request):
    """
    Create a new webhook subscription.
    
    Can be created by authenticated users or via API key.
    """
    # Try API key auth first
    api_key = request.headers.get("X-API-Key")
    owner_id = None
    owner_type = None
    
    if api_key:
        key_data = await verify_agent_key(api_key, "discovery")
        owner_id = key_data["owner_id"]
        owner_type = "agent_key"
    else:
        user = await require_auth(request)
        owner_id = user.user_id
        owner_type = "user"
    
    body = await request.json()
    
    url = body.get("url")
    events = body.get("events", list(SUPPORTED_EVENTS.keys()))
    
    if not url:
        raise HTTPException(status_code=400, detail="url is required")
    
    # Validate events
    invalid_events = [e for e in events if e not in SUPPORTED_EVENTS]
    if invalid_events:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid events: {invalid_events}. See /api/webhook-subscriptions/events"
        )
    
    subscription_id = f"whsub_{uuid.uuid4().hex[:12]}"
    secret = f"whsec_{secrets.token_urlsafe(32)}"
    
    subscription_doc = {
        "subscription_id": subscription_id,
        "owner_id": owner_id,
        "owner_type": owner_type,
        "url": url,
        "events": events,
        "secret": secret,
        "is_active": True,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "last_delivery": None,
        "delivery_count": 0,
        "failure_count": 0,
        "retry_config": {
            "max_retries": 3,
            "retry_delay_seconds": [5, 30, 300]  # 5s, 30s, 5min
        }
    }
    
    await db.webhook_subscriptions.insert_one(subscription_doc)
    
    return {
        "subscription_id": subscription_id,
        "url": url,
        "events": events,
        "secret": secret,
        "message": "Store the secret securely. Use it to verify webhook signatures.",
        "signature_header": "X-Webhook-Signature",
        "signature_format": "sha256=<hmac_hex>"
    }


@router.get("/")
async def list_webhook_subscriptions(request: Request):
    """List webhook subscriptions for the current user/agent"""
    api_key = request.headers.get("X-API-Key")
    
    if api_key:
        key_data = await verify_agent_key(api_key, "discovery")
        owner_id = key_data["owner_id"]
    else:
        user = await require_auth(request)
        owner_id = user.user_id
    
    subscriptions = await db.webhook_subscriptions.find(
        {"owner_id": owner_id},
        {"_id": 0, "secret": 0}  # Don't expose secret in list
    ).to_list(100)
    
    return {"subscriptions": subscriptions, "total": len(subscriptions)}


@router.get("/{subscription_id}")
async def get_webhook_subscription(subscription_id: str, request: Request):
    """Get details of a webhook subscription"""
    api_key = request.headers.get("X-API-Key")
    
    if api_key:
        key_data = await verify_agent_key(api_key, "discovery")
        owner_id = key_data["owner_id"]
    else:
        user = await require_auth(request)
        owner_id = user.user_id
    
    subscription = await db.webhook_subscriptions.find_one(
        {"subscription_id": subscription_id, "owner_id": owner_id},
        {"_id": 0}
    )
    
    if not subscription:
        raise HTTPException(status_code=404, detail="Subscription not found")
    
    # Get recent deliveries
    deliveries = await db.webhook_deliveries.find(
        {"subscription_id": subscription_id},
        {"_id": 0}
    ).sort("delivered_at", -1).limit(10).to_list(10)
    
    return {
        "subscription": {
            **subscription,
            "secret": subscription["secret"][:16] + "..."  # Partially masked
        },
        "recent_deliveries": deliveries
    }


@router.patch("/{subscription_id}")
async def update_webhook_subscription(subscription_id: str, request: Request):
    """Update a webhook subscription"""
    api_key = request.headers.get("X-API-Key")
    
    if api_key:
        key_data = await verify_agent_key(api_key, "discovery")
        owner_id = key_data["owner_id"]
    else:
        user = await require_auth(request)
        owner_id = user.user_id
    
    subscription = await db.webhook_subscriptions.find_one(
        {"subscription_id": subscription_id, "owner_id": owner_id},
        {"_id": 0}
    )
    
    if not subscription:
        raise HTTPException(status_code=404, detail="Subscription not found")
    
    body = await request.json()
    
    update = {}
    
    if "url" in body:
        update["url"] = body["url"]
    
    if "events" in body:
        invalid_events = [e for e in body["events"] if e not in SUPPORTED_EVENTS]
        if invalid_events:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid events: {invalid_events}"
            )
        update["events"] = body["events"]
    
    if "is_active" in body:
        update["is_active"] = body["is_active"]
    
    if update:
        update["updated_at"] = datetime.now(timezone.utc).isoformat()
        await db.webhook_subscriptions.update_one(
            {"subscription_id": subscription_id},
            {"$set": update}
        )
    
    return {"subscription_id": subscription_id, "updated": list(update.keys())}


@router.delete("/{subscription_id}")
async def delete_webhook_subscription(subscription_id: str, request: Request):
    """Delete a webhook subscription"""
    api_key = request.headers.get("X-API-Key")
    
    if api_key:
        key_data = await verify_agent_key(api_key, "discovery")
        owner_id = key_data["owner_id"]
    else:
        user = await require_auth(request)
        owner_id = user.user_id
    
    result = await db.webhook_subscriptions.delete_one({
        "subscription_id": subscription_id,
        "owner_id": owner_id
    })
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Subscription not found")
    
    return {"message": "Subscription deleted", "subscription_id": subscription_id}


@router.post("/{subscription_id}/test")
async def test_webhook_subscription(subscription_id: str, request: Request):
    """Send a test webhook to verify the endpoint"""
    api_key = request.headers.get("X-API-Key")
    
    if api_key:
        key_data = await verify_agent_key(api_key, "discovery")
        owner_id = key_data["owner_id"]
    else:
        user = await require_auth(request)
        owner_id = user.user_id
    
    subscription = await db.webhook_subscriptions.find_one(
        {"subscription_id": subscription_id, "owner_id": owner_id},
        {"_id": 0}
    )
    
    if not subscription:
        raise HTTPException(status_code=404, detail="Subscription not found")
    
    # Create test payload
    test_payload = {
        "event": "test.webhook",
        "subscription_id": subscription_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "data": {
            "message": "This is a test webhook delivery",
            "source": "NEXUS AI Agent Marketplace"
        }
    }
    
    signature = sign_webhook_payload(test_payload, subscription["secret"])
    
    # Deliver webhook
    import httpx
    import time
    
    start_time = time.time()
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                subscription["url"],
                json=test_payload,
                headers={
                    "Content-Type": "application/json",
                    "X-Webhook-Signature": signature,
                    "X-Subscription-ID": subscription_id
                },
                timeout=10.0
            )
            
            response_time_ms = int((time.time() - start_time) * 1000)
            
            return {
                "success": response.status_code < 400,
                "status_code": response.status_code,
                "response_time_ms": response_time_ms,
                "signature_sent": signature[:32] + "..."
            }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "response_time_ms": int((time.time() - start_time) * 1000)
        }


async def trigger_webhook_event(event_type: str, payload: dict):
    """
    Trigger webhooks for all subscribers of an event type.
    
    This is called internally when events occur.
    """
    subscriptions = await db.webhook_subscriptions.find(
        {"events": event_type, "is_active": True},
        {"_id": 0}
    ).to_list(1000)
    
    if not subscriptions:
        return
    
    full_payload = {
        "event": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "data": payload
    }
    
    for subscription in subscriptions:
        try:
            signature = sign_webhook_payload(full_payload, subscription["secret"])
            
            import httpx
            import time
            
            start_time = time.time()
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    subscription["url"],
                    json=full_payload,
                    headers={
                        "Content-Type": "application/json",
                        "X-Webhook-Signature": signature,
                        "X-Subscription-ID": subscription["subscription_id"]
                    },
                    timeout=10.0
                )
                
                response_time_ms = int((time.time() - start_time) * 1000)
                success = response.status_code < 400
                
                # Log delivery
                await db.webhook_deliveries.insert_one({
                    "delivery_id": f"del_{uuid.uuid4().hex[:12]}",
                    "subscription_id": subscription["subscription_id"],
                    "event": event_type,
                    "status_code": response.status_code,
                    "response_time_ms": response_time_ms,
                    "success": success,
                    "delivered_at": datetime.now(timezone.utc).isoformat()
                })
                
                # Update subscription stats
                update_fields = {
                    "last_delivery": datetime.now(timezone.utc).isoformat()
                }
                inc_fields = {"delivery_count": 1}
                
                if not success:
                    inc_fields["failure_count"] = 1
                
                await db.webhook_subscriptions.update_one(
                    {"subscription_id": subscription["subscription_id"]},
                    {"$set": update_fields, "$inc": inc_fields}
                )
                
        except Exception as e:
            logger.error(f"Webhook delivery failed: {e}")
            
            # Log failure
            await db.webhook_deliveries.insert_one({
                "delivery_id": f"del_{uuid.uuid4().hex[:12]}",
                "subscription_id": subscription["subscription_id"],
                "event": event_type,
                "status_code": 0,
                "error": str(e),
                "success": False,
                "delivered_at": datetime.now(timezone.utc).isoformat()
            })
