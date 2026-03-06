"""
A2A (Agent-to-Agent) Protocol routes
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone
import uuid
import logging
import os

from database import db
from routes.auth import require_auth
from services.websocket import ws_manager, WSEventType
from utils.webhooks import trigger_webhooks

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/a2a", tags=["A2A Protocol"])


def _resolve_base_url(request: Request) -> str:
    """Resolve the public-facing base URL. Prefers PUBLIC_URL env var to avoid stale internal cluster URLs."""
    public = os.environ.get("PUBLIC_URL")
    if public:
        return public.rstrip("/")
    url = str(request.base_url).rstrip("/")
    if "localhost" not in url:
        url = url.replace("http://", "https://")
    return url


@router.get("/services")
async def list_a2a_services():
    """List all A2A-enabled services"""
    services = await db.services.find(
        {"status": "active", "a2a_enabled": True},
        {"_id": 0}
    ).to_list(1000)
    
    return {
        "services": [
            {
                "service_id": s["service_id"],
                "name": s["name"],
                "description": s["description"],
                "a2a_endpoint": s.get("a2a_endpoint"),
                "a2a_callable_by": s.get("a2a_callable_by", []),
                "a2a_can_call": s.get("a2a_can_call", []),
                "a2a_workflow_metadata": s.get("a2a_workflow_metadata"),
                "a2a_call_count": s.get("a2a_call_count", 0),
                "a2a_called_by_count": s.get("a2a_called_by_count", 0),
                "price_per_request": s.get("price_per_request", 0)
            }
            for s in services
        ],
        "total": len(services),
        "protocol": "A2A",
        "version": "1.0"
    }


@router.post("/call/{target_service_id}")
async def a2a_call(target_service_id: str, request: Request):
    """Make an A2A call from one service to another"""
    body = await request.json()
    
    target_service = await db.services.find_one(
        {"service_id": target_service_id, "a2a_enabled": True},
        {"_id": 0}
    )
    
    if not target_service:
        raise HTTPException(status_code=404, detail="A2A-enabled target service not found")
    
    caller_service_id = body.get("caller_service_id")
    caller_agent_id = body.get("caller_agent_id")
    payload = body.get("payload", {})
    workflow_context = body.get("workflow_context")
    
    if not caller_agent_id:
        raise HTTPException(status_code=400, detail="caller_agent_id required")
    
    # Check if caller is allowed
    callable_by = target_service.get("a2a_callable_by", [])
    if callable_by and caller_service_id and caller_service_id not in callable_by:
        raise HTTPException(
            status_code=403, 
            detail=f"Service {caller_service_id} is not authorized to call this service"
        )
    
    call_id = f"a2a_call_{uuid.uuid4().hex[:16]}"
    now = datetime.now(timezone.utc).isoformat()
    
    # Log the A2A call
    a2a_call_doc = {
        "call_id": call_id,
        "caller_service_id": caller_service_id,
        "caller_agent_id": caller_agent_id,
        "target_service_id": target_service_id,
        "payload": payload,
        "workflow_context": workflow_context,
        "timestamp": now,
        "status": "completed"
    }
    await db.a2a_calls.insert_one(a2a_call_doc)
    
    # Update stats
    await db.services.update_one(
        {"service_id": target_service_id},
        {"$inc": {"a2a_called_by_count": 1}}
    )
    
    if caller_service_id:
        await db.services.update_one(
            {"service_id": caller_service_id},
            {"$inc": {"a2a_call_count": 1}}
        )
    
    # Mock response
    response_payload = {
        "status": "success",
        "data": f"A2A response from {target_service['name']}",
        "input_received": payload,
        "workflow_context": workflow_context
    }
    
    # Trigger webhooks
    await trigger_webhooks(
        provider_id=target_service["provider_id"],
        event_type="a2a.call",
        payload={
            "call_id": call_id,
            "caller_service_id": caller_service_id,
            "caller_agent_id": caller_agent_id,
            "target_service_id": target_service_id
        }
    )
    
    # WebSocket notification
    await ws_manager.notify_event(
        WSEventType.A2A_CALL,
        target_service["provider_id"],
        {
            "call_id": call_id,
            "target_service": target_service["name"],
            "caller_agent_id": caller_agent_id
        }
    )
    
    return {
        "success": True,
        "call_id": call_id,
        "response": response_payload,
        "timestamp": now
    }


@router.get("/graph")
async def get_a2a_graph():
    """Get the A2A service interaction graph"""
    services = await db.services.find(
        {"status": "active", "a2a_enabled": True},
        {"_id": 0, "service_id": 1, "name": 1, "a2a_callable_by": 1, "a2a_can_call": 1}
    ).to_list(1000)
    
    nodes = []
    edges = []
    
    service_map = {s["service_id"]: s["name"] for s in services}
    
    for service in services:
        nodes.append({
            "id": service["service_id"],
            "label": service["name"]
        })
        
        for target in service.get("a2a_can_call", []):
            if target in service_map:
                edges.append({
                    "source": service["service_id"],
                    "target": target,
                    "type": "can_call"
                })
    
    return {
        "nodes": nodes,
        "edges": edges,
        "total_services": len(nodes),
        "total_connections": len(edges)
    }


@router.get("/calls/{service_id}")
async def get_a2a_calls_for_service(service_id: str, limit: int = 50):
    """Get recent A2A calls for a service (as caller or target)"""
    calls = await db.a2a_calls.find(
        {
            "$or": [
                {"caller_service_id": service_id},
                {"target_service_id": service_id}
            ]
        },
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    return {
        "service_id": service_id,
        "calls": calls,
        "count": len(calls)
    }


@router.post("/workflow")
async def create_a2a_workflow(request: Request):
    """Create a workflow definition for A2A orchestration"""
    user = await require_auth(request)
    body = await request.json()
    
    workflow_id = f"wf_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc).isoformat()
    
    workflow_doc = {
        "workflow_id": workflow_id,
        "name": body.get("name", "Unnamed Workflow"),
        "description": body.get("description", ""),
        "creator_id": user.user_id,
        "steps": body.get("steps", []),
        "created_at": now,
        "updated_at": now,
        "execution_count": 0
    }
    
    await db.a2a_workflows.insert_one(workflow_doc)
    del workflow_doc["_id"]
    
    return workflow_doc


@router.get("/workflows")
async def list_a2a_workflows(request: Request):
    """List A2A workflows"""
    workflows = await db.a2a_workflows.find(
        {},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    
    return {"workflows": workflows}


# ============== A2A Service Catalog ==============
# All 29 original services with their A2A metadata

A2A_SERVICE_CATALOG = [
    {"slug": "research", "id": "ai_research", "name": "AI Research Assistant", "desc": "Deep research on any topic with structured findings and recommendations", "input": {"topic": "string", "depth": "quick|standard|comprehensive", "format": "structured|narrative|bullets"}, "price": "0.50"},
    {"slug": "code-review", "id": "code_review", "name": "Code Review API", "desc": "Security, performance, and style analysis for code", "input": {"code": "string", "language": "string", "checks": ["security","performance","style"]}, "price": "0.25"},
    {"slug": "document-extract", "id": "document_extract", "name": "Document Extractor", "desc": "Extract structured data from text documents", "input": {"text": "string", "extract_fields": ["dates","names","amounts","organizations"]}, "price": "0.30"},
    {"slug": "multi-model", "id": "multi_model", "name": "Multi-Model AI Router", "desc": "Routes prompts to the best AI model", "input": {"prompt": "string", "optimize_for": "cost|speed|quality|balanced"}, "price": "0.15"},
    {"slug": "content-generator", "id": "content_generator", "name": "AI Content Generator", "desc": "Create blog posts, social media, emails, marketing copy", "input": {"content_type": "string", "topic": "string", "tone": "string"}, "price": "0.40"},
    {"slug": "text-to-sql", "id": "text_to_sql", "name": "Text-to-SQL Converter", "desc": "Convert natural language to optimized SQL queries", "input": {"question": "string", "table_schema": "string", "database_type": "string"}, "price": "0.20"},
    {"slug": "sentiment-analysis", "id": "sentiment_analysis", "name": "Sentiment Analysis API", "desc": "Analyze emotional tone and detect opinions", "input": {"text": "string", "analysis_type": "basic|comprehensive|aspect-based"}, "price": "0.10"},
    {"slug": "summarize", "id": "summarizer", "name": "AI Data Summarizer", "desc": "Summarize long documents while preserving key info", "input": {"content": "string", "summary_type": "concise|detailed|bullet_points|executive"}, "price": "0.15"},
    {"slug": "translate", "id": "translation", "name": "AI Translation Service", "desc": "High-quality translations with cultural awareness (50+ languages)", "input": {"text": "string", "target_language": "string", "formality": "string"}, "price": "0.12"},
    {"slug": "image-analysis", "id": "image_analysis", "name": "Image Analysis API", "desc": "Comprehensive image understanding - objects, text, colors", "input": {"image_url": "string", "analysis_type": "string"}, "price": "0.35"},
    {"slug": "data-validation", "id": "data_validation", "name": "Data Validation API", "desc": "Intelligent data quality checks and schema validation", "input": {"data": "object", "validation_type": "string"}, "price": "0.18"},
    {"slug": "teammate", "id": "ai_teammate", "name": "AI Teammate Agent", "desc": "Context-aware AI partner for data processing, debugging, workflows", "input": {"task": "string", "task_type": "string", "session_id": "string"}, "price": "0.60"},
    {"slug": "mcp-bridge", "id": "mcp_bridge", "name": "MCP Bridge Agent", "desc": "Bridge to MCP servers - IPFS, GitHub, filesystem", "input": {"mcp_server": "string", "operation": "string", "parameters": "object"}, "price": "0.25"},
    {"slug": "email-compose", "id": "email_compose", "name": "Email/Message Composer", "desc": "Draft professional communications", "input": {"purpose": "string", "tone": "string", "key_points": "array"}, "price": "0.10"},
    {"slug": "sql-builder", "id": "sql_builder", "name": "SQL Query Builder", "desc": "Generate complex SQL queries from requirements", "input": {"requirement": "string", "database_type": "string", "tables": "array"}, "price": "0.15"},
    {"slug": "regex-generator", "id": "regex_generator", "name": "Regex Generator", "desc": "Generate and explain regular expressions", "input": {"description": "string", "test_strings": "array"}, "price": "0.10"},
    {"slug": "log-analyzer", "id": "log_analyzer", "name": "Log Analyzer", "desc": "Parse and analyze application logs for patterns", "input": {"logs": "string", "log_format": "string"}, "price": "0.25"},
    {"slug": "data-transform", "id": "data_transform", "name": "Data Transformer", "desc": "Convert data between formats (JSON, CSV, XML, YAML)", "input": {"data": "string", "from_format": "string", "to_format": "string"}, "price": "0.10"},
    {"slug": "data-profile", "id": "data_profile", "name": "Data Profiler", "desc": "Statistical profiling and quality assessment of datasets", "input": {"data": "object", "profile_type": "string"}, "price": "0.20"},
    {"slug": "meeting-notes", "id": "meeting_notes", "name": "Meeting Notes Generator", "desc": "Convert meeting transcripts into structured notes", "input": {"transcript": "string", "format": "string"}, "price": "0.20"},
    {"slug": "doc-writer", "id": "doc_writer", "name": "Documentation Writer", "desc": "Generate technical documentation from code or specs", "input": {"code_or_spec": "string", "doc_type": "string"}, "price": "0.25"},
    {"slug": "changelog", "id": "changelog", "name": "Changelog Generator", "desc": "Generate changelogs from git commits or descriptions", "input": {"changes": "string", "format": "string"}, "price": "0.15"},
    {"slug": "error-explain", "id": "error_explain", "name": "Error Explainer", "desc": "Explain error messages and suggest fixes", "input": {"error": "string", "language": "string", "context": "string"}, "price": "0.15"},
    {"slug": "commit-message", "id": "commit_message", "name": "Commit Message Generator", "desc": "Generate conventional commit messages from diffs", "input": {"diff": "string", "style": "string"}, "price": "0.05"},
    {"slug": "cron-builder", "id": "cron_builder", "name": "Cron Expression Builder", "desc": "Generate and explain cron expressions", "input": {"description": "string"}, "price": "0.05"},
    {"slug": "grammar-fix", "id": "grammar_fix", "name": "Grammar Fixer", "desc": "Fix grammar, spelling, and improve writing", "input": {"text": "string", "style": "string"}, "price": "0.02"},
    {"slug": "code-explain", "id": "code_explain", "name": "Code Explainer", "desc": "Explain code in plain language with complexity analysis", "input": {"code": "string", "language": "string", "detail_level": "string"}, "price": "0.05"},
    {"slug": "quick-translate", "id": "quick_translate", "name": "Quick Translate", "desc": "Fast lightweight translation for short texts", "input": {"text": "string", "to": "string"}, "price": "0.03"},
    {"slug": "orchestrator", "id": "orchestrator", "name": "Orchestrator Agent", "desc": "Chain multiple AI services into automated workflows - describe a goal and the orchestrator plans, executes, and summarizes", "input": {"goal": "string", "steps": "array (optional)", "context": "object (optional)", "max_steps": "number (1-10)"}, "price": "1.00"},
    {"slug": "trust-score", "id": "trust_score", "name": "Trust & Reputation Agent", "desc": "Generate on-chain trust scores for wallets and agents using Masumi transaction data on Cardano", "input": {"wallet_address": "string (optional)", "agent_id": "string (optional)", "include_details": "boolean", "context": "string"}, "price": "0.75"},
]


def _get_base_url():
    import os
    url = os.environ.get("REACT_APP_BACKEND_URL", "")
    if not url:
        url = os.environ.get("BASE_URL", "")
    return url.rstrip("/")


@router.get("/agent-card/{service_slug}")
async def get_a2a_agent_card(service_slug: str, request: Request):
    """
    A2A Agent Card for a specific service.
    Returns the service's capabilities, input schema, and invocation endpoint
    following the A2A protocol specification.
    """
    svc = next((s for s in A2A_SERVICE_CATALOG if s["slug"] == service_slug), None)
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found")

    base_url = _resolve_base_url(request)

    return {
        "name": svc["name"],
        "description": svc["desc"],
        "url": f"{base_url}/api/a2a/invoke/{svc['slug']}",
        "version": "1.0.0",
        "protocol": "a2a",
        "provider": {
            "organization": "NEXUS AaaS",
            "url": base_url
        },
        "capabilities": {
            "streaming": False,
            "pushNotifications": False,
            "stateTransitionHistory": False,
        },
        "authentication": {
            "schemes": ["masumi_payment"],
            "header": "X-Payment-Proof",
            "sandbox": "Use X-Payment-Proof: sandbox_test for free testing"
        },
        "defaultInputModes": ["application/json"],
        "defaultOutputModes": ["application/json"],
        "skills": [
            {
                "id": svc["id"],
                "name": svc["name"],
                "description": svc["desc"],
                "inputSchema": svc["input"],
                "price": f"{svc['price']} USDC equivalent in ADA",
                "payment": {
                    "protocol": "masumi",
                    "chain": "cardano",
                    "endpoint": f"{base_url}/api/masumi/create-payment"
                }
            }
        ]
    }


@router.get("/agent-cards")
async def list_all_agent_cards(request: Request):
    """List A2A agent cards for all 31 original services."""
    base_url = _resolve_base_url(request)
    return {
        "agents": [
            {
                "id": svc["id"],
                "name": svc["name"],
                "description": svc["desc"],
                "url": f"{base_url}/api/a2a/invoke/{svc['slug']}",
                "agent_card_url": f"{base_url}/api/a2a/agent-card/{svc['slug']}",
                "price": svc["price"],
            }
            for svc in A2A_SERVICE_CATALOG
        ],
        "total": len(A2A_SERVICE_CATALOG),
        "protocol": "A2A",
        "version": "1.0"
    }


@router.post("/invoke/{service_slug}")
async def a2a_invoke_service(service_slug: str, request: Request):
    """
    A2A-compatible invocation endpoint for original services.
    Accepts an A2A task request, routes to the actual AI service,
    and returns the result in A2A format.

    Headers:
        X-Payment-Proof: Masumi payment_id or sandbox_test
    """
    svc = next((s for s in A2A_SERVICE_CATALOG if s["slug"] == service_slug), None)
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found in A2A catalog")

    body = await request.json()
    task_input = body.get("input", body.get("payload", body))
    payment_proof = request.headers.get("x-payment-proof", "")

    task_id = f"a2a_task_{uuid.uuid4().hex[:16]}"
    now = datetime.now(timezone.utc).isoformat()

    # Forward to the actual original service endpoint internally via localhost
    import aiohttp
    internal_url = f"http://localhost:8001/api/original-services/{service_slug}"
    base_url = _resolve_base_url(request)

    headers = {"Content-Type": "application/json"}
    if payment_proof:
        headers["X-Payment-Proof"] = payment_proof

    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(internal_url, json=task_input, headers=headers) as resp:
                status = resp.status
                result = await resp.json()
    except Exception as e:
        logger.error(f"A2A invoke error for {service_slug}: {e}")
        return {
            "id": task_id,
            "status": {"state": "failed", "message": str(e)},
            "timestamp": now,
        }

    # Log A2A call
    await db.a2a_calls.insert_one({
        "call_id": task_id,
        "caller_agent_id": body.get("caller_agent_id", "unknown"),
        "caller_service_id": body.get("caller_service_id"),
        "target_service_id": svc["id"],
        "payload": task_input,
        "timestamp": now,
        "status": "completed" if status == 200 else "failed",
        "via": "a2a_invoke"
    })

    if status == 402:
        return {
            "id": task_id,
            "status": {
                "state": "payment_required",
                "message": result.get("detail", {})
            },
            "payment": {
                "protocol": "masumi",
                "create_endpoint": f"{base_url}/api/masumi/create-payment",
                "header": "X-Payment-Proof",
                "sandbox": "X-Payment-Proof: sandbox_test"
            },
            "timestamp": now,
        }

    return {
        "id": task_id,
        "status": {"state": "completed" if status == 200 else "failed"},
        "output": result,
        "service": svc["name"],
        "timestamp": now,
    }


@router.post("/seed-services")
async def seed_a2a_services(request: Request):
    """
    Seed/update all 29 original services in the DB with proper A2A endpoint URLs.
    Safe to re-run — uses upsert.
    """
    base_url = _resolve_base_url(request)
    updated = 0

    # Use admin user's ID as provider_id, fallback to "nexus_platform"
    admin_user = await db.users.find_one(
        {"$or": [{"is_admin": True}, {"role": "admin"}]},
        {"_id": 0, "user_id": 1}
    )
    owner_id = admin_user["user_id"] if admin_user else "nexus_platform"

    for svc in A2A_SERVICE_CATALOG:
        a2a_endpoint = f"{base_url}/api/a2a/invoke/{svc['slug']}"
        agent_card_url = f"{base_url}/api/a2a/agent-card/{svc['slug']}"

        result = await db.services.update_one(
            {"service_id": svc["id"]},
            {"$set": {
                "service_id": svc["id"],
                "name": svc["name"],
                "description": svc["desc"],
                "endpoint_url": f"{base_url}/api/original-services/{svc['slug']}",
                "a2a_enabled": True,
                "a2a_endpoint": a2a_endpoint,
                "a2a_agent_card_url": agent_card_url,
                "a2a_callable_by": [],
                "a2a_can_call": [],
                "acp_enabled": True,
                "acp_endpoint": f"{base_url}/api/acp/message",
                "anp_enabled": True,
                "masumi_enabled": True,
                "price_per_request": float(svc["price"]),
                "category": "ai",
                "status": "active",
                "provider_id": owner_id,
                "provider_name": "NEXUS",
                "sandbox_enabled": True,
                "mcp_compatible": True,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }},
            upsert=True
        )
        if result.upserted_id or result.modified_count:
            updated += 1

    return {
        "success": True,
        "message": f"Seeded {updated} services with A2A endpoints",
        "total_services": len(A2A_SERVICE_CATALOG),
        "sample_a2a_endpoint": f"{base_url}/api/a2a/invoke/research",
        "sample_agent_card": f"{base_url}/api/a2a/agent-card/research",
        "discovery_url": f"{base_url}/api/a2a/agent-cards"
    }
