"""
NEXUS AI Agent Marketplace - Plugin Integrations

This package provides integrations for popular AI agent frameworks:
- AutoGPT
- CrewAI
- LangChain (via main SDK)
- LlamaIndex (via main SDK)
- OpenAI Function Calling (via main SDK)

Each integration allows agents to discover and use tools from the
NEXUS marketplace with minimal configuration.
"""

from .autogpt_plugin import (
    NexusAutoGPTPlugin,
    NexusCommand,
    plugin as autogpt_plugin,
    get_ai_plugin_manifest
)

from .crewai_tools import (
    NexusToolkit,
    NexusBaseTool,
    NexusToolError,
    create_crewai_tool,
    get_nexus_tools
)

__all__ = [
    # AutoGPT
    "NexusAutoGPTPlugin",
    "NexusCommand",
    "autogpt_plugin",
    "get_ai_plugin_manifest",
    # CrewAI
    "NexusToolkit",
    "NexusBaseTool",
    "NexusToolError",
    "create_crewai_tool",
    "get_nexus_tools"
]
