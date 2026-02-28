"""
High-Value AI Agent Services:
1. Orchestrator Agent - Chains multiple existing services into workflows
2. Trust/Reputation Agent - Builds on-chain trust scores from Masumi transaction data

These are premium services that leverage the full NEXUS platform.
"""

from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import uuid
import os
import json
import logging

from database import db
from emergentintegrations.llm.chat import LlmChat, UserMessage
from routes.payment_verification import verify_payment, complete_masumi_payment

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/original-services", tags=["High-Value Agent Services"])

EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY")

# ==================== Available services for orchestrator ====================
AVAILABLE_SERVICES = {
    "research": {"name": "AI Research Assistant", "endpoint": "/api/original-services/research", "price": 0.50, "input_keys": ["topic", "depth", "format"]},
    "code-review": {"name": "Code Review API", "endpoint": "/api/original-services/code-review", "price": 0.25, "input_keys": ["code", "language", "checks"]},
    "document-extract": {"name": "Document Extractor", "endpoint": "/api/original-services/document-extract", "price": 0.30, "input_keys": ["text", "extract_fields"]},
    "content-generator": {"name": "AI Content Generator", "endpoint": "/api/original-services/content-generator", "price": 0.40, "input_keys": ["content_type", "topic", "tone", "length"]},
    "text-to-sql": {"name": "Text-to-SQL Converter", "endpoint": "/api/original-services/text-to-sql", "price": 0.20, "input_keys": ["question", "table_schema", "database_type"]},
    "sentiment-analysis": {"name": "Sentiment Analysis API", "endpoint": "/api/original-services/sentiment-analysis", "price": 0.10, "input_keys": ["text", "analysis_type"]},
    "summarize": {"name": "AI Data Summarizer", "endpoint": "/api/original-services/summarize", "price": 0.15, "input_keys": ["content", "summary_type", "max_length"]},
    "translate": {"name": "AI Translation Service", "endpoint": "/api/original-services/translate", "price": 0.12, "input_keys": ["text", "target_language", "formality"]},
    "data-validation": {"name": "Data Validation API", "endpoint": "/api/original-services/data-validation", "price": 0.18, "input_keys": ["data", "validation_type"]},
    "email-compose": {"name": "Email/Message Composer", "endpoint": "/api/original-services/email-compose", "price": 0.10, "input_keys": ["purpose", "tone", "key_points"]},
    "log-analyzer": {"name": "Log Analyzer", "endpoint": "/api/original-services/log-analyzer", "price": 0.25, "input_keys": ["logs", "log_format"]},
    "grammar-fix": {"name": "Grammar Fixer", "endpoint": "/api/original-services/grammar-fix", "price": 0.02, "input_keys": ["text", "style"]},
}


async def verify_service_payment(tx_hash: Optional[str], service_name: str) -> bool:
    return await verify_payment(tx_hash, service_name)


# ==================== Orchestrator Agent ====================

class OrchestratorRequest(BaseModel):
    goal: str = Field(..., description="High-level goal to accomplish (e.g., 'Research AI safety, summarize findings, translate to Spanish')")
    steps: Optional[List[Dict[str, Any]]] = Field(default=None, description="Optional: explicit steps to execute. Each step: {service: 'slug', params: {...}}. If omitted, the AI plans the steps.")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context or data for the workflow")
    max_steps: int = Field(default=5, ge=1, le=10, description="Maximum number of services to chain (1-10)")


class OrchestratorStepResult(BaseModel):
    step_number: int
    service_used: str
    service_name: str
    status: str
    output_summary: str
    full_output: Optional[Dict[str, Any]] = None
    execution_time_ms: int


class OrchestratorResponse(BaseModel):
    request_id: str
    goal: str
    plan: List[Dict[str, str]]
    steps_executed: int
    results: List[OrchestratorStepResult]
    final_summary: str
    total_cost_estimate: str
    total_execution_time_ms: int
    generated_at: str


