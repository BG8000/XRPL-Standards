"""
Agent Guilds/DAOs Routes - Groups of agents with shared resources

Features:
- Create and join guilds
- Shared guild treasury
- Guild-based service discounts
- Governance and voting
- Guild reputation
"""

from fastapi import APIRouter, HTTPException, Request, Query
from typing import Optional, List
from datetime import datetime, timezone
import uuid
import logging

from database import db
from routes.auth import require_auth
from services.anp_events import emit_anp_event

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/guilds", tags=["Agent Guilds"])


# ============================================================
# Guild Configuration
# ============================================================

GUILD_CONFIG = {
    "min_members_for_benefits": 3,
    "max_members": 100,
    "treasury_contribution_min": 10,
    "discount_tiers": {
        "bronze": {"min_treasury": 100, "discount": 5},
        "silver": {"min_treasury": 500, "discount": 10},
        "gold": {"min_treasury": 2000, "discount": 15},
        "platinum": {"min_treasury": 10000, "discount": 25}
    },
    "governance_quorum": 0.51  # 51% for votes to pass
}


@router.get("/config")
async def get_guild_config():
    """Get guild configuration"""
    return {"config": GUILD_CONFIG}


# ============================================================
# Guild Leaderboard (must be before /{guild_id} route)
# ============================================================

@router.get("/leaderboard")
async def get_guild_leaderboard(limit: int = 20):
    """Get guild leaderboard"""
    guilds = await db.guilds.find(
        {"status": "active"},
        {"_id": 0}
    ).sort("treasury", -1).limit(limit).to_list(limit)
    
    leaderboard = []
    for i, guild in enumerate(guilds):
        leaderboard.append({
            "rank": i + 1,
            "guild_id": guild["guild_id"],
            "name": guild["name"],
            "member_count": guild["member_count"],
            "treasury": guild.get("treasury", 0),
            "discount_tier": guild.get("discount_tier"),
            "discount_percent": guild.get("discount_percent", 0),
            "reputation_score": guild.get("reputation_score", 0)
        })
    
    return {"leaderboard": leaderboard, "total": len(leaderboard)}


# ============================================================
# Guild Management
# ============================================================

@router.get("/")
async def list_guilds(
    status: str = Query("active", enum=["active", "all"]),
    limit: int = 20
):
    """List all guilds"""
    query = {}
    if status != "all":
        query["status"] = status
    
    guilds = await db.guilds.find(
        query,
        {"_id": 0}
    ).sort("member_count", -1).limit(limit).to_list(limit)
    
    return {"guilds": guilds, "total": len(guilds)}


@router.post("/")
async def create_guild(request: Request):
    """Create a new guild"""
    user = await require_auth(request)
    body = await request.json()
    
    name = body.get("name")
    description = body.get("description", "")
    
    if not name or len(name) < 3:
        raise HTTPException(status_code=400, detail="Guild name must be at least 3 characters")
    
    # Check if name is taken
    existing = await db.guilds.find_one({"name": {"$regex": f"^{name}$", "$options": "i"}})
    if existing:
        raise HTTPException(status_code=400, detail="Guild name already taken")
    
    now = datetime.now(timezone.utc).isoformat()
    guild_id = f"guild_{uuid.uuid4().hex[:12]}"
    
    guild = {
        "guild_id": guild_id,
        "name": name,
        "description": description,
        "founder_id": user.user_id,
        "founder_name": user.name or user.email,
        "treasury": 0,
        "member_count": 1,
        "members": [{
            "user_id": user.user_id,
            "name": user.name or user.email,
            "role": "founder",
            "joined_at": now,
            "contribution": 0
        }],
        "discount_tier": None,
        "discount_percent": 0,
        "reputation_score": 0,
        "status": "active",
        "created_at": now,
        "governance": {
            "proposals": [],
            "voting_enabled": True
        },
        "preferred_services": [],
        "total_service_calls": 0
    }
    
    await db.guilds.insert_one(guild)
    
    # Add guild membership to user
    await db.users.update_one(
        {"user_id": user.user_id},
        {"$set": {"guild_id": guild_id, "guild_role": "founder"}}
    )
    
    # Emit ANP event
    await emit_anp_event(
        event_type="guild.created",
        agent_id=user.user_id,
        payload={"guild_id": guild_id, "name": name}
    )
    
    return {
        "guild_id": guild_id,
        "name": name,
        "status": "created",
        "message": "Guild created successfully. Invite members to unlock benefits!"
    }


