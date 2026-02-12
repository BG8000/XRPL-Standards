"""
NEXUS AI Agent Marketplace - Plugin Integrations v2.0

This package provides enhanced integrations for popular AI agent frameworks:
- AutoGPT (v2.0) - With caching, rate limiting, and usage tracking
- CrewAI (v2.0) - Async-first with metrics and health awareness
- LangChain (via main SDK)
- LlamaIndex (via main SDK)
- OpenAI Function Calling (via main SDK)

Each integration allows agents to discover and use tools from the
NEXUS marketplace with intelligent caching, retry logic, and analytics.
"""

from .autogpt_plugin import (
    NexusAutoGPTPluginV2,
    NexusCommand,
    plugin as autogpt_plugin,
    get_ai_plugin_manifest
)

from .crewai_tools import (
    NexusToolkitV2,
    NexusCrewAITool,
    NexusToolError,
    NexusRateLimitError,
    NexusServiceUnavailableError,
    create_crewai_tool,
    get_nexus_tools,
    get_nexus_tools_async
)

__version__ = "2.0.0"

__all__ = [
    # AutoGPT v2
    "NexusAutoGPTPluginV2",
    "NexusCommand",
    "autogpt_plugin",
    "get_ai_plugin_manifest",
    # CrewAI v2
    "NexusToolkitV2",
    "NexusCrewAITool",
    "NexusToolError",
    "NexusRateLimitError",
    "NexusServiceUnavailableError",
    "create_crewai_tool",
    "get_nexus_tools",
    "get_nexus_tools_async"
]