@router.post("/orchestrator", response_model=OrchestratorResponse)
async def orchestrator_agent(
    request: OrchestratorRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof"),
):
    """
    Orchestrator Agent - Chains multiple AI services into a single workflow.

    Describe your goal in natural language and the Orchestrator will:
    1. Plan which services to call and in what order
    2. Execute each service, passing outputs as inputs to the next
    3. Return all intermediate results plus a final summary

    Example goals:
    - "Research quantum computing, summarize the findings, then translate to Japanese"
    - "Analyze this code for security issues, then write documentation for it"
    - "Extract data from this document and validate it"

    Pricing: $1.00 per request (includes orchestration + up to 5 service calls)
    """
    start_time = datetime.now(timezone.utc)
    request_id = f"orchestrator_{uuid.uuid4().hex[:12]}"

    if not await verify_service_payment(x_payment_proof, "orchestrator"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Orchestrator Agent",
                "price": "1.00 USDC equivalent in ADA",
                "instructions": [
                    "1. Create a payment via POST /api/masumi/create-payment",
                    "2. Lock funds in escrow via Masumi",
                    "3. Include payment_id in X-Payment-Proof header",
                    "4. For sandbox testing, use: X-Payment-Proof: sandbox_test",
                ],
            },
        )

    # Step 1: Use LLM to plan the workflow if no explicit steps provided
    if request.steps:
        plan = request.steps
    else:
        plan = await _plan_workflow(request_id, request.goal, request.context, request.max_steps)

    # Step 2: Execute each step, chaining outputs
    results: List[OrchestratorStepResult] = []
    accumulated_context = request.context or {}

    for i, step in enumerate(plan[:request.max_steps]):
        step_start = datetime.now(timezone.utc)
        service_slug = step.get("service", "")
        service_params = step.get("params", {})

        svc_info = AVAILABLE_SERVICES.get(service_slug)
        if not svc_info:
            results.append(OrchestratorStepResult(
                step_number=i + 1,
                service_used=service_slug,
                service_name=f"Unknown ({service_slug})",
                status="skipped",
                output_summary=f"Service '{service_slug}' not found, skipping.",
                execution_time_ms=0,
            ))
            continue

        # Inject previous step's output into params if referenced
        service_params = _inject_context(service_params, accumulated_context)

        # Call the service internally
        try:
            import aiohttp
            headers = {"Content-Type": "application/json", "X-Payment-Proof": "sandbox_test"}
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    f"http://localhost:8001{svc_info['endpoint']}",
                    json=service_params,
                    headers=headers,
                ) as resp:
                    status_code = resp.status
                    output = await resp.json()

            step_end = datetime.now(timezone.utc)
            exec_time = int((step_end - step_start).total_seconds() * 1000)

            if status_code == 200:
                # Store output for next step
                accumulated_context[f"step_{i+1}_output"] = output
                accumulated_context["last_output"] = output
                summary = _summarize_output(output)
                results.append(OrchestratorStepResult(
                    step_number=i + 1,
                    service_used=service_slug,
                    service_name=svc_info["name"],
                    status="completed",
                    output_summary=summary,
                    full_output=output,
                    execution_time_ms=exec_time,
                ))
            else:
                results.append(OrchestratorStepResult(
                    step_number=i + 1,
                    service_used=service_slug,
                    service_name=svc_info["name"],
                    status="failed",
                    output_summary=f"Service returned status {status_code}",
                    full_output=output,
                    execution_time_ms=exec_time,
                ))
        except Exception as e:
            logger.error(f"Orchestrator step {i+1} error: {e}")
            results.append(OrchestratorStepResult(
                step_number=i + 1,
                service_used=service_slug,
                service_name=svc_info["name"],
                status="error",
                output_summary=str(e),
                execution_time_ms=0,
            ))

    # Step 3: Generate final summary using LLM
    final_summary = await _generate_final_summary(request_id, request.goal, results)

    end_time = datetime.now(timezone.utc)
    total_time = int((end_time - start_time).total_seconds() * 1000)
    total_cost = sum(AVAILABLE_SERVICES.get(r.service_used, {}).get("price", 0) for r in results if r.status == "completed")

    # Log the orchestration
    await db.service_requests.insert_one({
        "request_id": request_id,
        "service": "orchestrator",
        "goal": request.goal,
        "steps_planned": len(plan),
        "steps_executed": len(results),
        "steps_completed": sum(1 for r in results if r.status == "completed"),
        "total_cost": total_cost,
        "payment_proof": x_payment_proof,
        "processing_time_ms": total_time,
        "created_at": datetime.now(timezone.utc),
    })

    return OrchestratorResponse(
        request_id=request_id,
        goal=request.goal,
        plan=[{"step": str(i+1), "service": s.get("service", ""), "description": s.get("description", "")} for i, s in enumerate(plan[:request.max_steps])],
        steps_executed=len(results),
        results=results,
        final_summary=final_summary,
        total_cost_estimate=f"${total_cost + 1.00:.2f} USDC (orchestration $1.00 + services ${total_cost:.2f})",
        total_execution_time_ms=total_time,
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


async def _plan_workflow(session_id: str, goal: str, context: Optional[Dict], max_steps: int) -> List[Dict]:
    """Use LLM to plan which services to chain for a given goal."""
    services_desc = "\n".join(
        f'- slug: "{slug}", name: "{info["name"]}", input_keys: {info["input_keys"]}'
        for slug, info in AVAILABLE_SERVICES.items()
    )

    system_prompt = f"""You are a workflow planning AI. Given a user's goal, plan a sequence of service calls.

Available services:
{services_desc}

Return ONLY a JSON array of steps. Each step MUST be:
{{"service": "<slug>", "params": {{...}}, "description": "what this step does"}}

Rules:
- Use only the listed service slugs
- Max {max_steps} steps
- Later steps can reference previous outputs via {{{{last_output.field}}}} placeholders
- Keep params minimal and focused
- Return valid JSON array only, no markdown"""

    context_str = f"\nContext provided: {json.dumps(context)}" if context else ""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=session_id + "_plan",
            system_message=system_prompt,
        ).with_model("openai", "gpt-5.2")

        response = await chat.send_message(UserMessage(text=f"Goal: {goal}{context_str}\n\nReturn JSON array of steps:"))
        response_text = response if isinstance(response, str) else str(response)

        # Extract JSON array
        arr_start = response_text.find("[")
        arr_end = response_text.rfind("]") + 1
        if arr_start >= 0 and arr_end > arr_start:
            return json.loads(response_text[arr_start:arr_end])
    except Exception as e:
        logger.error(f"Workflow planning failed: {e}")

    # Fallback: single research step
    return [{"service": "research", "params": {"topic": goal, "depth": "standard"}, "description": "Research the topic"}]