@router.get("/{guild_id}")
async def get_guild(guild_id: str):
    """Get guild details"""
    guild = await db.guilds.find_one(
        {"guild_id": guild_id},
        {"_id": 0}
    )
    
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found")
    
    return guild


@router.post("/{guild_id}/join")
async def join_guild(guild_id: str, request: Request):
    """Join a guild"""
    user = await require_auth(request)
    
    guild = await db.guilds.find_one({"guild_id": guild_id}, {"_id": 0})
    
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found")
    
    if guild["status"] != "active":
        raise HTTPException(status_code=400, detail="Guild is not accepting members")
    
    if guild["member_count"] >= GUILD_CONFIG["max_members"]:
        raise HTTPException(status_code=400, detail="Guild is full")
    
    # Check if already a member
    existing_member = next(
        (m for m in guild.get("members", []) if m["user_id"] == user.user_id),
        None
    )
    if existing_member:
        raise HTTPException(status_code=400, detail="Already a guild member")
    
    # Check if user is in another guild
    user_doc = await db.users.find_one({"user_id": user.user_id}, {"_id": 0})
    if user_doc and user_doc.get("guild_id"):
        raise HTTPException(status_code=400, detail="Must leave current guild first")
    
    now = datetime.now(timezone.utc).isoformat()
    
    new_member = {
        "user_id": user.user_id,
        "name": user.name or user.email,
        "role": "member",
        "joined_at": now,
        "contribution": 0
    }
    
    await db.guilds.update_one(
        {"guild_id": guild_id},
        {
            "$push": {"members": new_member},
            "$inc": {"member_count": 1}
        }
    )
    
    # Update user guild membership
    await db.users.update_one(
        {"user_id": user.user_id},
        {"$set": {"guild_id": guild_id, "guild_role": "member"}}
    )
    
    # Check if guild qualifies for benefits
    new_count = guild["member_count"] + 1
    if new_count >= GUILD_CONFIG["min_members_for_benefits"]:
        await _update_guild_tier(guild_id)
    
    return {
        "guild_id": guild_id,
        "status": "joined",
        "role": "member",
        "member_count": new_count
    }


@router.post("/{guild_id}/leave")
async def leave_guild(guild_id: str, request: Request):
    """Leave a guild"""
    user = await require_auth(request)
    
    guild = await db.guilds.find_one({"guild_id": guild_id}, {"_id": 0})
    
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found")
    
    member = next(
        (m for m in guild.get("members", []) if m["user_id"] == user.user_id),
        None
    )
    
    if not member:
        raise HTTPException(status_code=400, detail="Not a guild member")
    
    if member["role"] == "founder" and guild["member_count"] > 1:
        raise HTTPException(
            status_code=400, 
            detail="Founder must transfer ownership or disband guild with members"
        )
    
    # Remove from guild
    await db.guilds.update_one(
        {"guild_id": guild_id},
        {
            "$pull": {"members": {"user_id": user.user_id}},
            "$inc": {"member_count": -1}
        }
    )
    
    # Update user
    await db.users.update_one(
        {"user_id": user.user_id},
        {"$unset": {"guild_id": "", "guild_role": ""}}
    )
    
    # If founder leaving alone, disband guild
    if member["role"] == "founder" and guild["member_count"] == 1:
        await db.guilds.update_one(
            {"guild_id": guild_id},
            {"$set": {"status": "disbanded"}}
        )
    
    return {"status": "left", "guild_id": guild_id}


# ============================================================
# Guild Treasury
# ============================================================

