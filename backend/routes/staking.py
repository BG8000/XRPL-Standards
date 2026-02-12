"""
Staking System Routes - Stake credits on services you trust

Features:
- Stake credits to vouch for service quality
- Earn staking rewards when service performs well
- Lose stake if service quality drops
- Staking leaderboard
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

router = APIRouter(prefix="/staking", tags=["Staking System"])


# ============================================================
# Staking Configuration
# ============================================================

STAKING_CONFIG = {
    "min_stake": 10,
    "max_stake_per_service": 1000,
    "reward_rate_daily": 0.001,  # 0.1% daily
    "penalty_rate": 0.1,  # 10% penalty for low quality
    "quality_threshold": 60,  # Minimum quality score
    "lock_period_hours": 24,  # Minimum stake duration
}


@router.get("/config")
async def get_staking_config():
    """Get staking configuration"""
    return {
        "config": STAKING_CONFIG,
        "status": "active"
    }


# ============================================================
# Stake Management
# ============================================================

@router.get("/my-stakes")
async def get_my_stakes(request: Request):
    """Get user's current stakes"""
    user = await require_auth(request)
    
    stakes = await db.stakes.find(
        {"staker_id": user.user_id, "status": "active"},
        {"_id": 0}
    ).to_list(100)
    
    total_staked = sum(s.get("amount", 0) for s in stakes)
    total_rewards = sum(s.get("rewards_earned", 0) for s in stakes)
    
    return {
        "stakes": stakes,
        "total_staked": total_staked,
        "total_rewards": total_rewards,
        "stake_count": len(stakes)
    }


