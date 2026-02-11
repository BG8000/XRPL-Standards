"""
Configuration constants and settings for the AI Agent Marketplace
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Database
MONGO_URL = os.environ['MONGO_URL']
DB_NAME = os.environ['DB_NAME']

# Marketplace
MARKETPLACE_FEE_PERCENT = 10  # 10% marketplace fee

# LLM
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY', '')

# Email (Resend)
RESEND_API_KEY = os.environ.get('RESEND_API_KEY', '')
SENDER_EMAIL = os.environ.get('SENDER_EMAIL', 'onboarding@resend.dev')
EMAIL_ENABLED = bool(RESEND_API_KEY)

# Sandbox Mode
SANDBOX_CALL_LIMITS = [5, 10, 25, 50]
SANDBOX_DEFAULT_RATE_LIMIT = 5

# Protocol Configuration
ACP_CAPABILITIES = ["health", "validate", "describe", "negotiate", "ping"]
ACP_DEFAULT_TIMEOUT = 10

A2A_MAX_CHAIN_DEPTH = 5
A2A_CALLABLE_BY_OPTIONS = ["any", "verified", "allowlist"]

ANP_EVENT_TYPES = ["service.published", "service.updated", "service.deprecated", "service.discovered"]
ANP_NETWORK_ID = os.environ.get("ANP_NETWORK_ID", "nexus-primary")
ANP_PROTOCOL_VERSION = "1.0"
ANP_FEED_VERSION = "1.0"

AGUI_INTERACTION_TYPES = ["approval", "monitoring", "notification", "preview"]

# AITP
AITP_VERSION = "1.0"
AITP_SUPPORTED_PAYMENT_METHODS = ["x402", "credits", "sandbox"]

# agents.json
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

# x402 Ecosystem
X402_INDEX_API = "https://x402index.com/api"
X402_SCAN_BASE_URL = "https://x402scan.com"
X402_ECOSYSTEM_URL = "https://www.x402.org/ecosystem"

# MCP Registry
MCP_REGISTRY_BASE_URL = "https://registry.modelcontextprotocol.io"
MCP_REGISTRY_API_VERSION = "v0.1"

# GitHub API
GITHUB_API_BASE = "https://api.github.com"
GITHUB_METADATA_CACHE_SECONDS = 3600

# Hugging Face API
HUGGINGFACE_API_BASE = "https://huggingface.co/api"

# Subscription Tiers
SUBSCRIPTION_TIERS = {
    "sandbox": {
        "tier_id": "tier_sandbox",
        "name": "sandbox",
        "display_name": "Sandbox",
        "daily_call_limit": 100,
        "daily_spend_cap": 10.0,
        "rate_limit_multiplier": 0.5,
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
        "rate_limit_multiplier": 1.0,
        "priority": 2,
        "features": ["Full API access", "Email support", "Basic analytics"]
    },
    "pro": {
        "tier_id": "tier_pro",
        "name": "pro",
        "display_name": "Pro",
        "daily_call_limit": 10000,
        "daily_spend_cap": 1000.0,
        "rate_limit_multiplier": 2.0,
        "priority": 3,
        "features": ["Unlimited API access", "Priority support", "Advanced analytics", "Custom rate limits"]
    }
}

# Webhook Events
WEBHOOK_EVENTS = [
    "service.called",
    "payment.received",
    "service.status_changed",
    "daily.summary"
]

# Default Rate Limits
DEFAULT_RATE_LIMITS = {
    "requests_per_minute": 60,
    "requests_per_hour": 1000,
    "requests_per_day": 10000
}
