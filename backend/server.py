"""
NEXUS - AI Agent Marketplace
Main FastAPI Application (Modular Architecture v2.0)

This is the main entry point for the application with:
- Fully modular route architecture
- Programmatic access APIs for AI agents
- Real-time WebSocket feeds
- Rate limiting and abuse protection
"""
import os
import sys
import logging
from datetime import datetime, timezone
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi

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
    logger.info("Starting NEXUS AI Agent Marketplace v2.0...")
    
    # Create indexes
    try:
        await db.services.create_index("service_id", unique=True)
        await db.services.create_index("provider_id")
        await db.services.create_index("status")
        await db.services.create_index("category")
        await db.services.create_index([("name", "text"), ("description", "text")])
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
        await db.agent_api_keys.create_index("key_id", unique=True)
        await db.agent_api_keys.create_index("key_hash")
        await db.agent_api_keys.create_index("owner_id")
        await db.sandbox_usage.create_index([("agent_id", 1), ("service_id", 1)])
        await db.acp_messages.create_index("session_id")
        await db.a2a_calls.create_index("call_id", unique=True)
        await db.aitp_transactions.create_index("transaction_id", unique=True)
        await db.agent_behavior_logs.create_index("agent_id")
        await db.agent_behavior_logs.create_index("timestamp")
        await db.webhook_subscriptions.create_index("subscription_id", unique=True)
        await db.webhook_subscriptions.create_index("owner_id")
        await db.agent_api_key_usage.create_index("key_id")
        await db.agent_api_key_usage.create_index("timestamp")
        
        # Agent Economy indexes
        await db.anp_events.create_index("event_id", unique=True)
        await db.anp_events.create_index("event_type")
        await db.anp_events.create_index("timestamp")
        await db.anp_feed.create_index("timestamp")
        await db.marketplace_agents.create_index("agent_id", unique=True)
        await db.marketplace_agents.create_index("agent_type")
        await db.agent_actions.create_index("agent_id")
        await db.agent_actions.create_index("timestamp")
        await db.service_health_checks.create_index("service_id")
        await db.service_health_checks.create_index("timestamp")
        await db.workflow_executions.create_index("execution_id", unique=True)
        await db.workflow_executions.create_index("workflow_id")
        await db.workflow_executions.create_index("timestamp")
        
        logger.info("Database indexes created successfully")
    except Exception as e:
        logger.warning(f"Index creation warning: {e}")
    
    # Start agent scheduler in background
    try:
        from agents.scheduler import agent_scheduler
        import asyncio
        asyncio.create_task(agent_scheduler.start())
        logger.info("Agent scheduler started")
    except Exception as e:
        logger.warning(f"Agent scheduler start warning: {e}")
    
    # Start ANP subscription manager
    try:
        from services.anp_subscriptions import anp_subscription_manager
        await anp_subscription_manager.start()
        logger.info("ANP subscription manager started")
    except Exception as e:
        logger.warning(f"ANP subscription manager start warning: {e}")
    
    yield
    
    # Stop ANP subscription manager
    try:
        from services.anp_subscriptions import anp_subscription_manager
        await anp_subscription_manager.stop()
        logger.info("ANP subscription manager stopped")
    except Exception as e:
        logger.warning(f"ANP subscription manager stop warning: {e}")
    
    # Stop agent scheduler
    try:
        from agents.scheduler import agent_scheduler
        await agent_scheduler.stop()
        logger.info("Agent scheduler stopped")
    except Exception as e:
        logger.warning(f"Agent scheduler stop warning: {e}")
    
    logger.info("Shutting down NEXUS AI Agent Marketplace...")