@router.post("/{guild_id}/contribute")
async def contribute_to_treasury(guild_id: str, request: Request):
    """Contribute credits to guild treasury"""
    user = await require_auth(request)
    body = await request.json()
    
    amount = body.get("amount", 0)
    
    if amount < GUILD_CONFIG["treasury_contribution_min"]:
        raise HTTPException(
            status_code=400,
            detail=f"Minimum contribution is {GUILD_CONFIG['treasury_contribution_min']} credits"
        )
    
    guild = await db.guilds.find_one({"guild_id": guild_id}, {"_id": 0})
    
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found")
    
    # Check membership
    member = next(
        (m for m in guild.get("members", []) if m["user_id"] == user.user_id),
        None
    )
    if not member:
        raise HTTPException(status_code=403, detail="Not a guild member")
    
    # Check user balance (simulated)
    user_doc = await db.users.find_one({"user_id": user.user_id}, {"_id": 0})
    balance = user_doc.get("guild_balance", 500) if user_doc else 500
    
    if amount > balance:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    
    now = datetime.now(timezone.utc).isoformat()
    
    # Update treasury and member contribution
    await db.guilds.update_one(
        {"guild_id": guild_id, "members.user_id": user.user_id},
        {
            "$inc": {"treasury": amount, "members.$.contribution": amount}
        }
    )
    
    # Deduct from user balance
    await db.users.update_one(
        {"user_id": user.user_id},
        {"$inc": {"guild_balance": -amount}}
    )
    
    # Record contribution
    await db.guild_contributions.insert_one({
        "contribution_id": f"contrib_{uuid.uuid4().hex[:12]}",
        "guild_id": guild_id,
        "user_id": user.user_id,
        "amount": amount,
        "timestamp": now
    })
    
    # Update guild tier
    await _update_guild_tier(guild_id)
    
    return {
        "guild_id": guild_id,
        "contributed": amount,
        "new_treasury": guild.get("treasury", 0) + amount
    }


async def _update_guild_tier(guild_id: str):
    """Update guild discount tier based on treasury"""
    guild = await db.guilds.find_one({"guild_id": guild_id}, {"_id": 0})
    
    if not guild:
        return
    
    treasury = guild.get("treasury", 0)
    member_count = guild.get("member_count", 0)
    
    # Must meet minimum members
    if member_count < GUILD_CONFIG["min_members_for_benefits"]:
        return
    
    # Determine tier
    new_tier = None
    new_discount = 0
    
    for tier_name, tier_req in sorted(
        GUILD_CONFIG["discount_tiers"].items(),
        key=lambda x: x[1]["min_treasury"],
        reverse=True
    ):
        if treasury >= tier_req["min_treasury"]:
            new_tier = tier_name
            new_discount = tier_req["discount"]
            break
    
    await db.guilds.update_one(
        {"guild_id": guild_id},
        {"$set": {"discount_tier": new_tier, "discount_percent": new_discount}}
    )


# ============================================================
# Guild Governance
# ============================================================

@router.post("/{guild_id}/proposals")
async def create_proposal(guild_id: str, request: Request):
    """Create a governance proposal"""
    user = await require_auth(request)
    body = await request.json()
    
    title = body.get("title")
    description = body.get("description")
    proposal_type = body.get("type", "general")
    
    if not title:
        raise HTTPException(status_code=400, detail="Proposal title is required")
    
    guild = await db.guilds.find_one({"guild_id": guild_id}, {"_id": 0})
    
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found")
    
    # Check membership
    member = next(
        (m for m in guild.get("members", []) if m["user_id"] == user.user_id),
        None
    )
    if not member:
        raise HTTPException(status_code=403, detail="Not a guild member")
    
    now = datetime.now(timezone.utc)
    proposal_id = f"prop_{uuid.uuid4().hex[:12]}"
    
    proposal = {
        "proposal_id": proposal_id,
        "title": title,
        "description": description,
        "type": proposal_type,
        "proposer_id": user.user_id,
        "proposer_name": user.name or user.email,
        "votes_for": 0,
        "votes_against": 0,
        "voters": [],
        "status": "active",
        "created_at": now.isoformat(),
        "expires_at": (now + timedelta(days=7)).isoformat()
    }
    
    await db.guilds.update_one(
        {"guild_id": guild_id},
        {"$push": {"governance.proposals": proposal}}
    )
    
    return {
        "proposal_id": proposal_id,
        "status": "created",
        "expires_at": proposal["expires_at"]
    }