def _inject_context(params: Dict, context: Dict) -> Dict:
    """Replace {{last_output.field}} placeholders with actual values."""
    injected = {}
    for key, value in params.items():
        if isinstance(value, str) and "{{last_output." in value:
            field = value.replace("{{last_output.", "").replace("}}", "")
            last = context.get("last_output", {})
            injected[key] = last.get(field, value)
        elif isinstance(value, str) and "{{last_output}}" in value:
            last = context.get("last_output", {})
            # For text fields, try to extract the main text content
            if isinstance(last, dict):
                for text_key in ["summary", "content", "translated_text", "sql_query", "result", "text"]:
                    if text_key in last:
                        injected[key] = str(last[text_key])
                        break
                else:
                    injected[key] = json.dumps(last)
            else:
                injected[key] = str(last)
        else:
            injected[key] = value
    return injected


def _summarize_output(output: Dict) -> str:
    """Create a short summary of a service's output."""
    for key in ["summary", "content", "translated_text", "sql_query", "description", "overall_sentiment"]:
        if key in output:
            text = str(output[key])
            return text[:300] + "..." if len(text) > 300 else text
    return str(output)[:300]


async def _generate_final_summary(session_id: str, goal: str, results: List[OrchestratorStepResult]) -> str:
    """Generate a concise summary of the entire orchestrated workflow."""
    steps_text = "\n".join(
        f"Step {r.step_number} ({r.service_name}): {r.status} - {r.output_summary[:200]}"
        for r in results
    )

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=session_id + "_summary",
            system_message="You are a concise summarizer. Given a workflow goal and step results, provide a 2-3 sentence summary of what was accomplished.",
        ).with_model("openai", "gpt-5.2")

        response = await chat.send_message(UserMessage(text=f"Goal: {goal}\n\nResults:\n{steps_text}\n\nProvide a concise summary:"))
        return response if isinstance(response, str) else str(response)
    except Exception as e:
        logger.error(f"Summary generation failed: {e}")
        completed = sum(1 for r in results if r.status == "completed")
        return f"Executed {completed}/{len(results)} steps for goal: {goal}"


