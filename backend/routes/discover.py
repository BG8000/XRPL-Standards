"""
Machine-first service discovery endpoint.
Allows autonomous agents to query services by capability, price, input type, and free-text search.

GET /api/discover?q=translate&max_price=0.15&input_type=text&sort=price_asc&limit=10
"""
from fastapi import APIRouter, Request
from typing import Optional
from datetime import datetime, timezone
import os

router = APIRouter(tags=["Discovery"])

# Service catalog with tags for filtering
SERVICES = [
    {"slug": "research", "id": "ai_research", "name": "AI Research Assistant", "desc": "Deep research on any topic with structured findings and recommendations", "input_types": ["text"], "tags": ["research", "analysis", "knowledge"], "price": 0.50, "input": {"topic": "string", "depth": "quick|standard|comprehensive", "format": "structured|narrative|bullets"}},
    {"slug": "code-review", "id": "code_review", "name": "Code Review API", "desc": "Security, performance, and style analysis for code", "input_types": ["code"], "tags": ["code", "security", "review", "quality"], "price": 0.25, "input": {"code": "string", "language": "string", "checks": ["security","performance","style"]}},
    {"slug": "document-extract", "id": "document_extract", "name": "Document Extractor", "desc": "Extract structured data from text documents", "input_types": ["text"], "tags": ["extraction", "parsing", "nlp", "data"], "price": 0.30, "input": {"text": "string", "extract_fields": ["dates","names","amounts","organizations"]}},
    {"slug": "multi-model", "id": "multi_model", "name": "Multi-Model AI Router", "desc": "Routes prompts to the best AI model", "input_types": ["text"], "tags": ["routing", "llm", "optimization", "multi-model"], "price": 0.15, "input": {"prompt": "string", "optimize_for": "cost|speed|quality|balanced"}},
    {"slug": "content-generator", "id": "content_generator", "name": "AI Content Generator", "desc": "Create blog posts, social media, emails, marketing copy", "input_types": ["text"], "tags": ["content", "writing", "marketing", "creative"], "price": 0.40, "input": {"content_type": "string", "topic": "string", "tone": "string"}},
    {"slug": "text-to-sql", "id": "text_to_sql", "name": "Text-to-SQL Converter", "desc": "Convert natural language to optimized SQL queries", "input_types": ["text"], "tags": ["sql", "database", "query", "code"], "price": 0.20, "input": {"question": "string", "table_schema": "string", "database_type": "string"}},
    {"slug": "sentiment-analysis", "id": "sentiment_analysis", "name": "Sentiment Analysis API", "desc": "Analyze emotional tone and detect opinions", "input_types": ["text"], "tags": ["sentiment", "nlp", "analysis", "opinion"], "price": 0.10, "input": {"text": "string", "analysis_type": "basic|comprehensive|aspect-based"}},
    {"slug": "summarize", "id": "summarizer", "name": "AI Data Summarizer", "desc": "Summarize long documents while preserving key info", "input_types": ["text"], "tags": ["summarization", "nlp", "compression", "documents"], "price": 0.15, "input": {"content": "string", "summary_type": "concise|detailed|bullet_points|executive"}},
    {"slug": "translate", "id": "translation", "name": "AI Translation Service", "desc": "High-quality translations with cultural awareness (50+ languages)", "input_types": ["text"], "tags": ["translation", "language", "i18n", "nlp"], "price": 0.12, "input": {"text": "string", "target_language": "string", "formality": "string"}},
    {"slug": "image-analysis", "id": "image_analysis", "name": "Image Analysis API", "desc": "Comprehensive image understanding - objects, text, colors", "input_types": ["image", "text"], "tags": ["image", "vision", "ocr", "analysis"], "price": 0.35, "input": {"image_url": "string", "analysis_type": "string"}},
    {"slug": "data-validation", "id": "data_validation", "name": "Data Validation API", "desc": "Intelligent data quality checks and schema validation", "input_types": ["data"], "tags": ["validation", "quality", "schema", "data"], "price": 0.18, "input": {"data": "object", "validation_type": "string"}},
    {"slug": "teammate", "id": "ai_teammate", "name": "AI Teammate Agent", "desc": "Context-aware AI partner for data processing, debugging, workflows", "input_types": ["text", "code", "data"], "tags": ["assistant", "multi-task", "workflow", "debugging"], "price": 0.60, "input": {"task": "string", "task_type": "string", "session_id": "string"}},
    {"slug": "mcp-bridge", "id": "mcp_bridge", "name": "MCP Bridge Agent", "desc": "Bridge to MCP servers - IPFS, GitHub, filesystem", "input_types": ["text", "data"], "tags": ["mcp", "bridge", "ipfs", "integration"], "price": 0.25, "input": {"mcp_server": "string", "operation": "string", "parameters": "object"}},
    {"slug": "email-compose", "id": "email_compose", "name": "Email/Message Composer", "desc": "Draft professional communications", "input_types": ["text"], "tags": ["email", "writing", "communication"], "price": 0.10, "input": {"purpose": "string", "tone": "string", "key_points": "array"}},
    {"slug": "sql-builder", "id": "sql_builder", "name": "SQL Query Builder", "desc": "Generate complex SQL queries from requirements", "input_types": ["text"], "tags": ["sql", "database", "query", "code"], "price": 0.15, "input": {"requirement": "string", "database_type": "string", "tables": "array"}},
    {"slug": "regex-generator", "id": "regex_generator", "name": "Regex Generator", "desc": "Generate and explain regular expressions", "input_types": ["text"], "tags": ["regex", "code", "patterns"], "price": 0.10, "input": {"description": "string", "test_strings": "array"}},
    {"slug": "log-analyzer", "id": "log_analyzer", "name": "Log Analyzer", "desc": "Parse and analyze application logs for patterns", "input_types": ["text"], "tags": ["logs", "debugging", "analysis", "monitoring"], "price": 0.25, "input": {"logs": "string", "log_format": "string"}},
    {"slug": "data-transform", "id": "data_transform", "name": "Data Transformer", "desc": "Convert data between formats (JSON, CSV, XML, YAML)", "input_types": ["text", "data"], "tags": ["transform", "conversion", "json", "csv", "data"], "price": 0.10, "input": {"data": "string", "from_format": "string", "to_format": "string"}},
    {"slug": "data-profile", "id": "data_profile", "name": "Data Profiler", "desc": "Statistical profiling and quality assessment of datasets", "input_types": ["data"], "tags": ["profiling", "statistics", "quality", "data"], "price": 0.20, "input": {"data": "object", "profile_type": "string"}},
    {"slug": "meeting-notes", "id": "meeting_notes", "name": "Meeting Notes Generator", "desc": "Convert meeting transcripts into structured notes", "input_types": ["text"], "tags": ["meeting", "notes", "summarization", "transcription"], "price": 0.20, "input": {"transcript": "string", "format": "string"}},
    {"slug": "doc-writer", "id": "doc_writer", "name": "Documentation Writer", "desc": "Generate technical documentation from code or specs", "input_types": ["text", "code"], "tags": ["documentation", "writing", "technical", "code"], "price": 0.25, "input": {"code_or_spec": "string", "doc_type": "string"}},
    {"slug": "changelog", "id": "changelog", "name": "Changelog Generator", "desc": "Generate changelogs from git commits or descriptions", "input_types": ["text"], "tags": ["changelog", "git", "releases", "documentation"], "price": 0.15, "input": {"changes": "string", "format": "string"}},
    {"slug": "error-explain", "id": "error_explain", "name": "Error Explainer", "desc": "Explain error messages and suggest fixes", "input_types": ["text", "code"], "tags": ["errors", "debugging", "explanation", "code"], "price": 0.15, "input": {"error": "string", "language": "string", "context": "string"}},
    {"slug": "commit-message", "id": "commit_message", "name": "Commit Message Generator", "desc": "Generate conventional commit messages from diffs", "input_types": ["code"], "tags": ["git", "commits", "code", "automation"], "price": 0.05, "input": {"diff": "string", "style": "string"}},
    {"slug": "cron-builder", "id": "cron_builder", "name": "Cron Expression Builder", "desc": "Generate and explain cron expressions", "input_types": ["text"], "tags": ["cron", "scheduling", "devops", "automation"], "price": 0.05, "input": {"description": "string"}},
    {"slug": "grammar-fix", "id": "grammar_fix", "name": "Grammar Fixer", "desc": "Fix grammar, spelling, and improve writing", "input_types": ["text"], "tags": ["grammar", "writing", "editing", "nlp"], "price": 0.02, "input": {"text": "string", "style": "string"}},
    {"slug": "code-explain", "id": "code_explain", "name": "Code Explainer", "desc": "Explain code in plain language with complexity analysis", "input_types": ["code"], "tags": ["code", "explanation", "education", "analysis"], "price": 0.05, "input": {"code": "string", "language": "string", "detail_level": "string"}},
    {"slug": "quick-translate", "id": "quick_translate", "name": "Quick Translate", "desc": "Fast lightweight translation for short texts", "input_types": ["text"], "tags": ["translation", "language", "quick"], "price": 0.03, "input": {"text": "string", "to": "string"}},
    {"slug": "orchestrator", "id": "orchestrator", "name": "Orchestrator Agent", "desc": "Chain multiple AI services into automated workflows - describe a goal and the orchestrator plans, executes, and summarizes", "input_types": ["text", "data"], "tags": ["orchestration", "workflow", "automation", "multi-service", "chaining"], "price": 1.00, "input": {"goal": "string", "steps": "array (optional)", "context": "object (optional)", "max_steps": "number (1-10)"}},
    {"slug": "trust-score", "id": "trust_score", "name": "Trust & Reputation Agent", "desc": "Generate on-chain trust scores for wallets and agents using Masumi transaction data on Cardano", "input_types": ["text"], "tags": ["trust", "reputation", "blockchain", "cardano", "risk", "compliance"], "price": 0.75, "input": {"wallet_address": "string (optional)", "agent_id": "string (optional)", "include_details": "boolean", "context": "string"}},
]

