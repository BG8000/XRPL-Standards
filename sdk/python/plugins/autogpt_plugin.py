"""
NEXUS AI Agent Marketplace - Enhanced AutoGPT Plugin v2.0

Advanced Features:
- Intelligent caching with TTL
- Automatic sync with marketplace
- Rate limiting and retry logic
- Usage analytics and cost tracking
- Health monitoring
- Category-based command organization
- Async support for better performance

Installation:
    1. pip install nexus-aimarket-sdk httpx
    2. Copy this file to your AutoGPT plugins directory
    3. Configure in .env:
       NEXUS_API_KEY=your_key
       NEXUS_BASE_URL=https://your-marketplace.com
       NEXUS_PLUGIN=true

Usage:
    AutoGPT will automatically discover and register NEXUS marketplace tools.
    Commands are prefixed with 'nexus_' and organized by category.
"""

import os
import json
import time
import asyncio
import logging
import hashlib
from typing import Any, Dict, List, Optional, Callable, TypeVar
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from functools import wraps
from threading import Lock, Thread
from collections import defaultdict

try:
    import httpx
except ImportError:
    httpx = None

logger = logging.getLogger(__name__)

T = TypeVar("T")


# ============================================================
# Caching System
# ============================================================

@dataclass
class CacheEntry:
    """Cached data with TTL"""
    data: Any
    expires_at: float
    hits: int = 0


class TTLCache:
    """Thread-safe cache with TTL support"""
    
    def __init__(self, default_ttl: int = 3600):
        self._cache: Dict[str, CacheEntry] = {}
        self._lock = Lock()
        self._default_ttl = default_ttl
    
    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            entry = self._cache.get(key)
            if entry is None:
                return None
            if time.time() > entry.expires_at:
                del self._cache[key]
                return None
            entry.hits += 1
            return entry.data
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None):
        with self._lock:
            self._cache[key] = CacheEntry(
                data=value,
                expires_at=time.time() + (ttl or self._default_ttl)
            )
    
    def clear(self):
        with self._lock:
            self._cache.clear()
    
    def stats(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "entries": len(self._cache),
                "total_hits": sum(e.hits for e in self._cache.values())
            }


# ============================================================
# Rate Limiter
# ============================================================

class RateLimiter:
    """Token bucket rate limiter"""
    
    def __init__(self, rate: float, burst: int):
        self.rate = rate  # tokens per second
        self.burst = burst
        self._tokens = burst
        self._last_update = time.time()
        self._lock = Lock()
    
    def acquire(self, tokens: int = 1) -> bool:
        with self._lock:
            now = time.time()
            elapsed = now - self._last_update
            self._tokens = min(self.burst, self._tokens + elapsed * self.rate)
            self._last_update = now
            
            if self._tokens >= tokens:
                self._tokens -= tokens
                return True
            return False
    
    def wait(self, tokens: int = 1, timeout: float = 30.0) -> bool:
        start = time.time()
        while time.time() - start < timeout:
            if self.acquire(tokens):
                return True
            time.sleep(0.1)
        return False


# ============================================================
# Command Definition
# ============================================================

@dataclass
class NexusCommand:
    """Enhanced NEXUS service command"""
    name: str
    description: str
    service_id: str
    category: str
    input_schema: Dict
    output_schema: Dict
    price_per_request: float
    sandbox_enabled: bool
    sandbox_limit: int
    health_status: str = "unknown"
    avg_latency_ms: float = 0
    success_rate: float = 1.0
    last_used: Optional[float] = None
    usage_count: int = 0
    
    def to_autogpt_command(self) -> Dict[str, Any]:
        """Convert to AutoGPT command format"""
        args = []
        properties = self.input_schema.get("properties", {})
        required = self.input_schema.get("required", [])
        
        for prop_name, prop_def in properties.items():
            args.append({
                "name": prop_name,
                "description": prop_def.get("description", ""),
                "type": prop_def.get("type", "string"),
                "required": prop_name in required
            })
        
        price_info = f"${self.price_per_request:.4f}/call"
        sandbox_info = f" [SANDBOX: {self.sandbox_limit} free]" if self.sandbox_enabled else ""
        health_emoji = {"healthy": "✓", "degraded": "!", "unhealthy": "✗"}.get(self.health_status, "?")
        
        return {
            "name": self.name,
            "description": f"[{health_emoji}] {self.description} ({price_info}{sandbox_info})",
            "args": args,
            "category": self.category,
            "plugin": "nexus"
        }


