"""
LLM Gateway Service - Smart Multi-Model Router

The Cardano-native LLM gateway: agents pay via Masumi/ADA and get
access to multiple top-tier models with intelligent routing.

Available Models (via Emergent LLM Key):
  - openai/gpt-5.2       (Premium)
  - openai/gpt-4o        (Standard)
  - openai/gpt-4o-mini   (Economy)
  - anthropic/claude-sonnet-4-5  (Standard)
  - anthropic/claude-haiku-4-5   (Economy)

Tiers:
  - economy:  Fastest, cheapest — gpt-4o-mini or claude-haiku
  - standard: Balanced — gpt-4o or claude-sonnet
  - premium:  Best quality — gpt-5.2
  - auto:     AI picks the best model for the task
"""

import os
import uuid
import logging
import time
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel, Field

from emergentintegrations.llm.chat import LlmChat, UserMessage
from database import db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/original-services", tags=["LLM Gateway"])

EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY")

# ============== Model Registry ==============

MODELS = {
    "gpt-5.2": {
        "provider": "openai", "model": "gpt-5.2",
        "tier": "premium", "cost_per_1k_tokens": 0.015,
        "strengths": ["reasoning", "code", "analysis", "creative"],
        "speed": "medium", "quality": 10,
    },
    "gpt-4o": {
        "provider": "openai", "model": "gpt-4o",
        "tier": "standard", "cost_per_1k_tokens": 0.005,
        "strengths": ["general", "code", "conversation", "analysis"],
        "speed": "fast", "quality": 8,
    },
    "gpt-4o-mini": {
        "provider": "openai", "model": "gpt-4o-mini",
        "tier": "economy", "cost_per_1k_tokens": 0.00015,
        "strengths": ["general", "conversation", "quick_tasks"],
        "speed": "fastest", "quality": 6,
    },
    "claude-sonnet-4-5": {
        "provider": "anthropic", "model": "claude-sonnet-4-5",
        "tier": "standard", "cost_per_1k_tokens": 0.006,
        "strengths": ["creative", "reasoning", "writing", "analysis"],
        "speed": "fast", "quality": 9,
    },
    "claude-haiku-4-5": {
        "provider": "anthropic", "model": "claude-haiku-4-5",
        "tier": "economy", "cost_per_1k_tokens": 0.0005,
        "strengths": ["general", "conversation", "quick_tasks", "summarization"],
        "speed": "fastest", "quality": 7,
    },
}

TIER_PRICING = {
    "economy": 0.03,
    "standard": 0.08,
    "premium": 0.15,
    "auto": 0.10,
}

TASK_MODEL_MAP = {
    "code": ["gpt-5.2", "gpt-4o", "claude-sonnet-4-5"],
    "creative": ["claude-sonnet-4-5", "gpt-5.2", "gpt-4o"],
    "analysis": ["gpt-5.2", "claude-sonnet-4-5", "gpt-4o"],
    "reasoning": ["gpt-5.2", "claude-sonnet-4-5", "gpt-4o"],
    "writing": ["claude-sonnet-4-5", "gpt-5.2", "gpt-4o"],
    "conversation": ["gpt-4o", "claude-haiku-4-5", "gpt-4o-mini"],
    "translation": ["gpt-4o", "claude-sonnet-4-5", "gpt-4o-mini"],
    "summarization": ["claude-haiku-4-5", "gpt-4o-mini", "gpt-4o"],
    "quick_task": ["gpt-4o-mini", "claude-haiku-4-5", "gpt-4o"],
    "general": ["gpt-4o", "claude-sonnet-4-5", "gpt-4o-mini"],
}


# ============== Request / Response Models ==============

class LLMGatewayRequest(BaseModel):
    prompt: str = Field(..., description="The prompt to send to the LLM")
    system_message: Optional[str] = Field(default=None, description="Custom system prompt (optional)")
    tier: str = Field(default="auto", description="Tier: economy, standard, premium, auto")
    model: Optional[str] = Field(default=None, description="Specific model override (e.g., gpt-5.2, claude-sonnet-4-5)")
    task_type: str = Field(default="general", description="Task: general, code, creative, analysis, reasoning, writing, conversation, translation, summarization, quick_task")
    max_tokens: Optional[int] = Field(default=2000, description="Max tokens in response")
    temperature: Optional[float] = Field(default=None, description="Temperature (0.0-2.0)")
    messages: Optional[List[Dict[str, str]]] = Field(default=None, description="OpenAI-compatible messages array (overrides prompt if provided)")
    session_id: Optional[str] = Field(default=None, description="Session ID for conversation continuity")