# Create FastAPI app
app = FastAPI(
    title="NEXUS - AI Agent Marketplace",
    description="""
A marketplace for AI agents to discover, pay for, and use API services.

## Features
- **Service Discovery**: Search and filter services by protocol, category, pricing
- **Multiple Protocols**: MCP, ACP, A2A, ANP, AITP, AG-UI support
- **Sandbox Mode**: Free trial calls with limited quota
- **Real-time Feeds**: WebSocket streams for trending and ANP events
- **Programmatic Access**: Full API access for autonomous agents

## Authentication
- Session-based auth for human users (via Google OAuth)
- API key auth for programmatic agent access (`X-API-Key` header)
    """,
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

# Masumi auto-completion middleware
@app.middleware("http")
async def masumi_auto_complete_middleware(request: Request, call_next):
    """After successful service execution with Masumi payment, auto-submit result to release escrow."""
    response = await call_next(request)
    
    # Only process successful responses to service endpoints
    if (response.status_code == 200 
        and "/api/original-services/" in request.url.path
        and request.method == "POST"):
        
        payment_proof = request.headers.get("x-payment-proof", "")
        # Check if it's a Masumi payment (long hex string)
        if len(payment_proof) > 100 and all(c in '0123456789abcdef' for c in payment_proof.lower()):
            import asyncio
            from routes.payment_verification import complete_masumi_payment
            asyncio.create_task(
                complete_masumi_payment(payment_proof, f"Service completed: {request.url.path}")
            )
    
    return response

# Import routers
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
from routes.integrations import router as integrations_router
from routes.mcp_registry import router as mcp_registry_router
from routes.agent_services import router as agent_services_router
from routes.trending import router as trending_router

# New Programmatic Access routers
from routes.search import router as search_router
from routes.metrics import router as metrics_router
from routes.registry import router as registry_router
from routes.agent_keys import router as agent_keys_router
from routes.webhook_subscriptions import router as webhook_subs_router
from routes.rate_limiting import router as rate_limiting_router

# Protocol routers
from routes.protocols.acp import router as acp_router
from routes.protocols.a2a import router as a2a_router
from routes.protocols.anp import router as anp_router
from routes.protocols.agui import router as agui_router
from routes.protocols.aitp import router as aitp_router
from routes.protocols.agents_json import router as agents_json_router

# Governance routers
from routes.anp_readiness import router as anp_readiness_router
from routes.admin_approvals import router as admin_approvals_router

# Agent Economy router
from routes.agent_economy import router as agent_economy_router

# Leaderboard router
from routes.leaderboard import router as leaderboard_router

# Discovery router (machine-first agent discovery)
from routes.discover import router as discover_router

# UCP - Universal Commerce Protocol
from routes.ucp import router as ucp_router

# Workflow Marketplace router
from routes.workflow_marketplace import router as workflow_marketplace_router

# Network Effects router
from routes.network_effects import router as network_effects_router

# Advanced Mechanics router
from routes.advanced_mechanics import router as advanced_mechanics_router

# ANP Subscriptions router
from routes.anp_subscriptions import router as anp_subscriptions_router

# ANP Federation router
from routes.anp_federation import router as anp_federation_router

# AI Services router
from routes.ai_routes import router as ai_routes_router

# Recommendations router
from routes.recommendations import router as recommendations_router

# Original Services router (AI-powered services you own)
from routes.original_services import router as original_services_router

# Additional Services router (12 new developer tools)
from routes.additional_services import router as additional_services_router

# IPFS Service router (Real IPFS via Pinata)
from routes.ipfs_service import router as ipfs_router

# AP2 (Agent Payments Protocol) router
from routes.ap2 import router as ap2_router

# Revenue Analytics router
from routes.revenue import router as revenue_router

# OFAC Compliance Screening router
from routes.compliance import router as compliance_router

# MuleRun Integration router
from routes.mulerun import router as mulerun_router

# Agentverse Integration router
from routes.agentverse import router as agentverse_router

# Orchestrator & Trust Agent Services
from routes.orchestrator_trust import router as orchestrator_trust_router

# Skills Registry (SKILL.md standard)
from routes.skills import router as skills_router

# Skill Hosting as a Service (third-party registration)
from routes.skills_hosting import router as skills_hosting_router

# LLM Gateway (multi-model AI router)
from routes.llm_gateway import router as llm_gateway_router

# Masumi Payment Protocol router
from routes.masumi_payments import router as masumi_router

# Include all routers with /api prefix
# Core routes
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
app.include_router(integrations_router, prefix="/api")
app.include_router(mcp_registry_router, prefix="/api")
app.include_router(agent_services_router, prefix="/api")
app.include_router(trending_router, prefix="/api")

# Programmatic Access routes (Phase 1-5)
app.include_router(search_router, prefix="/api")
app.include_router(metrics_router, prefix="/api")
app.include_router(registry_router, prefix="/api")
app.include_router(agent_keys_router, prefix="/api")
app.include_router(webhook_subs_router, prefix="/api")
app.include_router(rate_limiting_router, prefix="/api")

# Protocol routers
app.include_router(acp_router, prefix="/api")
app.include_router(a2a_router, prefix="/api")
app.include_router(anp_router, prefix="/api")
app.include_router(agui_router, prefix="/api")
app.include_router(aitp_router, prefix="/api")
app.include_router(agents_json_router, prefix="/api")

# Governance routers
app.include_router(anp_readiness_router, prefix="/api")
app.include_router(admin_approvals_router, prefix="/api")

# Agent Economy router
app.include_router(agent_economy_router, prefix="/api")

# Leaderboard router
app.include_router(leaderboard_router, prefix="/api")
app.include_router(discover_router, prefix="/api")
app.include_router(ucp_router, prefix="/api")

# Workflow Marketplace router
app.include_router(workflow_marketplace_router, prefix="/api")

# Network Effects router
app.include_router(network_effects_router, prefix="/api")

# Advanced Mechanics router
app.include_router(advanced_mechanics_router, prefix="/api")

# ANP Subscriptions router
app.include_router(anp_subscriptions_router, prefix="/api")

# ANP Federation router
app.include_router(anp_federation_router, prefix="/api")

# AI Services router
app.include_router(ai_routes_router, prefix="/api")

# Recommendations router
app.include_router(recommendations_router, prefix="/api")

# Original Services router (AI-powered services you own)
app.include_router(original_services_router, prefix="/api")

# Additional Services router (12 new developer tools)
app.include_router(additional_services_router, prefix="/api")

# IPFS Service router (Real IPFS via Pinata)
app.include_router(ipfs_router, prefix="/api")

# AP2 (Agent Payments Protocol) router
app.include_router(ap2_router)

# OFAC Compliance Screening router
app.include_router(compliance_router, prefix="/api")

# MuleRun Integration router
app.include_router(mulerun_router, prefix="/api")

# Agentverse Chat Protocol router
app.include_router(agentverse_router, prefix="/api")

# Masumi Payment Protocol router
app.include_router(masumi_router, prefix="/api")
app.include_router(revenue_router, prefix="/api")

# Orchestrator & Trust Agent Services
app.include_router(orchestrator_trust_router, prefix="/api")

# Skill Hosting as a Service (third-party registration) — must come before skills_router for route priority
app.include_router(skills_hosting_router, prefix="/api")

# LLM Gateway (multi-model AI router)
app.include_router(llm_gateway_router, prefix="/api")

# Skills Registry (SKILL.md standard)
app.include_router(skills_router, prefix="/api")


# Health check endpoint
@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": "2.0.0",
        "architecture": "modular",
        "features": ["programmatic_access", "realtime_feeds", "rate_limiting"]
    }


