"""
Advanced Mechanics API Routes

Features:
- Agent Reputation Portability - Reputation scores that transfer across services
- Bounty System - Providers post bounties for agent achievements
- Time-Limited Promotions - "Happy Hour" discounts during low-traffic periods
"""

from fastapi import APIRouter, HTTPException, Request, Query
from typing import Optional, List
from datetime import datetime, timezone, timedelta
import uuid
import logging

from database import db
from routes.auth import require_auth
from services.anp_events import emit_anp_event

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


# ============================================================
# Bounty System
# ============================================================

@router.get("/bounties")
async def list_bounties(
    status: str = Query("active", enum=["active", "completed", "expired", "all"]),
    category: Optional[str] = None,
    limit: int = 20
):
    """
    List available bounties.
    """
    query = {}
    if status != "all":
        query["status"] = status
    if category:
        query["category"] = category
    
    bounties = await db.bounties.find(
        query,
        {"_id": 0}
    ).sort("reward_amount", -1).limit(limit).to_list(limit)
    
    return {"bounties": bounties, "total": len(bounties)}


@router.post("/bounties")
async def create_bounty(request: Request):
    """
    Create a new bounty (provider only).
    """
    user = await require_auth(request)
    body = await request.json()
    
    if not body.get("title"):
        raise HTTPException(status_code=400, detail="Bounty title is required")
    if not body.get("reward_amount") or body["reward_amount"] < 10:
        raise HTTPException(status_code=400, detail="Minimum reward is 10 credits")
    
    bounty_id = f"bounty_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc)
    
    # Default expiry: 30 days
    expires_at = body.get("expires_at") or (now + timedelta(days=30)).isoformat()
    
    bounty = {
        "bounty_id": bounty_id,
        "title": body["title"],
        "description": body.get("description", ""),
        "category": body.get("category", "general"),
        "reward_amount": body["reward_amount"],
        "reward_currency": "credits",
        "creator_id": user.user_id,
        "creator_name": user.name or user.email,
        "service_id": body.get("service_id"),  # Optional - can be service-specific
        "requirements": body.get("requirements", []),
        "success_criteria": body.get("success_criteria", ""),
        "max_claims": body.get("max_claims", 1),
        "current_claims": 0,
        "status": "active",
        "created_at": now.isoformat(),
        "expires_at": expires_at,
        "claims": []
    }
    
    await db.bounties.insert_one(bounty)
    
    # Emit ANP event
    await emit_anp_event(
        event_type="bounty.created",
        agent_id=user.user_id,
        payload={
            "bounty_id": bounty_id,
            "title": bounty["title"],
            "reward": bounty["reward_amount"]
        }
    )
    
    return {
        "bounty_id": bounty_id,
        "status": "active",
        "message": "Bounty created successfully"
    }


@router.get("/bounties/{bounty_id}")
async def get_bounty(bounty_id: str):
    """
    Get bounty details.
    """
    bounty = await db.bounties.find_one(
        {"bounty_id": bounty_id},
        {"_id": 0}
    )
    
    if not bounty:
        raise HTTPException(status_code=404, detail="Bounty not found")
    
    return bounty


@router.post("/bounties/{bounty_id}/claim")
async def claim_bounty(bounty_id: str, request: Request):
    """
    Submit a claim for a bounty.
    """
    user = await require_auth(request)
    body = await request.json()
    
    bounty = await db.bounties.find_one(
        {"bounty_id": bounty_id},
        {"_id": 0}
    )
    
    if not bounty:
        raise HTTPException(status_code=404, detail="Bounty not found")
    
    if bounty["status"] != "active":
        raise HTTPException(status_code=400, detail="Bounty is no longer active")
    
    if bounty["current_claims"] >= bounty["max_claims"]:
        raise HTTPException(status_code=400, detail="Bounty has reached maximum claims")
    
    # Check if user already claimed
    existing_claim = next(
        (c for c in bounty.get("claims", []) if c["claimant_id"] == user.user_id),
        None
    )
    if existing_claim:
        raise HTTPException(status_code=400, detail="You have already submitted a claim")
    
    now = datetime.now(timezone.utc).isoformat()
    
    claim = {
        "claim_id": f"claim_{uuid.uuid4().hex[:12]}",
        "claimant_id": user.user_id,
        "claimant_name": user.name or user.email,
        "submission": body.get("submission", ""),
        "proof": body.get("proof", ""),
        "status": "pending",  # pending, approved, rejected
        "submitted_at": now
    }
    
    await db.bounties.update_one(
        {"bounty_id": bounty_id},
        {
            "$push": {"claims": claim},
            "$inc": {"current_claims": 1}
        }
    )
    
    return {
        "claim_id": claim["claim_id"],
        "status": "pending",
        "message": "Claim submitted for review"
    }