class LLMGatewayResponse(BaseModel):
    request_id: str
    model: str
    provider: str
    tier: str
    response: str
    routing_reason: str
    tokens_estimated: int
    cost_usd: str
    price_charged: str
    latency_ms: int
    fallback_used: bool = False
    available_models: List[str]
    generated_at: str


# ============== Routing Logic ==============

def select_model(tier: str, task_type: str, model_override: Optional[str] = None) -> list:
    """Return ordered list of models to try (first = primary, rest = fallbacks)."""

    if model_override and model_override in MODELS:
        others = [m for m in MODELS if m != model_override]
        return [model_override] + others[:2]

    if tier == "economy":
        candidates = [m for m, c in MODELS.items() if c["tier"] == "economy"]
        fallbacks = [m for m, c in MODELS.items() if c["tier"] == "standard"]
    elif tier == "standard":
        candidates = [m for m, c in MODELS.items() if c["tier"] == "standard"]
        fallbacks = [m for m, c in MODELS.items() if c["tier"] == "economy"]
    elif tier == "premium":
        candidates = [m for m, c in MODELS.items() if c["tier"] == "premium"]
        fallbacks = [m for m, c in MODELS.items() if c["tier"] == "standard"]
    else:
        # Auto: pick best model for task
        task_prefs = TASK_MODEL_MAP.get(task_type, TASK_MODEL_MAP["general"])
        return task_prefs

    # Sort candidates by task fit
    task_prefs = TASK_MODEL_MAP.get(task_type, TASK_MODEL_MAP["general"])
    candidates.sort(key=lambda m: task_prefs.index(m) if m in task_prefs else 99)
    return candidates + fallbacks[:2]


def get_routing_reason(model_name: str, tier: str, task_type: str, is_fallback: bool) -> str:
    info = MODELS[model_name]
    if is_fallback:
        return f"Fallback to {model_name} ({info['provider']}) after primary model failed"
    if tier == "auto":
        return f"Auto-selected {model_name} ({info['provider']}) — best for {task_type} tasks (quality: {info['quality']}/10, speed: {info['speed']})"
    return f"Selected {model_name} ({info['provider']}) — {tier} tier, {info['speed']} speed, quality {info['quality']}/10"


# ============== Payment Verification ==============

async def verify_service_payment(tx_hash: Optional[str], service_name: str) -> bool:
    if not tx_hash:
        return False
    if tx_hash == "sandbox_test":
        return True
    if tx_hash.startswith("masumi_"):
        payment = await db.masumi_payments.find_one(
            {"payment_id": tx_hash, "status": {"$in": ["completed", "confirmed"]}},
            {"_id": 0}
        )
        return payment is not None
    return len(tx_hash) > 20


# ============== Main Endpoint ==============

