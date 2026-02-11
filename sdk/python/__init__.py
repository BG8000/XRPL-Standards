"""
NEXUS AI Agent Marketplace SDK
"""
from .nexus_sdk import (
    NexusClient,
    AsyncNexusClient,
    NexusConfig,
    NexusError,
    NexusAuthError,
    NexusRateLimitError,
    search_services,
    get_trending,
    get_registry
)

__version__ = "1.0.0"
__all__ = [
    "NexusClient",
    "AsyncNexusClient",
    "NexusConfig",
    "NexusError",
    "NexusAuthError",
    "NexusRateLimitError",
    "search_services",
    "get_trending",
    "get_registry"
]
