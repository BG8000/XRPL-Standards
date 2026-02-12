"""
NEXUS AI Agent Marketplace - CrewAI Integration

This module provides CrewAI-compatible tools for the NEXUS marketplace.
Tools can be easily added to CrewAI agents and tasks.

Installation:
    pip install nexus-aimarket-sdk crewai

Usage:
    from crewai import Agent, Task, Crew
    from nexus_sdk.plugins.crewai_tools import NexusToolkit
    
    # Create toolkit with your API key
    toolkit = NexusToolkit(api_key="your_key")
    
    # Get tools for a category
    ai_tools = toolkit.get_tools(category="ai")
    
    # Create agent with NEXUS tools
    agent = Agent(
        role="Research Assistant",
        goal="Research topics using AI tools",
        tools=ai_tools
    )
"""

import os
import json
import logging
from typing import Any, Callable, Dict, List, Optional, Type

try:
    import httpx
except ImportError:
    httpx = None

try:
    from crewai.tools import BaseTool
    from pydantic import BaseModel, Field
except ImportError:
    BaseTool = None
    BaseModel = None
    Field = None

logger = logging.getLogger(__name__)


class NexusToolError(Exception):
    """Error in NEXUS tool execution"""
    pass


class NexusBaseTool:
    """
    Base class for NEXUS marketplace tools in CrewAI.
    
    This dynamically creates tools from marketplace services.
    """
    
    def __init__(
        self,
        service_id: str,
        name: str,
        description: str,
        input_schema: Dict,
        api_key: str = None,
        base_url: str = None,
        use_sandbox: bool = True
    ):
        self.service_id = service_id
        self.name = name
        self.description = description
        self.input_schema = input_schema
        self.api_key = api_key
        self.base_url = base_url or "https://nexus.example.com"
        self.use_sandbox = use_sandbox
        self._client = None
    
    @property
    def client(self):
        """Lazy initialize HTTP client"""
        if self._client is None and httpx:
            self._client = httpx.Client(
                base_url=self.base_url,
                timeout=30.0,
                headers={
                    "X-API-Key": self.api_key or "",
                    "Content-Type": "application/json"
                }
            )
        return self._client
    
    def run(self, **kwargs) -> str:
        """
        Execute the tool with given arguments.
        
        Returns:
            JSON string of the result
        """
        try:
            if self.use_sandbox:
                response = self.client.post(
                    "/api/sandbox/execute",
                    json={
                        "agent_id": f"crewai_{os.getpid()}",
                        "service_id": self.service_id,
                        "input": kwargs
                    }
                )
            else:
                response = self.client.post(
                    f"/api/aitp/call/{self.service_id}",
                    json={
                        "agent_id": f"crewai_{os.getpid()}",
                        "input": kwargs,
                        "payment_method": "credits"
                    }
                )
            
            response.raise_for_status()
            result = response.json()
            return json.dumps(result.get("result", result), indent=2)
            
        except httpx.HTTPStatusError as e:
            raise NexusToolError(f"API error: {e.response.status_code} - {e.response.text}")
        except Exception as e:
            raise NexusToolError(f"Tool execution failed: {e}")


def create_crewai_tool(
    service_id: str,
    name: str,
    description: str,
    input_schema: Dict,
    api_key: str = None,
    base_url: str = None,
    use_sandbox: bool = True
) -> Any:
    """
    Create a CrewAI-compatible tool from a NEXUS service.
    
    Args:
        service_id: NEXUS service ID
        name: Tool name
        description: Tool description
        input_schema: JSON schema for inputs
        api_key: NEXUS API key
        base_url: NEXUS API base URL
        use_sandbox: Use sandbox mode if available
        
    Returns:
        CrewAI-compatible tool instance
    """
    if not BaseTool or not BaseModel:
        # Fall back to basic tool if CrewAI not installed
        return NexusBaseTool(
            service_id=service_id,
            name=name,
            description=description,
            input_schema=input_schema,
            api_key=api_key,
            base_url=base_url,
            use_sandbox=use_sandbox
        )
    
    # Dynamically create input model from schema
    input_fields = {}
    properties = input_schema.get("properties", {})
    required = set(input_schema.get("required", []))
    
    for field_name, field_def in properties.items():
        field_type = str  # Default to string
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
    
    # Create dynamic Pydantic model
    InputModel = type(f"{name}Input", (BaseModel,), {
        "__annotations__": {k: v[0] for k, v in input_fields.items()},
        **{k: v[1] for k, v in input_fields.items()}
    })
    
    # Create the tool class
    class NexusDynamicTool(BaseTool):
        name: str = name
        description: str = description
        args_schema: Type[BaseModel] = InputModel
        
        _service_id: str = service_id
        _api_key: str = api_key
        _base_url: str = base_url or "https://nexus.example.com"
        _use_sandbox: bool = use_sandbox
        
        def _run(self, **kwargs) -> str:
            """Execute the NEXUS service"""
            try:
                client = httpx.Client(
                    base_url=self._base_url,
                    timeout=30.0,
                    headers={
                        "X-API-Key": self._api_key or "",
                        "Content-Type": "application/json"
                    }
                )
                
                if self._use_sandbox:
                    response = client.post(
                        "/api/sandbox/execute",
                        json={
                            "agent_id": f"crewai_{os.getpid()}",
                            "service_id": self._service_id,
                            "input": kwargs
                        }
                    )
                else:
                    response = client.post(
                        f"/api/aitp/call/{self._service_id}",
                        json={
                            "agent_id": f"crewai_{os.getpid()}",
                            "input": kwargs,
                            "payment_method": "credits"
                        }
                    )
                
                response.raise_for_status()
                result = response.json()
                return json.dumps(result.get("result", result), indent=2)
                
            except Exception as e:
                return f"Error: {str(e)}"
    
    return NexusDynamicTool()