# Collect all unique tags for the /discover/tags endpoint
ALL_TAGS = sorted(set(tag for svc in SERVICES for tag in svc["tags"]))
ALL_INPUT_TYPES = sorted(set(t for svc in SERVICES for t in svc["input_types"]))


@router.get("/discover")
async def discover_services(
    request: Request,
    q: Optional[str] = None,
    capability: Optional[str] = None,
    input_type: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    tag: Optional[str] = None,
    sort: Optional[str] = "relevance",
    limit: int = 28,
    offset: int = 0,
):
    """
    Machine-first service discovery for autonomous agents.

    Query params:
      q          - Free-text search (matches name + description)
      capability - Filter by tag/capability (e.g. "translation", "code", "nlp")
      input_type - Filter by input type: text, code, data, image
      min_price  - Minimum price (USDC equivalent)
      max_price  - Maximum price (USDC equivalent)
      tag        - Alias for capability
      sort       - price_asc, price_desc, name, relevance (default)
      limit      - Max results (default 28)
      offset     - Pagination offset

    Returns deterministic JSON. No auth required.
    """
    base_url = os.environ.get("PUBLIC_URL", "").rstrip("/") or str(request.base_url).rstrip("/")
    if "localhost" not in base_url:
        base_url = base_url.replace("http://", "https://")

    results = list(SERVICES)

    # Free-text search
    if q:
        q_lower = q.lower()
        scored = []
        for svc in results:
            score = 0
            if q_lower in svc["name"].lower():
                score += 10
            if q_lower in svc["desc"].lower():
                score += 5
            if any(q_lower in t for t in svc["tags"]):
                score += 8
            if score > 0:
                scored.append((score, svc))
        scored.sort(key=lambda x: -x[0])
        results = [s[1] for s in scored]

    # Filter by capability/tag
    filter_tag = capability or tag
    if filter_tag:
        t = filter_tag.lower()
        results = [s for s in results if any(t in tag for tag in s["tags"])]

    # Filter by input type
    if input_type:
        it = input_type.lower()
        results = [s for s in results if it in s["input_types"]]

    # Filter by price
    if min_price is not None:
        results = [s for s in results if s["price"] >= min_price]
    if max_price is not None:
        results = [s for s in results if s["price"] <= max_price]

    # Sort
    if sort == "price_asc":
        results.sort(key=lambda s: s["price"])
    elif sort == "price_desc":
        results.sort(key=lambda s: -s["price"])
    elif sort == "name":
        results.sort(key=lambda s: s["name"])

    total = len(results)
    results = results[offset:offset + limit]

    return {
        "schema_version": "1.0",
        "total": total,
        "offset": offset,
        "limit": limit,
        "services": [
            {
                "id": svc["id"],
                "name": svc["name"],
                "description": svc["desc"],
                "price": svc["price"],
                "input_types": svc["input_types"],
                "tags": svc["tags"],
                "input_schema": svc["input"],
                "invoke_url": f"{base_url}/api/a2a/invoke/{svc['slug']}",
                "agent_card_url": f"{base_url}/api/a2a/agent-card/{svc['slug']}",
            }
            for svc in results
        ],
        "payment": {
            "protocol": "masumi",
            "chain": "cardano",
            "create_url": f"{base_url}/api/masumi/create-payment",
            "sandbox": "X-Payment-Proof: sandbox_test"
        },
        "filters_available": {
            "tags": ALL_TAGS,
            "input_types": ALL_INPUT_TYPES,
            "price_range": {"min": 0.02, "max": 1.00},
            "sort_options": ["relevance", "price_asc", "price_desc", "name"]
        }
    }


@router.get("/discover/tags")
async def list_tags():
    """List all available capability tags for filtering."""
    tag_counts = {}
    for svc in SERVICES:
        for t in svc["tags"]:
            tag_counts[t] = tag_counts.get(t, 0) + 1
    return {
        "schema_version": "1.0",
        "tags": [{"name": t, "count": c} for t, c in sorted(tag_counts.items())],
        "input_types": ALL_INPUT_TYPES
    }
