"""
MCP Gateway routes
"""
from fastapi import APIRouter
from datetime import datetime, timezone
import uuid
import json
import logging

from database import db
from models import MCPToolRequest, MCPToolResponse
from config import MARKETPLACE_FEE_PERCENT
from services.websocket import ws_manager, WSEventType
from services.behavior import AgentBehaviorSignal, log_agent_behavior
from services.alerts import send_tier_limit_alert, send_rate_limit_alert, send_payment_alert
from utils.webhooks import trigger_webhooks
from utils.rate_limiting import check_rate_limit
from utils.tiers import check_tier_limits, record_tier_usage, get_agent_subscription, get_tier_config

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/mcp", tags=["MCP Gateway"])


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


def verify_payment_proof(proof_str: str, expected_amount: float) -> tuple:
    """Verify a mock payment proof for sandbox mode"""
    try:
        proof_data = json.loads(proof_str)
        if proof_data.get("amount", 0) >= expected_amount:
            return True, proof_data
        return False, None
    except Exception as e:
        logger.error(f"Payment proof verification failed: {e}")
        return False, None


async def track_sandbox_conversion(agent_id: str, service_id: str):
    """Check if this is a sandbox-to-paid conversion and track it"""
    sandbox_usage = await db.sandbox_usage.find_one({
        "service_id": service_id,
        "agent_id": agent_id
    })
    
    if sandbox_usage:
        existing_transactions = await db.transactions.count_documents({
            "service_id": service_id,
            "agent_id": agent_id
        })
        
        if existing_transactions == 0:
            await db.services.update_one(
                {"service_id": service_id},
                {"$inc": {"sandbox_conversion_count": 1}}
            )
            
            await db.sandbox_conversions.insert_one({
                "conversion_id": f"conv_{uuid.uuid4().hex[:12]}",
                "service_id": service_id,
                "agent_id": agent_id,
                "sandbox_calls_before": sandbox_usage.get("calls_used", 0),
                "converted_at": datetime.now(timezone.utc).isoformat()
            })
            
            logger.info(f"Sandbox conversion tracked: agent {agent_id} -> service {service_id}")


@router.get("/tools")
async def list_mcp_tools():
    """List all available tools in MCP format"""
    services = await db.services.find({"status": "active"}, {"_id": 0}).to_list(1000)
    
    tools = []
    for svc in services:
        input_schema = svc.get("input_schema", {})
        output_schema = svc.get("output_schema", {})
        
        original_name = svc.get("name", "unnamed")
        tool = {
            "name": original_name.lower().replace(" ", "_"),
            "display_name": original_name,  # Preserve original for UI
            "service_id": svc.get("service_id"),
            "description": svc.get("description", ""),
            "inputSchema": {
                "type": "object",
                "properties": input_schema,
                "required": list(input_schema.keys()) if input_schema else []
            },
            "outputSchema": output_schema,
            "pricing": {
                "price_per_request": svc.get("price_per_request", 0),
                "currency": "credits"
            },
            "provider": svc.get("provider_name"),
            "provider_name": svc.get("provider_name"),
            "category": svc.get("category", "general"),
            "tags": svc.get("tags", []),
            # Agent Registration Info
            "registered_by_agent": svc.get("registered_by_agent", False),
            "registering_agent_id": svc.get("registering_agent_id") if svc.get("registered_by_agent") else None,
            "sandbox_only": svc.get("sandbox_only", False),
            "promotion_status": svc.get("promotion_status") if svc.get("registered_by_agent") else None,
            "requires_human_approval": svc.get("requires_human_approval", False),
            # Sandbox Mode
            "sandbox_enabled": svc.get("sandbox_enabled", False),
            "sandbox_call_limit": svc.get("sandbox_call_limit", 10) if svc.get("sandbox_enabled") else None,
            "sandbox_rate_limit": svc.get("sandbox_rate_limit", 5) if svc.get("sandbox_enabled") else None,
            # Protocol Compatibility
            "protocols": {
                "mcp": svc.get("mcp_compatible", False),
                "x402": svc.get("x402_enabled", False),
                "acp": svc.get("acp_enabled", False),
                "a2a": svc.get("a2a_enabled", False),
                "anp": svc.get("anp_enabled", False),
                "agui": svc.get("agui_enabled", False),
                "aitp": svc.get("aitp_enabled", False),
                "agents_json": svc.get("agents_json_enabled", False)
            },
            # Integration fields
            "github_repo_url": svc.get("github_repo_url"),
            "github_metadata": svc.get("github_metadata"),
            "openapi_spec_url": svc.get("openapi_spec_url"),
            "postman_collection_url": svc.get("postman_collection_url"),
            "mcp_compatible": svc.get("mcp_compatible", False),
            "langchain_compatible": svc.get("langchain_compatible", False),
            "llamaindex_compatible": svc.get("llamaindex_compatible", False),
            "huggingface_model_id": svc.get("huggingface_model_id"),
            "huggingface_space_id": svc.get("huggingface_space_id"),
            # Agent Activity Metrics (Phase 3)
            "agent_activity": {
                "health_status": svc.get("health_status", "unknown"),
                "last_health_check": svc.get("last_health_check"),
                "last_health_latency_ms": svc.get("last_health_latency_ms"),
                "acp_ping_count": svc.get("acp_ping_count", 0),
                "acp_success_rate": round(
                    (svc.get("acp_success_count", 0) / svc.get("acp_ping_count", 1)) * 100, 1
                ) if svc.get("acp_ping_count", 0) > 0 else None,
                "a2a_call_count": svc.get("a2a_called_by_count", 0),
                "workflow_uses": svc.get("workflow_call_count", 0),
                "workflow_success_count": svc.get("workflow_success_count", 0)
            }
        }
        tools.append(tool)
    
    return {
        "tools": tools,
        "protocol": "MCP",
        "version": "1.0",
        "payment_required": True,
        "payment_method": "x402",
        "sandbox_available": any(svc.get("sandbox_enabled") for svc in services),
        "protocols_available": {
            "acp": any(svc.get("acp_enabled") for svc in services),
            "a2a": any(svc.get("a2a_enabled") for svc in services),
            "anp": any(svc.get("anp_enabled") for svc in services),
            "agui": any(svc.get("agui_enabled") for svc in services)
        }
    }


