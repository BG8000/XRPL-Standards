from fastapi import FastAPI, APIRouter, HTTPException, Request, Response, Depends, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import uuid
import httpx
from pathlib import Path
from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional, Any, Dict
from datetime import datetime, timezone, timedelta
import json
import asyncio
import resend

# Load environment variables first
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Import LLM integration after loading env
from emergentintegrations.llm.chat import LlmChat, UserMessage

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Constants
MARKETPLACE_FEE_PERCENT = 10  # 10% marketplace fee
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY', '')

# Email Configuration (Resend)
RESEND_API_KEY = os.environ.get('RESEND_API_KEY', '')
SENDER_EMAIL = os.environ.get('SENDER_EMAIL', 'onboarding@resend.dev')
EMAIL_ENABLED = bool(RESEND_API_KEY)

# Initialize Resend
if EMAIL_ENABLED:
    resend.api_key = RESEND_API_KEY

# Create routers (app is created in main server.py)
api_router = APIRouter(prefix="/api")
auth_router = APIRouter(prefix="/auth", tags=["Authentication"])
services_router = APIRouter(prefix="/services", tags=["Services"])
mcp_router = APIRouter(prefix="/mcp", tags=["MCP Gateway"])
admin_router = APIRouter(prefix="/admin", tags=["Admin"])
agent_router = APIRouter(prefix="/agent", tags=["Agent API"])
ai_router = APIRouter(prefix="/ai", tags=["AI Assistant"])
webhook_router = APIRouter(prefix="/webhooks", tags=["Webhooks"])
apikeys_router = APIRouter(prefix="/apikeys", tags=["API Keys"])
tiers_router = APIRouter(prefix="/tiers", tags=["Subscription Tiers"])
analytics_router = APIRouter(prefix="/analytics", tags=["Analytics"])
x402_router = APIRouter(prefix="/x402", tags=["x402 Protocol"])
mcp_registry_router = APIRouter(prefix="/mcp-registry", tags=["MCP Registry"])
integrations_router = APIRouter(prefix="/integrations", tags=["External Integrations"])
sandbox_router = APIRouter(prefix="/sandbox", tags=["Sandbox Mode"])
acp_router = APIRouter(prefix="/acp", tags=["Agent Communication Protocol"])
a2a_router = APIRouter(prefix="/a2a", tags=["Agent-to-Agent Protocol"])
anp_router = APIRouter(prefix="/anp", tags=["Agent Network Protocol"])
agui_router = APIRouter(prefix="/agui", tags=["Agent-User Interaction Protocol"])
agents_json_router = APIRouter(prefix="/agents-json", tags=["agents.json"])
aitp_router = APIRouter(prefix="/aitp", tags=["AI Transaction Protocol"])
trending_router = APIRouter(prefix="/trending", tags=["Trending & Discovery"])
agent_services_router = APIRouter(prefix="/agent/services", tags=["Agent Service Registration"])

# Sandbox Mode Configuration
SANDBOX_CALL_LIMITS = [5, 10, 25, 50]  # Preset options for providers
SANDBOX_DEFAULT_RATE_LIMIT = 5  # Calls per minute

# Agent Service Registration Configuration
AGENT_SERVICE_RATE_LIMITS = {
    "registrations_per_hour": 10,
    "registrations_per_day": 50,
    "updates_per_hour": 20
}
AGENT_SERVICE_DEFAULT_SANDBOX_LIMIT = 25  # Free calls for agent-registered services
AGENT_SERVICE_MAX_SANDBOX_LIMIT = 100  # Maximum sandbox calls an agent can set

# Protocol Configuration
ACP_CAPABILITIES = ["health", "validate", "describe", "negotiate", "ping"]
ACP_DEFAULT_TIMEOUT = 10  # seconds
A2A_MAX_CHAIN_DEPTH = 5  # Maximum agent-to-agent call chain depth
A2A_CALLABLE_BY_OPTIONS = ["any", "verified", "allowlist"]
ANP_EVENT_TYPES = ["service.published", "service.updated", "service.deprecated", "service.discovered"]
AGUI_INTERACTION_TYPES = ["approval", "monitoring", "notification", "preview"]

# ANP Federation Configuration (Federation-Ready)
ANP_NETWORK_ID = os.environ.get("ANP_NETWORK_ID", "nexus-primary")
ANP_PROTOCOL_VERSION = "1.0"
ANP_FEED_VERSION = "1.0"

# AITP (AI Transaction Protocol) Configuration
AITP_VERSION = "1.0"
AITP_SUPPORTED_PAYMENT_METHODS = ["x402", "credits", "sandbox"]

# agents.json Configuration
AGENTS_JSON_VERSION = "1.0"
AGENTS_JSON_SCHEMA_VERSION = "1.0"

# Trending Algorithm Weights
TRENDING_WEIGHTS = {
    "requests": 1.0,
    "a2a_calls": 2.0,
    "acp_messages": 1.5,
    "sandbox_conversions": 3.0,
    "anp_discoveries": 0.5
}
TRENDING_DECAY_HOURS = 168  # 7 days

# x402 Ecosystem Configuration
X402_INDEX_API = "https://x402index.com/api"
X402_SCAN_BASE_URL = "https://x402scan.com"
X402_ECOSYSTEM_URL = "https://www.x402.org/ecosystem"

# MCP Registry Configuration
MCP_REGISTRY_BASE_URL = "https://registry.modelcontextprotocol.io"
MCP_REGISTRY_API_VERSION = "v0.1"

# GitHub API Configuration
GITHUB_API_BASE = "https://api.github.com"
GITHUB_METADATA_CACHE_SECONDS = 3600  # 1 hour cache

# Hugging Face API Configuration
HUGGINGFACE_API_BASE = "https://huggingface.co/api"

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ============ WEBSOCKET MANAGER ============

class ConnectionManager:
    """Manages WebSocket connections for real-time notifications"""
    
    def __init__(self):
        # Map of user_id -> list of WebSocket connections
        self.provider_connections: Dict[str, List[WebSocket]] = {}
        # Admin connections (see all events)
        self.admin_connections: List[WebSocket] = []
        
    async def connect_provider(self, websocket: WebSocket, user_id: str):
        """Connect a provider to receive their service events"""
        await websocket.accept()
        if user_id not in self.provider_connections:
            self.provider_connections[user_id] = []
        self.provider_connections[user_id].append(websocket)
        logger.info(f"Provider {user_id} connected via WebSocket")
        
    async def connect_admin(self, websocket: WebSocket):
        """Connect an admin to receive all platform events"""
        await websocket.accept()
        self.admin_connections.append(websocket)
        logger.info("Admin connected via WebSocket")
        
    def disconnect_provider(self, websocket: WebSocket, user_id: str):
        """Disconnect a provider"""
        if user_id in self.provider_connections:
            if websocket in self.provider_connections[user_id]:
                self.provider_connections[user_id].remove(websocket)
            if not self.provider_connections[user_id]:
                del self.provider_connections[user_id]
        logger.info(f"Provider {user_id} disconnected from WebSocket")
        
    def disconnect_admin(self, websocket: WebSocket):
        """Disconnect an admin"""
        if websocket in self.admin_connections:
            self.admin_connections.remove(websocket)
        logger.info("Admin disconnected from WebSocket")
        
    async def send_to_provider(self, user_id: str, event: dict):
        """Send event to specific provider"""
        if user_id in self.provider_connections:
            disconnected = []
            for connection in self.provider_connections[user_id]:
                try:
                    await connection.send_json(event)
                except Exception:
                    disconnected.append(connection)
            for conn in disconnected:
                self.disconnect_provider(conn, user_id)
                
    async def broadcast_to_admins(self, event: dict):
        """Broadcast event to all admin connections"""
        disconnected = []
        for connection in self.admin_connections:
            try:
                await connection.send_json(event)
            except Exception:
                disconnected.append(connection)
        for conn in disconnected:
            self.disconnect_admin(conn)
            
    async def notify_event(self, event_type: str, provider_id: str, data: dict):
        """Send notification to provider and all admins"""
        event = {
            "type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": data
        }
        # Send to specific provider
        await self.send_to_provider(provider_id, event)
        # Also send to all admins
        await self.broadcast_to_admins({**event, "provider_id": provider_id})

# Global WebSocket manager
ws_manager = ConnectionManager()

# Event types for WebSocket notifications
class WSEventType:
    TOOL_USAGE = "tool_usage"
    PAYMENT_RECEIVED = "payment_received"
    ERROR = "error"
    LIMIT_THRESHOLD = "limit_threshold"
    SERVICE_STATUS = "service_status"
    NEW_AGENT = "new_agent"

# ============ AGENT BEHAVIOR LOGGING (Foundation for Reputation) ============

class AgentBehaviorSignal:
    """Signal types for agent behavior logging - foundation for future reputation system"""
    PAYMENT_SUCCESS = "payment_success"
    PAYMENT_FAILED = "payment_failed"
    INSUFFICIENT_BALANCE = "insufficient_balance"
    RATE_LIMIT_HIT = "rate_limit_hit"
    TIER_LIMIT_HIT = "tier_limit_hit"
    TIER_LIMIT_WARNING = "tier_limit_warning"  # Approaching limit (80%)
    API_ERROR = "api_error"
    INVALID_PROOF = "invalid_proof"
    TOOL_SUCCESS = "tool_success"
    TOOL_FAILURE = "tool_failure"
    REGISTRATION = "registration"
    TIER_UPGRADE = "tier_upgrade"
    TIER_DOWNGRADE = "tier_downgrade"

async def log_agent_behavior(
    agent_id: str,
    signal_type: str,
    service_id: Optional[str] = None,
    service_name: Optional[str] = None,
    details: Optional[dict] = None,
    severity: str = "info"  # info, warning, error
):
    """
    Log agent behavior signal for future reputation analysis.
    
    This data can later be used to derive:
    - Trust scores based on payment reliability
    - Risk indicators from error patterns
    - Usage patterns for rate limit optimization
    - Trustworthiness for privileged access tiers
    """
    log_entry = {
        "log_id": f"abl_{uuid.uuid4().hex[:16]}",
        "agent_id": agent_id,
        "signal_type": signal_type,
        "service_id": service_id,
        "service_name": service_name,
        "details": details or {},
        "severity": severity,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        # Fields for future reputation calculation
        "reputation_impact": get_reputation_impact(signal_type),
        "processed_for_reputation": False  # Flag for future batch processing
    }
    
    await db.agent_behavior_logs.insert_one(log_entry)
    logger.info(f"Agent behavior logged: {agent_id} - {signal_type}")

def get_reputation_impact(signal_type: str) -> dict:
    """
    Define reputation impact weights for each signal type.
    These weights will be used when reputation scoring is implemented.
    """
    impact_map = {
        AgentBehaviorSignal.PAYMENT_SUCCESS: {"score_delta": 1, "category": "reliability"},
        AgentBehaviorSignal.PAYMENT_FAILED: {"score_delta": -5, "category": "reliability"},
        AgentBehaviorSignal.INSUFFICIENT_BALANCE: {"score_delta": -2, "category": "reliability"},
        AgentBehaviorSignal.RATE_LIMIT_HIT: {"score_delta": -1, "category": "compliance"},
        AgentBehaviorSignal.TIER_LIMIT_HIT: {"score_delta": -1, "category": "compliance"},
        AgentBehaviorSignal.TIER_LIMIT_WARNING: {"score_delta": 0, "category": "usage"},
        AgentBehaviorSignal.API_ERROR: {"score_delta": 0, "category": "technical"},
        AgentBehaviorSignal.INVALID_PROOF: {"score_delta": -10, "category": "security"},
        AgentBehaviorSignal.TOOL_SUCCESS: {"score_delta": 1, "category": "usage"},
        AgentBehaviorSignal.TOOL_FAILURE: {"score_delta": 0, "category": "technical"},
        AgentBehaviorSignal.REGISTRATION: {"score_delta": 0, "category": "lifecycle"},
        AgentBehaviorSignal.TIER_UPGRADE: {"score_delta": 5, "category": "commitment"},
        AgentBehaviorSignal.TIER_DOWNGRADE: {"score_delta": -2, "category": "commitment"},
    }
    return impact_map.get(signal_type, {"score_delta": 0, "category": "unknown"})

# ============ PYDANTIC MODELS ============

class User(BaseModel):
    user_id: str
    email: str
    name: str
    picture: Optional[str] = None
    role: str = "provider"  # provider, admin
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class UserSession(BaseModel):
    user_id: str
    session_token: str
    expires_at: datetime
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class ServiceCreate(BaseModel):
    name: str
    description: str
    endpoint_url: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    price_per_request: float  # in credits/cents
    category: str = "general"
    tags: List[str] = []
    rate_limits: Optional[Dict[str, int]] = None  # {requests_per_minute, requests_per_hour, requests_per_day}
    # Sandbox Mode (Try Before You Buy)
    sandbox_enabled: bool = False
    sandbox_call_limit: int = 10  # Preset: 5, 10, 25, 50
    sandbox_rate_limit: int = 5  # Calls per minute in sandbox mode
    sandbox_endpoints: List[str] = []  # Empty = all endpoints, otherwise specific list
    # ACP - Agent Communication Protocol
    acp_enabled: bool = False
    acp_endpoint: Optional[str] = None  # Provider's ACP messaging endpoint
    acp_capabilities: List[str] = []  # ["health", "validate", "describe", "negotiate"]
    acp_version: str = "1.0"
    # A2A - Agent-to-Agent Protocol
    a2a_enabled: bool = False
    a2a_endpoint: Optional[str] = None  # Provider's A2A interface endpoint
    a2a_callable_by: List[str] = []  # ["any", "verified", "specific_agent_ids"]
    a2a_can_call: List[str] = []  # Service IDs this service can call
    a2a_workflow_metadata: Optional[Dict[str, Any]] = None  # Example workflow descriptions
    # ANP - Agent Network Protocol (Federation-ready)
    anp_enabled: bool = False
    anp_network_id: Optional[str] = None  # Unique network identifier for federation
    anp_broadcast_events: List[str] = []  # ["availability", "updates", "deprecation"]
    # AITP - AI Transaction Protocol (Unified MCP + x402)
    aitp_enabled: bool = False
    aitp_endpoint: Optional[str] = None  # Custom AITP endpoint
    # agents.json Configuration
    agents_json_enabled: bool = False
    agents_json_custom: Optional[Dict[str, Any]] = None  # Custom agents.json override
    # AG-UI - Agent-User Interaction Protocol
    agui_enabled: bool = False
    agui_endpoint: Optional[str] = None  # Human oversight endpoint
    agui_requires_approval: bool = False  # Requires human approval before execution
    agui_preview_url: Optional[str] = None  # Preview/demo URL
    # Tier 1: Developer Integrations
    github_repo_url: Optional[str] = None
    github_metadata: Optional[Dict[str, Any]] = None  # {stars, forks, last_updated, license, language, is_manual}
    openapi_spec_url: Optional[str] = None
    openapi_spec: Optional[Dict[str, Any]] = None  # Stored OpenAPI/Swagger spec
    postman_collection_url: Optional[str] = None
    postman_collection_id: Optional[str] = None
    # Tier 2: AI Agent Ecosystem
    mcp_server_name: Optional[str] = None
    mcp_compatible: bool = False
    langchain_compatible: bool = False
    langchain_snippet: Optional[str] = None
    llamaindex_compatible: bool = False
    llamaindex_snippet: Optional[str] = None
    huggingface_model_id: Optional[str] = None
    huggingface_space_id: Optional[str] = None
    huggingface_metadata: Optional[Dict[str, Any]] = None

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
    status: str = "active"  # active, inactive, pending
    total_requests: int = 0
    total_revenue: float = 0.0
    # Sandbox Mode (Try Before You Buy)
    sandbox_enabled: bool = False
    sandbox_call_limit: int = 10  # Preset: 5, 10, 25, 50
    sandbox_rate_limit: int = 5  # Calls per minute in sandbox mode
    sandbox_endpoints: List[str] = []  # Empty = all endpoints, otherwise specific list
    sandbox_total_uses: int = 0  # Total sandbox calls across all agents
    # ACP - Agent Communication Protocol
    acp_enabled: bool = False
    acp_endpoint: Optional[str] = None
    acp_capabilities: List[str] = []
    acp_version: str = "1.0"
    acp_message_count: int = 0
    acp_success_count: int = 0
    acp_last_health_check: Optional[str] = None
    acp_health_status: str = "unknown"  # healthy, degraded, unhealthy, unknown
    # A2A - Agent-to-Agent Protocol
    a2a_enabled: bool = False
    a2a_endpoint: Optional[str] = None
    a2a_callable_by: List[str] = []
    a2a_can_call: List[str] = []
    a2a_workflow_metadata: Optional[Dict[str, Any]] = None
    a2a_call_count: int = 0
    a2a_called_by_count: int = 0
    # ANP - Agent Network Protocol (Federation-ready, Internal-Only Mode)
    anp_enabled: bool = False
    anp_global_id: Optional[str] = None  # Globally unique: anp://{network_id}/{service_id}
    anp_network_id: Optional[str] = None
    anp_broadcast_events: List[str] = []
    anp_last_broadcast: Optional[str] = None
    anp_last_published: Optional[str] = None  # When service was published to ANP feed
    anp_discovery_count: int = 0
    # ANP Readiness (Internal-Only Mode Gates)
    anp_readiness_status: str = "pending"  # pending, ready, not_eligible
    anp_readiness_checked_at: Optional[str] = None
    anp_readiness_criteria: Optional[Dict[str, bool]] = None  # {mcp: bool, sandbox: bool, acp: bool}
    anp_internal_only: bool = True  # Flag for future external broadcasts
    # AITP - AI Transaction Protocol (Unified MCP + x402)
    aitp_enabled: bool = False
    aitp_endpoint: Optional[str] = None  # Custom AITP endpoint
    aitp_call_count: int = 0
    aitp_revenue: float = 0.0
    aitp_sandbox_calls: int = 0
    aitp_last_call: Optional[str] = None
    # agents.json Configuration
    agents_json_enabled: bool = False
    agents_json_custom: Optional[Dict[str, Any]] = None  # Custom agents.json override
    agents_json_last_generated: Optional[str] = None
    # Trending & Usage Metrics
    trending_score: float = 0.0
    popular_score: float = 0.0
    network_ready_score: float = 0.0
    last_activity_at: Optional[str] = None
    sandbox_conversion_count: int = 0  # Agents who converted from sandbox to paid
    # AG-UI - Agent-User Interaction Protocol
    agui_enabled: bool = False
    agui_endpoint: Optional[str] = None
    agui_requires_approval: bool = False
    agui_preview_url: Optional[str] = None
    agui_interaction_count: int = 0
    # x402 Protocol Identifiers
    x402_enabled: bool = False
    x402_resource_id: Optional[str] = None  # Unique x402 resource identifier
    x402_payment_address: Optional[str] = None  # Blockchain payment address
    x402_network: str = "base-mainnet"  # EVM network (base-mainnet, ethereum, polygon)
    x402_asset: str = "USDC"  # Payment asset (USDC, EURC)
    x402scan_verified: bool = False  # Verified on x402scan
    x402scan_url: Optional[str] = None  # Link to x402scan page
    # Tier 1: Developer Integrations
    github_repo_url: Optional[str] = None
    github_metadata: Optional[Dict[str, Any]] = None  # {stars, forks, last_updated, license, language, is_manual}
    github_metadata_updated_at: Optional[datetime] = None
    openapi_spec_url: Optional[str] = None
    openapi_spec: Optional[Dict[str, Any]] = None
    postman_collection_url: Optional[str] = None
    postman_collection_id: Optional[str] = None
    # Tier 2: AI Agent Ecosystem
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

class Transaction(BaseModel):
    transaction_id: str
    service_id: str
    service_name: str
    provider_id: str
    agent_id: str
    amount: float
    marketplace_fee: float
    provider_amount: float
    payment_proof: str
    status: str = "completed"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class PaymentProof(BaseModel):
    proof_id: str
    agent_id: str
    amount: float
    timestamp: datetime
    signature: str
    valid: bool = True

class MCPToolRequest(BaseModel):
    tool_name: str
    parameters: Dict[str, Any]
    payment_proof: str
    agent_id: str

class MCPToolResponse(BaseModel):
    success: bool
    result: Optional[Any] = None
    error: Optional[str] = None
    transaction_id: Optional[str] = None

class AgentBalance(BaseModel):
    agent_id: str
    balance: float = 100.0  # Start with 100 credits for demo
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Agent Service Registration Models
class AgentServiceCreate(BaseModel):
    """Model for agent-registered services (sandbox-only)"""
    name: str
    description: str
    endpoint_url: str
    input_schema: Dict[str, Any] = {}
    output_schema: Dict[str, Any] = {}
    category: str = "general"
    tags: List[str] = []
    # Sandbox Configuration (enforced for agent services)
    sandbox_call_limit: int = 25  # Default, max 100
    sandbox_rate_limit: int = 5
    sandbox_endpoints: List[str] = []
    # Protocol flags
    mcp_compatible: bool = False
    mcp_server_name: Optional[str] = None
    x402_compatible: bool = False
    acp_enabled: bool = False
    acp_endpoint: Optional[str] = None
    acp_capabilities: List[str] = []
    a2a_enabled: bool = False
    a2a_endpoint: Optional[str] = None
    a2a_callable_by: List[str] = ["any"]
    aitp_enabled: bool = False
    # agents.json configuration
    agents_json_enabled: bool = False
    agents_json_custom: Optional[Dict[str, Any]] = None
    # Additional metadata
    documentation_url: Optional[str] = None
    contact_email: Optional[str] = None

class AgentServiceUpdate(BaseModel):
    """Model for updating agent-registered services"""
    name: Optional[str] = None
    description: Optional[str] = None
    endpoint_url: Optional[str] = None
    input_schema: Optional[Dict[str, Any]] = None
    output_schema: Optional[Dict[str, Any]] = None
    category: Optional[str] = None
    tags: Optional[List[str]] = None
    sandbox_call_limit: Optional[int] = None
    sandbox_rate_limit: Optional[int] = None
    sandbox_endpoints: Optional[List[str]] = None
    # Protocol flags
    mcp_compatible: Optional[bool] = None
    mcp_server_name: Optional[str] = None
    acp_enabled: Optional[bool] = None
    acp_endpoint: Optional[str] = None
    acp_capabilities: Optional[List[str]] = None
    a2a_enabled: Optional[bool] = None
    a2a_endpoint: Optional[str] = None
    aitp_enabled: Optional[bool] = None
    agents_json_enabled: Optional[bool] = None
    agents_json_custom: Optional[Dict[str, Any]] = None
    documentation_url: Optional[str] = None
    is_active: Optional[bool] = None  # Agent can deactivate but not fully activate for production

class AgentServicePromotionRequest(BaseModel):
    """Request to promote agent service to production (requires human approval)"""
    service_id: str
    reason: str
    contact_email: str
    additional_info: Optional[str] = None

# AI Assistant Models
class AIParseRequest(BaseModel):
    description: str
    name: Optional[str] = None

class AIParseResponse(BaseModel):
    enhanced_description: str
    suggested_tags: List[str]
    suggested_category: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    suggested_price: float

class AIEnhanceRequest(BaseModel):
    text: str
    field_type: str  # "description", "name", "tags"

# Webhook Models
class WebhookCreate(BaseModel):
    url: str
    events: List[str]  # ["service.called", "payment.received", "service.status_changed"]
    secret: Optional[str] = None
    is_active: bool = True

class WebhookUpdate(BaseModel):
    url: Optional[str] = None
    events: Optional[List[str]] = None
    is_active: Optional[bool] = None

class Webhook(BaseModel):
    webhook_id: str
    provider_id: str
    url: str
    events: List[str]
    secret: str
    is_active: bool = True
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class WebhookDelivery(BaseModel):
    delivery_id: str
    webhook_id: str
    event_type: str
    payload: Dict[str, Any]
    status: str  # "pending", "success", "failed"
    response_code: Optional[int] = None
    response_body: Optional[str] = None
    attempts: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    delivered_at: Optional[datetime] = None

# Webhook event types
WEBHOOK_EVENTS = [
    "service.called",
    "payment.received", 
    "service.status_changed",
    "daily.summary"
]

# ============ SUBSCRIPTION TIER MODELS ============

class SubscriptionTier(BaseModel):
    tier_id: str
    name: str  # "sandbox", "standard", "pro"
    display_name: str
    daily_call_limit: int
    daily_spend_cap: float  # Max credits that can be spent per day
    rate_limit_multiplier: float  # Multiplier for service rate limits (1.0 = normal)
    priority: int  # Higher = better tier
    features: List[str]
    is_default: bool = False

# Pre-defined subscription tiers
SUBSCRIPTION_TIERS = {
    "sandbox": {
        "tier_id": "tier_sandbox",
        "name": "sandbox",
        "display_name": "Sandbox",
        "daily_call_limit": 100,
        "daily_spend_cap": 10.0,
        "rate_limit_multiplier": 0.5,  # 50% of service rate limits
        "priority": 1,
        "features": ["Basic API access", "Community support"],
        "is_default": True
    },
    "standard": {
        "tier_id": "tier_standard",
        "name": "standard",
        "display_name": "Standard",
        "daily_call_limit": 1000,
        "daily_spend_cap": 100.0,
        "rate_limit_multiplier": 1.0,  # 100% of service rate limits
        "priority": 2,
        "features": ["Full API access", "Email support", "Basic analytics"]
    },
    "pro": {
        "tier_id": "tier_pro",
        "name": "pro",
        "display_name": "Pro",
        "daily_call_limit": 10000,
        "daily_spend_cap": 1000.0,
        "rate_limit_multiplier": 2.0,  # 200% of service rate limits
        "priority": 3,
        "features": ["Unlimited API access", "Priority support", "Advanced analytics", "Custom rate limits"]
    }
}

class AgentSubscription(BaseModel):
    agent_id: str
    tier_name: str  # "sandbox", "standard", "pro"
    daily_calls_used: int = 0
    daily_spend_used: float = 0.0
    daily_reset_at: datetime
    upgraded_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

class AgentTierUpdate(BaseModel):
    tier_name: str

# API Key Models
class APIKeyCreate(BaseModel):
    name: str
    scopes: List[str] = ["read", "execute"]  # read, execute, manage

class APIKey(BaseModel):
    key_id: str
    agent_id: str
    name: str
    key_prefix: str  # First 8 chars for identification
    key_hash: str  # SHA256 hash of full key
    scopes: List[str]
    is_active: bool = True
    last_used_at: Optional[datetime] = None
    requests_count: int = 0
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# Rate Limit Models
class RateLimitConfig(BaseModel):
    requests_per_minute: int = 60
    requests_per_hour: int = 1000
    requests_per_day: int = 10000

class ServiceRateLimit(BaseModel):
    service_id: str
    config: RateLimitConfig

class RateLimitUsage(BaseModel):
    key: str  # agent_id:service_id or api_key:service_id
    minute_count: int = 0
    hour_count: int = 0
    day_count: int = 0
    minute_reset: datetime
    hour_reset: datetime
    day_reset: datetime

# Default rate limits
DEFAULT_RATE_LIMITS = RateLimitConfig(
    requests_per_minute=60,
    requests_per_hour=1000,
    requests_per_day=10000
)

# Alert Preferences Model
class AlertPreferences(BaseModel):
    user_id: str
    tier_limit_alerts: bool = True  # Alert when agents approach tier limits
    rate_limit_alerts: bool = True  # Alert on rate limit hits
    payment_alerts: bool = True  # Alert on payment failures
    alert_threshold_percent: int = 80  # Trigger alert at this % of limit
    webhook_url: Optional[str] = None  # Custom webhook for alerts
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

# ============ ALERT SYSTEM ============

async def send_tier_limit_alert(
    provider_id: str,
    agent_id: str,
    service_name: str,
    limit_type: str,  # "daily_calls" or "daily_spend"
    current_value: float,
    limit_value: float,
    tier_name: str
):
    """
    Send alert to provider when an agent approaches tier limits.
    Uses WebSocket notifications, webhooks, and email.
    """
    percent_used = (current_value / limit_value * 100) if limit_value > 0 else 100
    
    alert_data = {
        "alert_type": "tier_limit_warning",
        "agent_id": agent_id,
        "service_name": service_name,
        "limit_type": limit_type,
        "current_value": current_value,
        "limit_value": limit_value,
        "percent_used": round(percent_used, 1),
        "tier": tier_name,
        "message": f"Agent {agent_id[:12]}... is at {percent_used:.1f}% of {limit_type.replace('_', ' ')} limit ({tier_name} tier)",
        "severity": "warning" if percent_used < 90 else "critical"
    }
    
    # Send WebSocket notification
    await ws_manager.notify_event(
        WSEventType.LIMIT_THRESHOLD,
        provider_id,
        alert_data
    )
    
    # Send webhook alert if provider has webhooks configured
    await trigger_webhooks(
        provider_id=provider_id,
        event_type="agent.limit_warning",
        payload=alert_data
    )
    
    # Send email alert
    await send_tier_limit_email_alert(
        provider_id=provider_id,
        agent_id=agent_id,
        service_name=service_name,
        limit_type=limit_type,
        current_value=current_value,
        limit_value=limit_value,
        tier_name=tier_name
    )
    
    # Log for analytics
    logger.info(f"Tier limit alert sent: {agent_id} at {percent_used}% of {limit_type}")

async def send_rate_limit_alert(
    provider_id: str,
    agent_id: str,
    service_id: str,
    service_name: str,
    limit_type: str,  # "minute", "hour", "day"
    reset_time: str
):
    """Send alert when an agent hits rate limits."""
    alert_data = {
        "alert_type": "rate_limit_hit",
        "agent_id": agent_id,
        "service_id": service_id,
        "service_name": service_name,
        "limit_type": limit_type,
        "reset_time": reset_time,
        "message": f"Agent {agent_id[:12]}... hit {limit_type} rate limit on {service_name}",
        "severity": "warning"
    }
    
    # WebSocket notification
    await ws_manager.notify_event(
        WSEventType.LIMIT_THRESHOLD,
        provider_id,
        alert_data
    )
    
    # Webhook
    await trigger_webhooks(
        provider_id=provider_id,
        event_type="agent.rate_limit",
        payload=alert_data
    )
    
    # Email alert
    await send_rate_limit_email_alert(
        provider_id=provider_id,
        agent_id=agent_id,
        service_name=service_name,
        limit_type=limit_type,
        reset_time=reset_time
    )

async def send_payment_alert(
    provider_id: str,
    agent_id: str,
    service_name: str,
    error_type: str,
    details: dict
):
    """Send alert on payment failures."""
    alert_data = {
        "alert_type": "payment_failure",
        "agent_id": agent_id,
        "service_name": service_name,
        "error_type": error_type,
        "details": details,
        "message": f"Payment failure from agent {agent_id[:12]}...: {error_type}",
        "severity": "error"
    }
    
    await ws_manager.notify_event(
        WSEventType.ERROR,
        provider_id,
        alert_data
    )
    
    await trigger_webhooks(
        provider_id=provider_id,
        event_type="payment.failed",
        payload=alert_data
    )
    
    # Email alert
    await send_payment_failure_email_alert(
        provider_id=provider_id,
        agent_id=agent_id,
        service_name=service_name,
        error_type=error_type,
        details=details
    )

# ============ EMAIL SERVICE ============

class EmailTemplates:
    """HTML email templates for alerts"""
    
    @staticmethod
    def base_template(title: str, content: str, footer_text: str = "") -> str:
        """Base HTML email template with consistent styling"""
        return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
</head>
<body style="margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif; background-color: #0a0a0f; color: #ffffff;">
    <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #0a0a0f; padding: 40px 20px;">
        <tr>
            <td align="center">
                <table width="600" cellpadding="0" cellspacing="0" style="background-color: #13131a; border-radius: 12px; border: 1px solid rgba(255,255,255,0.1);">
                    <!-- Header -->
                    <tr>
                        <td style="padding: 30px 40px; border-bottom: 1px solid rgba(255,255,255,0.1);">
                            <table width="100%" cellpadding="0" cellspacing="0">
                                <tr>
                                    <td>
                                        <span style="font-size: 24px; font-weight: bold; color: #7c3aed;">NEXUS</span>
                                        <span style="font-size: 12px; color: #666; margin-left: 10px;">AI Agent Marketplace</span>
                                    </td>
                                </tr>
                            </table>
                        </td>
                    </tr>
                    <!-- Title -->
                    <tr>
                        <td style="padding: 30px 40px 20px;">
                            <h1 style="margin: 0; font-size: 20px; font-weight: 600; color: #ffffff;">{title}</h1>
                        </td>
                    </tr>
                    <!-- Content -->
                    <tr>
                        <td style="padding: 0 40px 30px;">
                            {content}
                        </td>
                    </tr>
                    <!-- Footer -->
                    <tr>
                        <td style="padding: 20px 40px; border-top: 1px solid rgba(255,255,255,0.1); text-align: center;">
                            <p style="margin: 0; font-size: 12px; color: #666;">
                                {footer_text if footer_text else "This is an automated alert from NEXUS AI Agent Marketplace."}
                            </p>
                        </td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>
</body>
</html>
"""

    @staticmethod
    def tier_limit_alert(agent_id: str, service_name: str, limit_type: str, 
                         current_value: float, limit_value: float, percent_used: float,
                         tier_name: str, severity: str) -> str:
        """Email template for tier limit warnings"""
        severity_color = "#f59e0b" if severity == "warning" else "#ef4444"
        severity_label = "WARNING" if severity == "warning" else "CRITICAL"
        
        content = f"""
            <div style="background-color: rgba(245, 158, 11, 0.1); border-left: 4px solid {severity_color}; padding: 15px 20px; border-radius: 0 8px 8px 0; margin-bottom: 20px;">
                <span style="color: {severity_color}; font-weight: 600; font-size: 12px;">{severity_label}</span>
            </div>
            
            <p style="color: #ccc; line-height: 1.6; margin: 0 0 20px;">
                An agent using your service is approaching their tier limit. Here are the details:
            </p>
            
            <table width="100%" cellpadding="0" cellspacing="0" style="background-color: rgba(255,255,255,0.05); border-radius: 8px; margin-bottom: 20px;">
                <tr>
                    <td style="padding: 15px 20px; border-bottom: 1px solid rgba(255,255,255,0.1);">
                        <span style="color: #888; font-size: 12px;">Agent ID</span><br>
                        <span style="color: #fff; font-family: monospace; font-size: 14px;">{agent_id[:20]}...</span>
                    </td>
                </tr>
                <tr>
                    <td style="padding: 15px 20px; border-bottom: 1px solid rgba(255,255,255,0.1);">
                        <span style="color: #888; font-size: 12px;">Service</span><br>
                        <span style="color: #fff; font-size: 14px;">{service_name}</span>
                    </td>
                </tr>
                <tr>
                    <td style="padding: 15px 20px; border-bottom: 1px solid rgba(255,255,255,0.1);">
                        <span style="color: #888; font-size: 12px;">Subscription Tier</span><br>
                        <span style="color: #7c3aed; font-size: 14px; font-weight: 600;">{tier_name}</span>
                    </td>
                </tr>
                <tr>
                    <td style="padding: 15px 20px;">
                        <span style="color: #888; font-size: 12px;">{limit_type.replace('_', ' ').title()}</span><br>
                        <span style="color: {severity_color}; font-size: 18px; font-weight: 600;">{percent_used:.1f}%</span>
                        <span style="color: #888; font-size: 14px;"> used ({int(current_value)} / {int(limit_value)})</span>
                    </td>
                </tr>
            </table>
            
            <p style="color: #888; font-size: 13px; line-height: 1.6;">
                Consider reaching out to this agent about upgrading their subscription tier for higher limits.
            </p>
