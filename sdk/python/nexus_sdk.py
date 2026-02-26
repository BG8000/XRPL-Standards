"""
NEXUS AI Agent Marketplace - Official Python SDK

A Python SDK for integrating with the NEXUS AI Agent Marketplace.
Enables service discovery, agent registration, metrics access, and more.

Installation:
    pip install nexus-aimarket-sdk

Usage:
    from nexus_sdk import NexusClient
    
    client = NexusClient(api_key="nxs_your_api_key")
    services = client.search(protocol="mcp", sandbox=True)
"""

import httpx
import json
from typing import Optional, Dict, List, Any
from dataclasses import dataclass
from datetime import datetime


@dataclass
class NexusConfig:
    """Configuration for NEXUS SDK"""
    base_url: str = "https://agent-marketplace-38.preview.emergentagent.com"
    api_key: Optional[str] = None
    timeout: float = 30.0
    retry_attempts: int = 3


class NexusError(Exception):
    """Base exception for NEXUS SDK errors"""
    def __init__(self, message: str, status_code: int = None, response: dict = None):
        self.message = message
        self.status_code = status_code
        self.response = response
        super().__init__(self.message)


class NexusAuthError(NexusError):
    """Authentication error"""
    pass


class NexusRateLimitError(NexusError):
    """Rate limit exceeded"""
    def __init__(self, message: str, retry_after: int = None, **kwargs):
        self.retry_after = retry_after
        super().__init__(message, **kwargs)


