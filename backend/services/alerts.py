"""Alert notification service"""
import logging
from typing import Optional
from datetime import datetime, timezone
from database import db
from .email import send_email_notification, EmailTemplates
from .websocket import ws_manager, WSEventType

logger = logging.getLogger(__name__)


async def send_tier_limit_alert(
    agent_id: str,
    tier_name: str,
    usage_type: str,
    current: float,
    limit: float,
    percent_used: float,
    provider_email: Optional[str] = None
):
    """Send tier limit alert via WebSocket and optionally email"""
    
    # Get alert preferences
    prefs = await db.alert_preferences.find_one({"user_id": agent_id}, {"_id": 0})
    threshold = prefs.get("alert_threshold_percent", 80) if prefs else 80
    
    if percent_used < threshold:
        return  # Below threshold
    
    alert_data = {
        "agent_id": agent_id,
        "tier_name": tier_name,
        "usage_type": usage_type,
        "current_value": current,
        "limit_value": limit,
        "percent_used": round(percent_used, 1),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    
    # Send WebSocket notification
    await ws_manager.broadcast_to_admins({
        "type": WSEventType.LIMIT_THRESHOLD,
        "data": alert_data
    })
    
    # Send email if configured
    if prefs and prefs.get("tier_limit_alerts") and provider_email:
        template = EmailTemplates.tier_limit_alert(
            agent_id, tier_name, usage_type, current, limit, percent_used
        )
        await send_email_notification(provider_email, template["subject"], template["html"])
    
    # Call webhook if configured
    if prefs and prefs.get("webhook_url"):
        await _send_webhook_alert(prefs["webhook_url"], "tier_limit", alert_data)


async def send_rate_limit_alert(
    service_id: str,
    service_name: str,
    provider_id: str,
    current: int,
    limit: int,
    period: str,
    provider_email: Optional[str] = None
):
    """Send rate limit alert"""
    
    prefs = await db.alert_preferences.find_one({"user_id": provider_id}, {"_id": 0})
    if prefs and not prefs.get("rate_limit_alerts", True):
        return
    
    alert_data = {
        "service_id": service_id,
        "service_name": service_name,
        "current": current,
        "limit": limit,
        "period": period,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    
    # WebSocket
    await ws_manager.send_to_provider(provider_id, {
        "type": "rate_limit_warning",
        "data": alert_data
    })
    
    # Email
    if provider_email:
        template = EmailTemplates.rate_limit_alert(
            service_id, service_name, current, limit, period
        )
        await send_email_notification(provider_email, template["subject"], template["html"])


async def send_payment_alert(
    provider_id: str,
    service_name: str,
    amount: float,
    provider_amount: float,
    transaction_id: str,
    provider_email: Optional[str] = None
):
    """Send payment received alert"""
    
    prefs = await db.alert_preferences.find_one({"user_id": provider_id}, {"_id": 0})
    if prefs and not prefs.get("payment_alerts", True):
        return
    
    # WebSocket
    await ws_manager.send_to_provider(provider_id, {
        "type": WSEventType.PAYMENT_RECEIVED,
        "data": {
            "service_name": service_name,
            "amount": amount,
            "provider_amount": provider_amount,
            "transaction_id": transaction_id,
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
    })
    
    # Email
    if provider_email:
        template = EmailTemplates.payment_received(
            service_name, amount, provider_amount, transaction_id
        )
        await send_email_notification(provider_email, template["subject"], template["html"])


async def _send_webhook_alert(url: str, event_type: str, data: dict):
    """Send alert to webhook URL"""
    import httpx
    
    try:
        async with httpx.AsyncClient() as client:
            await client.post(
                url,
                json={"event": event_type, "data": data},
                timeout=10.0
            )
    except Exception as e:
        logger.error(f"Failed to send webhook alert: {e}")
