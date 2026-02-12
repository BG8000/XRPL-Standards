"""
NEXUS AI Agent Marketplace - AutoGPT Plugin

This plugin enables AutoGPT to discover and use tools from the NEXUS marketplace.
Services are automatically exposed as AutoGPT commands.

Installation:
    1. Copy this file to your AutoGPT plugins directory
    2. Configure your NEXUS API key in .env: NEXUS_API_KEY=your_key
    3. Enable the plugin in .env: NEXUS_PLUGIN=true

Usage:
    AutoGPT will automatically have access to all NEXUS marketplace tools.
    The plugin periodically syncs available tools from the marketplace.
"""

import os
import json
import asyncio
import logging
from typing import Any, Dict, List, Optional, Type, TypeVar
from dataclasses import dataclass

try:
    import httpx
except ImportError:
    httpx = None

logger = logging.getLogger(__name__)

T = TypeVar("T")


@dataclass
class NexusCommand:
    """Represents a NEXUS service as an AutoGPT command"""
    name: str
    description: str
    service_id: str
    input_schema: Dict
    price_per_request: float
    sandbox_enabled: bool
    sandbox_limit: int


class NexusAutoGPTPlugin:
    """
    AutoGPT Plugin for NEXUS AI Agent Marketplace
    
    Features:
    - Auto-discovery of marketplace tools
    - Dynamic command registration
    - Sandbox mode for free testing
    - Balance management
    - Usage tracking
    """
    
    def __init__(self):
        self.api_key = os.environ.get("NEXUS_API_KEY")
        self.base_url = os.environ.get("NEXUS_BASE_URL", "https://nexus-marketplace.example.com")
        self.agent_id = os.environ.get("NEXUS_AGENT_ID", f"autogpt_{os.getpid()}")
        self.use_sandbox = os.environ.get("NEXUS_USE_SANDBOX", "true").lower() == "true"
        self.auto_sync = os.environ.get("NEXUS_AUTO_SYNC", "true").lower() == "true"
        self.sync_interval = int(os.environ.get("NEXUS_SYNC_INTERVAL", "3600"))  # 1 hour
        
        self._commands: Dict[str, NexusCommand] = {}
        self._client = None
        self._initialized = False
    
    @property
    def client(self):
        """Lazy initialize HTTP client"""
        if self._client is None and httpx:
            self._client = httpx.Client(
                base_url=self.base_url,
                timeout=30.0,
                headers={
                    "X-API-Key": self.api_key or "",
                    "X-Agent-ID": self.agent_id,
                    "User-Agent": "nexus-autogpt-plugin/1.0.0"
                }
            )
        return self._client
    
    def _can_handle_post_prompt(self) -> bool:
        """Check if plugin can handle post prompt"""
        return True
    
    def _can_handle_pre_command(self) -> bool:
        """Check if plugin can handle pre command"""
        return True
    
    def _can_handle_post_command(self) -> bool:
        """Check if plugin can handle post command"""
        return True
    
    def initialize(self) -> bool:
        """
        Initialize the plugin by syncing available tools.
        
        Returns:
            True if initialization successful
        """
        if self._initialized:
            return True
        
        if not httpx:
            logger.error("httpx not installed. Run: pip install httpx")
            return False
        
        try:
            self.sync_tools()
            self._initialized = True
            logger.info(f"NEXUS Plugin initialized with {len(self._commands)} tools")
            return True
        except Exception as e:
            logger.error(f"Failed to initialize NEXUS plugin: {e}")
            return False
    
    def sync_tools(self) -> int:
        """
        Sync available tools from the NEXUS marketplace.
        
        Returns:
            Number of tools synced
        """
        try:
            # Search for production-ready tools
            response = self.client.get(
                "/api/search",
                params={
                    "production": "true",
                    "limit": 200
                }
            )
            response.raise_for_status()
            data = response.json()
            
            # Clear existing commands
            self._commands.clear()
            
            # Register each service as a command
            for service in data.get("services", []):
                cmd = NexusCommand(
                    name=self._sanitize_command_name(service["name"]),
                    description=service.get("description", "")[:200],
                    service_id=service["service_id"],
                    input_schema=service.get("inputSchema", {}),
                    price_per_request=service.get("price_per_request", 0),
                    sandbox_enabled=service.get("sandbox", {}).get("enabled", False),
                    sandbox_limit=service.get("sandbox", {}).get("call_limit", 0)
                )
                self._commands[cmd.name] = cmd
            
            logger.info(f"Synced {len(self._commands)} tools from NEXUS marketplace")
            return len(self._commands)
            
        except Exception as e:
            logger.error(f"Failed to sync NEXUS tools: {e}")
            return 0
    
    def _sanitize_command_name(self, name: str) -> str:
        """Convert service name to valid command name"""
        # Replace spaces and special chars with underscores
        sanitized = name.lower().replace(" ", "_").replace("-", "_")
        # Remove any invalid characters
        sanitized = "".join(c if c.isalnum() or c == "_" else "" for c in sanitized)
        # Add prefix to avoid conflicts
        return f"nexus_{sanitized}"
    
    def get_commands(self) -> List[Dict[str, Any]]:
        """
        Get list of available commands for AutoGPT.
        
        Returns:
            List of command definitions
        """
        if not self._initialized:
            self.initialize()
        
        commands = []
        for name, cmd in self._commands.items():
            # Build argument definitions from input schema
            args = []
            properties = cmd.input_schema.get("properties", {})
            required = cmd.input_schema.get("required", [])
            
            for prop_name, prop_def in properties.items():
                args.append({
                    "name": prop_name,
                    "description": prop_def.get("description", ""),
                    "type": prop_def.get("type", "string"),
                    "required": prop_name in required
                })
            
            commands.append({
                "name": name,
                "description": f"{cmd.description} (${cmd.price_per_request} credits/call)"
                              + (" [SANDBOX AVAILABLE]" if cmd.sandbox_enabled else ""),
                "args": args,
                "plugin": "nexus"
            })
        
        return commands
    
    def execute_command(
        self,
        command_name: str,
        arguments: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute a NEXUS marketplace tool.
        
        Args:
            command_name: Name of the command to execute
            arguments: Command arguments
            
        Returns:
            Execution result
        """
        if command_name not in self._commands:
            return {"error": f"Unknown NEXUS command: {command_name}"}
        
        cmd = self._commands[command_name]
        
        # Decide execution mode
        use_sandbox = self.use_sandbox and cmd.sandbox_enabled
        
        try:
            if use_sandbox:
                # Execute in sandbox mode (free)
                response = self.client.post(
                    "/api/sandbox/execute",
                    json={
                        "agent_id": self.agent_id,
                        "service_id": cmd.service_id,
                        "input": arguments
                    }
                )
            else:
                # Execute with payment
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
            
            return {
                "success": True,
                "result": result.get("result", result),
                "mode": "sandbox" if use_sandbox else "paid",
                "service_id": cmd.service_id
            }
            
        except httpx.HTTPStatusError as e:
            return {
                "success": False,
                "error": f"API error: {e.response.status_code}",
                "details": e.response.text
            }
        except Exception as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def get_balance(self) -> Dict[str, Any]:
        """
        Get current agent balance.
        
        Returns:
            Balance information
        """
        try:
            response = self.client.get(f"/api/agent/balance/{self.agent_id}")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    def check_sandbox_usage(self, service_id: str) -> Dict[str, Any]:
        """
        Check remaining sandbox calls for a service.
        
        Args:
            service_id: Service ID to check
            
        Returns:
            Sandbox usage info
        """
        try:
            response = self.client.get(f"/api/sandbox/usage/{service_id}/{self.agent_id}")
            response.raise_for_status()
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    def post_prompt(self, prompt: str) -> Optional[str]:
        """
        Hook for post-prompt processing.
        Can inject NEXUS tool context into the prompt.
        """
        if not self._initialized:
            self.initialize()
        
        # Add marketplace context if relevant
        tool_count = len(self._commands)
        sandbox_count = sum(1 for c in self._commands.values() if c.sandbox_enabled)
        
        return (
            f"\n[NEXUS Marketplace: {tool_count} tools available, "
            f"{sandbox_count} with free sandbox access]"
        )
    
    def pre_command(
        self,
        command_name: str,
        arguments: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """
        Hook before command execution.
        Can modify arguments or block execution.
        """
        if not command_name.startswith("nexus_"):
            return None
        
        # Log the command for debugging
        logger.info(f"Executing NEXUS command: {command_name} with args: {arguments}")
        return None
    
    def post_command(
        self,
        command_name: str,
        response: Any
    ) -> Optional[str]:
        """
        Hook after command execution.
        Can transform or log results.
        """
        if not command_name.startswith("nexus_"):
            return None
        
        # Log usage for analytics
        logger.info(f"NEXUS command {command_name} completed: {type(response)}")
        return None


# Plugin instance for AutoGPT discovery
plugin = NexusAutoGPTPlugin()


def get_ai_plugin_manifest() -> Dict[str, Any]:
    """
    Get the plugin manifest for AutoGPT.
    
    Returns:
        Plugin manifest dictionary
    """
    return {
        "schema_version": "v1",
        "name_for_human": "NEXUS Marketplace",
        "name_for_model": "nexus",
        "description_for_human": "Access thousands of AI tools from the NEXUS marketplace",
        "description_for_model": (
            "NEXUS AI Agent Marketplace plugin. "
            "Provides access to AI tools, data services, and APIs. "
            "Use nexus_* commands to call marketplace services. "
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
        }
    }


# Export for plugin discovery
__all__ = [
    "NexusAutoGPTPlugin",
    "NexusCommand",
    "plugin",
    "get_ai_plugin_manifest"
]
