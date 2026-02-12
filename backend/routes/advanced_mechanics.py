"""
Advanced Mechanics API Routes

Features:
- Agent Reputation Portability - Reputation scores that transfer across services
"""

from fastapi import APIRouter, HTTPException, Request, Query
from typing import Optional, List
from datetime import datetime, timezone
import logging

from database import db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/advanced", tags=["Advanced Mechanics"])


# ============================================================
# Agent Reputation Portability
# ============================================================

@router.get("/reputation/agent/{agent_id}")
async def get_agent_reputation(agent_id: str):
    """
    Get portable reputation score for an agent.
    This score transfers across all services they use.
    """
    # Calculate reputation from various sources
    
    # Transaction history
    transactions = await db.transactions.find(
        {"agent_id": agent_id},
        {"_id": 0}
    ).to_list(1000)
    
    # Successful service calls
    successful_calls = len([t for t in transactions if t.get("status") == "completed"])
    total_calls = len(transactions)
    success_rate = (successful_calls / total_calls * 100) if total_calls > 0 else 0
    
    # Workflow executions
    workflow_executions = await db.workflow_executions.count_documents({
        "executor_id": agent_id
    })
    
    # Referral contributions
    referrals = await db.referral_conversions.count_documents({
        "referrer_id": agent_id
    })
    
    # Calculate composite score
    # Formula: 40% success rate + 30% activity + 20% workflows + 10% referrals
    activity_score = min(100, total_calls * 2)  # Max 100 for 50+ calls
    workflow_score = min(100, workflow_executions * 10)  # Max 100 for 10+ workflows
    referral_score = min(100, referrals * 20)  # Max 100 for 5+ referrals
    
    reputation_score = (
        success_rate * 0.4 +
        activity_score * 0.3 +
        workflow_score * 0.2 +
        referral_score * 0.1
    )
    
    # Determine tier
    tier = _get_agent_tier(reputation_score)
    
    # Get tier benefits
    benefits = _get_tier_benefits(tier)
    
    reputation = {
        "agent_id": agent_id,
        "reputation_score": round(reputation_score, 1),
        "tier": tier,
        "tier_benefits": benefits,
        "components": {
            "success_rate": round(success_rate, 1),
            "activity_score": round(activity_score, 1),
            "workflow_score": round(workflow_score, 1),
            "referral_score": round(referral_score, 1)
        },
        "stats": {
            "total_transactions": total_calls,
            "successful_transactions": successful_calls,
            "workflow_executions": workflow_executions,
            "referrals": referrals
        },
        "portable": True,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Store/update agent reputation
    await db.agent_reputations.update_one(
        {"agent_id": agent_id},
        {"$set": reputation},
        upsert=True
    )
    
    return reputation


def _get_agent_tier(score: float) -> str:
    """Determine agent tier based on reputation score"""
    if score >= 90:
        return "diamond"
    elif score >= 75:
        return "gold"
    elif score >= 50:
        return "silver"
    elif score >= 25:
        return "bronze"
    else:
        return "standard"


def _get_tier_benefits(tier: str) -> dict:
    """Get benefits for each tier"""
    benefits = {
        "diamond": {
            "discount_percent": 20,
            "priority_access": True,
            "extended_rate_limits": 3.0,
            "early_access_features": True,
            "dedicated_support": True
        },
        "gold": {
            "discount_percent": 15,
            "priority_access": True,
            "extended_rate_limits": 2.0,
            "early_access_features": True,
            "dedicated_support": False
        },
        "silver": {
            "discount_percent": 10,
            "priority_access": False,
            "extended_rate_limits": 1.5,
            "early_access_features": False,
            "dedicated_support": False
        },
        "bronze": {
            "discount_percent": 5,
            "priority_access": False,
            "extended_rate_limits": 1.2,
            "early_access_features": False,
            "dedicated_support": False
        },
        "standard": {
            "discount_percent": 0,
            "priority_access": False,
            "extended_rate_limits": 1.0,
            "early_access_features": False,
            "dedicated_support": False
        }
    }
    return benefits.get(tier, benefits["standard"])


@router.get("/reputation/leaderboard")
async def get_reputation_leaderboard(limit: int = 20):
    """
    Get top agents by reputation score.
    """
    agents = await db.agent_reputations.find(
        {},
        {"_id": 0}
    ).sort("reputation_score", -1).limit(limit).to_list(limit)
    
    leaderboard = []
    for i, agent in enumerate(agents):
        leaderboard.append({
            "rank": i + 1,
            "agent_id": agent["agent_id"],
            "reputation_score": agent["reputation_score"],
            "tier": agent["tier"],
            "stats": agent.get("stats", {})
        })
    
    return {"leaderboard": leaderboard, "total": len(leaderboard)}