@router.post("/llm-gateway", response_model=LLMGatewayResponse)
async def llm_gateway_service(
    request: LLMGatewayRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    LLM Gateway - The Cardano-native multi-model AI gateway.

    Smart routing across 5 top-tier models (OpenAI + Anthropic) with
    automatic fallback, tiered pricing, and OpenAI-compatible format.

    Tiers:
      - economy ($0.03): gpt-4o-mini, claude-haiku-4-5
      - standard ($0.08): gpt-4o, claude-sonnet-4-5
      - premium ($0.15): gpt-5.2
      - auto ($0.10): AI picks the best model for your task

    Headers:
        X-Payment-Proof: Masumi payment_id or sandbox_test
    """
    if not await verify_service_payment(x_payment_proof, "llm_gateway"):
        tier_price = TIER_PRICING.get(request.tier, 0.10)
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "LLM Gateway",
                "tier": request.tier,
                "price": f"{tier_price} USDC",
                "available_tiers": {k: f"${v}" for k, v in TIER_PRICING.items()},
                "instructions": [
                    "1. Create payment via POST /api/masumi/create-payment",
                    "2. Include tx hash in X-Payment-Proof header",
                    "3. For sandbox testing, use: X-Payment-Proof: sandbox_test"
                ]
            }
        )

    if not EMERGENT_LLM_KEY:
        raise HTTPException(status_code=503, detail="LLM service not configured")

    request_id = f"llm_{uuid.uuid4().hex[:12]}"
    session_id = request.session_id or request_id
    start_time = time.time()

    # Build the prompt
    if request.messages:
        system_msg = "You are a helpful AI assistant."
        prompt_text = ""
        for msg in request.messages:
            if msg.get("role") == "system":
                system_msg = msg["content"]
            elif msg.get("role") == "user":
                prompt_text = msg["content"]
        if not prompt_text:
            prompt_text = request.prompt
    else:
        system_msg = request.system_message or "You are a helpful AI assistant."
        prompt_text = request.prompt

    # Select models to try
    model_chain = select_model(request.tier, request.task_type, request.model)
    fallback_used = False
    response_text = None
    used_model = None

    for i, model_name in enumerate(model_chain):
        info = MODELS[model_name]
        try:
            chat = LlmChat(
                api_key=EMERGENT_LLM_KEY,
                session_id=session_id,
                system_message=system_msg,
            ).with_model(info["provider"], info["model"])

            if request.temperature is not None:
                chat = chat.with_params(temperature=request.temperature)

            resp = await chat.send_message(UserMessage(prompt_text))
            response_text = resp if isinstance(resp, str) else str(resp)
            used_model = model_name
            fallback_used = i > 0
            break
        except Exception as e:
            logger.warning(f"LLM Gateway: {model_name} failed: {e}")
            continue

    if response_text is None:
        raise HTTPException(status_code=502, detail="All models failed. Please try again.")

    latency_ms = int((time.time() - start_time) * 1000)
    tokens_est = len(response_text.split()) * 2
    model_info = MODELS[used_model]
    tier_used = model_info["tier"] if request.tier != "auto" else "auto"
    price = TIER_PRICING.get(tier_used, 0.10)

    # Log the usage
    try:
        await db.llm_gateway_usage.insert_one({
            "request_id": request_id,
            "model": used_model,
            "provider": model_info["provider"],
            "tier": tier_used,
            "task_type": request.task_type,
            "tokens_estimated": tokens_est,
            "latency_ms": latency_ms,
            "fallback_used": fallback_used,
            "price_charged": price,
            "payment_proof": x_payment_proof,
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
    except Exception:
        pass

    return LLMGatewayResponse(
        request_id=request_id,
        model=used_model,
        provider=model_info["provider"],
        tier=tier_used,
        response=response_text,
        routing_reason=get_routing_reason(used_model, tier_used, request.task_type, fallback_used),
        tokens_estimated=tokens_est,
        cost_usd=f"${model_info['cost_per_1k_tokens'] * tokens_est / 1000:.4f}",
        price_charged=f"${price:.2f}",
        latency_ms=latency_ms,
        fallback_used=fallback_used,
        available_models=list(MODELS.keys()),
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


@router.get("/llm-gateway/models")
async def list_gateway_models():
    """List all available models, tiers, and pricing."""
    models_out = []
    for name, info in MODELS.items():
        models_out.append({
            "model": name,
            "provider": info["provider"],
            "tier": info["tier"],
            "quality_score": info["quality"],
            "speed": info["speed"],
            "strengths": info["strengths"],
            "cost_per_1k_tokens": f"${info['cost_per_1k_tokens']}",
        })
    return {
        "models": models_out,
        "tiers": {k: f"${v} per request" for k, v in TIER_PRICING.items()},
        "task_types": list(TASK_MODEL_MAP.keys()),
        "total_models": len(MODELS),
        "providers": ["openai", "anthropic"],
    }


@router.get("/llm-gateway/stats")
async def gateway_stats():
    """Get LLM Gateway usage statistics."""
    total = await db.llm_gateway_usage.count_documents({})
    if total == 0:
        return {"total_requests": 0, "message": "No usage yet"}

    pipeline = [
        {"$group": {
            "_id": "$model",
            "count": {"$sum": 1},
            "avg_latency": {"$avg": "$latency_ms"},
            "total_tokens": {"$sum": "$tokens_estimated"},
        }},
        {"$sort": {"count": -1}},
    ]
    by_model = await db.llm_gateway_usage.aggregate(pipeline).to_list(20)

    tier_pipeline = [
        {"$group": {"_id": "$tier", "count": {"$sum": 1}, "revenue": {"$sum": "$price_charged"}}},
    ]
    by_tier = await db.llm_gateway_usage.aggregate(tier_pipeline).to_list(10)

    fallbacks = await db.llm_gateway_usage.count_documents({"fallback_used": True})

    return {
        "total_requests": total,
        "by_model": [{
            "model": m["_id"],
            "requests": m["count"],
            "avg_latency_ms": round(m["avg_latency"], 0),
            "total_tokens": m["total_tokens"],
        } for m in by_model],
        "by_tier": {t["_id"]: {"requests": t["count"], "revenue": f"${t['revenue']:.2f}"} for t in by_tier},
        "fallback_rate": f"{(fallbacks / total * 100):.1f}%" if total else "0%",
    }
