"""
ANP Subscriptions - Real-time event streaming for AI agents

Features:
- WebSocket connections for agents
- Event filtering by type, service, category
- Push notifications to subscribed agents
- Subscription management API
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Set, Optional
from fastapi import WebSocket, WebSocketDisconnect
import json
import uuid

logger = logging.getLogger(__name__)


class ANPSubscriptionManager:
    """
    Manages WebSocket subscriptions for ANP event streaming.
    Agents can subscribe to specific event types and receive real-time updates.
    """
    
    def __init__(self):
        # Active WebSocket connections: {connection_id: WebSocket}
        self._connections: Dict[str, WebSocket] = {}
        
        # Subscription filters: {connection_id: {event_types, service_ids, categories}}
        self._subscriptions: Dict[str, Dict[str, Any]] = {}
        
        # Agent info: {connection_id: {agent_id, agent_name, connected_at}}
        self._agents: Dict[str, Dict[str, Any]] = {}
        
        # Event queue for buffering
        self._event_queue: asyncio.Queue = asyncio.Queue(maxsize=10000)
        
        # Background task for broadcasting
        self._broadcast_task: Optional[asyncio.Task] = None
        
        # Stats
        self._stats = {
            "total_connections": 0,
            "total_events_broadcast": 0,
            "total_events_filtered": 0
        }
    
    async def start(self):
        """Start the subscription manager"""
        if self._broadcast_task is None:
            self._broadcast_task = asyncio.create_task(self._broadcast_loop())
            logger.info("ANP Subscription Manager started")
    
    async def stop(self):
        """Stop the subscription manager"""
        if self._broadcast_task:
            self._broadcast_task.cancel()
            try:
                await self._broadcast_task
            except asyncio.CancelledError:
                pass
            self._broadcast_task = None
        
        # Close all connections
        for conn_id in list(self._connections.keys()):
            await self.disconnect(conn_id)
        
        logger.info("ANP Subscription Manager stopped")
    
    async def connect(
        self, 
        websocket: WebSocket, 
        agent_id: str, 
        agent_name: str = "Anonymous Agent"
    ) -> str:
        """
        Register a new WebSocket connection.
        Returns connection_id for future reference.
        """
        await websocket.accept()
        
        connection_id = f"anp_conn_{uuid.uuid4().hex[:12]}"
        
        self._connections[connection_id] = websocket
        self._subscriptions[connection_id] = {
            "event_types": set(),  # Empty = all events
            "service_ids": set(),  # Empty = all services
            "categories": set(),   # Empty = all categories
            "agent_ids": set()     # Empty = all agents
        }
        self._agents[connection_id] = {
            "agent_id": agent_id,
            "agent_name": agent_name,
            "connected_at": datetime.now(timezone.utc).isoformat(),
            "events_received": 0
        }
        
        self._stats["total_connections"] += 1
        
        logger.info(f"ANP: Agent {agent_name} connected ({connection_id})")
        
        # Send welcome message
        await self._send_to_connection(connection_id, {
            "type": "connected",
            "connection_id": connection_id,
            "message": "Connected to ANP event stream",
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        return connection_id
    
    async def disconnect(self, connection_id: str):
        """Disconnect and cleanup a connection"""
        if connection_id in self._connections:
            try:
                await self._connections[connection_id].close()
            except Exception:
                pass
            
            agent_info = self._agents.get(connection_id, {})
            logger.info(f"ANP: Agent {agent_info.get('agent_name', 'Unknown')} disconnected ({connection_id})")
            
            del self._connections[connection_id]
            self._subscriptions.pop(connection_id, None)
            self._agents.pop(connection_id, None)
    
    async def subscribe(
        self,
        connection_id: str,
        event_types: Optional[List[str]] = None,
        service_ids: Optional[List[str]] = None,
        categories: Optional[List[str]] = None,
        agent_ids: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Update subscription filters for a connection.
        Empty lists mean "subscribe to all".
        """
        if connection_id not in self._subscriptions:
            return {"error": "Connection not found"}
        
        sub = self._subscriptions[connection_id]
        
        if event_types is not None:
            sub["event_types"] = set(event_types)
        if service_ids is not None:
            sub["service_ids"] = set(service_ids)
        if categories is not None:
            sub["categories"] = set(categories)
        if agent_ids is not None:
            sub["agent_ids"] = set(agent_ids)
        
        logger.info(f"ANP: Updated subscription for {connection_id}: {sub}")
        
        # Confirm subscription
        await self._send_to_connection(connection_id, {
            "type": "subscribed",
            "filters": {
                "event_types": list(sub["event_types"]) or ["*"],
                "service_ids": list(sub["service_ids"]) or ["*"],
                "categories": list(sub["categories"]) or ["*"],
                "agent_ids": list(sub["agent_ids"]) or ["*"]
            },
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        return {"status": "subscribed", "filters": sub}
    
    async def publish_event(self, event: Dict[str, Any]):
        """
        Publish an ANP event to all matching subscribers.
        Called by the ANP event emitter.
        """
        try:
            await self._event_queue.put_nowait(event)
        except asyncio.QueueFull:
            logger.warning("ANP event queue full, dropping oldest event")
            try:
                self._event_queue.get_nowait()
                await self._event_queue.put_nowait(event)
            except:
                pass
    
    async def _broadcast_loop(self):
        """Background task to broadcast events to subscribers"""
        while True:
            try:
                event = await self._event_queue.get()
                await self._broadcast_event(event)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"ANP broadcast error: {e}")
    
    async def _broadcast_event(self, event: Dict[str, Any]):
        """Broadcast an event to all matching subscribers"""
        event_type = event.get("event_type", "")
        service_id = event.get("service_id", "")
        category = event.get("category", "")
        agent_id = event.get("agent_id", "")
        
        disconnected = []
        
        for conn_id, websocket in self._connections.items():
            try:
                # Check if this connection should receive this event
                if self._matches_subscription(conn_id, event_type, service_id, category, agent_id):
                    await self._send_to_connection(conn_id, {
                        "type": "event",
                        "event": event,
                        "timestamp": datetime.now(timezone.utc).isoformat()
                    })
                    
                    # Update stats
                    if conn_id in self._agents:
                        self._agents[conn_id]["events_received"] += 1
                    self._stats["total_events_broadcast"] += 1
                else:
                    self._stats["total_events_filtered"] += 1
                    
            except WebSocketDisconnect:
                disconnected.append(conn_id)
            except Exception as e:
                logger.error(f"Error sending to {conn_id}: {e}")
                disconnected.append(conn_id)
        
        # Cleanup disconnected
        for conn_id in disconnected:
            await self.disconnect(conn_id)
    
    def _matches_subscription(
        self, 
        connection_id: str, 
        event_type: str, 
        service_id: str, 
        category: str,
        agent_id: str
    ) -> bool:
        """Check if an event matches a connection's subscription filters"""
        sub = self._subscriptions.get(connection_id, {})
        
        # Empty set means "all" - no filtering
        event_types = sub.get("event_types", set())
        service_ids = sub.get("service_ids", set())
        categories = sub.get("categories", set())
        agent_ids = sub.get("agent_ids", set())
        
        # Check each filter (empty = match all)
        if event_types and event_type not in event_types:
            return False
        if service_ids and service_id and service_id not in service_ids:
            return False
        if categories and category and category not in categories:
            return False
        if agent_ids and agent_id and agent_id not in agent_ids:
            return False
        
        return True
    
    async def _send_to_connection(self, connection_id: str, message: Dict[str, Any]):
        """Send a message to a specific connection"""
        if connection_id in self._connections:
            try:
                await self._connections[connection_id].send_json(message)
            except Exception as e:
                logger.error(f"Failed to send to {connection_id}: {e}")
                raise
    
    def get_stats(self) -> Dict[str, Any]:
        """Get subscription manager statistics"""
        return {
            "active_connections": len(self._connections),
            "total_connections": self._stats["total_connections"],
            "total_events_broadcast": self._stats["total_events_broadcast"],
            "total_events_filtered": self._stats["total_events_filtered"],
            "connected_agents": [
                {
                    "connection_id": conn_id,
                    "agent_id": info.get("agent_id"),
                    "agent_name": info.get("agent_name"),
                    "connected_at": info.get("connected_at"),
                    "events_received": info.get("events_received", 0)
                }
                for conn_id, info in self._agents.items()
            ]
        }
    
    def get_connection_count(self) -> int:
        """Get number of active connections"""
        return len(self._connections)


# Global instance
anp_subscription_manager = ANPSubscriptionManager()
