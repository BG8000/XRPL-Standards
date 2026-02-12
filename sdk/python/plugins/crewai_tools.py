"""
NEXUS AI Agent Marketplace - Enhanced CrewAI Tools v2.0

Advanced Features:
- Async tool execution for better performance
- Smart caching with automatic invalidation
- Detailed execution metrics and cost tracking
- Health-aware tool selection
- Automatic retry with exponential backoff
- Tool capability detection
- Multi-tool orchestration support

Installation:
    pip install nexus-aimarket-sdk crewai httpx

Usage:
    from crewai import Agent, Task, Crew
    from nexus_sdk.plugins.crewai_tools import NexusToolkitV2, NexusCrewAITool

    # Initialize toolkit
    toolkit = NexusToolkitV2(api_key="your_key")
    
    # Get tools for specific category
    ai_tools = toolkit.get_tools(category="ai", limit=10)
    
    # Or create a single tool from service ID
    weather_tool = await NexusCrewAITool.from_service(toolkit, "svc_weather")
    
    # Create agent with NEXUS tools
    researcher = Agent(
        role="AI Researcher",
        goal="Research topics using AI-powered tools",
        tools=ai_tools,
        verbose=True
    )
"""

import os
import json
import time
import asyncio
import hashlib
import logging
from typing import Any, Callable, Dict, List, Optional, Type, Union
from dataclasses import dataclass, field
from datetime import datetime
from functools import wraps
from threading import Lock

try:
    import httpx
except ImportError:
    httpx = None

try:
    from crewai.tools import BaseTool
    from pydantic import BaseModel, Field
    CREWAI_AVAILABLE = True
except ImportError:
    BaseTool = None
    BaseModel = None
    Field = None
    CREWAI_AVAILABLE = False

logger = logging.getLogger(__name__)


# ============================================================
# Exceptions
# ============================================================

class NexusToolError(Exception):
    """Base exception for NEXUS tool errors"""
    pass


class NexusRateLimitError(NexusToolError):
    """Rate limit exceeded"""
    pass


class NexusServiceUnavailableError(NexusToolError):
    """Service temporarily unavailable"""
    pass


# ============================================================
# Caching
# ============================================================

@dataclass
class CacheEntry:
    """Cached result with metadata"""
    data: Any
    expires_at: float
    service_id: str
    input_hash: str
    hits: int = 0


class ResultCache:
    """Thread-safe result cache with TTL"""
    
    def __init__(self, default_ttl: int = 300):
        self._cache: Dict[str, CacheEntry] = {}
        self._lock = Lock()
        self._default_ttl = default_ttl
        self._hits = 0
        self._misses = 0
    
    def _make_key(self, service_id: str, inputs: Dict) -> str:
        input_str = json.dumps(inputs, sort_keys=True)
        return hashlib.sha256(f"{service_id}:{input_str}".encode()).hexdigest()[:16]
    
    def get(self, service_id: str, inputs: Dict) -> Optional[Any]:
        key = self._make_key(service_id, inputs)
        with self._lock:
            entry = self._cache.get(key)
            if entry and time.time() < entry.expires_at:
                entry.hits += 1
                self._hits += 1
                return entry.data
            if entry:
                del self._cache[key]
            self._misses += 1
            return None
    
    def set(self, service_id: str, inputs: Dict, data: Any, ttl: Optional[int] = None):
        key = self._make_key(service_id, inputs)
        with self._lock:
            self._cache[key] = CacheEntry(
                data=data,
                expires_at=time.time() + (ttl or self._default_ttl),
                service_id=service_id,
                input_hash=key
            )
    
    def invalidate(self, service_id: str):
        with self._lock:
            keys_to_delete = [k for k, v in self._cache.items() if v.service_id == service_id]
            for key in keys_to_delete:
                del self._cache[key]
    
    def clear(self):
        with self._lock:
            self._cache.clear()
    
    def stats(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "entries": len(self._cache),
                "hits": self._hits,
                "misses": self._misses,
                "hit_rate": self._hits / max(self._hits + self._misses, 1)
            }


# ============================================================
# Metrics
# ============================================================

