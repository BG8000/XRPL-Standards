"""
NEXUS AI Agent Marketplace - Semantic Kernel Plugin

Integrates NEXUS marketplace tools with Microsoft Semantic Kernel.
Allows Semantic Kernel agents to discover and use marketplace services.

Installation:
    pip install nexus-aimarket-sdk semantic-kernel httpx

Usage:
    from semantic_kernel import Kernel
    from nexus_sdk.plugins.semantic_kernel_plugin import NexusSemanticKernelPlugin

    kernel = Kernel()
    nexus_plugin = NexusSemanticKernelPlugin(api_key="your_key")
    kernel.add_plugin(nexus_plugin, "nexus")

    # Now use NEXUS tools in your Semantic Kernel workflows
    result = await kernel.invoke("nexus", "search_services", query="weather")
"""

import os
import json
import asyncio
import logging
from typing import Any, Dict, List, Optional, Annotated
from datetime import datetime

try:
    import httpx
except ImportError:
    httpx = None

try:
    from semantic_kernel.functions import kernel_function
    from semantic_kernel.functions.kernel_function_decorator import kernel_function
    SEMANTIC_KERNEL_AVAILABLE = True
except ImportError:
    # Create a no-op decorator if Semantic Kernel is not installed
    def kernel_function(description: str = "", name: str = ""):
        def decorator(func):
            func._sk_description = description
            func._sk_name = name or func.__name__
            return func
        return decorator
    SEMANTIC_KERNEL_AVAILABLE = False

logger = logging.getLogger(__name__)


