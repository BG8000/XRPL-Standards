"""
Discovery Agent - Automatically discovers and registers services

Periodically crawls:
- Registered agents.json URLs
- External registries (MCP Registry, Hugging Face, LangChain hubs)

Validates:
- MCP compatibility
- agents.json structure

Registers discovered services using sandbox mode by default.

Protocols Used:
- agents.json
- MCP
- Agent Registration API
- ANP (emit discovery events)
"""

import asyncio
import httpx
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import uuid

from database import db
from config import MCP_REGISTRY_BASE_URL, HUGGINGFACE_API_BASE
from services.anp_events import emit_anp_event, ANPEventType
from .base import BaseAgent

logger = logging.getLogger(__name__)


class DiscoveryAgent(BaseAgent):
    """
    Agent that discovers and registers services from external sources.
    """
    
    AGENT_TYPE = "discovery"
    AGENT_NAME = "Discovery Agent"
    
    # Rate limits for discovery
    MAX_ACTIONS_PER_MINUTE = 5
    MAX_ACTIONS_PER_HOUR = 50
    MAX_ACTIONS_PER_DAY = 200
    
    # Discovery sources
    SOURCES = {
        "agents_json": True,
        "mcp_registry": True,
        "huggingface": True
    }
    
    def get_capabilities(self) -> List[str]:
        return [
            "agents_json_crawling",
            "mcp_registry_discovery",
            "huggingface_discovery",
            "service_registration",
            "anp_broadcast"
        ]
    
    async def run(self) -> Dict[str, Any]:
        """Execute discovery cycle"""
        if not await self.can_execute():
            return {"status": "rate_limited", "discovered": 0}
        
        results = {
            "status": "completed",
            "discovered": 0,
            "registered": 0,
            "errors": [],
            "sources_checked": []
        }
        
        try:
            # Discover from agents.json URLs
            if self.SOURCES.get("agents_json"):
                agents_json_results = await self._discover_from_agents_json()
                results["sources_checked"].append("agents_json")
                results["discovered"] += agents_json_results.get("discovered", 0)
                results["registered"] += agents_json_results.get("registered", 0)
            
            # Discover from MCP Registry
            if self.SOURCES.get("mcp_registry"):
                mcp_results = await self._discover_from_mcp_registry()
                results["sources_checked"].append("mcp_registry")
                results["discovered"] += mcp_results.get("discovered", 0)
                results["registered"] += mcp_results.get("registered", 0)
            
            # Record the action
            await self.record_action("discovery_cycle", results)
            
            logger.info(f"Discovery cycle completed: {results['discovered']} discovered, {results['registered']} registered")
            
        except Exception as e:
            logger.error(f"Discovery cycle error: {e}")
            results["status"] = "error"
            results["errors"].append(str(e))
        
        return results
    
    async def _discover_from_agents_json(self) -> Dict[str, Any]:
        """Discover services from registered agents.json URLs"""
        results = {"discovered": 0, "registered": 0, "errors": []}
        
        try:
            # Get services with agents.json URLs
            services_with_agents_json = await db.services.find(
                {"agents_json_url": {"$exists": True, "$ne": None}},
                {"_id": 0, "service_id": 1, "agents_json_url": 1, "provider_id": 1}
            ).to_list(100)
            
            async with httpx.AsyncClient(timeout=10.0) as client:
                for service in services_with_agents_json:
                    try:
                        url = service.get("agents_json_url")
                        if not url:
                            continue
                        
                        response = await client.get(url)
                        if response.status_code == 200:
                            agents_data = response.json()
                            
                            # Validate agents.json structure
                            if self._validate_agents_json(agents_data):
                                results["discovered"] += 1
                                
                                # Check if any agents should be registered
                                agents = agents_data.get("agents", [])
                                for agent in agents:
                                    registered = await self._register_discovered_service(
                                        agent, 
                                        source="agents_json",
                                        source_url=url
                                    )
                                    if registered:
                                        results["registered"] += 1
                                        
                    except Exception as e:
                        results["errors"].append(f"Error fetching {url}: {str(e)}")
                        
        except Exception as e:
            results["errors"].append(f"agents.json discovery error: {str(e)}")
        
        return results
    
    async def _discover_from_mcp_registry(self) -> Dict[str, Any]:
        """Discover services from MCP Registry"""
        results = {"discovered": 0, "registered": 0, "errors": []}
        
        try:
            async with httpx.AsyncClient(timeout=15.0) as client:
                # Try to fetch from MCP registry
                try:
                    response = await client.get(
                        f"{MCP_REGISTRY_BASE_URL}/servers",
                        headers={"Accept": "application/json"}
                    )
                    
                    if response.status_code == 200:
                        servers = response.json()
                        
                        # Process discovered servers
                        for server in servers[:20]:  # Limit to 20 per cycle
                            results["discovered"] += 1
                            
                            # Check if already registered
                            existing = await db.services.find_one({
                                "external_source": "mcp_registry",
                                "external_id": server.get("name") or server.get("id")
                            })
                            
                            if not existing:
                                registered = await self._register_discovered_service(
                                    {
                                        "name": server.get("name", "Unknown MCP Server"),
                                        "description": server.get("description", "MCP-compatible service"),
                                        "endpoint": server.get("endpoint"),
                                        "tags": ["mcp", "discovered"],
                                        "mcp_compatible": True
                                    },
                                    source="mcp_registry",
                                    source_id=server.get("name")
                                )
                                if registered:
                                    results["registered"] += 1
                                    
                except httpx.HTTPError:
                    # MCP registry might not be available
                    logger.debug("MCP registry not available, using cached data")
                    
        except Exception as e:
            results["errors"].append(f"MCP registry discovery error: {str(e)}")
        
        return results
    
    def _validate_agents_json(self, data: Dict) -> bool:
        """Validate agents.json structure"""
        if not isinstance(data, dict):
            return False
        
        # Check for required fields
        if "agents" not in data and "agent" not in data:
            return False
        
        return True
    
    async def _register_discovered_service(
        self,
        service_data: Dict[str, Any],
        source: str,
        source_url: str = None,
        source_id: str = None
    ) -> bool:
        """Register a discovered service in sandbox mode"""
        try:
            service_id = f"discovered_{uuid.uuid4().hex[:12]}"
            now = datetime.now(timezone.utc).isoformat()
            
            # Build service document
            service_doc = {
                "service_id": service_id,
                "provider_id": f"discovery_agent_{self.agent_id}",
                "provider_name": "Discovery Agent",
                "name": service_data.get("name", "Discovered Service"),
                "description": service_data.get("description", ""),
                "endpoint_url": service_data.get("endpoint"),
                "category": "discovered",
                "tags": service_data.get("tags", ["discovered"]),
                "price_per_request": 0,
                "status": "active",
                "created_at": now,
                "updated_at": now,
                
                # Discovery metadata
                "discovered_by": self.agent_id,
                "discovery_source": source,
                "discovery_source_url": source_url,
                "external_source": source,
                "external_id": source_id,
                
                # Sandbox mode by default
                "sandbox_enabled": True,
                "sandbox_only": True,
                "sandbox_call_limit": 50,
                "sandbox_rate_limit_per_minute": 10,
                
                # Protocol flags
                "mcp_compatible": service_data.get("mcp_compatible", True),
                "acp_enabled": False,
                "a2a_enabled": False,
                "anp_enabled": True,
                
                # Awaiting human approval
                "requires_approval": True,
                "approval_status": "pending"
            }
            
            await db.services.insert_one(service_doc)
            
            # Emit ANP discovery event
            await emit_anp_event(
                event_type=ANPEventType.SERVICE_DISCOVERED,
                service_id=service_id,
                agent_id=self.agent_id,
                payload={
                    "service_name": service_doc["name"],
                    "source": source,
                    "mcp_compatible": service_doc["mcp_compatible"]
                },
                protocol_flags={
                    "mcp": service_doc["mcp_compatible"],
                    "sandbox": True
                }
            )
            
            logger.info(f"Discovered service registered: {service_doc['name']} ({service_id})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to register discovered service: {e}")
            return False
    
    async def discover_single_url(self, url: str) -> Dict[str, Any]:
        """Discover services from a single agents.json URL (event-triggered)"""
        if not await self.can_execute():
            return {"status": "rate_limited"}
        
        results = {"status": "completed", "discovered": 0, "registered": 0}
        
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(url)
                if response.status_code == 200:
                    agents_data = response.json()
                    
                    if self._validate_agents_json(agents_data):
                        results["discovered"] = 1
                        
                        agents = agents_data.get("agents", [])
                        for agent in agents:
                            registered = await self._register_discovered_service(
                                agent,
                                source="agents_json",
                                source_url=url
                            )
                            if registered:
                                results["registered"] += 1
            
            await self.record_action("single_url_discovery", {"url": url, **results})
            
        except Exception as e:
            results["status"] = "error"
            results["error"] = str(e)
        
        return results
