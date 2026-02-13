"""
MCP Registry routes - Connects to official registry.modelcontextprotocol.io
"""
from fastapi import APIRouter, HTTPException, Request
from typing import Optional
import httpx
import logging
from datetime import datetime, timezone

from database import db
from routes.auth import require_auth

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/mcp-registry", tags=["MCP Registry"])

# Cache for MCP servers
_mcp_cache = {
    "servers": [],
    "last_fetch": None,
    "categories": []
}

# Extended mock data for when the registry is unavailable
MOCK_MCP_SERVERS = [
    {"name": "filesystem", "description": "Secure file operations with configurable access controls", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/filesystem", "category": "utility"},
    {"name": "github", "description": "Repository management, file operations, and GitHub API integration", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/github", "category": "development"},
    {"name": "postgres", "description": "Read-only database access with schema inspection capabilities", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/postgres", "category": "data"},
    {"name": "slack", "description": "Channel management and messaging capabilities", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/slack", "category": "communication"},
    {"name": "memory", "description": "Knowledge graph-based persistent memory system", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/memory", "category": "ai"},
    {"name": "puppeteer", "description": "Browser automation and web scraping capabilities", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/puppeteer", "category": "utility"},
    {"name": "brave-search", "description": "Web and local search using Brave's Search API", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/brave-search", "category": "search"},
    {"name": "google-maps", "description": "Location services, directions, and place details", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/google-maps", "category": "utility"},
    {"name": "fetch", "description": "Web content fetching and conversion for efficient LLM usage", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/fetch", "category": "utility"},
    {"name": "sqlite", "description": "Database interaction and business intelligence capabilities", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/sqlite", "category": "data"},
    {"name": "everart", "description": "AI image generation using various models", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/everart", "category": "ai"},
    {"name": "sequential-thinking", "description": "Dynamic problem-solving through thought sequences", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/sequentialthinking", "category": "ai"},
    {"name": "aws-kb-retrieval", "description": "Retrieval from AWS Knowledge Base using Bedrock Agent Runtime", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/aws-kb-retrieval-server", "category": "ai"},
    {"name": "git", "description": "Tools to read, search, and manipulate Git repositories", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/git", "category": "development"},
    {"name": "sentry", "description": "Retrieving and analyzing issues from Sentry.io", "vendor": "Anthropic", "sourceUrl": "https://github.com/modelcontextprotocol/servers/tree/main/src/sentry", "category": "development"},
    {"name": "raygun", "description": "Crash reporting and real user monitoring for software applications", "vendor": "Community", "sourceUrl": "https://github.com/MindscapeHQ/mcp-server-raygun", "category": "development"},
    {"name": "gitlab", "description": "GitLab API integration for project management", "vendor": "Community", "sourceUrl": "https://github.com/baba786/mcp-gitlab", "category": "development"},
    {"name": "e2b", "description": "Run code in secure cloud sandboxes using E2B", "vendor": "Community", "sourceUrl": "https://github.com/e2b-dev/mcp-server", "category": "development"},
    {"name": "browserbase", "description": "Browser automation in the cloud with remote browser capabilities", "vendor": "Community", "sourceUrl": "https://github.com/browserbase/mcp-server-browserbase", "category": "utility"},
    {"name": "cloudflare", "description": "Deploy and manage resources on Cloudflare developer platform", "vendor": "Community", "sourceUrl": "https://github.com/cloudflare/mcp-server-cloudflare", "category": "utility"},
    {"name": "axiom", "description": "Query and analyze logs, traces, and event data using APL", "vendor": "Community", "sourceUrl": "https://github.com/axiomhq/mcp-server-axiom", "category": "data"},
    {"name": "neon", "description": "Interact with Neon serverless Postgres platform", "vendor": "Community", "sourceUrl": "https://github.com/neondatabase/mcp-server-neon", "category": "data"},
    {"name": "qdrant", "description": "Semantic memory using the Qdrant vector search engine", "vendor": "Community", "sourceUrl": "https://github.com/qdrant/mcp-server-qdrant", "category": "ai"},
    {"name": "search1api", "description": "Search capability via search1api for web content and news", "vendor": "Community", "sourceUrl": "https://github.com/fatwang2/search1api-mcp", "category": "search"},
    {"name": "exa", "description": "Search engine built for AI with clean data results", "vendor": "Community", "sourceUrl": "https://github.com/exa-labs/exa-mcp-server", "category": "search"},
    {"name": "neo4j", "description": "Neo4j graph database integration via Cypher queries", "vendor": "Community", "sourceUrl": "https://github.com/neo4j-contrib/mcp-neo4j", "category": "data"},
    {"name": "obsidian", "description": "Read and search through Obsidian vault markdown notes", "vendor": "Community", "sourceUrl": "https://github.com/calclavia/mcp-obsidian", "category": "utility"},
    {"name": "docker", "description": "Manage containers, images, volumes, and networks on Docker", "vendor": "Community", "sourceUrl": "https://github.com/ckreiling/mcp-server-docker", "category": "development"},
    {"name": "kubernetes", "description": "Manage pods, deployments, and services on Kubernetes", "vendor": "Community", "sourceUrl": "https://github.com/Flux159/mcp-server-kubernetes", "category": "development"},
    {"name": "linear", "description": "Project management integration with Linear", "vendor": "Community", "sourceUrl": "https://github.com/jerhadf/linear-mcp-server", "category": "development"},
    {"name": "todoist", "description": "Task management with Todoist integration", "vendor": "Community", "sourceUrl": "https://github.com/abhiz123/todoist-mcp-server", "category": "utility"},
    {"name": "notion", "description": "Interact with Notion workspaces and pages", "vendor": "Community", "sourceUrl": "https://github.com/v-3/notion-server", "category": "utility"},
    {"name": "airtable", "description": "Read and write to Airtable bases", "vendor": "Community", "sourceUrl": "https://github.com/felores/airtable-mcp", "category": "data"},
    {"name": "google-drive", "description": "File access and search within Google Drive", "vendor": "Community", "sourceUrl": "https://github.com/punkpeye/mcp-gdrive", "category": "utility"},
    {"name": "spotify", "description": "Control Spotify playback and manage playlists", "vendor": "Community", "sourceUrl": "https://github.com/varunneal/spotify-mcp", "category": "communication"},
    {"name": "youtube-transcript", "description": "Fetch transcripts from YouTube videos", "vendor": "Community", "sourceUrl": "https://github.com/kimtaeyoon83/mcp-youtube-transcript", "category": "communication"},
    {"name": "twitter", "description": "Twitter/X integration for reading and posting", "vendor": "Community", "sourceUrl": "https://github.com/enescakir/twitter-mcp", "category": "communication"},
    {"name": "discord", "description": "Discord server management and messaging", "vendor": "Community", "sourceUrl": "https://github.com/v-3/discord-mcp", "category": "communication"},
    {"name": "whatsapp", "description": "Send and receive WhatsApp messages", "vendor": "Community", "sourceUrl": "https://github.com/lharries/whatsapp-mcp", "category": "communication"},
    {"name": "email", "description": "Email reading and sending capabilities", "vendor": "Community", "sourceUrl": "https://github.com/pzdwss/mcp-server-mail", "category": "communication"},
    {"name": "openai", "description": "OpenAI API integration for chat and embeddings", "vendor": "Community", "sourceUrl": "https://github.com/pierrebrunelle/mcp-server-openai", "category": "ai"},
    {"name": "anthropic", "description": "Direct integration with Anthropic Claude API", "vendor": "Community", "sourceUrl": "https://github.com/anthropic-labs/mcp-anthropic", "category": "ai"},
    {"name": "langchain", "description": "LangChain integration for AI workflows", "vendor": "Community", "sourceUrl": "https://github.com/rectalogic/langchain-mcp", "category": "ai"},
    {"name": "aws", "description": "AWS service integration via CLI", "vendor": "Community", "sourceUrl": "https://github.com/rishikavikondala/mcp-server-aws", "category": "utility"},
    {"name": "azure", "description": "Azure cloud service integration", "vendor": "Community", "sourceUrl": "https://github.com/azure/mcp-azure", "category": "utility"},
    {"name": "gcp", "description": "Google Cloud Platform service integration", "vendor": "Community", "sourceUrl": "https://github.com/gcp/mcp-gcp", "category": "utility"},
    {"name": "grafana", "description": "Query metrics and manage dashboards in Grafana", "vendor": "Community", "sourceUrl": "https://github.com/grafana/mcp-grafana", "category": "data"},
    {"name": "datadog", "description": "Query metrics and manage monitors in Datadog", "vendor": "Community", "sourceUrl": "https://github.com/datadog/mcp-datadog", "category": "data"},
    {"name": "snowflake", "description": "Query and analyze data in Snowflake", "vendor": "Community", "sourceUrl": "https://github.com/snowflake/mcp-snowflake", "category": "data"},
    {"name": "bigquery", "description": "Query data in Google BigQuery", "vendor": "Community", "sourceUrl": "https://github.com/ergut/mcp-bigquery-server", "category": "data"},
]


async def fetch_mcp_servers_from_registry():
    """Fetch MCP servers from the official registry"""
    try:
        async with httpx.AsyncClient() as client:
            # Try the official registry
            response = await client.get(
                "https://registry.modelcontextprotocol.io/servers",
                timeout=15.0,
                follow_redirects=True
            )
            
            if response.status_code == 200:
                data = response.json()
                # Handle different response formats
                if isinstance(data, list):
                    return data
                elif isinstance(data, dict) and "servers" in data:
                    return data["servers"]
                elif isinstance(data, dict) and "items" in data:
                    return data["items"]
                return data
    except Exception as e:
        logger.warning(f"Failed to fetch from MCP registry: {e}")
    
    # Try alternative endpoints
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://api.mcp.run/v1/servers",
                timeout=10.0
            )
            if response.status_code == 200:
                return response.json().get("servers", [])
    except Exception as e:
        logger.warning(f"Failed to fetch from mcp.run: {e}")
    
    # Return mock data if all else fails
    logger.info("Using mock MCP server data")
    return MOCK_MCP_SERVERS


@router.get("/servers")
async def list_mcp_registry_servers(
    category: Optional[str] = None,
    refresh: bool = False
):
    """List available MCP servers from the official registry"""
    global _mcp_cache
    
    # Check cache (1 hour validity)
    now = datetime.now(timezone.utc)
    cache_valid = (
        _mcp_cache["last_fetch"] and 
        (now - _mcp_cache["last_fetch"]).total_seconds() < 3600 and
        not refresh
    )
    
    if cache_valid and _mcp_cache["servers"]:
        servers = _mcp_cache["servers"]
    else:
        # Fetch fresh data
        servers = await fetch_mcp_servers_from_registry()
        _mcp_cache["servers"] = servers
        _mcp_cache["last_fetch"] = now
        
        # Extract categories
        categories = set()
        for s in servers:
            if isinstance(s, dict) and s.get("category"):
                categories.add(s["category"])
        _mcp_cache["categories"] = list(categories)
    
    # Filter by category if specified
    if category:
        servers = [s for s in servers if isinstance(s, dict) and s.get("category") == category]
    
    return {
        "servers": servers,
        "total": len(servers),
        "categories": _mcp_cache["categories"],
        "cached": cache_valid,
        "last_updated": _mcp_cache["last_fetch"].isoformat() if _mcp_cache["last_fetch"] else None
    }


@router.get("/servers/{server_name}")
async def get_mcp_server_details(server_name: str):
    """Get details about a specific MCP server"""
    # First check cache
    if _mcp_cache["servers"]:
        for server in _mcp_cache["servers"]:
            if isinstance(server, dict) and server.get("name") == server_name:
                return server
    
    # Fetch all servers and find the one we need
    servers = await fetch_mcp_servers_from_registry()
    for server in servers:
        if isinstance(server, dict) and server.get("name") == server_name:
            return server
    
    raise HTTPException(status_code=404, detail=f"Server '{server_name}' not found")


@router.get("/search")
async def search_mcp_servers(
    query: str = "",
    category: Optional[str] = None
):
    """Search MCP servers by query or category"""
    servers_response = await list_mcp_registry_servers(category=category)
    servers = servers_response.get("servers", [])
    
    if not query:
        return {
            "query": query,
            "category": category,
            "results": servers,
            "total": len(servers)
        }
    
    query_lower = query.lower()
    results = []
    
    for server in servers:
        if not isinstance(server, dict):
            continue
            
        name = server.get("name", "").lower()
        description = server.get("description", "").lower()
        vendor = server.get("vendor", "").lower()
        
        if query_lower in name or query_lower in description or query_lower in vendor:
            results.append(server)
    
    return {
        "query": query,
        "category": category,
        "results": results,
        "total": len(results)
    }


@router.get("/categories")
async def list_mcp_categories():
    """List all MCP server categories"""
    servers_response = await list_mcp_registry_servers()
    categories = servers_response.get("categories", [])
    
    # Count servers per category
    servers = servers_response.get("servers", [])
    category_counts = {}
    for server in servers:
        if isinstance(server, dict):
            cat = server.get("category", "uncategorized")
            category_counts[cat] = category_counts.get(cat, 0) + 1
    
    return {
        "categories": [
            {"name": cat, "count": category_counts.get(cat, 0)}
            for cat in sorted(set(categories) | set(category_counts.keys()))
        ],
        "total": len(category_counts)
    }


@router.get("/suggestions")
async def get_mcp_suggestions():
    """Get suggested MCP servers based on popularity"""
    servers_response = await list_mcp_registry_servers()
    servers = servers_response.get("servers", [])
    
    # Return top servers (by vendor = Anthropic first)
    anthropic_servers = [s for s in servers if isinstance(s, dict) and s.get("vendor") == "Anthropic"]
    community_servers = [s for s in servers if isinstance(s, dict) and s.get("vendor") != "Anthropic"]
    
    suggestions = anthropic_servers[:5] + community_servers[:5]
    
    return {
        "suggestions": suggestions,
        "total": len(suggestions)
    }


@router.get("/popular-imports")
async def get_popular_imports():
    """Get popular MCP server imports by marketplace providers"""
    # Aggregate imports from services collection
    pipeline = [
        {"$match": {"mcp_server_source": {"$exists": True, "$ne": None}}},
        {"$group": {
            "_id": "$mcp_server_source",
            "import_count": {"$sum": 1},
            "providers": {"$addToSet": "$provider_id"}
        }},
        {"$sort": {"import_count": -1}},
        {"$limit": 20}
    ]
    
    imports = await db.services.aggregate(pipeline).to_list(20)
    
    # If no real data, return mock popular imports
    if not imports:
        servers_response = await list_mcp_registry_servers()
        servers = servers_response.get("servers", [])[:10]
        
        imports = [
            {
                "_id": s.get("name"),
                "import_count": 50 - idx * 5,  # Mock decreasing popularity
                "providers": []
            }
            for idx, s in enumerate(servers) if isinstance(s, dict)
        ]
    
    # Get tier indicators
    popular_list = []
    for imp in imports:
        tier = "trending"
        if imp["import_count"] >= 30:
            tier = "frequently_imported"
        elif imp["import_count"] >= 15:
            tier = "popular"
        
        popular_list.append({
            "server_name": imp["_id"],
            "import_count": imp["import_count"],
            "provider_count": len(imp.get("providers", [])),
            "tier": tier
        })
    
    return {
        "popular_imports": popular_list,
        "total": len(popular_list),
        "tier_counts": {
            "frequently_imported": len([p for p in popular_list if p["tier"] == "frequently_imported"]),
            "popular": len([p for p in popular_list if p["tier"] == "popular"]),
            "trending": len([p for p in popular_list if p["tier"] == "trending"])
        }
    }


# Auto-endpoint mapping for known MCP services
MCP_ENDPOINT_MAPPING = {
    "openai": "https://api.openai.com/v1",
    "github": "https://api.github.com",
    "langchain": "https://api.smith.langchain.com",
    "anthropic": "https://api.anthropic.com/v1",
    "google-maps": "https://maps.googleapis.com/maps/api",
    "spotify": "https://api.spotify.com/v1",
    "whatsapp": "https://graph.facebook.com/v17.0",
    "youtube-transcript": "https://www.googleapis.com/youtube/v3",
    "youtube": "https://www.googleapis.com/youtube/v3",
    "aws": "https://amazonaws.com",
    "aws-kb-retrieval": "https://bedrock.amazonaws.com",
    "azure": "https://management.azure.com",
    "slack": "https://slack.com/api",
    "discord": "https://discord.com/api/v10",
    "twitter": "https://api.twitter.com/2",
    "notion": "https://api.notion.com/v1",
    "airtable": "https://api.airtable.com/v0",
    "google-drive": "https://www.googleapis.com/drive/v3",
    "postgres": "postgresql://localhost:5432",
    "sqlite": "sqlite://localhost",
    "neo4j": "bolt://localhost:7687",
    "redis": "redis://localhost:6379",
    "elasticsearch": "https://localhost:9200",
    "cloudflare": "https://api.cloudflare.com/client/v4",
    "grafana": "https://grafana.com/api",
    "datadog": "https://api.datadoghq.com/api/v1",
    "snowflake": "https://account.snowflakecomputing.com",
    "bigquery": "https://bigquery.googleapis.com/bigquery/v2",
    "stripe": "https://api.stripe.com/v1",
    "twilio": "https://api.twilio.com",
    "sendgrid": "https://api.sendgrid.com/v3",
    "brave-search": "https://api.search.brave.com/res/v1",
    "exa": "https://api.exa.ai",
    "linear": "https://api.linear.app/graphql",
    "todoist": "https://api.todoist.com/rest/v2",
    "email": "smtp://localhost:587",
    "sentry": "https://sentry.io/api/0",
    "vercel": "https://api.vercel.com",
    "heroku": "https://api.heroku.com",
    "gcp": "https://cloud.google.com/apis",
}


def get_auto_endpoint(server_name: str) -> str:
    """Get auto-populated endpoint URL for known MCP services"""
    name_lower = server_name.lower().strip()
    
    # Direct match
    if name_lower in MCP_ENDPOINT_MAPPING:
        return MCP_ENDPOINT_MAPPING[name_lower]
    
    # Partial match
    for key, url in MCP_ENDPOINT_MAPPING.items():
        if key in name_lower or name_lower in key:
            return url
    
    return ""  # No auto-endpoint available


@router.post("/import/{server_name}")
async def import_mcp_server(server_name: str, request: Request):
    """Import an MCP server as a new marketplace service"""
    user = await require_auth(request)
    
    # Get server details
    try:
        server = await get_mcp_server_details(server_name)
    except HTTPException:
        raise HTTPException(status_code=404, detail=f"MCP server '{server_name}' not found")
    
    # Check if already imported by this provider
    existing = await db.services.find_one({
        "provider_id": user.user_id,
        "mcp_server_source": server_name
    })
    
    if existing:
        return {
            "status": "already_exists",
            "message": f"You have already imported '{server_name}'",
            "service_id": existing["service_id"]
        }
    
    # Create service from MCP server
    import uuid
    service_id = f"svc_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc).isoformat()
    
    # Auto-populate endpoint URL for known services
    auto_endpoint = get_auto_endpoint(server_name)
    
    service_doc = {
        "service_id": service_id,
        "provider_id": user.user_id,
        "name": f"MCP: {server.get('name', server_name)}",
        "description": server.get("description", f"MCP server: {server_name}"),
        "category": server.get("category", "utility"),
        "tags": ["mcp", "imported", server.get("vendor", "community")],
        "mcp_compatible": True,
        "mcp_server_source": server_name,
        "source_url": server.get("sourceUrl", server.get("source_url")),
        "status": "inactive",  # Requires configuration
        "price_per_request": 0.5,  # Default price
        "endpoint": auto_endpoint,  # Auto-populated for known services
        "endpoint_url": auto_endpoint,  # Duplicate for compatibility
        "auto_endpoint_set": bool(auto_endpoint),  # Flag indicating auto-set
        "created_at": now,
        "total_requests": 0,
        "total_revenue": 0
    }
    
    await db.services.insert_one(service_doc)
    
    response = {
        "status": "imported",
        "success": True,
        "service_id": service_id,
        "name": service_doc["name"],
        "endpoint": auto_endpoint,
        "auto_endpoint_set": bool(auto_endpoint),
        "message": f"MCP server '{server_name}' imported."
    }
    
    if auto_endpoint:
        response["message"] += f" Endpoint auto-configured to: {auto_endpoint}"
    else:
        response["message"] += " Please configure the endpoint URL to activate."
    
    return response


@router.post("/refresh-cache")
async def refresh_mcp_cache(request: Request):
    """Force refresh the MCP server cache"""
    user = await require_auth(request)
    
    global _mcp_cache
    _mcp_cache["servers"] = []
    _mcp_cache["last_fetch"] = None
    
    # Fetch fresh data
    result = await list_mcp_registry_servers(refresh=True)
    
    return {
        "success": True,
        "servers_count": result["total"],
        "categories_count": len(result["categories"]),
        "message": "MCP registry cache refreshed"
    }