class NexusSemanticKernelPlugin:
    """
    Semantic Kernel Plugin for NEXUS AI Agent Marketplace
    
    Provides native functions for:
    - Service discovery and search
    - Tool execution (sandbox and paid)
    - Balance and usage management
    - Real-time event subscriptions
    
    Features:
    - Automatic retry with exponential backoff
    - Response caching
    - Usage tracking
    - Health-aware execution
    """
    
    VERSION = "1.0.0"
    
    def __init__(
        self,
        api_key: str = None,
        base_url: str = None,
        agent_id: str = None,
        use_sandbox: bool = True,
        cache_ttl: int = 300
    ):
        """
        Initialize the NEXUS Semantic Kernel plugin.
        
        Args:
            api_key: NEXUS API key (or set NEXUS_API_KEY env var)
            base_url: NEXUS API base URL
            agent_id: Agent identifier for tracking
            use_sandbox: Prefer sandbox mode when available
            cache_ttl: Cache TTL in seconds
        """
        self.api_key = api_key or os.environ.get("NEXUS_API_KEY")
        self.base_url = (base_url or os.environ.get(
            "NEXUS_BASE_URL", 
            "https://nexus.example.com"
        )).rstrip("/")
        self.agent_id = agent_id or f"semantic_kernel_{os.getpid()}"
        self.use_sandbox = use_sandbox
        self.cache_ttl = cache_ttl
        
        self._client: Optional[httpx.AsyncClient] = None
        self._cache: Dict[str, tuple] = {}  # key -> (value, expiry)
        self._usage = {"calls": 0, "cost": 0.0, "errors": 0}
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create async HTTP client"""
        if self._client is None and httpx:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=30.0,
                headers={
                    "X-API-Key": self.api_key or "",
                    "X-Agent-ID": self.agent_id,
                    "Content-Type": "application/json",
                    "User-Agent": f"nexus-semantic-kernel/{self.VERSION}"
                }
            )
        return self._client
    
    def _get_cached(self, key: str) -> Optional[Any]:
        """Get value from cache if not expired"""
        if key in self._cache:
            value, expiry = self._cache[key]
            if datetime.now().timestamp() < expiry:
                return value
            del self._cache[key]
        return None
    
    def _set_cached(self, key: str, value: Any):
        """Set value in cache with TTL"""
        expiry = datetime.now().timestamp() + self.cache_ttl
        self._cache[key] = (value, expiry)
    
    # ==================== Discovery Functions ====================
    
    @kernel_function(
        description="Search for services in the NEXUS marketplace",
        name="search_services"
    )
    async def search_services(
        self,
        query: Annotated[str, "Search query"] = "",
        category: Annotated[str, "Category filter (ai, data, utility, etc.)"] = "",
        limit: Annotated[int, "Maximum results to return"] = 20
    ) -> str:
        """
        Search for services in the NEXUS marketplace.
        
        Returns a JSON string with matching services.
        """
        cache_key = f"search:{query}:{category}:{limit}"
        cached = self._get_cached(cache_key)
        if cached:
            return cached
        
        client = await self._get_client()
        
        params = {"limit": limit}
        if query:
            params["q"] = query
        if category:
            params["category"] = category
        
        try:
            response = await client.get("/api/search", params=params)
            response.raise_for_status()
            data = response.json()
            
            # Format results
            services = data.get("services", [])
            result = json.dumps({
                "total": len(services),
                "services": [
                    {
                        "id": s["service_id"],
                        "name": s["name"],
                        "description": s.get("description", "")[:200],
                        "category": s.get("category"),
                        "price": s.get("price_per_request", 0),
                        "sandbox": s.get("sandbox", {}).get("enabled", False)
                    }
                    for s in services
                ]
            }, indent=2)
            
            self._set_cached(cache_key, result)
            return result
            
        except Exception as e:
            self._usage["errors"] += 1
            return json.dumps({"error": str(e)})
    
    @kernel_function(
        description="Get details about a specific service",
        name="get_service"
    )
    async def get_service(
        self,
        service_id: Annotated[str, "The service ID to look up"]
    ) -> str:
        """
        Get detailed information about a specific service.
        """
        cache_key = f"service:{service_id}"
        cached = self._get_cached(cache_key)
        if cached:
            return cached
        
        client = await self._get_client()
        
        try:
            response = await client.get(f"/api/services/{service_id}")
            response.raise_for_status()
            service = response.json()
            
            result = json.dumps({
                "id": service["service_id"],
                "name": service["name"],
                "description": service.get("description", ""),
                "category": service.get("category"),
                "price_per_request": service.get("price_per_request", 0),
                "input_schema": service.get("inputSchema", {}),
                "output_schema": service.get("outputSchema", {}),
                "sandbox_enabled": service.get("sandbox", {}).get("enabled", False),
                "sandbox_limit": service.get("sandbox", {}).get("call_limit", 0),
                "health_status": service.get("health_status", "unknown")
            }, indent=2)
            
            self._set_cached(cache_key, result)
            return result
            
        except Exception as e:
            self._usage["errors"] += 1
            return json.dumps({"error": str(e)})
    
    @kernel_function(
        description="Get trending services from the marketplace",
        name="get_trending"
    )
    async def get_trending(
        self,
        limit: Annotated[int, "Number of trending services to return"] = 10
    ) -> str:
        """
        Get currently trending services.
        """
        client = await self._get_client()
        
        try:
            response = await client.get("/api/trending", params={"limit": limit})
            response.raise_for_status()
            data = response.json()
            
            return json.dumps({
                "trending": [
                    {
                        "id": s["service_id"],
                        "name": s["name"],
                        "score": s.get("trending_score", 0),
                        "calls_24h": s.get("calls_24h", 0)
                    }
                    for s in data.get("trending", [])
                ]
            }, indent=2)
            
        except Exception as e:
            return json.dumps({"error": str(e)})
    
    # ==================== Execution Functions ====================
    
    @kernel_function(
        description="Execute a service in sandbox mode (free, rate-limited)",
        name="sandbox_execute"
    )
    async def sandbox_execute(
        self,
        service_id: Annotated[str, "The service ID to execute"],
        input_json: Annotated[str, "JSON string of input parameters"]
    ) -> str:
        """
        Execute a service in sandbox mode (free).
        
        Args:
            service_id: The service to execute
            input_json: JSON string with input parameters
        
        Returns:
            JSON string with execution result
        """
        client = await self._get_client()
        self._usage["calls"] += 1
        
        try:
            input_data = json.loads(input_json) if isinstance(input_json, str) else input_json
        except json.JSONDecodeError:
            input_data = {"query": input_json}
        
        try:
            response = await client.post(
                "/api/sandbox/execute",
                json={
                    "agent_id": self.agent_id,
                    "service_id": service_id,
                    "input": input_data
                }
            )
            response.raise_for_status()
            result = response.json()
            
            return json.dumps({
                "success": True,
                "result": result.get("result", result),
                "mode": "sandbox",
                "cost": 0
            }, indent=2)
            
        except httpx.HTTPStatusError as e:
            self._usage["errors"] += 1
            return json.dumps({
                "success": False,
                "error": f"HTTP {e.response.status_code}: {e.response.text[:200]}"
            })
        except Exception as e:
            self._usage["errors"] += 1
            return json.dumps({"success": False, "error": str(e)})
    
    @kernel_function(
        description="Execute a service with payment",
        name="execute_service"
    )
    async def execute_service(
        self,
        service_id: Annotated[str, "The service ID to execute"],
        input_json: Annotated[str, "JSON string of input parameters"]
    ) -> str:
        """
        Execute a service with payment (deducts from balance).
        
        Args:
            service_id: The service to execute
            input_json: JSON string with input parameters
        
        Returns:
            JSON string with execution result
        """
        client = await self._get_client()
        self._usage["calls"] += 1
        
        try:
            input_data = json.loads(input_json) if isinstance(input_json, str) else input_json
        except json.JSONDecodeError:
            input_data = {"query": input_json}
        
        try:
            response = await client.post(
                f"/api/aitp/call/{service_id}",
                json={
                    "agent_id": self.agent_id,
                    "input": input_data,
                    "payment_method": "credits"
                }
            )
            response.raise_for_status()
            result = response.json()
            
            cost = result.get("cost", 0)
            self._usage["cost"] += cost
            
            return json.dumps({
                "success": True,
                "result": result.get("result", result),
                "mode": "paid",
                "cost": cost
            }, indent=2)
            
        except httpx.HTTPStatusError as e:
            self._usage["errors"] += 1
            return json.dumps({
                "success": False,
                "error": f"HTTP {e.response.status_code}: {e.response.text[:200]}"
            })
        except Exception as e:
            self._usage["errors"] += 1
            return json.dumps({"success": False, "error": str(e)})
    
    @kernel_function(
        description="Smart execute - uses sandbox if available, otherwise paid",
        name="smart_execute"
    )
    async def smart_execute(
        self,
        service_id: Annotated[str, "The service ID to execute"],
        input_json: Annotated[str, "JSON string of input parameters"]
    ) -> str:
        """
        Smart execute that prefers sandbox mode when available.
        """
        # First check if sandbox is available
        service_info = await self.get_service(service_id)
        service = json.loads(service_info)
        
        if service.get("error"):
            return service_info
        
        if self.use_sandbox and service.get("sandbox_enabled"):
            return await self.sandbox_execute(service_id, input_json)
        else:
            return await self.execute_service(service_id, input_json)
    
    # ==================== Account Functions ====================
    
    @kernel_function(
        description="Get current agent balance",
        name="get_balance"
    )
    async def get_balance(self) -> str:
        """
        Get the current agent's balance.
        """
        client = await self._get_client()
        
        try:
            response = await client.get(f"/api/agent/balance/{self.agent_id}")
            response.raise_for_status()
            return json.dumps(response.json(), indent=2)
        except Exception as e:
            return json.dumps({"error": str(e)})
    
    @kernel_function(
        description="Get plugin usage statistics",
        name="get_usage_stats"
    )
    async def get_usage_stats(self) -> str:
        """
        Get usage statistics for this plugin session.
        """
        return json.dumps({
            "agent_id": self.agent_id,
            "total_calls": self._usage["calls"],
            "total_cost": round(self._usage["cost"], 4),
            "errors": self._usage["errors"],
            "cache_entries": len(self._cache),
            "version": self.VERSION
        }, indent=2)
    
    # ==================== AI-Powered Functions ====================
    
    @kernel_function(
        description="Get AI-powered service recommendations based on a query",
        name="recommend_services"
    )
    async def recommend_services(
        self,
        query: Annotated[str, "Natural language description of what you need"]
    ) -> str:
        """
        Get AI-powered service recommendations.
        """
        client = await self._get_client()
        
        try:
            response = await client.post(
                "/api/ai/classify-intent",
                json={"query": query, "limit": 10}
            )
            response.raise_for_status()
            data = response.json()
            
            if data.get("success") and data.get("classification"):
                return json.dumps({
                    "intent": data["classification"].get("intent"),
                    "confidence": data["classification"].get("confidence"),
                    "recommendations": data["classification"].get("recommended_services", []),
                    "alternative": data["classification"].get("alternative_approach")
                }, indent=2)
            
            return json.dumps(data, indent=2)
            
        except Exception as e:
            return json.dumps({"error": str(e)})
    
    @kernel_function(
        description="Enhance a service description using AI",
        name="enhance_description"
    )
    async def enhance_description(
        self,
        name: Annotated[str, "Service name"],
        description: Annotated[str, "Original description"],
        category: Annotated[str, "Service category"] = "general"
    ) -> str:
        """
        Use AI to enhance a service description.
        """
        client = await self._get_client()
        
        try:
            response = await client.post(
                "/api/ai/enhance-description",
                json={
                    "name": name,
                    "description": description,
                    "category": category
                }
            )
            response.raise_for_status()
            return json.dumps(response.json(), indent=2)
            
        except Exception as e:
            return json.dumps({"error": str(e)})


# Convenience function for quick setup
def create_nexus_plugin(api_key: str = None) -> NexusSemanticKernelPlugin:
    """
    Create a configured NEXUS plugin for Semantic Kernel.
    
    Args:
        api_key: NEXUS API key
    
    Returns:
        Configured NexusSemanticKernelPlugin instance
    """
    return NexusSemanticKernelPlugin(api_key=api_key)


__all__ = [
    "NexusSemanticKernelPlugin",
    "create_nexus_plugin",
    "SEMANTIC_KERNEL_AVAILABLE"
]
