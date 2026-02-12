"""
ANP Event Service - Central event emission system for the Agent Network Protocol

Emits events for:
- service.discovered
- service.registered
- service.promoted_to_production
- service.health.updated
- workflow.executed
- agent.registered
- transaction.completed
- And many more...
"""

from datetime import datetime, timezone
import uuid
import logging
from typing import Optional, Dict, Any, List

from database import db
from config import ANP_NETWORK_ID, ANP_PROTOCOL_VERSION
from services.websocket import ws_manager, WSEventType

logger = logging.getLogger(__name__)

# Lazy import to avoid circular dependency
_subscription_manager = None

def _get_subscription_manager():
    """Get subscription manager (lazy load to avoid circular import)"""
    global _subscription_manager
    if _subscription_manager is None:
        try:
            from services.anp_subscriptions import anp_subscription_manager
            _subscription_manager = anp_subscription_manager
        except ImportError:
            pass
    return _subscription_manager


class ANPEventType:
    """Supported ANP event types"""
    SERVICE_DISCOVERED = "service.discovered"
    SERVICE_REGISTERED = "service.registered"
    SERVICE_PROMOTED = "service.promoted_to_production"
    SERVICE_HEALTH_UPDATED = "service.health.updated"
    SERVICE_QUALITY_AUDITED = "service.quality.audited"
    SERVICE_TESTS_COMPLETED = "service.tests.completed"
    SERVICE_ONBOARDED = "service.onboarded"
    SERVICE_UPDATED = "service.updated"
    WORKFLOW_EXECUTED = "workflow.executed"
    AGENT_REGISTERED = "agent.registered"
    TRANSACTION_COMPLETED = "transaction.completed"
    BENCHMARK_UPDATED = "benchmark.category.updated"
    COLLECTION_UPDATED = "collection.updated"
    HIDDEN_GEMS_DISCOVERED = "hidden_gems.discovered"
    FEDERATION_SERVICE_IMPORTED = "federation.service.imported"
    
    ALL_TYPES = [
        SERVICE_DISCOVERED,
        SERVICE_REGISTERED,
        SERVICE_PROMOTED,
        SERVICE_HEALTH_UPDATED,
        SERVICE_QUALITY_AUDITED,
        SERVICE_TESTS_COMPLETED,
        SERVICE_ONBOARDED,
        SERVICE_UPDATED,
        WORKFLOW_EXECUTED,
        AGENT_REGISTERED,
        TRANSACTION_COMPLETED,
        BENCHMARK_UPDATED,
        COLLECTION_UPDATED,
        HIDDEN_GEMS_DISCOVERED,
        FEDERATION_SERVICE_IMPORTED
    ]


