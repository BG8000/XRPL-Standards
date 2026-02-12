"""
NEXUS AI Agent Marketplace - Plugin Integrations v2.0

This package provides integrations for popular AI agent frameworks:

Framework Plugins:
- AutoGPT (v2.0) - Enhanced with caching, rate limiting, usage tracking
- CrewAI (v2.0) - Async-first with metrics and health awareness
- Semantic Kernel - Microsoft's AI orchestration framework
- AutoGen - Microsoft's multi-agent framework
- LangChain (via main SDK)
- LlamaIndex (via main SDK)
- OpenAI Function Calling (via main SDK)

Each integration allows agents to discover and use tools from the
NEXUS marketplace with intelligent caching, retry logic, and analytics.
"""

__version__ = "2.0.0"

# AutoGPT Plugin v2
from .autogpt_plugin import (
    NexusAutoGPTPluginV2,
    NexusCommand,
    plugin as autogpt_plugin,
    get_ai_plugin_manifest
)

# CrewAI Tools v2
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

# Semantic Kernel Plugin
from .semantic_kernel_plugin import (
    NexusSemanticKernelPlugin,
    create_nexus_plugin as create_semantic_kernel_plugin,
    SEMANTIC_KERNEL_AVAILABLE
)

# AutoGen Plugin
from .autogen_plugin import (
    NexusAutoGenPlugin,
    create_nexus_tools as create_autogen_tools,
    create_tool_executor
)

__all__ = [
    # Version
    "__version__",
    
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
    "get_nexus_tools_async",
    
    # Semantic Kernel
    "NexusSemanticKernelPlugin",
    "create_semantic_kernel_plugin",
    "SEMANTIC_KERNEL_AVAILABLE",
    
    # AutoGen
    "NexusAutoGenPlugin",
    "create_autogen_tools",
    "create_tool_executor"
]
