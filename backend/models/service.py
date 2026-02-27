"""Service models"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone


class ServiceCreate(BaseModel):
    name: str
    description: str
    endpoint_url: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    price_per_request: float
    category: str = "general"
    tags: List[str] = []
    rate_limits: Optional[Dict[str, int]] = None
    # Sandbox Mode
    sandbox_enabled: bool = False
    sandbox_call_limit: int = 10
    sandbox_rate_limit: int = 5
    sandbox_endpoints: List[str] = []
    # ACP
    acp_enabled: bool = False
    acp_endpoint: Optional[str] = None
    acp_capabilities: List[str] = []
    acp_version: str = "1.0"
    # A2A
    a2a_enabled: bool = False
    a2a_endpoint: Optional[str] = None
    a2a_callable_by: List[str] = []
    a2a_can_call: List[str] = []
    a2a_workflow_metadata: Optional[Dict[str, Any]] = None
    # ANP
    anp_enabled: bool = False
    anp_network_id: Optional[str] = None
    anp_broadcast_events: List[str] = []
    # AITP
    aitp_enabled: bool = False
    aitp_endpoint: Optional[str] = None
    # agents.json
    agents_json_enabled: bool = False
    agents_json_custom: Optional[Dict[str, Any]] = None
    # AG-UI
    agui_enabled: bool = False
    agui_endpoint: Optional[str] = None
    agui_requires_approval: bool = False
    agui_preview_url: Optional[str] = None
    # UCP - Universal Commerce Protocol
    ucp_enabled: bool = False
    # Developer Integrations
    github_repo_url: Optional[str] = None
    github_metadata: Optional[Dict[str, Any]] = None
    openapi_spec_url: Optional[str] = None
    openapi_spec: Optional[Dict[str, Any]] = None
    postman_collection_url: Optional[str] = None
    postman_collection_id: Optional[str] = None
    # AI Agent Ecosystem
    mcp_server_name: Optional[str] = None
    mcp_compatible: bool = False
    langchain_compatible: bool = False
    langchain_snippet: Optional[str] = None
    llamaindex_compatible: bool = False
    llamaindex_snippet: Optional[str] = None
    huggingface_model_id: Optional[str] = None
    huggingface_space_id: Optional[str] = None
    huggingface_metadata: Optional[Dict[str, Any]] = None
    # x402 Non-Custodial Payments
    x402_enabled: bool = False
    x402_payment: Optional[Dict[str, Any]] = None  # Full x402 payment config
    provider_wallet_address: Optional[str] = None  # Provider's wallet
    preferred_chain: str = "base"  # Preferred payment chain


class Service(BaseModel):
    service_id: str
    provider_id: str
    provider_name: str
    name: str
    description: str
    endpoint_url: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    price_per_request: float
    category: str
    tags: List[str]
    rate_limits: Optional[Dict[str, int]] = None
    status: str = "active"
    total_requests: int = 0
    total_revenue: float = 0.0
    # Sandbox Mode
    sandbox_enabled: bool = False
    sandbox_call_limit: int = 10
    sandbox_rate_limit: int = 5
    sandbox_endpoints: List[str] = []
    sandbox_total_uses: int = 0
    # ACP
    acp_enabled: bool = False
    acp_endpoint: Optional[str] = None
    acp_capabilities: List[str] = []
    acp_version: str = "1.0"
    acp_message_count: int = 0
    acp_success_count: int = 0
    acp_last_health_check: Optional[str] = None
    acp_health_status: str = "unknown"
    # A2A
    a2a_enabled: bool = False
    a2a_endpoint: Optional[str] = None
    a2a_callable_by: List[str] = []
    a2a_can_call: List[str] = []
    a2a_workflow_metadata: Optional[Dict[str, Any]] = None
    a2a_call_count: int = 0
    a2a_called_by_count: int = 0
    # ANP
    anp_enabled: bool = False
    anp_global_id: Optional[str] = None
    anp_network_id: Optional[str] = None
    anp_broadcast_events: List[str] = []
    anp_last_broadcast: Optional[str] = None
    anp_last_published: Optional[str] = None
    anp_discovery_count: int = 0
    anp_readiness_status: str = "pending"
    anp_readiness_checked_at: Optional[str] = None
    anp_readiness_criteria: Optional[Dict[str, bool]] = None
    anp_internal_only: bool = True
    # AITP
    aitp_enabled: bool = False
    aitp_endpoint: Optional[str] = None
    aitp_call_count: int = 0
    aitp_revenue: float = 0.0
    aitp_sandbox_calls: int = 0
    aitp_last_call: Optional[str] = None
    # agents.json
    agents_json_enabled: bool = False
    agents_json_custom: Optional[Dict[str, Any]] = None
    agents_json_last_generated: Optional[str] = None
    # Trending
    trending_score: float = 0.0
    popular_score: float = 0.0
    network_ready_score: float = 0.0
    last_activity_at: Optional[str] = None
    sandbox_conversion_count: int = 0
    # AG-UI
    agui_enabled: bool = False
    agui_endpoint: Optional[str] = None
    agui_requires_approval: bool = False
    agui_preview_url: Optional[str] = None
    agui_interaction_count: int = 0
    # UCP - Universal Commerce Protocol
    ucp_enabled: bool = False
    # x402 Non-Custodial Payments
    x402_enabled: bool = False
    x402_payment: Optional[Dict[str, Any]] = None  # Full x402 payment config
    x402_status: str = "not_configured"  # not_configured, sandbox_only, production_ready
    provider_wallet_address: Optional[str] = None  # Provider's wallet for payments
    preferred_chain: str = "base"  # Preferred payment chain
    # Legacy x402 fields (kept for backwards compatibility)
    x402_resource_id: Optional[str] = None
    x402_payment_address: Optional[str] = None
    x402_network: str = "base-mainnet"
    x402_asset: str = "USDC"
    x402scan_verified: bool = False
    x402scan_url: Optional[str] = None
    # Developer Integrations
    github_repo_url: Optional[str] = None
    github_metadata: Optional[Dict[str, Any]] = None
    github_metadata_updated_at: Optional[datetime] = None
    openapi_spec_url: Optional[str] = None
    openapi_spec: Optional[Dict[str, Any]] = None
    postman_collection_url: Optional[str] = None
    postman_collection_id: Optional[str] = None
    # AI Agent Ecosystem
    mcp_server_name: Optional[str] = None
    mcp_compatible: bool = False
    langchain_compatible: bool = False
    langchain_snippet: Optional[str] = None
    llamaindex_compatible: bool = False
    llamaindex_snippet: Optional[str] = None
    huggingface_model_id: Optional[str] = None
    huggingface_space_id: Optional[str] = None
    huggingface_metadata: Optional[Dict[str, Any]] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