@dataclass
class ExecutionMetrics:
    """Track tool execution metrics"""
    total_calls: int = 0
    successful_calls: int = 0
    failed_calls: int = 0
    total_cost: float = 0.0
    total_latency_ms: float = 0.0
    sandbox_calls: int = 0
    paid_calls: int = 0
    cache_hits: int = 0
    retries: int = 0
    
    def record_execution(
        self,
        success: bool,
        cost: float,
        latency_ms: float,
        is_sandbox: bool,
        from_cache: bool = False,
        retry_count: int = 0
    ):
        self.total_calls += 1
        if success:
            self.successful_calls += 1
        else:
            self.failed_calls += 1
        self.total_cost += cost
        self.total_latency_ms += latency_ms
        if is_sandbox:
            self.sandbox_calls += 1
        else:
            self.paid_calls += 1
        if from_cache:
            self.cache_hits += 1
        self.retries += retry_count
    
    def to_dict(self) -> Dict[str, Any]:
        avg_latency = self.total_latency_ms / max(self.total_calls, 1)
        success_rate = self.successful_calls / max(self.total_calls, 1)
        return {
            "total_calls": self.total_calls,
            "successful_calls": self.successful_calls,
            "failed_calls": self.failed_calls,
            "success_rate": round(success_rate, 3),
            "total_cost": round(self.total_cost, 4),
            "avg_latency_ms": round(avg_latency, 2),
            "sandbox_calls": self.sandbox_calls,
            "paid_calls": self.paid_calls,
            "cache_hits": self.cache_hits,
            "cache_hit_rate": round(self.cache_hits / max(self.total_calls, 1), 3),
            "total_retries": self.retries
        }


# ============================================================
# Tool Implementation
# ============================================================