@router.post("/stake")
async def stake_on_service(request: Request):
    """Stake credits on a service"""
    user = await require_auth(request)
    body = await request.json()
    
    service_id = body.get("service_id")
    amount = body.get("amount", 0)
    
    if not service_id:
        raise HTTPException(status_code=400, detail="Service ID is required")
    
    if amount < STAKING_CONFIG["min_stake"]:
        raise HTTPException(
            status_code=400, 
            detail=f"Minimum stake is {STAKING_CONFIG['min_stake']} credits"
        )
    
    # Check service exists
    service = await db.services.find_one(
        {"service_id": service_id, "status": "active"},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Check existing stake
    existing_stake = await db.stakes.find_one({
        "staker_id": user.user_id,
        "service_id": service_id,
        "status": "active"
    })
    
    if existing_stake:
        current_amount = existing_stake.get("amount", 0)
        if current_amount + amount > STAKING_CONFIG["max_stake_per_service"]:
            raise HTTPException(
                status_code=400,
                detail=f"Maximum stake per service is {STAKING_CONFIG['max_stake_per_service']} credits"
            )
    
    # Check user balance (simulated)
    user_doc = await db.users.find_one({"user_id": user.user_id}, {"_id": 0})
    user_balance = user_doc.get("staking_balance", 1000) if user_doc else 1000
    
    if amount > user_balance:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    
    now = datetime.now(timezone.utc)
    stake_id = f"stake_{uuid.uuid4().hex[:12]}"
    
    if existing_stake:
        # Add to existing stake
        await db.stakes.update_one(
            {"stake_id": existing_stake["stake_id"]},
            {
                "$inc": {"amount": amount},
                "$set": {"updated_at": now.isoformat()}
            }
        )
        stake_id = existing_stake["stake_id"]
    else:
        # Create new stake
        stake = {
            "stake_id": stake_id,
            "staker_id": user.user_id,
            "staker_name": user.name or user.email,
            "service_id": service_id,
            "service_name": service.get("name"),
            "amount": amount,
            "rewards_earned": 0,
            "penalties": 0,
            "status": "active",
            "staked_at": now.isoformat(),
            "lock_until": (now + timedelta(hours=STAKING_CONFIG["lock_period_hours"])).isoformat(),
            "last_reward_at": now.isoformat()
        }
        await db.stakes.insert_one(stake)
    
    # Deduct from balance
    await db.users.update_one(
        {"user_id": user.user_id},
        {"$inc": {"staking_balance": -amount}}
    )
    
    # Update service stake metrics
    await db.services.update_one(
        {"service_id": service_id},
        {
            "$inc": {"total_staked": amount, "staker_count": 0 if existing_stake else 1}
        }
    )
    
    # Emit ANP event
    await emit_anp_event(
        event_type="staking.stake.created",
        service_id=service_id,
        agent_id=user.user_id,
        payload={"amount": amount, "stake_id": stake_id}
    )
    
    return {
        "stake_id": stake_id,
        "service_id": service_id,
        "amount": amount,
        "status": "staked",
        "lock_until": (now + timedelta(hours=STAKING_CONFIG["lock_period_hours"])).isoformat()
    }


@router.post("/unstake/{stake_id}")
async def unstake(stake_id: str, request: Request):
    """Withdraw stake from a service"""
    user = await require_auth(request)
    
    stake = await db.stakes.find_one(
        {"stake_id": stake_id, "staker_id": user.user_id},
        {"_id": 0}
    )
    
    if not stake:
        raise HTTPException(status_code=404, detail="Stake not found")
    
    if stake["status"] != "active":
        raise HTTPException(status_code=400, detail="Stake is not active")
    
    # Check lock period
    now = datetime.now(timezone.utc)
    lock_until = datetime.fromisoformat(stake["lock_until"].replace("Z", "+00:00"))
    
    if now < lock_until:
        remaining = (lock_until - now).total_seconds() / 3600
        raise HTTPException(
            status_code=400,
            detail=f"Stake is locked for {remaining:.1f} more hours"
        )
    
    # Calculate final amount (stake + rewards - penalties)
    amount = stake["amount"]
    rewards = stake.get("rewards_earned", 0)
    penalties = stake.get("penalties", 0)
    final_amount = amount + rewards - penalties
    
    # Update stake status
    await db.stakes.update_one(
        {"stake_id": stake_id},
        {
            "$set": {
                "status": "withdrawn",
                "withdrawn_at": now.isoformat(),
                "final_amount": final_amount
            }
        }
    )
    
    # Return funds to user
    await db.users.update_one(
        {"user_id": user.user_id},
        {"$inc": {"staking_balance": final_amount}}
    )
    
    # Update service metrics
    await db.services.update_one(
        {"service_id": stake["service_id"]},
        {"$inc": {"total_staked": -amount, "staker_count": -1}}
    )
    
    return {
        "stake_id": stake_id,
        "original_amount": amount,
        "rewards_earned": rewards,
        "penalties": penalties,
        "final_amount": final_amount,
        "status": "withdrawn"
    }


# ============================================================
# Staking Rewards
# ============================================================

@router.post("/claim-rewards")
async def claim_staking_rewards(request: Request):
    """Claim accumulated staking rewards"""
    user = await require_auth(request)
    
    now = datetime.now(timezone.utc)
    total_claimed = 0
    
    stakes = await db.stakes.find(
        {"staker_id": user.user_id, "status": "active"},
        {"_id": 0}
    ).to_list(100)
    
    for stake in stakes:
        # Calculate rewards since last claim
        last_reward = datetime.fromisoformat(stake["last_reward_at"].replace("Z", "+00:00"))
        days_elapsed = (now - last_reward).total_seconds() / 86400
        
        if days_elapsed < 0.01:  # Less than ~15 minutes
            continue
        
        # Check service quality
        service = await db.services.find_one(
            {"service_id": stake["service_id"]},
            {"_id": 0}
        )
        
        quality_score = service.get("composite_score") or service.get("quality_score", 50) if service else 50
        
        if quality_score >= STAKING_CONFIG["quality_threshold"]:
            # Earn rewards
            reward = stake["amount"] * STAKING_CONFIG["reward_rate_daily"] * days_elapsed
            reward = round(reward, 4)
            
            await db.stakes.update_one(
                {"stake_id": stake["stake_id"]},
                {
                    "$inc": {"rewards_earned": reward},
                    "$set": {"last_reward_at": now.isoformat()}
                }
            )
            total_claimed += reward
        else:
            # Apply penalty
            penalty = stake["amount"] * STAKING_CONFIG["penalty_rate"] * (days_elapsed / 30)
            penalty = min(penalty, stake["amount"] * 0.5)  # Max 50% penalty
            
            await db.stakes.update_one(
                {"stake_id": stake["stake_id"]},
                {
                    "$inc": {"penalties": penalty},
                    "$set": {"last_reward_at": now.isoformat()}
                }
            )
    
    # Add rewards to user balance
    if total_claimed > 0:
        await db.users.update_one(
            {"user_id": user.user_id},
            {"$inc": {"staking_balance": total_claimed}}
        )
    
    return {
        "rewards_claimed": round(total_claimed, 4),
        "stakes_processed": len(stakes)
    }


# ============================================================
# Staking Leaderboards
# ============================================================

@router.get("/leaderboard/stakers")
async def get_top_stakers(limit: int = 20):
    """Get top stakers by total staked amount"""
    pipeline = [
        {"$match": {"status": "active"}},
        {"$group": {
            "_id": "$staker_id",
            "staker_name": {"$first": "$staker_name"},
            "total_staked": {"$sum": "$amount"},
            "total_rewards": {"$sum": "$rewards_earned"},
            "stake_count": {"$sum": 1}
        }},
        {"$sort": {"total_staked": -1}},
        {"$limit": limit}
    ]
    
    stakers = await db.stakes.aggregate(pipeline).to_list(limit)
    
    leaderboard = []
    for i, staker in enumerate(stakers):
        leaderboard.append({
            "rank": i + 1,
            "staker_id": staker["_id"],
            "staker_name": staker["staker_name"],
            "total_staked": staker["total_staked"],
            "total_rewards": round(staker["total_rewards"], 4),
            "stake_count": staker["stake_count"]
        })
    
    return {"leaderboard": leaderboard, "total": len(leaderboard)}


@router.get("/leaderboard/services")
async def get_most_staked_services(limit: int = 20):
    """Get services with most stakes"""
    services = await db.services.find(
        {"total_staked": {"$gt": 0}},
        {"_id": 0, "service_id": 1, "name": 1, "total_staked": 1, "staker_count": 1,
         "composite_score": 1, "quality_score": 1}
    ).sort("total_staked", -1).limit(limit).to_list(limit)
    
    leaderboard = []
    for i, service in enumerate(services):
        leaderboard.append({
            "rank": i + 1,
            "service_id": service["service_id"],
            "name": service.get("name"),
            "total_staked": service.get("total_staked", 0),
            "staker_count": service.get("staker_count", 0),
            "quality_score": service.get("composite_score") or service.get("quality_score", 0)
        })
    
    return {"leaderboard": leaderboard, "total": len(leaderboard)}


@router.get("/service/{service_id}")
async def get_service_staking_info(service_id: str):
    """Get staking info for a specific service"""
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Get top stakers for this service
    stakes = await db.stakes.find(
        {"service_id": service_id, "status": "active"},
        {"_id": 0}
    ).sort("amount", -1).limit(10).to_list(10)
    
    return {
        "service_id": service_id,
        "service_name": service.get("name"),
        "total_staked": service.get("total_staked", 0),
        "staker_count": service.get("staker_count", 0),
        "quality_score": service.get("composite_score") or service.get("quality_score", 0),
        "top_stakers": [
            {
                "staker_name": s.get("staker_name"),
                "amount": s.get("amount"),
                "staked_at": s.get("staked_at")
            }
            for s in stakes
        ]
    }
