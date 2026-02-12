"""
NEXUS AI Agent Marketplace - AutoGen Plugin

Integrates NEXUS marketplace tools with Microsoft AutoGen.
Allows AutoGen agents to discover and use marketplace services.

Installation:
    pip install nexus-aimarket-sdk pyautogen httpx

Usage:
    from autogen import AssistantAgent, UserProxyAgent
    from nexus_sdk.plugins.autogen_plugin import NexusAutoGenPlugin, create_nexus_tools

    # Create NEXUS tools for AutoGen
    nexus_tools = create_nexus_tools(api_key="your_key")

    # Create assistant with NEXUS tools
    assistant = AssistantAgent(
        name="assistant",
        llm_config={"tools": nexus_tools}
    )

    # Or use the plugin directly for custom integrations
    plugin = NexusAutoGenPlugin(api_key="your_key")
    services = await plugin.search_services("weather")
"""

import os
import json
import asyncio
import logging
from typing import Any, Dict, List, Optional, Callable, Union
from datetime import datetime
from functools import wraps

try:
    import httpx
except ImportError:
    httpx = None

logger = logging.getLogger(__name__)


class NexusAutoGenPlugin:
    """
    AutoGen Plugin for NEXUS AI Agent Marketplace
    
    Provides tool functions compatible with AutoGen's tool calling interface.
    
    Features:
    - Async and sync execution support
    - Automatic caching with TTL
    - Usage tracking and cost management
    - Health-aware service selection
    - Retry logic with exponential backoff
    """
    
    VERSION = "1.0.0"
    
    def __init__(
        self,
        api_key: str = None,
        base_url: str = None,
        agent_id: str = None,
        use_sandbox: bool = True,
        max_retries: int = 3,
        cache_ttl: int = 300
    ):
        """
        Initialize the NEXUS AutoGen plugin.
        
        Args:
            api_key: NEXUS API key (or set NEXUS_API_KEY env var)
            base_url: NEXUS API base URL
            agent_id: Agent identifier for tracking
            use_sandbox: Prefer sandbox mode when available
            max_retries: Maximum retry attempts
            cache_ttl: Cache TTL in seconds
        """
        self.api_key = api_key or os.environ.get("NEXUS_API_KEY")
        self.base_url = (base_url or os.environ.get(
            "NEXUS_BASE_URL",
            "https://nexus.example.com"
        )).rstrip("/")
        self.agent_id = agent_id or f"autogen_{os.getpid()}"
        self.use_sandbox = use_sandbox
        self.max_retries = max_retries
        self.cache_ttl = cache_ttl
        
        self._sync_client: Optional[httpx.Client] = None
        self._async_client: Optional[httpx.AsyncClient] = None
        self._cache: Dict[str, tuple] = {}
        self._usage = {"calls": 0, "cost": 0.0, "sandbox_calls": 0, "errors": 0}
    
    def _get_sync_client(self) -> httpx.Client:
        """Get sync HTTP client"""
        if self._sync_client is None and httpx:
            self._sync_client = httpx.Client(
                base_url=self.base_url,
                timeout=30.0,
                headers=self._get_headers()
            )
        return self._sync_client
    
    async def _get_async_client(self) -> httpx.AsyncClient:
        """Get async HTTP client"""
        if self._async_client is None and httpx:
            self._async_client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=30.0,
                headers=self._get_headers()
            )
        return self._async_client
    
    def _get_headers(self) -> Dict[str, str]:
        """Get request headers"""
        return {
            "X-API-Key": self.api_key or "",
            "X-Agent-ID": self.agent_id,
            "Content-Type": "application/json",
            "User-Agent": f"nexus-autogen/{self.VERSION}"
        }
    
    def _get_cached(self, key: str) -> Optional[Any]:
        """Get cached value if not expired"""
        if key in self._cache:
            value, expiry = self._cache[key]
            if datetime.now().timestamp() < expiry:
                return value
            del self._cache[key]
        return None
    
    def _set_cached(self, key: str, value: Any):
        """Cache value with TTL"""
        expiry = datetime.now().timestamp() + self.cache_ttl
        self._cache[key] = (value, expiry)
    
    # ==================== Discovery Methods ====================
    
    def search_services(
        self,
        query: str = "",
        category: str = "",
        limit: int = 20
    ) -> Dict[str, Any]:
        """
        Search for services in the marketplace.
        
        Args:
            query: Search query
            category: Category filter
            limit: Maximum results
        
        Returns:
            Dict with services list
        """
        cache_key = f"search:{query}:{category}:{limit}"
        cached = self._get_cached(cache_key)
        if cached:
            return cached
        
        client = self._get_sync_client()
        
        params = {"limit": limit}
        if query:
            params["q"] = query
        if category:
            params["category"] = category
        
        try:
            response = client.get("/api/search", params=params)
            response.raise_for_status()
            data = response.json()
            
            result = {
                "total": len(data.get("services", [])),
                "services": [
                    {
                        "service_id": s["service_id"],
                        "name": s["name"],
                        "description": s.get("description", "")[:200],
                        "category": s.get("category"),
                        "price": s.get("price_per_request", 0),
                        "sandbox_enabled": s.get("sandbox", {}).get("enabled", False)
                    }
                    for s in data.get("services", [])
                ]
            }
            
            self._set_cached(cache_key, result)
            return result
            
        except Exception as e:
            self._usage["errors"] += 1
            return {"error": str(e)}
    
    def get_service(self, service_id: str) -> Dict[str, Any]:
        """Get details about a specific service."""
        cache_key = f"service:{service_id}"
        cached = self._get_cached(cache_key)
        if cached:
            return cached
        
        client = self._get_sync_client()
        
        try:
            response = client.get(f"/api/services/{service_id}")
            response.raise_for_status()
            service = response.json()
            
            result = {
                "service_id": service["service_id"],
                "name": service["name"],
                "description": service.get("description", ""),
                "category": service.get("category"),
                "price_per_request": service.get("price_per_request", 0),
                "input_schema": service.get("inputSchema", {}),
                "output_schema": service.get("outputSchema", {}),
                "sandbox_enabled": service.get("sandbox", {}).get("enabled", False),
                "sandbox_limit": service.get("sandbox", {}).get("call_limit", 0),
                "health_status": service.get("health_status", "unknown")
            }
            
            self._set_cached(cache_key, result)
            return result
            
        except Exception as e:
            self._usage["errors"] += 1
            return {"error": str(e)}
    
    def get_trending(self, limit: int = 10) -> Dict[str, Any]:
        """Get trending services."""
        client = self._get_sync_client()
        
        try:
            response = client.get("/api/trending", params={"limit": limit})
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    # ==================== Execution Methods ====================
    
    def execute(
        self,
        service_id: str,
        inputs: Dict[str, Any],
        use_sandbox: bool = None
    ) -> Dict[str, Any]:
        """
        Execute a service.
        
        Args:
            service_id: Service to execute
            inputs: Input parameters
            use_sandbox: Override sandbox preference
        
        Returns:
            Execution result
        """
        self._usage["calls"] += 1
        
        # Determine execution mode
        if use_sandbox is None:
            use_sandbox = self.use_sandbox
            # Check if sandbox is available
            if use_sandbox:
                service = self.get_service(service_id)
                if not service.get("sandbox_enabled"):
                    use_sandbox = False
        
        client = self._get_sync_client()
        
        for attempt in range(self.max_retries):
            try:
                if use_sandbox:
                    response = client.post(
                        "/api/sandbox/execute",
                        json={
                            "agent_id": self.agent_id,
                            "service_id": service_id,
                            "input": inputs
                        }
                    )
                    self._usage["sandbox_calls"] += 1
                else:
                    response = client.post(
                        f"/api/aitp/call/{service_id}",
                        json={
                            "agent_id": self.agent_id,
                            "input": inputs,
                            "payment_method": "credits"
                        }
                    )
                
                response.raise_for_status()
                result = response.json()
                
                cost = 0 if use_sandbox else result.get("cost", 0)
                self._usage["cost"] += cost
                
                return {
                    "success": True,
                    "result": result.get("result", result),
                    "mode": "sandbox" if use_sandbox else "paid",
                    "cost": cost
                }
                
            except httpx.HTTPStatusError as e:
                if e.response.status_code == 429 and attempt < self.max_retries - 1:
                    import time
                    time.sleep(2 ** attempt)
                    continue
                
                self._usage["errors"] += 1
                return {
                    "success": False,
                    "error": f"HTTP {e.response.status_code}: {e.response.text[:200]}"
                }
            except Exception as e:
                if attempt < self.max_retries - 1:
                    import time
                    time.sleep(2 ** attempt)
                    continue
                
                self._usage["errors"] += 1
                return {"success": False, "error": str(e)}
        
        return {"success": False, "error": "Max retries exceeded"}
    
    # ==================== Async Methods ====================
    
    async def search_services_async(
        self,
        query: str = "",
        category: str = "",
        limit: int = 20
    ) -> Dict[str, Any]:
        """Async version of search_services."""
        client = await self._get_async_client()
        
        params = {"limit": limit}
        if query:
            params["q"] = query
        if category:
            params["category"] = category
        
        try:
            response = await client.get("/api/search", params=params)
            response.raise_for_status()
            data = response.json()
            
            return {
                "total": len(data.get("services", [])),
                "services": [
                    {
                        "service_id": s["service_id"],
                        "name": s["name"],
                        "description": s.get("description", "")[:200],
                        "category": s.get("category"),
                        "price": s.get("price_per_request", 0)
                    }
                    for s in data.get("services", [])
                ]
            }
        except Exception as e:
            return {"error": str(e)}
    
    async def execute_async(
        self,
        service_id: str,
        inputs: Dict[str, Any],
        use_sandbox: bool = None
    ) -> Dict[str, Any]:
        """Async version of execute."""
        self._usage["calls"] += 1
        
        if use_sandbox is None:
            use_sandbox = self.use_sandbox
        
        client = await self._get_async_client()
        
        try:
            if use_sandbox:
                response = await client.post(
                    "/api/sandbox/execute",
                    json={
                        "agent_id": self.agent_id,
                        "service_id": service_id,
                        "input": inputs
                    }
                )
            else:
                response = await client.post(
                    f"/api/aitp/call/{service_id}",
                    json={
                        "agent_id": self.agent_id,
                        "input": inputs,
                        "payment_method": "credits"
                    }
                )
            
            response.raise_for_status()
            result = response.json()
            
            return {
                "success": True,
                "result": result.get("result", result),
                "mode": "sandbox" if use_sandbox else "paid"
            }
            
        except Exception as e:
            self._usage["errors"] += 1
            return {"success": False, "error": str(e)}
    
    # ==================== AI Methods ====================
    
    def get_recommendations(self, query: str) -> Dict[str, Any]:
        """Get AI-powered service recommendations."""
        client = self._get_sync_client()
        
        try:
            response = client.post(
                "/api/ai/classify-intent",
                json={"query": query, "limit": 10}
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    # ==================== Utility Methods ====================
    
    def get_balance(self) -> Dict[str, Any]:
        """Get current agent balance."""
        client = self._get_sync_client()
        
        try:
            response = client.get(f"/api/agent/balance/{self.agent_id}")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    def get_usage(self) -> Dict[str, Any]:
        """Get plugin usage statistics."""
        return {
            "agent_id": self.agent_id,
            "total_calls": self._usage["calls"],
            "sandbox_calls": self._usage["sandbox_calls"],
            "paid_calls": self._usage["calls"] - self._usage["sandbox_calls"],
            "total_cost": round(self._usage["cost"], 4),
            "errors": self._usage["errors"],
            "version": self.VERSION
        }


# ==================== AutoGen Tool Definitions ====================

def create_nexus_tools(
    api_key: str = None,
    base_url: str = None,
    use_sandbox: bool = True
) -> List[Dict[str, Any]]:
    """
    Create AutoGen-compatible tool definitions for NEXUS.
    
    Args:
        api_key: NEXUS API key
        base_url: NEXUS API base URL
        use_sandbox: Prefer sandbox mode
    
    Returns:
        List of tool definitions for AutoGen
    """
    plugin = NexusAutoGenPlugin(
        api_key=api_key,
        base_url=base_url,
        use_sandbox=use_sandbox
    )
    
    tools = [
        {
            "type": "function",
            "function": {
                "name": "nexus_search_services",
                "description": "Search for services in the NEXUS AI marketplace. Returns a list of available services with their descriptions and pricing.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query to find relevant services"
                        },
                        "category": {
                            "type": "string",
                            "description": "Filter by category (ai, data, utility, finance, communication, search, media, general)",
                            "enum": ["ai", "data", "utility", "finance", "communication", "search", "media", "general"]
                        },
                        "limit": {
                            "type": "integer",
                            "description": "Maximum number of results to return",
                            "default": 20
                        }
                    }
                },
                "_plugin": plugin,
                "_handler": lambda query="", category="", limit=20: plugin.search_services(query, category, limit)
            }
        },
        {
            "type": "function",
            "function": {
                "name": "nexus_get_service",
                "description": "Get detailed information about a specific NEXUS service including its input/output schema and pricing.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "service_id": {
                            "type": "string",
                            "description": "The unique service ID"
                        }
                    },
                    "required": ["service_id"]
                },
                "_plugin": plugin,
                "_handler": lambda service_id: plugin.get_service(service_id)
            }
        },
        {
            "type": "function",
            "function": {
                "name": "nexus_execute",
                "description": "Execute a NEXUS marketplace service with the given inputs. Uses sandbox mode (free) when available.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "service_id": {
                            "type": "string",
                            "description": "The service ID to execute"
                        },
                        "inputs": {
                            "type": "object",
                            "description": "Input parameters for the service"
                        }
                    },
                    "required": ["service_id", "inputs"]
                },
                "_plugin": plugin,
                "_handler": lambda service_id, inputs: plugin.execute(service_id, inputs)
            }
        },
        {
            "type": "function", 
            "function": {
                "name": "nexus_get_trending",
                "description": "Get currently trending services from the NEXUS marketplace.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "limit": {
                            "type": "integer",
                            "description": "Number of trending services to return",
                            "default": 10
                        }
                    }
                },
                "_plugin": plugin,
                "_handler": lambda limit=10: plugin.get_trending(limit)
            }
        },
        {
            "type": "function",
            "function": {
                "name": "nexus_get_recommendations",
                "description": "Get AI-powered service recommendations based on a natural language query.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Natural language description of what you need"
                        }
                    },
                    "required": ["query"]
                },
                "_plugin": plugin,
                "_handler": lambda query: plugin.get_recommendations(query)
            }
        },
        {
            "type": "function",
            "function": {
                "name": "nexus_get_balance",
                "description": "Get the current agent's balance and usage statistics.",
                "parameters": {
                    "type": "object",
                    "properties": {}
                },
                "_plugin": plugin,
                "_handler": lambda: plugin.get_balance()
            }
        }
    ]
    
    return tools


def create_tool_executor(tools: List[Dict]) -> Callable:
    """
    Create a tool executor function for AutoGen.
    
    Args:
        tools: List of tool definitions from create_nexus_tools
    
    Returns:
        Executor function that handles tool calls
    """
    tool_map = {t["function"]["name"]: t["function"]["_handler"] for t in tools}
    
    def executor(tool_name: str, **kwargs) -> Any:
        if tool_name not in tool_map:
            return {"error": f"Unknown tool: {tool_name}"}
        return tool_map[tool_name](**kwargs)
    
    return executor


__all__ = [
    "NexusAutoGenPlugin",
    "create_nexus_tools",
    "create_tool_executor"
]