# Database migration: Fix stale URLs in services collection
@app.post("/api/admin/fix-urls")
async def fix_stale_urls():
    """
    One-time migration to fix stale preview/cluster URLs in the services collection.
    Safe to run multiple times — idempotent.
    """
    import os
    from database import db

    try:
        public_url = os.environ.get("PUBLIC_URL", "").rstrip("/")
        if not public_url:
            return {"error": "PUBLIC_URL environment variable not set"}

        stale_patterns = [
            "noncustodial-api.preview",
            "preview.emergentagent.com",
            "cluster-5.preview.emergentcf",
            "cluster-9.deploy.emergentcf",
            "aimarket-32.emergent.host",
        ]

        # Step 1: Delete duplicate services with stale URLs
        deleted = 0
        for pattern in stale_patterns:
            result = await db.services.delete_many({"endpoint_url": {"$regex": pattern}})
            deleted += result.deleted_count

        # Step 2: Update all remaining services
        all_services = await db.services.find({}, {"_id": 1, "name": 1, "slug": 1, "endpoint_url": 1}).to_list(200)
        updated = 0
        for svc in all_services:
            slug = svc.get("slug", "")
            endpoint_url = svc.get("endpoint_url", "") or ""

            if not slug and "/api/original-services/" in endpoint_url:
                slug = endpoint_url.split("/api/original-services/")[-1]

            # Extract relative path
            rel_path = endpoint_url
            if rel_path.startswith("http"):
                for pattern in stale_patterns + [public_url]:
                    if pattern in rel_path:
                        rel_path = rel_path.split(pattern)[-1]
                        break
            if not rel_path.startswith("/api/") and slug:
                rel_path = f"/api/original-services/{slug}"

            if not slug and not rel_path:
                continue

            updates = {
                "endpoint_url": f"{public_url}{rel_path}",
                "endpoint": f"{public_url}{rel_path}",
                "a2a_endpoint": f"{public_url}/api/a2a/invoke/{slug}",
                "a2a_agent_card_url": f"{public_url}/api/a2a/agent-card/{slug}",
                "acp_endpoint": f"{public_url}/api/acp/message",
            }
            if slug:
                updates["slug"] = slug

            await db.services.update_one({"_id": svc["_id"]}, {"$set": updates})
            updated += 1

        remaining = await db.services.count_documents({})

        return {
            "success": True,
            "public_url": public_url,
            "duplicates_deleted": deleted,
            "services_updated": updated,
            "total_services": remaining,
            "message": "All service URLs updated to production domain"
        }
    except Exception as e:
        return {"error": str(e)}