async def emit_anp_event(
    event_type: str,
    service_id: Optional[str] = None,
    provider_id: Optional[str] = None,
    agent_id: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
    protocol_flags: Optional[Dict[str, bool]] = None
) -> Dict[str, Any]:
    """
    Emit an ANP event to the internal feed.
    
    Args:
        event_type: Type of event (from ANPEventType)
        service_id: Service ID if applicable
        provider_id: Provider ID if applicable
        agent_id: Agent ID that triggered the event
        payload: Additional event-specific data
        protocol_flags: Protocol compatibility flags
        
    Returns:
        Event document that was created
    """
    if event_type not in ANPEventType.ALL_TYPES:
        logger.warning(f"Unknown ANP event type: {event_type}")
    
    event_id = f"anp_evt_{uuid.uuid4().hex[:16]}"
    now = datetime.now(timezone.utc).isoformat()
    
    # Build the federation-ready event structure
    event_doc = {
        "event_id": event_id,
        "event_type": event_type,
        "network_id": ANP_NETWORK_ID,
        "protocol_version": ANP_PROTOCOL_VERSION,
        "timestamp": now,
        "service_id": service_id,
        "provider_id": provider_id,
        "agent_id": agent_id,
        "payload": payload or {},
        "protocol_flags": protocol_flags or {},
        "federation_ready": True,
        "reach": "internal"  # Will be "federated" when external ANP is enabled
    }
    
    # Store in ANP events collection
    await db.anp_events.insert_one(event_doc)
    
    # Also store in general feed for real-time consumption
    feed_doc = {
        "feed_id": f"feed_{uuid.uuid4().hex[:12]}",
        "event_id": event_id,
        "event_type": event_type,
        "timestamp": now,
        "summary": _get_event_summary(event_type, service_id, agent_id, payload),
        "service_id": service_id,
        "agent_id": agent_id
    }
    await db.anp_feed.insert_one(feed_doc)
    
    # WebSocket broadcast to subscribers
    try:
        await ws_manager.broadcast_to_channel(
            "anp_feed",
            {
                "type": "anp_event",
                "event": {
                    "event_id": event_id,
                    "event_type": event_type,
                    "timestamp": now,
                    "service_id": service_id,
                    "agent_id": agent_id,
                    "summary": feed_doc["summary"]
                }
            }
        )
    except Exception as e:
        logger.debug(f"WebSocket broadcast skipped: {e}")
    
    # Publish to ANP subscription manager for real-time streaming
    try:
        sub_manager = _get_subscription_manager()
        if sub_manager and sub_manager.get_connection_count() > 0:
            await sub_manager.publish_event({
                "event_id": event_id,
                "event_type": event_type,
                "timestamp": now,
                "service_id": service_id,
                "provider_id": provider_id,
                "agent_id": agent_id,
                "payload": payload or {},
                "summary": feed_doc["summary"],
                "network_id": ANP_NETWORK_ID
            })
    except Exception as e:
        logger.debug(f"ANP subscription broadcast skipped: {e}")
    
    logger.info(f"ANP event emitted: {event_type} - {event_id}")
    
    return {
        "event_id": event_id,
        "event_type": event_type,
        "timestamp": now,
        "network_id": ANP_NETWORK_ID
    }


def _get_event_summary(
    event_type: str,
    service_id: Optional[str],
    agent_id: Optional[str],
    payload: Optional[Dict]
) -> str:
    """Generate a human-readable summary for the event"""
    payload = payload or {}
    
    summaries = {
        ANPEventType.SERVICE_DISCOVERED: lambda: f"New service discovered: {payload.get('service_name', service_id)}",
        ANPEventType.SERVICE_REGISTERED: lambda: f"Service registered: {payload.get('service_name', service_id)}",
        ANPEventType.SERVICE_PROMOTED: lambda: f"Service promoted to production: {service_id}",
        ANPEventType.SERVICE_HEALTH_UPDATED: lambda: f"Health check completed for {service_id}: {payload.get('status', 'unknown')}",
        ANPEventType.WORKFLOW_EXECUTED: lambda: f"Workflow executed: {payload.get('workflow_name', 'unnamed')}",
        ANPEventType.AGENT_REGISTERED: lambda: f"New agent registered: {agent_id}"
    }
    
    return summaries.get(event_type, lambda: f"Event: {event_type}")()


async def get_anp_feed(
    limit: int = 50,
    event_types: Optional[List[str]] = None,
    since: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Get recent ANP events from the feed.
    
    Args:
        limit: Maximum number of events to return
        event_types: Filter by event types
        since: ISO timestamp to get events after
        
    Returns:
        List of feed events
    """
    query = {}
    
    if event_types:
        query["event_type"] = {"$in": event_types}
    
    if since:
        query["timestamp"] = {"$gt": since}
    
    events = await db.anp_feed.find(
        query,
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    return events


async def get_anp_event_stats() -> Dict[str, Any]:
    """Get statistics about ANP events"""
    pipeline = [
        {
            "$group": {
                "_id": "$event_type",
                "count": {"$sum": 1},
                "last_event": {"$max": "$timestamp"}
            }
        }
    ]
    
    stats = await db.anp_events.aggregate(pipeline).to_list(100)
    
    total_events = await db.anp_events.count_documents({})
    
    return {
        "total_events": total_events,
        "by_type": {s["_id"]: {"count": s["count"], "last_event": s["last_event"]} for s in stats},
        "network_id": ANP_NETWORK_ID,
        "protocol_version": ANP_PROTOCOL_VERSION
    }