class NexusToolkit:
    """
    CrewAI Toolkit for NEXUS AI Agent Marketplace
    
    Provides easy access to marketplace tools for CrewAI agents.
    
    Example:
        from crewai import Agent, Crew, Task
        from nexus_sdk.plugins.crewai_tools import NexusToolkit
        
        # Initialize toolkit
        toolkit = NexusToolkit(api_key="your_key")
        
        # Get AI category tools
        tools = toolkit.get_tools(category="ai", limit=10)
        
        # Create agent with tools
        researcher = Agent(
            role="AI Researcher",
            goal="Use AI tools to analyze data",
            tools=tools
        )
        
        # Create task
        task = Task(
            description="Analyze the sentiment of customer reviews",
            agent=researcher
        )
        
        # Run crew
        crew = Crew(agents=[researcher], tasks=[task])
        result = crew.kickoff()
    """
    
    def __init__(
        self,
        api_key: str = None,
        base_url: str = None,
        use_sandbox: bool = True,
        auto_refresh: bool = True
    ):
        """
        Initialize the NEXUS toolkit.
        
        Args:
            api_key: NEXUS API key (or set NEXUS_API_KEY env var)
            base_url: NEXUS API base URL
            use_sandbox: Prefer sandbox mode when available
            auto_refresh: Automatically refresh tool cache
        """
        self.api_key = api_key or os.environ.get("NEXUS_API_KEY")
        self.base_url = base_url or os.environ.get(
            "NEXUS_BASE_URL", 
            "https://nexus.example.com"
        )
        self.use_sandbox = use_sandbox
        self.auto_refresh = auto_refresh
        
        self._tools_cache: Dict[str, Any] = {}
        self._services_cache: List[Dict] = []
        self._last_refresh = None
        
        if httpx:
            self._client = httpx.Client(
                base_url=self.base_url,
                timeout=30.0,
                headers={
                    "X-API-Key": self.api_key or "",
                    "Content-Type": "application/json"
                }
            )
        else:
            self._client = None
    
    def refresh_services(self, force: bool = False) -> int:
        """
        Refresh the local cache of available services.
        
        Args:
            force: Force refresh even if cache is fresh
            
        Returns:
            Number of services cached
        """
        if not self._client:
            logger.error("httpx not installed")
            return 0
        
        try:
            response = self._client.get(
                "/api/search",
                params={
                    "limit": 500,
                    "production": "true"
                }
            )
            response.raise_for_status()
            data = response.json()
            
            self._services_cache = data.get("services", [])
            self._tools_cache.clear()
            
            import datetime
            self._last_refresh = datetime.datetime.now()
            
            logger.info(f"Refreshed {len(self._services_cache)} services from NEXUS")
            return len(self._services_cache)
            
        except Exception as e:
            logger.error(f"Failed to refresh services: {e}")
            return 0
    
    def get_tools(
        self,
        category: str = None,
        protocol: str = None,
        sandbox_only: bool = False,
        limit: int = 50,
        service_ids: List[str] = None
    ) -> List[Any]:
        """
        Get CrewAI-compatible tools from the marketplace.
        
        Args:
            category: Filter by category (ai, data, utility, etc.)
            protocol: Filter by protocol (mcp, acp, a2a, anp, aitp)
            sandbox_only: Only include sandbox-enabled services
            limit: Maximum number of tools
            service_ids: Specific service IDs to include
            
        Returns:
            List of CrewAI tool instances
        """
        # Refresh cache if needed
        if not self._services_cache and self.auto_refresh:
            self.refresh_services()
        
        tools = []
        count = 0
        
        for service in self._services_cache:
            if count >= limit:
                break
            
            # Apply filters
            if service_ids and service["service_id"] not in service_ids:
                continue
            if category and service.get("category") != category:
                continue
            if protocol:
                protocols = service.get("protocols", {})
                if not protocols.get(protocol):
                    continue
            if sandbox_only and not service.get("sandbox", {}).get("enabled"):
                continue
            
            # Check cache
            service_id = service["service_id"]
            if service_id in self._tools_cache:
                tools.append(self._tools_cache[service_id])
                count += 1
                continue
            
            # Create tool
            use_sandbox = self.use_sandbox and service.get("sandbox", {}).get("enabled", False)
            
            tool = create_crewai_tool(
                service_id=service_id,
                name=self._sanitize_name(service["name"]),
                description=service.get("description", "")[:500],
                input_schema=service.get("inputSchema", {}),
                api_key=self.api_key,
                base_url=self.base_url,
                use_sandbox=use_sandbox
            )
            
            self._tools_cache[service_id] = tool
            tools.append(tool)
            count += 1
        
        return tools
    
    def get_tool(self, service_id: str) -> Any:
        """
        Get a specific tool by service ID.
        
        Args:
            service_id: NEXUS service ID
            
        Returns:
            CrewAI tool instance
        """
        # Check cache
        if service_id in self._tools_cache:
            return self._tools_cache[service_id]
        
        # Fetch service details
        if not self._client:
            raise NexusToolError("httpx not installed")
        
        try:
            response = self._client.get(f"/api/services/{service_id}")
            response.raise_for_status()
            service = response.json()
            
            use_sandbox = self.use_sandbox and service.get("sandbox_enabled", False)
            
            tool = create_crewai_tool(
                service_id=service_id,
                name=self._sanitize_name(service["name"]),
                description=service.get("description", "")[:500],
                input_schema=service.get("inputSchema", {}),
                api_key=self.api_key,
                base_url=self.base_url,
                use_sandbox=use_sandbox
            )
            
            self._tools_cache[service_id] = tool
            return tool
            
        except httpx.HTTPStatusError as e:
            raise NexusToolError(f"Service not found: {service_id}")
        except Exception as e:
            raise NexusToolError(f"Failed to get service: {e}")
    
    def get_trending_tools(self, limit: int = 10) -> List[Any]:
        """
        Get tools for trending services.
        
        Args:
            limit: Number of trending services to get
            
        Returns:
            List of CrewAI tools for trending services
        """
        if not self._client:
            return []
        
        try:
            response = self._client.get(
                "/api/trending",
                params={"limit": limit}
            )
            response.raise_for_status()
            data = response.json()
            
            service_ids = [s["service_id"] for s in data.get("trending", [])]
            return self.get_tools(service_ids=service_ids)
            
        except Exception as e:
            logger.error(f"Failed to get trending tools: {e}")
            return []
    
    def _sanitize_name(self, name: str) -> str:
        """Convert service name to valid tool name"""
        sanitized = name.lower().replace(" ", "_").replace("-", "_")
        sanitized = "".join(c if c.isalnum() or c == "_" else "" for c in sanitized)
        return f"nexus_{sanitized}"
    
    def list_categories(self) -> List[str]:
        """Get available service categories"""
        if not self._services_cache:
            self.refresh_services()
        
        categories = set()
        for service in self._services_cache:
            if cat := service.get("category"):
                categories.add(cat)
        
        return sorted(categories)
    
    def get_balance(self) -> Dict[str, Any]:
        """Get current account balance"""
        if not self._client:
            return {"error": "Client not initialized"}
        
        try:
            response = self._client.get(f"/api/agent/balance/crewai_{os.getpid()}")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"error": str(e)}


# Convenience function for quick setup
def get_nexus_tools(
    category: str = None,
    limit: int = 20,
    api_key: str = None
) -> List[Any]:
    """
    Quick function to get NEXUS tools for CrewAI.
    
    Args:
        category: Filter by category
        limit: Maximum tools to return
        api_key: NEXUS API key
        
    Returns:
        List of CrewAI-compatible tools
    """
    toolkit = NexusToolkit(api_key=api_key)
    return toolkit.get_tools(category=category, limit=limit)


# Export for module discovery
__all__ = [
    "NexusToolkit",
    "NexusBaseTool",
    "NexusToolError",
    "create_crewai_tool",
    "get_nexus_tools"
]