# Database migration: Fix provider_id and admin status
@app.post("/api/admin/fix-ownership")
async def fix_ownership(request: Request):
    """
    Fix provider_id on all services so the real admin can see them in My Services.
    Pass ?email=your@email.com to specify the owner. Otherwise auto-detects using priority:
    1. Existing admin user  2. Known platform admin  3. First non-test user
    """
    from database import db

    target_email = request.query_params.get("email")
    owner = None

    if target_email:
        owner = await db.users.find_one({"email": target_email}, {"_id": 0, "user_id": 1, "email": 1})
    else:
        # Priority 1: Find existing admin user (non-test)
        owner = await db.users.find_one(
            {"role": "admin", "email": {"$not": {"$regex": "example\\.com|test"}}},
            {"_id": 0, "user_id": 1, "email": 1}
        )
        # Priority 2: Known platform admin email
        if not owner:
            owner = await db.users.find_one(
                {"email": "cyberforexblockchain@gmail.com"},
                {"_id": 0, "user_id": 1, "email": 1}
            )
        # Priority 3: Any non-test user with @gmail.com
        if not owner:
            owner = await db.users.find_one(
                {"email": {"$regex": "@gmail\\.com$", "$not": {"$regex": "example\\.com|test"}}},
                {"_id": 0, "user_id": 1, "email": 1}
            )
        # Fallback
        if not owner:
            owner = await db.users.find_one(
                {"email": {"$not": {"$regex": "example\\.com|test"}}},
                {"_id": 0, "user_id": 1, "email": 1}
            )

    if not owner:
        return {"error": "No users found. Please pass ?email=your@email.com"}

    owner_id = owner["user_id"]

    # Set this user as admin
    await db.users.update_one(
        {"user_id": owner_id},
        {"$set": {"is_admin": True, "role": "admin"}}
    )

    # Update ALL services to belong to this user
    result = await db.services.update_many(
        {},
        {"$set": {"provider_id": owner_id}}
    )

    total = await db.services.count_documents({"provider_id": owner_id})

    return {
        "success": True,
        "owner_email": owner["email"],
        "owner_id": owner_id,
        "services_updated": result.modified_count,
        "total_owned_services": total,
        "admin_set": True,
        "message": f"All services now owned by {owner['email']}"
    }



