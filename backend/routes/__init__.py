"""
Routes module - API endpoints
"""
from fastapi import APIRouter

# Create main API router
api_router = APIRouter(prefix="/api")

# Import and include all route modules
from .auth import router as auth_router
from .services import router as services_router
from .mcp import router as mcp_router
from .admin import router as admin_router
from .agent import router as agent_router
from .ai import router as ai_router
from .webhooks import router as webhooks_router
from .apikeys import router as apikeys_router
from .tiers import router as tiers_router
from .analytics import router as analytics_router
from .alerts import router as alerts_router
from .x402 import router as x402_router
from .mcp_registry import router as mcp_registry_router
from .integrations import router as integrations_router
from .sandbox import router as sandbox_router
from .trending import router as trending_router

# Protocol routers
from .protocols.acp import router as acp_router
from .protocols.a2a import router as a2a_router
from .protocols.anp import router as anp_router
from .protocols.agui import router as agui_router
from .protocols.aitp import router as aitp_router
from .protocols.agents_json import router as agents_json_router

# Include all routers
api_router.include_router(auth_router)
api_router.include_router(services_router)
api_router.include_router(mcp_router)
api_router.include_router(admin_router)
api_router.include_router(agent_router)
api_router.include_router(ai_router)
api_router.include_router(webhooks_router)
api_router.include_router(apikeys_router)
api_router.include_router(tiers_router)
api_router.include_router(analytics_router)
api_router.include_router(alerts_router)
api_router.include_router(x402_router)
api_router.include_router(mcp_registry_router)
api_router.include_router(integrations_router)
api_router.include_router(sandbox_router)
api_router.include_router(trending_router)
api_router.include_router(acp_router)
api_router.include_router(a2a_router)
api_router.include_router(anp_router)
api_router.include_router(agui_router)
api_router.include_router(aitp_router)
api_router.include_router(agents_json_router)

__all__ = ['api_router']
