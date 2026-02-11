"""
NEXUS - AI Agent Marketplace
Main FastAPI Application Entry Point

Refactored modular structure (in progress):
├── config.py          - Configuration and constants
├── database.py        - MongoDB connection
├── models/            - Pydantic models
├── services/          - Business logic services
├── utils/             - Utility functions
└── routes/            - API endpoints (pending full migration)

This file imports from server_monolith.py for backward compatibility.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="NEXUS - AI Agent Marketplace",
    description="A marketplace for AI agents to discover and pay for API services",
    version="2.0.0"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import from monolith (maintains backward compatibility)
from server_monolith import (
    api_router,
    startup_db_client,
    shutdown_db_client,
    ws_provider,
    ws_admin
)

# Include the main API router
app.include_router(api_router)

# WebSocket endpoints
app.websocket("/ws/provider/{user_id}")(ws_provider)
app.websocket("/ws/admin")(ws_admin)

# Startup/Shutdown events
app.add_event_handler("startup", startup_db_client)
app.add_event_handler("shutdown", shutdown_db_client)

# Health check endpoints
@app.get("/")
async def root():
    return {
        "name": "NEXUS API",
        "version": "2.0.0",
        "status": "healthy",
        "docs": "/docs"
    }

@app.get("/health")
async def health():
    return {"status": "healthy"}