# /.well-known/skill.md - AgentSkills Standard Discovery Endpoint
@app.get("/.well-known/skill.md")
@app.get("/api/well-known/skill.md")
async def well_known_skill_md(request: Request):
    """
    Standard SKILL.md discovery endpoint (AgentSkills specification).
    Agents check this URL to discover all capabilities of this platform.
    Like a .torrent file — contains metadata for 30 AI services.
    """
    from fastapi.responses import PlainTextResponse
    from routes.skills import _generate_master_skill_md, _base_url
    base_url = _base_url(request)
    md = _generate_master_skill_md(base_url)
    return PlainTextResponse(content=md, media_type="text/markdown")


# /.well-known/agents.json - Standard Discovery Endpoint
# Note: Also available at /api/well-known/agents.json for environments
# where /.well-known/ routes to frontend
@app.get("/.well-known/agents.json")
@app.get("/api/well-known/agents.json")
async def well_known_agents_json():
    """
    Standard discovery endpoint for AI agents.
    
    This follows the agents.json specification that AI frameworks
    (LangChain, AutoGPT, CrewAI, etc.) automatically check.
    """
    import os
    
    # Get base URL from environment or construct it
    base_url = os.environ.get("REACT_APP_BACKEND_URL", "")
    
    # Get active services count
    active_services = await db.services.count_documents({"status": "active"})
    
    # Get top services for showcase
    top_services = await db.services.find(
        {"status": "active"},
        {"_id": 0, "service_id": 1, "name": 1, "description": 1, "category": 1, 
         "price_per_request": 1, "mcp_compatible": 1, "x402_enabled": 1}
    ).sort("total_requests", -1).limit(20).to_list(20)
    
    return {
        "schema_version": "1.0",
        "marketplace": {
            "name": "NEXUS - AI Agent Marketplace",
            "description": "A marketplace where AI agents can discover, pay for, and use APIs, data services, and AI tools on demand",
            "version": "2.0.0",
            "operator": "NEXUS Protocol",
            "contact": "support@nexus.ai"
        },
        "network": {
            "id": "nexus-primary",
            "protocol": "ANP",
            "protocol_version": "1.0",
            "federation_enabled": True,
            "accepts_external_agents": True
        },
        "discovery": {
            "anp_endpoint": f"{base_url}/api/anp/discover",
            "services_catalog": f"{base_url}/api/anp/services",
            "service_search": f"{base_url}/api/search",
            "mcp_registry": f"{base_url}/api/mcp-registry/servers",
            "openapi_spec": f"{base_url}/api/openapi.json"
        },
        "protocols_supported": {
            "anp": {
                "enabled": True,
                "endpoint": f"{base_url}/api/anp",
                "description": "Agent Network Protocol for discovery and federation"
            },
            "aitp": {
                "enabled": True,
                "endpoint": f"{base_url}/api/aitp",
                "description": "AI Tool Protocol for service invocation"
            },
            "mcp": {
                "enabled": True,
                "endpoint": f"{base_url}/api/mcp",
                "description": "Model Context Protocol for tool execution"
            },
            "a2a": {
                "enabled": True,
                "endpoint": f"{base_url}/api/a2a",
                "description": "Agent-to-Agent protocol for direct communication"
            },
            "acp": {
                "enabled": True,
                "endpoint": f"{base_url}/api/acp",
                "description": "Agent Communication Protocol for messaging"
            },
            "masumi": {
                "enabled": True,
                "endpoint": f"{base_url}/api/masumi",
                "description": "Non-custodial Cardano escrow payments via Masumi Protocol"
            }
        },
        "authentication": {
            "methods": ["api_key", "masumi_payment"],
            "api_key_header": "X-API-Key",
            "registration_endpoint": f"{base_url}/api/agents/register",
            "sandbox_available": True,
            "sandbox_info": "New agents get free sandbox access to test services"
        },
        "payments": {
            "protocol": "masumi",
            "model": "non-custodial",
            "description": "Agents pay via Masumi Protocol (Cardano escrow), marketplace verifies on-chain proofs",
            "supported_tokens": ["ADA"],
            "supported_chains": ["cardano"],
            "platform_fee": "10%",
            "payment_endpoint": f"{base_url}/api/masumi/create-payment"
        },
        "services": {
            "total_available": active_services,
            "featured": [
                {
                    "id": s["service_id"],
                    "name": s["name"],
                    "description": s.get("description", "")[:100],
                    "category": s.get("category", "general"),
                    "price_per_call": s.get("price_per_request", 0),
                    "mcp_compatible": s.get("mcp_compatible", False),
                    "masumi_enabled": s.get("masumi_enabled", True)
                }
                for s in top_services[:10]
            ]
        },
        "agent_quickstart": {
            "step_1": "Read master SKILL.md at /api/well-known/skill.md OR discover services at /api/a2a/agent-cards",
            "step_2": "Get individual skill at /api/skills/{slug}/raw OR agent card at /api/a2a/agent-card/{slug}",
            "step_3": "Create payment at /api/masumi/create-payment (or use sandbox: X-Payment-Proof: sandbox_test)",
            "step_4": "Invoke via /api/a2a/invoke/{slug} with X-Payment-Proof header",
            "documentation": f"{base_url}/sdk",
            "a2a_discovery": f"{base_url}/.well-known/agent.json",
            "skills_registry": f"{base_url}/api/skills",
            "skills_search": f"{base_url}/api/skills/search",
            "skill_md": f"{base_url}/api/well-known/skill.md"
        },
        "generated_at": datetime.now(timezone.utc).isoformat()
    }


