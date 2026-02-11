"""
External Integrations routes (GitHub, OpenAPI, Postman, MCP Registry, etc.)
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone
import httpx
import logging
import re

from database import db
from routes.auth import require_auth

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/integrations", tags=["External Integrations"])


async def fetch_github_metadata(repo_url: str):
    """Fetch metadata from a GitHub repository"""
    match = re.match(r'https?://github\.com/([^/]+)/([^/]+)', repo_url)
    if not match:
        return {"error": "Invalid GitHub URL format"}
    
    owner, repo = match.groups()
    repo = repo.rstrip('.git')
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"https://api.github.com/repos/{owner}/{repo}",
                headers={"Accept": "application/vnd.github.v3+json"},
                timeout=10.0
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "full_name": data.get("full_name"),
                    "description": data.get("description"),
                    "language": data.get("language"),
                    "stars": data.get("stargazers_count", 0),
                    "forks": data.get("forks_count", 0),
                    "open_issues": data.get("open_issues_count", 0),
                    "updated_at": data.get("updated_at"),
                    "default_branch": data.get("default_branch"),
                    "topics": data.get("topics", []),
                    "license": data.get("license", {}).get("spdx_id")
                }
            else:
                return {"error": f"GitHub API error: {response.status_code}"}
    except Exception as e:
        logger.error(f"GitHub fetch error: {e}")
        return {"error": str(e)}


async def fetch_openapi_spec(spec_url: str):
    """Fetch and parse an OpenAPI specification"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(spec_url, timeout=15.0)
            
            if response.status_code == 200:
                import json
                import yaml
                
                content = response.text
                try:
                    spec = json.loads(content)
                except:
                    try:
                        spec = yaml.safe_load(content)
                    except:
                        return {"error": "Could not parse spec as JSON or YAML"}
                
                info = spec.get("info", {})
                paths = spec.get("paths", {})
                
                endpoints = []
                for path, methods in paths.items():
                    for method, details in methods.items():
                        if method in ["get", "post", "put", "delete", "patch"]:
                            endpoints.append({
                                "path": path,
                                "method": method.upper(),
                                "summary": details.get("summary", ""),
                                "operationId": details.get("operationId")
                            })
                
                return {
                    "title": info.get("title"),
                    "description": info.get("description"),
                    "version": info.get("version"),
                    "servers": spec.get("servers", []),
                    "endpoint_count": len(endpoints),
                    "endpoints": endpoints[:20],
                    "openapi_version": spec.get("openapi") or spec.get("swagger")
                }
            else:
                return {"error": f"Failed to fetch spec: {response.status_code}"}
    except Exception as e:
        logger.error(f"OpenAPI fetch error: {e}")
        return {"error": str(e)}


