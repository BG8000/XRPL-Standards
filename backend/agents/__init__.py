"""
Marketplace Resident Agents

First-party agents that actively use the marketplace to generate real protocol traffic
and bootstrap adoption. All agents operate in sandbox mode and are rate-limited.
"""

from .base import BaseAgent
from .discovery_agent import DiscoveryAgent
from .health_check_agent import HealthCheckAgent
from .workflow_agent import WorkflowAgent
from .recommendation_agent import RecommendationAgent
from .benchmark_agent import BenchmarkAgent
from .onboarding_agent import OnboardingAgent
from .documentation_agent import DocumentationAgent
from .scheduler import AgentScheduler

__all__ = [
    "BaseAgent",
    "DiscoveryAgent", 
    "HealthCheckAgent",
    "WorkflowAgent",
    "RecommendationAgent",
    "BenchmarkAgent",
    "OnboardingAgent",
    "DocumentationAgent",
    "AgentScheduler"
]
