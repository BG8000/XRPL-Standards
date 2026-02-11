"""Agent behavior tracking service"""
import logging
from enum import Enum
from typing import Optional, Dict, Any
from datetime import datetime, timezone
from database import db

logger = logging.getLogger(__name__)


class AgentBehaviorSignal(str, Enum):
    PAYMENT_SUCCESS = "payment_success"
    PAYMENT_FAILURE = "payment_failure"
    RATE_LIMIT_HIT = "rate_limit_hit"
    TIER_LIMIT_HIT = "tier_limit_hit"
    REPEATED_FAILURES = "repeated_failures"
    HIGH_SPEND_RATE = "high_spend_rate"
    SANDBOX_EXHAUSTED = "sandbox_exhausted"
    SUSPICIOUS_PATTERN = "suspicious_pattern"
    GOOD_STANDING = "good_standing"
    PROTOCOL_VIOLATION = "protocol_violation"


def get_reputation_impact(signal: AgentBehaviorSignal) -> int:
    """Get the reputation score impact for a signal"""
    impacts = {
        AgentBehaviorSignal.PAYMENT_SUCCESS: 1,
        AgentBehaviorSignal.PAYMENT_FAILURE: -5,
        AgentBehaviorSignal.RATE_LIMIT_HIT: -2,
        AgentBehaviorSignal.TIER_LIMIT_HIT: -1,
        AgentBehaviorSignal.REPEATED_FAILURES: -10,
        AgentBehaviorSignal.HIGH_SPEND_RATE: 0,  # Neutral, just tracking
        AgentBehaviorSignal.SANDBOX_EXHAUSTED: 0,  # Neutral
        AgentBehaviorSignal.SUSPICIOUS_PATTERN: -15,
        AgentBehaviorSignal.GOOD_STANDING: 2,
        AgentBehaviorSignal.PROTOCOL_VIOLATION: -20
    }
    return impacts.get(signal, 0)


async def log_agent_behavior(
    agent_id: str,
    signal_type: AgentBehaviorSignal,
    service_id: Optional[str] = None,
    service_name: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
    severity: str = "info"
):
    """Log agent behavior signal for future reputation scoring"""
    log_entry = {
        "agent_id": agent_id,
        "signal_type": signal_type.value,
        "service_id": service_id,
        "service_name": service_name,
        "details": details or {},
        "severity": severity,
        "reputation_impact": get_reputation_impact(signal_type),
        "logged_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.agent_behavior_logs.insert_one(log_entry)
    logger.info(f"Agent behavior logged: {agent_id} - {signal_type.value}")


async def get_agent_reputation_score(agent_id: str) -> dict:
    """Calculate current reputation score from behavior logs"""
    logs = await db.agent_behavior_logs.find(
        {"agent_id": agent_id},
        {"_id": 0}
    ).to_list(1000)
    
    total_impact = sum(log.get("reputation_impact", 0) for log in logs)
    base_score = 100  # Start with perfect score
    score = max(0, min(100, base_score + total_impact))
    
    signal_counts = {}
    for log in logs:
        signal = log.get("signal_type", "unknown")
        signal_counts[signal] = signal_counts.get(signal, 0) + 1
    
    return {
        "agent_id": agent_id,
        "score": score,
        "total_signals": len(logs),
        "signal_breakdown": signal_counts,
        "tier": "excellent" if score >= 90 else "good" if score >= 70 else "fair" if score >= 50 else "poor"
    }
