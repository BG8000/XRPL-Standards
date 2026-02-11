"""Webhook utilities"""
import hmac
import hashlib
import secrets
import logging
from datetime import datetime, timezone
from typing import Dict, Any
from database import db

logger = logging.getLogger(__name__)


def generate_webhook_secret() -> str:
    """Generate a secure webhook secret"""
    return secrets.token_urlsafe(32)


def sign_webhook_payload(payload: str, secret: str) -> str:
    """Sign a webhook payload with HMAC-SHA256"""
    return hmac.new(
        secret.encode('utf-8'),
        payload.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()


async def trigger_webhooks(provider_id: str, event_type: str, data: Dict[str, Any]):
    """Trigger webhooks for a specific event"""
    import httpx
    import json
    
    webhooks = await db.webhooks.find(
        {
            "provider_id": provider_id,
            "is_active": True,
            "events": event_type
        },
        {"_id": 0}
    ).to_list(100)
    
    for webhook in webhooks:
        delivery_id = f"dlv_{secrets.token_hex(8)}"
        payload = json.dumps({
            "event": event_type,
            "data": data,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "delivery_id": delivery_id
        })
        
        signature = sign_webhook_payload(payload, webhook["secret"])
        
        # Create delivery record
        delivery = {
            "delivery_id": delivery_id,
            "webhook_id": webhook["webhook_id"],
            "event_type": event_type,
            "payload": data,
            "status": "pending",
            "attempts": 0,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.webhook_deliveries.insert_one(delivery)
        
        # Send webhook
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    webhook["url"],
                    content=payload,
                    headers={
                        "Content-Type": "application/json",
                        "X-Webhook-Signature": f"sha256={signature}",
                        "X-Webhook-Event": event_type,
                        "X-Webhook-Delivery": delivery_id
                    },
                    timeout=10.0
                )
                
                await db.webhook_deliveries.update_one(
                    {"delivery_id": delivery_id},
                    {
                        "$set": {
                            "status": "success" if response.status_code < 400 else "failed",
                            "response_code": response.status_code,
                            "response_body": response.text[:1000],
                            "delivered_at": datetime.now(timezone.utc).isoformat(),
                            "attempts": 1
                        }
                    }
                )
        except Exception as e:
            logger.error(f"Webhook delivery failed: {e}")
            await db.webhook_deliveries.update_one(
                {"delivery_id": delivery_id},
                {
                    "$set": {
                        "status": "failed",
                        "response_body": str(e)[:1000],
                        "attempts": 1
                    }
                }
            )