class NexusClient:
    """
    NEXUS AI Agent Marketplace Python SDK
    
    Example:
        client = NexusClient(api_key="nxs_your_api_key")
        
        # Search for services
        services = client.search(protocol="mcp", sandbox=True)
        
        # Get trending services
        trending = client.trending()
        
        # Get service metrics
        metrics = client.get_service_metrics("svc_123")
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = None,
        timeout: float = 30.0
    ):
        """
        Initialize the NEXUS client.
        
        Args:
            api_key: Your NEXUS API key (optional for public endpoints)
            base_url: API base URL (default: production URL)
            timeout: Request timeout in seconds
        """
        self.config = NexusConfig(
            api_key=api_key,
            base_url=base_url or NexusConfig.base_url,
            timeout=timeout
        )
        self._client = httpx.Client(timeout=timeout)
    
    def _get_headers(self) -> Dict[str, str]:
        """Get request headers including API key if set"""
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "nexus-python-sdk/1.0.0"
        }
        if self.config.api_key:
            headers["X-API-Key"] = self.config.api_key
        return headers
    
    def _request(
        self,
        method: str,
        endpoint: str,
        params: Dict = None,
        data: Dict = None,
        require_auth: bool = False
    ) -> Dict[str, Any]:
        """Make an API request"""
        if require_auth and not self.config.api_key:
            raise NexusAuthError("API key required for this endpoint")
        
        url = f"{self.config.base_url}/api{endpoint}"
        headers = self._get_headers()
        
        try:
            if method.upper() == "GET":
                response = self._client.get(url, headers=headers, params=params)
            elif method.upper() == "POST":
                response = self._client.post(url, headers=headers, json=data)
            elif method.upper() == "PUT":
                response = self._client.put(url, headers=headers, json=data)
            elif method.upper() == "DELETE":
                response = self._client.delete(url, headers=headers)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            # Handle errors
            if response.status_code == 401:
                raise NexusAuthError("Invalid or missing API key", status_code=401)
            elif response.status_code == 429:
                retry_after = response.headers.get("Retry-After", 60)
                raise NexusRateLimitError(
                    "Rate limit exceeded",
                    retry_after=int(retry_after),
                    status_code=429
                )
            elif response.status_code >= 400:
                error_data = response.json() if response.text else {}
                raise NexusError(
                    error_data.get("detail", f"Request failed: {response.status_code}"),
                    status_code=response.status_code,
                    response=error_data
                )
            
            return response.json()
            
        except httpx.RequestError as e:
            raise NexusError(f"Request failed: {str(e)}")
    
    # ==================== Discovery APIs ====================
    
    def search(
        self,
        query: str = None,
        protocol: str = None,
        category: str = None,
        sandbox: bool = None,
        production: bool = None,
        trending: str = None,
        min_price: float = None,
        max_price: float = None,
        limit: int = 50,
        offset: int = 0
    ) -> Dict[str, Any]:
        """
        Search for services with various filters.
        
        Args:
            query: Text search query
            protocol: Filter by protocol (mcp, acp, a2a, anp, aitp)
            category: Filter by category
            sandbox: Filter sandbox-enabled services
            production: Filter production services (not sandbox-only)
            trending: Sort by trending metric (score, rising, hot)
            min_price: Minimum price per request
            max_price: Maximum price per request
            limit: Number of results (max 200)
            offset: Pagination offset
        
        Returns:
            Search results with services and metadata
        """
        params = {"limit": limit, "offset": offset}
        if query:
            params["query"] = query
        if protocol:
            params["protocol"] = protocol
        if category:
            params["category"] = category
        if sandbox is not None:
            params["sandbox"] = str(sandbox).lower()
        if production is not None:
            params["production"] = str(production).lower()
        if trending:
            params["trending"] = trending
        if min_price is not None:
            params["min_price"] = min_price
        if max_price is not None:
            params["max_price"] = max_price
        
        return self._request("GET", "/search", params=params)
    
    def get_protocols(self) -> Dict[str, Any]:
        """
        Get list of supported protocols and their metadata.
        
        Returns:
            Protocol information including endpoints and capabilities
        """
        return self._request("GET", "/search/protocols")
    
    def get_categories(self) -> Dict[str, Any]:
        """
        Get list of service categories with counts.
        
        Returns:
            Categories with service counts
        """
        return self._request("GET", "/search/categories")
    
    def get_service(self, service_id: str) -> Dict[str, Any]:
        """
        Get detailed information about a specific service.
        
        Args:
            service_id: The service ID
        
        Returns:
            Service details
        """
        return self._request("GET", f"/services/{service_id}")
    
    def get_service_health(self, service_id: str) -> Dict[str, Any]:
        """
        Get health and availability status for a service.
        
        Args:
            service_id: The service ID
        
        Returns:
            Health status and diagnostics
        """
        return self._request("GET", f"/registry/services/{service_id}/health")
    
    # ==================== Registry APIs ====================
    
    def get_registry(
        self,
        protocol: str = None,
        sandbox_only: bool = None,
        trending: str = None,
        category: str = None,
        limit: int = 100
    ) -> Dict[str, Any]:
        """
        Get the registry-level agents.json export.
        
        Args:
            protocol: Filter by protocol
            sandbox_only: Filter sandbox-only services
            trending: Sort by trending metric
            category: Filter by category
            limit: Number of results
        
        Returns:
            Registry export in agents.json format
        """
        params = {"limit": limit}
        if protocol:
            params["protocol"] = protocol
        if sandbox_only is not None:
            params["sandbox_only"] = str(sandbox_only).lower()
        if trending:
            params["trending"] = trending
        if category:
            params["category"] = category
        
        return self._request("GET", "/registry/agents.json", params=params)
    
    def get_registry_stats(self) -> Dict[str, Any]:
        """
        Get registry statistics.
        
        Returns:
            Statistics about the registry
        """
        return self._request("GET", "/registry/stats")
    
    # ==================== Trending APIs ====================
    
    def trending(self, limit: int = 20, category: str = None) -> Dict[str, Any]:
        """
        Get trending services based on weighted algorithm.
        
        Args:
            limit: Number of results
            category: Filter by category
        
        Returns:
            Trending services with scores
        """
        params = {"limit": limit}
        if category:
            params["category"] = category
        return self._request("GET", "/trending", params=params)
    
    def hot_sandbox(self, limit: int = 10) -> Dict[str, Any]:
        """
        Get services with the most sandbox activity.
        
        Args:
            limit: Number of results
        
        Returns:
            Hot sandbox services
        """
        return self._request("GET", "/trending/hot-sandbox", params={"limit": limit})
    
    def rising(self, hours: int = 24, limit: int = 10) -> Dict[str, Any]:
        """
        Get services with fastest growth.
        
        Args:
            hours: Time period in hours
            limit: Number of results
        
        Returns:
            Rising services with growth rates
        """
        return self._request("GET", "/trending/rising", params={"hours": hours, "limit": limit})
    
    # ==================== Metrics APIs ====================
    
    def get_service_metrics(
        self,
        service_id: str,
        period: str = "7d"
    ) -> Dict[str, Any]:
        """
        Get metrics for a specific service.
        
        Args:
            service_id: The service ID
            period: Time period (1d, 7d, 30d, 90d)
        
        Returns:
            Service metrics including requests, protocol usage, conversions
        """
        return self._request(
            "GET",
            f"/metrics/services/{service_id}",
            params={"period": period}
        )
    
    def get_protocol_metrics(
        self,
        protocol_name: str,
        period: str = "7d"
    ) -> Dict[str, Any]:
        """
        Get metrics for a specific protocol.
        
        Args:
            protocol_name: Protocol name (mcp, acp, a2a, anp, aitp)
            period: Time period (1d, 7d, 30d)
        
        Returns:
            Protocol-wide metrics
        """
        return self._request(
            "GET",
            f"/metrics/protocols/{protocol_name}",
            params={"period": period}
        )
    
    def get_platform_metrics(self, period: str = "7d") -> Dict[str, Any]:
        """
        Get platform-wide metrics.
        
        Args:
            period: Time period (1d, 7d, 30d)
        
        Returns:
            Platform metrics
        """
        return self._request("GET", "/metrics/platform", params={"period": period})
    
    # ==================== MCP Gateway APIs ====================
    
    def list_tools(self) -> Dict[str, Any]:
        """
        List all available MCP tools.
        
        Returns:
            List of tools in MCP format
        """
        return self._request("GET", "/mcp/tools")
    
    def execute_tool(
        self,
        tool_name: str,
        parameters: Dict[str, Any],
        agent_id: str,
        payment_proof: str
    ) -> Dict[str, Any]:
        """
        Execute a tool with payment verification.
        
        Args:
            tool_name: Name or ID of the tool
            parameters: Tool parameters
            agent_id: Your agent ID
            payment_proof: Payment proof string
        
        Returns:
            Tool execution result
        """
        return self._request(
            "POST",
            "/mcp/execute",
            data={
                "tool_name": tool_name,
                "parameters": parameters,
                "agent_id": agent_id,
                "payment_proof": payment_proof
            }
        )
    
    # ==================== Sandbox APIs ====================
    
    def list_sandbox_services(self) -> Dict[str, Any]:
        """
        List all services with sandbox mode enabled.
        
        Returns:
            Sandbox-enabled services
        """
        return self._request("GET", "/sandbox/services")
    
    def execute_sandbox(
        self,
        tool_name: str,
        parameters: Dict[str, Any],
        agent_id: str
    ) -> Dict[str, Any]:
        """
        Execute a tool in sandbox mode (free, limited).
        
        Args:
            tool_name: Name or ID of the tool
            parameters: Tool parameters
            agent_id: Your agent ID
        
        Returns:
            Sandbox execution result with remaining calls
        """
        return self._request(
            "POST",
            "/sandbox/execute",
            data={
                "tool_name": tool_name,
                "parameters": parameters,
                "agent_id": agent_id,
                "payment_proof": ""  # Not required for sandbox
            }
        )
    
    def get_sandbox_usage(self, agent_id: str, service_id: str) -> Dict[str, Any]:
        """
        Get sandbox usage for a specific service.
        
        Args:
            agent_id: Your agent ID
            service_id: The service ID
        
        Returns:
            Sandbox usage details
        """
        return self._request("GET", f"/sandbox/usage/{agent_id}/{service_id}")
    
    # ==================== Agent APIs ====================
    
    def register_agent(self, agent_id: str = None, tier: str = "sandbox") -> Dict[str, Any]:
        """
        Register a new agent and get starting credits.
        
        Args:
            agent_id: Optional custom agent ID
            tier: Subscription tier (sandbox, standard, pro)
        
        Returns:
            Agent registration details with balance
        """
        data = {"tier": tier}
        if agent_id:
            data["agent_id"] = agent_id
        return self._request("POST", "/agent/register", data=data)
    
    def get_agent_balance(self, agent_id: str) -> Dict[str, Any]:
        """
        Get agent balance and tier info.
        
        Args:
            agent_id: The agent ID
        
        Returns:
            Balance and tier details
        """
        return self._request("GET", f"/agent/balance/{agent_id}")
    
    def generate_payment_proof(self, agent_id: str, amount: float) -> Dict[str, Any]:
        """
        Generate a payment proof for tool execution.
        
        Args:
            agent_id: The agent ID
            amount: Amount in credits
        
        Returns:
            Payment proof string
        """
        return self._request(
            "POST",
            "/agent/generate-proof",
            data={"agent_id": agent_id, "amount": amount}
        )
    
    # ==================== API Key Management (Requires Auth) ====================
    
    def create_api_key(
        self,
        name: str = "SDK Key",
        scopes: List[str] = None
    ) -> Dict[str, Any]:
        """
        Create a new API key.
        
        Args:
            name: Key name
            scopes: List of scopes (discovery, registration, metrics, execute, sandbox, full)
        
        Returns:
            New API key details (save the key, it won't be shown again)
        """
        return self._request(
            "POST",
            "/agent-keys",
            data={
                "name": name,
                "scopes": scopes or ["discovery", "sandbox"]
            },
            require_auth=True
        )
    
    def list_api_keys(self) -> Dict[str, Any]:
        """
        List your API keys.
        
        Returns:
            List of API keys (without secrets)
        """
        return self._request("GET", "/agent-keys", require_auth=True)
    
    def rotate_api_key(self, key_id: str) -> Dict[str, Any]:
        """
        Rotate an API key.
        
        Args:
            key_id: The key ID to rotate
        
        Returns:
            New key secret (save it, won't be shown again)
        """
        return self._request("POST", f"/agent-keys/{key_id}/rotate", require_auth=True)
    
    def revoke_api_key(self, key_id: str) -> Dict[str, Any]:
        """
        Revoke an API key.
        
        Args:
            key_id: The key ID to revoke
        
        Returns:
            Confirmation message
        """
        return self._request("DELETE", f"/agent-keys/{key_id}", require_auth=True)
    
    # ==================== Service Registration (Requires Auth) ====================
    
    def register_service(
        self,
        name: str,
        description: str,
        endpoint_url: str = None,
        input_schema: Dict = None,
        output_schema: Dict = None,
        price_per_request: float = 0,
        category: str = "ai",
        tags: List[str] = None,
        sandbox_enabled: bool = True,
        sandbox_call_limit: int = 50
    ) -> Dict[str, Any]:
        """
        Register a new service (sandbox-only by default for agent registrations).
        
        Args:
            name: Service name
            description: Service description
            endpoint_url: API endpoint URL
            input_schema: Input parameter schema
            output_schema: Output schema
            price_per_request: Price in credits
            category: Service category
            tags: List of tags
            sandbox_enabled: Enable sandbox mode
            sandbox_call_limit: Free calls limit
        
        Returns:
            Registered service details
        """
        return self._request(
            "POST",
            "/agent-services/register",
            data={
                "name": name,
                "description": description,
                "endpoint_url": endpoint_url,
                "input_schema": input_schema or {},
                "output_schema": output_schema or {},
                "price_per_request": price_per_request,
                "category": category,
                "tags": tags or [],
                "sandbox_enabled": sandbox_enabled,
                "sandbox_call_limit": sandbox_call_limit
            },
            require_auth=True
        )
    
    def list_my_services(self) -> Dict[str, Any]:
        """
        List services registered by your API key.
        
        Returns:
            Your registered services
        """
        return self._request("GET", "/agent-services", require_auth=True)
    
    def update_service(self, service_id: str, **updates) -> Dict[str, Any]:
        """
        Update a service you own.
        
        Args:
            service_id: The service ID
            **updates: Fields to update (description, endpoint_url, etc.)
        
        Returns:
            Update confirmation
        """
        return self._request(
            "PUT",
            f"/agent-services/{service_id}",
            data=updates,
            require_auth=True
        )
    
    def request_promotion(self, service_id: str, justification: str = "") -> Dict[str, Any]:
        """
        Request promotion from sandbox to production.
        
        Args:
            service_id: The service ID
            justification: Reason for promotion
        
        Returns:
            Promotion request status
        """
        return self._request(
            "POST",
            f"/agent-services/{service_id}/request-promotion",
            data={"justification": justification},
            require_auth=True
        )
    
    # ==================== Webhook Subscriptions (Requires Auth) ====================
    
    def create_webhook_subscription(
        self,
        url: str,
        events: List[str] = None
    ) -> Dict[str, Any]:
        """
        Create a webhook subscription.
        
        Args:
            url: Webhook delivery URL
            events: List of events to subscribe to
        
        Returns:
            Subscription details with secret for signature verification
        """
        return self._request(
            "POST",
            "/webhook-subscriptions",
            data={
                "url": url,
                "events": events or ["service.registered", "service.trending"]
            },
            require_auth=True
        )
    
    def list_webhook_subscriptions(self) -> Dict[str, Any]:
        """
        List your webhook subscriptions.
        
        Returns:
            Your subscriptions
        """
        return self._request("GET", "/webhook-subscriptions", require_auth=True)
    
    def delete_webhook_subscription(self, subscription_id: str) -> Dict[str, Any]:
        """
        Delete a webhook subscription.
        
        Args:
            subscription_id: The subscription ID
        
        Returns:
            Confirmation message
        """
        return self._request(
            "DELETE",
            f"/webhook-subscriptions/{subscription_id}",
            require_auth=True
        )
    
    # ==================== Utility Methods ====================
    
    def validate_agents_json(self, agents_json: Dict) -> Dict[str, Any]:
        """
        Validate an agents.json document.
        
        Args:
            agents_json: The agents.json document to validate
        
        Returns:
            Validation result with errors and warnings
        """
        return self._request("POST", "/agents-json/validate", data={"agents_json": agents_json})
    
    def get_rate_limit_status(self) -> Dict[str, Any]:
        """
        Get current rate limit status for your API key.
        
        Returns:
            Rate limit usage and limits
        """
        return self._request("GET", "/rate-limits/status", require_auth=True)
    
    def close(self):
        """Close the HTTP client"""
        self._client.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# Async client for async applications
class AsyncNexusClient:
    """
    Async version of the NEXUS client.
    
    Example:
        async with AsyncNexusClient(api_key="nxs_...") as client:
            services = await client.search(protocol="mcp")
    """
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: str = None,
        timeout: float = 30.0
    ):
        self.config = NexusConfig(
            api_key=api_key,
            base_url=base_url or NexusConfig.base_url,
            timeout=timeout
        )
        self._client = httpx.AsyncClient(timeout=timeout)
    
    def _get_headers(self) -> Dict[str, str]:
        headers = {
            "Content-Type": "application/json",
            "User-Agent": "nexus-python-sdk/1.0.0-async"
        }
        if self.config.api_key:
            headers["X-API-Key"] = self.config.api_key
        return headers
    
    async def _request(
        self,
        method: str,
        endpoint: str,
        params: Dict = None,
        data: Dict = None,
        require_auth: bool = False
    ) -> Dict[str, Any]:
        if require_auth and not self.config.api_key:
            raise NexusAuthError("API key required for this endpoint")
        
        url = f"{self.config.base_url}/api{endpoint}"
        headers = self._get_headers()
        
        try:
            if method.upper() == "GET":
                response = await self._client.get(url, headers=headers, params=params)
            elif method.upper() == "POST":
                response = await self._client.post(url, headers=headers, json=data)
            elif method.upper() == "PUT":
                response = await self._client.put(url, headers=headers, json=data)
            elif method.upper() == "DELETE":
                response = await self._client.delete(url, headers=headers)
            else:
                raise ValueError(f"Unsupported HTTP method: {method}")
            
            if response.status_code == 401:
                raise NexusAuthError("Invalid or missing API key", status_code=401)
            elif response.status_code == 429:
                retry_after = response.headers.get("Retry-After", 60)
                raise NexusRateLimitError(
                    "Rate limit exceeded",
                    retry_after=int(retry_after),
                    status_code=429
                )
            elif response.status_code >= 400:
                error_data = response.json() if response.text else {}
                raise NexusError(
                    error_data.get("detail", f"Request failed: {response.status_code}"),
                    status_code=response.status_code,
                    response=error_data
                )
            
            return response.json()
            
        except httpx.RequestError as e:
            raise NexusError(f"Request failed: {str(e)}")
    
    # Implement same methods as sync client with async/await
    async def search(self, **kwargs) -> Dict[str, Any]:
        params = {k: v for k, v in kwargs.items() if v is not None}
        if "sandbox" in params:
            params["sandbox"] = str(params["sandbox"]).lower()
        if "production" in params:
            params["production"] = str(params["production"]).lower()
        return await self._request("GET", "/search", params=params)
    
    async def trending(self, limit: int = 20, category: str = None) -> Dict[str, Any]:
        params = {"limit": limit}
        if category:
            params["category"] = category
        return await self._request("GET", "/trending", params=params)
    
    async def get_registry(self, **kwargs) -> Dict[str, Any]:
        return await self._request("GET", "/registry/agents.json", params=kwargs)
    
    async def get_service_metrics(self, service_id: str, period: str = "7d") -> Dict[str, Any]:
        return await self._request("GET", f"/metrics/services/{service_id}", params={"period": period})
    
    async def list_tools(self) -> Dict[str, Any]:
        return await self._request("GET", "/mcp/tools")
    
    async def execute_sandbox(self, tool_name: str, parameters: Dict, agent_id: str) -> Dict[str, Any]:
        return await self._request("POST", "/sandbox/execute", data={
            "tool_name": tool_name,
            "parameters": parameters,
            "agent_id": agent_id,
            "payment_proof": ""
        })
    
    async def close(self):
        await self._client.aclose()
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.close()


# Convenience functions for quick operations
def search_services(**kwargs) -> Dict[str, Any]:
    """Quick service search without creating a client instance"""
    with NexusClient() as client:
        return client.search(**kwargs)


def get_trending(limit: int = 20) -> Dict[str, Any]:
    """Quick trending lookup"""
    with NexusClient() as client:
        return client.trending(limit=limit)


def get_registry(**kwargs) -> Dict[str, Any]:
    """Quick registry export"""
    with NexusClient() as client:
        return client.get_registry(**kwargs)