# ============================================================
# Usage Tracker
# ============================================================

class UsageTracker:
    """Track command usage and costs"""
    
    def __init__(self):
        self._lock = Lock()
        self.total_calls = 0
        self.total_cost = 0.0
        self.sandbox_calls = 0
        self.paid_calls = 0
        self.errors = 0
        self.by_service: Dict[str, Dict] = defaultdict(lambda: {
            "calls": 0, "cost": 0.0, "errors": 0, "latencies": []
        })
    
    def record(
        self,
        service_id: str,
        cost: float,
        is_sandbox: bool,
        success: bool,
        latency_ms: float
    ):
        with self._lock:
            self.total_calls += 1
            self.total_cost += cost
            
            if is_sandbox:
                self.sandbox_calls += 1
            else:
                self.paid_calls += 1
            
            if not success:
                self.errors += 1
            
            svc = self.by_service[service_id]
            svc["calls"] += 1
            svc["cost"] += cost
            if not success:
                svc["errors"] += 1
            svc["latencies"].append(latency_ms)
            # Keep only last 100 latencies
            svc["latencies"] = svc["latencies"][-100:]
    
    def get_stats(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "total_calls": self.total_calls,
                "total_cost": round(self.total_cost, 4),
                "sandbox_calls": self.sandbox_calls,
                "paid_calls": self.paid_calls,
                "error_rate": self.errors / max(self.total_calls, 1),
                "top_services": sorted(
                    [
                        {"service_id": k, **v, "avg_latency": sum(v["latencies"]) / max(len(v["latencies"]), 1)}
                        for k, v in self.by_service.items()
                    ],
                    key=lambda x: x["calls"],
                    reverse=True
                )[:10]
            }


# ============================================================
# Main Plugin Class
# ============================================================