@router.post("/bounties/{bounty_id}/claims/{claim_id}/approve")
async def approve_bounty_claim(bounty_id: str, claim_id: str, request: Request):
    """
    Approve a bounty claim (bounty creator only).
    """
    user = await require_auth(request)
    
    bounty = await db.bounties.find_one(
        {"bounty_id": bounty_id},
        {"_id": 0}
    )
    
    if not bounty:
        raise HTTPException(status_code=404, detail="Bounty not found")
    
    if bounty["creator_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Only bounty creator can approve claims")
    
    claim = next((c for c in bounty.get("claims", []) if c["claim_id"] == claim_id), None)
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    if claim["status"] != "pending":
        raise HTTPException(status_code=400, detail="Claim has already been processed")
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Update claim status
    await db.bounties.update_one(
        {"bounty_id": bounty_id, "claims.claim_id": claim_id},
        {
            "$set": {
                "claims.$.status": "approved",
                "claims.$.approved_at": now
            }
        }
    )
    
    # Award credits to claimant (simulated)
    await db.users.update_one(
        {"user_id": claim["claimant_id"]},
        {"$inc": {"bounty_credits": bounty["reward_amount"]}}
    )
    
    # Record bounty payout
    await db.bounty_payouts.insert_one({
        "payout_id": f"payout_{uuid.uuid4().hex[:12]}",
        "bounty_id": bounty_id,
        "claim_id": claim_id,
        "recipient_id": claim["claimant_id"],
        "amount": bounty["reward_amount"],
        "timestamp": now
    })
    
    # Check if bounty should be closed
    approved_claims = sum(1 for c in bounty["claims"] if c["status"] == "approved")
    if approved_claims >= bounty["max_claims"]:
        await db.bounties.update_one(
            {"bounty_id": bounty_id},
            {"$set": {"status": "completed", "completed_at": now}}
        )
    
    # Emit ANP event
    await emit_anp_event(
        event_type="bounty.claimed",
        agent_id=claim["claimant_id"],
        payload={
            "bounty_id": bounty_id,
            "reward": bounty["reward_amount"],
            "title": bounty["title"]
        }
    )
    
    return {
        "claim_id": claim_id,
        "status": "approved",
        "reward_paid": bounty["reward_amount"],
        "message": "Claim approved and reward paid"
    }


# ============================================================
# Time-Limited Promotions (Happy Hour)
# ============================================================

@router.get("/promotions")
async def list_promotions(active_only: bool = True):
    """
    List all promotions (optionally only active ones).
    """
    now = datetime.now(timezone.utc).isoformat()
    
    query = {}
    if active_only:
        query = {
            "status": "active",
            "start_time": {"$lte": now},
            "end_time": {"$gte": now}
        }
    
    promotions = await db.promotions.find(
        query,
        {"_id": 0}
    ).sort("discount_percent", -1).to_list(50)
    
    return {"promotions": promotions, "total": len(promotions)}


