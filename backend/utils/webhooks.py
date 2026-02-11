"""
Webhook utility functions
"""
from datetime import datetime, timezone
import uuid
import httpx
import logging
import time

from database import db

logger = logging.getLogger(__name__)


async def deliver_webhook(webhook: dict, payload: dict) -> dict:
    """Deliver a webhook payload to the configured URL"""
    delivery_id = f"del_{uuid.uuid4().hex[:12]}"
    start_time = time.time()
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                webhook["url"],
                json=payload,
                headers={
                    "Content-Type": "application/json",
                    "X-Webhook-ID": webhook["webhook_id"],
                    "X-Webhook-Secret": webhook.get("secret", ""),
                    "X-Delivery-ID": delivery_id
                },
                timeout=10.0
            )
            
            response_time_ms = int((time.time() - start_time) * 1000)
            success = response.status_code < 400
            
            # Log delivery
            delivery_doc = {
                "delivery_id": delivery_id,
                "webhook_id": webhook["webhook_id"],
                "event": payload.get("event", "unknown"),
                "payload": payload,
                "status_code": response.status_code,
                "response_time_ms": response_time_ms,
                "success": success,
                "delivered_at": datetime.now(timezone.utc).isoformat()
            }
            await db.webhook_deliveries.insert_one(delivery_doc)
            
            # Update webhook stats
            if success:
                await db.webhooks.update_one(
                    {"webhook_id": webhook["webhook_id"]},
                    {
                        "$inc": {"success_count": 1},
                        "$set": {"last_triggered": datetime.now(timezone.utc).isoformat()}
                    }
                )
            else:
                await db.webhooks.update_one(
                    {"webhook_id": webhook["webhook_id"]},
                    {
                        "$inc": {"failure_count": 1},
                        "$set": {"last_triggered": datetime.now(timezone.utc).isoformat()}
                    }
                )
            
            return {
                "success": success,
                "delivery_id": delivery_id,
                "status_code": response.status_code,
                "response_time_ms": response_time_ms
            }
            
    except Exception as e:
        response_time_ms = int((time.time() - start_time) * 1000)
        logger.error(f"Webhook delivery failed: {e}")
        
        delivery_doc = {
            "delivery_id": delivery_id,
            "webhook_id": webhook["webhook_id"],
            "event": payload.get("event", "unknown"),
            "payload": payload,
            "status_code": 0,
            "response_time_ms": response_time_ms,
            "success": False,
            "error": str(e),
            "delivered_at": datetime.now(timezone.utc).isoformat()
        }
        await db.webhook_deliveries.insert_one(delivery_doc)
        
        await db.webhooks.update_one(
            {"webhook_id": webhook["webhook_id"]},
            {
                "$inc": {"failure_count": 1},
                "$set": {"last_triggered": datetime.now(timezone.utc).isoformat()}
            }
        )
        
        return {
            "success": False,
            "delivery_id": delivery_id,
            "error": str(e),
            "response_time_ms": response_time_ms
        }


async def trigger_webhooks(provider_id: str, event_type: str, payload: dict):
    """Trigger all webhooks for a provider that match the event type"""
    webhooks = await db.webhooks.find(
        {
            "provider_id": provider_id,
            "is_active": True,
            "events": event_type
        },
        {"_id": 0}
    ).to_list(100)
    
    if not webhooks:
        return
    
    full_payload = {
        "event": event_type,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "data": payload
    }
    
    for webhook in webhooks:
        try:
            await deliver_webhook(webhook, full_payload)
        except Exception as e:
            logger.error(f"Failed to trigger webhook {webhook['webhook_id']}: {e}")