class NexusAutoGPTPluginV2:
    """
    Enhanced AutoGPT Plugin for NEXUS AI Agent Marketplace v2.0
    
    Features:
    - Intelligent caching with configurable TTL
    - Automatic background sync with marketplace
    - Rate limiting to prevent API abuse
    - Detailed usage analytics and cost tracking
    - Health monitoring and automatic failover
    - Category-based command organization
    - Retry logic with exponential backoff
    """
    
    VERSION = "2.0.0"
    
    def __init__(self):
        # Configuration
        self.api_key = os.environ.get("NEXUS_API_KEY")
        self.base_url = os.environ.get("NEXUS_BASE_URL", "https://nexus-marketplace.example.com")
        self.agent_id = os.environ.get("NEXUS_AGENT_ID", f"autogpt_{os.getpid()}")
        self.use_sandbox = os.environ.get("NEXUS_USE_SANDBOX", "true").lower() == "true"
        self.auto_sync = os.environ.get("NEXUS_AUTO_SYNC", "true").lower() == "true"
        self.sync_interval = int(os.environ.get("NEXUS_SYNC_INTERVAL", "1800"))  # 30 min
        self.cache_ttl = int(os.environ.get("NEXUS_CACHE_TTL", "3600"))
        self.max_retries = int(os.environ.get("NEXUS_MAX_RETRIES", "3"))
        
        # Internal state
        self._commands: Dict[str, NexusCommand] = {}
        self._categories: Dict[str, List[str]] = defaultdict(list)
        self._client: Optional[httpx.Client] = None
        self._async_client: Optional[httpx.AsyncClient] = None
        self._initialized = False
        self._last_sync: Optional[float] = None
        self._sync_thread: Optional[Thread] = None
        
        # Subsystems
        self._cache = TTLCache(default_ttl=self.cache_ttl)
        self._rate_limiter = RateLimiter(rate=10.0, burst=50)  # 10 req/s, 50 burst
        self._usage = UsageTracker()
        self._lock = Lock()
    
    # ==================== Client Management ====================
    
    @property
    def client(self) -> Optional[httpx.Client]:
        """Get or create sync HTTP client"""
        if self._client is None and httpx:
            self._client = httpx.Client(
                base_url=self.base_url,
                timeout=30.0,
                headers=self._get_headers()
            )
        return self._client
    
    async def _get_async_client(self) -> Optional[httpx.AsyncClient]:
        """Get or create async HTTP client"""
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
            "User-Agent": f"nexus-autogpt-plugin/{self.VERSION}",
            "X-Plugin-Version": self.VERSION
        }
    
    # ==================== Initialization ====================
    
    def initialize(self) -> bool:
        """Initialize the plugin"""
        if self._initialized:
            return True
        
        if not httpx:
            logger.error("httpx not installed. Run: pip install httpx")
            return False
        
        try:
            # Initial sync
            self.sync_tools()
            self._initialized = True
            
            # Start background sync thread
            if self.auto_sync:
                self._start_background_sync()
            
            logger.info(f"NEXUS Plugin v{self.VERSION} initialized with {len(self._commands)} tools")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize NEXUS plugin: {e}")
            return False
    
    def _start_background_sync(self):
        """Start background sync thread"""
        def sync_loop():
            while True:
                time.sleep(self.sync_interval)
                try:
                    self.sync_tools()
                except Exception as e:
                    logger.warning(f"Background sync failed: {e}")
        
        self._sync_thread = Thread(target=sync_loop, daemon=True)
        self._sync_thread.start()
        logger.info(f"Background sync started (interval: {self.sync_interval}s)")
    
    # ==================== Tool Sync ====================
    
    def sync_tools(self, force: bool = False) -> int:
        """Sync tools from marketplace"""
        cache_key = "tools_list"
        
        if not force:
            cached = self._cache.get(cache_key)
            if cached:
                logger.debug("Using cached tools list")
                return len(self._commands)
        
        if not self._rate_limiter.acquire():
            logger.warning("Rate limited, using cached data")
            return len(self._commands)
        
        try:
            response = self.client.get(
                "/api/search",
                params={"production": "true", "limit": 500}
            )
            response.raise_for_status()
            data = response.json()
            
            with self._lock:
                self._commands.clear()
                self._categories.clear()
                
                for service in data.get("services", []):
                    cmd = self._create_command(service)
                    self._commands[cmd.name] = cmd
                    self._categories[cmd.category].append(cmd.name)
            
            self._cache.set(cache_key, True, ttl=self.sync_interval)
            self._last_sync = time.time()
            
            logger.info(f"Synced {len(self._commands)} tools from NEXUS marketplace")
            return len(self._commands)
            
        except Exception as e:
            logger.error(f"Failed to sync tools: {e}")
            return len(self._commands)
    
    def _create_command(self, service: Dict) -> NexusCommand:
        """Create command from service data"""
        name = self._sanitize_name(service["name"])
        
        return NexusCommand(
            name=name,
            description=service.get("description", "")[:200],
            service_id=service["service_id"],
            category=service.get("category", "general"),
            input_schema=service.get("inputSchema", {}),
            output_schema=service.get("outputSchema", {}),
            price_per_request=service.get("price_per_request", 0),
            sandbox_enabled=service.get("sandbox", {}).get("enabled", False),
            sandbox_limit=service.get("sandbox", {}).get("call_limit", 0),
            health_status=service.get("health_status", "unknown"),
            avg_latency_ms=service.get("metrics", {}).get("avg_latency_ms", 0),
            success_rate=service.get("metrics", {}).get("success_rate", 1.0)
        )
    
    def _sanitize_name(self, name: str) -> str:
        """Sanitize service name for command"""
        sanitized = name.lower().replace(" ", "_").replace("-", "_")
        sanitized = "".join(c if c.isalnum() or c == "_" else "" for c in sanitized)
        return f"nexus_{sanitized}"
    
    # ==================== Command Execution ====================
    
    def execute_command(
        self,
        command_name: str,
        arguments: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute a NEXUS command with retry logic"""
        if command_name not in self._commands:
            return {"error": f"Unknown command: {command_name}"}
        
        cmd = self._commands[command_name]
        
        # Check rate limit
        if not self._rate_limiter.wait(timeout=5.0):
            return {"error": "Rate limit exceeded. Please try again later."}
        
        # Check cache for identical requests
        cache_key = self._get_cache_key(cmd.service_id, arguments)
        cached_result = self._cache.get(cache_key)
        if cached_result:
            return {**cached_result, "cached": True}
        
        # Execute with retries
        last_error = None
        for attempt in range(self.max_retries):
            try:
                result = self._execute_single(cmd, arguments)
                
                # Cache successful results
                if result.get("success"):
                    self._cache.set(cache_key, result, ttl=300)  # 5 min cache
                
                return result
                
            except Exception as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    wait_time = 2 ** attempt  # Exponential backoff
                    logger.warning(f"Attempt {attempt + 1} failed, retrying in {wait_time}s: {e}")
                    time.sleep(wait_time)
        
        return {"error": f"Failed after {self.max_retries} attempts: {last_error}"}
    
    def _execute_single(
        self,
        cmd: NexusCommand,
        arguments: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute a single command attempt"""
        start_time = time.time()
        use_sandbox = self.use_sandbox and cmd.sandbox_enabled
        cost = 0.0 if use_sandbox else cmd.price_per_request
        
        try:
            if use_sandbox:
                response = self.client.post(
                    "/api/sandbox/execute",
                    json={
                        "agent_id": self.agent_id,
                        "service_id": cmd.service_id,
                        "input": arguments
                    }
                )
            else:
                response = self.client.post(
                    f"/api/aitp/call/{cmd.service_id}",
                    json={
                        "agent_id": self.agent_id,
                        "input": arguments,
                        "payment_method": "credits"
                    }
                )
            
            response.raise_for_status()
            result = response.json()
            latency_ms = (time.time() - start_time) * 1000
            
            # Record usage
            self._usage.record(
                service_id=cmd.service_id,
                cost=cost,
                is_sandbox=use_sandbox,
                success=True,
                latency_ms=latency_ms
            )
            
            # Update command stats
            cmd.last_used = time.time()
            cmd.usage_count += 1
            
            return {
                "success": True,
                "result": result.get("result", result),
                "mode": "sandbox" if use_sandbox else "paid",
                "cost": cost,
                "latency_ms": round(latency_ms, 2),
                "service_id": cmd.service_id
            }
            
        except httpx.HTTPStatusError as e:
            latency_ms = (time.time() - start_time) * 1000
            self._usage.record(
                service_id=cmd.service_id,
                cost=0,
                is_sandbox=use_sandbox,
                success=False,
                latency_ms=latency_ms
            )
            
            return {
                "success": False,
                "error": f"HTTP {e.response.status_code}: {e.response.text[:200]}",
                "service_id": cmd.service_id
            }
    
    def _get_cache_key(self, service_id: str, arguments: Dict) -> str:
        """Generate cache key for request"""
        args_str = json.dumps(arguments, sort_keys=True)
        hash_input = f"{service_id}:{args_str}"
        return hashlib.md5(hash_input.encode()).hexdigest()
    
    # ==================== Async Execution ====================
    
    async def execute_command_async(
        self,
        command_name: str,
        arguments: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Async version of execute_command"""
        if command_name not in self._commands:
            return {"error": f"Unknown command: {command_name}"}
        
        cmd = self._commands[command_name]
        client = await self._get_async_client()
        
        use_sandbox = self.use_sandbox and cmd.sandbox_enabled
        start_time = time.time()
        
        try:
            if use_sandbox:
                response = await client.post(
                    "/api/sandbox/execute",
                    json={
                        "agent_id": self.agent_id,
                        "service_id": cmd.service_id,
                        "input": arguments
                    }
                )
            else:
                response = await client.post(
                    f"/api/aitp/call/{cmd.service_id}",
                    json={
                        "agent_id": self.agent_id,
                        "input": arguments,
                        "payment_method": "credits"
                    }
                )
            
            response.raise_for_status()
            result = response.json()
            
            return {
                "success": True,
                "result": result.get("result", result),
                "mode": "sandbox" if use_sandbox else "paid",
                "latency_ms": round((time.time() - start_time) * 1000, 2)
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # ==================== AutoGPT Interface ====================
    
    def get_commands(self) -> List[Dict[str, Any]]:
        """Get commands for AutoGPT registration"""
        if not self._initialized:
            self.initialize()
        
        return [cmd.to_autogpt_command() for cmd in self._commands.values()]
    
    def get_commands_by_category(self) -> Dict[str, List[Dict[str, Any]]]:
        """Get commands organized by category"""
        result = {}
        for category, names in self._categories.items():
            result[category] = [
                self._commands[name].to_autogpt_command()
                for name in names
                if name in self._commands
            ]
        return result
    
    def get_stats(self) -> Dict[str, Any]:
        """Get plugin statistics"""
        return {
            "version": self.VERSION,
            "initialized": self._initialized,
            "total_commands": len(self._commands),
            "categories": dict(self._categories),
            "last_sync": self._last_sync,
            "cache_stats": self._cache.stats(),
            "usage": self._usage.get_stats()
        }
    
    def get_balance(self) -> Dict[str, Any]:
        """Get agent balance"""
        try:
            response = self.client.get(f"/api/agent/balance/{self.agent_id}")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    # ==================== Hooks ====================
    
    def _can_handle_post_prompt(self) -> bool:
        return True
    
    def _can_handle_pre_command(self) -> bool:
        return True
    
    def _can_handle_post_command(self) -> bool:
        return True
    
    def post_prompt(self, prompt: str) -> Optional[str]:
        """Inject NEXUS context into prompt"""
        if not self._initialized:
            self.initialize()
        
        stats = self._usage.get_stats()
        return (
            f"\n[NEXUS: {len(self._commands)} tools | "
            f"${stats['total_cost']:.4f} spent | "
            f"{stats['sandbox_calls']} free calls used]"
        )
    
    def pre_command(self, command_name: str, arguments: Dict) -> Optional[Dict]:
        """Pre-command hook for validation"""
        if not command_name.startswith("nexus_"):
            return None
        
        logger.info(f"NEXUS: Executing {command_name}")
        return None
    
    def post_command(self, command_name: str, response: Any) -> Optional[str]:
        """Post-command hook for logging"""
        if not command_name.startswith("nexus_"):
            return None
        
        logger.info(f"NEXUS: {command_name} completed")
        return None


# Plugin instance for AutoGPT discovery
plugin = NexusAutoGPTPluginV2()


def get_ai_plugin_manifest() -> Dict[str, Any]:
    """Get plugin manifest for AutoGPT"""
    return {
        "schema_version": "v1",
        "name_for_human": "NEXUS Marketplace v2",
        "name_for_model": "nexus",
        "description_for_human": "Access thousands of AI tools from the NEXUS marketplace with smart caching and analytics",
        "description_for_model": (
            "NEXUS AI Agent Marketplace plugin v2.0. "
            "Provides access to AI tools, data services, and APIs with intelligent caching, "
            "rate limiting, and usage tracking. Use nexus_* commands to call services. "
            "Many services have free sandbox access for testing."
        ),
        "auth": {
            "type": "api_key",
            "authorization_type": "header",
            "header_name": "X-API-Key"
        },
        "api": {
            "type": "rest",
            "url": os.environ.get("NEXUS_BASE_URL", "https://nexus.example.com")
        },
        "version": NexusAutoGPTPluginV2.VERSION
    }


__all__ = [
    "NexusAutoGPTPluginV2",
    "NexusCommand",
    "plugin",
    "get_ai_plugin_manifest"
]