"""
        return EmailTemplates.base_template("Tier Limit Alert", content)

    @staticmethod
    def rate_limit_alert(agent_id: str, service_name: str, limit_type: str, reset_time: str) -> str:
        """Email template for rate limit alerts"""
        content = f"""
            <div style="background-color: rgba(245, 158, 11, 0.1); border-left: 4px solid #f59e0b; padding: 15px 20px; border-radius: 0 8px 8px 0; margin-bottom: 20px;">
                <span style="color: #f59e0b; font-weight: 600; font-size: 12px;">RATE LIMIT HIT</span>
            </div>
            
            <p style="color: #ccc; line-height: 1.6; margin: 0 0 20px;">
                An agent has hit the rate limit on your service:
            </p>
            
            <table width="100%" cellpadding="0" cellspacing="0" style="background-color: rgba(255,255,255,0.05); border-radius: 8px; margin-bottom: 20px;">
                <tr>
                    <td style="padding: 15px 20px; border-bottom: 1px solid rgba(255,255,255,0.1);">
                        <span style="color: #888; font-size: 12px;">Agent ID</span><br>
                        <span style="color: #fff; font-family: monospace; font-size: 14px;">{agent_id[:20]}...</span>
                    </td>
                </tr>
                <tr>
                    <td style="padding: 15px 20px; border-bottom: 1px solid rgba(255,255,255,0.1);">
                        <span style="color: #888; font-size: 12px;">Service</span><br>
                        <span style="color: #fff; font-size: 14px;">{service_name}</span>
                    </td>
                </tr>
                <tr>
                    <td style="padding: 15px 20px; border-bottom: 1px solid rgba(255,255,255,0.1);">
                        <span style="color: #888; font-size: 12px;">Limit Type</span><br>
                        <span style="color: #f59e0b; font-size: 14px;">{limit_type.title()} Limit</span>
                    </td>
                </tr>
                <tr>
                    <td style="padding: 15px 20px;">
                        <span style="color: #888; font-size: 12px;">Resets At</span><br>
                        <span style="color: #fff; font-size: 14px;">{reset_time}</span>
                    </td>
                </tr>
            </table>
            
            <p style="color: #888; font-size: 13px; line-height: 1.6;">
                This may indicate high demand for your service. Consider adjusting rate limits if this happens frequently.
            </p>
"""
        return EmailTemplates.base_template("Rate Limit Alert", content)

    @staticmethod
    def payment_failure_alert(agent_id: str, service_name: str, error_type: str, details: dict) -> str:
        """Email template for payment failure alerts"""
        detail_rows = ""
        for key, value in details.items():
            detail_rows += f"""
                <tr>
                    <td style="padding: 10px 20px; border-bottom: 1px solid rgba(255,255,255,0.1);">
                        <span style="color: #888; font-size: 12px;">{key.replace('_', ' ').title()}</span><br>
                        <span style="color: #fff; font-size: 14px;">{value}</span>
                    </td>
                </tr>
"""
        
        content = f"""
            <div style="background-color: rgba(239, 68, 68, 0.1); border-left: 4px solid #ef4444; padding: 15px 20px; border-radius: 0 8px 8px 0; margin-bottom: 20px;">
                <span style="color: #ef4444; font-weight: 600; font-size: 12px;">PAYMENT FAILURE</span>
            </div>
            
            <p style="color: #ccc; line-height: 1.6; margin: 0 0 20px;">
                A payment failure occurred on your service:
            </p>
            
            <table width="100%" cellpadding="0" cellspacing="0" style="background-color: rgba(255,255,255,0.05); border-radius: 8px; margin-bottom: 20px;">
                <tr>
                    <td style="padding: 15px 20px; border-bottom: 1px solid rgba(255,255,255,0.1);">
                        <span style="color: #888; font-size: 12px;">Agent ID</span><br>
                        <span style="color: #fff; font-family: monospace; font-size: 14px;">{agent_id[:20]}...</span>
                    </td>
                </tr>
                <tr>
                    <td style="padding: 15px 20px; border-bottom: 1px solid rgba(255,255,255,0.1);">
                        <span style="color: #888; font-size: 12px;">Service</span><br>
                        <span style="color: #fff; font-size: 14px;">{service_name}</span>
                    </td>
                </tr>
                <tr>
                    <td style="padding: 15px 20px; border-bottom: 1px solid rgba(255,255,255,0.1);">
                        <span style="color: #888; font-size: 12px;">Error Type</span><br>
                        <span style="color: #ef4444; font-size: 14px; font-weight: 600;">{error_type.replace('_', ' ').title()}</span>
                    </td>
                </tr>
                {detail_rows}
            </table>
            
            <p style="color: #888; font-size: 13px; line-height: 1.6;">
                This agent may have insufficient balance or invalid payment credentials.
            </p>
"""
        return EmailTemplates.base_template("Payment Failure Alert", content)


async def send_email_notification(
    to_email: str,
    subject: str,
    html_content: str
) -> dict:
    """
    Send email notification using Resend.
    Returns status dict with success/failure info.
    """
    if not EMAIL_ENABLED:
        logger.info(f"Email disabled - would send to {to_email}: {subject}")
        return {
            "status": "skipped",
            "message": "Email notifications disabled (no RESEND_API_KEY)",
            "to": to_email,
            "subject": subject
        }
    
    try:
        params = {
            "from": SENDER_EMAIL,
            "to": [to_email],
            "subject": subject,
            "html": html_content
        }
        
        # Run sync SDK in thread to keep FastAPI non-blocking
        email_result = await asyncio.to_thread(resend.Emails.send, params)
        
        logger.info(f"Email sent successfully to {to_email}: {subject}")
        return {
            "status": "success",
            "message": f"Email sent to {to_email}",
            "email_id": email_result.get("id") if isinstance(email_result, dict) else str(email_result)
        }
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {str(e)}")
        return {
            "status": "error",
            "message": f"Failed to send email: {str(e)}",
            "to": to_email
        }


async def send_tier_limit_email_alert(
    provider_id: str,
    agent_id: str,
    service_name: str,
    limit_type: str,
    current_value: float,
    limit_value: float,
    tier_name: str
):
    """Send tier limit alert via email to provider."""
    # Get provider email
    user = await db.users.find_one({"user_id": provider_id}, {"_id": 0, "email": 1, "name": 1})
    if not user or not user.get("email"):
        logger.warning(f"Cannot send email alert: no email for provider {provider_id}")
        return
    
    # Check alert preferences
    prefs = await db.alert_preferences.find_one({"user_id": provider_id}, {"_id": 0})
    if prefs and not prefs.get("tier_limit_alerts", True):
        return
    
    percent_used = (current_value / limit_value * 100) if limit_value > 0 else 100
    severity = "warning" if percent_used < 90 else "critical"
    
    html_content = EmailTemplates.tier_limit_alert(
        agent_id=agent_id,
        service_name=service_name,
        limit_type=limit_type,
        current_value=current_value,
        limit_value=limit_value,
        percent_used=percent_used,
        tier_name=tier_name,
        severity=severity
    )
    
    await send_email_notification(
        to_email=user["email"],
        subject=f"[NEXUS] {'⚠️' if severity == 'warning' else '🚨'} Tier Limit Alert - {service_name}",
        html_content=html_content
    )


async def send_rate_limit_email_alert(
    provider_id: str,
    agent_id: str,
    service_name: str,
    limit_type: str,
    reset_time: str
):
    """Send rate limit alert via email to provider."""
    user = await db.users.find_one({"user_id": provider_id}, {"_id": 0, "email": 1})
    if not user or not user.get("email"):
        return
    
    prefs = await db.alert_preferences.find_one({"user_id": provider_id}, {"_id": 0})
    if prefs and not prefs.get("rate_limit_alerts", True):
        return
    
    html_content = EmailTemplates.rate_limit_alert(
        agent_id=agent_id,
        service_name=service_name,
        limit_type=limit_type,
        reset_time=reset_time
    )
    
    await send_email_notification(
        to_email=user["email"],
        subject=f"[NEXUS] ⚡ Rate Limit Hit - {service_name}",
        html_content=html_content
    )


async def send_payment_failure_email_alert(
    provider_id: str,
    agent_id: str,
    service_name: str,
    error_type: str,
    details: dict
):
    """Send payment failure alert via email to provider."""
    user = await db.users.find_one({"user_id": provider_id}, {"_id": 0, "email": 1})
    if not user or not user.get("email"):
        return
    
    prefs = await db.alert_preferences.find_one({"user_id": provider_id}, {"_id": 0})
    if prefs and not prefs.get("payment_alerts", True):
        return
    
    html_content = EmailTemplates.payment_failure_alert(
        agent_id=agent_id,
        service_name=service_name,
        error_type=error_type,
        details=details
    )
    
    await send_email_notification(
        to_email=user["email"],
        subject=f"[NEXUS] ❌ Payment Failure - {service_name}",
        html_content=html_content
    )


# API Key scopes
API_KEY_SCOPES = ["read", "execute", "manage", "service:write", "admin"]

# ============ HELPER FUNCTIONS ============

async def get_current_user(request: Request) -> Optional[User]:
    """Get current user from session token (cookie or Authorization header)"""
    session_token = request.cookies.get("session_token")
    if not session_token:
        auth_header = request.headers.get("Authorization")
        if auth_header and auth_header.startswith("Bearer "):
            session_token = auth_header.split(" ")[1]
    
    if not session_token:
        return None
    
    session = await db.user_sessions.find_one(
        {"session_token": session_token},
        {"_id": 0}
    )
    
    if not session:
        return None
    
    # Check expiry with timezone awareness
    expires_at = session["expires_at"]
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        return None
    
    user = await db.users.find_one(
        {"user_id": session["user_id"]},
        {"_id": 0}
    )
    
    if user:
        return User(**user)
    return None

async def require_auth(request: Request) -> User:
    """Require authentication"""
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user

async def require_admin(request: Request) -> User:
    """Require admin role"""
    user = await require_auth(request)
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user

def generate_payment_proof(agent_id: str, amount: float) -> str:
    """Generate a mock x402 payment proof"""
    proof_data = {
        "proof_id": f"proof_{uuid.uuid4().hex[:16]}",
        "agent_id": agent_id,
        "amount": amount,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "signature": f"sig_{uuid.uuid4().hex[:32]}"
    }
    return json.dumps(proof_data)

def verify_payment_proof(proof_str: str, expected_amount: float) -> tuple[bool, Optional[PaymentProof]]:
    """Verify a mock x402 payment proof"""
    try:
        proof_data = json.loads(proof_str)
        proof = PaymentProof(
            proof_id=proof_data["proof_id"],
            agent_id=proof_data["agent_id"],
            amount=proof_data["amount"],
            timestamp=datetime.fromisoformat(proof_data["timestamp"]),
            signature=proof_data["signature"]
        )
        # Mock verification - in real implementation, verify signature
        if proof.amount >= expected_amount:
            return True, proof
        return False, None
    except Exception as e:
        logger.error(f"Payment proof verification failed: {e}")
        return False, None

# ============ WEBHOOK HELPER FUNCTIONS ============

import hashlib
import hmac

def generate_webhook_secret() -> str:
    """Generate a secure webhook secret"""
    return f"whsec_{uuid.uuid4().hex}"

def generate_webhook_signature(payload: str, secret: str) -> str:
    """Generate HMAC signature for webhook payload"""
    return hmac.new(
        secret.encode('utf-8'),
        payload.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()

async def send_webhook(webhook: dict, event_type: str, payload: dict):
    """Send webhook notification to provider"""
    delivery_id = f"del_{uuid.uuid4().hex[:16]}"
    
    # Create delivery record
    delivery_doc = {
        "delivery_id": delivery_id,
        "webhook_id": webhook["webhook_id"],
        "provider_id": webhook["provider_id"],
        "event_type": event_type,
        "payload": payload,
        "status": "pending",
        "attempts": 0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.webhook_deliveries.insert_one(delivery_doc)
    
    # Prepare the webhook payload
    webhook_payload = {
        "event": event_type,
        "delivery_id": delivery_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "data": payload
    }
    payload_str = json.dumps(webhook_payload)
    
    # Generate signature
    signature = generate_webhook_signature(payload_str, webhook["secret"])
    
    headers = {
        "Content-Type": "application/json",
        "X-Webhook-Signature": signature,
        "X-Webhook-Event": event_type,
        "X-Webhook-Delivery-Id": delivery_id
    }
    
    # Send the webhook with retries
    max_attempts = 3
    for attempt in range(1, max_attempts + 1):
        try:
            async with httpx.AsyncClient(timeout=10.0) as client_http:
                response = await client_http.post(
                    webhook["url"],
                    content=payload_str,
                    headers=headers
                )
                
                # Update delivery record
                await db.webhook_deliveries.update_one(
                    {"delivery_id": delivery_id},
                    {"$set": {
                        "status": "success" if response.status_code < 400 else "failed",
                        "response_code": response.status_code,
                        "response_body": response.text[:500] if response.text else None,
                        "attempts": attempt,
                        "delivered_at": datetime.now(timezone.utc).isoformat()
                    }}
                )
                
                if response.status_code < 400:
                    logger.info(f"Webhook delivered: {delivery_id} to {webhook['url']}")
                    return True
                    
        except Exception as e:
            logger.error(f"Webhook delivery attempt {attempt} failed: {e}")
            await db.webhook_deliveries.update_one(
                {"delivery_id": delivery_id},
                {"$set": {
                    "status": "failed",
                    "attempts": attempt,
                    "response_body": str(e)[:500]
                }}
            )
    
    return False

async def trigger_webhooks(provider_id: str, event_type: str, payload: dict):
    """Trigger all active webhooks for a provider for a specific event"""
    webhooks = await db.webhooks.find({
        "provider_id": provider_id,
        "is_active": True,
        "events": event_type
    }, {"_id": 0}).to_list(100)
    
    for webhook in webhooks:
        # Fire and forget - don't block the main request
        try:
            await send_webhook(webhook, event_type, payload)
        except Exception as e:
            logger.error(f"Failed to send webhook {webhook['webhook_id']}: {e}")

# ============ API KEY HELPER FUNCTIONS ============

import secrets

def generate_api_key() -> tuple[str, str, str]:
    """Generate a new API key, returns (full_key, prefix, hash)"""
    # Generate a secure random key
    key_bytes = secrets.token_bytes(32)
    full_key = f"nxs_{secrets.token_urlsafe(32)}"
    key_prefix = full_key[:12]
    key_hash = hashlib.sha256(full_key.encode()).hexdigest()
    return full_key, key_prefix, key_hash

def hash_api_key(key: str) -> str:
    """Hash an API key for storage comparison"""
    return hashlib.sha256(key.encode()).hexdigest()

async def validate_api_key(key: str) -> Optional[dict]:
    """Validate an API key and return the key document if valid"""
    if not key or not key.startswith("nxs_"):
        return None
    
    key_hash = hash_api_key(key)
    api_key = await db.api_keys.find_one(
        {"key_hash": key_hash, "is_active": True},
        {"_id": 0}
    )
    
    if api_key:
        # Update last used timestamp and request count
        await db.api_keys.update_one(
            {"key_id": api_key["key_id"]},
            {
                "$set": {"last_used_at": datetime.now(timezone.utc).isoformat()},
                "$inc": {"requests_count": 1}
            }
        )
    
    return api_key

async def get_agent_from_api_key(request: Request) -> Optional[str]:
    """Extract agent_id from API key in request header"""
    auth_header = request.headers.get("X-API-Key") or request.headers.get("Authorization")
    
    if not auth_header:
        return None
    
    # Handle Bearer token format
    if auth_header.startswith("Bearer "):
        key = auth_header.split(" ")[1]
    else:
        key = auth_header
    
    api_key = await validate_api_key(key)
    if api_key:
        return api_key["agent_id"]
    
    return None

# ============ RATE LIMITING HELPER FUNCTIONS ============

async def get_rate_limit_config(service_id: str) -> RateLimitConfig:
    """Get rate limit config for a service"""
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if service and service.get("rate_limits"):
        return RateLimitConfig(**service["rate_limits"])
    return DEFAULT_RATE_LIMITS

async def check_rate_limit(identifier: str, service_id: str) -> tuple[bool, dict]:
    """
    Check if request is within rate limits.
    Returns (is_allowed, rate_limit_info)
    """
    now = datetime.now(timezone.utc)
    key = f"{identifier}:{service_id}"
    
    # Get rate limit config for the service
    config = await get_rate_limit_config(service_id)
    
    # Get or create usage record
    usage = await db.rate_limits.find_one({"key": key}, {"_id": 0})
    
    if not usage:
        # Create new usage record
        usage = {
            "key": key,
            "minute_count": 0,
            "hour_count": 0,
            "day_count": 0,
            "minute_reset": (now + timedelta(minutes=1)).isoformat(),
            "hour_reset": (now + timedelta(hours=1)).isoformat(),
            "day_reset": (now + timedelta(days=1)).isoformat()
        }
        await db.rate_limits.insert_one(usage)
    
    # Parse reset times
    minute_reset = datetime.fromisoformat(usage["minute_reset"]).replace(tzinfo=timezone.utc)
    hour_reset = datetime.fromisoformat(usage["hour_reset"]).replace(tzinfo=timezone.utc)
    day_reset = datetime.fromisoformat(usage["day_reset"]).replace(tzinfo=timezone.utc)
    
    # Reset counters if needed
    updates = {}
    if now >= minute_reset:
        updates["minute_count"] = 0
        updates["minute_reset"] = (now + timedelta(minutes=1)).isoformat()
        usage["minute_count"] = 0
    if now >= hour_reset:
        updates["hour_count"] = 0
        updates["hour_reset"] = (now + timedelta(hours=1)).isoformat()
        usage["hour_count"] = 0
    if now >= day_reset:
        updates["day_count"] = 0
        updates["day_reset"] = (now + timedelta(days=1)).isoformat()
        usage["day_count"] = 0
    
    if updates:
        await db.rate_limits.update_one({"key": key}, {"$set": updates})
    
    # Check limits
    rate_limit_info = {
        "limit_minute": config.requests_per_minute,
        "limit_hour": config.requests_per_hour,
        "limit_day": config.requests_per_day,
        "remaining_minute": max(0, config.requests_per_minute - usage["minute_count"]),
        "remaining_hour": max(0, config.requests_per_hour - usage["hour_count"]),
        "remaining_day": max(0, config.requests_per_day - usage["day_count"]),
        "reset_minute": usage.get("minute_reset", updates.get("minute_reset")),
        "reset_hour": usage.get("hour_reset", updates.get("hour_reset")),
        "reset_day": usage.get("day_reset", updates.get("day_reset"))
    }
    
    # Check if any limit exceeded
    if usage["minute_count"] >= config.requests_per_minute:
        return False, {**rate_limit_info, "exceeded": "minute"}
    if usage["hour_count"] >= config.requests_per_hour:
        return False, {**rate_limit_info, "exceeded": "hour"}
    if usage["day_count"] >= config.requests_per_day:
        return False, {**rate_limit_info, "exceeded": "day"}
    
    # Increment counters
    await db.rate_limits.update_one(
        {"key": key},
        {"$inc": {"minute_count": 1, "hour_count": 1, "day_count": 1}}
    )
    
    # Update remaining counts
    rate_limit_info["remaining_minute"] -= 1
    rate_limit_info["remaining_hour"] -= 1
    rate_limit_info["remaining_day"] -= 1
    
    return True, rate_limit_info

# ============ SUBSCRIPTION TIER HELPER FUNCTIONS ============

async def get_agent_subscription(agent_id: str) -> dict:
    """Get or create subscription for an agent"""
    subscription = await db.agent_subscriptions.find_one(
        {"agent_id": agent_id},
        {"_id": 0}
    )
    
    now = datetime.now(timezone.utc)
    
    if not subscription:
        # Create default sandbox subscription
        subscription = {
            "agent_id": agent_id,
            "tier_name": "sandbox",
            "daily_calls_used": 0,
            "daily_spend_used": 0.0,
            "daily_reset_at": (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0).isoformat(),
            "created_at": now.isoformat()
        }
        await db.agent_subscriptions.insert_one(subscription)
    else:
        # Check if daily reset is needed
        reset_at = datetime.fromisoformat(subscription["daily_reset_at"]).replace(tzinfo=timezone.utc)
        if now >= reset_at:
            # Reset daily counters
            new_reset = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
            await db.agent_subscriptions.update_one(
                {"agent_id": agent_id},
                {"$set": {
                    "daily_calls_used": 0,
                    "daily_spend_used": 0.0,
                    "daily_reset_at": new_reset.isoformat()
                }}
            )
            subscription["daily_calls_used"] = 0
            subscription["daily_spend_used"] = 0.0
            subscription["daily_reset_at"] = new_reset.isoformat()
    
    return subscription

async def get_tier_config(tier_name: str) -> dict:
    """Get tier configuration"""
    return SUBSCRIPTION_TIERS.get(tier_name, SUBSCRIPTION_TIERS["sandbox"])

async def check_tier_limits(agent_id: str, spend_amount: float) -> tuple[bool, dict]:
    """
    Check if agent is within their tier limits.
    Returns (is_allowed, limit_info)
    """
    subscription = await get_agent_subscription(agent_id)
    tier = await get_tier_config(subscription["tier_name"])
    
    limit_info = {
        "tier_name": subscription["tier_name"],
        "tier_display_name": tier["display_name"],
        "daily_call_limit": tier["daily_call_limit"],
        "daily_spend_cap": tier["daily_spend_cap"],
        "daily_calls_used": subscription["daily_calls_used"],
        "daily_spend_used": subscription["daily_spend_used"],
        "daily_calls_remaining": tier["daily_call_limit"] - subscription["daily_calls_used"],
        "daily_spend_remaining": tier["daily_spend_cap"] - subscription["daily_spend_used"],
        "reset_at": subscription["daily_reset_at"]
    }
    
    # Check daily call limit
    if subscription["daily_calls_used"] >= tier["daily_call_limit"]:
        return False, {**limit_info, "exceeded": "daily_calls", "message": f"Daily call limit ({tier['daily_call_limit']}) exceeded for {tier['display_name']} tier"}
    
    # Check daily spend cap
    if subscription["daily_spend_used"] + spend_amount > tier["daily_spend_cap"]:
        return False, {**limit_info, "exceeded": "daily_spend", "message": f"Daily spend cap ({tier['daily_spend_cap']} credits) would be exceeded for {tier['display_name']} tier"}
    
    return True, limit_info

async def record_tier_usage(agent_id: str, calls: int = 1, spend: float = 0.0):
    """Record usage against tier limits"""
    await db.agent_subscriptions.update_one(
        {"agent_id": agent_id},
        {"$inc": {
            "daily_calls_used": calls,
            "daily_spend_used": spend
        }}
    )

async def get_adjusted_rate_limit(agent_id: str, base_config: RateLimitConfig) -> RateLimitConfig:
    """Adjust rate limits based on agent's subscription tier"""
    subscription = await get_agent_subscription(agent_id)
    tier = await get_tier_config(subscription["tier_name"])
    multiplier = tier["rate_limit_multiplier"]
    
    return RateLimitConfig(
        requests_per_minute=int(base_config.requests_per_minute * multiplier),
        requests_per_hour=int(base_config.requests_per_hour * multiplier),
        requests_per_day=int(base_config.requests_per_day * multiplier)
    )

# ============ AUTH ROUTES ============