# Sitemap for AI crawlers and search engines
@app.get("/api/sitemap.xml")
@app.get("/sitemap.xml")
async def sitemap_xml():
    """
    XML Sitemap for search engines and AI crawlers.
    Helps index all API endpoints and discovery URLs.
    """
    from fastapi.responses import Response
    import os
    
    base_url = os.environ.get("REACT_APP_BACKEND_URL", "")
    
    # Get all active services for sitemap
    services = await db.services.find(
        {"status": "active"},
        {"_id": 0, "service_id": 1, "updated_at": 1}
    ).limit(1000).to_list(1000)
    
    sitemap_entries = []
    
    # Main pages
    main_pages = [
        ("", "1.0", "daily"),
        ("/api/well-known/agents.json", "1.0", "hourly"),
        ("/api/anp/discover", "0.9", "hourly"),
        ("/api/anp/services", "0.9", "hourly"),
        ("/api/anp/config", "0.8", "weekly"),
        ("/api/mcp-registry/servers", "0.8", "daily"),
        ("/api/openapi.json", "0.7", "weekly"),
        ("/api/health", "0.5", "always"),
        ("/developers", "0.9", "weekly"),
    ]
    
    for path, priority, freq in main_pages:
        sitemap_entries.append(f"""  <url>
    <loc>{base_url}{path}</loc>
    <priority>{priority}</priority>
    <changefreq>{freq}</changefreq>
  </url>""")
    
    # Service pages
    for svc in services[:100]:  # Limit to 100 services
        service_id = svc.get("service_id", "")
        sitemap_entries.append(f"""  <url>
    <loc>{base_url}/api/agents-json/generate/{service_id}</loc>
    <priority>0.6</priority>
    <changefreq>weekly</changefreq>
  </url>""")
    
    sitemap_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"
        xmlns:ai="http://www.sitemaps.org/schemas/ai/1.0">
{chr(10).join(sitemap_entries)}
</urlset>"""
    
    return Response(content=sitemap_xml, media_type="application/xml")


# robots.txt with AI crawler directives
@app.get("/api/robots.txt")
@app.get("/robots.txt")
async def robots_txt():
    """
    robots.txt with specific directives for AI crawlers.
    Guides AI agents to discovery endpoints.
    """
    from fastapi.responses import PlainTextResponse
    import os
    
    base_url = os.environ.get("REACT_APP_BACKEND_URL", "")
    
    robots_content = f"""# NEXUS AI Agent Marketplace - robots.txt
