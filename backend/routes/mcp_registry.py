"""
MCP Registry routes
"""
from fastapi import APIRouter, HTTPException
import httpx
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/mcp-registry", tags=["MCP Registry"])


@router.get("/servers")
async def list_mcp_registry_servers():
    """List available MCP servers from the official registry"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://api.mcp.run/v1/servers",
                timeout=10.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                # Return enhanced mock data
                return {
                    "servers": [
                        {
                            "name": "filesystem",
                            "description": "Read and write files on the local filesystem",
                            "version": "1.0.0",
                            "author": "Anthropic",
                            "tools": ["read_file", "write_file", "list_directory", "create_directory"],
                            "category": "utility"
                        },
                        {
                            "name": "web-search",
                            "description": "Search the web using various search engines",
                            "version": "1.0.0",
                            "author": "Community",
                            "tools": ["search_google", "search_bing", "fetch_page"],
                            "category": "search"
                        },
                        {
                            "name": "database",
                            "description": "Query SQL and NoSQL databases",
                            "version": "1.0.0",
                            "author": "Community",
                            "tools": ["query_sql", "query_mongodb", "list_tables"],
                            "category": "data"
                        },
                        {
                            "name": "github",
                            "description": "Interact with GitHub repositories",
                            "version": "1.0.0",
                            "author": "Community",
                            "tools": ["list_repos", "get_file", "create_issue", "search_code"],
                            "category": "development"
                        },
                        {
                            "name": "slack",
                            "description": "Send messages and interact with Slack workspaces",
                            "version": "1.0.0",
                            "author": "Community",
                            "tools": ["send_message", "list_channels", "upload_file"],
                            "category": "communication"
                        }
                    ],
                    "note": "Mock data - MCP registry API returned non-200 status"
                }
    except Exception as e:
        logger.warning(f"MCP registry error: {e}")
        return {
            "servers": [
                {
                    "name": "filesystem",
                    "description": "Read and write files on the local filesystem",
                    "version": "1.0.0",
                    "tools": ["read_file", "write_file", "list_directory"]
                }
            ],
            "error": str(e),
            "note": "MCP registry unavailable, showing cached data"
        }


@router.get("/servers/{server_name}")
async def get_mcp_server_details(server_name: str):
    """Get details about a specific MCP server"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"https://api.mcp.run/v1/servers/{server_name}",
                timeout=10.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                # Check mock data
                mock_servers = {
                    "filesystem": {
                        "name": "filesystem",
                        "description": "Read and write files on the local filesystem",
                        "version": "1.0.0",
                        "author": "Anthropic",
                        "repository": "https://github.com/anthropics/mcp-servers",
                        "tools": [
                            {"name": "read_file", "description": "Read contents of a file"},
                            {"name": "write_file", "description": "Write content to a file"},
                            {"name": "list_directory", "description": "List files in a directory"},
                            {"name": "create_directory", "description": "Create a new directory"}
                        ],
                        "installation": "npm install @anthropic/mcp-server-filesystem"
                    },
                    "web-search": {
                        "name": "web-search",
                        "description": "Search the web using various search engines",
                        "version": "1.0.0",
                        "author": "Community",
                        "tools": [
                            {"name": "search_google", "description": "Search using Google"},
                            {"name": "search_bing", "description": "Search using Bing"},
                            {"name": "fetch_page", "description": "Fetch a webpage's content"}
                        ]
                    }
                }
                
                if server_name in mock_servers:
                    return mock_servers[server_name]
                else:
                    raise HTTPException(status_code=404, detail=f"Server '{server_name}' not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"MCP server details error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/search")
async def search_mcp_servers(query: str = "", category: str = None):
    """Search MCP servers by query or category"""
    servers_response = await list_mcp_registry_servers()
    servers = servers_response.get("servers", [])
    
    results = []
    for server in servers:
        matches = False
        
        if query:
            query_lower = query.lower()
            if (query_lower in server.get("name", "").lower() or
                query_lower in server.get("description", "").lower() or
                any(query_lower in tool.lower() for tool in server.get("tools", []) if isinstance(tool, str))):
                matches = True
        else:
            matches = True
        
        if category and server.get("category") != category:
            matches = False
        
        if matches:
            results.append(server)
    
    return {
        "query": query,
        "category": category,
        "results": results,
        "total": len(results)
    }
