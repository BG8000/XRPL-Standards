"""
ANP Subscriptions API Routes

Provides:
- WebSocket endpoint for real-time event streaming
- REST endpoints for subscription management
- Stats and monitoring
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, Request, Query
from typing import Optional, List
import logging
import json

from services.anp_subscriptions import anp_subscription_manager
from database import db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/anp/subscriptions", tags=["ANP Subscriptions"])


# ============================================================
# WebSocket Endpoint for Real-time Events
# ============================================================

@router.websocket("/ws")
async def anp_websocket_endpoint(
    websocket: WebSocket,
    agent_id: str = Query(default="anonymous"),
    agent_name: str = Query(default="Anonymous Agent")
):
    """
    WebSocket endpoint for ANP event streaming.
    
    Connect: ws://host/api/anp/subscriptions/ws?agent_id=xxx&agent_name=MyAgent
    
    Messages from server:
    - {"type": "connected", "connection_id": "xxx", ...}
    - {"type": "subscribed", "filters": {...}, ...}
    - {"type": "event", "event": {...}, ...}
    
    Messages to server:
    - {"action": "subscribe", "event_types": ["service.health.updated"], ...}
    - {"action": "unsubscribe"}
    - {"action": "ping"}
    """
    connection_id = await anp_subscription_manager.connect(
        websocket, 
        agent_id, 
        agent_name
    )
    
    try:
        while True:
            # Receive messages from client
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                action = message.get("action", "")
                
                if action == "subscribe":
                    await anp_subscription_manager.subscribe(
                        connection_id,
                        event_types=message.get("event_types"),
                        service_ids=message.get("service_ids"),
                        categories=message.get("categories"),
                        agent_ids=message.get("agent_ids")
                    )
                
                elif action == "unsubscribe":
                    # Reset to default (all events)
                    await anp_subscription_manager.subscribe(
                        connection_id,
                        event_types=[],
                        service_ids=[],
                        categories=[],
                        agent_ids=[]
                    )
                
                elif action == "ping":
                    await websocket.send_json({
                        "type": "pong",
                        "connection_id": connection_id
                    })
                
                else:
                    await websocket.send_json({
                        "type": "error",
                        "message": f"Unknown action: {action}"
                    })
                    
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "error",
                    "message": "Invalid JSON"
                })
                
    except WebSocketDisconnect:
        await anp_subscription_manager.disconnect(connection_id)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await anp_subscription_manager.disconnect(connection_id)


# ============================================================
# REST Endpoints for Subscription Info
# ============================================================

@router.get("/stats")
async def get_subscription_stats():
    """Get ANP subscription statistics"""
    return anp_subscription_manager.get_stats()


@router.get("/event-types")
async def get_available_event_types():
    """Get list of available ANP event types to subscribe to"""
    # Get distinct event types from database
    event_types = await db.anp_events.distinct("event_type")
    
    # Event type descriptions
    descriptions = {
        "agent.registered": "New agent registered on the network",
        "service.health.updated": "Service health status changed",
        "service.onboarded": "New service onboarded to marketplace",
        "service.updated": "Service details updated",
        "service.quality.audited": "Service quality audit completed",
        "service.tests.completed": "Service test suite completed",
        "transaction.completed": "Payment transaction completed",
        "workflow.executed": "Workflow template executed",
        "benchmark.category.updated": "Category benchmark updated",
        "collection.updated": "Curated collection updated",
        "hidden_gems.discovered": "New hidden gem services discovered",
        "federation.service.imported": "Service imported from federated network",
        "arbitrage.alternatives.found": "Price alternatives discovered",
        "arbitrage.anomalies.detected": "Price anomalies detected"
    }
    
    return {
        "event_types": [
            {
                "type": et,
                "description": descriptions.get(et, "ANP event"),
                "count": await db.anp_events.count_documents({"event_type": et})
            }
            for et in sorted(event_types)
        ],
        "total_types": len(event_types)
    }


@router.get("/recent")
async def get_recent_events(
    limit: int = Query(default=50, le=200),
    event_type: Optional[str] = None,
    service_id: Optional[str] = None
):
    """Get recent ANP events (REST alternative to WebSocket)"""
    query = {}
    if event_type:
        query["event_type"] = event_type
    if service_id:
        query["service_id"] = service_id
    
    events = await db.anp_events.find(
        query,
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    return {
        "events": events,
        "count": len(events),
        "filters": {"event_type": event_type, "service_id": service_id}
    }


@router.get("/feed")
async def get_event_feed(
    since: Optional[str] = None,
    event_types: Optional[str] = None,  # Comma-separated
    limit: int = Query(default=100, le=500)
):
    """
    Get ANP event feed for polling (alternative to WebSocket).
    Use 'since' timestamp for pagination.
    """
    query = {}
    
    if since:
        query["timestamp"] = {"$gt": since}
    
    if event_types:
        types_list = [t.strip() for t in event_types.split(",")]
        query["event_type"] = {"$in": types_list}
    
    events = await db.anp_events.find(
        query,
        {"_id": 0}
    ).sort("timestamp", 1).limit(limit).to_list(limit)
    
    last_timestamp = events[-1]["timestamp"] if events else since
    
    return {
        "events": events,
        "count": len(events),
        "last_timestamp": last_timestamp,
        "has_more": len(events) == limit
    }


# ============================================================
# Subscription Examples / Documentation
# ============================================================

@router.get("/examples")
async def get_subscription_examples():
    """Get example code for subscribing to ANP events"""
    return {
        "websocket_url": "/api/anp/subscriptions/ws?agent_id=YOUR_AGENT_ID&agent_name=YOUR_AGENT_NAME",
        "examples": {
            "python": '''
import asyncio
import websockets
import json

async def subscribe_to_anp():
    uri = "wss://your-host/api/anp/subscriptions/ws?agent_id=my-agent&agent_name=MyBot"
    
    async with websockets.connect(uri) as ws:
        # Subscribe to specific events
        await ws.send(json.dumps({
            "action": "subscribe",
            "event_types": ["transaction.completed", "service.health.updated"]
        }))
        
        # Listen for events
        async for message in ws:
            event = json.loads(message)
            print(f"Received: {event}")

asyncio.run(subscribe_to_anp())
''',
            "javascript": '''
const ws = new WebSocket(
    'wss://your-host/api/anp/subscriptions/ws?agent_id=my-agent&agent_name=MyBot'
);

ws.onopen = () => {
    // Subscribe to specific events
    ws.send(JSON.stringify({
        action: 'subscribe',
        event_types: ['transaction.completed', 'service.health.updated']
    }));
};

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log('Received:', data);
};
''',
            "curl_polling": '''
# Poll for recent events (REST alternative)
curl "https://your-host/api/anp/subscriptions/feed?event_types=transaction.completed&limit=10"

# Get events since timestamp
curl "https://your-host/api/anp/subscriptions/feed?since=2024-01-01T00:00:00Z"
'''
        },
        "available_filters": {
            "event_types": "List of event types to subscribe to",
            "service_ids": "List of service IDs to filter by",
            "categories": "List of categories to filter by",
            "agent_ids": "List of agent IDs to filter by"
        }
    }