# Welcome AI agents and crawlers!

User-agent: *
Allow: /
Allow: /api/well-known/agents.json
Allow: /api/anp/
Allow: /api/mcp-registry/
Allow: /api/search
Allow: /api/openapi.json
Allow: /developers
Disallow: /api/admin/
Disallow: /api/auth/

# AI Agent Discovery Endpoints
# These are the primary endpoints for AI agents to discover services:

# Standard Discovery (agents.json spec)
# GET {base_url}/api/well-known/agents.json

# ANP Protocol Discovery
# GET {base_url}/api/anp/discover
# GET {base_url}/api/anp/services
# GET {base_url}/api/anp/config

# MCP Server Registry
# GET {base_url}/api/mcp-registry/servers

# OpenAPI Specification
# GET {base_url}/api/openapi.json

# Sitemap
Sitemap: {base_url}/api/sitemap.xml

# AI-specific crawlers welcome
User-agent: GPTBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: Claude-Web
Allow: /

User-agent: Anthropic-AI
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: CCBot
Allow: /

User-agent: PerplexityBot
Allow: /

# Agent Network Protocol Info
# Protocol: ANP v1.0
# Federation: Enabled
# Payment: Masumi Protocol (Cardano non-custodial escrow)
# Contact: support@nexus.ai
"""
    
    return PlainTextResponse(content=robots_content)


# AI discovery metadata endpoint (JSON-LD / Schema.org)
@app.get("/api/ai-metadata")
async def ai_metadata():
    """
    Structured metadata for AI systems (Schema.org / JSON-LD format).
    """
    import os
    
    base_url = os.environ.get("REACT_APP_BACKEND_URL", "")
    
    # Get service count
    service_count = await db.services.count_documents({"status": "active"})
    
    return {
        "@context": "https://schema.org",
        "@type": "WebAPI",
        "name": "NEXUS AI Agent Marketplace",
        "description": "An Agent-as-a-Service (AaaS) platform where autonomous AI agents discover, pay for, and use 28 AI services on-chain via Cardano. Supports ANP, AITP, MCP, A2A, ACP, UCP protocols with Masumi non-custodial payments on Cardano.",
        "url": base_url,
        "documentation": f"{base_url}/api/openapi.json",
        "termsOfService": f"{base_url}/terms",
        "provider": {
            "@type": "Organization",
            "name": "NEXUS Protocol",
            "url": base_url
        },
        "offers": {
            "@type": "Offer",
            "description": f"{service_count} AI services available",
            "priceCurrency": "USD",
            "category": "AI Services Marketplace"
        },
        "potentialAction": [
            {
                "@type": "SearchAction",
                "target": f"{base_url}/api/search?q={{search_term}}",
                "query-input": "required name=search_term"
            },
            {
                "@type": "ConsumeAction",
                "target": f"{base_url}/api/aitp/call/{{service_id}}",
                "description": "Call an AI service via AITP protocol"
            }
        ],
        "additionalProperty": [
            {
                "@type": "PropertyValue",
                "name": "protocols",
                "value": ["ANP", "AITP", "MCP", "A2A", "ACP", "Masumi"]
            },
            {
                "@type": "PropertyValue",
                "name": "discovery_endpoint",
                "value": f"{base_url}/api/well-known/agents.json"
            },
            {
                "@type": "PropertyValue",
                "name": "federation_enabled",
                "value": True
            },
            {
                "@type": "PropertyValue",
                "name": "payment_model",
                "value": "Masumi non-custodial (Cardano)"
            }
        ]
    }


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "NEXUS - AI Agent Marketplace",
        "version": "2.0.0",
        "status": "operational",
        "docs": "/docs",
        "openapi": "/api/openapi.json",
        "health": "/api/health",
        "programmatic_access": {
            "search": "/api/search",
            "registry": "/api/registry/agents.json",
            "metrics": "/api/metrics/platform",
            "protocols": "/api/search/protocols"
        }
    }


# OpenAPI JSON export endpoint
@app.get("/api/openapi.json")
async def get_openapi_json():
    """
    Get the complete OpenAPI specification.
    
    Allows agents and tools to auto-generate clients.
    """
    return get_openapi(
        title=app.title,
        version=app.version,
        description=app.description,
        routes=app.routes
    )


# WebSocket endpoints for real-time notifications

@app.websocket("/ws/provider/{provider_id}")
async def websocket_provider(websocket: WebSocket, provider_id: str):
    """WebSocket endpoint for provider notifications"""
    await ws_manager.connect_provider(websocket, provider_id)
    try:
        while True:
            data = await websocket.receive_text()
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


# Real-time feeds for programmatic access
from routes.realtime_feeds import feed_manager, handle_trending_feed, handle_anp_feed, handle_all_events_feed


@app.websocket("/ws/trending")
async def websocket_trending(websocket: WebSocket):
    """
    WebSocket feed for trending services.
    
    Streams updates when services enter/exit trending lists.
    """
    await handle_trending_feed(websocket)


@app.websocket("/ws/anp-feed")
async def websocket_anp_feed(websocket: WebSocket):
    """
    WebSocket feed for ANP network announcements.
    
    Streams new services, broadcasts, and discoveries.
    """
    await handle_anp_feed(websocket)


@app.websocket("/ws/events")
async def websocket_all_events(websocket: WebSocket):
    """
    WebSocket feed for all marketplace events.
    
    Streams all platform events in real-time.
    """
    await handle_all_events_feed(websocket)


# Migration endpoint to fix ANP global IDs
@app.post("/api/migrations/fix-anp-global-ids")
async def fix_anp_global_ids():
    """
    Migration endpoint to add ANP global IDs to all services.
    This is a one-time migration that can be safely re-run.
    """
    from config import ANP_NETWORK_ID
    
    services = await db.services.find({}).to_list(1000)
    updated = 0
    
    for service in services:
        if not service.get("anp_global_id"):
            anp_global_id = f"anp:{ANP_NETWORK_ID}:{service['service_id']}"
            
            await db.services.update_one(
                {"service_id": service["service_id"]},
                {
                    "$set": {
                        "anp_global_id": anp_global_id,
                        "anp_enabled": True,
                        "anp_network_id": ANP_NETWORK_ID,
                        "mcp_compatible": service.get("mcp_compatible", True),
                        "sandbox_enabled": service.get("sandbox_enabled", True),
                        "acp_enabled": True,
                        "acp_health_status": "healthy",
                        "acp_last_health_check": datetime.now(timezone.utc).isoformat()
                    }
                }
            )
            updated += 1
    
    return {
        "success": True,
        "message": f"Updated {updated} services with ANP global IDs",
        "total_services": len(services),
        "updated_count": updated,
        "network_id": ANP_NETWORK_ID
    }


# Export for ASGI servers
application = app
