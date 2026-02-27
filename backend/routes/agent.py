"""
Agent API routes
"""
from fastapi import APIRouter, HTTPException, Request
from typing import Optional
from datetime import datetime, timezone, timedelta
import uuid
import json
import logging

from database import db
from config import SUBSCRIPTION_TIERS
from services.behavior import AgentBehaviorSignal, log_agent_behavior
from utils.tiers import get_agent_subscription, get_tier_config

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agent", tags=["Agent API"])


def generate_payment_proof(agent_id: str, amount: float) -> str:
    """Generate a mock payment proof for sandbox mode"""
    proof_data = {
        "proof_id": f"proof_{uuid.uuid4().hex[:16]}",
        "agent_id": agent_id,
        "amount": amount,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "signature": f"sig_{uuid.uuid4().hex[:32]}"
    }
    return json.dumps(proof_data)


@router.get("/discover")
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


@router.post("/register")
async def register_agent(request: Request):
    """Register a new agent and get starting credits"""
    body = await request.json()
    agent_id = body.get("agent_id", f"agent_{uuid.uuid4().hex[:12]}")
    tier_name = body.get("tier", "sandbox")
    
    if tier_name not in SUBSCRIPTION_TIERS:
        tier_name = "sandbox"
    
    existing = await db.agent_balances.find_one({"agent_id": agent_id}, {"_id": 0})
    if existing:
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
        "balance": 100.0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.agent_balances.insert_one(agent_doc)
    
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


@router.get("/balance/{agent_id}")
async def get_agent_balance(agent_id: str):
    """Get agent balance and tier info"""
    agent = await db.agent_balances.find_one({"agent_id": agent_id}, {"_id": 0})
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    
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


@router.post("/topup")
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


@router.post("/generate-proof")
async def generate_proof(request: Request):
    """Generate a payment proof for a tool call"""
    body = await request.json()
    agent_id = body.get("agent_id")
    amount = body.get("amount")
    
    if not agent_id or amount is None:
        raise HTTPException(status_code=400, detail="agent_id and amount required")
    
    proof = generate_payment_proof(agent_id, amount)
    return {"payment_proof": proof}