# ==================== Trust/Reputation Agent ====================

class TrustScoreRequest(BaseModel):
    wallet_address: Optional[str] = Field(default=None, description="Cardano wallet address to evaluate")
    agent_id: Optional[str] = Field(default=None, description="Agent ID on the NEXUS platform to evaluate")
    include_details: bool = Field(default=True, description="Include detailed breakdown of trust factors")
    context: Optional[str] = Field(default=None, description="Optional context about why this trust check is being performed")


class TrustFactor(BaseModel):
    factor: str
    score: float
    weight: float
    details: str


class TrustScoreResponse(BaseModel):
    request_id: str
    subject_type: str
    subject_id: str
    trust_score: float
    trust_tier: str
    factors: Optional[List[TrustFactor]]
    transaction_summary: Dict[str, Any]
    risk_flags: List[str]
    recommendations: List[str]
    ai_analysis: str
    on_chain_data_used: bool
    generated_at: str


@router.post("/trust-score", response_model=TrustScoreResponse)
async def trust_reputation_agent(
    request: TrustScoreRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof"),
):
    """
    Trust & Reputation Agent - Generate on-chain trust scores from Masumi data.

    Analyzes an agent's or wallet's transaction history on the Cardano blockchain
    to produce a composite trust score. Factors include:
    - Payment completion rate (escrows fully settled)
    - Transaction volume and consistency
    - Service diversity (breadth of services used)
    - Dispute/failure rate
    - Account age and activity recency

    Pricing: $0.75 per request

    Provide either wallet_address or agent_id (at least one required).
    """
    request_id = f"trust_{uuid.uuid4().hex[:12]}"

    if not request.wallet_address and not request.agent_id:
        raise HTTPException(status_code=400, detail="Provide either wallet_address or agent_id")

    if not await verify_service_payment(x_payment_proof, "trust_score"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Trust & Reputation Agent",
                "price": "0.75 USDC equivalent in ADA",
                "instructions": [
                    "1. Create a payment via POST /api/masumi/create-payment",
                    "2. Lock funds in escrow via Masumi",
                    "3. Include payment_id in X-Payment-Proof header",
                    "4. For sandbox testing, use: X-Payment-Proof: sandbox_test",
                ],
            },
        )

    subject_type = "wallet" if request.wallet_address else "agent"
    subject_id = request.wallet_address or request.agent_id

    # Gather on-chain and platform data
    tx_data = await _gather_transaction_data(subject_type, subject_id)

    # Compute trust factors
    factors = _compute_trust_factors(tx_data)
    trust_score = sum(f["score"] * f["weight"] for f in factors)
    trust_score = round(min(max(trust_score, 0), 100), 1)

    trust_tier = _get_trust_tier(trust_score)
    risk_flags = _get_risk_flags(tx_data, factors)

    # Use LLM for qualitative analysis
    ai_analysis = await _generate_trust_analysis(
        request_id, subject_type, subject_id, trust_score, trust_tier, factors, tx_data, risk_flags, request.context
    )

    recommendations = _get_recommendations(trust_score, trust_tier, risk_flags)

    # Log
    await db.service_requests.insert_one({
        "request_id": request_id,
        "service": "trust_score",
        "subject_type": subject_type,
        "subject_id": subject_id,
        "trust_score": trust_score,
        "trust_tier": trust_tier,
        "payment_proof": x_payment_proof,
        "created_at": datetime.now(timezone.utc),
    })

    return TrustScoreResponse(
        request_id=request_id,
        subject_type=subject_type,
        subject_id=subject_id,
        trust_score=trust_score,
        trust_tier=trust_tier,
        factors=[TrustFactor(**f) for f in factors] if request.include_details else None,
        transaction_summary=tx_data["summary"],
        risk_flags=risk_flags,
        recommendations=recommendations,
        ai_analysis=ai_analysis,
        on_chain_data_used=tx_data["on_chain_data_used"],
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


async def _gather_transaction_data(subject_type: str, subject_id: str) -> Dict:
    """Pull transaction data from the platform DB and Masumi records."""
    data = {
        "total_transactions": 0,
        "completed_transactions": 0,
        "failed_transactions": 0,
        "total_volume_ada": 0,
        "unique_services_used": 0,
        "first_transaction": None,
        "last_transaction": None,
        "avg_transaction_value": 0,
        "dispute_count": 0,
        "on_chain_data_used": False,
        "summary": {},
    }

    # Query Masumi payments
    query = {}
    if subject_type == "wallet":
        query = {"$or": [{"buyer_wallet": subject_id}, {"seller_wallet": subject_id}]}
    else:
        query = {"$or": [{"agent_id": subject_id}, {"buyer_agent_id": subject_id}]}

    payments = await db.masumi_payments.find(query, {"_id": 0}).to_list(500)

    if payments:
        data["on_chain_data_used"] = True
        data["total_transactions"] = len(payments)
        data["completed_transactions"] = sum(1 for p in payments if p.get("status") in ("result_submitted", "completed", "funds_locked"))
        data["failed_transactions"] = sum(1 for p in payments if p.get("status") in ("failed", "expired", "refunded"))
        data["dispute_count"] = sum(1 for p in payments if p.get("status") == "disputed")

        amounts = [float(p.get("amount", 0)) for p in payments if p.get("amount")]
        data["total_volume_ada"] = sum(amounts)
        data["avg_transaction_value"] = round(sum(amounts) / len(amounts), 2) if amounts else 0

        services = set(p.get("service_name", p.get("service_id", "")) for p in payments if p.get("service_name") or p.get("service_id"))
        data["unique_services_used"] = len(services)

        dates = [p.get("created_at") for p in payments if p.get("created_at")]
        if dates:
            data["first_transaction"] = str(min(dates))
            data["last_transaction"] = str(max(dates))

    # Also query verified payments
    verified = await db.verified_payments.find(query if query else {}, {"_id": 0}).to_list(500)
    if verified and not payments:
        data["total_transactions"] = len(verified)
        data["completed_transactions"] = len(verified)
        data["on_chain_data_used"] = True

    # Query service_requests for the agent
    if subject_type == "agent":
        svc_requests = await db.service_requests.find(
            {"agent_id": subject_id}, {"_id": 0}
        ).to_list(500)
        if svc_requests and not payments:
            data["total_transactions"] = len(svc_requests)
            data["completed_transactions"] = len(svc_requests)

    data["summary"] = {
        "total_transactions": data["total_transactions"],
        "completed": data["completed_transactions"],
        "failed": data["failed_transactions"],
        "disputes": data["dispute_count"],
        "total_volume_ada": round(data["total_volume_ada"], 2),
        "unique_services": data["unique_services_used"],
        "first_seen": data["first_transaction"],
        "last_active": data["last_transaction"],
        "completion_rate": round(data["completed_transactions"] / max(data["total_transactions"], 1) * 100, 1),
    }

    return data


def _compute_trust_factors(tx_data: Dict) -> List[Dict]:
    """Compute individual trust factors with scores and weights."""
    factors = []

    # 1. Completion Rate (weight: 0.30)
    total = tx_data["total_transactions"]
    completed = tx_data["completed_transactions"]
    rate = completed / max(total, 1)
    factors.append({
        "factor": "Payment Completion Rate",
        "score": rate * 100,
        "weight": 0.30,
        "details": f"{completed}/{total} transactions completed ({rate*100:.0f}%)",
    })

    # 2. Transaction Volume (weight: 0.20)
    volume_score = min(total * 10, 100)
    factors.append({
        "factor": "Transaction Volume",
        "score": volume_score,
        "weight": 0.20,
        "details": f"{total} total transactions, {tx_data['total_volume_ada']:.2f} ADA total volume",
    })

    # 3. Service Diversity (weight: 0.15)
    diversity = min(tx_data["unique_services_used"] * 15, 100)
    factors.append({
        "factor": "Service Diversity",
        "score": diversity,
        "weight": 0.15,
        "details": f"Used {tx_data['unique_services_used']} different services",
    })

    # 4. Dispute Rate (weight: 0.20)
    disputes = tx_data["dispute_count"]
    dispute_rate = disputes / max(total, 1)
    dispute_score = max(100 - (dispute_rate * 500), 0)
    factors.append({
        "factor": "Dispute Record",
        "score": dispute_score,
        "weight": 0.20,
        "details": f"{disputes} disputes out of {total} transactions ({dispute_rate*100:.1f}%)",
    })

    # 5. Account Maturity (weight: 0.15)
    if tx_data["first_transaction"] and tx_data["last_transaction"]:
        try:
            first = datetime.fromisoformat(str(tx_data["first_transaction"]).replace("Z", "+00:00"))
            age_days = (datetime.now(timezone.utc) - first).days
            maturity_score = min(age_days * 2, 100)
        except Exception:
            maturity_score = 0
    else:
        maturity_score = 0 if total == 0 else 30

    factors.append({
        "factor": "Account Maturity",
        "score": maturity_score,
        "weight": 0.15,
        "details": f"First transaction: {tx_data['first_transaction'] or 'N/A'}",
    })

    return factors


def _get_trust_tier(score: float) -> str:
    if score >= 85:
        return "Platinum"
    elif score >= 70:
        return "Gold"
    elif score >= 50:
        return "Silver"
    elif score >= 25:
        return "Bronze"
    else:
        return "Unrated"


def _get_risk_flags(tx_data: Dict, factors: List[Dict]) -> List[str]:
    flags = []
    if tx_data["total_transactions"] == 0:
        flags.append("NO_HISTORY: No transaction history found")
    if tx_data["dispute_count"] > 0:
        flags.append(f"DISPUTES: {tx_data['dispute_count']} dispute(s) on record")
    if tx_data["failed_transactions"] > tx_data["completed_transactions"]:
        flags.append("HIGH_FAILURE_RATE: More failures than completions")
    completion = tx_data["completed_transactions"] / max(tx_data["total_transactions"], 1)
    if 0 < completion < 0.5:
        flags.append("LOW_COMPLETION: Completion rate below 50%")
    return flags


def _get_recommendations(score: float, tier: str, flags: List[str]) -> List[str]:
    recs = []
    if score < 25:
        recs.append("This entity has insufficient history for a reliable trust assessment. Proceed with caution or require advance payment.")
    elif score < 50:
        recs.append("Trust score is below average. Consider smaller transaction sizes or require escrow with longer hold periods.")
    elif score < 70:
        recs.append("Moderate trust level. Standard escrow terms are appropriate.")
    else:
        recs.append("High trust entity. Eligible for premium terms and higher transaction limits.")

    if any("DISPUTES" in f for f in flags):
        recs.append("Dispute history detected. Review dispute details before large transactions.")
    if any("NO_HISTORY" in f for f in flags):
        recs.append("New entity with no history. Use sandbox mode for initial interactions.")
    return recs


async def _generate_trust_analysis(
    session_id: str, subject_type: str, subject_id: str,
    score: float, tier: str, factors: List[Dict],
    tx_data: Dict, risk_flags: List[str], context: Optional[str],
) -> str:
    """Use LLM to generate a qualitative trust analysis."""
    factors_text = "\n".join(f"- {f['factor']}: {f['score']:.0f}/100 (weight {f['weight']}) - {f['details']}" for f in factors)
    flags_text = "\n".join(f"- {f}" for f in risk_flags) if risk_flags else "None"

    prompt = f"""Analyze the trust profile of this {subject_type} on the Cardano blockchain:

Subject: {subject_id[:20]}...
Trust Score: {score}/100 ({tier} tier)

Trust Factors:
{factors_text}

Risk Flags:
{flags_text}

Transaction Summary: {json.dumps(tx_data['summary'])}

{f'Context for this check: {context}' if context else ''}

Provide a 3-4 sentence professional trust assessment. Be specific about strengths and risks. Do not repeat the raw numbers — interpret them."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=session_id + "_analysis",
            system_message="You are a blockchain trust analyst specializing in Cardano DeFi and agent-to-agent commerce. Provide concise, professional trust assessments.",
        ).with_model("openai", "gpt-5.2")

        response = await chat.send_message(UserMessage(text=prompt))
        return response if isinstance(response, str) else str(response)
    except Exception as e:
        logger.error(f"Trust analysis LLM failed: {e}")
        return f"Trust score: {score}/100 ({tier}). Based on {tx_data['total_transactions']} transactions with a {tx_data['summary']['completion_rate']}% completion rate."


# ==================== Service Catalog Entries ====================

@router.get("/orchestrator/info")
async def orchestrator_info():
    """Get information about the Orchestrator Agent."""
    return {
        "service": "Orchestrator Agent",
        "description": "Chains multiple AI services into automated workflows. Describe your goal and the orchestrator plans, executes, and summarizes.",
        "price": "1.00 USDC equivalent in ADA",
        "available_services": [
            {"slug": slug, "name": info["name"], "price": f"${info['price']:.2f}"}
            for slug, info in AVAILABLE_SERVICES.items()
        ],
        "example_goals": [
            "Research quantum computing, summarize the findings, then translate to Japanese",
            "Analyze this code for security issues, then write documentation for it",
            "Extract data from this document and validate it against business rules",
        ],
        "max_steps": 10,
        "endpoint": "/api/original-services/orchestrator",
        "method": "POST",
    }


@router.get("/trust-score/info")
async def trust_score_info():
    """Get information about the Trust/Reputation Agent."""
    return {
        "service": "Trust & Reputation Agent",
        "description": "Generates on-chain trust scores for wallets and agents using Masumi transaction data on Cardano.",
        "price": "0.75 USDC equivalent in ADA",
        "trust_factors": [
            "Payment Completion Rate (30%)",
            "Transaction Volume (20%)",
            "Service Diversity (15%)",
            "Dispute Record (20%)",
            "Account Maturity (15%)",
        ],
        "trust_tiers": ["Platinum (85+)", "Gold (70-84)", "Silver (50-69)", "Bronze (25-49)", "Unrated (<25)"],
        "endpoint": "/api/original-services/trust-score",
        "method": "POST",
    }
