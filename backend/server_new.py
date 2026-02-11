"""
NEXUS - AI Agent Marketplace
Main FastAPI Application

This is a refactored entry point. The application is being migrated to a modular structure:

/app/backend/
├── config.py          - Configuration and constants
├── database.py        - MongoDB connection
├── models/            - Pydantic models
├── routes/            - API endpoints (in progress)
│   └── protocols/     - Protocol-specific routes
├── services/          - Business logic services
└── utils/             - Utility functions

Migration Status:
- [x] config.py - Constants extracted
- [x] database.py - DB connection extracted
- [x] models/ - All models extracted
- [x] services/ - WebSocket, Email, Behavior, Alerts
- [x] utils/ - Auth, Webhooks, API Keys, Tiers, Rate Limiting
- [ ] routes/ - Endpoints (to be migrated)

Currently imports from server_original.py for backward compatibility.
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

# Import from original server (will be gradually replaced)
# This maintains backward compatibility during the migration
from server_original import (
    api_router,
    startup_db_client,
    shutdown_db_client,
    ws_provider,
    ws_admin
)

# Include the main API router
app.include_router(api_router)

# WebSocket endpoints (kept at app level)
app.websocket("/ws/provider/{user_id}")(ws_provider)
app.websocket("/ws/admin")(ws_admin)

# Startup/Shutdown events
app.add_event_handler("startup", startup_db_client)
app.add_event_handler("shutdown", shutdown_db_client)

# Health check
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