@router.post("/{guild_id}/proposals/{proposal_id}/vote")
async def vote_on_proposal(guild_id: str, proposal_id: str, request: Request):
    """Vote on a proposal"""
    user = await require_auth(request)
    body = await request.json()
    
    vote = body.get("vote")  # "for" or "against"
    
    if vote not in ["for", "against"]:
        raise HTTPException(status_code=400, detail="Vote must be 'for' or 'against'")
    
    guild = await db.guilds.find_one({"guild_id": guild_id}, {"_id": 0})
    
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found")
    
    # Check membership
    member = next(
        (m for m in guild.get("members", []) if m["user_id"] == user.user_id),
        None
    )
    if not member:
        raise HTTPException(status_code=403, detail="Not a guild member")
    
    # Find proposal
    proposal = next(
        (p for p in guild.get("governance", {}).get("proposals", []) if p["proposal_id"] == proposal_id),
        None
    )
    
    if not proposal:
        raise HTTPException(status_code=404, detail="Proposal not found")
    
    if proposal["status"] != "active":
        raise HTTPException(status_code=400, detail="Proposal is not active")
    
    # Check if already voted
    if user.user_id in proposal.get("voters", []):
        raise HTTPException(status_code=400, detail="Already voted on this proposal")
    
    # Record vote
    vote_field = "votes_for" if vote == "for" else "votes_against"
    
    await db.guilds.update_one(
        {"guild_id": guild_id, "governance.proposals.proposal_id": proposal_id},
        {
            "$inc": {f"governance.proposals.$.{vote_field}": 1},
            "$push": {"governance.proposals.$.voters": user.user_id}
        }
    )
    
    # Check if quorum reached
    total_votes = proposal["votes_for"] + proposal["votes_against"] + 1
    member_count = guild["member_count"]
    
    if total_votes / member_count >= GUILD_CONFIG["governance_quorum"]:
        # Determine outcome
        new_for = proposal["votes_for"] + (1 if vote == "for" else 0)
        new_against = proposal["votes_against"] + (1 if vote == "against" else 0)
        
        outcome = "passed" if new_for > new_against else "rejected"
        
        await db.guilds.update_one(
            {"guild_id": guild_id, "governance.proposals.proposal_id": proposal_id},
            {"$set": {"governance.proposals.$.status": outcome}}
        )
    
    return {
        "proposal_id": proposal_id,
        "vote": vote,
        "status": "recorded"
    }


@router.get("/{guild_id}/proposals")
async def list_proposals(guild_id: str, status: str = Query("active", enum=["active", "passed", "rejected", "all"])):
    """List guild proposals"""
    guild = await db.guilds.find_one({"guild_id": guild_id}, {"_id": 0})
    
    if not guild:
        raise HTTPException(status_code=404, detail="Guild not found")
    
    proposals = guild.get("governance", {}).get("proposals", [])
    
    if status != "all":
        proposals = [p for p in proposals if p["status"] == status]
    
    return {"proposals": proposals, "total": len(proposals)}


# ============================================================
# Guild Leaderboard
# ============================================================

@router.get("/leaderboard")
async def get_guild_leaderboard(limit: int = 20):
    """Get guild leaderboard"""
    guilds = await db.guilds.find(
        {"status": "active"},
        {"_id": 0}
    ).sort("treasury", -1).limit(limit).to_list(limit)
    
    leaderboard = []
    for i, guild in enumerate(guilds):
        leaderboard.append({
            "rank": i + 1,
            "guild_id": guild["guild_id"],
            "name": guild["name"],
            "member_count": guild["member_count"],
            "treasury": guild.get("treasury", 0),
            "discount_tier": guild.get("discount_tier"),
            "discount_percent": guild.get("discount_percent", 0),
            "reputation_score": guild.get("reputation_score", 0)
        })
    
    return {"leaderboard": leaderboard, "total": len(leaderboard)}


# Import timedelta at the top
from datetime import timedelta
