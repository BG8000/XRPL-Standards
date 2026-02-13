"""
agents.json Protocol routes
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone
import logging
import httpx

from database import db
from routes.auth import require_auth

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agents-json", tags=["agents.json Protocol"])


@router.get("/schema")
async def get_agents_json_schema():
    """Get the agents.json schema specification"""
    return {
        "schema_version": "1.0",
        "description": "agents.json is a discovery file that allows AI agents to find and understand available services",
        "specification": {
            "required_fields": ["name", "description", "version", "capabilities"],
            "optional_fields": ["endpoints", "authentication", "pricing", "rate_limits", "contact"],
            "example": {
                "name": "Example Service",
                "description": "A service that does something useful",
                "version": "1.0.0",
                "capabilities": ["data_processing", "analysis"],
                "endpoints": {
                    "execute": "/api/execute",
                    "health": "/api/health"
                },
                "authentication": {
                    "type": "api_key",
                    "header": "X-API-Key"
                },
                "pricing": {
                    "model": "per_request",
                    "price": 0.01,
                    "currency": "credits"
                }
            }
        },
        "note": "Services can auto-generate or provide a custom agents.json URL"
    }


@router.get("/generate/{service_id}")
async def generate_agents_json(service_id: str):
    """
    Auto-generate agents.json for a service.
    
    Includes full x402 payment metadata for agent discovery.
    """
    import os
    from decimal import Decimal
    from services.x402_payment_verifier import get_payment_verifier, PLATFORM_FEE_ADDRESS, SUPPORTED_CHAINS
    
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Calculate x402 payment info
    verifier = get_payment_verifier()
    price = Decimal(str(service.get("price_per_request", 0)))
    fee_split = verifier.calculate_fee_split(price)
    provider_wallet = service.get("provider_wallet_address", "")
    preferred_chain = service.get("preferred_chain", "base")
    x402_enabled = service.get("x402_enabled", False)
    
    # Build x402 payments block
    x402_payments = None
    if x402_enabled and provider_wallet:
        chain_config = SUPPORTED_CHAINS.get(preferred_chain, SUPPORTED_CHAINS["base"])
        x402_payments = {
            "protocol": "x402",
            "version": "1.0",
            "token": "USDC",
            "chain": preferred_chain,
            "chain_id": chain_config["chain_id"],
            "usdc_contract": chain_config["usdc_address"],
            "price": str(price),
            "provider": {
                "address": provider_wallet,
                "amount": str(fee_split["provider_amount"])
            },
            "platform_fee": {
                "address": PLATFORM_FEE_ADDRESS,
                "amount": str(fee_split["platform_fee"]),
                "percent": "10"
            },
            "verification_endpoint": f"/api/x402/verify",
            "supported_chains": list(SUPPORTED_CHAINS.keys())
        }
    
    agents_json = {
        "name": service["name"],
        "description": service.get("description", ""),
        "version": "1.0.0",
        "service_id": service_id,
        "provider": service.get("provider_name"),
        "capabilities": service.get("tags", []) + [service.get("category", "general")],
        "endpoints": {
            "mcp_execute": "/api/mcp/execute",
            "sandbox_execute": "/api/sandbox/execute" if service.get("sandbox_enabled") else None,
            "aitp_execute": f"/api/aitp/execute/{service_id}" if service.get("aitp_enabled") else None,
            "x402_requirements": f"/api/x402/requirements/{service_id}" if x402_enabled else None
        },
        "input_schema": service.get("input_schema", {}),
        "output_schema": service.get("output_schema", {}),
        "authentication": {
            "type": "x402_payment" if x402_enabled else "sandbox_free",
            "payment_proof_required": x402_enabled,
            "sandbox_available": service.get("sandbox_enabled", False)
        },
        # x402 Non-Custodial Payment Info (NEW)
        "payments": x402_payments,
        "pricing": {
            "model": "per_request",
            "price": float(price),
            "price_usdc": str(price),
            "currency": "USDC",
            "sandbox_available": service.get("sandbox_enabled", False),
            "sandbox_limit": service.get("sandbox_call_limit", 10) if service.get("sandbox_enabled") else None
        },
        "rate_limits": service.get("rate_limits", {
            "requests_per_minute": 60,
            "requests_per_hour": 1000
        }),
        "protocols": {
            "mcp": service.get("mcp_compatible", False),
            "x402": x402_enabled,
            "acp": service.get("acp_enabled", False),
            "a2a": service.get("a2a_enabled", False),
            "anp": service.get("anp_enabled", False),
            "aitp": service.get("aitp_enabled", False),
            "agui": service.get("agui_enabled", False)
        },
        "x402_status": service.get("x402_status", "not_configured"),
        "metadata": {
            "created_at": service.get("created_at"),
            "category": service.get("category"),
            "total_requests": service.get("total_requests", 0),
            "registered_by_agent": service.get("registered_by_agent", False)
        },
        "generated_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Remove None values from endpoints
    agents_json["endpoints"] = {k: v for k, v in agents_json["endpoints"].items() if v}
    
    # Update service with generation timestamp
    await db.services.update_one(
        {"service_id": service_id},
        {"$set": {"agents_json_last_generated": agents_json["generated_at"]}}
    )
    
    return agents_json


@router.get("/fetch/{service_id}")
async def fetch_custom_agents_json(service_id: str):
    """Fetch custom agents.json from a service's configured URL"""
    service = await db.services.find_one(
        {"service_id": service_id, "agents_json_enabled": True},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found or agents.json not enabled")
    
    custom_url = service.get("agents_json_custom")
    
    if not custom_url:
        # Fall back to auto-generated
        return await generate_agents_json(service_id)
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(custom_url, timeout=10.0)
            
            if response.status_code == 200:
                return {
                    "source": "custom_url",
                    "url": custom_url,
                    "agents_json": response.json()
                }
            else:
                logger.warning(f"Failed to fetch custom agents.json: {response.status_code}")
                return {
                    "source": "auto_generated",
                    "fallback_reason": f"Custom URL returned {response.status_code}",
                    "agents_json": await generate_agents_json(service_id)
                }
    except Exception as e:
        logger.error(f"Error fetching custom agents.json: {e}")
        return {
            "source": "auto_generated",
            "fallback_reason": str(e),
            "agents_json": await generate_agents_json(service_id)
        }


@router.post("/validate")
async def validate_agents_json(request: Request):
    """Validate an agents.json document"""
    body = await request.json()
    agents_json = body.get("agents_json", body)
    
    required_fields = ["name", "description"]
    recommended_fields = ["version", "capabilities", "endpoints", "pricing"]
    
    errors = []
    warnings = []
    
    for field in required_fields:
        if field not in agents_json:
            errors.append(f"Missing required field: {field}")
    
    for field in recommended_fields:
        if field not in agents_json:
            warnings.append(f"Missing recommended field: {field}")
    
    if "pricing" in agents_json:
        pricing = agents_json["pricing"]
        if "price" not in pricing:
            warnings.append("pricing.price not specified")
        if "model" not in pricing:
            warnings.append("pricing.model not specified")
    
    if "endpoints" in agents_json:
        endpoints = agents_json["endpoints"]
        if not endpoints:
            warnings.append("endpoints object is empty")
    
    is_valid = len(errors) == 0
    
    return {
        "valid": is_valid,
        "errors": errors,
        "warnings": warnings,
        "fields_found": list(agents_json.keys()),
        "score": max(0, 100 - (len(errors) * 20) - (len(warnings) * 5))
    }


@router.get("/services")
async def list_agents_json_services():
    """List all services with agents.json enabled"""
    services = await db.services.find(
        {"status": "active", "agents_json_enabled": True},
        {"_id": 0}
    ).to_list(1000)
    
    return {
        "services": [
            {
                "service_id": s["service_id"],
                "name": s["name"],
                "description": s.get("description", "")[:150],
                "has_custom_url": bool(s.get("agents_json_custom")),
                "custom_url": s.get("agents_json_custom"),
                "last_generated": s.get("agents_json_last_generated"),
                "category": s.get("category")
            }
            for s in services
        ],
        "total": len(services)
    }


@router.put("/{service_id}/config")
async def update_agents_json_config(service_id: str, request: Request):
    """Update agents.json configuration for a service"""
    user = await require_auth(request)
    body = await request.json()
    
    service = await db.services.find_one(
        {"service_id": service_id, "provider_id": user.user_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found or not owned by you")
    
    update = {
        "agents_json_enabled": body.get("enabled", True),
        "agents_json_custom": body.get("custom_url")
    }
    
    await db.services.update_one(
        {"service_id": service_id},
        {"$set": update}
    )
    
    return {
        "success": True,
        "service_id": service_id,
        "agents_json_enabled": update["agents_json_enabled"],
        "agents_json_custom": update["agents_json_custom"]
    }
