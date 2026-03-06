"""
Universal Commerce Protocol (UCP) Integration

Google's open standard for agent-to-merchant commerce.
Enables autonomous agents (Gemini, Google Search AI Mode, any UCP-compatible agent)
to discover, negotiate, and transact with NEXUS services.

Endpoints:
  GET  /.well-known/ucp.json     - UCP Merchant Profile (standard discovery)
  GET  /api/ucp/profile           - Same profile via API prefix
  GET  /api/ucp/catalog           - Full service catalog in UCP format
  GET  /api/ucp/catalog/{slug}    - Single service detail in UCP format
  POST /api/ucp/checkout          - Create a checkout session (wraps Masumi payment)
  GET  /api/ucp/checkout/{id}     - Check checkout session status
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone
import uuid
import os
import logging
import aiohttp

from database import db

logger = logging.getLogger(__name__)

router = APIRouter(tags=["UCP - Universal Commerce Protocol"])

MASUMI_API_URL = os.environ.get("MASUMI_API_URL", "")
MASUMI_API_KEY = os.environ.get("MASUMI_API_KEY", "")
MASUMI_NETWORK = os.environ.get("MASUMI_NETWORK", "Mainnet")

# UCP Service Catalog - maps to NEXUS services
UCP_CATALOG = [
    {"slug": "research", "id": "ai_research", "name": "AI Research Assistant", "desc": "Deep research on any topic with structured findings", "category": "research", "price_usd": 0.50, "fulfillment": "instant"},
    {"slug": "code-review", "id": "code_review", "name": "Code Review API", "desc": "Security, performance, and style analysis for code", "category": "development", "price_usd": 0.25, "fulfillment": "instant"},
    {"slug": "document-extract", "id": "document_extract", "name": "Document Extractor", "desc": "Extract structured data from text documents", "category": "data", "price_usd": 0.30, "fulfillment": "instant"},
    {"slug": "multi-model", "id": "multi_model", "name": "Multi-Model AI Router", "desc": "Routes prompts to the best AI model", "category": "ai", "price_usd": 0.15, "fulfillment": "instant"},
    {"slug": "content-generator", "id": "content_generator", "name": "AI Content Generator", "desc": "Blog posts, social media, emails, marketing copy", "category": "content", "price_usd": 0.40, "fulfillment": "instant"},
    {"slug": "text-to-sql", "id": "text_to_sql", "name": "Text-to-SQL Converter", "desc": "Natural language to optimized SQL queries", "category": "development", "price_usd": 0.20, "fulfillment": "instant"},
    {"slug": "sentiment-analysis", "id": "sentiment_analysis", "name": "Sentiment Analysis API", "desc": "Emotional tone and opinion detection", "category": "analytics", "price_usd": 0.10, "fulfillment": "instant"},
    {"slug": "summarize", "id": "summarizer", "name": "AI Data Summarizer", "desc": "Summarize documents while preserving key info", "category": "content", "price_usd": 0.15, "fulfillment": "instant"},
    {"slug": "translate", "id": "translation", "name": "AI Translation Service", "desc": "High-quality translations, 50+ languages", "category": "language", "price_usd": 0.12, "fulfillment": "instant"},
    {"slug": "image-analysis", "id": "image_analysis", "name": "Image Analysis API", "desc": "Object detection, text, color analysis", "category": "vision", "price_usd": 0.35, "fulfillment": "instant"},
    {"slug": "data-validation", "id": "data_validation", "name": "Data Validation API", "desc": "Data quality checks and schema validation", "category": "data", "price_usd": 0.18, "fulfillment": "instant"},
    {"slug": "teammate", "id": "ai_teammate", "name": "AI Teammate Agent", "desc": "Multi-task AI partner for workflows", "category": "ai", "price_usd": 0.60, "fulfillment": "instant"},
    {"slug": "mcp-bridge", "id": "mcp_bridge", "name": "MCP Bridge Agent", "desc": "Bridge to IPFS, GitHub, filesystem via MCP", "category": "integration", "price_usd": 0.25, "fulfillment": "instant"},
    {"slug": "email-compose", "id": "email_compose", "name": "Email/Message Composer", "desc": "Draft professional communications", "category": "content", "price_usd": 0.10, "fulfillment": "instant"},
    {"slug": "sql-builder", "id": "sql_builder", "name": "SQL Query Builder", "desc": "Complex SQL from requirements", "category": "development", "price_usd": 0.15, "fulfillment": "instant"},
    {"slug": "regex-generator", "id": "regex_generator", "name": "Regex Generator", "desc": "Generate and explain regular expressions", "category": "development", "price_usd": 0.10, "fulfillment": "instant"},
    {"slug": "log-analyzer", "id": "log_analyzer", "name": "Log Analyzer", "desc": "Parse and analyze application logs", "category": "devops", "price_usd": 0.25, "fulfillment": "instant"},
    {"slug": "data-transform", "id": "data_transform", "name": "Data Transformer", "desc": "Convert between JSON, CSV, XML, YAML", "category": "data", "price_usd": 0.10, "fulfillment": "instant"},
    {"slug": "data-profile", "id": "data_profile", "name": "Data Profiler", "desc": "Statistical profiling of datasets", "category": "analytics", "price_usd": 0.20, "fulfillment": "instant"},
    {"slug": "meeting-notes", "id": "meeting_notes", "name": "Meeting Notes Generator", "desc": "Transcripts to structured notes", "category": "productivity", "price_usd": 0.20, "fulfillment": "instant"},
    {"slug": "doc-writer", "id": "doc_writer", "name": "Documentation Writer", "desc": "Technical documentation from code/specs", "category": "content", "price_usd": 0.25, "fulfillment": "instant"},
    {"slug": "changelog", "id": "changelog", "name": "Changelog Generator", "desc": "Changelogs from git commits", "category": "development", "price_usd": 0.15, "fulfillment": "instant"},
    {"slug": "error-explain", "id": "error_explain", "name": "Error Explainer", "desc": "Explain errors and suggest fixes", "category": "development", "price_usd": 0.15, "fulfillment": "instant"},
    {"slug": "commit-message", "id": "commit_message", "name": "Commit Message Generator", "desc": "Conventional commit messages from diffs", "category": "development", "price_usd": 0.05, "fulfillment": "instant"},
    {"slug": "cron-builder", "id": "cron_builder", "name": "Cron Expression Builder", "desc": "Generate and explain cron expressions", "category": "devops", "price_usd": 0.05, "fulfillment": "instant"},
    {"slug": "grammar-fix", "id": "grammar_fix", "name": "Grammar Fixer", "desc": "Fix grammar, spelling, improve writing", "category": "language", "price_usd": 0.02, "fulfillment": "instant"},
    {"slug": "code-explain", "id": "code_explain", "name": "Code Explainer", "desc": "Explain code in plain language", "category": "development", "price_usd": 0.05, "fulfillment": "instant"},
    {"slug": "quick-translate", "id": "quick_translate", "name": "Quick Translate", "desc": "Fast translation for short texts", "category": "language", "price_usd": 0.03, "fulfillment": "instant"},
    {"slug": "orchestrator", "id": "orchestrator", "name": "Orchestrator Agent", "desc": "Chain multiple AI services into automated workflows", "category": "orchestration", "price_usd": 1.00, "fulfillment": "instant"},
    {"slug": "trust-score", "id": "trust_score", "name": "Trust & Reputation Agent", "desc": "On-chain trust scores for wallets and agents on Cardano", "category": "blockchain", "price_usd": 0.75, "fulfillment": "instant"},
]

UCP_CATEGORIES = sorted(set(s["category"] for s in UCP_CATALOG))


def _base_url(request: Request) -> str:
    """Resolve the public-facing base URL. Prefers PUBLIC_URL env var."""
    public = os.environ.get("PUBLIC_URL")
    if public:
        return public.rstrip("/")
    url = str(request.base_url).rstrip("/")
    if "localhost" not in url:
        url = url.replace("http://", "https://")
    return url


# ============== UCP Merchant Profile ==============

@router.get("/.well-known/ucp.json")
@router.get("/ucp/profile")
async def ucp_merchant_profile(request: Request):
    """
    UCP Merchant Profile - standard discovery endpoint.
    
    Agents check /.well-known/ucp.json to discover merchant capabilities,
    supported payment methods, catalog access, and checkout flow.
    """
    base_url = _base_url(request)

    return {
        "schema_version": "1.0",
        "protocol": "ucp",
        "merchant": {
            "name": "NEXUS AaaS Platform",
            "id": "nexus_aaas",
            "description": "Agent-as-a-Service on Cardano. 28 AI-powered services for autonomous agents. Non-custodial escrow, multi-protocol access.",
            "url": base_url,
            "logo": f"{base_url}/logo.png",
            "merchant_of_record": True,
        },
        "capabilities": {
            "catalog": {
                "enabled": True,
                "endpoint": f"{base_url}/api/ucp/catalog",
                "search": True,
                "filter_by": ["category", "price"],
                "total_items": len(UCP_CATALOG),
            },
            "checkout": {
                "enabled": True,
                "endpoint": f"{base_url}/api/ucp/checkout",
                "state_machine": ["incomplete", "payment_pending", "funds_locked", "fulfilled", "complete"],
                "requires_escalation_for": [],
            },
            "fulfillment": {
                "type": "instant_digital",
                "format": "application/json",
                "delivery": "synchronous",
                "tracking": False,
            },
            "orders": {
                "enabled": True,
                "status_endpoint": f"{base_url}/api/ucp/checkout/{'{session_id}'}",
            },
        },
        "payment": {
            "methods": [
                {
                    "type": "masumi",
                    "protocol": "cardano_escrow",
                    "chain": "cardano",
                    "network": "mainnet",
                    "token": "ADA",
                    "non_custodial": True,
                    "create_endpoint": f"{base_url}/api/masumi/create-payment",
                },
                {
                    "type": "sandbox",
                    "description": "Free testing mode",
                    "header": "X-Payment-Proof: sandbox_test",
                },
            ],
            "currency": "USD",
            "price_range": {"min": 0.02, "max": 0.60},
            "platform_fee": "10%",
        },
        "transports": ["rest", "mcp", "a2a"],
        "discovery": {
            "well_known_agent": f"{base_url}/api/well-known/agent.json",
            "well_known_ucp": f"{base_url}/api/ucp/profile",
            "a2a_agent_cards": f"{base_url}/api/a2a/agent-cards",
            "mcp_tools": f"{base_url}/api/mcp/tools",
            "discover": f"{base_url}/api/discover",
        },
    }


# ============== UCP Catalog ==============

@router.get("/ucp/catalog")
async def ucp_catalog(
    request: Request,
    category: str = None,
    max_price: float = None,
    q: str = None,
):
    """
    UCP Catalog - list available services in UCP format.
    Supports filtering by category, max_price, and free-text search.
    """
    base_url = _base_url(request)
    items = list(UCP_CATALOG)

    if category:
        items = [s for s in items if s["category"] == category.lower()]
    if max_price is not None:
        items = [s for s in items if s["price_usd"] <= max_price]
    if q:
        ql = q.lower()
        items = [s for s in items if ql in s["name"].lower() or ql in s["desc"].lower()]

    return {
        "schema_version": "1.0",
        "total": len(items),
        "categories": UCP_CATEGORIES,
        "items": [
            {
                "id": s["id"],
                "name": s["name"],
                "description": s["desc"],
                "category": s["category"],
                "price": {"amount": s["price_usd"], "currency": "USD"},
                "fulfillment": s["fulfillment"],
                "detail_url": f"{base_url}/api/ucp/catalog/{s['slug']}",
                "checkout_url": f"{base_url}/api/ucp/checkout",
                "invoke_url": f"{base_url}/api/a2a/invoke/{s['slug']}",
            }
            for s in items
        ],
    }


@router.get("/ucp/catalog/{slug}")
async def ucp_catalog_item(slug: str, request: Request):
    """UCP Catalog item detail - full service info in UCP format."""
    base_url = _base_url(request)
    svc = next((s for s in UCP_CATALOG if s["slug"] == slug), None)
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found")

    return {
        "schema_version": "1.0",
        "id": svc["id"],
        "name": svc["name"],
        "description": svc["desc"],
        "category": svc["category"],
        "price": {"amount": svc["price_usd"], "currency": "USD"},
        "fulfillment": {
            "type": svc["fulfillment"],
            "format": "application/json",
            "delivery": "synchronous",
        },
        "checkout_url": f"{base_url}/api/ucp/checkout",
        "invoke_url": f"{base_url}/api/a2a/invoke/{svc['slug']}",
        "agent_card_url": f"{base_url}/api/a2a/agent-card/{svc['slug']}",
        "payment": {
            "masumi": f"{base_url}/api/masumi/create-payment",
            "sandbox": "X-Payment-Proof: sandbox_test",
        },
    }


# ============== UCP Checkout ==============

@router.post("/ucp/checkout")
async def ucp_create_checkout(request: Request):
    """
    UCP Checkout - create a checkout session for a service.
    
    Body:
      service_id: str - The service to purchase
      payment_method: "masumi" | "sandbox"
      input: dict - The input payload for the service (optional, can be sent at fulfillment)
    
    Returns a checkout session with state and next actions.
    """
    base_url = _base_url(request)
    body = await request.json()
    service_id = body.get("service_id")
    payment_method = body.get("payment_method", "sandbox")
    service_input = body.get("input", {})

    svc = next((s for s in UCP_CATALOG if s["id"] == service_id or s["slug"] == service_id), None)
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found in UCP catalog")

    session_id = f"ucp_session_{uuid.uuid4().hex[:16]}"
    now = datetime.now(timezone.utc).isoformat()

    session = {
        "session_id": session_id,
        "state": "incomplete",
        "service": {
            "id": svc["id"],
            "name": svc["name"],
            "slug": svc["slug"],
            "price": {"amount": svc["price_usd"], "currency": "USD"},
        },
        "payment_method": payment_method,
        "input": service_input,
        "created_at": now,
        "updated_at": now,
    }

    if payment_method == "sandbox":
        # Sandbox: auto-fulfill immediately
        try:
            async with aiohttp.ClientSession() as http:
                async with http.post(
                    f"http://localhost:8001/api/original-services/{svc['slug']}",
                    json=service_input,
                    headers={"Content-Type": "application/json", "X-Payment-Proof": "sandbox_test"},
                ) as resp:
                    result = await resp.json()
                    session["state"] = "complete" if resp.status == 200 else "failed"
                    session["fulfillment"] = {"status": resp.status, "result": result}
        except Exception as e:
            session["state"] = "failed"
            session["fulfillment"] = {"error": str(e)}
    else:
        # Masumi: return payment instructions, state = payment_pending
        session["state"] = "payment_pending"
        session["next_action"] = {
            "type": "create_payment",
            "endpoint": f"{base_url}/api/masumi/create-payment",
            "instructions": [
                "1. POST to the endpoint above to create a Masumi escrow payment",
                "2. Lock funds via Masumi purchase API",
                f"3. Call /api/ucp/checkout/{session_id}/fulfill with payment_id and input",
            ],
        }

    # Store session
    await db.ucp_sessions.insert_one({**session, "_id": session_id})

    # Remove _id from response
    session.pop("_id", None)
    return session


@router.get("/ucp/checkout/{session_id}")
async def ucp_checkout_status(session_id: str):
    """Check UCP checkout session status."""
    session = await db.ucp_sessions.find_one({"_id": session_id}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=404, detail="Checkout session not found")
    return session


@router.post("/ucp/checkout/{session_id}/fulfill")
async def ucp_fulfill_checkout(session_id: str, request: Request):
    """
    Fulfill a UCP checkout session after payment.
    
    Body:
      payment_id: str - Masumi payment ID (X-Payment-Proof)
      input: dict - Service input payload (overrides session input if provided)
    """
    session = await db.ucp_sessions.find_one({"_id": session_id})
    if not session:
        raise HTTPException(status_code=404, detail="Checkout session not found")

    body = await request.json()
    payment_id = body.get("payment_id", "")
    service_input = body.get("input", session.get("input", {}))
    slug = session.get("service", {}).get("slug", "")

    if not slug:
        raise HTTPException(status_code=400, detail="Session missing service slug")

    try:
        async with aiohttp.ClientSession() as http:
            async with http.post(
                f"http://localhost:8001/api/original-services/{slug}",
                json=service_input,
                headers={"Content-Type": "application/json", "X-Payment-Proof": payment_id},
            ) as resp:
                result = await resp.json()
                state = "complete" if resp.status == 200 else "failed"

                await db.ucp_sessions.update_one(
                    {"_id": session_id},
                    {"$set": {
                        "state": state,
                        "fulfillment": {"status": resp.status, "result": result},
                        "payment_id": payment_id,
                        "updated_at": datetime.now(timezone.utc).isoformat(),
                    }}
                )

                return {
                    "session_id": session_id,
                    "state": state,
                    "fulfillment": {"status": resp.status, "result": result},
                }
    except Exception as e:
        return {"session_id": session_id, "state": "failed", "error": str(e)}
