"""
NEXUS - AI Agent Marketplace
Main FastAPI Application (Modular Architecture)

This is the main entry point for the application, using a fully modular
architecture with routes, services, and utilities organized into separate modules.
"""
import os
import sys
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Add backend to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from database import db
from services.websocket import ws_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler"""
    logger.info("Starting NEXUS AI Agent Marketplace...")
    
    # Create indexes
    try:
        await db.services.create_index("service_id", unique=True)
        await db.services.create_index("provider_id")
        await db.services.create_index("status")
        await db.services.create_index("category")
        await db.users.create_index("user_id", unique=True)
        await db.users.create_index("email", unique=True)
        await db.transactions.create_index("transaction_id", unique=True)
        await db.transactions.create_index("service_id")
        await db.transactions.create_index("agent_id")
        await db.transactions.create_index("created_at")
        await db.agent_balances.create_index("agent_id", unique=True)
        await db.agent_subscriptions.create_index("agent_id", unique=True)
        await db.webhooks.create_index("webhook_id", unique=True)
        await db.webhooks.create_index("provider_id")
        await db.api_keys.create_index("key_id", unique=True)
        await db.api_keys.create_index("key_hash")
        await db.sandbox_usage.create_index([("agent_id", 1), ("service_id", 1)])
        await db.acp_messages.create_index("session_id")
        await db.a2a_calls.create_index("call_id", unique=True)
        await db.anp_broadcasts.create_index("broadcast_id", unique=True)
        await db.aitp_transactions.create_index("transaction_id", unique=True)
        await db.agent_behavior_logs.create_index("agent_id")
        await db.agent_behavior_logs.create_index("timestamp")
        logger.info("Database indexes created successfully")
    except Exception as e:
        logger.warning(f"Index creation warning: {e}")
    
    yield
    
    logger.info("Shutting down NEXUS AI Agent Marketplace...")


# Create FastAPI app
app = FastAPI(
    title="NEXUS - AI Agent Marketplace",
    description="A marketplace for AI agents to discover, pay for, and use API services",
    version="2.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import and include routers
from routes.auth import router as auth_router
from routes.services import router as services_router
from routes.mcp import router as mcp_router
from routes.agent import router as agent_router
from routes.admin import router as admin_router
from routes.ai import router as ai_router
from routes.webhooks import router as webhooks_router
from routes.apikeys import router as apikeys_router
from routes.tiers import router as tiers_router
from routes.analytics import router as analytics_router
from routes.alerts import router as alerts_router
from routes.sandbox import router as sandbox_router
from routes.x402 import router as x402_router
from routes.integrations import router as integrations_router
from routes.mcp_registry import router as mcp_registry_router
from routes.agent_services import router as agent_services_router
from routes.trending import router as trending_router

# Protocol routers
from routes.protocols.acp import router as acp_router
from routes.protocols.a2a import router as a2a_router
from routes.protocols.anp import router as anp_router
from routes.protocols.agui import router as agui_router
from routes.protocols.aitp import router as aitp_router
from routes.protocols.agents_json import router as agents_json_router

# Include all routers with /api prefix
app.include_router(auth_router, prefix="/api")
app.include_router(services_router, prefix="/api")
app.include_router(mcp_router, prefix="/api")
app.include_router(agent_router, prefix="/api")
app.include_router(admin_router, prefix="/api")
app.include_router(ai_router, prefix="/api")
app.include_router(webhooks_router, prefix="/api")
app.include_router(apikeys_router, prefix="/api")
app.include_router(tiers_router, prefix="/api")
app.include_router(analytics_router, prefix="/api")
app.include_router(alerts_router, prefix="/api")
app.include_router(sandbox_router, prefix="/api")
app.include_router(x402_router, prefix="/api")
app.include_router(integrations_router, prefix="/api")
app.include_router(mcp_registry_router, prefix="/api")
app.include_router(agent_services_router, prefix="/api")
app.include_router(trending_router, prefix="/api")

# Protocol routers
app.include_router(acp_router, prefix="/api")
app.include_router(a2a_router, prefix="/api")
app.include_router(anp_router, prefix="/api")
app.include_router(agui_router, prefix="/api")
app.include_router(aitp_router, prefix="/api")
app.include_router(agents_json_router, prefix="/api")


# Health check endpoint
@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "version": "2.0.0", "architecture": "modular"}


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "NEXUS - AI Agent Marketplace",
        "version": "2.0.0",
        "status": "operational",
        "architecture": "modular",
        "docs": "/docs",
        "health": "/api/health"
    }


# WebSocket endpoints for real-time notifications
@app.websocket("/ws/provider/{provider_id}")
async def websocket_provider(websocket: WebSocket, provider_id: str):
    """WebSocket endpoint for provider notifications"""
    await ws_manager.connect_provider(websocket, provider_id)
    try:
        while True:
            data = await websocket.receive_text()
            # Handle ping/pong
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect_provider(websocket, provider_id)


@app.websocket("/ws/admin")
async def websocket_admin(websocket: WebSocket):
    """WebSocket endpoint for admin notifications"""
    await ws_manager.connect_admin(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        ws_manager.disconnect_admin(websocket)


# Export for ASGI servers
application = app