async def fetch_mcp_servers():
    """Fetch MCP servers from the official registry"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://api.mcp.run/v1/servers",
                timeout=10.0
            )
            
            if response.status_code == 200:
                return response.json()
            else:
                # Return mock data if registry unavailable
                return {
                    "servers": [
                        {
                            "name": "filesystem",
                            "description": "Read and write files on the local filesystem",
                            "version": "1.0.0",
                            "tools": ["read_file", "write_file", "list_directory"]
                        },
                        {
                            "name": "web-search",
                            "description": "Search the web using various search engines",
                            "version": "1.0.0",
                            "tools": ["search", "fetch_page"]
                        }
                    ],
                    "note": "Mock data - MCP registry unavailable"
                }
    except Exception as e:
        logger.warning(f"MCP registry fetch error: {e}")
        return {
            "servers": [],
            "error": str(e),
            "note": "MCP registry unavailable"
        }


async def fetch_huggingface_metadata(model_id: str = None, space_id: str = None):
    """Fetch metadata from Hugging Face"""
    try:
        async with httpx.AsyncClient() as client:
            if model_id:
                response = await client.get(
                    f"https://huggingface.co/api/models/{model_id}",
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return {
                        "type": "model",
                        "id": data.get("id"),
                        "author": data.get("author"),
                        "pipeline_tag": data.get("pipeline_tag"),
                        "downloads": data.get("downloads", 0),
                        "likes": data.get("likes", 0),
                        "tags": data.get("tags", [])[:10],
                        "library_name": data.get("library_name"),
                        "created_at": data.get("createdAt")
                    }
            
            if space_id:
                response = await client.get(
                    f"https://huggingface.co/api/spaces/{space_id}",
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return {
                        "type": "space",
                        "id": data.get("id"),
                        "author": data.get("author"),
                        "sdk": data.get("sdk"),
                        "likes": data.get("likes", 0),
                        "runtime": data.get("runtime"),
                        "emoji": data.get("emoji")
                    }
            
            return {"error": "No model_id or space_id provided"}
    except Exception as e:
        logger.error(f"HuggingFace fetch error: {e}")
        return {"error": str(e)}


@router.post("/github/fetch")
async def fetch_github_repo(request: Request):
    """Fetch GitHub repository metadata"""
    body = await request.json()
    repo_url = body.get("repo_url")
    
    if not repo_url:
        raise HTTPException(status_code=400, detail="repo_url required")
    
    metadata = await fetch_github_metadata(repo_url)
    return metadata


@router.post("/openapi/fetch")
async def fetch_openapi_specification(request: Request):
    """Fetch and parse an OpenAPI specification"""
    body = await request.json()
    spec_url = body.get("spec_url")
    
    if not spec_url:
        raise HTTPException(status_code=400, detail="spec_url required")
    
    spec = await fetch_openapi_spec(spec_url)
    return spec


@router.get("/mcp/servers")
async def get_mcp_servers():
    """Get available MCP servers from the registry"""
    servers = await fetch_mcp_servers()
    return servers


@router.post("/mcp/prefill")
async def prefill_from_mcp_server(request: Request):
    """Pre-fill service registration from an MCP server name"""
    body = await request.json()
    server_name = body.get("server_name")
    
    if not server_name:
        raise HTTPException(status_code=400, detail="server_name required")
    
    servers_data = await fetch_mcp_servers()
    servers = servers_data.get("servers", [])
    
    server = next((s for s in servers if s.get("name") == server_name), None)
    
    if not server:
        return {
            "found": False,
            "server_name": server_name,
            "message": "Server not found in MCP registry"
        }
    
    return {
        "found": True,
        "prefill_data": {
            "name": server.get("name"),
            "description": server.get("description", ""),
            "mcp_compatible": True,
            "mcp_server_name": server_name,
            "suggested_tags": ["mcp", server_name] + (server.get("tags", [])[:3] if server.get("tags") else [])
        }
    }


@router.post("/huggingface/fetch")
async def fetch_huggingface_data(request: Request):
    """Fetch Hugging Face model or space metadata"""
    body = await request.json()
    model_id = body.get("model_id")
    space_id = body.get("space_id")
    
    if not model_id and not space_id:
        raise HTTPException(status_code=400, detail="model_id or space_id required")
    
    metadata = await fetch_huggingface_metadata(model_id=model_id, space_id=space_id)
    return metadata


@router.post("/langchain/snippet")
async def generate_langchain_snippet(request: Request):
    """Generate a LangChain integration code snippet"""
    body = await request.json()
    service_id = body.get("service_id")
    
    if not service_id:
        raise HTTPException(status_code=400, detail="service_id required")
    
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    snippet = f'''from langchain.tools import Tool
from langchain.agents import initialize_agent, AgentType
import requests

def call_{service["name"].lower().replace(" ", "_")}(**kwargs):
    """Call the {service["name"]} API via NEXUS marketplace"""
    response = requests.post(
        "https://your-nexus-url/api/mcp/execute",
        json={{
            "tool_name": "{service_id}",
            "parameters": kwargs,
            "agent_id": "your-agent-id",
            "payment_proof": "your-payment-proof"
        }}
    )
    return response.json()

{service["name"].lower().replace(" ", "_")}_tool = Tool(
    name="{service["name"]}",
    func=call_{service["name"].lower().replace(" ", "_")},
    description="""{service.get("description", "")}"""
)

# Use in LangChain agent
# agent = initialize_agent([{service["name"].lower().replace(" ", "_")}_tool], llm, agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION)
'''
    
    return {
        "service_id": service_id,
        "service_name": service["name"],
        "snippet": snippet,
        "language": "python",
        "framework": "langchain"
    }


@router.post("/llamaindex/snippet")
async def generate_llamaindex_snippet(request: Request):
    """Generate a LlamaIndex integration code snippet"""
    body = await request.json()
    service_id = body.get("service_id")
    
    if not service_id:
        raise HTTPException(status_code=400, detail="service_id required")
    
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    snippet = f'''from llama_index.core.tools import FunctionTool
import requests

def {service["name"].lower().replace(" ", "_")}(**kwargs):
    """
    {service.get("description", "Call this API service")}
    
    Args:
        {chr(10).join([f"        {k}: {v}" for k, v in service.get("input_schema", {}).items()])}
    """
    response = requests.post(
        "https://your-nexus-url/api/mcp/execute",
        json={{
            "tool_name": "{service_id}",
            "parameters": kwargs,
            "agent_id": "your-agent-id",
            "payment_proof": "your-payment-proof"
        }}
    )
    return response.json()

{service["name"].lower().replace(" ", "_")}_tool = FunctionTool.from_defaults(
    fn={service["name"].lower().replace(" ", "_")},
    name="{service["name"].lower().replace(" ", "_")}",
    description="""{service.get("description", "")}"""
)

# Use with LlamaIndex agent
# from llama_index.agent.openai import OpenAIAgent
# agent = OpenAIAgent.from_tools([{service["name"].lower().replace(" ", "_")}_tool])
'''
    
    return {
        "service_id": service_id,
        "service_name": service["name"],
        "snippet": snippet,
        "language": "python",
        "framework": "llamaindex"
    }