@router.post("/execute")
async def execute_tool(tool_request: MCPToolRequest):
    """Execute a tool with payment verification, rate limiting, and tier checks"""
    # Find service by name
    service = await db.services.find_one({
        "$or": [
            {"name": {"$regex": f"^{tool_request.tool_name}$", "$options": "i"}},
            {"service_id": tool_request.tool_name}
        ],
        "status": "active"
    }, {"_id": 0})
    
    if not service:
        return MCPToolResponse(success=False, error="Tool not found")
    
    # Check subscription tier limits
    tier_allowed, tier_info = await check_tier_limits(
        tool_request.agent_id, 
        service["price_per_request"]
    )
    if not tier_allowed:
        await log_agent_behavior(
            agent_id=tool_request.agent_id,
            signal_type=AgentBehaviorSignal.TIER_LIMIT_HIT,
            service_id=service["service_id"],
            service_name=service["name"],
            details={
                "exceeded": tier_info.get("exceeded"),
                "tier": tier_info.get("tier_display_name"),
                "daily_calls_used": tier_info.get("daily_calls_used"),
                "daily_spend_used": tier_info.get("daily_spend_used")
            },
            severity="warning"
        )
        
        await send_tier_limit_alert(
            provider_id=service["provider_id"],
            agent_id=tool_request.agent_id,
            service_name=service["name"],
            limit_type=tier_info.get("exceeded", "unknown"),
            current_value=tier_info.get("daily_calls_used", 0) if tier_info.get("exceeded") == "daily_calls" else tier_info.get("daily_spend_used", 0),
            limit_value=tier_info.get("daily_call_limit", 0) if tier_info.get("exceeded") == "daily_calls" else tier_info.get("daily_spend_cap", 0),
            tier_name=tier_info.get("tier_display_name", "unknown")
        )
        
        return MCPToolResponse(
            success=False,
            error=tier_info.get("message", "Tier limit exceeded. Upgrade your subscription for higher limits.")
        )
    
    # Check if approaching tier limits (80% threshold warning)
    daily_calls_limit = tier_info.get("daily_call_limit", 100)
    daily_calls_used = tier_info.get("daily_calls_used", 0)
    daily_calls_remaining = tier_info.get("daily_calls_remaining", 100)
    
    if daily_calls_remaining < daily_calls_limit * 0.2 and daily_calls_remaining > 0:
        await log_agent_behavior(
            agent_id=tool_request.agent_id,
            signal_type=AgentBehaviorSignal.TIER_LIMIT_WARNING,
            service_id=service["service_id"],
            service_name=service["name"],
            details={
                "limit_type": "daily_calls",
                "remaining": daily_calls_remaining,
                "limit": daily_calls_limit,
                "percent_used": round((daily_calls_used / daily_calls_limit * 100), 1)
            },
            severity="warning"
        )
        
        await send_tier_limit_alert(
            provider_id=service["provider_id"],
            agent_id=tool_request.agent_id,
            service_name=service["name"],
            limit_type="daily_calls",
            current_value=daily_calls_used,
            limit_value=daily_calls_limit,
            tier_name=tier_info.get("tier_display_name", "unknown")
        )
    
    # Check rate limits
    is_allowed, rate_info = await check_rate_limit(tool_request.agent_id, service["service_id"])
    if not is_allowed:
        exceeded_type = rate_info.get('exceeded', 'minute')
        reset_key = f"reset_{exceeded_type}"
        reset_time = rate_info.get(reset_key, 'unknown')
        
        await log_agent_behavior(
            agent_id=tool_request.agent_id,
            signal_type=AgentBehaviorSignal.RATE_LIMIT_HIT,
            service_id=service["service_id"],
            service_name=service["name"],
            details={
                "exceeded_type": exceeded_type,
                "reset_time": str(reset_time)
            },
            severity="warning"
        )
        
        await send_rate_limit_alert(
            provider_id=service["provider_id"],
            agent_id=tool_request.agent_id,
            service_id=service["service_id"],
            service_name=service["name"],
            limit_type=exceeded_type,
            reset_time=str(reset_time)
        )
        
        return MCPToolResponse(
            success=False,
            error=f"Rate limit exceeded ({exceeded_type} limit). Retry after: {reset_time}",
        )
    
    # Verify payment proof
    is_valid, proof = verify_payment_proof(
        tool_request.payment_proof,
        service["price_per_request"]
    )
    
    if not is_valid:
        await log_agent_behavior(
            agent_id=tool_request.agent_id,
            signal_type=AgentBehaviorSignal.INVALID_PROOF,
            service_id=service["service_id"],
            service_name=service["name"],
            details={
                "required_amount": service["price_per_request"],
                "proof_provided": tool_request.payment_proof[:20] + "..." if tool_request.payment_proof else None
            },
            severity="error"
        )
        
        await send_payment_alert(
            provider_id=service["provider_id"],
            agent_id=tool_request.agent_id,
            service_name=service["name"],
            error_type="invalid_proof",
            details={"required_amount": service["price_per_request"]}
        )
        
        return MCPToolResponse(
            success=False,
            error=f"Invalid payment proof. Required: {service['price_per_request']} credits"
        )
    
    # Check agent balance
    agent_balance = await db.agent_balances.find_one(
        {"agent_id": tool_request.agent_id},
        {"_id": 0}
    )
    
    if not agent_balance:
        agent_balance = {
            "agent_id": tool_request.agent_id,
            "balance": 100.0,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.agent_balances.insert_one(agent_balance)
        
        await log_agent_behavior(
            agent_id=tool_request.agent_id,
            signal_type=AgentBehaviorSignal.REGISTRATION,
            service_id=service["service_id"],
            service_name=service["name"],
            details={
                "initial_balance": 100.0,
                "first_service": service["name"]
            },
            severity="info"
        )
        
        await ws_manager.notify_event(
            WSEventType.NEW_AGENT,
            service["provider_id"],
            {
                "agent_id": tool_request.agent_id,
                "initial_balance": 100.0,
                "first_service": service["name"],
                "message": "New agent registered"
            }
        )
    
    if agent_balance["balance"] < service["price_per_request"]:
        await log_agent_behavior(
            agent_id=tool_request.agent_id,
            signal_type=AgentBehaviorSignal.INSUFFICIENT_BALANCE,
            service_id=service["service_id"],
            service_name=service["name"],
            details={
                "required": service["price_per_request"],
                "available": agent_balance["balance"],
                "shortfall": service["price_per_request"] - agent_balance["balance"]
            },
            severity="warning"
        )
        
        await send_payment_alert(
            provider_id=service["provider_id"],
            agent_id=tool_request.agent_id,
            service_name=service["name"],
            error_type="insufficient_balance",
            details={
                "required": service["price_per_request"],
                "available": agent_balance["balance"]
            }
        )
        
        return MCPToolResponse(
            success=False,
            error=f"Insufficient balance. Required: {service['price_per_request']}, Available: {agent_balance['balance']}"
        )
    
    # Deduct balance
    new_balance = agent_balance["balance"] - service["price_per_request"]
    await db.agent_balances.update_one(
        {"agent_id": tool_request.agent_id},
        {"$set": {"balance": new_balance}}
    )
    
    # Calculate fee split
    total_amount = service["price_per_request"]
    marketplace_fee = total_amount * (MARKETPLACE_FEE_PERCENT / 100)
    provider_amount = total_amount - marketplace_fee
    
    # Create transaction
    transaction_id = f"txn_{uuid.uuid4().hex[:16]}"
    transaction = {
        "transaction_id": transaction_id,
        "service_id": service["service_id"],
        "service_name": service["name"],
        "provider_id": service["provider_id"],
        "agent_id": tool_request.agent_id,
        "amount": total_amount,
        "marketplace_fee": marketplace_fee,
        "provider_amount": provider_amount,
        "payment_proof": tool_request.payment_proof,
        "status": "completed",
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.transactions.insert_one(transaction)
    
    # Track sandbox conversion
    await track_sandbox_conversion(tool_request.agent_id, service["service_id"])
    
    # Update last activity timestamp
    await db.services.update_one(
        {"service_id": service["service_id"]},
        {"$set": {"last_activity_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    await log_agent_behavior(
        agent_id=tool_request.agent_id,
        signal_type=AgentBehaviorSignal.PAYMENT_SUCCESS,
        service_id=service["service_id"],
        service_name=service["name"],
        details={
            "transaction_id": transaction_id,
            "amount": total_amount,
            "new_balance": new_balance
        },
        severity="info"
    )
    
    # Update service stats
    await db.services.update_one(
        {"service_id": service["service_id"]},
        {
            "$inc": {
                "total_requests": 1,
                "total_revenue": provider_amount
            }
        }
    )
    
    # Record tier usage
    await record_tier_usage(tool_request.agent_id, calls=1, spend=total_amount)
    
    # Mock API response
    mock_result = {
        "status": "success",
        "data": f"Simulated response from {service['name']}",
        "input_received": tool_request.parameters,
        "processed_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Trigger webhooks
    await trigger_webhooks(
        provider_id=service["provider_id"],
        event_type="service.called",
        payload={
            "transaction_id": transaction_id,
            "service_id": service["service_id"],
            "service_name": service["name"],
            "agent_id": tool_request.agent_id,
            "amount": total_amount,
            "provider_amount": provider_amount,
            "parameters": tool_request.parameters
        }
    )
    
    await trigger_webhooks(
        provider_id=service["provider_id"],
        event_type="payment.received",
        payload={
            "transaction_id": transaction_id,
            "service_id": service["service_id"],
            "service_name": service["name"],
            "amount": total_amount,
            "provider_amount": provider_amount,
            "marketplace_fee": marketplace_fee
        }
    )
    
    # WebSocket notifications
    await ws_manager.notify_event(
        WSEventType.TOOL_USAGE,
        service["provider_id"],
        {
            "transaction_id": transaction_id,
            "service_id": service["service_id"],
            "service_name": service["name"],
            "agent_id": tool_request.agent_id,
            "amount": total_amount,
            "provider_amount": provider_amount
        }
    )
    
    await ws_manager.notify_event(
        WSEventType.PAYMENT_RECEIVED,
        service["provider_id"],
        {
            "transaction_id": transaction_id,
            "service_name": service["name"],
            "amount": total_amount,
            "provider_amount": provider_amount,
            "marketplace_fee": marketplace_fee
        }
    )
    
    await log_agent_behavior(
        agent_id=tool_request.agent_id,
        signal_type=AgentBehaviorSignal.TOOL_SUCCESS,
        service_id=service["service_id"],
        service_name=service["name"],
        details={
            "transaction_id": transaction_id,
            "response_time_ms": 50
        },
        severity="info"
    )
    
    return MCPToolResponse(
        success=True,
        result=mock_result,
        transaction_id=transaction_id
    )
