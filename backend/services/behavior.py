"""
Agent behavior logging service for reputation analysis
"""
from enum import Enum
from datetime import datetime, timezone
import uuid
import logging

from database import db

logger = logging.getLogger(__name__)


class AgentBehaviorSignal(str, Enum):
    # Positive signals
    PAYMENT_SUCCESS = "payment_success"
    TOOL_SUCCESS = "tool_success"
    REGISTRATION = "registration"
    TIER_UPGRADE = "tier_upgrade"
    
    # Neutral signals
    SANDBOX_USE = "sandbox_use"
    SANDBOX_EXHAUSTED = "sandbox_exhausted"
    
    # Warning signals
    RATE_LIMIT_HIT = "rate_limit_hit"
    TIER_LIMIT_HIT = "tier_limit_hit"
    TIER_LIMIT_WARNING = "tier_limit_warning"
    
    # Negative signals
    INVALID_PROOF = "invalid_proof"
    INSUFFICIENT_BALANCE = "insufficient_balance"
    TOOL_ERROR = "tool_error"


# Reputation impact configuration
REPUTATION_IMPACTS = {
    AgentBehaviorSignal.PAYMENT_SUCCESS: {"category": "reliability", "score_delta": 1},
    AgentBehaviorSignal.TOOL_SUCCESS: {"category": "reliability", "score_delta": 0.5},
    AgentBehaviorSignal.REGISTRATION: {"category": "engagement", "score_delta": 5},
    AgentBehaviorSignal.TIER_UPGRADE: {"category": "investment", "score_delta": 10},
    AgentBehaviorSignal.SANDBOX_USE: {"category": "exploration", "score_delta": 0.1},
    AgentBehaviorSignal.SANDBOX_EXHAUSTED: {"category": "exploration", "score_delta": 0},
    AgentBehaviorSignal.RATE_LIMIT_HIT: {"category": "compliance", "score_delta": -2},
    AgentBehaviorSignal.TIER_LIMIT_HIT: {"category": "compliance", "score_delta": -1},
    AgentBehaviorSignal.TIER_LIMIT_WARNING: {"category": "compliance", "score_delta": 0},
    AgentBehaviorSignal.INVALID_PROOF: {"category": "trust", "score_delta": -5},
    AgentBehaviorSignal.INSUFFICIENT_BALANCE: {"category": "reliability", "score_delta": -1},
    AgentBehaviorSignal.TOOL_ERROR: {"category": "reliability", "score_delta": -0.5},
}


async def log_agent_behavior(
    agent_id: str,
    signal_type: AgentBehaviorSignal,
    service_id: str = None,
    service_name: str = None,
    details: dict = None,
    severity: str = "info"
):
    """Log an agent behavior signal for reputation analysis"""
    impact = REPUTATION_IMPACTS.get(signal_type, {"category": "unknown", "score_delta": 0})
    
    log_doc = {
        "log_id": f"abl_{uuid.uuid4().hex[:16]}",
        "agent_id": agent_id,
        "signal_type": signal_type.value,
        "service_id": service_id,
        "service_name": service_name,
        "details": details or {},
        "severity": severity,
        "reputation_impact": impact,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
    
    await db.agent_behavior_logs.insert_one(log_doc)
    logger.debug(f"Agent behavior logged: {agent_id} - {signal_type.value}")
    
    return log_doc
