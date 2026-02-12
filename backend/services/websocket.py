"""
WebSocket service for real-time notifications
"""
from fastapi import WebSocket
from enum import Enum
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)


class WSEventType(str, Enum):
    TOOL_USAGE = "tool_usage"
    PAYMENT_RECEIVED = "payment_received"
    NEW_AGENT = "new_agent"
    SERVICE_UPDATE = "service_update"
    SERVICE_STATUS = "service_status"  # For approval/rejection notifications
    TIER_WARNING = "tier_warning"
    RATE_LIMIT = "rate_limit"
    ACP_MESSAGE = "acp_message"
    A2A_CALL = "a2a_call"
    ANP_BROADCAST = "anp_broadcast"
    SANDBOX_CONVERSION = "sandbox_conversion"


class WebSocketManager:
    """Manage WebSocket connections for real-time notifications"""
    
    def __init__(self):
        self.provider_connections: Dict[str, List[WebSocket]] = {}
        self.admin_connections: List[WebSocket] = []
        self.channel_connections: Dict[str, List[WebSocket]] = {}  # For named channels
    
    async def connect_provider(self, websocket: WebSocket, provider_id: str):
        """Connect a provider to receive notifications"""
        await websocket.accept()
        if provider_id not in self.provider_connections:
            self.provider_connections[provider_id] = []
        self.provider_connections[provider_id].append(websocket)
        logger.info(f"Provider {provider_id} connected via WebSocket")
    
    async def connect_admin(self, websocket: WebSocket):
        """Connect an admin to receive platform-wide notifications"""
        await websocket.accept()
        self.admin_connections.append(websocket)
        logger.info("Admin connected via WebSocket")
    
    def disconnect_provider(self, websocket: WebSocket, provider_id: str):
        """Disconnect a provider"""
        if provider_id in self.provider_connections:
            if websocket in self.provider_connections[provider_id]:
                self.provider_connections[provider_id].remove(websocket)
            if not self.provider_connections[provider_id]:
                del self.provider_connections[provider_id]
        logger.info(f"Provider {provider_id} disconnected")
    
    def disconnect_admin(self, websocket: WebSocket):
        """Disconnect an admin"""
        if websocket in self.admin_connections:
            self.admin_connections.remove(websocket)
        logger.info("Admin disconnected")
    
    async def notify_provider(self, provider_id: str, message: dict):
        """Send a notification to a specific provider"""
        if provider_id in self.provider_connections:
            disconnected = []
            for connection in self.provider_connections[provider_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Failed to send to provider {provider_id}: {e}")
                    disconnected.append(connection)
            
            # Clean up disconnected
            for conn in disconnected:
                self.disconnect_provider(conn, provider_id)
    
    async def notify_admins(self, message: dict):
        """Send a notification to all admins"""
        disconnected = []
        for connection in self.admin_connections:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.error(f"Failed to send to admin: {e}")
                disconnected.append(connection)
        
        # Clean up disconnected
        for conn in disconnected:
            self.disconnect_admin(conn)
    
    async def notify_event(self, event_type: WSEventType, provider_id: str, data: dict):
        """Send a typed event notification"""
        message = {
            "event": event_type.value,
            "data": data
        }
        
        # Notify the specific provider
        await self.notify_provider(provider_id, message)
        
        # Also notify admins for certain events
        admin_events = [
            WSEventType.PAYMENT_RECEIVED,
            WSEventType.NEW_AGENT,
            WSEventType.SANDBOX_CONVERSION
        ]
        if event_type in admin_events:
            await self.notify_admins(message)
    
    async def broadcast(self, message: dict):
        """Broadcast a message to all connected providers and admins"""
        # Notify all providers
        for provider_id in list(self.provider_connections.keys()):
            await self.notify_provider(provider_id, message)
        
        # Notify all admins
        await self.notify_admins(message)
    
    async def subscribe_to_channel(self, websocket: WebSocket, channel: str):
        """Subscribe a websocket to a named channel"""
        if channel not in self.channel_connections:
            self.channel_connections[channel] = []
        if websocket not in self.channel_connections[channel]:
            self.channel_connections[channel].append(websocket)
        logger.debug(f"WebSocket subscribed to channel: {channel}")
    
    def unsubscribe_from_channel(self, websocket: WebSocket, channel: str):
        """Unsubscribe a websocket from a channel"""
        if channel in self.channel_connections:
            if websocket in self.channel_connections[channel]:
                self.channel_connections[channel].remove(websocket)
            if not self.channel_connections[channel]:
                del self.channel_connections[channel]
    
    async def broadcast_to_channel(self, channel: str, message: dict):
        """Broadcast a message to all subscribers of a channel"""
        if channel not in self.channel_connections:
            return
        
        disconnected = []
        for connection in self.channel_connections[channel]:
            try:
                await connection.send_json(message)
            except Exception as e:
                logger.debug(f"Failed to send to channel {channel}: {e}")
                disconnected.append(connection)
        
        # Clean up disconnected
        for conn in disconnected:
            self.unsubscribe_from_channel(conn, channel)


# Global WebSocket manager instance
ws_manager = WebSocketManager()