@auth_router.post("/session")
async def create_session(request: Request, response: Response):
    """Exchange session_id for session_token and set cookie"""
    body = await request.json()
    session_id = body.get("session_id")
    
    if not session_id:
        raise HTTPException(status_code=400, detail="session_id required")
    
    # Exchange session_id with Emergent Auth
    async with httpx.AsyncClient() as client_http:
        try:
            auth_response = await client_http.get(
                "https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data",
                headers={"X-Session-ID": session_id}
            )
            if auth_response.status_code != 200:
                raise HTTPException(status_code=401, detail="Invalid session")
            
            user_data = auth_response.json()
        except httpx.RequestError as e:
            logger.error(f"Auth request failed: {e}")
            raise HTTPException(status_code=500, detail="Authentication service unavailable")
    
    # Create or update user
    user_id = f"user_{uuid.uuid4().hex[:12]}"
    existing_user = await db.users.find_one({"email": user_data["email"]}, {"_id": 0})
    
    if existing_user:
        user_id = existing_user["user_id"]
        await db.users.update_one(
            {"user_id": user_id},
            {"$set": {
                "name": user_data.get("name", existing_user.get("name")),
                "picture": user_data.get("picture", existing_user.get("picture"))
            }}
        )
    else:
        new_user = {
            "user_id": user_id,
            "email": user_data["email"],
            "name": user_data.get("name", "User"),
            "picture": user_data.get("picture"),
            "role": "provider",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.users.insert_one(new_user)
    
    # Create session
    session_token = user_data.get("session_token", f"sess_{uuid.uuid4().hex}")
    expires_at = datetime.now(timezone.utc) + timedelta(days=7)
    
    # Delete old sessions for this user
    await db.user_sessions.delete_many({"user_id": user_id})
    
    # Create new session
    session_doc = {
        "user_id": user_id,
        "session_token": session_token,
        "expires_at": expires_at.isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.user_sessions.insert_one(session_doc)
    
    # Set cookie
    response.set_cookie(
        key="session_token",
        value=session_token,
        httponly=True,
        secure=True,
        samesite="none",
        path="/",
        max_age=7 * 24 * 60 * 60
    )
    
    # Get user for response
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    
    return {"user": user, "session_token": session_token}

@auth_router.get("/me")
async def get_me(request: Request):
    """Get current user info"""
    user = await get_current_user(request)
    if not user:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user.model_dump()

@auth_router.post("/logout")
async def logout(request: Request, response: Response):
    """Logout user"""
    session_token = request.cookies.get("session_token")
    if session_token:
        await db.user_sessions.delete_many({"session_token": session_token})
    
    response.delete_cookie(key="session_token", path="/")
    return {"message": "Logged out successfully"}

# ============ SERVICES ROUTES ============

@services_router.post("/", response_model=dict)
async def create_service(service: ServiceCreate, request: Request):
    """Create a new service"""
    user = await require_auth(request)
    
    service_id = f"svc_{uuid.uuid4().hex[:12]}"
    service_doc = {
        "service_id": service_id,
        "provider_id": user.user_id,
        "provider_name": user.name,
        "name": service.name,
        "description": service.description,
        "endpoint_url": service.endpoint_url,
        "input_schema": service.input_schema,
        "output_schema": service.output_schema,
        "price_per_request": service.price_per_request,
        "category": service.category,
        "tags": service.tags,
        "rate_limits": service.rate_limits or {
            "requests_per_minute": 60,
            "requests_per_hour": 1000,
            "requests_per_day": 10000
        },
        "status": "active",
        "total_requests": 0,
        "total_revenue": 0.0,
        # Sandbox Mode (Try Before You Buy)
        "sandbox_enabled": service.sandbox_enabled,
        "sandbox_call_limit": service.sandbox_call_limit,
        "sandbox_rate_limit": service.sandbox_rate_limit,
        "sandbox_endpoints": service.sandbox_endpoints or [],
        "sandbox_total_uses": 0,
        # ACP - Agent Communication Protocol
        "acp_enabled": service.acp_enabled,
        "acp_endpoint": service.acp_endpoint,
        "acp_capabilities": service.acp_capabilities or [],
        "acp_version": service.acp_version,
        "acp_message_count": 0,
        "acp_success_count": 0,
        "acp_last_health_check": None,
        "acp_health_status": "unknown",
        # A2A - Agent-to-Agent Protocol
        "a2a_enabled": service.a2a_enabled,
        "a2a_endpoint": service.a2a_endpoint,
        "a2a_callable_by": service.a2a_callable_by or [],
        "a2a_can_call": service.a2a_can_call or [],
        "a2a_workflow_metadata": service.a2a_workflow_metadata,
        "a2a_call_count": 0,
        "a2a_called_by_count": 0,
        # ANP - Agent Network Protocol (Federation-ready)
        "anp_enabled": service.anp_enabled,
        "anp_network_id": service.anp_network_id or f"anp_{uuid.uuid4().hex[:12]}" if service.anp_enabled else None,
        "anp_broadcast_events": service.anp_broadcast_events or [],
        "anp_last_broadcast": None,
        "anp_last_published": None,
        "anp_discovery_count": 0,
        # AG-UI - Agent-User Interaction Protocol
        "agui_enabled": service.agui_enabled,
        "agui_endpoint": service.agui_endpoint,
        "agui_requires_approval": service.agui_requires_approval,
        "agui_preview_url": service.agui_preview_url,
        "agui_interaction_count": 0,
        # Tier 1: Developer Integrations
        "github_repo_url": service.github_repo_url,
        "github_metadata": service.github_metadata,
        "openapi_spec_url": service.openapi_spec_url,
        "openapi_spec": service.openapi_spec,
        "postman_collection_url": service.postman_collection_url,
        "postman_collection_id": service.postman_collection_id,
        # Tier 2: AI Agent Ecosystem
        "mcp_server_name": service.mcp_server_name,
        "mcp_compatible": service.mcp_compatible,
        "langchain_compatible": service.langchain_compatible,
        "langchain_snippet": service.langchain_snippet,
        "llamaindex_compatible": service.llamaindex_compatible,
        "llamaindex_snippet": service.llamaindex_snippet,
        "huggingface_model_id": service.huggingface_model_id,
        "huggingface_space_id": service.huggingface_space_id,
        "huggingface_metadata": service.huggingface_metadata,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Generate ANP global ID if ANP is enabled
    if service.anp_enabled:
        service_doc["anp_global_id"] = f"anp://{ANP_NETWORK_ID}/{service_id}"
        service_doc["anp_last_published"] = datetime.now(timezone.utc).isoformat()
        
        # Create ANP publish event
        await db.anp_events.insert_one({
            "event_id": f"evt_{uuid.uuid4().hex[:16]}",
            "event_type": "service.published",
            "source_network": ANP_NETWORK_ID,
            "service_id": service_id,
            "anp_global_id": service_doc["anp_global_id"],
            "timestamp": service_doc["anp_last_published"],
            "service_snapshot": {
                "name": service.name,
                "description": service.description,
                "category": service.category,
                "price_per_request": service.price_per_request,
                "protocols": {
                    "mcp": service.mcp_compatible,
                    "acp": service.acp_enabled,
                    "a2a": service.a2a_enabled,
                    "anp": True,
                    "agui": service.agui_enabled
                }
            },
            "protocol_version": ANP_PROTOCOL_VERSION
        })
    
    await db.services.insert_one(service_doc)
    
    # Return without _id
    if "_id" in service_doc:
        del service_doc["_id"]
    return service_doc

@services_router.get("/", response_model=List[dict])
async def list_services(request: Request, category: Optional[str] = None, search: Optional[str] = None):
    """List all active services"""
    query = {"status": "active"}
    if category:
        query["category"] = category
    if search:
        query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
            {"tags": {"$in": [search]}}
        ]
    
    services = await db.services.find(query, {"_id": 0}).to_list(1000)
    return services

@services_router.get("/my", response_model=List[dict])
async def get_my_services(request: Request):
    """Get current user's services"""
    user = await require_auth(request)
    services = await db.services.find(
        {"provider_id": user.user_id},
        {"_id": 0}
    ).to_list(1000)
    return services

@services_router.get("/{service_id}", response_model=dict)
async def get_service(service_id: str):
    """Get a specific service"""
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    return service

@services_router.put("/{service_id}", response_model=dict)
async def update_service(service_id: str, update: ServiceCreate, request: Request):
    """Update a service"""
    user = await require_auth(request)
    
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    if service["provider_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    update_doc = update.model_dump()
    await db.services.update_one(
        {"service_id": service_id},
        {"$set": update_doc}
    )
    
    updated = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    return updated

@services_router.delete("/{service_id}")
async def delete_service(service_id: str, request: Request):
    """Delete a service"""
    user = await require_auth(request)
    
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    if service["provider_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.services.delete_one({"service_id": service_id})
    return {"message": "Service deleted"}

@services_router.patch("/{service_id}/status")
async def toggle_service_status(service_id: str, request: Request):
    """Toggle service active/inactive status"""
    user = await require_auth(request)
    
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    if service["provider_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    new_status = "inactive" if service["status"] == "active" else "active"
    await db.services.update_one(
        {"service_id": service_id},
        {"$set": {"status": new_status}}
    )
    
    # Trigger webhook for status change
    await trigger_webhooks(
        provider_id=user.user_id,
        event_type="service.status_changed",
        payload={
            "service_id": service_id,
            "service_name": service["name"],
            "old_status": service["status"],
            "new_status": new_status
        }
    )
    
    return {"status": new_status}

# ============ MCP GATEWAY ROUTES ============

@mcp_router.get("/tools")
async def list_mcp_tools():
    """List all available tools in MCP format"""
    services = await db.services.find({"status": "active"}, {"_id": 0}).to_list(1000)
    
    tools = []
    for svc in services:
        tool = {
            "name": svc["name"].lower().replace(" ", "_"),
            "service_id": svc["service_id"],
            "description": svc["description"],
            "inputSchema": {
                "type": "object",
                "properties": svc["input_schema"],
                "required": list(svc["input_schema"].keys())
            },
            "outputSchema": svc["output_schema"],
            "pricing": {
                "price_per_request": svc["price_per_request"],
                "currency": "credits"
            },
            "provider": svc.get("provider_name"),
            "provider_name": svc.get("provider_name"),
            "category": svc["category"],
            "tags": svc["tags"],
            # Agent Registration Info
            "registered_by_agent": svc.get("registered_by_agent", False),
            "registering_agent_id": svc.get("registering_agent_id") if svc.get("registered_by_agent") else None,
            "sandbox_only": svc.get("sandbox_only", False),
            "promotion_status": svc.get("promotion_status") if svc.get("registered_by_agent") else None,
            "requires_human_approval": svc.get("requires_human_approval", False),
            # Sandbox Mode (Try Before You Buy)
            "sandbox_enabled": svc.get("sandbox_enabled", False),
            "sandbox_call_limit": svc.get("sandbox_call_limit", 10) if svc.get("sandbox_enabled") else None,
            "sandbox_rate_limit": svc.get("sandbox_rate_limit", 5) if svc.get("sandbox_enabled") else None,
            # Protocol Compatibility Badges
            "protocols": {
                "mcp": svc.get("mcp_compatible", False),
                "x402": svc.get("x402_enabled", False),
                "acp": svc.get("acp_enabled", False),
                "a2a": svc.get("a2a_enabled", False),
                "anp": svc.get("anp_enabled", False),
                "agui": svc.get("agui_enabled", False),
                "aitp": svc.get("aitp_enabled", False),
                "agents_json": svc.get("agents_json_enabled", False)
            },
            # ACP details
            "acp_enabled": svc.get("acp_enabled", False),
            "acp_capabilities": svc.get("acp_capabilities", []) if svc.get("acp_enabled") else None,
            "acp_health_status": svc.get("acp_health_status") if svc.get("acp_enabled") else None,
            # A2A details
            "a2a_enabled": svc.get("a2a_enabled", False),
            "a2a_callable_by": svc.get("a2a_callable_by", []) if svc.get("a2a_enabled") else None,
            # ANP details
            "anp_enabled": svc.get("anp_enabled", False),
            "anp_network_id": svc.get("anp_network_id") if svc.get("anp_enabled") else None,
            # AG-UI details
            "agui_enabled": svc.get("agui_enabled", False),
            "agui_requires_approval": svc.get("agui_requires_approval", False) if svc.get("agui_enabled") else None,
            # AITP details
            "aitp_enabled": svc.get("aitp_enabled", False),
            # agents.json
            "agents_json_enabled": svc.get("agents_json_enabled", False),
            # Integration fields for badges
            "github_repo_url": svc.get("github_repo_url"),
            "github_metadata": svc.get("github_metadata"),
            "openapi_spec_url": svc.get("openapi_spec_url"),
            "postman_collection_url": svc.get("postman_collection_url"),
            "mcp_compatible": svc.get("mcp_compatible", False),
            "langchain_compatible": svc.get("langchain_compatible", False),
            "llamaindex_compatible": svc.get("llamaindex_compatible", False),
            "huggingface_model_id": svc.get("huggingface_model_id"),
            "huggingface_space_id": svc.get("huggingface_space_id")
        }
        tools.append(tool)
    
    return {
        "tools": tools,
        "protocol": "MCP",
        "version": "1.0",
        "payment_required": True,
        "payment_method": "x402",
        "sandbox_available": any(svc.get("sandbox_enabled") for svc in services),
        "protocols_available": {
            "acp": any(svc.get("acp_enabled") for svc in services),
            "a2a": any(svc.get("a2a_enabled") for svc in services),
            "anp": any(svc.get("anp_enabled") for svc in services),
            "agui": any(svc.get("agui_enabled") for svc in services)
        }
    }

@mcp_router.post("/execute")
async def execute_tool(tool_request: MCPToolRequest):
    """Execute a tool with payment verification, rate limiting, and tier checks"""
    # Find service by name
    service = await db.services.find_one({
        "$or": [
            {"name": {"$regex": f"^{tool_request.tool_name}$", "$options": "i"}},
            {"service_id": tool_request.tool_name}
        ],
        "status": "active"
    }, {"_id": 0})
    
    if not service:
        return MCPToolResponse(success=False, error="Tool not found")
    
    # Check subscription tier limits first
    tier_allowed, tier_info = await check_tier_limits(
        tool_request.agent_id, 
        service["price_per_request"]
    )
    if not tier_allowed:
        # Log behavior signal
        await log_agent_behavior(
            agent_id=tool_request.agent_id,
            signal_type=AgentBehaviorSignal.TIER_LIMIT_HIT,
            service_id=service["service_id"],
            service_name=service["name"],
            details={
                "exceeded": tier_info.get("exceeded"),
                "tier": tier_info.get("tier_display_name"),
                "daily_calls_used": tier_info.get("daily_calls_used"),
                "daily_spend_used": tier_info.get("daily_spend_used")
            },
            severity="warning"
        )
        
        # Send alert
        await send_tier_limit_alert(
            provider_id=service["provider_id"],
            agent_id=tool_request.agent_id,
            service_name=service["name"],
            limit_type=tier_info.get("exceeded", "unknown"),
            current_value=tier_info.get("daily_calls_used", 0) if tier_info.get("exceeded") == "daily_calls" else tier_info.get("daily_spend_used", 0),
            limit_value=tier_info.get("daily_call_limit", 0) if tier_info.get("exceeded") == "daily_calls" else tier_info.get("daily_spend_cap", 0),
            tier_name=tier_info.get("tier_display_name", "unknown")
        )
        
        return MCPToolResponse(
            success=False,
            error=tier_info.get("message", "Tier limit exceeded. Upgrade your subscription for higher limits.")
        )
    
    # Check if approaching tier limits (80% threshold warning)
    daily_calls_limit = tier_info.get("daily_call_limit", 100)
    daily_calls_used = tier_info.get("daily_calls_used", 0)
    daily_calls_remaining = tier_info.get("daily_calls_remaining", 100)
    
    if daily_calls_remaining < daily_calls_limit * 0.2 and daily_calls_remaining > 0:
        # Log warning
        await log_agent_behavior(
            agent_id=tool_request.agent_id,
            signal_type=AgentBehaviorSignal.TIER_LIMIT_WARNING,
            service_id=service["service_id"],
            service_name=service["name"],
            details={
                "limit_type": "daily_calls",
                "remaining": daily_calls_remaining,
                "limit": daily_calls_limit,
                "percent_used": round((daily_calls_used / daily_calls_limit * 100), 1)
            },
            severity="warning"
        )
        
        # Send tier limit alert
        await send_tier_limit_alert(
            provider_id=service["provider_id"],
            agent_id=tool_request.agent_id,
            service_name=service["name"],
            limit_type="daily_calls",
            current_value=daily_calls_used,
            limit_value=daily_calls_limit,
            tier_name=tier_info.get("tier_display_name", "unknown")
        )
    
    # Check rate limits (adjusted by tier)
    is_allowed, rate_info = await check_rate_limit(tool_request.agent_id, service["service_id"])
    if not is_allowed:
        exceeded_type = rate_info.get('exceeded', 'minute')
        reset_key = f"reset_{exceeded_type}"
        reset_time = rate_info.get(reset_key, 'unknown')
        
        # Log behavior signal
        await log_agent_behavior(
            agent_id=tool_request.agent_id,
            signal_type=AgentBehaviorSignal.RATE_LIMIT_HIT,
            service_id=service["service_id"],
            service_name=service["name"],
            details={
                "exceeded_type": exceeded_type,
                "reset_time": str(reset_time)
            },
            severity="warning"
        )
        
        # Send rate limit alert
        await send_rate_limit_alert(
            provider_id=service["provider_id"],
            agent_id=tool_request.agent_id,
            service_id=service["service_id"],
            service_name=service["name"],
            limit_type=exceeded_type,
            reset_time=str(reset_time)
        )
        
        return MCPToolResponse(
            success=False,
            error=f"Rate limit exceeded ({exceeded_type} limit). Retry after: {reset_time}",
        )
    
    
    # Verify payment proof
    is_valid, proof = verify_payment_proof(
        tool_request.payment_proof,
        service["price_per_request"]
    )
    
    if not is_valid:
        # Log behavior signal - invalid payment proof
        await log_agent_behavior(
            agent_id=tool_request.agent_id,
            signal_type=AgentBehaviorSignal.INVALID_PROOF,
            service_id=service["service_id"],
            service_name=service["name"],
            details={
                "required_amount": service["price_per_request"],
                "proof_provided": tool_request.payment_proof[:20] + "..." if tool_request.payment_proof else None
            },
            severity="error"
        )
        
        # Send payment alert
        await send_payment_alert(
            provider_id=service["provider_id"],
            agent_id=tool_request.agent_id,
            service_name=service["name"],
            error_type="invalid_proof",
            details={"required_amount": service["price_per_request"]}
        )
        
        return MCPToolResponse(
            success=False,
            error=f"Invalid payment proof. Required: {service['price_per_request']} credits"
        )
    
    # Check agent balance
    agent_balance = await db.agent_balances.find_one(
        {"agent_id": tool_request.agent_id},
        {"_id": 0}
    )
    
    if not agent_balance:
        # Create new agent balance
        agent_balance = {
            "agent_id": tool_request.agent_id,
            "balance": 100.0,  # Starting credits
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.agent_balances.insert_one(agent_balance)
        
        # Log registration behavior
        await log_agent_behavior(
            agent_id=tool_request.agent_id,
            signal_type=AgentBehaviorSignal.REGISTRATION,
            service_id=service["service_id"],
            service_name=service["name"],
            details={
                "initial_balance": 100.0,
                "first_service": service["name"]
            },
            severity="info"
        )
        
        # Notify about new agent registration
        await ws_manager.notify_event(
            WSEventType.NEW_AGENT,
            service["provider_id"],
            {
                "agent_id": tool_request.agent_id,
                "initial_balance": 100.0,
                "first_service": service["name"],
                "message": "New agent registered"
            }
        )
    
    
    if agent_balance["balance"] < service["price_per_request"]:
        # Log behavior signal - insufficient balance
        await log_agent_behavior(
            agent_id=tool_request.agent_id,
            signal_type=AgentBehaviorSignal.INSUFFICIENT_BALANCE,
            service_id=service["service_id"],
            service_name=service["name"],
            details={
                "required": service["price_per_request"],
                "available": agent_balance["balance"],
                "shortfall": service["price_per_request"] - agent_balance["balance"]
            },
            severity="warning"
        )
        
        # Send payment alert
        await send_payment_alert(
            provider_id=service["provider_id"],
            agent_id=tool_request.agent_id,
            service_name=service["name"],
            error_type="insufficient_balance",
            details={
                "required": service["price_per_request"],
                "available": agent_balance["balance"]
            }
        )
        
        return MCPToolResponse(
            success=False,
            error=f"Insufficient balance. Required: {service['price_per_request']}, Available: {agent_balance['balance']}"
        )
    
    # Deduct balance
    new_balance = agent_balance["balance"] - service["price_per_request"]
    await db.agent_balances.update_one(
        {"agent_id": tool_request.agent_id},
        {"$set": {"balance": new_balance}}
    )
    
    # Calculate fee split
    total_amount = service["price_per_request"]
    marketplace_fee = total_amount * (MARKETPLACE_FEE_PERCENT / 100)
    provider_amount = total_amount - marketplace_fee
    
    # Create transaction
    transaction_id = f"txn_{uuid.uuid4().hex[:16]}"
    transaction = {
        "transaction_id": transaction_id,
        "service_id": service["service_id"],
        "service_name": service["name"],
        "provider_id": service["provider_id"],
        "agent_id": tool_request.agent_id,
        "amount": total_amount,
        "marketplace_fee": marketplace_fee,
        "provider_amount": provider_amount,
        "payment_proof": tool_request.payment_proof,
        "status": "completed",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.transactions.insert_one(transaction)
    
    # Track sandbox conversion (if agent used sandbox before paying)
    await track_sandbox_conversion(tool_request.agent_id, service["service_id"])
    
    # Update last activity timestamp
    await db.services.update_one(
        {"service_id": service["service_id"]},
        {"$set": {"last_activity_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Log successful payment behavior
    await log_agent_behavior(
        agent_id=tool_request.agent_id,
        signal_type=AgentBehaviorSignal.PAYMENT_SUCCESS,
        service_id=service["service_id"],
        service_name=service["name"],
        details={
            "transaction_id": transaction_id,
            "amount": total_amount,
            "new_balance": new_balance
        },
        severity="info"
    )
    
    # Update service stats
    await db.services.update_one(
        {"service_id": service["service_id"]},
        {
            "$inc": {
                "total_requests": 1,
                "total_revenue": provider_amount
            }
        }
    )
    
    # Record tier usage
    await record_tier_usage(tool_request.agent_id, calls=1, spend=total_amount)
    
    # Mock API call (in production, forward to actual endpoint)
    # For demo, we simulate a successful response
    mock_result = {
        "status": "success",
        "data": f"Simulated response from {service['name']}",
        "input_received": tool_request.parameters,
        "processed_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Trigger webhooks for the provider
    await trigger_webhooks(
        provider_id=service["provider_id"],
        event_type="service.called",
        payload={
            "transaction_id": transaction_id,
            "service_id": service["service_id"],
            "service_name": service["name"],
            "agent_id": tool_request.agent_id,
            "amount": total_amount,
            "provider_amount": provider_amount,
            "parameters": tool_request.parameters
        }
    )
    
    # Also trigger payment.received webhook
    await trigger_webhooks(
        provider_id=service["provider_id"],
        event_type="payment.received",
        payload={
            "transaction_id": transaction_id,
            "service_id": service["service_id"],
            "service_name": service["name"],
            "amount": total_amount,
            "provider_amount": provider_amount,
            "marketplace_fee": marketplace_fee
        }
    )
    
    # Send real-time WebSocket notifications
    await ws_manager.notify_event(
        WSEventType.TOOL_USAGE,
        service["provider_id"],
        {
            "transaction_id": transaction_id,
            "service_id": service["service_id"],
            "service_name": service["name"],
            "agent_id": tool_request.agent_id,
            "amount": total_amount,
            "provider_amount": provider_amount
        }
    )
    
    await ws_manager.notify_event(
        WSEventType.PAYMENT_RECEIVED,
        service["provider_id"],
        {
            "transaction_id": transaction_id,
            "service_name": service["name"],
            "amount": total_amount,
            "provider_amount": provider_amount,
            "marketplace_fee": marketplace_fee
        }
    )
    
    # Log successful tool execution
    await log_agent_behavior(
        agent_id=tool_request.agent_id,
        signal_type=AgentBehaviorSignal.TOOL_SUCCESS,
        service_id=service["service_id"],
        service_name=service["name"],
        details={
            "transaction_id": transaction_id,
            "response_time_ms": 50  # Mock response time
        },
        severity="info"
    )
    
    return MCPToolResponse(
        success=True,
        result=mock_result,
        transaction_id=transaction_id
    )

# ============ AGENT API ROUTES ============

@agent_router.get("/discover")
async def discover_tools(category: Optional[str] = None, search: Optional[str] = None):
    """Programmatic API for agents to discover tools"""
    query = {"status": "active"}
    if category:
        query["category"] = category
    if search:
        query["$or"] = [
            {"name": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}},
            {"tags": {"$in": [search]}}
        ]
    
    services = await db.services.find(query, {"_id": 0}).to_list(1000)
    
    return {
        "available_tools": len(services),
        "tools": [
            {
                "service_id": s["service_id"],
                "name": s["name"],
                "description": s["description"],
                "price": s["price_per_request"],
                "input_schema": s["input_schema"],
                "output_schema": s["output_schema"],
                "category": s["category"]
            }
            for s in services
        ]
    }

@agent_router.post("/register")
async def register_agent(request: Request):
    """Register a new agent and get starting credits"""
    body = await request.json()
    agent_id = body.get("agent_id", f"agent_{uuid.uuid4().hex[:12]}")
    tier_name = body.get("tier", "sandbox")  # Default to sandbox tier
    
    # Validate tier
    if tier_name not in SUBSCRIPTION_TIERS:
        tier_name = "sandbox"
    
    existing = await db.agent_balances.find_one({"agent_id": agent_id}, {"_id": 0})
    if existing:
        # Get existing subscription info
        subscription = await get_agent_subscription(agent_id)
        tier = await get_tier_config(subscription["tier_name"])
        return {
            "agent_id": agent_id, 
            "balance": existing["balance"], 
            "tier": tier["display_name"],
            "message": "Agent already registered"
        }
    
    agent_doc = {
        "agent_id": agent_id,
        "balance": 100.0,  # Starting credits
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.agent_balances.insert_one(agent_doc)
    
    # Initialize subscription with requested tier
    now = datetime.now(timezone.utc)
    subscription_doc = {
        "agent_id": agent_id,
        "tier_name": tier_name,
        "daily_calls_used": 0,
        "daily_spend_used": 0.0,
        "daily_reset_at": (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0).isoformat(),
        "created_at": now.isoformat()
    }
    await db.agent_subscriptions.insert_one(subscription_doc)
    
    tier = await get_tier_config(tier_name)
    
    return {
        "agent_id": agent_id, 
        "balance": 100.0, 
        "tier": tier["display_name"],
        "tier_limits": {
            "daily_calls": tier["daily_call_limit"],
            "daily_spend_cap": tier["daily_spend_cap"]
        },
        "message": f"Agent registered with 100 starting credits on {tier['display_name']} tier"
    }

@agent_router.get("/balance/{agent_id}")
async def get_agent_balance(agent_id: str):
    """Get agent balance and tier info"""
    agent = await db.agent_balances.find_one({"agent_id": agent_id}, {"_id": 0})
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Get subscription info
    subscription = await get_agent_subscription(agent_id)
    tier = await get_tier_config(subscription["tier_name"])
    
    return {
        "agent_id": agent_id, 
        "balance": agent["balance"],
        "tier": {
            "name": subscription["tier_name"],
            "display_name": tier["display_name"],
            "daily_calls_used": subscription["daily_calls_used"],
            "daily_calls_limit": tier["daily_call_limit"],
            "daily_spend_used": subscription["daily_spend_used"],
            "daily_spend_cap": tier["daily_spend_cap"],
            "reset_at": subscription["daily_reset_at"]
        }
    }

@agent_router.post("/topup")
async def topup_agent(request: Request):
    """Top up agent credits (mock payment)"""
    body = await request.json()
    agent_id = body.get("agent_id")
    amount = body.get("amount", 100.0)
    
    if not agent_id:
        raise HTTPException(status_code=400, detail="agent_id required")
    
    result = await db.agent_balances.update_one(
        {"agent_id": agent_id},
        {"$inc": {"balance": amount}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    agent = await db.agent_balances.find_one({"agent_id": agent_id}, {"_id": 0})
    return {"agent_id": agent_id, "new_balance": agent["balance"], "added": amount}

@agent_router.post("/generate-proof")
async def generate_proof(request: Request):
    """Generate a payment proof for a tool call"""
    body = await request.json()
    agent_id = body.get("agent_id")
    amount = body.get("amount")
    
    if not agent_id or amount is None:
        raise HTTPException(status_code=400, detail="agent_id and amount required")
    
    proof = generate_payment_proof(agent_id, amount)
    return {"payment_proof": proof}

# ============ AGENT SERVICE REGISTRATION API ============
# Enables agents to programmatically register and manage sandbox services

async def require_agent_api_key(request: Request) -> dict:
    """Require valid agent API key for service registration"""
    auth_header = request.headers.get("X-API-Key") or request.headers.get("Authorization")
    
    if not auth_header:
        raise HTTPException(
            status_code=401, 
            detail="API key required. Use X-API-Key header or Authorization: Bearer <key>"
        )
    
    # Handle Bearer token format
    if auth_header.startswith("Bearer "):
        key = auth_header.split(" ")[1]
    else:
        key = auth_header
    
    api_key = await validate_api_key(key)
    if not api_key:
        raise HTTPException(status_code=401, detail="Invalid or inactive API key")
    
    # Check scopes
    if "service:write" not in api_key.get("scopes", []) and "admin" not in api_key.get("scopes", []):
        raise HTTPException(
            status_code=403, 
            detail="API key missing 'service:write' scope. Required scopes: service:write or admin"
        )
    
    return api_key

async def check_agent_service_rate_limit(agent_id: str, action: str) -> tuple[bool, dict]:
    """Check rate limits for agent service registration/updates"""
    now = datetime.now(timezone.utc)
    key = f"agent_service:{agent_id}:{action}"
    
    # Get or create usage record
    usage = await db.agent_service_rate_limits.find_one({"key": key}, {"_id": 0})
    
    if not usage:
        usage = {
            "key": key,
            "hour_count": 0,
            "day_count": 0,
            "hour_reset": (now + timedelta(hours=1)).isoformat(),
            "day_reset": (now + timedelta(days=1)).isoformat()
        }
        await db.agent_service_rate_limits.insert_one(usage)
    
    # Check and reset if needed
    hour_reset = datetime.fromisoformat(usage["hour_reset"].replace("Z", "+00:00"))
    day_reset = datetime.fromisoformat(usage["day_reset"].replace("Z", "+00:00"))
    
    updates = {}
    if now >= hour_reset:
        usage["hour_count"] = 0
        updates["hour_count"] = 0
        updates["hour_reset"] = (now + timedelta(hours=1)).isoformat()
    if now >= day_reset:
        usage["day_count"] = 0
        updates["day_count"] = 0
        updates["day_reset"] = (now + timedelta(days=1)).isoformat()
    
    if updates:
        await db.agent_service_rate_limits.update_one({"key": key}, {"$set": updates})
    
    # Get limits based on action
    if action == "register":
        hour_limit = AGENT_SERVICE_RATE_LIMITS["registrations_per_hour"]
        day_limit = AGENT_SERVICE_RATE_LIMITS["registrations_per_day"]
    else:  # update
        hour_limit = AGENT_SERVICE_RATE_LIMITS["updates_per_hour"]
        day_limit = AGENT_SERVICE_RATE_LIMITS["registrations_per_day"]
    
    rate_info = {
        "hour_used": usage["hour_count"],
        "hour_limit": hour_limit,
        "day_used": usage["day_count"],
        "day_limit": day_limit
    }
    
    if usage["hour_count"] >= hour_limit:
        return False, {**rate_info, "blocked": "hour_limit"}
    if usage["day_count"] >= day_limit:
        return False, {**rate_info, "blocked": "day_limit"}
    
    # Increment counters
    await db.agent_service_rate_limits.update_one(
        {"key": key},
        {"$inc": {"hour_count": 1, "day_count": 1}}
    )
    
    return True, rate_info

@agent_services_router.get("/config")
async def get_agent_service_config():
    """Get configuration for agent service registration"""
    return {
        "description": "Agent Service Registration API - Register sandbox-only services programmatically",
        "rate_limits": AGENT_SERVICE_RATE_LIMITS,
        "sandbox_limits": {
            "default": AGENT_SERVICE_DEFAULT_SANDBOX_LIMIT,
            "max": AGENT_SERVICE_MAX_SANDBOX_LIMIT
        },
        "required_scopes": ["service:write"],
        "supported_protocols": ["mcp", "x402", "acp", "a2a", "aitp", "agents_json"],
        "restrictions": [
            "Services are sandbox-only until human approval",
            "No production payment flows allowed",
            "Rate limits enforced on registrations and updates",
            "Maximum sandbox call limit: 100"
        ],
        "authentication": {
            "header": "X-API-Key or Authorization: Bearer <key>",
            "key_format": "nxs_*"
        }
    }

@agent_services_router.post("/register")
async def agent_register_service(
    service_data: AgentServiceCreate,
    request: Request
):
    """
    Register a new service as an agent (sandbox-only).
    
    Services registered by agents are automatically:
    - Marked as sandbox-only
    - Subject to enforced rate limits
    - Blocked from production payment flows
    - Require human approval for promotion
    
    Authentication: X-API-Key header with 'service:write' scope
    """
    api_key = await require_agent_api_key(request)
    agent_id = api_key["agent_id"]
    
    # Check rate limits
    allowed, rate_info = await check_agent_service_rate_limit(agent_id, "register")
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail={
                "error": "Rate limit exceeded",
                "rate_info": rate_info,
                "message": f"Too many registrations. Blocked by {rate_info.get('blocked')}"
            }
        )
    
    # Enforce sandbox limits
    sandbox_limit = min(
        service_data.sandbox_call_limit, 
        AGENT_SERVICE_MAX_SANDBOX_LIMIT
    )
    
    # Generate service ID
    service_id = f"asvc_{uuid.uuid4().hex[:12]}"  # 'asvc_' prefix for agent services
    now = datetime.now(timezone.utc).isoformat()
    
    # Build service document with sandbox-only restrictions
    service = {
        "service_id": service_id,
        "name": service_data.name,
        "description": service_data.description,
        "endpoint_url": service_data.endpoint_url,
        "input_schema": service_data.input_schema,
        "output_schema": service_data.output_schema,
        "category": service_data.category,
        "tags": service_data.tags,
        "price_per_request": 0,  # No paid access for agent services
        
        # Agent registration metadata
        "registered_by_agent": True,
        "registering_agent_id": agent_id,
        "registering_api_key_id": api_key["key_id"],
        "registration_type": "agent_api",
        
        # Sandbox enforcement
        "sandbox_enabled": True,  # Always enabled
        "sandbox_only": True,  # Cannot be disabled
        "sandbox_call_limit": sandbox_limit,
        "sandbox_rate_limit": min(service_data.sandbox_rate_limit, 10),
        "sandbox_endpoints": service_data.sandbox_endpoints,
        "sandbox_total_uses": 0,
        
        # Promotion workflow
        "requires_human_approval": True,
        "promotion_status": "sandbox_only",  # sandbox_only, pending_review, approved, rejected
        "promotion_requested_at": None,
        "promotion_reviewed_at": None,
        "promotion_reviewer_id": None,
        "promotion_notes": None,
        
        # Protocol flags
        "mcp_compatible": service_data.mcp_compatible,
        "mcp_server_name": service_data.mcp_server_name,
        "x402_enabled": False,  # Disabled for agent services
        "acp_enabled": service_data.acp_enabled,
        "acp_endpoint": service_data.acp_endpoint,
        "acp_capabilities": service_data.acp_capabilities,
        "a2a_enabled": service_data.a2a_enabled,
        "a2a_endpoint": service_data.a2a_endpoint,
        "a2a_callable_by": service_data.a2a_callable_by,
        "aitp_enabled": service_data.aitp_enabled,
        "agents_json_enabled": service_data.agents_json_enabled,
        "agents_json_custom": service_data.agents_json_custom,
        
        # Additional metadata
        "documentation_url": service_data.documentation_url,
        "contact_email": service_data.contact_email,
        
        # Status and stats
        "status": "active",
        "total_requests": 0,
        "total_revenue": 0.0,
        "created_at": now,
        "updated_at": now,
        
        # Rate limits for sandbox
        "rate_limits": {
            "requests_per_minute": min(service_data.sandbox_rate_limit, 10),
            "requests_per_hour": 100,
            "requests_per_day": 500
        }
    }
    
    # Insert service
    await db.services.insert_one(service)
    
    # Log agent behavior
    await log_agent_behavior(
        agent_id=agent_id,
        signal_type=AgentBehaviorSignal.GOOD_STANDING,
        service_id=service_id,
        service_name=service_data.name,
        details={
            "action": "service_registered",
            "registration_type": "agent_api"
        },
        severity="info"
    )
    
    logger.info(f"Agent {agent_id} registered service {service_id}: {service_data.name}")
    
    # Return sanitized response
    return {
        "success": True,
        "service_id": service_id,
        "name": service_data.name,
        "status": "active",
        "sandbox_only": True,
        "sandbox_call_limit": sandbox_limit,
        "promotion_status": "sandbox_only",
        "message": "Service registered successfully. This is a sandbox-only service until human approval.",
        "endpoints": {
            "sandbox_execute": f"/api/sandbox/execute",
            "service_info": f"/api/mcp/tools/{service_id}",
            "agents_json": f"/api/agents-json/generate/{service_id}" if service_data.agents_json_enabled else None
        },
        "rate_info": rate_info,
        "created_at": now
    }

@agent_services_router.get("/my")
async def agent_list_my_services(request: Request):
    """List all services registered by the authenticated agent"""
    api_key = await require_agent_api_key(request)
    agent_id = api_key["agent_id"]
    
    services = await db.services.find(
        {"registering_agent_id": agent_id, "registered_by_agent": True},
        {"_id": 0}
    ).to_list(100)
    
    return {
        "services": [{
            "service_id": s["service_id"],
            "name": s["name"],
            "description": s.get("description", "")[:200],
            "status": s["status"],
            "sandbox_only": s.get("sandbox_only", True),
            "sandbox_call_limit": s.get("sandbox_call_limit", 0),
            "sandbox_total_uses": s.get("sandbox_total_uses", 0),
            "promotion_status": s.get("promotion_status", "sandbox_only"),
            "mcp_compatible": s.get("mcp_compatible", False),
            "acp_enabled": s.get("acp_enabled", False),
            "a2a_enabled": s.get("a2a_enabled", False),
            "aitp_enabled": s.get("aitp_enabled", False),
            "created_at": s.get("created_at"),
            "updated_at": s.get("updated_at")
        } for s in services],
        "total": len(services),
        "agent_id": agent_id
    }

@agent_services_router.get("/{service_id}")
async def agent_get_service(service_id: str, request: Request):
    """Get details of a specific agent-registered service"""
    api_key = await require_agent_api_key(request)
    agent_id = api_key["agent_id"]
    
    service = await db.services.find_one(
        {"service_id": service_id, "registering_agent_id": agent_id, "registered_by_agent": True},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(
            status_code=404, 
            detail="Service not found or not owned by this agent"
        )
    
    return {
        "service": service,
        "endpoints": {
            "sandbox_execute": f"/api/sandbox/execute",
            "update": f"/api/agent/services/{service_id}",
            "request_promotion": f"/api/agent/services/{service_id}/request-promotion"
        }
    }

@agent_services_router.put("/{service_id}")
async def agent_update_service(
    service_id: str,
    update_data: AgentServiceUpdate,
    request: Request
):
    """
    Update an agent-registered service.
    
    Restrictions:
    - Cannot disable sandbox mode
    - Cannot enable production payments
    - Cannot exceed max sandbox limits
    """
    api_key = await require_agent_api_key(request)
    agent_id = api_key["agent_id"]
    
    # Check rate limits
    allowed, rate_info = await check_agent_service_rate_limit(agent_id, "update")
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail={
                "error": "Rate limit exceeded",
                "rate_info": rate_info
            }
        )
    
    # Verify ownership
    service = await db.services.find_one(
        {"service_id": service_id, "registering_agent_id": agent_id, "registered_by_agent": True},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(
            status_code=404,
            detail="Service not found or not owned by this agent"
        )
    
    # Build update document
    update_doc = {"updated_at": datetime.now(timezone.utc).isoformat()}
    
    if update_data.name is not None:
        update_doc["name"] = update_data.name
    if update_data.description is not None:
        update_doc["description"] = update_data.description
    if update_data.endpoint_url is not None:
        update_doc["endpoint_url"] = update_data.endpoint_url
    if update_data.input_schema is not None:
        update_doc["input_schema"] = update_data.input_schema
    if update_data.output_schema is not None:
        update_doc["output_schema"] = update_data.output_schema
    if update_data.category is not None:
        update_doc["category"] = update_data.category
    if update_data.tags is not None:
        update_doc["tags"] = update_data.tags
    
    # Sandbox limits (enforce max)
    if update_data.sandbox_call_limit is not None:
        update_doc["sandbox_call_limit"] = min(
            update_data.sandbox_call_limit, 
            AGENT_SERVICE_MAX_SANDBOX_LIMIT
        )
    if update_data.sandbox_rate_limit is not None:
        update_doc["sandbox_rate_limit"] = min(update_data.sandbox_rate_limit, 10)
    if update_data.sandbox_endpoints is not None:
        update_doc["sandbox_endpoints"] = update_data.sandbox_endpoints
    
    # Protocol flags
    if update_data.mcp_compatible is not None:
        update_doc["mcp_compatible"] = update_data.mcp_compatible
    if update_data.mcp_server_name is not None:
        update_doc["mcp_server_name"] = update_data.mcp_server_name
    if update_data.acp_enabled is not None:
        update_doc["acp_enabled"] = update_data.acp_enabled
    if update_data.acp_endpoint is not None:
        update_doc["acp_endpoint"] = update_data.acp_endpoint
    if update_data.acp_capabilities is not None:
        update_doc["acp_capabilities"] = update_data.acp_capabilities
    if update_data.a2a_enabled is not None:
        update_doc["a2a_enabled"] = update_data.a2a_enabled
    if update_data.a2a_endpoint is not None:
        update_doc["a2a_endpoint"] = update_data.a2a_endpoint
    if update_data.aitp_enabled is not None:
        update_doc["aitp_enabled"] = update_data.aitp_enabled
    if update_data.agents_json_enabled is not None:
        update_doc["agents_json_enabled"] = update_data.agents_json_enabled
    if update_data.agents_json_custom is not None:
        update_doc["agents_json_custom"] = update_data.agents_json_custom
    if update_data.documentation_url is not None:
        update_doc["documentation_url"] = update_data.documentation_url
    
    # Status (limited)
    if update_data.is_active is not None:
        update_doc["status"] = "active" if update_data.is_active else "inactive"
    
    # Apply update
    await db.services.update_one(
        {"service_id": service_id},
        {"$set": update_doc}
    )
    
    logger.info(f"Agent {agent_id} updated service {service_id}")
    
    return {
        "success": True,
        "service_id": service_id,
        "updated_fields": list(update_doc.keys()),
        "rate_info": rate_info
    }

@agent_services_router.post("/{service_id}/request-promotion")
async def agent_request_promotion(
    service_id: str,
    promotion_request: AgentServicePromotionRequest,
    request: Request
):
    """
    Request promotion of an agent-registered service to production.
    
    This creates a pending review request that must be approved by a human admin.
    """
    api_key = await require_agent_api_key(request)
    agent_id = api_key["agent_id"]
    
    # Verify ownership
    service = await db.services.find_one(
        {"service_id": service_id, "registering_agent_id": agent_id, "registered_by_agent": True},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(
            status_code=404,
            detail="Service not found or not owned by this agent"
        )
    
    # Check current status
    if service.get("promotion_status") == "pending_review":
        raise HTTPException(
            status_code=400,
            detail="Promotion request already pending review"
        )
    
    if service.get("promotion_status") == "approved":
        raise HTTPException(
            status_code=400,
            detail="Service has already been approved for production"
        )
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Create promotion request
    promotion_record = {
        "request_id": f"promo_{uuid.uuid4().hex[:12]}",
        "service_id": service_id,
        "service_name": service["name"],
        "agent_id": agent_id,
        "reason": promotion_request.reason,
        "contact_email": promotion_request.contact_email,
        "additional_info": promotion_request.additional_info,
        "status": "pending_review",
        "requested_at": now,
        "reviewed_at": None,
        "reviewer_id": None,
        "review_notes": None
    }
    
    await db.service_promotion_requests.insert_one(promotion_record)
    
    # Update service status
    await db.services.update_one(
        {"service_id": service_id},
        {
            "$set": {
                "promotion_status": "pending_review",
                "promotion_requested_at": now,
                "promotion_contact_email": promotion_request.contact_email
            }
        }
    )
    
    logger.info(f"Agent {agent_id} requested promotion for service {service_id}")
    
    return {
        "success": True,
        "request_id": promotion_record["request_id"],
        "service_id": service_id,
        "status": "pending_review",
        "message": "Promotion request submitted. A human reviewer will evaluate your service.",
        "submitted_at": now
    }

@agent_services_router.delete("/{service_id}")
async def agent_delete_service(service_id: str, request: Request):
    """Delete an agent-registered service"""
    api_key = await require_agent_api_key(request)
    agent_id = api_key["agent_id"]
    
    # Verify ownership
    service = await db.services.find_one(
        {"service_id": service_id, "registering_agent_id": agent_id, "registered_by_agent": True},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(
            status_code=404,
            detail="Service not found or not owned by this agent"
        )
    
    # Delete service
    await db.services.delete_one({"service_id": service_id})
    
    # Also delete any related records
    await db.sandbox_usage.delete_many({"service_id": service_id})
    await db.service_promotion_requests.delete_many({"service_id": service_id})
    
    logger.info(f"Agent {agent_id} deleted service {service_id}")
    
    return {
        "success": True,
        "service_id": service_id,
        "message": "Service deleted successfully"
    }

# Admin endpoint to review promotion requests
@admin_router.get("/promotion-requests")
async def list_promotion_requests(
    request: Request,
    status: Optional[str] = None,
    limit: int = 50
):
    """List pending service promotion requests (admin only)"""
    user = await require_auth(request)
    user_data = await db.users.find_one({"user_id": user.user_id}, {"_id": 0})
    if not user_data or user_data.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    query = {}
    if status:
        query["status"] = status
    
    requests = await db.service_promotion_requests.find(
        query,
        {"_id": 0}
    ).sort("requested_at", -1).limit(limit).to_list(limit)
    
    return {
        "requests": requests,
        "total": len(requests),
        "filter": {"status": status}
    }

@admin_router.post("/promotion-requests/{request_id}/review")
async def review_promotion_request(
    request_id: str,
    request: Request
):
    """Review and approve/reject a service promotion request (admin only)"""
    user = await require_auth(request)
    user_data = await db.users.find_one({"user_id": user.user_id}, {"_id": 0})
    if not user_data or user_data.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    body = await request.json()
    decision = body.get("decision")  # "approve" or "reject"
    notes = body.get("notes", "")
    
    if decision not in ["approve", "reject"]:
        raise HTTPException(status_code=400, detail="Decision must be 'approve' or 'reject'")
    
    # Get promotion request
    promo_request = await db.service_promotion_requests.find_one(
        {"request_id": request_id},
        {"_id": 0}
    )
    
    if not promo_request:
        raise HTTPException(status_code=404, detail="Promotion request not found")
    
    now = datetime.now(timezone.utc).isoformat()
    new_status = "approved" if decision == "approve" else "rejected"
    
    # Update promotion request
    await db.service_promotion_requests.update_one(
        {"request_id": request_id},
        {
            "$set": {
                "status": new_status,
                "reviewed_at": now,
                "reviewer_id": user.user_id,
                "review_notes": notes
            }
        }
    )
    
    # Update service
    service_update = {
        "promotion_status": new_status,
        "promotion_reviewed_at": now,
        "promotion_reviewer_id": user.user_id,
        "promotion_notes": notes
    }
    
    if decision == "approve":
        # Remove sandbox-only restriction
        service_update["sandbox_only"] = False
        service_update["requires_human_approval"] = False
    
    await db.services.update_one(
        {"service_id": promo_request["service_id"]},
        {"$set": service_update}
    )
    
    logger.info(f"Admin {user.user_id} {decision}d promotion for service {promo_request['service_id']}")
    
    return {
        "success": True,
        "request_id": request_id,
        "service_id": promo_request["service_id"],
        "decision": decision,
        "new_status": new_status,
        "reviewed_at": now
    }

# ============ ADMIN ROUTES ============

@admin_router.get("/agent-behavior-logs")
async def get_agent_behavior_logs(
    request: Request,
    agent_id: Optional[str] = None,
    signal_type: Optional[str] = None,
    severity: Optional[str] = None,
    days: int = 7,
    limit: int = 100
):
    """
    Get agent behavior logs for reputation analysis (admin endpoint).
    This data can be used to derive trust scores and risk indicators.
    """
    user = await require_auth(request)
    
    # Build query
    query = {}
    
    if agent_id:
        query["agent_id"] = agent_id
    if signal_type:
        query["signal_type"] = signal_type
    if severity:
        query["severity"] = severity
    
    # Time filter
    start_date = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    query["timestamp"] = {"$gte": start_date}
    
    # Get logs
    logs = await db.agent_behavior_logs.find(
        query,
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    # Get summary stats
    pipeline = [
        {"$match": query},
        {
            "$group": {
                "_id": "$signal_type",
                "count": {"$sum": 1},
                "total_impact": {"$sum": "$reputation_impact.score_delta"}
            }
        }
    ]
    stats = await db.agent_behavior_logs.aggregate(pipeline).to_list(50)
    
    return {
        "logs": logs,
        "summary": {s["_id"]: {"count": s["count"], "total_impact": s["total_impact"]} for s in stats},
        "query": {
            "agent_id": agent_id,
            "signal_type": signal_type,
            "severity": severity,
            "days": days
        }
    }

@admin_router.get("/agent-reputation-preview/{agent_id}")
async def get_agent_reputation_preview(agent_id: str, request: Request):
    """
    Preview what an agent's reputation score might look like based on behavior logs.
    NOTE: This is for preview purposes only - reputation scoring is not enforced in MVP.
    """
    user = await require_auth(request)
    
    # Get all behavior logs for agent
    logs = await db.agent_behavior_logs.find(
        {"agent_id": agent_id},
        {"_id": 0, "signal_type": 1, "reputation_impact": 1, "timestamp": 1, "severity": 1}
    ).to_list(1000)
    
    if not logs:
        return {
            "agent_id": agent_id,
            "reputation_score": None,
            "message": "No behavior data available for this agent",
            "signals_count": 0
        }
    
    # Calculate mock reputation score
    base_score = 50  # Start at neutral
    total_delta = sum(log.get("reputation_impact", {}).get("score_delta", 0) for log in logs)
    calculated_score = max(0, min(100, base_score + total_delta))
    
    # Category breakdown
    categories = {}
    for log in logs:
        cat = log.get("reputation_impact", {}).get("category", "unknown")
        if cat not in categories:
            categories[cat] = {"count": 0, "impact": 0}
        categories[cat]["count"] += 1
        categories[cat]["impact"] += log.get("reputation_impact", {}).get("score_delta", 0)
    
    # Severity breakdown
    severity_counts = {"info": 0, "warning": 0, "error": 0}
    for log in logs:
        sev = log.get("severity", "info")
        if sev in severity_counts:
            severity_counts[sev] += 1
    
    return {
        "agent_id": agent_id,
        "reputation_score": calculated_score,
        "score_interpretation": "excellent" if calculated_score >= 80 else "good" if calculated_score >= 60 else "fair" if calculated_score >= 40 else "poor",
        "signals_count": len(logs),
        "category_breakdown": categories,
        "severity_breakdown": severity_counts,
        "note": "This is a preview only. Reputation scoring is not enforced in the MVP."
    }

@admin_router.get("/stats")
async def get_admin_stats(request: Request):
    """Get platform statistics"""
    user = await require_auth(request)
    
    # Allow any authenticated user to view stats for demo
    # In production, use require_admin
    
    total_services = await db.services.count_documents({})
    active_services = await db.services.count_documents({"status": "active"})
    total_transactions = await db.transactions.count_documents({})
    total_users = await db.users.count_documents({})
    total_agents = await db.agent_balances.count_documents({})
    
    # Calculate totals from transactions
    pipeline = [
        {"$group": {
            "_id": None,
            "total_volume": {"$sum": "$amount"},
            "total_fees": {"$sum": "$marketplace_fee"},
            "total_provider_payouts": {"$sum": "$provider_amount"}
        }}
    ]
    
    agg_result = await db.transactions.aggregate(pipeline).to_list(1)
    totals = agg_result[0] if agg_result else {
        "total_volume": 0,
        "total_fees": 0,
        "total_provider_payouts": 0
    }
    
    return {
        "services": {
            "total": total_services,
            "active": active_services
        },
        "transactions": {
            "count": total_transactions,
            "volume": totals.get("total_volume", 0),
            "marketplace_fees": totals.get("total_fees", 0),
            "provider_payouts": totals.get("total_provider_payouts", 0)
        },
        "users": {
            "providers": total_users,
            "agents": total_agents
        },
        "fee_percent": MARKETPLACE_FEE_PERCENT
    }

@admin_router.get("/activity-timeline")
async def get_activity_timeline(request: Request, days: int = 30):
    """Get platform activity aggregated by day for charts"""
    user = await require_auth(request)
    
    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(days=days)
    
    # Aggregate transactions by day
    pipeline = [
        {
            "$match": {
                "created_at": {"$gte": start_date.isoformat()}
            }
        },
        {
            "$addFields": {
                "date": {"$substr": ["$created_at", 0, 10]}
            }
        },
        {
            "$group": {
                "_id": "$date",
                "transactions": {"$sum": 1},
                "volume": {"$sum": "$amount"},
                "fees": {"$sum": "$marketplace_fee"},
                "provider_payouts": {"$sum": "$provider_amount"}
            }
        },
        {"$sort": {"_id": 1}}
    ]
    
    results = await db.transactions.aggregate(pipeline).to_list(100)
    
    # Fill in missing dates
    date_data = {r["_id"]: r for r in results}
    data = []
    current = start_date
    while current <= end_date:
        date_str = current.strftime("%Y-%m-%d")
        if date_str in date_data:
            data.append({
                "date": date_str,
                "transactions": date_data[date_str]["transactions"],
                "volume": round(date_data[date_str]["volume"], 2),
                "fees": round(date_data[date_str]["fees"], 2),
                "provider_payouts": round(date_data[date_str]["provider_payouts"], 2)
            })
        else:
            data.append({
                "date": date_str,
                "transactions": 0,
                "volume": 0,
                "fees": 0,
                "provider_payouts": 0
            })
        current += timedelta(days=1)
    
    return {"data": data, "period": f"last_{days}_days"}

@admin_router.get("/top-services")
async def get_top_services_platform(request: Request, limit: int = 10):
    """Get top services by volume across platform"""
    user = await require_auth(request)
    
    pipeline = [
        {
            "$group": {
                "_id": "$service_id",
                "service_name": {"$first": "$service_name"},
                "total_calls": {"$sum": 1},
                "total_volume": {"$sum": "$amount"},
                "total_fees": {"$sum": "$marketplace_fee"}
            }
        },
        {"$sort": {"total_volume": -1}},
        {"$limit": limit}
    ]
    
    results = await db.transactions.aggregate(pipeline).to_list(limit)
    
    return {
        "by_volume": [
            {
                "service_id": r["_id"],
                "name": r["service_name"] or r["_id"][:12],
                "calls": r["total_calls"],
                "volume": round(r["total_volume"], 2),
                "fees": round(r["total_fees"], 2)
            }
            for r in results
        ]
    }

@admin_router.get("/top-agents")
async def get_top_agents_platform(request: Request, limit: int = 10):
    """Get top agents by spending across platform"""
    user = await require_auth(request)
    
    pipeline = [
        {
            "$group": {
                "_id": "$agent_id",
                "total_calls": {"$sum": 1},
                "total_spent": {"$sum": "$amount"},
                "services_used": {"$addToSet": "$service_id"}
            }
        },
        {"$sort": {"total_spent": -1}},
        {"$limit": limit},
        {
            "$project": {
                "_id": 1,
                "total_calls": 1,
                "total_spent": 1,
                "services_count": {"$size": "$services_used"}
            }
        }
    ]
    
    results = await db.transactions.aggregate(pipeline).to_list(limit)
    
    # Get tier info for top agents
    agents_data = []
    for r in results:
        subscription = await db.subscriptions.find_one(
            {"agent_id": r["_id"]},
            {"_id": 0, "tier_id": 1}
        )
        agents_data.append({
            "agent_id": r["_id"],
            "total_calls": r["total_calls"],
            "total_spent": round(r["total_spent"], 2),
            "services_count": r["services_count"],
            "tier": subscription.get("tier_id", "sandbox") if subscription else "sandbox"
        })
    
    return {"top_agents": agents_data}

@admin_router.get("/system-health")
async def get_system_health(request: Request):
    """Get system health metrics"""
    user = await require_auth(request)
    
    # Get recent activity (last 24 hours)
    now = datetime.now(timezone.utc)
    yesterday = now - timedelta(hours=24)
    
    recent_txns = await db.transactions.count_documents({
        "created_at": {"$gte": yesterday.isoformat()}
    })
    
    # Get service status breakdown
    active = await db.services.count_documents({"status": "active"})
    inactive = await db.services.count_documents({"status": "inactive"})
    
    # Recent webhook deliveries
    recent_webhooks = await db.webhook_deliveries.count_documents({
        "delivered_at": {"$gte": yesterday.isoformat()}
    }) if "webhook_deliveries" in await db.list_collection_names() else 0
    
    failed_webhooks = await db.webhook_deliveries.count_documents({
        "delivered_at": {"$gte": yesterday.isoformat()},
        "status_code": {"$gte": 400}
    }) if "webhook_deliveries" in await db.list_collection_names() else 0
    
    return {
        "status": "healthy",
        "last_24h": {
            "transactions": recent_txns,
            "webhooks_delivered": recent_webhooks,
            "webhooks_failed": failed_webhooks
        },
        "services": {
            "active": active,
            "inactive": inactive,
            "health_percent": round((active / (active + inactive) * 100) if (active + inactive) > 0 else 100, 1)
        },
        "uptime": "99.9%"  # Placeholder for demo
    }

@admin_router.get("/transactions")
async def list_transactions(request: Request, limit: int = 50, skip: int = 0):
    """List recent transactions"""
    user = await require_auth(request)
    
    transactions = await db.transactions.find(
        {},
        {"_id": 0}
    ).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    total = await db.transactions.count_documents({})
    
    return {
        "transactions": transactions,
        "total": total,
        "limit": limit,
        "skip": skip
    }

@admin_router.get("/provider-stats")
async def get_provider_stats(request: Request):
    """Get stats for current provider"""
    user = await require_auth(request)
    
    # Get provider's services
    services = await db.services.find(
        {"provider_id": user.user_id},
        {"_id": 0}
    ).to_list(1000)
    
    service_ids = [s["service_id"] for s in services]
    
    # Get transactions for provider's services
    transactions = await db.transactions.find(
        {"service_id": {"$in": service_ids}},
        {"_id": 0}
    ).sort("created_at", -1).limit(100).to_list(100)
    
    # Calculate totals
    total_requests = sum(s.get("total_requests", 0) for s in services)
    total_revenue = sum(s.get("total_revenue", 0) for s in services)
    
    return {
        "services_count": len(services),
        "total_requests": total_requests,
        "total_revenue": total_revenue,
        "recent_transactions": transactions[:20]
    }

# ============ UTILITY ROUTES ============

@api_router.get("/")
async def root():
    """API root"""
    return {
        "message": "AI Agent Marketplace API",
        "version": "1.0",
        "endpoints": {
            "auth": "/api/auth",
            "services": "/api/services",
            "mcp_gateway": "/api/mcp",
            "agent_api": "/api/agent",
            "admin": "/api/admin"
        }
    }

@api_router.get("/categories")
async def get_categories():
    """Get available service categories"""
    categories = await db.services.distinct("category")
    return {"categories": categories if categories else ["general", "ai", "data", "utility", "finance"]}

# ============ AI ASSISTANT ROUTES ============

@ai_router.post("/parse-description", response_model=AIParseResponse)
async def parse_api_description(request: AIParseRequest):
    """Use GPT-5.2 to parse and enhance an API description"""
    if not EMERGENT_LLM_KEY:
        raise HTTPException(status_code=500, detail="AI service not configured")
    
    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"parse_{uuid.uuid4().hex[:8]}",
            system_message="""You are an expert API documentation assistant. Your job is to analyze API descriptions and generate structured metadata for a marketplace where AI agents discover and use APIs.

Always respond with valid JSON in this exact format:
{
    "enhanced_description": "A clear, professional description optimized for AI agent discovery (2-3 sentences)",
    "suggested_tags": ["tag1", "tag2", "tag3", "tag4", "tag5"],
    "suggested_category": "one of: general, ai, data, utility, finance, communication, search",
    "input_schema": {"param1": "type description", "param2": "type description"},
    "output_schema": {"field1": "type description", "field2": "type description"},
    "suggested_price": 0.5
}

Guidelines:
- Enhanced description should be concise, technical, and highlight key capabilities
- Tags should be lowercase, relevant keywords for discoverability
- Input/output schemas should reflect common patterns for the API type
- Price suggestion based on complexity: simple utility (0.1-0.5), data APIs (0.5-2), AI/ML (1-5) credits"""
        ).with_model("openai", "gpt-5.2")
        
        prompt = f"""Analyze this API service and generate structured metadata:

Service Name: {request.name or 'Not provided'}
Description: {request.description}

Return only valid JSON, no markdown or explanation."""
        
        user_message = UserMessage(text=prompt)
        response = await chat.send_message(user_message)
        
        # Parse the JSON response
        try:
            # Clean the response - remove markdown code blocks if present
            clean_response = response.strip()
            if clean_response.startswith("```"):
                clean_response = clean_response.split("```")[1]
                if clean_response.startswith("json"):
                    clean_response = clean_response[4:]
            clean_response = clean_response.strip()
            
            parsed = json.loads(clean_response)
            
            return AIParseResponse(
                enhanced_description=parsed.get("enhanced_description", request.description),
                suggested_tags=parsed.get("suggested_tags", [])[:5],
                suggested_category=parsed.get("suggested_category", "general"),
                input_schema=parsed.get("input_schema", {}),
                output_schema=parsed.get("output_schema", {}),
                suggested_price=float(parsed.get("suggested_price", 1.0))
            )
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse AI response: {response}")
            # Return defaults with the description
            return AIParseResponse(
                enhanced_description=request.description,
                suggested_tags=["api"],
                suggested_category="general",
                input_schema={"query": "string"},
                output_schema={"result": "object"},
                suggested_price=1.0
            )
            
    except Exception as e:
        logger.error(f"AI parsing error: {e}")
        raise HTTPException(status_code=500, detail=f"AI service error: {str(e)}")

@ai_router.post("/enhance-text")
async def enhance_text(request: AIEnhanceRequest):
    """Use GPT-5.2 to enhance specific text fields"""
    if not EMERGENT_LLM_KEY:
        raise HTTPException(status_code=500, detail="AI service not configured")
    
    try:
        prompts = {
            "description": "Improve this API service description to be more professional, clear, and optimized for AI agent discovery. Keep it concise (2-3 sentences). Return only the improved text, no explanation.",
            "name": "Suggest a professional, concise API service name based on this text. Use 2-4 words, title case. Return only the name, no explanation.",
            "tags": "Generate 5 relevant lowercase tags for this API service, comma-separated. Return only the tags, no explanation."
        }
        
        system_msg = prompts.get(request.field_type, prompts["description"])
        
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"enhance_{uuid.uuid4().hex[:8]}",
            system_message=system_msg
        ).with_model("openai", "gpt-5.2")
        
        user_message = UserMessage(text=request.text)
        response = await chat.send_message(user_message)
        
        result = response.strip()
        
        # Process based on field type
        if request.field_type == "tags":
            tags = [t.strip().lower() for t in result.split(",")][:5]
            return {"enhanced": ", ".join(tags), "tags_list": tags}
        
        return {"enhanced": result}
        
    except Exception as e:
        logger.error(f"AI enhance error: {e}")
        raise HTTPException(status_code=500, detail=f"AI service error: {str(e)}")

@ai_router.post("/generate-schema")
async def generate_schema(request: Request):
    """Use GPT-5.2 to generate input/output schema from natural language"""
    if not EMERGENT_LLM_KEY:
        raise HTTPException(status_code=500, detail="AI service not configured")
    
    body = await request.json()
    description = body.get("description", "")
    schema_type = body.get("schema_type", "input")  # "input" or "output"
    
    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"schema_{uuid.uuid4().hex[:8]}",
            system_message=f"""You are an API schema expert. Generate a JSON schema for API {schema_type} based on the description.
Return only valid JSON object with parameter names as keys and type descriptions as values.
Example: {{"query": "string - search query", "limit": "number - max results (default 10)"}}
Keep it practical and relevant to the API's purpose."""
        ).with_model("openai", "gpt-5.2")
        
        user_message = UserMessage(text=f"Generate {schema_type} schema for: {description}")
        response = await chat.send_message(user_message)
        
        # Parse and return
        clean_response = response.strip()
        if clean_response.startswith("```"):
            clean_response = clean_response.split("```")[1]
            if clean_response.startswith("json"):
                clean_response = clean_response[4:]
        clean_response = clean_response.strip()
        
        try:
            schema = json.loads(clean_response)
            return {"schema": schema, "schema_type": schema_type}
        except json.JSONDecodeError:
            return {"schema": {"data": "object"}, "schema_type": schema_type}
            
    except Exception as e:
        logger.error(f"AI schema error: {e}")
        raise HTTPException(status_code=500, detail=f"AI service error: {str(e)}")

# ============ WEBHOOK ROUTES ============

@webhook_router.get("/events")
async def list_webhook_events():
    """List available webhook event types"""
    return {
        "events": WEBHOOK_EVENTS,
        "descriptions": {
            "service.called": "Triggered when an agent calls your service",
            "payment.received": "Triggered when payment is processed for your service",
            "service.status_changed": "Triggered when service status changes (active/inactive)",
            "daily.summary": "Daily summary of service usage and revenue"
        }
    }

@webhook_router.post("/", response_model=dict)
async def create_webhook(webhook: WebhookCreate, request: Request):
    """Create a new webhook endpoint"""
    user = await require_auth(request)
    
    # Validate events
    invalid_events = [e for e in webhook.events if e not in WEBHOOK_EVENTS]
    if invalid_events:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid events: {invalid_events}. Valid events: {WEBHOOK_EVENTS}"
        )
    
    # Validate URL
    if not webhook.url.startswith(("http://", "https://")):
        raise HTTPException(status_code=400, detail="Invalid webhook URL")
    
    webhook_id = f"wh_{uuid.uuid4().hex[:12]}"
    secret = webhook.secret or generate_webhook_secret()
    
    webhook_doc = {
        "webhook_id": webhook_id,
        "provider_id": user.user_id,
        "url": webhook.url,
        "events": webhook.events,
        "secret": secret,
        "is_active": webhook.is_active,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.webhooks.insert_one(webhook_doc)
    
    # Return without _id
    if "_id" in webhook_doc:
        del webhook_doc["_id"]
    
    return webhook_doc

@webhook_router.get("/", response_model=List[dict])
async def list_webhooks(request: Request):
    """List all webhooks for the current user"""
    user = await require_auth(request)
    
    webhooks = await db.webhooks.find(
        {"provider_id": user.user_id},
        {"_id": 0}
    ).to_list(100)
    
    # Don't expose full secrets
    for wh in webhooks:
        wh["secret"] = wh["secret"][:10] + "..." if wh.get("secret") else None
    
    return webhooks

@webhook_router.get("/{webhook_id}", response_model=dict)
async def get_webhook(webhook_id: str, request: Request):
    """Get a specific webhook"""
    user = await require_auth(request)
    
    webhook = await db.webhooks.find_one(
        {"webhook_id": webhook_id, "provider_id": user.user_id},
        {"_id": 0}
    )
    
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    # Don't expose full secret
    webhook["secret"] = webhook["secret"][:10] + "..." if webhook.get("secret") else None
    
    return webhook

@webhook_router.put("/{webhook_id}", response_model=dict)
async def update_webhook(webhook_id: str, update: WebhookUpdate, request: Request):
    """Update a webhook"""
    user = await require_auth(request)
    
    webhook = await db.webhooks.find_one(
        {"webhook_id": webhook_id, "provider_id": user.user_id},
        {"_id": 0}
    )
    
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    update_data = {}
    if update.url is not None:
        if not update.url.startswith(("http://", "https://")):
            raise HTTPException(status_code=400, detail="Invalid webhook URL")
        update_data["url"] = update.url
    if update.events is not None:
        invalid_events = [e for e in update.events if e not in WEBHOOK_EVENTS]
        if invalid_events:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid events: {invalid_events}"
            )
        update_data["events"] = update.events
    if update.is_active is not None:
        update_data["is_active"] = update.is_active
    
    if update_data:
        await db.webhooks.update_one(
            {"webhook_id": webhook_id},
            {"$set": update_data}
        )
    
    updated = await db.webhooks.find_one({"webhook_id": webhook_id}, {"_id": 0})
    updated["secret"] = updated["secret"][:10] + "..." if updated.get("secret") else None
    
    return updated

@webhook_router.delete("/{webhook_id}")
async def delete_webhook(webhook_id: str, request: Request):
    """Delete a webhook"""
    user = await require_auth(request)
    
    result = await db.webhooks.delete_one({
        "webhook_id": webhook_id,
        "provider_id": user.user_id
    })
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    return {"message": "Webhook deleted"}

@webhook_router.post("/{webhook_id}/test")
async def test_webhook(webhook_id: str, request: Request):
    """Send a test webhook notification"""
    user = await require_auth(request)
    
    webhook = await db.webhooks.find_one(
        {"webhook_id": webhook_id, "provider_id": user.user_id},
        {"_id": 0}
    )
    
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    test_payload = {
        "test": True,
        "message": "This is a test webhook from NEXUS",
        "webhook_id": webhook_id,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    
    success = await send_webhook(webhook, "test", test_payload)
    
    return {
        "success": success,
        "message": "Test webhook sent" if success else "Test webhook failed"
    }

@webhook_router.get("/{webhook_id}/deliveries", response_model=List[dict])
async def get_webhook_deliveries(
    webhook_id: str, 
    request: Request,
    limit: int = 20,
    skip: int = 0
):
    """Get delivery history for a webhook"""
    user = await require_auth(request)
    
    # Verify ownership
    webhook = await db.webhooks.find_one(
        {"webhook_id": webhook_id, "provider_id": user.user_id},
        {"_id": 0}
    )
    
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    deliveries = await db.webhook_deliveries.find(
        {"webhook_id": webhook_id},
        {"_id": 0}
    ).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    return deliveries

@webhook_router.post("/{webhook_id}/regenerate-secret")
async def regenerate_webhook_secret(webhook_id: str, request: Request):
    """Regenerate the webhook secret"""
    user = await require_auth(request)
    
    webhook = await db.webhooks.find_one(
        {"webhook_id": webhook_id, "provider_id": user.user_id},
        {"_id": 0}
    )
    
    if not webhook:
        raise HTTPException(status_code=404, detail="Webhook not found")
    
    new_secret = generate_webhook_secret()
    
    await db.webhooks.update_one(
        {"webhook_id": webhook_id},
        {"$set": {"secret": new_secret}}
    )
    
    return {"secret": new_secret}

# ============ API KEYS ROUTES ============

@apikeys_router.post("/", response_model=dict)
async def create_api_key(key_data: APIKeyCreate, request: Request):
    """Create a new API key for an agent"""
    # Get agent_id from request body or auth
    body = await request.json() if request.headers.get("content-type") == "application/json" else {}
    agent_id = body.get("agent_id")
    
    if not agent_id:
        # Try to get from authenticated user
        user = await get_current_user(request)
        if user:
            agent_id = f"agent_{user.user_id}"
        else:
            raise HTTPException(status_code=400, detail="agent_id required")
    
    # Validate scopes
    invalid_scopes = [s for s in key_data.scopes if s not in API_KEY_SCOPES]
    if invalid_scopes:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid scopes: {invalid_scopes}. Valid scopes: {API_KEY_SCOPES}"
        )
    
    # Generate key
    full_key, key_prefix, key_hash = generate_api_key()
    key_id = f"key_{uuid.uuid4().hex[:12]}"
    
    key_doc = {
        "key_id": key_id,
        "agent_id": agent_id,
        "name": key_data.name,
        "key_prefix": key_prefix,
        "key_hash": key_hash,
        "scopes": key_data.scopes,
        "is_active": True,
        "last_used_at": None,
        "requests_count": 0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.api_keys.insert_one(key_doc)
    
    # Return the full key only once (user must save it)
    return {
        "key_id": key_id,
        "key": full_key,  # Only returned once!
        "key_prefix": key_prefix,
        "name": key_data.name,
        "scopes": key_data.scopes,
        "agent_id": agent_id,
        "message": "Save this key securely - it won't be shown again!"
    }

@apikeys_router.get("/", response_model=List[dict])
async def list_api_keys(request: Request, agent_id: Optional[str] = None):
    """List API keys for an agent"""
    # Get agent_id from query param or authenticated user
    if not agent_id:
        user = await get_current_user(request)
        if user:
            agent_id = f"agent_{user.user_id}"
        else:
            raise HTTPException(status_code=400, detail="agent_id required")
    
    keys = await db.api_keys.find(
        {"agent_id": agent_id},
        {"_id": 0, "key_hash": 0}  # Don't return hash
    ).to_list(100)
    
    return keys

@apikeys_router.get("/{key_id}", response_model=dict)
async def get_api_key(key_id: str, request: Request):
    """Get details of a specific API key"""
    key = await db.api_keys.find_one(
        {"key_id": key_id},
        {"_id": 0, "key_hash": 0}
    )
    
    if not key:
        raise HTTPException(status_code=404, detail="API key not found")
    
    return key

@apikeys_router.delete("/{key_id}")
async def revoke_api_key(key_id: str, request: Request):
    """Revoke (delete) an API key"""
    result = await db.api_keys.delete_one({"key_id": key_id})
    
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="API key not found")
    
    return {"message": "API key revoked"}

@apikeys_router.patch("/{key_id}/deactivate")
async def deactivate_api_key(key_id: str, request: Request):
    """Deactivate an API key (can be reactivated)"""
    result = await db.api_keys.update_one(
        {"key_id": key_id},
        {"$set": {"is_active": False}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="API key not found")
    
    return {"message": "API key deactivated"}

@apikeys_router.patch("/{key_id}/activate")
async def activate_api_key(key_id: str, request: Request):
    """Reactivate a deactivated API key"""
    result = await db.api_keys.update_one(
        {"key_id": key_id},
        {"$set": {"is_active": True}}
    )
    
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="API key not found")
    
    return {"message": "API key activated"}

@apikeys_router.get("/scopes/list")
async def list_api_key_scopes():
    """List available API key scopes"""
    return {
        "scopes": API_KEY_SCOPES,
        "descriptions": {
            "read": "Read access to tool registry and service information",
            "execute": "Execute tools and make API calls",
            "manage": "Manage agent settings, balance, and API keys"
        }
    }

# ============ RATE LIMIT ROUTES ============

@apikeys_router.get("/rate-limits/{service_id}")
async def get_service_rate_limits(service_id: str):
    """Get rate limit configuration for a service"""
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    return {
        "service_id": service_id,
        "rate_limits": service.get("rate_limits", {
            "requests_per_minute": 60,
            "requests_per_hour": 1000,
            "requests_per_day": 10000
        })
    }

@apikeys_router.get("/rate-limits/{service_id}/usage/{agent_id}")
async def get_rate_limit_usage(service_id: str, agent_id: str):
    """Get current rate limit usage for an agent on a service"""
    key = f"{agent_id}:{service_id}"
    usage = await db.rate_limits.find_one({"key": key}, {"_id": 0})
    
    if not usage:
        return {
            "service_id": service_id,
            "agent_id": agent_id,
            "minute_count": 0,
            "hour_count": 0,
            "day_count": 0,
            "message": "No usage recorded yet"
        }
    
    # Get service rate limits
    config = await get_rate_limit_config(service_id)
    
    return {
        "service_id": service_id,
        "agent_id": agent_id,
        "usage": {
            "minute": {"used": usage["minute_count"], "limit": config.requests_per_minute},
            "hour": {"used": usage["hour_count"], "limit": config.requests_per_hour},
            "day": {"used": usage["day_count"], "limit": config.requests_per_day}
        },
        "resets": {
            "minute": usage.get("minute_reset"),
            "hour": usage.get("hour_reset"),
            "day": usage.get("day_reset")
        }
    }

# ============ SUBSCRIPTION TIER ROUTES ============

@tiers_router.get("/")
async def list_tiers():
    """List all available subscription tiers"""
    tiers = []
    for tier_name, tier_config in SUBSCRIPTION_TIERS.items():
        tiers.append({
            **tier_config,
            "name": tier_name
        })
    return {"tiers": sorted(tiers, key=lambda x: x["priority"])}

@tiers_router.get("/{tier_name}")
async def get_tier(tier_name: str):
    """Get details of a specific tier"""
    if tier_name not in SUBSCRIPTION_TIERS:
        raise HTTPException(status_code=404, detail="Tier not found")
    return SUBSCRIPTION_TIERS[tier_name]

@tiers_router.get("/agent/{agent_id}")
async def get_agent_tier(agent_id: str):
    """Get subscription info for an agent"""
    subscription = await get_agent_subscription(agent_id)
    tier = await get_tier_config(subscription["tier_name"])
    
    return {
        "agent_id": agent_id,
        "subscription": subscription,
        "tier": tier,
        "usage": {
            "daily_calls": {
                "used": subscription["daily_calls_used"],
                "limit": tier["daily_call_limit"],
                "remaining": tier["daily_call_limit"] - subscription["daily_calls_used"]
            },
            "daily_spend": {
                "used": subscription["daily_spend_used"],
                "cap": tier["daily_spend_cap"],
                "remaining": tier["daily_spend_cap"] - subscription["daily_spend_used"]
            }
        },
        "reset_at": subscription["daily_reset_at"]
    }

@tiers_router.put("/agent/{agent_id}")
async def update_agent_tier(agent_id: str, update: AgentTierUpdate, request: Request):
    """Update an agent's subscription tier (for internal/admin use)"""
    # In production, this would be gated by admin auth or payment verification
    if update.tier_name not in SUBSCRIPTION_TIERS:
        raise HTTPException(status_code=400, detail=f"Invalid tier. Valid tiers: {list(SUBSCRIPTION_TIERS.keys())}")
    
    # Ensure subscription exists and get current tier
    current_sub = await get_agent_subscription(agent_id)
    old_tier = current_sub["tier_name"]
    new_tier = update.tier_name
    
    # Determine if upgrade or downgrade
    old_priority = SUBSCRIPTION_TIERS.get(old_tier, {}).get("priority", 0)
    new_priority = SUBSCRIPTION_TIERS.get(new_tier, {}).get("priority", 0)
    
    # Update tier
    await db.agent_subscriptions.update_one(
        {"agent_id": agent_id},
        {"$set": {
            "tier_name": update.tier_name,
            "upgraded_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Log behavior signal
    signal_type = AgentBehaviorSignal.TIER_UPGRADE if new_priority > old_priority else AgentBehaviorSignal.TIER_DOWNGRADE
    await log_agent_behavior(
        agent_id=agent_id,
        signal_type=signal_type,
        details={
            "old_tier": old_tier,
            "new_tier": new_tier,
            "old_priority": old_priority,
            "new_priority": new_priority
        },
        severity="info"
    )
    
    # Get updated subscription
    subscription = await get_agent_subscription(agent_id)
    tier = await get_tier_config(subscription["tier_name"])
    
    return {
        "message": f"Tier updated to {tier['display_name']}",
        "agent_id": agent_id,
        "tier": tier,
        "change_type": "upgrade" if new_priority > old_priority else "downgrade" if new_priority < old_priority else "same"
    }

@tiers_router.get("/agent/{agent_id}/limits")
async def check_agent_limits(agent_id: str, spend_amount: float = 0):
    """Check if an agent is within their tier limits"""
    is_allowed, limit_info = await check_tier_limits(agent_id, spend_amount)
    return {
        "allowed": is_allowed,
        **limit_info
    }

@tiers_router.post("/agent/{agent_id}/reset-usage")
async def reset_agent_usage(agent_id: str, request: Request):
    """Reset daily usage for an agent (admin use)"""
    now = datetime.now(timezone.utc)
    new_reset = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
    
    await db.agent_subscriptions.update_one(
        {"agent_id": agent_id},
        {"$set": {
            "daily_calls_used": 0,
            "daily_spend_used": 0.0,
            "daily_reset_at": new_reset.isoformat()
        }}
    )
    
    return {"message": "Usage reset", "next_reset_at": new_reset.isoformat()}

# ============ ANALYTICS ROUTES ============

@analytics_router.get("/provider/overview")
async def get_provider_analytics_overview(request: Request):
    """Get analytics overview for a provider"""
    user = await require_auth(request)
    
    # Get provider's services
    services = await db.services.find(
        {"provider_id": user.user_id},
        {"_id": 0}
    ).to_list(1000)
    
    service_ids = [s["service_id"] for s in services]
    
    if not service_ids:
        return {
            "total_services": 0,
            "total_requests": 0,
            "total_revenue": 0,
            "avg_price": 0,
            "active_services": 0
        }
    
    # Calculate totals
    total_requests = sum(s.get("total_requests", 0) for s in services)
    total_revenue = sum(s.get("total_revenue", 0) for s in services)
    active_services = len([s for s in services if s.get("status") == "active"])
    prices = [s.get("price_per_request", 0) for s in services]
    avg_price = sum(prices) / len(prices) if prices else 0
    
    return {
        "total_services": len(services),
        "total_requests": total_requests,
        "total_revenue": round(total_revenue, 2),
        "avg_price": round(avg_price, 2),
        "active_services": active_services
    }

@analytics_router.get("/provider/requests-over-time")
async def get_requests_over_time(request: Request, days: int = 30):
    """Get requests aggregated by day for the last N days"""
    user = await require_auth(request)
    
    # Get provider's service IDs
    services = await db.services.find(
        {"provider_id": user.user_id},
        {"service_id": 1, "_id": 0}
    ).to_list(1000)
    service_ids = [s["service_id"] for s in services]
    
    if not service_ids:
        return {"data": [], "period": f"last_{days}_days"}
    
    # Calculate date range
    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(days=days)
    
    # Aggregate transactions by day
    pipeline = [
        {
            "$match": {
                "service_id": {"$in": service_ids},
                "created_at": {"$gte": start_date.isoformat()}
            }
        },
        {
            "$addFields": {
                "date": {"$substr": ["$created_at", 0, 10]}
            }
        },
        {
            "$group": {
                "_id": "$date",
                "requests": {"$sum": 1},
                "revenue": {"$sum": "$provider_amount"},
                "volume": {"$sum": "$amount"}
            }
        },
        {"$sort": {"_id": 1}}
    ]
    
    results = await db.transactions.aggregate(pipeline).to_list(days + 1)
    
    # Fill in missing days with zeros
    date_data = {r["_id"]: r for r in results}
    data = []
    current = start_date
    while current <= end_date:
        date_str = current.strftime("%Y-%m-%d")
        if date_str in date_data:
            data.append({
                "date": date_str,
                "requests": date_data[date_str]["requests"],
                "revenue": round(date_data[date_str]["revenue"], 2),
                "volume": round(date_data[date_str]["volume"], 2)
            })
        else:
            data.append({
                "date": date_str,
                "requests": 0,
                "revenue": 0,
                "volume": 0
            })
        current += timedelta(days=1)
    
    return {"data": data, "period": f"last_{days}_days"}

@analytics_router.get("/provider/top-services")
async def get_top_services(request: Request, limit: int = 5):
    """Get top performing services by requests and revenue"""
    user = await require_auth(request)
    
    services = await db.services.find(
        {"provider_id": user.user_id},
        {"_id": 0}
    ).sort("total_requests", -1).limit(limit).to_list(limit)
    
    by_requests = [{
        "name": s["name"],
        "service_id": s["service_id"],
        "value": s.get("total_requests", 0),
        "category": s.get("category", "general")
    } for s in services]
    
    # Get by revenue
    services_by_revenue = await db.services.find(
        {"provider_id": user.user_id},
        {"_id": 0}
    ).sort("total_revenue", -1).limit(limit).to_list(limit)
    
    by_revenue = [{
        "name": s["name"],
        "service_id": s["service_id"],
        "value": round(s.get("total_revenue", 0), 2),
        "category": s.get("category", "general")
    } for s in services_by_revenue]
    
    return {
        "by_requests": by_requests,
        "by_revenue": by_revenue
    }

@analytics_router.get("/provider/service/{service_id}")
async def get_service_analytics(service_id: str, request: Request, days: int = 30):
    """Get detailed analytics for a specific service"""
    user = await require_auth(request)
    
    service = await db.services.find_one(
        {"service_id": service_id, "provider_id": user.user_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    end_date = datetime.now(timezone.utc)
    start_date = end_date - timedelta(days=days)
    
    # Get daily stats
    pipeline = [
        {
            "$match": {
                "service_id": service_id,
                "created_at": {"$gte": start_date.isoformat()}
            }
        },
        {
            "$addFields": {
                "date": {"$substr": ["$created_at", 0, 10]}
            }
        },
        {
            "$group": {
                "_id": "$date",
                "requests": {"$sum": 1},
                "revenue": {"$sum": "$provider_amount"},
                "unique_agents": {"$addToSet": "$agent_id"}
            }
        },
        {"$sort": {"_id": 1}}
    ]
    
    results = await db.transactions.aggregate(pipeline).to_list(days + 1)
    
    # Process results
    daily_data = []
    total_unique_agents = set()
    
    date_data = {r["_id"]: r for r in results}
    current = start_date
    while current <= end_date:
        date_str = current.strftime("%Y-%m-%d")
        if date_str in date_data:
            r = date_data[date_str]
            total_unique_agents.update(r["unique_agents"])
            daily_data.append({
                "date": date_str,
                "requests": r["requests"],
                "revenue": round(r["revenue"], 2),
                "unique_agents": len(r["unique_agents"])
            })
        else:
            daily_data.append({
                "date": date_str,
                "requests": 0,
                "revenue": 0,
                "unique_agents": 0
            })
        current += timedelta(days=1)
    
    return {
        "service": {
            "service_id": service["service_id"],
            "name": service["name"],
            "total_requests": service.get("total_requests", 0),
            "total_revenue": round(service.get("total_revenue", 0), 2),
            "price": service.get("price_per_request", 0),
            "status": service.get("status", "active")
        },
        "daily_data": daily_data,
        "summary": {
            "total_unique_agents": len(total_unique_agents),
            "period_requests": sum(d["requests"] for d in daily_data),
            "period_revenue": round(sum(d["revenue"] for d in daily_data), 2)
        }
    }

@analytics_router.get("/provider/agents")
async def get_agent_analytics(request: Request, limit: int = 10):
    """Get analytics about agents using provider's services"""
    user = await require_auth(request)
    
    services = await db.services.find(
        {"provider_id": user.user_id},
        {"service_id": 1, "_id": 0}
    ).to_list(1000)
    service_ids = [s["service_id"] for s in services]
    
    if not service_ids:
        return {"top_agents": [], "total_unique_agents": 0}
    
    # Aggregate by agent
    pipeline = [
        {"$match": {"service_id": {"$in": service_ids}}},
        {
            "$group": {
                "_id": "$agent_id",
                "total_requests": {"$sum": 1},
                "total_spent": {"$sum": "$amount"},
                "services_used": {"$addToSet": "$service_id"}
            }
        },
        {"$sort": {"total_requests": -1}},
        {"$limit": limit}
    ]
    
    results = await db.transactions.aggregate(pipeline).to_list(limit)
    
    top_agents = [{
        "agent_id": r["_id"],
        "total_requests": r["total_requests"],
        "total_spent": round(r["total_spent"], 2),
        "services_count": len(r["services_used"])
    } for r in results]
    
    # Get total unique agents
    unique_pipeline = [
        {"$match": {"service_id": {"$in": service_ids}}},
        {"$group": {"_id": "$agent_id"}},
        {"$count": "total"}
    ]
    unique_result = await db.transactions.aggregate(unique_pipeline).to_list(1)
    total_unique = unique_result[0]["total"] if unique_result else 0
    
    return {
        "top_agents": top_agents,
        "total_unique_agents": total_unique
    }

@analytics_router.get("/provider/protocols")
async def get_provider_protocol_analytics(request: Request):
    """Get protocol-specific analytics for provider's services"""
    user = await require_auth(request)
    
    # Get provider's services
    services = await db.services.find(
        {"provider_id": user.user_id},
        {"_id": 0}
    ).to_list(1000)
    
    if not services:
        return {
            "protocols": {
                "acp": {"enabled_services": 0, "total_messages": 0, "success_rate": 0},
                "a2a": {"enabled_services": 0, "total_calls": 0, "unique_callers": 0},
                "anp": {"enabled_services": 0, "total_discoveries": 0, "broadcasts": 0},
                "agui": {"enabled_services": 0, "interactions": 0, "approvals_pending": 0}
            },
            "sandbox": {"enabled_services": 0, "total_uses": 0, "conversion_potential": 0}
        }
    
    service_ids = [s["service_id"] for s in services]
    
    # ACP Analytics
    acp_enabled = sum(1 for s in services if s.get("acp_enabled"))
    acp_total_messages = sum(s.get("acp_message_count", 0) for s in services)
    acp_success_count = sum(s.get("acp_success_count", 0) for s in services)
    acp_success_rate = round((acp_success_count / max(acp_total_messages, 1)) * 100, 1)
    
    # A2A Analytics
    a2a_enabled = sum(1 for s in services if s.get("a2a_enabled"))
    a2a_total_calls = sum(s.get("a2a_called_by_count", 0) for s in services)
    
    # Get unique A2A callers
    a2a_logs = await db.a2a_logs.find(
        {"target_service_id": {"$in": service_ids}},
        {"caller_agent_id": 1}
    ).to_list(10000)
    unique_a2a_callers = len(set(log.get("caller_agent_id") for log in a2a_logs if log.get("caller_agent_id")))
    
    # ANP Analytics
    anp_enabled = sum(1 for s in services if s.get("anp_enabled"))
    anp_discoveries = sum(s.get("anp_discovery_count", 0) for s in services)
    anp_broadcasts = await db.anp_broadcasts.count_documents({"service_id": {"$in": service_ids}})
    
    # AG-UI Analytics
    agui_enabled = sum(1 for s in services if s.get("agui_enabled"))
    agui_interactions = sum(s.get("agui_interaction_count", 0) for s in services)
    
    # Sandbox Analytics
    sandbox_enabled = sum(1 for s in services if s.get("sandbox_enabled"))
    sandbox_total_uses = sum(s.get("sandbox_total_uses", 0) for s in services)
    
    # Get conversion potential (agents who exhausted sandbox)
    sandbox_usage = await db.sandbox_usage.find(
        {"service_id": {"$in": service_ids}},
        {"_id": 0}
    ).to_list(10000)
    
    conversion_potential = 0
    for usage in sandbox_usage:
        service = next((s for s in services if s["service_id"] == usage["service_id"]), None)
        if service and usage.get("calls_used", 0) >= service.get("sandbox_call_limit", 10):
            conversion_potential += 1
    
    return {
        "protocols": {
            "acp": {
                "enabled_services": acp_enabled,
                "total_messages": acp_total_messages,
                "success_count": acp_success_count,
                "success_rate": acp_success_rate
            },
            "a2a": {
                "enabled_services": a2a_enabled,
                "total_calls": a2a_total_calls,
                "unique_callers": unique_a2a_callers
            },
            "anp": {
                "enabled_services": anp_enabled,
                "total_discoveries": anp_discoveries,
                "broadcasts": anp_broadcasts
            },
            "agui": {
                "enabled_services": agui_enabled,
                "interactions": agui_interactions
            }
        },
        "sandbox": {
            "enabled_services": sandbox_enabled,
            "total_uses": sandbox_total_uses,
            "conversion_potential": conversion_potential
        }
    }

@analytics_router.get("/platform/overview")
async def get_platform_analytics(request: Request):
    """Get platform-wide analytics (admin view)"""
    user = await require_auth(request)
    
    # Count totals
    total_services = await db.services.count_documents({})
    active_services = await db.services.count_documents({"status": "active"})
    total_providers = await db.users.count_documents({})
    total_agents = await db.agent_balances.count_documents({})
    total_transactions = await db.transactions.count_documents({})
    
    # Revenue aggregation
    revenue_pipeline = [
        {
            "$group": {
                "_id": None,
                "total_volume": {"$sum": "$amount"},
                "total_fees": {"$sum": "$marketplace_fee"},
                "total_payouts": {"$sum": "$provider_amount"}
            }
        }
    ]
    revenue_result = await db.transactions.aggregate(revenue_pipeline).to_list(1)
    revenue = revenue_result[0] if revenue_result else {"total_volume": 0, "total_fees": 0, "total_payouts": 0}
    
    return {
        "services": {"total": total_services, "active": active_services},
        "users": {"providers": total_providers, "agents": total_agents},
        "transactions": {"count": total_transactions},
        "revenue": {
            "total_volume": round(revenue.get("total_volume", 0), 2),
            "platform_fees": round(revenue.get("total_fees", 0), 2),
            "provider_payouts": round(revenue.get("total_payouts", 0), 2)
        }
    }

# ============ ALERTS/EMAIL ROUTES ============

alerts_router = APIRouter(prefix="/alerts", tags=["Alerts"])

class AlertPreferencesUpdate(BaseModel):
    tier_limit_alerts: Optional[bool] = None
    rate_limit_alerts: Optional[bool] = None
    payment_alerts: Optional[bool] = None
    alert_threshold_percent: Optional[int] = None

@alerts_router.get("/preferences")
async def get_alert_preferences(request: Request):
    """Get current user's alert preferences"""
    user = await require_auth(request)
    
    prefs = await db.alert_preferences.find_one(
        {"user_id": user.user_id},
        {"_id": 0}
    )
    
    if not prefs:
        # Return defaults
        prefs = {
            "user_id": user.user_id,
            "tier_limit_alerts": True,
            "rate_limit_alerts": True,
            "payment_alerts": True,
            "alert_threshold_percent": 80
        }
    
    return {
        "preferences": prefs,
        "email_enabled": EMAIL_ENABLED,
        "email": user.email
    }

@alerts_router.put("/preferences")
async def update_alert_preferences(request: Request, update: AlertPreferencesUpdate):
    """Update user's alert preferences"""
    user = await require_auth(request)
    
    # Build update dict with only provided fields
    update_data = {k: v for k, v in update.dict().items() if v is not None}
    
    if not update_data:
        raise HTTPException(status_code=400, detail="No preferences to update")
    
    update_data["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.alert_preferences.update_one(
        {"user_id": user.user_id},
        {
            "$set": update_data,
            "$setOnInsert": {
                "user_id": user.user_id,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
        },
        upsert=True
    )
    
    # Get updated prefs
    prefs = await db.alert_preferences.find_one(
        {"user_id": user.user_id},
        {"_id": 0}
    )
    
    return {"message": "Preferences updated", "preferences": prefs}

@alerts_router.post("/test-email")
async def test_email_alert(request: Request):
    """Send a test email to verify email configuration"""
    user = await require_auth(request)
    
    if not EMAIL_ENABLED:
        return {
            "status": "skipped",
            "message": "Email notifications are disabled. Set RESEND_API_KEY to enable.",
            "email_enabled": False
        }
    
    # Send test email
    test_content = EmailTemplates.base_template(
        "Test Email Alert",
        """
        <p style="color: #ccc; line-height: 1.6;">
            This is a test email from NEXUS AI Agent Marketplace.
        </p>
        <p style="color: #ccc; line-height: 1.6;">
            If you received this email, your email notifications are configured correctly!
        </p>
        <div style="background-color: rgba(124, 58, 237, 0.1); border-radius: 8px; padding: 20px; margin-top: 20px;">
            <p style="color: #7c3aed; margin: 0; font-weight: 600;">Email Notification Types:</p>
            <ul style="color: #ccc; margin: 10px 0 0; padding-left: 20px;">
                <li>Tier limit warnings (when agents approach daily limits)</li>
                <li>Rate limit alerts (when agents hit rate limits)</li>
                <li>Payment failure notifications</li>
            </ul>
        </div>
        """,
        "You can manage your alert preferences in the dashboard settings."
    )
    
    result = await send_email_notification(
        to_email=user.email,
        subject="[NEXUS] ✅ Test Email - Notifications Working!",
        html_content=test_content
    )
    
    return result

@alerts_router.get("/status")
async def get_email_status(request: Request):
    """Get email service status"""
    user = await require_auth(request)
    
    return {
        "email_enabled": EMAIL_ENABLED,
        "sender_email": SENDER_EMAIL if EMAIL_ENABLED else None,
        "user_email": user.email,
        "note": "Set RESEND_API_KEY environment variable to enable email notifications" if not EMAIL_ENABLED else "Email notifications are enabled"
    }

# ============ X402 PROTOCOL INTEGRATION ============

# x402 Ecosystem Tools (from x402.org)
X402_ECOSYSTEM_TOOLS = {
    "clients": [
        {
            "name": "x402 TypeScript Client",
            "description": "Official TypeScript SDK for x402 client integration",
            "url": "https://github.com/coinbase/x402",
            "type": "sdk",
            "languages": ["TypeScript", "JavaScript"],
            "networks": ["base-mainnet", "ethereum", "polygon"]
        },
        {
            "name": "x402 Go Client",
            "description": "Go SDK for x402 payment flows",
            "url": "https://github.com/coinbase/x402",
            "type": "sdk",
            "languages": ["Go"],
            "networks": ["base-mainnet", "ethereum"]
        }
    ],
    "servers": [
        {
            "name": "Express Middleware",
            "description": "x402 payment middleware for Express.js servers",
            "url": "https://www.npmjs.com/package/@x402/express-middleware",
            "type": "middleware",
            "frameworks": ["Express", "Node.js"]
        },
        {
            "name": "Hono Middleware",
            "description": "x402 payment middleware for Hono framework",
            "url": "https://www.npmjs.com/package/@x402/hono-middleware",
            "type": "middleware",
            "frameworks": ["Hono", "Cloudflare Workers"]
        }
    ],
    "wallets": [
        {
            "name": "Coinbase Wallet",
            "description": "Self-custody wallet with x402 support",
            "url": "https://www.coinbase.com/wallet",
            "type": "wallet",
            "networks": ["base-mainnet", "ethereum", "polygon", "solana"]
        },
        {
            "name": "MetaMask",
            "description": "Popular browser wallet for EVM chains",
            "url": "https://metamask.io",
            "type": "wallet",
            "networks": ["base-mainnet", "ethereum", "polygon"]
        }
    ],
    "analytics": [
        {
            "name": "x402scan",
            "description": "Ecosystem explorer and analytics for x402 payments",
            "url": "https://x402scan.com",
            "type": "analytics",
            "features": ["Transaction tracking", "Server activity", "Usage analytics"]
        },
        {
            "name": "x402 Index",
            "description": "Directory of x402-enabled services and APIs",
            "url": "https://x402index.com",
            "type": "directory",
            "features": ["Service discovery", "Pricing info", "Category filtering"]
        }
    ]
}

# Supported x402 networks
X402_NETWORKS = {
    "base-mainnet": {"name": "Base", "chain_id": 8453, "explorer": "https://basescan.org"},
    "base-sepolia": {"name": "Base Sepolia (Testnet)", "chain_id": 84532, "explorer": "https://sepolia.basescan.org"},
    "ethereum": {"name": "Ethereum", "chain_id": 1, "explorer": "https://etherscan.io"},
    "polygon": {"name": "Polygon", "chain_id": 137, "explorer": "https://polygonscan.com"}
}

# Mock x402scan trending data (in production, fetch from x402scan API)
async def get_x402scan_trending():
    """Get trending services from x402scan (mocked for MVP)"""
    # In production, this would fetch from x402scan.com API
    # For now, return mock trending data
    return [
        {
            "resource_id": "x402_res_ai_image_gen",
            "name": "AI Image Generator",
            "description": "Generate images using AI models",
            "price_usd": 0.05,
            "network": "base-mainnet",
            "payment_address": "0x1234...5678",
            "24h_transactions": 1250,
            "24h_volume_usd": 62.50,
            "trending_rank": 1,
            "verified": True,
            "x402scan_url": f"{X402_SCAN_BASE_URL}/resource/x402_res_ai_image_gen"
        },
        {
            "resource_id": "x402_res_llm_api",
            "name": "LLM API Access",
            "description": "Pay-per-token LLM inference",
            "price_usd": 0.001,
            "network": "base-mainnet",
            "payment_address": "0xabcd...ef01",
            "24h_transactions": 8500,
            "24h_volume_usd": 85.00,
            "trending_rank": 2,
            "verified": True,
            "x402scan_url": f"{X402_SCAN_BASE_URL}/resource/x402_res_llm_api"
        },
        {
            "resource_id": "x402_res_data_feed",
            "name": "Real-time Data Feed",
            "description": "Premium market data feed",
            "price_usd": 0.10,
            "network": "base-mainnet",
            "payment_address": "0x9876...5432",
            "24h_transactions": 450,
            "24h_volume_usd": 45.00,
            "trending_rank": 3,
            "verified": True,
            "x402scan_url": f"{X402_SCAN_BASE_URL}/resource/x402_res_data_feed"
        }
    ]

@x402_router.get("/ecosystem/tools")
async def get_ecosystem_tools(category: Optional[str] = None):
    """
    Get x402 ecosystem tools from x402.org directory.
    Returns recommended clients, SDKs, wallets, and analytics tools.
    """
    if category and category in X402_ECOSYSTEM_TOOLS:
        return {
            "category": category,
            "tools": X402_ECOSYSTEM_TOOLS[category],
            "source": X402_ECOSYSTEM_URL
        }
    
    return {
        "categories": list(X402_ECOSYSTEM_TOOLS.keys()),
        "tools": X402_ECOSYSTEM_TOOLS,
        "source": X402_ECOSYSTEM_URL,
        "note": "Official x402.org ecosystem directory"
    }

@x402_router.get("/ecosystem/networks")
async def get_supported_networks():
    """Get supported x402 networks and their configurations"""
    return {
        "networks": X402_NETWORKS,
        "default": "base-mainnet",
        "note": "x402 supports EVM chains with stablecoin payments"
    }

@x402_router.get("/scan/trending")
async def get_trending_services():
    """
    Get trending x402 services from x402scan.
    Returns top services by transaction volume and activity.
    """
    trending = await get_x402scan_trending()
    
    return {
        "trending": trending,
        "source": X402_SCAN_BASE_URL,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "note": "Trending data from x402scan ecosystem explorer"
    }

@x402_router.get("/scan/service/{service_id}")
async def get_x402scan_service_info(service_id: str):
    """
    Get x402scan verification and analytics for a marketplace service.
    """
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Build x402scan links
    x402_info = {
        "service_id": service_id,
        "service_name": service["name"],
        "x402_enabled": service.get("x402_enabled", False),
        "x402_resource_id": service.get("x402_resource_id"),
        "x402_payment_address": service.get("x402_payment_address"),
        "x402_network": service.get("x402_network", "base-mainnet"),
        "x402_asset": service.get("x402_asset", "USDC"),
        "x402scan_verified": service.get("x402scan_verified", False),
        "links": {
            "x402scan_resource": f"{X402_SCAN_BASE_URL}/resource/{service.get('x402_resource_id')}" if service.get("x402_resource_id") else None,
            "x402scan_address": f"{X402_SCAN_BASE_URL}/address/{service.get('x402_payment_address')}" if service.get("x402_payment_address") else None,
            "network_explorer": X402_NETWORKS.get(service.get("x402_network", "base-mainnet"), {}).get("explorer")
        }
    }
    
    # Mock analytics (in production, fetch from x402scan API)
    if service.get("x402_enabled"):
        x402_info["analytics"] = {
            "24h_transactions": service.get("total_requests", 0) % 100,  # Mock
            "24h_volume_usd": round(service.get("total_revenue", 0) * 0.1, 2),  # Mock
            "total_transactions": service.get("total_requests", 0),
            "total_volume_usd": round(service.get("total_revenue", 0), 2)
        }
    
    return x402_info

@x402_router.put("/service/{service_id}/x402-config")
async def configure_x402_service(service_id: str, request: Request):
    """
    Configure x402 protocol settings for a service.
    Enables x402 payment verification layer.
    """
    user = await require_auth(request)
    body = await request.json()
    
    # Verify ownership
    service = await db.services.find_one(
        {"service_id": service_id, "provider_id": user.user_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found or not owned by you")
    
    # Validate network
    network = body.get("x402_network", "base-mainnet")
    if network not in X402_NETWORKS:
        raise HTTPException(status_code=400, detail=f"Invalid network. Supported: {list(X402_NETWORKS.keys())}")
    
    # Generate x402 resource ID if not provided
    x402_resource_id = body.get("x402_resource_id") or f"x402_res_{service_id}"
    
    update_data = {
        "x402_enabled": body.get("x402_enabled", True),
        "x402_resource_id": x402_resource_id,
        "x402_payment_address": body.get("x402_payment_address"),
        "x402_network": network,
        "x402_asset": body.get("x402_asset", "USDC"),
        "x402scan_url": f"{X402_SCAN_BASE_URL}/resource/{x402_resource_id}"
    }
    
    await db.services.update_one(
        {"service_id": service_id},
        {"$set": update_data}
    )
    
    return {
        "message": "x402 configuration updated",
        "service_id": service_id,
        "x402_config": update_data
    }

@x402_router.post("/import/trending")
async def import_trending_to_marketplace(request: Request):
    """
    Import trending x402scan services as marketplace listings.
    Creates structured listings with pricing, MCP tooling, and payment flows.
    Admin/provider endpoint.
    """
    user = await require_auth(request)
    
    trending = await get_x402scan_trending()
    imported = []
    
    for item in trending:
        # Check if already exists
        existing = await db.services.find_one(
            {"x402_resource_id": item["resource_id"]},
            {"_id": 0, "service_id": 1}
        )
        
        if existing:
            imported.append({
                "resource_id": item["resource_id"],
                "status": "already_exists",
                "service_id": existing["service_id"]
            })
            continue
        
        # Create new marketplace listing
        service_id = f"svc_{uuid.uuid4().hex[:16]}"
        new_service = {
            "service_id": service_id,
            "provider_id": user.user_id,
            "provider_name": user.name,
            "name": item["name"],
            "description": item["description"],
            "endpoint_url": f"https://api.example.com/{item['resource_id']}",  # Placeholder
            "input_schema": {"type": "object", "properties": {}},
            "output_schema": {"type": "object", "properties": {}},
            "price_per_request": item["price_usd"],
            "category": "imported",
            "tags": ["x402", "imported", "trending"],
            "status": "pending",  # Needs review
            "total_requests": 0,
            "total_revenue": 0.0,
            # x402 fields
            "x402_enabled": True,
            "x402_resource_id": item["resource_id"],
            "x402_payment_address": item["payment_address"],
            "x402_network": item["network"],
            "x402_asset": "USDC",
            "x402scan_verified": item["verified"],
            "x402scan_url": item["x402scan_url"],
            "created_at": datetime.now(timezone.utc).isoformat(),
            "imported_from": "x402scan",
            "import_data": {
                "24h_transactions": item["24h_transactions"],
                "24h_volume_usd": item["24h_volume_usd"],
                "trending_rank": item["trending_rank"]
            }
        }
        
        await db.services.insert_one(new_service)
        imported.append({
            "resource_id": item["resource_id"],
            "status": "imported",
            "service_id": service_id,
            "name": item["name"]
        })
    
    return {
        "message": f"Processed {len(trending)} trending services",
        "imported": imported,
        "note": "Imported services have 'pending' status and need review"
    }

@x402_router.get("/registry")
async def get_x402_enabled_services(
    category: Optional[str] = None,
    network: Optional[str] = None,
    verified_only: bool = False
):
    """
    Get all x402-enabled services in the marketplace.
    Filterable by category, network, and verification status.
    """
    query = {"x402_enabled": True, "status": "active"}
    
    if category:
        query["category"] = category
    if network:
        query["x402_network"] = network
    if verified_only:
        query["x402scan_verified"] = True
    
    services = await db.services.find(
        query,
        {"_id": 0}
    ).to_list(100)
    
    # Add x402scan links
    for svc in services:
        svc["x402scan_links"] = {
            "resource": f"{X402_SCAN_BASE_URL}/resource/{svc.get('x402_resource_id')}" if svc.get("x402_resource_id") else None,
            "address": f"{X402_SCAN_BASE_URL}/address/{svc.get('x402_payment_address')}" if svc.get("x402_payment_address") else None
        }
    
    return {
        "services": services,
        "count": len(services),
        "filters": {
            "category": category,
            "network": network,
            "verified_only": verified_only
        }
    }

@x402_router.get("/payment-instructions/{service_id}")
async def get_x402_payment_instructions(service_id: str):
    """
    Get x402 payment instructions for a service.
    Returns the payment details needed for x402 protocol flow.
    """
    service = await db.services.find_one(
        {"service_id": service_id, "status": "active"},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    if not service.get("x402_enabled"):
        raise HTTPException(status_code=400, detail="Service does not support x402 payments")
    
    network_config = X402_NETWORKS.get(service.get("x402_network", "base-mainnet"), {})
    
    return {
        "x402_version": "1",
        "scheme": "exact",
        "network": service.get("x402_network", "base-mainnet"),
        "payment_details": {
            "recipient": service.get("x402_payment_address"),
            "amount": str(service["price_per_request"]),
            "asset": service.get("x402_asset", "USDC"),
            "chain_id": network_config.get("chain_id")
        },
        "service": {
            "id": service_id,
            "name": service["name"],
            "endpoint": service["endpoint_url"]
        },
        "verification": {
            "x402scan_url": service.get("x402scan_url"),
            "verified": service.get("x402scan_verified", False)
        },
        "note": "Use this data to construct x402 payment header"
    }

# ============ MCP REGISTRY INTEGRATION ============

# Cache for MCP Registry data
mcp_registry_cache = {
    "servers": [],
    "last_fetched": None,
    "cache_duration_seconds": 3600  # 1 hour cache
}

async def fetch_mcp_registry_servers(limit: int = 100, cursor: Optional[str] = None) -> dict:
    """Fetch servers from the official MCP Registry"""
    try:
        url = f"{MCP_REGISTRY_BASE_URL}/{MCP_REGISTRY_API_VERSION}/servers"
        params = {"limit": limit}
        if cursor:
            params["cursor"] = cursor
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url, params=params)
            
            if response.status_code == 200:
                return response.json()
            else:
                logger.warning(f"MCP Registry returned status {response.status_code}")
                return {"servers": [], "metadata": {"count": 0}}
    except Exception as e:
        logger.error(f"Failed to fetch MCP Registry: {str(e)}")
        return {"servers": [], "metadata": {"count": 0, "error": str(e)}}

async def fetch_mcp_server_details(server_name: str, version: str = "latest") -> dict:
    """Fetch detailed metadata for a specific MCP server"""
    try:
        url = f"{MCP_REGISTRY_BASE_URL}/{MCP_REGISTRY_API_VERSION}/servers/{server_name}/versions/{version}"
        
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.get(url)
            
            if response.status_code == 200:
                return response.json()
            else:
                return {"error": f"Server not found or error: {response.status_code}"}
    except Exception as e:
        logger.error(f"Failed to fetch MCP server details: {str(e)}")
        return {"error": str(e)}

def map_mcp_server_to_service(mcp_server: dict) -> dict:
    """Map MCP Registry server metadata to marketplace service format"""
    # Extract relevant fields from MCP server metadata
    server_name = mcp_server.get("name", "")
    
    return {
        "name": mcp_server.get("title") or mcp_server.get("name", "Unknown"),
        "description": mcp_server.get("description", "MCP server from official registry"),
        "mcp_server_name": server_name,
        "mcp_version": mcp_server.get("version", "latest"),
        "category": determine_category_from_mcp(mcp_server),
        "tags": extract_tags_from_mcp(mcp_server),
        "connection_info": {
            "type": determine_connection_type(mcp_server),
            "packages": mcp_server.get("packages", {}),
            "repository": mcp_server.get("repository", {})
        },
        "suggested_price": 0.01,  # Default suggested price
        "mcp_registry_url": f"{MCP_REGISTRY_BASE_URL}/?q={server_name}",
        "source": "mcp_registry"
    }

def determine_category_from_mcp(server: dict) -> str:
    """Determine service category from MCP server metadata"""
    name = (server.get("name", "") + server.get("description", "")).lower()
    
    if any(kw in name for kw in ["database", "sql", "postgres", "mysql", "mongo"]):
        return "database"
    elif any(kw in name for kw in ["file", "filesystem", "storage", "s3"]):
        return "storage"
    elif any(kw in name for kw in ["api", "http", "rest", "graphql"]):
        return "api"
    elif any(kw in name for kw in ["ai", "llm", "gpt", "claude", "model"]):
        return "ai"
    elif any(kw in name for kw in ["search", "google", "bing", "web"]):
        return "search"
    elif any(kw in name for kw in ["github", "git", "code", "repo"]):
        return "developer"
    elif any(kw in name for kw in ["slack", "discord", "email", "notification"]):
        return "communication"
    else:
        return "general"

def extract_tags_from_mcp(server: dict) -> list:
    """Extract tags from MCP server metadata"""
    tags = ["mcp", "imported"]
    
    # Add from packages
    packages = server.get("packages", {})
    if "npm" in packages:
        tags.append("npm")
    if "docker" in packages:
        tags.append("docker")
    if "pip" in packages:
        tags.append("python")
    
    return tags

def determine_connection_type(server: dict) -> str:
    """Determine connection type from MCP server packages"""
    packages = server.get("packages", {})
    if "docker" in packages:
        return "docker"
    elif "npm" in packages:
        return "npm"
    elif "pip" in packages:
        return "pip"
    else:
        return "stdio"

@mcp_registry_router.get("/servers")
async def get_mcp_registry_servers(
    limit: int = 50,
    cursor: Optional[str] = None,
    use_cache: bool = True
):
    """
    Fetch available MCP servers from the official MCP Registry.
    Returns servers with metadata for discovery and import.
    """
    # Check cache
    now = datetime.now(timezone.utc)
    if (use_cache and 
        mcp_registry_cache["last_fetched"] and 
        mcp_registry_cache["servers"] and
        (now - mcp_registry_cache["last_fetched"]).total_seconds() < mcp_registry_cache["cache_duration_seconds"]):
        return {
            "servers": mcp_registry_cache["servers"][:limit],
            "cached": True,
            "cache_age_seconds": int((now - mcp_registry_cache["last_fetched"]).total_seconds()),
            "source": MCP_REGISTRY_BASE_URL
        }
    
    # Fetch from registry
    result = await fetch_mcp_registry_servers(limit=limit, cursor=cursor)
    raw_servers = result.get("servers", [])
    
    # Map servers to flat structure for frontend
    mapped_servers = []
    for item in raw_servers:
        # Handle nested structure: { server: {...}, _meta: {...} }
        server_data = item.get("server", item) if isinstance(item, dict) else item
        mapped = map_mcp_server_to_service(server_data)
        mapped_servers.append(mapped)
    
    # Update cache with mapped servers
    if mapped_servers:
        mcp_registry_cache["servers"] = mapped_servers
        mcp_registry_cache["last_fetched"] = now
    
    return {
        "servers": mapped_servers,
        "metadata": result.get("metadata", {}),
        "cached": False,
        "source": MCP_REGISTRY_BASE_URL
    }

@mcp_registry_router.get("/servers/{server_name}")
async def get_mcp_server_details(server_name: str, version: str = "latest"):
    """
    Get detailed metadata for a specific MCP server.
    Use this to pre-fill service registration forms.
    """
    details = await fetch_mcp_server_details(server_name, version)
    
    if "error" in details:
        raise HTTPException(status_code=404, detail=details["error"])
    
    # Map to marketplace format
    mapped = map_mcp_server_to_service(details)
    
    return {
        "raw": details,
        "mapped": mapped,
        "prefill_ready": True,
        "note": "Use 'mapped' fields to pre-fill service registration"
    }

@mcp_registry_router.get("/suggestions")
async def get_mcp_import_suggestions(category: Optional[str] = None, limit: int = 20):
    """
    Get suggestions for MCP servers to import into the marketplace.
    Filters by category and checks which ones aren't already imported.
    """
    # Fetch from registry
    result = await fetch_mcp_registry_servers(limit=100)
    servers = result.get("servers", [])
    
    # Map to marketplace format
    suggestions = []
    for server in servers:
        mapped = map_mcp_server_to_service(server)
        
        # Filter by category if specified
        if category and mapped["category"] != category:
            continue
        
        # Check if already imported
        existing = await db.services.find_one(
            {"mcp_server_name": server.get("name")},
            {"_id": 0, "service_id": 1}
        )
        
        mapped["already_imported"] = existing is not None
        mapped["existing_service_id"] = existing.get("service_id") if existing else None
        suggestions.append(mapped)
        
        if len(suggestions) >= limit:
            break
    
    return {
        "suggestions": suggestions,
        "total_available": len(servers),
        "filters": {"category": category, "limit": limit}
    }

@mcp_registry_router.post("/import/{server_name}")
async def import_mcp_server(server_name: str, request: Request):
    """
    Import an MCP server from the registry into the marketplace.
    Pre-fills name, description, and connection info.
    """
    user = await require_auth(request)
    body = await request.json() if request.headers.get("content-type") == "application/json" else {}
    
    # Check if already imported
    existing = await db.services.find_one(
        {"mcp_server_name": server_name},
        {"_id": 0, "service_id": 1, "name": 1}
    )
    
    if existing:
        return {
            "status": "already_exists",
            "service_id": existing["service_id"],
            "name": existing["name"],
            "message": "This MCP server is already imported"
        }
    
    # Fetch server details
    details = await fetch_mcp_server_details(server_name)
    
    if "error" in details:
        raise HTTPException(status_code=404, detail=f"MCP server not found: {details['error']}")
    
    # Map to service format
    mapped = map_mcp_server_to_service(details)
    
    # Create service
    service_id = f"svc_{uuid.uuid4().hex[:16]}"
    new_service = {
        "service_id": service_id,
        "provider_id": user.user_id,
        "provider_name": user.name,
        "name": body.get("name") or mapped["name"],
        "description": body.get("description") or mapped["description"],
        "endpoint_url": body.get("endpoint_url", f"mcp://{server_name}"),
        "input_schema": body.get("input_schema", {"type": "object", "properties": {}}),
        "output_schema": body.get("output_schema", {"type": "object", "properties": {}}),
        "price_per_request": body.get("price_per_request", mapped["suggested_price"]),
        "category": body.get("category") or mapped["category"],
        "tags": list(set(body.get("tags", []) + mapped["tags"])),
        "status": "pending",  # Needs configuration
        "total_requests": 0,
        "total_revenue": 0.0,
        # MCP Registry fields
        "mcp_server_name": server_name,
        "mcp_version": mapped["mcp_version"],
        "mcp_connection_info": mapped["connection_info"],
        "mcp_registry_url": mapped["mcp_registry_url"],
        "imported_from": "mcp_registry",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.services.insert_one(new_service)
    
    return {
        "status": "imported",
        "service_id": service_id,
        "service": {k: v for k, v in new_service.items() if k != "_id"},
        "message": "MCP server imported. Configure endpoint and pricing, then activate."
    }

@mcp_registry_router.get("/categories")
async def get_mcp_categories():
    """Get available MCP server categories for filtering"""
    return {
        "categories": [
            {"id": "general", "name": "General", "description": "General purpose MCP servers"},
            {"id": "database", "name": "Database", "description": "Database and data access tools"},
            {"id": "storage", "name": "Storage", "description": "File and storage services"},
            {"id": "api", "name": "API", "description": "API and web service integrations"},
            {"id": "ai", "name": "AI/ML", "description": "AI and machine learning tools"},
            {"id": "search", "name": "Search", "description": "Search engines and discovery"},
            {"id": "developer", "name": "Developer", "description": "Development and code tools"},
            {"id": "communication", "name": "Communication", "description": "Messaging and notifications"}
        ]
    }

@mcp_registry_router.get("/popular-imports")
async def get_popular_imports(limit: int = 10):
    """
    Get popular MCP server imports based on aggregate import frequency.
    Returns tiered indicators (frequently_imported, popular, trending) rather than exact counts.
    This is meant as a discovery signal, not a social popularity metric.
    """
    # Aggregate import counts from services collection
    pipeline = [
        {"$match": {"mcp_server_name": {"$exists": True, "$ne": None}}},
        {"$group": {
            "_id": "$mcp_server_name",
            "import_count": {"$sum": 1},
            "sample_service": {"$first": {
                "name": "$name",
                "description": "$description",
                "category": "$category",
                "tags": "$tags"
            }}
        }},
        {"$sort": {"import_count": -1}},
        {"$limit": limit}
    ]
    
    results = await db.services.aggregate(pipeline).to_list(length=limit)
    
    # Convert to tiered indicators
    popular_imports = []
    for idx, item in enumerate(results):
        count = item.get("import_count", 0)
        
        # Determine tier based on relative position and count
        if count >= 5 or idx == 0:
            tier = "frequently_imported"
        elif count >= 2:
            tier = "popular"
        else:
            tier = "trending"
        
        popular_imports.append({
            "mcp_server_name": item["_id"],
            "tier": tier,
            "name": item.get("sample_service", {}).get("name", item["_id"]),
            "description": item.get("sample_service", {}).get("description", ""),
            "category": item.get("sample_service", {}).get("category", "general"),
            "tags": item.get("sample_service", {}).get("tags", [])
        })
    
    return {
        "popular_imports": popular_imports,
        "total_unique_imports": len(results)
    }

@mcp_registry_router.post("/refresh-cache")
async def refresh_mcp_registry_cache(request: Request):
    """Force refresh the MCP Registry cache"""
    user = await require_auth(request)
    
    result = await fetch_mcp_registry_servers(limit=100)
    raw_servers = result.get("servers", [])
    
    # Map servers to flat structure
    mapped_servers = []
    for item in raw_servers:
        server_data = item.get("server", item) if isinstance(item, dict) else item
        mapped = map_mcp_server_to_service(server_data)
        mapped_servers.append(mapped)
    
    mcp_registry_cache["servers"] = mapped_servers
    mcp_registry_cache["last_fetched"] = datetime.now(timezone.utc)
    
    return {
        "status": "refreshed",
        "servers_count": len(mcp_registry_cache["servers"]),
        "refreshed_at": mcp_registry_cache["last_fetched"].isoformat()
    }

# ============ EXTERNAL INTEGRATIONS ROUTER ============

# Cache for GitHub metadata to avoid rate limiting
github_metadata_cache: Dict[str, Dict[str, Any]] = {}

def parse_github_url(url: str) -> Optional[Dict[str, str]]:
    """Parse GitHub URL to extract owner and repo"""
    if not url:
        return None
    patterns = [
        r'github\.com/([^/]+)/([^/]+?)(?:\.git)?(?:/.*)?$',
        r'github\.com/([^/]+)/([^/]+)$'
    ]
    import re
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return {"owner": match.group(1), "repo": match.group(2).rstrip('.git')}
    return None

@integrations_router.get("/github/metadata")
async def fetch_github_metadata(repo_url: str):
    """
    Fetch GitHub repository metadata with caching.
    Returns live data when available, indicates if manual entry is needed.
    """
    parsed = parse_github_url(repo_url)
    if not parsed:
        return {"success": False, "error": "Invalid GitHub URL", "requires_manual": True}
    
    cache_key = f"{parsed['owner']}/{parsed['repo']}"
    now = datetime.now(timezone.utc)
    
    # Check cache
    if cache_key in github_metadata_cache:
        cached = github_metadata_cache[cache_key]
        cache_age = (now - cached["cached_at"]).total_seconds()
        if cache_age < GITHUB_METADATA_CACHE_SECONDS:
            return {
                "success": True,
                "metadata": cached["data"],
                "is_cached": True,
                "cache_age_seconds": int(cache_age),
                "is_manual": False
            }
    
    # Fetch from GitHub API
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{GITHUB_API_BASE}/repos/{parsed['owner']}/{parsed['repo']}",
                headers={"Accept": "application/vnd.github.v3+json"},
                timeout=10.0
            )
            
            if response.status_code == 200:
                data = response.json()
                metadata = {
                    "owner": parsed["owner"],
                    "repo": parsed["repo"],
                    "full_name": data.get("full_name"),
                    "description": data.get("description"),
                    "stars": data.get("stargazers_count", 0),
                    "forks": data.get("forks_count", 0),
                    "watchers": data.get("watchers_count", 0),
                    "open_issues": data.get("open_issues_count", 0),
                    "language": data.get("language"),
                    "license": data.get("license", {}).get("spdx_id") if data.get("license") else None,
                    "topics": data.get("topics", []),
                    "last_updated": data.get("updated_at"),
                    "created_at": data.get("created_at"),
                    "default_branch": data.get("default_branch", "main"),
                    "html_url": data.get("html_url"),
                    "is_manual": False
                }
                
                # Cache the result
                github_metadata_cache[cache_key] = {
                    "data": metadata,
                    "cached_at": now
                }
                
                return {
                    "success": True,
                    "metadata": metadata,
                    "is_cached": False,
                    "is_manual": False
                }
            
            elif response.status_code == 404:
                return {
                    "success": False,
                    "error": "Repository not found or private",
                    "requires_manual": True
                }
            elif response.status_code == 403:
                return {
                    "success": False,
                    "error": "GitHub API rate limited",
                    "requires_manual": True
                }
            else:
                return {
                    "success": False,
                    "error": f"GitHub API error: {response.status_code}",
                    "requires_manual": True
                }
    except Exception as e:
        logger.error(f"GitHub API error: {e}")
        return {
            "success": False,
            "error": "Failed to connect to GitHub API",
            "requires_manual": True
        }

@integrations_router.get("/github/readme")
async def fetch_github_readme(repo_url: str):
    """Fetch README content from GitHub for importing listing info"""
    parsed = parse_github_url(repo_url)
    if not parsed:
        return {"success": False, "error": "Invalid GitHub URL"}
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{GITHUB_API_BASE}/repos/{parsed['owner']}/{parsed['repo']}/readme",
                headers={"Accept": "application/vnd.github.v3+json"},
                timeout=10.0
            )
            
            if response.status_code == 200:
                data = response.json()
                # Decode base64 content
                import base64
                content = base64.b64decode(data.get("content", "")).decode("utf-8")
                
                # Extract title and description from README
                lines = content.split("\n")
                title = None
                description = []
                in_description = False
                
                for line in lines[:30]:  # Only check first 30 lines
                    line = line.strip()
                    if line.startswith("# ") and not title:
                        title = line[2:].strip()
                        in_description = True
                    elif in_description and line and not line.startswith("#"):
                        description.append(line)
                        if len(description) >= 3:
                            break
                
                return {
                    "success": True,
                    "title": title,
                    "description": " ".join(description)[:500],
                    "raw_content": content[:2000]  # First 2000 chars
                }
            else:
                return {"success": False, "error": "README not found"}
    except Exception as e:
        logger.error(f"GitHub README error: {e}")
        return {"success": False, "error": str(e)}

@integrations_router.post("/openapi/validate")
async def validate_openapi_spec(request: Request):
    """Validate an OpenAPI specification from URL or direct JSON"""
    body = await request.json()
    spec_url = body.get("spec_url")
    spec_json = body.get("spec_json")
    
    spec = None
    
    if spec_url:
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(spec_url, timeout=15.0)
                if response.status_code == 200:
                    content_type = response.headers.get("content-type", "")
                    if "yaml" in content_type or spec_url.endswith((".yaml", ".yml")):
                        import yaml
                        spec = yaml.safe_load(response.text)
                    else:
                        spec = response.json()
                else:
                    return {"success": False, "error": f"Failed to fetch spec: {response.status_code}"}
        except Exception as e:
            return {"success": False, "error": f"Failed to fetch spec: {str(e)}"}
    elif spec_json:
        spec = spec_json
    else:
        return {"success": False, "error": "Provide spec_url or spec_json"}
    
    # Validate OpenAPI structure
    try:
        validation_result = {
            "is_valid": True,
            "openapi_version": spec.get("openapi") or spec.get("swagger"),
            "info": spec.get("info", {}),
            "endpoints_count": 0,
            "endpoints": [],
            "warnings": []
        }
        
        # Check required fields
        if not validation_result["openapi_version"]:
            validation_result["is_valid"] = False
            validation_result["warnings"].append("Missing openapi/swagger version")
        
        if not spec.get("info", {}).get("title"):
            validation_result["warnings"].append("Missing info.title")
        
        # Count and list endpoints
        paths = spec.get("paths", {})
        for path, methods in paths.items():
            if isinstance(methods, dict):
                for method, details in methods.items():
                    if method.lower() in ["get", "post", "put", "patch", "delete", "options", "head"]:
                        validation_result["endpoints_count"] += 1
                        validation_result["endpoints"].append({
                            "path": path,
                            "method": method.upper(),
                            "summary": details.get("summary") or details.get("operationId", ""),
                            "description": details.get("description", "")[:200]
                        })
        
        if validation_result["endpoints_count"] == 0:
            validation_result["warnings"].append("No endpoints found in spec")
        
        return {
            "success": True,
            "validation": validation_result,
            "spec": spec  # Return full spec for storage
        }
    except Exception as e:
        return {"success": False, "error": f"Invalid OpenAPI structure: {str(e)}"}

@integrations_router.get("/huggingface/model")
async def fetch_huggingface_model(model_id: str):
    """Fetch Hugging Face model metadata"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{HUGGINGFACE_API_BASE}/models/{model_id}",
                timeout=10.0
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "metadata": {
                        "model_id": data.get("modelId") or data.get("id"),
                        "author": data.get("author"),
                        "pipeline_tag": data.get("pipeline_tag"),
                        "tags": data.get("tags", []),
                        "downloads": data.get("downloads", 0),
                        "likes": data.get("likes", 0),
                        "library_name": data.get("library_name"),
                        "last_modified": data.get("lastModified"),
                        "url": f"https://huggingface.co/{model_id}"
                    }
                }
            elif response.status_code == 404:
                return {"success": False, "error": "Model not found"}
            else:
                return {"success": False, "error": f"API error: {response.status_code}"}
    except Exception as e:
        logger.error(f"Hugging Face API error: {e}")
        return {"success": False, "error": str(e)}

@integrations_router.get("/huggingface/space")
async def fetch_huggingface_space(space_id: str):
    """Fetch Hugging Face Space metadata"""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{HUGGINGFACE_API_BASE}/spaces/{space_id}",
                timeout=10.0
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "metadata": {
                        "space_id": data.get("id"),
                        "author": data.get("author"),
                        "sdk": data.get("sdk"),
                        "tags": data.get("tags", []),
                        "likes": data.get("likes", 0),
                        "last_modified": data.get("lastModified"),
                        "url": f"https://huggingface.co/spaces/{space_id}"
                    }
                }
            elif response.status_code == 404:
                return {"success": False, "error": "Space not found"}
            else:
                return {"success": False, "error": f"API error: {response.status_code}"}
    except Exception as e:
        logger.error(f"Hugging Face Space API error: {e}")
        return {"success": False, "error": str(e)}

@integrations_router.get("/compatibility-badges")
async def get_compatibility_badges(service_id: str):
    """Get all compatibility badges for a service"""
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    badges = []
    
    # GitHub badge
    if service.get("github_repo_url"):
        github_meta = service.get("github_metadata", {})
        badges.append({
            "type": "github",
            "label": "GitHub",
            "url": service["github_repo_url"],
            "stars": github_meta.get("stars"),
            "is_manual": github_meta.get("is_manual", False)
        })
    
    # OpenAPI badge
    if service.get("openapi_spec") or service.get("openapi_spec_url"):
        badges.append({
            "type": "openapi",
            "label": "OpenAPI",
            "has_interactive_docs": bool(service.get("openapi_spec"))
        })
    
    # Postman badge
    if service.get("postman_collection_url"):
        badges.append({
            "type": "postman",
            "label": "Postman Collection",
            "url": service["postman_collection_url"]
        })
    
    # MCP badge
    if service.get("mcp_compatible") or service.get("mcp_server_name"):
        badges.append({
            "type": "mcp",
            "label": "MCP Compatible",
            "server_name": service.get("mcp_server_name")
        })
    
    # LangChain badge
    if service.get("langchain_compatible"):
        badges.append({
            "type": "langchain",
            "label": "LangChain",
            "has_snippet": bool(service.get("langchain_snippet"))
        })
    
    # LlamaIndex badge
    if service.get("llamaindex_compatible"):
        badges.append({
            "type": "llamaindex",
            "label": "LlamaIndex",
            "has_snippet": bool(service.get("llamaindex_snippet"))
        })
    
    # Hugging Face badge
    if service.get("huggingface_model_id") or service.get("huggingface_space_id"):
        badges.append({
            "type": "huggingface",
            "label": "Hugging Face",
            "model_id": service.get("huggingface_model_id"),
            "space_id": service.get("huggingface_space_id")
        })
    
    # x402 badge
    if service.get("x402_enabled"):
        badges.append({
            "type": "x402",
            "label": "x402 Payments",
            "network": service.get("x402_network"),
            "verified": service.get("x402scan_verified", False)
        })
    
    return {"badges": badges, "total": len(badges)}

@integrations_router.post("/generate-snippets")
async def generate_framework_snippets(request: Request):
    """Generate usage snippets for LangChain and LlamaIndex"""
    body = await request.json()
    service_name = body.get("service_name", "my_service")
    endpoint_url = body.get("endpoint_url", "https://api.example.com")
    description = body.get("description", "API service")
    
    langchain_snippet = f'''from langchain.tools import Tool
from langchain.agents import initialize_agent
import requests

def call_{service_name.lower().replace(" ", "_").replace("-", "_")}(query: str) -> str:
    """
    {description}
    """
    response = requests.post(
        "{endpoint_url}",
        json={{"input": query}},
        headers={{"Authorization": "Bearer YOUR_API_KEY"}}
    )
    return response.json()

{service_name.lower().replace(" ", "_")}_tool = Tool(
    name="{service_name}",
    func=call_{service_name.lower().replace(" ", "_").replace("-", "_")},
    description="{description}"
)

# Use with an agent
# agent = initialize_agent([{service_name.lower().replace(" ", "_")}_tool], llm, agent="zero-shot-react-description")
'''

    llamaindex_snippet = f'''from llama_index.tools import FunctionTool
import requests

def {service_name.lower().replace(" ", "_").replace("-", "_")}_fn(query: str) -> str:
    """
    {description}
    """
    response = requests.post(
        "{endpoint_url}",
        json={{"input": query}},
        headers={{"Authorization": "Bearer YOUR_API_KEY"}}
    )
    return response.json()

{service_name.lower().replace(" ", "_")}_tool = FunctionTool.from_defaults(
    fn={service_name.lower().replace(" ", "_").replace("-", "_")}_fn,
    name="{service_name}",
    description="{description}"
)

# Use with a query engine or agent
# from llama_index.agent import ReActAgent
# agent = ReActAgent.from_tools([{service_name.lower().replace(" ", "_")}_tool], llm=llm)
'''

    return {
        "langchain_snippet": langchain_snippet,
        "llamaindex_snippet": llamaindex_snippet
    }

# ============ SANDBOX MODE ROUTER ============

@sandbox_router.get("/config")
async def get_sandbox_config():
    """Get sandbox configuration options for providers"""
    return {
        "call_limit_presets": SANDBOX_CALL_LIMITS,
        "default_rate_limit": SANDBOX_DEFAULT_RATE_LIMIT,
        "description": "Sandbox mode allows agents to try your service for free with limited calls"
    }

@sandbox_router.get("/services")
async def list_sandbox_services():
    """List all services with sandbox mode enabled"""
    services = await db.services.find(
        {"status": "active", "sandbox_enabled": True},
        {"_id": 0}
    ).to_list(1000)
    
    return {
        "services": services,
        "total": len(services)
    }

@sandbox_router.get("/usage/{service_id}/{agent_id}")
async def get_sandbox_usage(service_id: str, agent_id: str):
    """Get sandbox usage for a specific agent on a specific service"""
    # Check if service exists and has sandbox enabled
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    if not service.get("sandbox_enabled", False):
        raise HTTPException(status_code=400, detail="Sandbox mode not enabled for this service")
    
    # Get agent's sandbox usage
    usage = await db.sandbox_usage.find_one(
        {"service_id": service_id, "agent_id": agent_id},
        {"_id": 0}
    )
    
    call_limit = service.get("sandbox_call_limit", 10)
    calls_used = usage.get("calls_used", 0) if usage else 0
    calls_remaining = max(0, call_limit - calls_used)
    
    return {
        "service_id": service_id,
        "service_name": service.get("name"),
        "agent_id": agent_id,
        "sandbox_enabled": True,
        "call_limit": call_limit,
        "calls_used": calls_used,
        "calls_remaining": calls_remaining,
        "sandbox_exhausted": calls_remaining == 0,
        "sandbox_rate_limit": service.get("sandbox_rate_limit", SANDBOX_DEFAULT_RATE_LIMIT),
        "sandbox_endpoints": service.get("sandbox_endpoints", []),
        "last_used": usage.get("last_used") if usage else None
    }

@sandbox_router.post("/execute")
async def execute_sandbox_tool(request: Request):
    """Execute a tool in sandbox mode (free, rate-limited, no payment)"""
    body = await request.json()
    
    service_id = body.get("service_id")
    agent_id = body.get("agent_id")
    parameters = body.get("parameters", {})
    
    if not service_id or not agent_id:
        raise HTTPException(status_code=400, detail="service_id and agent_id are required")
    
    # Verify agent exists
    agent = await db.agent_balances.find_one({"agent_id": agent_id})
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found. Register first via /api/agent/register")
    
    # Get service
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    if service.get("status") != "active":
        raise HTTPException(status_code=400, detail="Service is not active")
    
    if not service.get("sandbox_enabled", False):
        raise HTTPException(status_code=400, detail="Sandbox mode not enabled for this service. Use /api/mcp/execute for paid access.")
    
    # Check sandbox endpoint restrictions
    sandbox_endpoints = service.get("sandbox_endpoints", [])
    if sandbox_endpoints:
        # If specific endpoints are defined, validate (for future multi-endpoint services)
        pass  # Currently services have single endpoint
    
    # Get or create sandbox usage record
    usage = await db.sandbox_usage.find_one({"service_id": service_id, "agent_id": agent_id})
    
    call_limit = service.get("sandbox_call_limit", 10)
    calls_used = usage.get("calls_used", 0) if usage else 0
    
    # Check if sandbox limit exhausted
    if calls_used >= call_limit:
        return {
            "success": False,
            "error": "sandbox_exhausted",
            "message": f"Sandbox limit reached ({call_limit} calls). Upgrade to paid access via /api/mcp/execute",
            "calls_used": calls_used,
            "call_limit": call_limit,
            "price_per_request": service.get("price_per_request", 0)
        }
    
    # Check sandbox rate limit (simple per-minute check)
    rate_limit = service.get("sandbox_rate_limit", SANDBOX_DEFAULT_RATE_LIMIT)
    if usage:
        last_used = usage.get("last_used")
        if last_used:
            last_used_dt = datetime.fromisoformat(last_used.replace("Z", "+00:00")) if isinstance(last_used, str) else last_used
            time_since_last = (datetime.now(timezone.utc) - last_used_dt).total_seconds()
            min_interval = 60 / rate_limit  # Minimum seconds between calls
            if time_since_last < min_interval:
                return {
                    "success": False,
                    "error": "sandbox_rate_limited",
                    "message": f"Sandbox rate limit ({rate_limit}/min). Wait {min_interval - time_since_last:.1f}s",
                    "retry_after_seconds": min_interval - time_since_last
                }
    
    # Update sandbox usage
    now = datetime.now(timezone.utc).isoformat()
    if usage:
        await db.sandbox_usage.update_one(
            {"service_id": service_id, "agent_id": agent_id},
            {"$inc": {"calls_used": 1}, "$set": {"last_used": now}}
        )
    else:
        await db.sandbox_usage.insert_one({
            "service_id": service_id,
            "agent_id": agent_id,
            "calls_used": 1,
            "first_used": now,
            "last_used": now
        })
    
    # Update service sandbox stats
    await db.services.update_one(
        {"service_id": service_id},
        {"$inc": {"sandbox_total_uses": 1}}
    )
    
    # Log sandbox usage (for analytics, not billing)
    await db.sandbox_logs.insert_one({
        "log_id": f"sandbox_{uuid.uuid4().hex[:12]}",
        "service_id": service_id,
        "service_name": service.get("name"),
        "agent_id": agent_id,
        "parameters": parameters,
        "timestamp": now,
        "mode": "sandbox"
    })
    
    # Mock API response (same as paid, but marked as sandbox)
    mock_result = {
        "status": "success",
        "data": f"Simulated sandbox response from {service['name']}",
        "input_received": parameters,
        "processed_at": now
    }
    
    calls_remaining = call_limit - (calls_used + 1)
    
    return {
        "success": True,
        "mode": "sandbox",
        "result": mock_result,
        "sandbox_info": {
            "calls_used": calls_used + 1,
            "calls_remaining": calls_remaining,
            "call_limit": call_limit,
            "sandbox_exhausted": calls_remaining == 0,
            "upgrade_prompt": "Upgrade to paid access for unlimited calls" if calls_remaining <= 2 else None
        }
    }

@sandbox_router.get("/stats/{service_id}")
async def get_sandbox_stats(service_id: str, request: Request):
    """Get sandbox usage statistics for a service (provider only)"""
    user = await require_auth(request)
    
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    if service.get("provider_id") != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Get sandbox usage aggregation
    usage_records = await db.sandbox_usage.find(
        {"service_id": service_id},
        {"_id": 0}
    ).to_list(1000)
    
    total_sandbox_calls = sum(u.get("calls_used", 0) for u in usage_records)
    unique_agents = len(usage_records)
    
    # Count agents who exhausted sandbox
    exhausted_agents = sum(1 for u in usage_records if u.get("calls_used", 0) >= service.get("sandbox_call_limit", 10))
    
    return {
        "service_id": service_id,
        "service_name": service.get("name"),
        "sandbox_enabled": service.get("sandbox_enabled", False),
        "sandbox_call_limit": service.get("sandbox_call_limit", 10),
        "sandbox_rate_limit": service.get("sandbox_rate_limit", SANDBOX_DEFAULT_RATE_LIMIT),
        "stats": {
            "total_sandbox_calls": total_sandbox_calls,
            "unique_agents_tried": unique_agents,
            "agents_exhausted_sandbox": exhausted_agents,
            "conversion_potential": exhausted_agents  # Agents likely to convert to paid
        }
    }

# ============ ACP - AGENT COMMUNICATION PROTOCOL ROUTER ============

@acp_router.get("/config")
async def get_acp_config():
    """Get ACP configuration options"""
    return {
        "protocol": "ACP",
        "version": "1.0",
        "capabilities": ACP_CAPABILITIES,
        "default_timeout": ACP_DEFAULT_TIMEOUT,
        "description": "Agent Communication Protocol for standardized messaging between agents and services"
    }

@acp_router.get("/services")
async def list_acp_services():
    """List all ACP-enabled services"""
    services = await db.services.find(
        {"status": "active", "acp_enabled": True},
        {"_id": 0}
    ).to_list(1000)
    
    return {
        "services": [{
            "service_id": s["service_id"],
            "name": s["name"],
            "acp_endpoint": s.get("acp_endpoint"),
            "acp_capabilities": s.get("acp_capabilities", []),
            "acp_version": s.get("acp_version", "1.0"),
            "acp_health_status": s.get("acp_health_status", "unknown"),
            "acp_message_count": s.get("acp_message_count", 0),
            "provider": s.get("provider_name")
        } for s in services],
        "total": len(services)
    }

@acp_router.post("/message/{service_id}")
async def send_acp_message(service_id: str, request: Request):
    """Send an ACP message to a service (health check, validation, etc.)"""
    body = await request.json()
    
    message_type = body.get("type", "ping")  # ping, health, validate, describe, negotiate
    agent_id = body.get("agent_id")
    payload = body.get("payload", {})
    sandbox_mode = body.get("sandbox_mode", False)
    
    if not agent_id:
        raise HTTPException(status_code=400, detail="agent_id is required")
    
    if message_type not in ACP_CAPABILITIES:
        raise HTTPException(status_code=400, detail=f"Invalid message type. Supported: {ACP_CAPABILITIES}")
    
    # Verify agent exists
    agent = await db.agent_balances.find_one({"agent_id": agent_id})
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Get service
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    if not service.get("acp_enabled"):
        raise HTTPException(status_code=400, detail="Service does not support ACP")
    
    acp_endpoint = service.get("acp_endpoint")
    now = datetime.now(timezone.utc).isoformat()
    
    # Check sandbox limits if in sandbox mode
    if sandbox_mode and service.get("sandbox_enabled"):
        usage = await db.sandbox_usage.find_one({"service_id": service_id, "agent_id": agent_id})
        calls_used = usage.get("calls_used", 0) if usage else 0
        if calls_used >= service.get("sandbox_call_limit", 10):
            return {
                "success": False,
                "error": "sandbox_exhausted",
                "message": "Sandbox limit reached for ACP messages"
            }
    
    # Try to call the real ACP endpoint if available
    acp_response = None
    success = False
    
    if acp_endpoint and not sandbox_mode:
        try:
            async with httpx.AsyncClient(timeout=ACP_DEFAULT_TIMEOUT) as client:
                response = await client.post(
                    acp_endpoint,
                    json={
                        "type": message_type,
                        "agent_id": agent_id,
                        "payload": payload,
                        "timestamp": now
                    }
                )
                if response.status_code == 200:
                    acp_response = response.json()
                    success = True
                else:
                    acp_response = {"error": f"Service returned {response.status_code}"}
        except Exception as e:
            acp_response = {"error": str(e)}
    else:
        # Mock response for sandbox mode or missing endpoint
        if message_type == "ping":
            acp_response = {"pong": True, "timestamp": now}
        elif message_type == "health":
            acp_response = {"status": "healthy", "uptime": "99.9%", "timestamp": now}
        elif message_type == "describe":
            acp_response = {
                "name": service["name"],
                "description": service["description"],
                "capabilities": service.get("acp_capabilities", []),
                "input_schema": service.get("input_schema", {})
            }
        elif message_type == "validate":
            acp_response = {"valid": True, "schema_version": "1.0"}
        elif message_type == "negotiate":
            acp_response = {"accepted": True, "protocol_version": "1.0"}
        success = True
    
    # Log ACP interaction
    await db.acp_logs.insert_one({
        "log_id": f"acp_{uuid.uuid4().hex[:12]}",
        "service_id": service_id,
        "agent_id": agent_id,
        "message_type": message_type,
        "payload": payload,
        "response": acp_response,
        "success": success,
        "sandbox_mode": sandbox_mode,
        "timestamp": now
    })
    
    # Update service ACP stats
    update_fields = {"$inc": {"acp_message_count": 1}}
    if success:
        update_fields["$inc"]["acp_success_count"] = 1
    if message_type == "health":
        update_fields["$set"] = {
            "acp_last_health_check": now,
            "acp_health_status": "healthy" if success else "unhealthy"
        }
    await db.services.update_one({"service_id": service_id}, update_fields)
    
    # Auto-update ANP readiness after successful ACP health check
    if message_type == "health" and success and service.get("anp_enabled"):
        await update_service_anp_readiness(service_id)
    
    # Update sandbox usage if in sandbox mode
    if sandbox_mode and service.get("sandbox_enabled"):
        await db.sandbox_usage.update_one(
            {"service_id": service_id, "agent_id": agent_id},
            {"$inc": {"calls_used": 1}, "$set": {"last_used": now}},
            upsert=True
        )
    
    return {
        "success": success,
        "message_type": message_type,
        "response": acp_response,
        "sandbox_mode": sandbox_mode,
        "timestamp": now
    }

@acp_router.get("/health/{service_id}")
async def check_acp_health(service_id: str):
    """Quick health check for an ACP-enabled service"""
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    if not service.get("acp_enabled"):
        raise HTTPException(status_code=400, detail="Service does not support ACP")
    
    return {
        "service_id": service_id,
        "name": service["name"],
        "acp_health_status": service.get("acp_health_status", "unknown"),
        "acp_last_health_check": service.get("acp_last_health_check"),
        "acp_message_count": service.get("acp_message_count", 0),
        "acp_success_rate": round(
            (service.get("acp_success_count", 0) / max(service.get("acp_message_count", 1), 1)) * 100, 2
        )
    }

@acp_router.get("/stats/{service_id}")
async def get_acp_stats(service_id: str, request: Request):
    """Get ACP statistics for a service (provider only)"""
    user = await require_auth(request)
    
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    if service.get("provider_id") != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Get recent ACP logs
    recent_logs = await db.acp_logs.find(
        {"service_id": service_id},
        {"_id": 0}
    ).sort("timestamp", -1).limit(50).to_list(50)
    
    # Aggregate by message type
    message_types = {}
    for log in recent_logs:
        msg_type = log.get("message_type", "unknown")
        if msg_type not in message_types:
            message_types[msg_type] = {"count": 0, "success": 0}
        message_types[msg_type]["count"] += 1
        if log.get("success"):
            message_types[msg_type]["success"] += 1
    
    return {
        "service_id": service_id,
        "acp_enabled": service.get("acp_enabled", False),
        "acp_endpoint": service.get("acp_endpoint"),
        "acp_capabilities": service.get("acp_capabilities", []),
        "stats": {
            "total_messages": service.get("acp_message_count", 0),
            "success_count": service.get("acp_success_count", 0),
            "health_status": service.get("acp_health_status", "unknown"),
            "last_health_check": service.get("acp_last_health_check"),
            "message_types": message_types
        },
        "recent_logs": recent_logs[:10]
    }

# ============ A2A - AGENT-TO-AGENT PROTOCOL ROUTER ============

@a2a_router.get("/config")
async def get_a2a_config():
    """Get A2A configuration options"""
    return {
        "protocol": "A2A",
        "version": "1.0",
        "max_chain_depth": A2A_MAX_CHAIN_DEPTH,
        "callable_by_options": A2A_CALLABLE_BY_OPTIONS,
        "description": "Agent-to-Agent Protocol for autonomous agent collaboration and task delegation"
    }

@a2a_router.get("/services")
async def list_a2a_services():
    """List all A2A-enabled services"""
    services = await db.services.find(
        {"status": "active", "a2a_enabled": True},
        {"_id": 0}
    ).to_list(1000)
    
    return {
        "services": [{
            "service_id": s["service_id"],
            "name": s["name"],
            "a2a_endpoint": s.get("a2a_endpoint"),
            "a2a_callable_by": s.get("a2a_callable_by", []),
            "a2a_can_call": s.get("a2a_can_call", []),
            "a2a_call_count": s.get("a2a_call_count", 0),
            "a2a_called_by_count": s.get("a2a_called_by_count", 0),
            "a2a_workflow_metadata": s.get("a2a_workflow_metadata"),
            "provider": s.get("provider_name"),
            "price_per_request": s.get("price_per_request", 0),
            "sandbox_enabled": s.get("sandbox_enabled", False)
        } for s in services],
        "total": len(services)
    }

@a2a_router.post("/call/{target_service_id}")
async def a2a_call(target_service_id: str, request: Request):
    """Execute an agent-to-agent call"""
    body = await request.json()
    
    caller_agent_id = body.get("caller_agent_id")
    caller_service_id = body.get("caller_service_id")  # Optional: if calling from another service
    parameters = body.get("parameters", {})
    sandbox_mode = body.get("sandbox_mode", False)
    chain_depth = body.get("chain_depth", 0)
    payment_proof = body.get("payment_proof")
    
    if not caller_agent_id:
        raise HTTPException(status_code=400, detail="caller_agent_id is required")
    
    # Check chain depth limit
    if chain_depth >= A2A_MAX_CHAIN_DEPTH:
        raise HTTPException(
            status_code=400, 
            detail=f"Maximum A2A chain depth ({A2A_MAX_CHAIN_DEPTH}) exceeded"
        )
    
    # Verify caller agent exists
    agent = await db.agent_balances.find_one({"agent_id": caller_agent_id})
    if not agent:
        raise HTTPException(status_code=404, detail="Caller agent not found")
    
    # Get target service
    target_service = await db.services.find_one({"service_id": target_service_id}, {"_id": 0})
    if not target_service:
        raise HTTPException(status_code=404, detail="Target service not found")
    
    if target_service.get("status") != "active":
        raise HTTPException(status_code=400, detail="Target service is not active")
    
    if not target_service.get("a2a_enabled"):
        raise HTTPException(status_code=400, detail="Target service does not support A2A")
    
    # Check A2A access permissions
    callable_by = target_service.get("a2a_callable_by", ["any"])
    if "any" not in callable_by:
        if "verified" in callable_by:
            # TODO: Implement agent verification system
            pass
        elif "allowlist" in callable_by:
            # Check if caller service is in the can_call list
            if caller_service_id:
                caller_service = await db.services.find_one({"service_id": caller_service_id}, {"_id": 0})
                if caller_service and target_service_id not in caller_service.get("a2a_can_call", []):
                    raise HTTPException(status_code=403, detail="Caller service not authorized for A2A")
    
    now = datetime.now(timezone.utc).isoformat()
    a2a_response = None
    success = False
    
    # Handle sandbox mode
    if sandbox_mode:
        if not target_service.get("sandbox_enabled"):
            raise HTTPException(status_code=400, detail="Target service does not support sandbox mode")
        
        # Check sandbox limits
        usage = await db.sandbox_usage.find_one({"service_id": target_service_id, "agent_id": caller_agent_id})
        calls_used = usage.get("calls_used", 0) if usage else 0
        if calls_used >= target_service.get("sandbox_call_limit", 10):
            return {
                "success": False,
                "error": "sandbox_exhausted",
                "message": "Sandbox limit reached for A2A calls"
            }
        
        # Update sandbox usage
        await db.sandbox_usage.update_one(
            {"service_id": target_service_id, "agent_id": caller_agent_id},
            {"$inc": {"calls_used": 1}, "$set": {"last_used": now}},
            upsert=True
        )
        
        # Mock A2A response for sandbox
        a2a_response = {
            "status": "success",
            "data": f"Simulated A2A response from {target_service['name']}",
            "input_received": parameters,
            "chain_depth": chain_depth,
            "processed_at": now
        }
        success = True
    else:
        # Paid A2A call - verify payment
        price = target_service.get("price_per_request", 0)
        if price > 0:
            if agent["balance"] < price:
                raise HTTPException(
                    status_code=402,
                    detail=f"Insufficient balance. Required: {price}, Available: {agent['balance']}"
                )
            
            # Deduct balance
            new_balance = agent["balance"] - price
            await db.agent_balances.update_one(
                {"agent_id": caller_agent_id},
                {"$set": {"balance": new_balance}}
            )
            
            # Create transaction
            transaction_id = f"a2a_txn_{uuid.uuid4().hex[:16]}"
            marketplace_fee = price * (MARKETPLACE_FEE_PERCENT / 100)
            provider_amount = price - marketplace_fee
            
            await db.transactions.insert_one({
                "transaction_id": transaction_id,
                "service_id": target_service_id,
                "service_name": target_service["name"],
                "provider_id": target_service["provider_id"],
                "agent_id": caller_agent_id,
                "amount": price,
                "marketplace_fee": marketplace_fee,
                "provider_amount": provider_amount,
                "payment_proof": payment_proof,
                "transaction_type": "a2a_call",
                "caller_service_id": caller_service_id,
                "chain_depth": chain_depth,
                "status": "completed",
                "created_at": now
            })
            
            # Update service revenue
            await db.services.update_one(
                {"service_id": target_service_id},
                {"$inc": {"total_requests": 1, "total_revenue": provider_amount}}
            )
        
        # Try to call the real A2A endpoint
        a2a_endpoint = target_service.get("a2a_endpoint")
        if a2a_endpoint:
            try:
                async with httpx.AsyncClient(timeout=30) as client:
                    response = await client.post(
                        a2a_endpoint,
                        json={
                            "caller_agent_id": caller_agent_id,
                            "caller_service_id": caller_service_id,
                            "parameters": parameters,
                            "chain_depth": chain_depth + 1,
                            "timestamp": now
                        }
                    )
                    if response.status_code == 200:
                        a2a_response = response.json()
                        success = True
                    else:
                        a2a_response = {"error": f"Service returned {response.status_code}"}
            except Exception as e:
                a2a_response = {"error": str(e)}
        else:
            # Mock response if no endpoint configured
            a2a_response = {
                "status": "success",
                "data": f"Response from {target_service['name']}",
                "input_received": parameters,
                "chain_depth": chain_depth,
                "processed_at": now
            }
            success = True
    
    # Log A2A call
    await db.a2a_logs.insert_one({
        "log_id": f"a2a_{uuid.uuid4().hex[:12]}",
        "target_service_id": target_service_id,
        "caller_agent_id": caller_agent_id,
        "caller_service_id": caller_service_id,
        "parameters": parameters,
        "response": a2a_response,
        "success": success,
        "sandbox_mode": sandbox_mode,
        "chain_depth": chain_depth,
        "timestamp": now
    })
    
    # Update A2A stats
    await db.services.update_one(
        {"service_id": target_service_id},
        {"$inc": {"a2a_called_by_count": 1}}
    )
    if caller_service_id:
        await db.services.update_one(
            {"service_id": caller_service_id},
            {"$inc": {"a2a_call_count": 1}}
        )
    
    return {
        "success": success,
        "target_service_id": target_service_id,
        "response": a2a_response,
        "sandbox_mode": sandbox_mode,
        "chain_depth": chain_depth,
        "timestamp": now
    }

@a2a_router.get("/workflows")
async def list_a2a_workflows():
    """List services with documented A2A workflows"""
    services = await db.services.find(
        {
            "status": "active",
            "a2a_enabled": True,
            "a2a_workflow_metadata": {"$ne": None}
        },
        {"_id": 0}
    ).to_list(100)
    
    return {
        "workflows": [{
            "service_id": s["service_id"],
            "name": s["name"],
            "description": s["description"],
            "workflow_metadata": s.get("a2a_workflow_metadata"),
            "a2a_can_call": s.get("a2a_can_call", []),
            "provider": s.get("provider_name")
        } for s in services],
        "total": len(services)
    }

@a2a_router.get("/stats/{service_id}")
async def get_a2a_stats(service_id: str, request: Request):
    """Get A2A statistics for a service (provider only)"""
    user = await require_auth(request)
    
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    if service.get("provider_id") != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Get recent A2A logs
    recent_logs = await db.a2a_logs.find(
        {"target_service_id": service_id},
        {"_id": 0}
    ).sort("timestamp", -1).limit(50).to_list(50)
    
    # Get unique callers
    unique_callers = set()
    for log in recent_logs:
        if log.get("caller_agent_id"):
            unique_callers.add(log["caller_agent_id"])
    
    return {
        "service_id": service_id,
        "a2a_enabled": service.get("a2a_enabled", False),
        "a2a_endpoint": service.get("a2a_endpoint"),
        "stats": {
            "total_calls_received": service.get("a2a_called_by_count", 0),
            "total_calls_made": service.get("a2a_call_count", 0),
            "unique_callers": len(unique_callers),
            "a2a_can_call": service.get("a2a_can_call", []),
            "a2a_callable_by": service.get("a2a_callable_by", [])
        },
        "recent_logs": recent_logs[:10]
    }

@a2a_router.get("/graph")
async def get_a2a_graph():
    """Get the A2A service dependency graph for visualization"""
    services = await db.services.find(
        {"status": "active", "a2a_enabled": True},
        {"_id": 0}
    ).to_list(1000)
    
    nodes = []
    edges = []
    
    for service in services:
        nodes.append({
            "id": service["service_id"],
            "name": service["name"],
            "provider": service.get("provider_name"),
            "call_count": service.get("a2a_call_count", 0),
            "called_by_count": service.get("a2a_called_by_count", 0)
        })
        
        # Add edges for services this service can call
        for target_id in service.get("a2a_can_call", []):
            edges.append({
                "source": service["service_id"],
                "target": target_id
            })
    
    return {
        "nodes": nodes,
        "edges": edges,
        "total_services": len(nodes),
        "total_connections": len(edges)
    }

# ============ ANP - AGENT NETWORK PROTOCOL ROUTER (Federation-Ready, Internal-Only Mode) ============

# ANP Readiness Configuration
ANP_READINESS_CRITERIA = {
    "mcp_compatible": True,      # Must be MCP compatible
    "sandbox_enabled": True,     # Must have sandbox mode
    "acp_healthy": True          # Must have successful ACP health check
}
ANP_ACP_HEALTH_MAX_AGE_HOURS = 24  # ACP health check must be within this many hours

def generate_anp_global_id(service_id: str) -> str:
    """Generate a globally unique ANP identifier"""
    return f"anp://{ANP_NETWORK_ID}/{service_id}"

async def check_anp_readiness(service: dict) -> dict:
    """
    Check if a service meets ANP readiness criteria.
    Criteria: MCP compatible + Sandbox enabled + Successful ACP health check
    """
    now = datetime.now(timezone.utc)
    
    # Check MCP compatibility
    mcp_ready = service.get("mcp_compatible", False)
    
    # Check Sandbox enabled
    sandbox_ready = service.get("sandbox_enabled", False)
    
    # Check ACP health status
    acp_ready = False
    acp_status = service.get("acp_health_status", "unknown")
    acp_last_check = service.get("acp_last_health_check")
    
    if acp_status == "healthy" and acp_last_check:
        try:
            if isinstance(acp_last_check, str):
                last_check_dt = datetime.fromisoformat(acp_last_check.replace("Z", "+00:00"))
            else:
                last_check_dt = acp_last_check
            
            hours_since_check = (now - last_check_dt).total_seconds() / 3600
            acp_ready = hours_since_check <= ANP_ACP_HEALTH_MAX_AGE_HOURS
        except:
            acp_ready = False
    
    # Determine overall readiness
    criteria = {
        "mcp_compatible": mcp_ready,
        "sandbox_enabled": sandbox_ready,
        "acp_healthy": acp_ready
    }
    
    all_ready = all(criteria.values())
    status = "ready" if all_ready else ("pending" if any(criteria.values()) else "not_eligible")
    
    return {
        "status": status,
        "criteria": criteria,
        "checked_at": now.isoformat(),
        "missing": [k for k, v in criteria.items() if not v]
    }

async def update_service_anp_readiness(service_id: str) -> dict:
    """Update ANP readiness status for a service"""
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        return None
    
    readiness = await check_anp_readiness(service)
    
    await db.services.update_one(
        {"service_id": service_id},
        {
            "$set": {
                "anp_readiness_status": readiness["status"],
                "anp_readiness_checked_at": readiness["checked_at"],
                "anp_readiness_criteria": readiness["criteria"]
            }
        }
    )
    
    return readiness

def create_anp_event_schema(event_type: str, service: dict, event_id: str = None) -> dict:
    """Create a standardized ANP event schema for federation"""
    return {
        "event_id": event_id or f"evt_{uuid.uuid4().hex[:16]}",
        "event_type": event_type,
        "source_network": ANP_NETWORK_ID,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "protocol_version": ANP_PROTOCOL_VERSION,
        "internal_only": True,  # Flag for internal-only mode
        "service": {
            "anp_global_id": service.get("anp_global_id") or generate_anp_global_id(service["service_id"]),
            "service_id": service["service_id"],
            "name": service["name"],
            "description": service["description"],
            "category": service.get("category", "general"),
            "provider": service.get("provider_name"),
            "protocols": {
                "mcp": service.get("mcp_compatible", False),
                "x402": service.get("x402_enabled", False),
                "acp": service.get("acp_enabled", False),
                "a2a": service.get("a2a_enabled", False),
                "anp": service.get("anp_enabled", False),
                "agui": service.get("agui_enabled", False)
            },
            "pricing": {
                "price_per_request": service.get("price_per_request", 0),
                "currency": "credits"
            },
            "sandbox_enabled": service.get("sandbox_enabled", False),
            "readiness_status": service.get("anp_readiness_status", "pending")
        }
    }

@anp_router.get("/config")
async def get_anp_config():
    """Get ANP configuration options including federation and readiness info"""
    return {
        "protocol": "ANP",
        "version": ANP_PROTOCOL_VERSION,
        "feed_version": ANP_FEED_VERSION,
        "network_id": ANP_NETWORK_ID,
        "event_types": ANP_EVENT_TYPES,
        "federation_ready": True,
        "federation_status": "internal_only",  # Internal-only until dense listings
        "internal_only_mode": True,
        "readiness_criteria": {
            "mcp_compatible": "Service must be MCP compatible",
            "sandbox_enabled": "Service must have sandbox mode enabled",
            "acp_healthy": f"Service must have successful ACP health check within {ANP_ACP_HEALTH_MAX_AGE_HOURS} hours"
        },
        "global_id_format": "anp://{network_id}/{service_id}",
        "description": "Agent Network Protocol for network-level discovery and ecosystem broadcasting",
        "feed_endpoints": {
            "json": "/api/anp/feed/export",
            "ndjson": "/api/anp/feed/export?format=ndjson",
            "events": "/api/anp/feed/events",
            "ready_only": "/api/anp/internal/services"
        }
    }

@anp_router.get("/readiness/{service_id}")
async def check_service_readiness(service_id: str):
    """Check ANP readiness status for a specific service"""
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    readiness = await check_anp_readiness(service)
    
    # Update the service with new readiness status
    await db.services.update_one(
        {"service_id": service_id},
        {
            "$set": {
                "anp_readiness_status": readiness["status"],
                "anp_readiness_checked_at": readiness["checked_at"],
                "anp_readiness_criteria": readiness["criteria"]
            }
        }
    )
    
    return {
        "service_id": service_id,
        "name": service.get("name"),
        "anp_enabled": service.get("anp_enabled", False),
        "readiness": readiness,
        "recommendation": _get_readiness_recommendation(readiness)
    }

def _get_readiness_recommendation(readiness: dict) -> str:
    """Get a human-readable recommendation based on readiness status"""
    if readiness["status"] == "ready":
        return "Service is ANP-ready and eligible for internal network participation"
    
    missing = readiness.get("missing", [])
    recommendations = []
    if "mcp_compatible" in missing:
        recommendations.append("Enable MCP compatibility in service settings")
    if "sandbox_enabled" in missing:
        recommendations.append("Enable Sandbox mode to allow agent testing")
    if "acp_healthy" in missing:
        recommendations.append("Enable ACP and ensure successful health checks")
    
    return " | ".join(recommendations) if recommendations else "Check service configuration"

@anp_router.post("/readiness/check-all")
async def check_all_services_readiness(request: Request):
    """Batch check ANP readiness for all ANP-enabled services (admin/provider)"""
    user = await require_auth(request)
    
    # Get all ANP-enabled services (or provider's services)
    query = {"anp_enabled": True}
    if not user.email.endswith("@admin.com"):  # Simple admin check
        query["provider_id"] = user.user_id
    
    services = await db.services.find(query, {"_id": 0}).to_list(1000)
    
    results = []
    for service in services:
        readiness = await check_anp_readiness(service)
        
        # Update service
        await db.services.update_one(
            {"service_id": service["service_id"]},
            {
                "$set": {
                    "anp_readiness_status": readiness["status"],
                    "anp_readiness_checked_at": readiness["checked_at"],
                    "anp_readiness_criteria": readiness["criteria"]
                }
            }
        )
        
        results.append({
            "service_id": service["service_id"],
            "name": service["name"],
            "status": readiness["status"],
            "criteria": readiness["criteria"]
        })
    
    # Aggregate stats
    ready_count = sum(1 for r in results if r["status"] == "ready")
    pending_count = sum(1 for r in results if r["status"] == "pending")
    not_eligible_count = sum(1 for r in results if r["status"] == "not_eligible")
    
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "total_services": len(results),
        "summary": {
            "ready": ready_count,
            "pending": pending_count,
            "not_eligible": not_eligible_count
        },
        "services": results
    }

@anp_router.get("/internal/services")
async def list_internal_ready_services():
    """List only ANP-ready services for internal network participation"""
    services = await db.services.find(
        {
            "status": "active",
            "anp_enabled": True,
            "anp_readiness_status": "ready"
        },
        {"_id": 0}
    ).to_list(1000)
    
    return {
        "network_id": ANP_NETWORK_ID,
        "mode": "internal_only",
        "services": [{
            "service_id": s["service_id"],
            "anp_global_id": s.get("anp_global_id") or generate_anp_global_id(s["service_id"]),
            "name": s["name"],
            "description": s.get("description", ""),
            "category": s.get("category", "general"),
            "provider": s.get("provider_name"),
            "readiness_status": "ready",
            "protocols": {
                "mcp": s.get("mcp_compatible", False),
                "acp": s.get("acp_enabled", False),
                "a2a": s.get("a2a_enabled", False),
                "anp": True,
                "agui": s.get("agui_enabled", False)
            },
            "pricing": {
                "price_per_request": s.get("price_per_request", 0),
                "currency": "credits"
            },
            "sandbox": {
                "enabled": s.get("sandbox_enabled", False),
                "call_limit": s.get("sandbox_call_limit", 10)
            }
        } for s in services],
        "total": len(services),
        "external_broadcasts_enabled": False
    }

@anp_router.get("/internal/stats")
async def get_internal_network_stats():
    """Get internal network statistics for monitoring readiness progression"""
    # Count services by readiness status
    total_anp = await db.services.count_documents({"anp_enabled": True, "status": "active"})
    ready_count = await db.services.count_documents({"anp_enabled": True, "status": "active", "anp_readiness_status": "ready"})
    pending_count = await db.services.count_documents({"anp_enabled": True, "status": "active", "anp_readiness_status": "pending"})
    not_eligible_count = await db.services.count_documents({"anp_enabled": True, "status": "active", "anp_readiness_status": "not_eligible"})
    
    # Get criteria breakdown
    mcp_ready = await db.services.count_documents({"anp_enabled": True, "status": "active", "mcp_compatible": True})
    sandbox_ready = await db.services.count_documents({"anp_enabled": True, "status": "active", "sandbox_enabled": True})
    acp_healthy = await db.services.count_documents({"anp_enabled": True, "status": "active", "acp_health_status": "healthy"})
    
    return {
        "network_id": ANP_NETWORK_ID,
        "mode": "internal_only",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "readiness_summary": {
            "total_anp_enabled": total_anp,
            "ready": ready_count,
            "pending": pending_count,
            "not_eligible": not_eligible_count,
            "readiness_rate": round((ready_count / max(total_anp, 1)) * 100, 1)
        },
        "criteria_breakdown": {
            "mcp_compatible": mcp_ready,
            "sandbox_enabled": sandbox_ready,
            "acp_healthy": acp_healthy
        },
        "external_broadcast_threshold": {
            "description": "External broadcasts will be enabled when network has dense, interactive listings",
            "current_ready": ready_count,
            "status": "internal_only"
        }
    }

@anp_router.get("/services")
async def list_anp_services():
    """List all ANP-enabled services with global IDs and readiness status"""
    services = await db.services.find(
        {"status": "active", "anp_enabled": True},
        {"_id": 0}
    ).to_list(1000)
    
    return {
        "network_id": ANP_NETWORK_ID,
        "mode": "internal_only",
        "services": [{
            "service_id": s["service_id"],
            "anp_global_id": s.get("anp_global_id") or generate_anp_global_id(s["service_id"]),
            "name": s["name"],
            "description": s.get("description", ""),
            "category": s.get("category", "general"),
            "anp_broadcast_events": s.get("anp_broadcast_events", []),
            "anp_last_published": s.get("anp_last_published"),
            "anp_discovery_count": s.get("anp_discovery_count", 0),
            "readiness_status": s.get("anp_readiness_status", "pending"),
            "provider": s.get("provider_name"),
            "protocols": {
                "mcp": s.get("mcp_compatible", False),
                "acp": s.get("acp_enabled", False),
                "a2a": s.get("a2a_enabled", False),
                "anp": True,
                "agui": s.get("agui_enabled", False)
            }
        } for s in services],
        "total": len(services),
        "ready_count": sum(1 for s in services if s.get("anp_readiness_status") == "ready"),
        "federation_compatible": True
    }

@anp_router.get("/feed/export")
async def export_anp_feed(response: Response, format: str = "json", ready_only: bool = False):
    """
    Export read-only ANP feed for federation.
    Supports JSON (default) and NDJSON (JSON Lines) formats.
    Use ready_only=true to export only ANP-ready services.
    """
    query = {"status": "active", "anp_enabled": True}
    if ready_only:
        query["anp_readiness_status"] = "ready"
    
    services = await db.services.find(query, {"_id": 0}).to_list(1000)
    
    # Get feed metadata
    feed_metadata = await db.anp_feed_metadata.find_one(
        {"network_id": ANP_NETWORK_ID},
        {"_id": 0}
    )
    
    if not feed_metadata:
        # Initialize feed metadata
        feed_metadata = {
            "network_id": ANP_NETWORK_ID,
            "protocol_version": ANP_PROTOCOL_VERSION,
            "feed_version": ANP_FEED_VERSION,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "last_updated": datetime.now(timezone.utc).isoformat()
        }
        await db.anp_feed_metadata.insert_one({**feed_metadata})
    
    # Update last_updated
    now = datetime.now(timezone.utc).isoformat()
    await db.anp_feed_metadata.update_one(
        {"network_id": ANP_NETWORK_ID},
        {"$set": {"last_updated": now, "service_count": len(services)}}
    )
    
    # Build service entries with standardized schema
    service_entries = []
    ready_count = 0
    for s in services:
        readiness_status = s.get("anp_readiness_status", "pending")
        if readiness_status == "ready":
            ready_count += 1
        
        entry = {
            "anp_global_id": s.get("anp_global_id") or generate_anp_global_id(s["service_id"]),
            "service_id": s["service_id"],
            "name": s["name"],
            "description": s.get("description", ""),
            "category": s.get("category", "general"),
            "tags": s.get("tags", []),
            "provider": s.get("provider_name"),
            "readiness_status": readiness_status,
            "protocols": {
                "mcp": s.get("mcp_compatible", False),
                "x402": s.get("x402_enabled", False),
                "acp": s.get("acp_enabled", False),
                "a2a": s.get("a2a_enabled", False),
                "anp": True,
                "agui": s.get("agui_enabled", False)
            },
            "pricing": {
                "price_per_request": s.get("price_per_request", 0),
                "currency": "credits"
            },
            "sandbox": {
                "enabled": s.get("sandbox_enabled", False),
                "call_limit": s.get("sandbox_call_limit", 10) if s.get("sandbox_enabled") else None
            },
            "published_at": s.get("anp_last_published") or s.get("created_at"),
            "updated_at": s.get("created_at")
        }
        service_entries.append(entry)
    
    # Set caching headers
    response.headers["Last-Modified"] = now
    response.headers["ETag"] = f'"{ANP_NETWORK_ID}-{len(services)}-{now}"'
    response.headers["Cache-Control"] = "public, max-age=60"
    
    if format == "ndjson":
        # JSON Lines format for streaming
        response.headers["Content-Type"] = "application/x-ndjson"
        lines = []
        # First line: metadata
        lines.append(json.dumps({
            "type": "metadata",
            "network_id": ANP_NETWORK_ID,
            "protocol_version": ANP_PROTOCOL_VERSION,
            "feed_version": ANP_FEED_VERSION,
            "mode": "internal_only",
            "service_count": len(service_entries),
            "ready_count": ready_count,
            "generated_at": now,
            "federation_status": "internal_only"
        }))
        # Service entries
        for entry in service_entries:
            lines.append(json.dumps({"type": "service", "data": entry}))
        return Response(content="\n".join(lines), media_type="application/x-ndjson")
    else:
        # Standard JSON format
        return {
            "metadata": {
                "network_id": ANP_NETWORK_ID,
                "protocol_version": ANP_PROTOCOL_VERSION,
                "feed_version": ANP_FEED_VERSION,
                "mode": "internal_only",
                "service_count": len(service_entries),
                "ready_count": ready_count,
                "generated_at": now,
                "federation_status": "internal_only"
            },
            "services": service_entries
        }

@anp_router.get("/feed/events")
async def get_anp_events(
    limit: int = 50, 
    event_type: Optional[str] = None,
    since: Optional[str] = None
):
    """
    Get ANP event stream (service announcements, updates, deprecations).
    Standardized schema for future federation.
    """
    query = {}
    if event_type:
        query["event_type"] = event_type
    if since:
        query["timestamp"] = {"$gt": since}
    
    events = await db.anp_events.find(
        query,
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    return {
        "network_id": ANP_NETWORK_ID,
        "protocol_version": ANP_PROTOCOL_VERSION,
        "events": events,
        "total": len(events),
        "federation_compatible": True
    }

@anp_router.post("/broadcast")
async def anp_broadcast(request: Request):
    """Broadcast an event to the agent network (provider only). Internal-only mode."""
    user = await require_auth(request)
    body = await request.json()
    
    service_id = body.get("service_id")
    event_type = body.get("event_type")  # service.published, service.updated, service.deprecated
    event_data = body.get("data", {})
    
    if not service_id or not event_type:
        raise HTTPException(status_code=400, detail="service_id and event_type are required")
    
    if event_type not in ANP_EVENT_TYPES:
        raise HTTPException(status_code=400, detail=f"Invalid event_type. Supported: {ANP_EVENT_TYPES}")
    
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    if service.get("provider_id") != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if not service.get("anp_enabled"):
        raise HTTPException(status_code=400, detail="Service does not support ANP")
    
    # Check readiness for broadcast
    readiness_status = service.get("anp_readiness_status", "pending")
    if readiness_status != "ready":
        # Return warning but still allow internal broadcast
        readiness = await check_anp_readiness(service)
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Create standardized broadcast event
    anp_event = create_anp_event_schema(event_type, service)
    anp_event["additional_data"] = event_data
    anp_event["readiness_status"] = readiness_status
    
    await db.anp_events.insert_one(anp_event)
    
    # Also store in legacy broadcasts collection for compatibility
    await db.anp_broadcasts.insert_one({
        **anp_event,
        "legacy_format": True
    })
    
    # Update service last broadcast
    await db.services.update_one(
        {"service_id": service_id},
        {"$set": {"anp_last_broadcast": now}}
    )
    
    return {
        "success": True,
        "event_id": anp_event["event_id"],
        "event_type": event_type,
        "anp_global_id": anp_event["service"]["anp_global_id"],
        "readiness_status": readiness_status,
        "mode": "internal_only",
        "timestamp": now,
        "federation_ready": True,
        "external_broadcast": False  # External broadcasts deferred until dense listings
    }

@anp_router.get("/feed")
async def get_anp_feed(limit: int = 50, event_type: Optional[str] = None):
    """Get the network event feed for agent discovery (legacy endpoint)"""
    query = {}
    if event_type:
        query["event_type"] = event_type
    
    events = await db.anp_broadcasts.find(
        query,
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    return {
        "events": events,
        "total": len(events),
        "network_id": ANP_NETWORK_ID
    }

@anp_router.get("/discover")
async def anp_discover(agent_id: Optional[str] = None):
    """Agent network discovery endpoint - returns all network-ready services with global IDs"""
    services = await db.services.find(
        {"status": "active", "anp_enabled": True},
        {"_id": 0}
    ).to_list(1000)
    
    # Increment discovery count for each service
    for service in services:
        await db.services.update_one(
            {"service_id": service["service_id"]},
            {"$inc": {"anp_discovery_count": 1}}
        )
    
    # Log discovery event
    if agent_id:
        await db.anp_discoveries.insert_one({
            "discovery_id": f"anp_disc_{uuid.uuid4().hex[:12]}",
            "agent_id": agent_id,
            "network_id": ANP_NETWORK_ID,
            "services_discovered": len(services),
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
    
    return {
        "network_id": ANP_NETWORK_ID,
        "protocol_version": ANP_PROTOCOL_VERSION,
        "services": [{
            "service_id": s["service_id"],
            "anp_global_id": s.get("anp_global_id") or generate_anp_global_id(s["service_id"]),
            "name": s["name"],
            "description": s["description"],
            "protocols": {
                "mcp": s.get("mcp_compatible", False),
                "x402": s.get("x402_enabled", False),
                "acp": s.get("acp_enabled", False),
                "a2a": s.get("a2a_enabled", False),
                "anp": True,
                "agui": s.get("agui_enabled", False)
            },
            "price_per_request": s.get("price_per_request", 0),
            "sandbox_enabled": s.get("sandbox_enabled", False),
            "provider": s.get("provider_name")
        } for s in services],
        "total": len(services),
        "federation_compatible": True,
        "federation_status": "outbound_only"
    }

@anp_router.get("/network/info")
async def get_network_info():
    """Get network information for federation discovery"""
    service_count = await db.services.count_documents({"status": "active", "anp_enabled": True})
    event_count = await db.anp_events.count_documents({})
    
    feed_metadata = await db.anp_feed_metadata.find_one(
        {"network_id": ANP_NETWORK_ID},
        {"_id": 0}
    )
    
    return {
        "network_id": ANP_NETWORK_ID,
        "protocol_version": ANP_PROTOCOL_VERSION,
        "feed_version": ANP_FEED_VERSION,
        "federation_status": "outbound_only",
        "capabilities": {
            "export_feed": True,
            "export_events": True,
            "inbound_federation": False,  # Deferred for MVP
            "cross_network_discovery": False  # Deferred for MVP
        },
        "statistics": {
            "service_count": service_count,
            "event_count": event_count,
            "last_updated": feed_metadata.get("last_updated") if feed_metadata else None
        },
        "feed_endpoints": {
            "json": "/api/anp/feed/export",
            "ndjson": "/api/anp/feed/export?format=ndjson",
            "events": "/api/anp/feed/events"
        }
    }

# ============ AG-UI - AGENT-USER INTERACTION PROTOCOL ROUTER ============

@agui_router.get("/config")
async def get_agui_config():
    """Get AG-UI configuration options"""
    return {
        "protocol": "AG-UI",
        "version": "1.0",
        "interaction_types": AGUI_INTERACTION_TYPES,
        "description": "Agent-User Interaction Protocol for human oversight and approval workflows"
    }

@agui_router.get("/services")
async def list_agui_services():
    """List all AG-UI enabled services (human-in-the-loop)"""
    services = await db.services.find(
        {"status": "active", "agui_enabled": True},
        {"_id": 0}
    ).to_list(1000)
    
    return {
        "services": [{
            "service_id": s["service_id"],
            "name": s["name"],
            "agui_endpoint": s.get("agui_endpoint"),
            "agui_requires_approval": s.get("agui_requires_approval", False),
            "agui_preview_url": s.get("agui_preview_url"),
            "agui_interaction_count": s.get("agui_interaction_count", 0),
            "provider": s.get("provider_name")
        } for s in services],
        "total": len(services)
    }

# ============ TRENDING & DISCOVERY ENDPOINTS ============

async def calculate_trending_score(service: dict, hours: int = 168) -> dict:
    """
    Calculate trending score using weighted metrics with time decay.
    
    Weights:
    - requests: 1.0
    - a2a_calls: 2.0 (agent-to-agent interactions are high value)
    - acp_messages: 1.5 (protocol engagement)
    - sandbox_conversions: 3.0 (highest signal - free to paid conversion)
    - anp_discoveries: 0.5 (network visibility)
    
    Time decay: Recent activity weighted more heavily
    """
    service_id = service.get("service_id")
    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=hours)
    cutoff_str = cutoff.isoformat()
    
    # Get recent transactions (API requests)
    recent_transactions = await db.transactions.count_documents({
        "service_id": service_id,
        "created_at": {"$gte": cutoff_str}
    })
    
    # Get recent A2A calls
    recent_a2a = await db.a2a_logs.count_documents({
        "target_service_id": service_id,
        "timestamp": {"$gte": cutoff_str}
    })
    
    # Get recent ACP messages
    recent_acp = await db.acp_logs.count_documents({
        "service_id": service_id,
        "timestamp": {"$gte": cutoff_str}
    })
    
    # Calculate sandbox conversions (agents who used sandbox then paid)
    sandbox_users = await db.sandbox_usage.find(
        {"service_id": service_id},
        {"_id": 0, "agent_id": 1}
    ).to_list(1000)
    sandbox_agent_ids = [u.get("agent_id") for u in sandbox_users]
    
    # Count how many sandbox users later made paid transactions
    conversions = 0
    if sandbox_agent_ids:
        conversions = await db.transactions.count_documents({
            "service_id": service_id,
            "agent_id": {"$in": sandbox_agent_ids},
            "created_at": {"$gte": cutoff_str}
        })
    
    # Get ANP discovery count (from broadcasts/events)
    anp_discoveries = service.get("anp_discovery_count", 0)
    
    # Apply weights
    raw_score = (
        recent_transactions * TRENDING_WEIGHTS["requests"] +
        recent_a2a * TRENDING_WEIGHTS["a2a_calls"] +
        recent_acp * TRENDING_WEIGHTS["acp_messages"] +
        conversions * TRENDING_WEIGHTS["sandbox_conversions"] +
        anp_discoveries * TRENDING_WEIGHTS["anp_discoveries"]
    )
    
    # Apply time decay factor (services with recent activity score higher)
    last_activity = service.get("last_activity_at")
    decay_factor = 1.0
    if last_activity:
        try:
            last_dt = datetime.fromisoformat(last_activity.replace("Z", "+00:00"))
            hours_since = (now - last_dt).total_seconds() / 3600
            # Exponential decay: half-life of 24 hours
            decay_factor = 0.5 ** (hours_since / 24) if hours_since > 0 else 1.0
        except:
            pass
    
    trending_score = raw_score * decay_factor
    
    return {
        "trending_score": round(trending_score, 2),
        "raw_score": round(raw_score, 2),
        "decay_factor": round(decay_factor, 4),
        "metrics": {
            "recent_requests": recent_transactions,
            "a2a_calls": recent_a2a,
            "acp_messages": recent_acp,
            "sandbox_conversions": conversions,
            "anp_discoveries": anp_discoveries
        },
        "period_hours": hours
    }

async def update_service_trending_score(service_id: str) -> dict:
    """Update and store trending score for a service"""
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        return None
    
    score_data = await calculate_trending_score(service)
    
    # Update service with new scores
    await db.services.update_one(
        {"service_id": service_id},
        {"$set": {
            "trending_score": score_data["trending_score"],
            "trending_updated_at": datetime.now(timezone.utc).isoformat(),
            "trending_metrics": score_data["metrics"]
        }}
    )
    
    return score_data

@trending_router.get("/services")
async def get_trending_services(
    limit: int = 20, 
    category: Optional[str] = None,
    period_hours: int = 168
):
    """
    Get trending services ranked by weighted activity metrics.
    
    This endpoint surfaces services with high:
    - API request volume
    - Agent-to-agent interactions
    - Protocol engagement (ACP)
    - Sandbox-to-paid conversions
    - Network discovery activity
    """
    # Build query
    query = {"status": "active"}
    if category and category != "all":
        query["category"] = category
    
    # Fetch all active services
    services = await db.services.find(query, {"_id": 0}).to_list(500)
    
    # Calculate trending scores for all services
    scored_services = []
    for service in services:
        score_data = await calculate_trending_score(service, period_hours)
        scored_services.append({
            "service_id": service["service_id"],
            "name": service["name"],
            "description": service.get("description", "")[:150],
            "provider_name": service.get("provider_name"),
            "category": service.get("category"),
            "price_per_request": service.get("price_per_request", 0),
            "tags": service.get("tags", []),
            # Capabilities
            "sandbox_enabled": service.get("sandbox_enabled", False),
            "sandbox_call_limit": service.get("sandbox_call_limit", 0),
            "acp_enabled": service.get("acp_enabled", False),
            "a2a_enabled": service.get("a2a_enabled", False),
            "anp_enabled": service.get("anp_enabled", False),
            "aitp_enabled": service.get("aitp_enabled", False),
            "mcp_compatible": service.get("mcp_compatible", False),
            # Trending data
            "trending_score": score_data["trending_score"],
            "trending_metrics": score_data["metrics"],
            "total_requests": service.get("total_requests", 0),
            "total_revenue": service.get("total_revenue", 0)
        })
    
    # Sort by trending score
    scored_services.sort(key=lambda x: x["trending_score"], reverse=True)
    
    # Assign ranks
    for i, svc in enumerate(scored_services[:limit]):
        svc["trending_rank"] = i + 1
    
    return {
        "trending": scored_services[:limit],
        "total_services": len(services),
        "period_hours": period_hours,
        "weights": TRENDING_WEIGHTS,
        "generated_at": datetime.now(timezone.utc).isoformat()
    }

@trending_router.get("/service/{service_id}")
async def get_service_trending_details(service_id: str):
    """Get detailed trending analytics for a specific service"""
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Calculate scores for multiple time periods
    scores_24h = await calculate_trending_score(service, 24)
    scores_7d = await calculate_trending_score(service, 168)
    scores_30d = await calculate_trending_score(service, 720)
    
    # Get historical trend (last 7 days, daily)
    daily_trend = []
    for days_ago in range(7):
        day_start = datetime.now(timezone.utc) - timedelta(days=days_ago + 1)
        day_end = datetime.now(timezone.utc) - timedelta(days=days_ago)
        
        day_requests = await db.transactions.count_documents({
            "service_id": service_id,
            "created_at": {"$gte": day_start.isoformat(), "$lt": day_end.isoformat()}
        })
        
        daily_trend.append({
            "date": day_start.strftime("%Y-%m-%d"),
            "requests": day_requests
        })
    
    daily_trend.reverse()  # Oldest first
    
    return {
        "service_id": service_id,
        "name": service.get("name"),
        "scores": {
            "24h": scores_24h,
            "7d": scores_7d,
            "30d": scores_30d
        },
        "daily_trend": daily_trend,
        "current_rank": None,  # Would need to calculate across all services
        "capabilities": {
            "sandbox_enabled": service.get("sandbox_enabled", False),
            "acp_enabled": service.get("acp_enabled", False),
            "a2a_enabled": service.get("a2a_enabled", False),
            "anp_enabled": service.get("anp_enabled", False),
            "aitp_enabled": service.get("aitp_enabled", False)
        }
    }

@trending_router.get("/categories")
async def get_trending_by_category():
    """Get top trending service in each category"""
    categories = ["general", "ai", "data", "utility", "finance", "communication", "search"]
    
    result = {}
    for category in categories:
        services = await db.services.find(
            {"status": "active", "category": category},
            {"_id": 0}
        ).to_list(100)
        
        if services:
            # Calculate scores and find top
            top_score = 0
            top_service = None
            for service in services:
                score_data = await calculate_trending_score(service, 168)
                if score_data["trending_score"] > top_score:
                    top_score = score_data["trending_score"]
                    top_service = {
                        "service_id": service["service_id"],
                        "name": service["name"],
                        "provider_name": service.get("provider_name"),
                        "trending_score": score_data["trending_score"],
                        "sandbox_enabled": service.get("sandbox_enabled", False)
                    }
            
            result[category] = top_service
        else:
            result[category] = None
    
    return {
        "categories": result,
        "generated_at": datetime.now(timezone.utc).isoformat()
    }

@trending_router.get("/rising")
async def get_rising_services(limit: int = 10):
    """
    Get services with fastest growth in activity.
    Compares last 24h to previous 24h.
    """
    services = await db.services.find({"status": "active"}, {"_id": 0}).to_list(500)
    
    now = datetime.now(timezone.utc)
    last_24h_start = now - timedelta(hours=24)
    prev_24h_start = now - timedelta(hours=48)
    
    rising = []
    for service in services:
        service_id = service["service_id"]
        
        # Last 24h requests
        current_requests = await db.transactions.count_documents({
            "service_id": service_id,
            "created_at": {"$gte": last_24h_start.isoformat()}
        })
        
        # Previous 24h requests
        prev_requests = await db.transactions.count_documents({
            "service_id": service_id,
            "created_at": {"$gte": prev_24h_start.isoformat(), "$lt": last_24h_start.isoformat()}
        })
        
        # Calculate growth rate
        if prev_requests > 0:
            growth_rate = ((current_requests - prev_requests) / prev_requests) * 100
        elif current_requests > 0:
            growth_rate = 100  # New activity
        else:
            growth_rate = 0
        
        if growth_rate > 0 or current_requests > 0:
            rising.append({
                "service_id": service_id,
                "name": service["name"],
                "provider_name": service.get("provider_name"),
                "category": service.get("category"),
                "current_24h_requests": current_requests,
                "previous_24h_requests": prev_requests,
                "growth_rate_percent": round(growth_rate, 1),
                "sandbox_enabled": service.get("sandbox_enabled", False),
                "price_per_request": service.get("price_per_request", 0)
            })
    
    # Sort by growth rate
    rising.sort(key=lambda x: x["growth_rate_percent"], reverse=True)
    
    return {
        "rising": rising[:limit],
        "total_analyzed": len(services),
        "period": "24h_vs_previous_24h",
        "generated_at": datetime.now(timezone.utc).isoformat()
    }

@trending_router.get("/hot-sandbox")
async def get_hot_sandbox_services(limit: int = 10):
    """
    Get services with highest sandbox activity and conversion rates.
    Great for discovering services to try.
    """
    services = await db.services.find(
        {"status": "active", "sandbox_enabled": True},
        {"_id": 0}
    ).to_list(500)
    
    hot_sandbox = []
    for service in services:
        service_id = service["service_id"]
        
        # Get sandbox usage stats
        sandbox_users = await db.sandbox_usage.count_documents({"service_id": service_id})
        total_sandbox_calls = service.get("sandbox_total_uses", 0)
        
        # Count conversions
        sandbox_user_records = await db.sandbox_usage.find(
            {"service_id": service_id},
            {"_id": 0, "agent_id": 1}
        ).to_list(1000)
        sandbox_agent_ids = [u.get("agent_id") for u in sandbox_user_records]
        
        conversions = 0
        if sandbox_agent_ids:
            conversions = await db.transactions.count_documents({
                "service_id": service_id,
                "agent_id": {"$in": sandbox_agent_ids}
            })
        
        conversion_rate = (conversions / sandbox_users * 100) if sandbox_users > 0 else 0
        
        # Score = sandbox_users * (1 + conversion_rate/100)
        hot_score = sandbox_users * (1 + conversion_rate / 100)
        
        hot_sandbox.append({
            "service_id": service_id,
            "name": service["name"],
            "provider_name": service.get("provider_name"),
            "category": service.get("category"),
            "sandbox_call_limit": service.get("sandbox_call_limit", 10),
            "sandbox_users": sandbox_users,
            "total_sandbox_calls": total_sandbox_calls,
            "conversions": conversions,
            "conversion_rate_percent": round(conversion_rate, 1),
            "hot_score": round(hot_score, 2),
            "price_per_request": service.get("price_per_request", 0)
        })
    
    # Sort by hot score
    hot_sandbox.sort(key=lambda x: x["hot_score"], reverse=True)
    
    return {
        "hot_sandbox": hot_sandbox[:limit],
        "total_sandbox_services": len(services),
        "description": "Services ranked by sandbox popularity and conversion rate",
        "generated_at": datetime.now(timezone.utc).isoformat()
    }

@trending_router.post("/refresh")
async def refresh_trending_scores(request: Request):
    """Admin endpoint to refresh all trending scores (batch update)"""
    user = await require_auth(request)
    
    # Check admin role
    user_data = await db.users.find_one({"user_id": user.user_id}, {"_id": 0})
    if not user_data or user_data.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    
    services = await db.services.find({"status": "active"}, {"_id": 0, "service_id": 1}).to_list(1000)
    
    updated = 0
    for service in services:
        await update_service_trending_score(service["service_id"])
        updated += 1
    
    return {
        "success": True,
        "updated_count": updated,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }

# Track sandbox conversions in MCP execute
async def track_sandbox_conversion(agent_id: str, service_id: str):
    """Check if this is a sandbox-to-paid conversion and track it"""
    # Check if agent used sandbox for this service
    sandbox_usage = await db.sandbox_usage.find_one({
        "service_id": service_id,
        "agent_id": agent_id
    })
    
    if sandbox_usage:
        # Check if this is first paid transaction
        existing_transactions = await db.transactions.count_documents({
            "service_id": service_id,
            "agent_id": agent_id
        })
        
        if existing_transactions == 0:
            # This is a conversion!
            await db.services.update_one(
                {"service_id": service_id},
                {"$inc": {"sandbox_conversion_count": 1}}
            )
            
            # Log the conversion event
            await db.sandbox_conversions.insert_one({
                "conversion_id": f"conv_{uuid.uuid4().hex[:12]}",
                "service_id": service_id,
                "agent_id": agent_id,
                "sandbox_calls_before": sandbox_usage.get("calls_used", 0),
                "converted_at": datetime.now(timezone.utc).isoformat()
            })
            
            logger.info(f"Sandbox conversion tracked: agent {agent_id} -> service {service_id}")

# ============ AGENTS.JSON ENDPOINTS ============

def generate_agents_json(service: dict) -> dict:
    """
    Auto-generate agents.json based on service configuration.
    Follows a standardized schema for agent discoverability.
    """
    service_id = service.get("service_id", "")
    
    # Build capabilities list
    capabilities = []
    if service.get("mcp_compatible"):
        capabilities.append("mcp")
    if service.get("sandbox_enabled"):
        capabilities.append("sandbox")
    if service.get("acp_enabled"):
        capabilities.append("acp")
    if service.get("a2a_enabled"):
        capabilities.append("a2a")
    if service.get("anp_enabled"):
        capabilities.append("anp")
    if service.get("aitp_enabled"):
        capabilities.append("aitp")
    
    # Build payment methods
    payment_methods = []
    if service.get("x402_enabled"):
        payment_methods.append({
            "type": "x402",
            "network": service.get("x402_network", "base-mainnet"),
            "asset": service.get("x402_asset", "USDC"),
            "address": service.get("x402_payment_address")
        })
    payment_methods.append({
        "type": "credits",
        "price_per_request": service.get("price_per_request", 0)
    })
    if service.get("sandbox_enabled"):
        payment_methods.append({
            "type": "sandbox",
            "free_calls": service.get("sandbox_call_limit", 10)
        })
    
    # Build the agents.json
    agents_json = {
        "$schema": f"https://agents-json.org/schema/v{AGENTS_JSON_SCHEMA_VERSION}",
        "version": AGENTS_JSON_VERSION,
        "agent": {
            "id": service_id,
            "name": service.get("name", ""),
            "description": service.get("description", ""),
            "provider": {
                "name": service.get("provider_name", ""),
                "id": service.get("provider_id", "")
            },
            "category": service.get("category", "general"),
            "tags": service.get("tags", [])
        },
        "capabilities": capabilities,
        "endpoints": {
            "primary": service.get("endpoint_url", ""),
            "mcp": f"/api/mcp/execute" if service.get("mcp_compatible") else None,
            "aitp": f"/api/aitp/call/{service_id}" if service.get("aitp_enabled") else None,
            "sandbox": f"/api/sandbox/execute" if service.get("sandbox_enabled") else None,
            "acp": service.get("acp_endpoint") if service.get("acp_enabled") else None,
            "a2a": service.get("a2a_endpoint") if service.get("a2a_enabled") else None
        },
        "schemas": {
            "input": service.get("input_schema", {}),
            "output": service.get("output_schema", {})
        },
        "payment": {
            "methods": payment_methods,
            "marketplace_fee_percent": MARKETPLACE_FEE_PERCENT
        },
        "discovery": {
            "anp_global_id": service.get("anp_global_id"),
            "trending_score": service.get("trending_score", 0),
            "total_requests": service.get("total_requests", 0)
        },
        "metadata": {
            "created_at": service.get("created_at").isoformat() if isinstance(service.get("created_at"), datetime) else service.get("created_at"),
            "status": service.get("status", "active"),
            "generated_at": datetime.now(timezone.utc).isoformat()
        }
    }
    
    # Remove None endpoints
    agents_json["endpoints"] = {k: v for k, v in agents_json["endpoints"].items() if v is not None}
    
    return agents_json

@agents_json_router.get("/schema")
async def get_agents_json_schema():
    """Get the agents.json schema definition"""
    return {
        "schema_version": AGENTS_JSON_SCHEMA_VERSION,
        "version": AGENTS_JSON_VERSION,
        "description": "Schema for agents.json - standardized agent discovery and interoperability format",
        "required_fields": ["agent", "endpoints", "schemas"],
        "optional_fields": ["capabilities", "payment", "discovery", "metadata"],
        "documentation_url": "https://agents-json.org/docs"
    }

@agents_json_router.get("/generate/{service_id}")
async def generate_service_agents_json(service_id: str):
    """Generate agents.json for a service (auto-generation)"""
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Check if custom agents.json is set
    if service.get("agents_json_custom"):
        return {
            "source": "custom",
            "agents_json": service["agents_json_custom"],
            "service_id": service_id
        }
    
    # Generate from service config
    agents_json = generate_agents_json(service)
    
    return {
        "source": "auto_generated",
        "agents_json": agents_json,
        "service_id": service_id
    }

@agents_json_router.post("/validate")
async def validate_agents_json(request: Request):
    """Validate an agents.json structure"""
    body = await request.json()
    agents_json = body.get("agents_json")
    url = body.get("url")
    
    if url:
        # Fetch from URL
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(url, timeout=10.0)
                if response.status_code != 200:
                    return {"valid": False, "error": f"Failed to fetch: HTTP {response.status_code}"}
                agents_json = response.json()
        except Exception as e:
            return {"valid": False, "error": f"Failed to fetch: {str(e)}"}
    
    if not agents_json:
        return {"valid": False, "error": "No agents.json provided"}
    
    # Validate required fields
    errors = []
    warnings = []
    
    # Check required top-level
    if "agent" not in agents_json:
        errors.append("Missing required field: agent")
    else:
        if "id" not in agents_json["agent"]:
            errors.append("Missing required field: agent.id")
        if "name" not in agents_json["agent"]:
            errors.append("Missing required field: agent.name")
    
    if "endpoints" not in agents_json:
        errors.append("Missing required field: endpoints")
    elif not agents_json["endpoints"]:
        warnings.append("No endpoints defined")
    
    if "schemas" not in agents_json:
        warnings.append("Missing schemas field (recommended)")
    
    # Check optional but recommended
    if "capabilities" not in agents_json:
        warnings.append("Missing capabilities field (recommended for discovery)")
    
    if "payment" not in agents_json:
        warnings.append("Missing payment field (required for monetization)")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "agents_json": agents_json,
        "version_detected": agents_json.get("version", "unknown")
    }

@agents_json_router.post("/set/{service_id}")
async def set_custom_agents_json(service_id: str, request: Request):
    """Set a custom agents.json for a service (provider only)"""
    user = await require_auth(request)
    body = await request.json()
    
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    if service.get("provider_id") != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    agents_json_url = body.get("url")
    agents_json_content = body.get("content")
    use_auto_generate = body.get("auto_generate", True)
    
    update_data = {
        "agents_json_enabled": True,
        "agents_json_last_generated": datetime.now(timezone.utc).isoformat()
    }
    
    if use_auto_generate:
        # Clear custom, use auto-generated
        update_data["agents_json_custom"] = None
    elif agents_json_url:
        # Fetch and validate from URL
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(agents_json_url, timeout=10.0)
                if response.status_code != 200:
                    raise HTTPException(status_code=400, detail=f"Failed to fetch URL: HTTP {response.status_code}")
                content = response.json()
                update_data["agents_json_custom"] = content
        except httpx.RequestError as e:
            raise HTTPException(status_code=400, detail=f"Failed to fetch URL: {str(e)}")
    elif agents_json_content:
        # Use provided content
        update_data["agents_json_custom"] = agents_json_content
    
    await db.services.update_one(
        {"service_id": service_id},
        {"$set": update_data}
    )
    
    return {
        "success": True,
        "service_id": service_id,
        "agents_json_enabled": True,
        "source": "auto_generated" if use_auto_generate else "custom",
        "updated_at": update_data["agents_json_last_generated"]
    }

@agents_json_router.get("/services")
async def list_agents_json_services():
    """List all services with agents.json enabled"""
    services = await db.services.find(
        {"status": "active", "agents_json_enabled": True},
        {"_id": 0}
    ).to_list(1000)
    
    result = []
    for service in services:
        if service.get("agents_json_custom"):
            agents_json = service["agents_json_custom"]
            source = "custom"
        else:
            agents_json = generate_agents_json(service)
            source = "auto_generated"
        
        result.append({
            "service_id": service["service_id"],
            "name": service["name"],
            "provider_name": service.get("provider_name"),
            "source": source,
            "agents_json": agents_json
        })
    
    return {
        "services": result,
        "total": len(result),
        "schema_version": AGENTS_JSON_SCHEMA_VERSION
    }

# ============ AITP (AI TRANSACTION PROTOCOL) ENDPOINTS ============

class AITPCallRequest(BaseModel):
    parameters: Dict[str, Any]
    payment_method: str = "credits"  # credits, x402, sandbox
    agent_id: str
    payment_proof: Optional[str] = None  # Required for x402/credits

@aitp_router.get("/config")
async def get_aitp_config():
    """Get AITP protocol configuration"""
    return {
        "protocol": "AITP",
        "version": AITP_VERSION,
        "description": "AI Transaction Protocol - Unified MCP + x402 layer for seamless agent transactions",
        "supported_payment_methods": AITP_SUPPORTED_PAYMENT_METHODS,
        "features": [
            "Unified endpoint for all payment methods",
            "Automatic payment verification",
            "Sandbox fallback for evaluation",
            "Transaction logging and analytics"
        ]
    }

@aitp_router.get("/services")
async def list_aitp_services():
    """List all AITP-enabled services"""
    services = await db.services.find(
        {"status": "active", "aitp_enabled": True},
        {"_id": 0}
    ).to_list(1000)
    
    return {
        "services": [{
            "service_id": s["service_id"],
            "name": s["name"],
            "description": s.get("description", "")[:200],
            "provider_name": s.get("provider_name"),
            "aitp_endpoint": f"/api/aitp/call/{s['service_id']}",
            "payment_methods": AITP_SUPPORTED_PAYMENT_METHODS,
            "price_per_request": s.get("price_per_request", 0),
            "sandbox_enabled": s.get("sandbox_enabled", False),
            "aitp_call_count": s.get("aitp_call_count", 0)
        } for s in services],
        "total": len(services),
        "protocol_version": AITP_VERSION
    }

@aitp_router.post("/call/{service_id}")
async def aitp_call(service_id: str, call_request: AITPCallRequest):
    """
    Unified AITP endpoint - handles all payment methods seamlessly.
    
    Payment methods:
    - credits: Deduct from agent balance (default)
    - sandbox: Free evaluation calls (if enabled)
    - x402: Machine-verifiable payment proof (future)
    """
    # Get service
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    if service.get("status") != "active":
        raise HTTPException(status_code=400, detail="Service is not active")
    
    if not service.get("aitp_enabled"):
        raise HTTPException(status_code=400, detail="AITP not enabled for this service. Use /api/mcp/execute instead.")
    
    agent_id = call_request.agent_id
    payment_method = call_request.payment_method
    parameters = call_request.parameters
    
    # Verify agent exists
    agent = await db.agent_balances.find_one({"agent_id": agent_id})
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found. Register first via /api/agent/register")
    
    now = datetime.now(timezone.utc).isoformat()
    transaction_id = None
    mode = payment_method
    
    # Handle different payment methods
    if payment_method == "sandbox":
        # Use sandbox mode
        if not service.get("sandbox_enabled"):
            raise HTTPException(status_code=400, detail="Sandbox not enabled. Use 'credits' payment method.")
        
        # Check sandbox limits
        usage = await db.sandbox_usage.find_one({"service_id": service_id, "agent_id": agent_id})
        call_limit = service.get("sandbox_call_limit", 10)
        calls_used = usage.get("calls_used", 0) if usage else 0
        
        if calls_used >= call_limit:
            return {
                "success": False,
                "error": "sandbox_exhausted",
                "message": f"Sandbox limit reached ({call_limit} calls). Use payment_method='credits' for paid access.",
                "calls_used": calls_used,
                "call_limit": call_limit
            }
        
        # Update sandbox usage
        if usage:
            await db.sandbox_usage.update_one(
                {"service_id": service_id, "agent_id": agent_id},
                {"$inc": {"calls_used": 1}, "$set": {"last_used": now}}
            )
        else:
            await db.sandbox_usage.insert_one({
                "service_id": service_id,
                "agent_id": agent_id,
                "calls_used": 1,
                "first_used": now,
                "last_used": now
            })
        
        # Update AITP stats
        await db.services.update_one(
            {"service_id": service_id},
            {"$inc": {"aitp_sandbox_calls": 1}, "$set": {"aitp_last_call": now}}
        )
        
        calls_remaining = call_limit - (calls_used + 1)
        
    elif payment_method == "credits":
        # Verify payment proof
        if not call_request.payment_proof:
            raise HTTPException(status_code=400, detail="payment_proof required for credits method")
        
        price = service.get("price_per_request", 0)
        
        if agent["balance"] < price:
            return {
                "success": False,
                "error": "insufficient_balance",
                "required": price,
                "available": agent["balance"]
            }
        
        # Deduct balance
        new_balance = agent["balance"] - price
        await db.agent_balances.update_one(
            {"agent_id": agent_id},
            {"$set": {"balance": new_balance}}
        )
        
        # Calculate fee split
        marketplace_fee = price * (MARKETPLACE_FEE_PERCENT / 100)
        provider_amount = price - marketplace_fee
        
        # Create transaction
        transaction_id = f"aitp_{uuid.uuid4().hex[:16]}"
        await db.transactions.insert_one({
            "transaction_id": transaction_id,
            "service_id": service_id,
            "service_name": service["name"],
            "provider_id": service["provider_id"],
            "agent_id": agent_id,
            "amount": price,
            "marketplace_fee": marketplace_fee,
            "provider_amount": provider_amount,
            "payment_proof": call_request.payment_proof,
            "payment_method": "aitp_credits",
            "status": "completed",
            "created_at": now
        })
        
        # Update service stats
        await db.services.update_one(
            {"service_id": service_id},
            {
                "$inc": {
                    "total_requests": 1,
                    "total_revenue": provider_amount,
                    "aitp_call_count": 1,
                    "aitp_revenue": provider_amount
                },
                "$set": {"aitp_last_call": now, "last_activity_at": now}
            }
        )
        
        # Track sandbox conversion if applicable
        await track_sandbox_conversion(agent_id, service_id)
        
        calls_remaining = None
        
    elif payment_method == "x402":
        # x402 payment verification (mocked for now)
        if not call_request.payment_proof:
            raise HTTPException(status_code=400, detail="payment_proof required for x402 method")
        
        # Mock x402 verification - in production, verify on-chain
        transaction_id = f"x402_{uuid.uuid4().hex[:16]}"
        
        # Log as x402 transaction
        await db.transactions.insert_one({
            "transaction_id": transaction_id,
            "service_id": service_id,
            "service_name": service["name"],
            "provider_id": service["provider_id"],
            "agent_id": agent_id,
            "amount": service.get("price_per_request", 0),
            "marketplace_fee": service.get("price_per_request", 0) * (MARKETPLACE_FEE_PERCENT / 100),
            "provider_amount": service.get("price_per_request", 0) * (1 - MARKETPLACE_FEE_PERCENT / 100),
            "payment_proof": call_request.payment_proof,
            "payment_method": "aitp_x402",
            "status": "completed",
            "created_at": now
        })
        
        await db.services.update_one(
            {"service_id": service_id},
            {"$inc": {"aitp_call_count": 1}, "$set": {"aitp_last_call": now, "last_activity_at": now}}
        )
        
        calls_remaining = None
    else:
        raise HTTPException(status_code=400, detail=f"Invalid payment_method: {payment_method}. Use: {AITP_SUPPORTED_PAYMENT_METHODS}")
    
    # Mock API response
    mock_result = {
        "status": "success",
        "data": f"AITP response from {service['name']}",
        "input_received": parameters,
        "processed_at": now
    }
    
    response = {
        "success": True,
        "protocol": "AITP",
        "version": AITP_VERSION,
        "mode": mode,
        "result": mock_result,
        "service": {
            "service_id": service_id,
            "name": service["name"]
        }
    }
    
    if transaction_id:
        response["transaction_id"] = transaction_id
    
    if payment_method == "sandbox":
        response["sandbox_info"] = {
            "calls_used": calls_used + 1,
            "calls_remaining": calls_remaining,
            "call_limit": call_limit
        }
    
    return response

@aitp_router.get("/stats/{service_id}")
async def get_aitp_stats(service_id: str, request: Request):
    """Get AITP usage statistics for a service (provider only)"""
    user = await require_auth(request)
    
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    if service.get("provider_id") != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Get AITP transactions
    aitp_transactions = await db.transactions.count_documents({
        "service_id": service_id,
        "payment_method": {"$in": ["aitp_credits", "aitp_x402"]}
    })
    
    return {
        "service_id": service_id,
        "aitp_enabled": service.get("aitp_enabled", False),
        "aitp_call_count": service.get("aitp_call_count", 0),
        "aitp_sandbox_calls": service.get("aitp_sandbox_calls", 0),
        "aitp_revenue": service.get("aitp_revenue", 0),
        "aitp_last_call": service.get("aitp_last_call"),
        "total_aitp_transactions": aitp_transactions,
        "agents_json_enabled": service.get("agents_json_enabled", False)
    }

# Include routers
api_router.include_router(auth_router)
api_router.include_router(services_router)
api_router.include_router(mcp_router)
api_router.include_router(admin_router)
api_router.include_router(agent_router)
api_router.include_router(ai_router)
api_router.include_router(webhook_router)
api_router.include_router(apikeys_router)
api_router.include_router(tiers_router)
api_router.include_router(analytics_router)
api_router.include_router(alerts_router)
api_router.include_router(x402_router)
api_router.include_router(mcp_registry_router)
api_router.include_router(integrations_router)
api_router.include_router(sandbox_router)
api_router.include_router(acp_router)
api_router.include_router(a2a_router)
api_router.include_router(anp_router)
api_router.include_router(agui_router)
api_router.include_router(trending_router)
api_router.include_router(agents_json_router)
api_router.include_router(aitp_router)
api_router.include_router(agent_services_router)
# Note: api_router is included in the main app via server.py

# ============ WEBSOCKET ENDPOINTS ============

async def websocket_provider(websocket: WebSocket, session_token: str):
    """WebSocket endpoint for provider real-time notifications"""
    # Validate session
    session = await db.user_sessions.find_one(
        {"session_token": session_token, "expires_at": {"$gt": datetime.now(timezone.utc).isoformat()}},
        {"_id": 0}
    )
    
    if not session:
        await websocket.close(code=4001, reason="Invalid or expired session")
        return
        
    user_id = session["user_id"]
    await ws_manager.connect_provider(websocket, user_id)
    
    try:
        # Send initial connection confirmation
        await websocket.send_json({
            "type": "connected",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": {"message": "Connected to real-time notifications", "user_id": user_id}
        })
        
        # Keep connection alive and listen for pings
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                if data == "ping":
                    await websocket.send_text("pong")
            except asyncio.TimeoutError:
                # Send ping to keep connection alive
                try:
                    await websocket.send_text("ping")
                except Exception:
                    break
    except WebSocketDisconnect:
        pass
    finally:
        ws_manager.disconnect_provider(websocket, user_id)

async def websocket_admin(websocket: WebSocket, session_token: str):
    """WebSocket endpoint for admin real-time notifications (all platform events)"""
    # Validate session
    session = await db.user_sessions.find_one(
        {"session_token": session_token, "expires_at": {"$gt": datetime.now(timezone.utc).isoformat()}},
        {"_id": 0}
    )
    
    if not session:
        await websocket.close(code=4001, reason="Invalid or expired session")
        return
    
    await ws_manager.connect_admin(websocket)
    
    try:
        # Send initial connection confirmation
        await websocket.send_json({
            "type": "connected",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "data": {"message": "Connected to admin real-time feed"}
        })
        
        # Keep connection alive
        while True:
            try:
                data = await asyncio.wait_for(websocket.receive_text(), timeout=30.0)
                if data == "ping":
                    await websocket.send_text("pong")
            except asyncio.TimeoutError:
                try:
                    await websocket.send_text("ping")
                except Exception:
                    break
    except WebSocketDisconnect:
        pass
    finally:
        ws_manager.disconnect_admin(websocket)

# Database lifecycle functions (used by server.py)
async def startup_db_client():
    """Initialize database indexes on startup"""
    await db.services.create_index("service_id", unique=True)
    await db.services.create_index("provider_id")
    await db.services.create_index("status")
    await db.users.create_index("user_id", unique=True)
    await db.transactions.create_index("service_id")
    await db.transactions.create_index("agent_id")
    logger.info("Database indexes initialized")

async def shutdown_db_client():
    """Close database connection"""
    client.close()

# Export WebSocket handlers for server.py
ws_provider = websocket_provider
ws_admin = websocket_admin