class NexusCrewAITool:
    """
    Enhanced CrewAI-compatible tool for NEXUS services.
    
    Features:
    - Automatic caching
    - Retry with backoff
    - Health awareness
    - Cost tracking
    """
    
    def __init__(
        self,
        toolkit: "NexusToolkitV2",
        service_id: str,
        name: str,
        description: str,
        input_schema: Dict,
        output_schema: Dict,
        category: str,
        price_per_request: float,
        sandbox_enabled: bool,
        sandbox_limit: int,
        health_status: str = "unknown"
    ):
        self.toolkit = toolkit
        self.service_id = service_id
        self.name = name
        self.description = description
        self.input_schema = input_schema
        self.output_schema = output_schema
        self.category = category
        self.price_per_request = price_per_request
        self.sandbox_enabled = sandbox_enabled
        self.sandbox_limit = sandbox_limit
        self.health_status = health_status
        self._metrics = ExecutionMetrics()
    
    @classmethod
    async def from_service(
        cls,
        toolkit: "NexusToolkitV2",
        service_id: str
    ) -> "NexusCrewAITool":
        """Create tool from service ID"""
        service = await toolkit.fetch_service(service_id)
        if not service:
            raise NexusToolError(f"Service not found: {service_id}")
        
        return cls(
            toolkit=toolkit,
            service_id=service_id,
            name=toolkit._sanitize_name(service["name"]),
            description=service.get("description", "")[:500],
            input_schema=service.get("inputSchema", {}),
            output_schema=service.get("outputSchema", {}),
            category=service.get("category", "general"),
            price_per_request=service.get("price_per_request", 0),
            sandbox_enabled=service.get("sandbox", {}).get("enabled", False),
            sandbox_limit=service.get("sandbox", {}).get("call_limit", 0),
            health_status=service.get("health_status", "unknown")
        )
    
    def _run(self, **kwargs) -> str:
        """Sync execution for CrewAI"""
        return asyncio.get_event_loop().run_until_complete(self._arun(**kwargs))
    
    async def _arun(self, **kwargs) -> str:
        """Async execution"""
        # Check cache
        cached = self.toolkit._cache.get(self.service_id, kwargs)
        if cached:
            self._metrics.record_execution(True, 0, 0, True, from_cache=True)
            return json.dumps(cached, indent=2)
        
        # Execute with retry
        result = await self._execute_with_retry(kwargs)
        
        if result.get("success"):
            # Cache successful results
            self.toolkit._cache.set(self.service_id, kwargs, result.get("result"))
        
        return json.dumps(result.get("result", result), indent=2)
    
    async def _execute_with_retry(
        self,
        inputs: Dict,
        max_retries: int = 3
    ) -> Dict[str, Any]:
        """Execute with exponential backoff retry"""
        last_error = None
        
        for attempt in range(max_retries):
            start_time = time.time()
            use_sandbox = self.toolkit.use_sandbox and self.sandbox_enabled
            cost = 0.0 if use_sandbox else self.price_per_request
            
            try:
                result = await self.toolkit._execute(
                    service_id=self.service_id,
                    inputs=inputs,
                    use_sandbox=use_sandbox
                )
                
                latency_ms = (time.time() - start_time) * 1000
                self._metrics.record_execution(
                    success=True,
                    cost=cost,
                    latency_ms=latency_ms,
                    is_sandbox=use_sandbox,
                    retry_count=attempt
                )
                
                return {
                    "success": True,
                    "result": result,
                    "latency_ms": round(latency_ms, 2),
                    "cost": cost,
                    "mode": "sandbox" if use_sandbox else "paid"
                }
                
            except NexusRateLimitError:
                wait_time = 2 ** attempt
                logger.warning(f"Rate limited, waiting {wait_time}s")
                await asyncio.sleep(wait_time)
                last_error = "Rate limit exceeded"
                
            except NexusServiceUnavailableError as e:
                wait_time = 2 ** attempt
                logger.warning(f"Service unavailable, retry {attempt + 1}/{max_retries}")
                await asyncio.sleep(wait_time)
                last_error = str(e)
                
            except Exception as e:
                latency_ms = (time.time() - start_time) * 1000
                self._metrics.record_execution(
                    success=False,
                    cost=0,
                    latency_ms=latency_ms,
                    is_sandbox=use_sandbox,
                    retry_count=attempt
                )
                last_error = str(e)
                
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt)
        
        return {"success": False, "error": last_error}
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get tool execution metrics"""
        return self._metrics.to_dict()
    
    def __call__(self, **kwargs) -> str:
        """Make tool callable"""
        return self._run(**kwargs)


def create_crewai_tool(
    toolkit: "NexusToolkitV2",
    service: Dict[str, Any]
) -> Any:
    """
    Create a CrewAI-compatible tool from service data.
    
    If CrewAI is installed, creates a proper BaseTool subclass.
    Otherwise, returns a NexusCrewAITool wrapper.
    """
    nexus_tool = NexusCrewAITool(
        toolkit=toolkit,
        service_id=service["service_id"],
        name=toolkit._sanitize_name(service["name"]),
        description=service.get("description", "")[:500],
        input_schema=service.get("inputSchema", {}),
        output_schema=service.get("outputSchema", {}),
        category=service.get("category", "general"),
        price_per_request=service.get("price_per_request", 0),
        sandbox_enabled=service.get("sandbox", {}).get("enabled", False),
        sandbox_limit=service.get("sandbox", {}).get("call_limit", 0),
        health_status=service.get("health_status", "unknown")
    )
    
    if not CREWAI_AVAILABLE:
        return nexus_tool
    
    # Create dynamic Pydantic model for inputs
    input_fields = {}
    properties = service.get("inputSchema", {}).get("properties", {})
    required = set(service.get("inputSchema", {}).get("required", []))
    
    for field_name, field_def in properties.items():
        field_type = str
        if field_def.get("type") == "integer":
            field_type = int
        elif field_def.get("type") == "number":
            field_type = float
        elif field_def.get("type") == "boolean":
            field_type = bool
        elif field_def.get("type") == "array":
            field_type = list
        elif field_def.get("type") == "object":
            field_type = dict
        
        default = ... if field_name in required else None
        input_fields[field_name] = (
            field_type,
            Field(default=default, description=field_def.get("description", ""))
        )
    
    # Create dynamic input model
    InputModel = type(f"{nexus_tool.name}Input", (BaseModel,), {
        "__annotations__": {k: v[0] for k, v in input_fields.items()},
        **{k: v[1] for k, v in input_fields.items()}
    })
    
    # Create BaseTool subclass
    class DynamicNexusTool(BaseTool):
        name: str = nexus_tool.name
        description: str = f"{nexus_tool.description} [${nexus_tool.price_per_request}/call]"
        args_schema: Type[BaseModel] = InputModel
        
        def _run(self, **kwargs) -> str:
            return nexus_tool._run(**kwargs)
        
        async def _arun(self, **kwargs) -> str:
            return await nexus_tool._arun(**kwargs)
    
    return DynamicNexusTool()


# ============================================================
# Main Toolkit Class
# ============================================================

class NexusToolkitV2:
    """
    Enhanced CrewAI Toolkit for NEXUS AI Agent Marketplace v2.0
    
    Features:
    - Async-first design for better performance
    - Smart caching with configurable TTL
    - Comprehensive metrics and cost tracking
    - Health-aware tool selection
    - Automatic service refresh
    - Category and protocol filtering
    """
    
    VERSION = "2.0.0"
    
    def __init__(
        self,
        api_key: str = None,
        base_url: str = None,
        use_sandbox: bool = True,
        cache_ttl: int = 300,
        auto_refresh: bool = True,
        refresh_interval: int = 1800
    ):
        self.api_key = api_key or os.environ.get("NEXUS_API_KEY")
        self.base_url = (base_url or os.environ.get("NEXUS_BASE_URL", "https://nexus.example.com")).rstrip("/")
        self.use_sandbox = use_sandbox
        self.auto_refresh = auto_refresh
        self.refresh_interval = refresh_interval
        
        self._cache = ResultCache(default_ttl=cache_ttl)
        self._services_cache: Dict[str, Dict] = {}
        self._tools_cache: Dict[str, Any] = {}
        self._last_refresh: Optional[float] = None
        self._metrics = ExecutionMetrics()
        self._lock = Lock()
        
        self._client: Optional[httpx.AsyncClient] = None
        self._sync_client: Optional[httpx.Client] = None
    
    @property
    def sync_client(self) -> Optional[httpx.Client]:
        """Get sync HTTP client"""
        if self._sync_client is None and httpx:
            self._sync_client = httpx.Client(
                base_url=self.base_url,
                timeout=30.0,
                headers=self._get_headers()
            )
        return self._sync_client
    
    async def _get_client(self) -> Optional[httpx.AsyncClient]:
        """Get async HTTP client"""
        if self._client is None and httpx:
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
                timeout=30.0,
                headers=self._get_headers()
            )
        return self._client
    
    def _get_headers(self) -> Dict[str, str]:
        return {
            "X-API-Key": self.api_key or "",
            "Content-Type": "application/json",
            "User-Agent": f"nexus-crewai-toolkit/{self.VERSION}"
        }
    
    def _sanitize_name(self, name: str) -> str:
        sanitized = name.lower().replace(" ", "_").replace("-", "_")
        sanitized = "".join(c if c.isalnum() or c == "_" else "" for c in sanitized)
        return f"nexus_{sanitized}"
    
    # ==================== Service Fetching ====================
    
    async def fetch_services(
        self,
        category: str = None,
        protocol: str = None,
        sandbox_only: bool = False,
        healthy_only: bool = False,
        limit: int = 100
    ) -> List[Dict]:
        """Fetch services from marketplace"""
        client = await self._get_client()
        
        params = {"limit": limit, "production": "true"}
        if category:
            params["category"] = category
        if protocol:
            params["protocol"] = protocol
        if sandbox_only:
            params["sandbox"] = "true"
        
        try:
            response = await client.get("/api/search", params=params)
            response.raise_for_status()
            data = response.json()
            
            services = data.get("services", [])
            
            if healthy_only:
                services = [s for s in services if s.get("health_status") == "healthy"]
            
            # Update cache
            for svc in services:
                self._services_cache[svc["service_id"]] = svc
            
            self._last_refresh = time.time()
            return services
            
        except Exception as e:
            logger.error(f"Failed to fetch services: {e}")
            return list(self._services_cache.values())
    
    async def fetch_service(self, service_id: str) -> Optional[Dict]:
        """Fetch single service details"""
        if service_id in self._services_cache:
            return self._services_cache[service_id]
        
        client = await self._get_client()
        
        try:
            response = await client.get(f"/api/services/{service_id}")
            response.raise_for_status()
            service = response.json()
            self._services_cache[service_id] = service
            return service
        except Exception as e:
            logger.error(f"Failed to fetch service {service_id}: {e}")
            return None
    
    # ==================== Tool Creation ====================
    
    def get_tools(
        self,
        category: str = None,
        protocol: str = None,
        sandbox_only: bool = False,
        healthy_only: bool = False,
        limit: int = 20,
        service_ids: List[str] = None
    ) -> List[Any]:
        """
        Get CrewAI-compatible tools from marketplace.
        
        Args:
            category: Filter by category (ai, data, utility, etc.)
            protocol: Filter by protocol (mcp, acp, a2a, anp, aitp)
            sandbox_only: Only include sandbox-enabled services
            healthy_only: Only include healthy services
            limit: Maximum tools to return
            service_ids: Specific service IDs to include
        
        Returns:
            List of CrewAI-compatible tools
        """
        # Fetch services synchronously
        loop = asyncio.new_event_loop()
        try:
            services = loop.run_until_complete(
                self.fetch_services(
                    category=category,
                    protocol=protocol,
                    sandbox_only=sandbox_only,
                    healthy_only=healthy_only,
                    limit=limit
                )
            )
        finally:
            loop.close()
        
        # Filter by service_ids if specified
        if service_ids:
            services = [s for s in services if s["service_id"] in service_ids]
        
        # Create tools
        tools = []
        for service in services[:limit]:
            service_id = service["service_id"]
            
            # Check cache
            if service_id in self._tools_cache:
                tools.append(self._tools_cache[service_id])
                continue
            
            # Create new tool
            tool = create_crewai_tool(self, service)
            self._tools_cache[service_id] = tool
            tools.append(tool)
        
        return tools
    
    async def get_tools_async(
        self,
        category: str = None,
        limit: int = 20
    ) -> List[Any]:
        """Async version of get_tools"""
        services = await self.fetch_services(category=category, limit=limit)
        
        tools = []
        for service in services:
            service_id = service["service_id"]
            if service_id not in self._tools_cache:
                self._tools_cache[service_id] = create_crewai_tool(self, service)
            tools.append(self._tools_cache[service_id])
        
        return tools
    
    def get_tool(self, service_id: str) -> Any:
        """Get a specific tool by service ID"""
        if service_id in self._tools_cache:
            return self._tools_cache[service_id]
        
        loop = asyncio.new_event_loop()
        try:
            service = loop.run_until_complete(self.fetch_service(service_id))
        finally:
            loop.close()
        
        if not service:
            raise NexusToolError(f"Service not found: {service_id}")
        
        tool = create_crewai_tool(self, service)
        self._tools_cache[service_id] = tool
        return tool
    
    # ==================== Execution ====================
    
    async def _execute(
        self,
        service_id: str,
        inputs: Dict,
        use_sandbox: bool = True
    ) -> Dict[str, Any]:
        """Execute a service"""
        client = await self._get_client()
        agent_id = f"crewai_{os.getpid()}"
        
        try:
            if use_sandbox:
                response = await client.post(
                    "/api/sandbox/execute",
                    json={
                        "agent_id": agent_id,
                        "service_id": service_id,
                        "input": inputs
                    }
                )
            else:
                response = await client.post(
                    f"/api/aitp/call/{service_id}",
                    json={
                        "agent_id": agent_id,
                        "input": inputs,
                        "payment_method": "credits"
                    }
                )
            
            if response.status_code == 429:
                raise NexusRateLimitError("Rate limit exceeded")
            
            if response.status_code >= 500:
                raise NexusServiceUnavailableError(f"Service error: {response.status_code}")
            
            response.raise_for_status()
            result = response.json()
            return result.get("result", result)
            
        except httpx.HTTPStatusError as e:
            if e.response.status_code == 429:
                raise NexusRateLimitError("Rate limit exceeded")
            raise NexusToolError(f"HTTP error: {e.response.status_code}")
    
    # ==================== Utility Methods ====================
    
    def list_categories(self) -> List[str]:
        """Get available categories"""
        return sorted(set(s.get("category", "general") for s in self._services_cache.values()))
    
    def get_balance(self) -> Dict[str, Any]:
        """Get agent balance"""
        try:
            response = self.sync_client.get(f"/api/agent/balance/crewai_{os.getpid()}")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    def get_metrics(self) -> Dict[str, Any]:
        """Get toolkit metrics"""
        return {
            "version": self.VERSION,
            "total_tools_cached": len(self._tools_cache),
            "total_services_cached": len(self._services_cache),
            "cache_stats": self._cache.stats(),
            "execution_metrics": self._metrics.to_dict(),
            "last_refresh": self._last_refresh
        }
    
    def clear_cache(self):
        """Clear all caches"""
        self._cache.clear()
        self._tools_cache.clear()
        self._services_cache.clear()


# ============================================================
# Convenience Functions
# ============================================================

def get_nexus_tools(
    category: str = None,
    limit: int = 20,
    api_key: str = None,
    use_sandbox: bool = True
) -> List[Any]:
    """
    Quick function to get NEXUS tools for CrewAI.
    
    Args:
        category: Filter by category
        limit: Maximum tools
        api_key: NEXUS API key
        use_sandbox: Use sandbox mode
    
    Returns:
        List of CrewAI-compatible tools
    """
    toolkit = NexusToolkitV2(api_key=api_key, use_sandbox=use_sandbox)
    return toolkit.get_tools(category=category, limit=limit)


async def get_nexus_tools_async(
    category: str = None,
    limit: int = 20,
    api_key: str = None
) -> List[Any]:
    """Async version of get_nexus_tools"""
    toolkit = NexusToolkitV2(api_key=api_key)
    return await toolkit.get_tools_async(category=category, limit=limit)


__all__ = [
    "NexusToolkitV2",
    "NexusCrewAITool",
    "NexusToolError",
    "NexusRateLimitError",
    "NexusServiceUnavailableError",
    "create_crewai_tool",
    "get_nexus_tools",
    "get_nexus_tools_async"
]
