"""
WebSocket Real-Time Feeds
Phase 2: Real-time event streams for agents
"""
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from typing import Optional, Set, Dict
import logging
import json
import asyncio

from database import db

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Real-Time Feeds"])


class FeedManager:
    """Manage WebSocket connections for real-time feeds"""
    
    def __init__(self):
        self.trending_connections: Set[WebSocket] = set()
        self.anp_connections: Set[WebSocket] = set()
        self.all_events_connections: Set[WebSocket] = set()
    
    async def connect_trending(self, websocket: WebSocket):
        await websocket.accept()
        self.trending_connections.add(websocket)
        logger.info(f"Trending feed connection: {len(self.trending_connections)} active")
    
    async def connect_anp(self, websocket: WebSocket):
        await websocket.accept()
        self.anp_connections.add(websocket)
        logger.info(f"ANP feed connection: {len(self.anp_connections)} active")
    
    async def connect_all(self, websocket: WebSocket):
        await websocket.accept()
        self.all_events_connections.add(websocket)
        logger.info(f"All events feed connection: {len(self.all_events_connections)} active")
    
    def disconnect_trending(self, websocket: WebSocket):
        self.trending_connections.discard(websocket)
    
    def disconnect_anp(self, websocket: WebSocket):
        self.anp_connections.discard(websocket)
    
    def disconnect_all(self, websocket: WebSocket):
        self.all_events_connections.discard(websocket)
    
    async def broadcast_trending(self, data: dict):
        """Broadcast to trending feed subscribers"""
        disconnected = set()
        for ws in self.trending_connections:
            try:
                await ws.send_json(data)
            except Exception:
                disconnected.add(ws)
        
        for ws in disconnected:
            self.trending_connections.discard(ws)
    
    async def broadcast_anp(self, data: dict):
        """Broadcast to ANP feed subscribers"""
        disconnected = set()
        for ws in self.anp_connections:
            try:
                await ws.send_json(data)
            except Exception:
                disconnected.add(ws)
        
        for ws in disconnected:
            self.anp_connections.discard(ws)
    
    async def broadcast_all(self, event_type: str, data: dict):
        """Broadcast to all events subscribers"""
        message = {
            "event": event_type,
            "data": data
        }
        
        disconnected = set()
        for ws in self.all_events_connections:
            try:
                await ws.send_json(message)
            except Exception:
                disconnected.add(ws)
        
        for ws in disconnected:
            self.all_events_connections.discard(ws)


# Global feed manager
feed_manager = FeedManager()


# Note: WebSocket routes are defined in server.py using the feed_manager
# These are helper functions for the WebSocket endpoints

async def handle_trending_feed(websocket: WebSocket):
    """Handle trending feed WebSocket connection"""
    await feed_manager.connect_trending(websocket)
    
    try:
        # Send initial trending data
        services = await db.services.find(
            {"status": "active"},
            {"_id": 0, "service_id": 1, "name": 1, "trending_score": 1, "total_requests": 1}
        ).sort("trending_score", -1).limit(20).to_list(20)
        
        await websocket.send_json({
            "type": "initial",
            "trending": services
        })
        
        # Keep connection alive and handle messages
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        feed_manager.disconnect_trending(websocket)


async def handle_anp_feed(websocket: WebSocket):
    """Handle ANP feed WebSocket connection"""
    await feed_manager.connect_anp(websocket)
    
    try:
        # Send initial ANP services
        services = await db.services.find(
            {"status": "active", "anp_enabled": True},
            {"_id": 0, "service_id": 1, "name": 1, "anp_global_id": 1}
        ).limit(50).to_list(50)
        
        await websocket.send_json({
            "type": "initial",
            "anp_services": services
        })
        
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        feed_manager.disconnect_anp(websocket)


async def handle_all_events_feed(websocket: WebSocket, event_filter: Optional[str] = None):
    """Handle all events feed WebSocket connection"""
    await feed_manager.connect_all(websocket)
    
    try:
        await websocket.send_json({
            "type": "connected",
            "filter": event_filter,
            "message": "Subscribed to all marketplace events"
        })
        
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        feed_manager.disconnect_all(websocket)


# Export feed manager for use in server.py
__all__ = ['feed_manager', 'handle_trending_feed', 'handle_anp_feed', 'handle_all_events_feed']