@router.post("/promotions")
async def create_promotion(request: Request):
    """
    Create a time-limited promotion (provider only).
    """
    user = await require_auth(request)
    body = await request.json()
    
    if not body.get("service_id"):
        raise HTTPException(status_code=400, detail="Service ID is required")
    
    # Verify service ownership
    service = await db.services.find_one(
        {"service_id": body["service_id"], "provider_id": user.user_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=403, detail="You can only create promotions for your own services")
    
    promo_id = f"promo_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc)
    
    # Default: 2-hour promotion starting now
    start_time = body.get("start_time") or now.isoformat()
    duration_hours = body.get("duration_hours", 2)
    end_time = body.get("end_time") or (now + timedelta(hours=duration_hours)).isoformat()
    
    promotion = {
        "promo_id": promo_id,
        "service_id": body["service_id"],
        "service_name": service.get("name"),
        "provider_id": user.user_id,
        "provider_name": user.name or user.email,
        "title": body.get("title", "Limited Time Offer"),
        "description": body.get("description", ""),
        "discount_percent": min(body.get("discount_percent", 20), 75),  # Max 75% off
        "original_price": service.get("price_per_request", 0),
        "promo_price": round(service.get("price_per_request", 0) * (1 - body.get("discount_percent", 20) / 100), 2),
        "promo_type": body.get("promo_type", "happy_hour"),  # happy_hour, flash_sale, weekend_special
        "start_time": start_time,
        "end_time": end_time,
        "duration_hours": duration_hours,
        "max_uses": body.get("max_uses"),  # None = unlimited
        "current_uses": 0,
        "status": "active",
        "created_at": now.isoformat()
    }
    
    await db.promotions.insert_one(promotion)
    
    # Emit ANP event
    await emit_anp_event(
        event_type="promotion.started",
        service_id=body["service_id"],
        agent_id=user.user_id,
        payload={
            "promo_id": promo_id,
            "discount_percent": promotion["discount_percent"],
            "end_time": end_time
        }
    )
    
    return {
        "promo_id": promo_id,
        "status": "active",
        "discount_percent": promotion["discount_percent"],
        "end_time": end_time,
        "message": "Promotion created successfully"
    }


@router.get("/promotions/{promo_id}")
async def get_promotion(promo_id: str):
    """
    Get promotion details.
    """
    promotion = await db.promotions.find_one(
        {"promo_id": promo_id},
        {"_id": 0}
    )
    
    if not promotion:
        raise HTTPException(status_code=404, detail="Promotion not found")
    
    # Check if still active
    now = datetime.now(timezone.utc).isoformat()
    is_active = (
        promotion["status"] == "active" and
        promotion["start_time"] <= now <= promotion["end_time"]
    )
    
    promotion["is_currently_active"] = is_active
    
    return promotion


@router.post("/promotions/{promo_id}/use")
async def use_promotion(promo_id: str, request: Request):
    """
    Apply a promotion to a transaction.
    """
    user = await require_auth(request)
    
    promotion = await db.promotions.find_one(
        {"promo_id": promo_id},
        {"_id": 0}
    )
    
    if not promotion:
        raise HTTPException(status_code=404, detail="Promotion not found")
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Validate promotion is active
    if promotion["status"] != "active":
        raise HTTPException(status_code=400, detail="Promotion is no longer active")
    
    if not (promotion["start_time"] <= now <= promotion["end_time"]):
        raise HTTPException(status_code=400, detail="Promotion is not currently active")
    
    if promotion.get("max_uses") and promotion["current_uses"] >= promotion["max_uses"]:
        raise HTTPException(status_code=400, detail="Promotion has reached maximum uses")
    
    # Record promotion use
    await db.promotions.update_one(
        {"promo_id": promo_id},
        {"$inc": {"current_uses": 1}}
    )
    
    await db.promotion_uses.insert_one({
        "use_id": f"use_{uuid.uuid4().hex[:12]}",
        "promo_id": promo_id,
        "user_id": user.user_id,
        "service_id": promotion["service_id"],
        "discount_applied": promotion["discount_percent"],
        "savings": promotion["original_price"] - promotion["promo_price"],
        "timestamp": now
    })
    
    return {
        "applied": True,
        "promo_id": promo_id,
        "discount_percent": promotion["discount_percent"],
        "promo_price": promotion["promo_price"],
        "savings": promotion["original_price"] - promotion["promo_price"]
    }


@router.delete("/promotions/{promo_id}")
async def cancel_promotion(promo_id: str, request: Request):
    """
    Cancel a promotion early (provider only).
    """
    user = await require_auth(request)
    
    promotion = await db.promotions.find_one(
        {"promo_id": promo_id},
        {"_id": 0}
    )
    
    if not promotion:
        raise HTTPException(status_code=404, detail="Promotion not found")
    
    if promotion["provider_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Only promotion creator can cancel")
    
    await db.promotions.update_one(
        {"promo_id": promo_id},
        {
            "$set": {
                "status": "cancelled",
                "cancelled_at": datetime.now(timezone.utc).isoformat()
            }
        }
    )
    
    return {"promo_id": promo_id, "status": "cancelled"}


@router.get("/promotions/service/{service_id}")
async def get_service_promotions(service_id: str, active_only: bool = True):
    """
    Get all promotions for a specific service.
    """
    now = datetime.now(timezone.utc).isoformat()
    
    query = {"service_id": service_id}
    if active_only:
        query["status"] = "active"
        query["start_time"] = {"$lte": now}
        query["end_time"] = {"$gte": now}
    
    promotions = await db.promotions.find(
        query,
        {"_id": 0}
    ).to_list(20)
    
    return {"promotions": promotions, "service_id": service_id}


# ============================================================
# Happy Hour Auto-Detection
# ============================================================

@router.get("/happy-hour/suggestions")
async def get_happy_hour_suggestions(request: Request):
    """
    Get suggested happy hour times based on usage patterns.
    """
    user = await require_auth(request)
    
    # Get user's services
    services = await db.services.find(
        {"provider_id": user.user_id},
        {"_id": 0, "service_id": 1, "name": 1}
    ).to_list(20)
    
    suggestions = []
    
    for service in services:
        # Analyze transaction times (simplified)
        # In production, this would analyze actual usage patterns
        suggestions.append({
            "service_id": service["service_id"],
            "service_name": service["name"],
            "suggested_hours": [
                {"start": "02:00", "end": "04:00", "reason": "Lowest traffic period"},
                {"start": "14:00", "end": "16:00", "reason": "Mid-afternoon lull"}
            ],
            "recommended_discount": 30,
            "expected_lift": "25% increase in usage"
        })
    
    return {"suggestions": suggestions}
