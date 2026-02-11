"""WebSocket connection manager"""
import logging
from typing import Dict, List
from datetime import datetime, timezone
from fastapi import WebSocket

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages WebSocket connections for real-time notifications"""
    
    def __init__(self):
        self.provider_connections: Dict[str, List[WebSocket]] = {}
        self.admin_connections: List[WebSocket] = []
        
    async def connect_provider(self, websocket: WebSocket, user_id: str):
        await websocket.accept()
        if user_id not in self.provider_connections:
            self.provider_connections[user_id] = []
        self.provider_connections[user_id].append(websocket)
        logger.info(f"Provider {user_id} connected via WebSocket")
        
    async def connect_admin(self, websocket: WebSocket):
        await websocket.accept()
        self.admin_connections.append(websocket)
        logger.info("Admin connected via WebSocket")
        
    def disconnect_provider(self, websocket: WebSocket, user_id: str):
        if user_id in self.provider_connections:
            if websocket in self.provider_connections[user_id]:
                self.provider_connections[user_id].remove(websocket)
            if not self.provider_connections[user_id]:
                del self.provider_connections[user_id]
        logger.info(f"Provider {user_id} disconnected from WebSocket")
        
    def disconnect_admin(self, websocket: WebSocket):
        if websocket in self.admin_connections:
            self.admin_connections.remove(websocket)
        logger.info("Admin disconnected from WebSocket")
        
    async def send_to_provider(self, user_id: str, event: dict):
        if user_id in self.provider_connections:
            disconnected = []
            for connection in self.provider_connections[user_id]:
                try:
                    await connection.send_json(event)
                except Exception:
                    disconnected.append(connection)
            for conn in disconnected:
                self.disconnect_provider(conn, user_id)
                
    async def broadcast_to_admins(self, event: dict):
        disconnected = []
        for connection in self.admin_connections:
            try:
                await connection.send_json(event)
            except Exception:
                disconnected.append(connection)
        for conn in disconnected:
            self.disconnect_admin(conn)
            
    async def notify_event(self, event_type: str, provider_id: str, data: dict):
        event = {
            "type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": data
        }
        await self.send_to_provider(provider_id, event)
        await self.broadcast_to_admins({**event, "provider_id": provider_id})


class WSEventType:
    TOOL_USAGE = "tool_usage"
    PAYMENT_RECEIVED = "payment_received"
    ERROR = "error"
    LIMIT_THRESHOLD = "limit_threshold"
    SERVICE_STATUS = "service_status"
    NEW_AGENT = "new_agent"


# Global instance
ws_manager = ConnectionManager()
