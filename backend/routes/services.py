"""
Services CRUD routes
"""
from fastapi import APIRouter, HTTPException, Request
from typing import List, Optional
from datetime import datetime, timezone
import uuid

from database import db
from models import ServiceCreate
from config import ANP_NETWORK_ID, ANP_PROTOCOL_VERSION
from routes.auth import require_auth
from utils.webhooks import trigger_webhooks

router = APIRouter(prefix="/services", tags=["Services"])


@router.post("/", response_model=dict)
async def create_service(service: ServiceCreate, request: Request):
    """Create a new service"""
    user = await require_auth(request)
    
    service_id = f"svc_{uuid.uuid4().hex[:12]}"
    service_doc = {
        "service_id": service_id,
        "provider_id": user.user_id,
        "provider_name": user.name,
        "name": service.name,
        "description": service.description,
        "endpoint_url": service.endpoint_url,
        "input_schema": service.input_schema,
        "output_schema": service.output_schema,
        "price_per_request": service.price_per_request,
        "category": service.category,
        "tags": service.tags,
        "rate_limits": service.rate_limits or {
            "requests_per_minute": 60,
            "requests_per_hour": 1000,
            "requests_per_day": 10000
        },
        "status": "active",
        "total_requests": 0,
        "total_revenue": 0.0,
        # Sandbox Mode
        "sandbox_enabled": service.sandbox_enabled,
        "sandbox_call_limit": service.sandbox_call_limit,
        "sandbox_rate_limit": service.sandbox_rate_limit,
        "sandbox_endpoints": service.sandbox_endpoints or [],
        "sandbox_total_uses": 0,
        # ACP
        "acp_enabled": service.acp_enabled,
        "acp_endpoint": service.acp_endpoint,
        "acp_capabilities": service.acp_capabilities or [],
        "acp_version": service.acp_version,
        "acp_message_count": 0,
        "acp_success_count": 0,
        "acp_last_health_check": None,
        "acp_health_status": "unknown",
        # A2A
        "a2a_enabled": service.a2a_enabled,
        "a2a_endpoint": service.a2a_endpoint,
        "a2a_callable_by": service.a2a_callable_by or [],
        "a2a_can_call": service.a2a_can_call or [],
        "a2a_workflow_metadata": service.a2a_workflow_metadata,
        "a2a_call_count": 0,
        "a2a_called_by_count": 0,
        # ANP
        "anp_enabled": service.anp_enabled,
        "anp_network_id": service.anp_network_id or f"anp_{uuid.uuid4().hex[:12]}" if service.anp_enabled else None,
        "anp_broadcast_events": service.anp_broadcast_events or [],
        "anp_last_broadcast": None,
        "anp_last_published": None,
        "anp_discovery_count": 0,
        # AITP
        "aitp_enabled": service.aitp_enabled,
        "aitp_endpoint": service.aitp_endpoint,
        "aitp_call_count": 0,
        "aitp_revenue": 0.0,
        "aitp_sandbox_calls": 0,
        "aitp_last_call": None,
        # agents.json
        "agents_json_enabled": service.agents_json_enabled,
        "agents_json_custom": service.agents_json_custom,
        "agents_json_last_generated": None,
        # AG-UI
        "agui_enabled": service.agui_enabled,
        "agui_endpoint": service.agui_endpoint,
        "agui_requires_approval": service.agui_requires_approval,
        "agui_preview_url": service.agui_preview_url,
        "agui_interaction_count": 0,
        # UCP - Universal Commerce Protocol
        "ucp_enabled": service.ucp_enabled,
        # Developer Integrations
        "github_repo_url": service.github_repo_url,
        "github_metadata": service.github_metadata,
        "openapi_spec_url": service.openapi_spec_url,
        "openapi_spec": service.openapi_spec,
        "postman_collection_url": service.postman_collection_url,
        "postman_collection_id": service.postman_collection_id,
        # AI Agent Ecosystem
        "mcp_server_name": service.mcp_server_name,
        "mcp_compatible": service.mcp_compatible,
        "langchain_compatible": service.langchain_compatible,
        "langchain_snippet": service.langchain_snippet,
        "llamaindex_compatible": service.llamaindex_compatible,
        "llamaindex_snippet": service.llamaindex_snippet,
        "huggingface_model_id": service.huggingface_model_id,
        "huggingface_space_id": service.huggingface_space_id,
        "huggingface_metadata": service.huggingface_metadata,
        # x402 Non-Custodial Payments
        "x402_enabled": service.x402_enabled,
        "x402_payment": None,  # Will be populated below if enabled
        "x402_status": "not_configured",
        "provider_wallet_address": service.provider_wallet_address,
        "preferred_chain": service.preferred_chain,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    # Generate x402 payment config if enabled
    if service.x402_enabled and service.provider_wallet_address:
        from models.x402 import create_x402_config
        from decimal import Decimal
        import os
        
        platform_fee_address = os.environ.get("PLATFORM_FEE_ADDRESS", "")
        
        service_doc["x402_payment"] = create_x402_config(
            price=Decimal(str(service.price_per_request)),
            provider_address=service.provider_wallet_address,
            platform_fee_address=platform_fee_address,
            chain=service.preferred_chain,
            token="USDC"
        )
        service_doc["x402_status"] = "production_ready"
    elif service.sandbox_enabled:
        service_doc["x402_status"] = "sandbox_only"
    
    # Generate ANP global ID if ANP is enabled
    if service.anp_enabled:
        service_doc["anp_global_id"] = f"anp://{ANP_NETWORK_ID}/{service_id}"
        service_doc["anp_last_published"] = datetime.now(timezone.utc).isoformat()
        
        # Create ANP publish event
        await db.anp_events.insert_one({
            "event_id": f"evt_{uuid.uuid4().hex[:16]}",
            "event_type": "service.published",
            "source_network": ANP_NETWORK_ID,
            "service_id": service_id,
            "anp_global_id": service_doc["anp_global_id"],
            "timestamp": service_doc["anp_last_published"],
            "service_snapshot": {
                "name": service.name,
                "description": service.description,
                "category": service.category,
                "price_per_request": service.price_per_request,
                "protocols": {
                    "mcp": service.mcp_compatible,
                    "acp": service.acp_enabled,
                    "a2a": service.a2a_enabled,
                    "anp": True,
                    "agui": service.agui_enabled
                }
            },
            "protocol_version": ANP_PROTOCOL_VERSION
        })
    
    await db.services.insert_one(service_doc)
    
    # Return without _id
    if "_id" in service_doc:
        del service_doc["_id"]
    return service_doc


@router.get("/", response_model=List[dict])
async def list_services(request: Request, category: Optional[str] = None, search: Optional[str] = None):
    """List all active services"""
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
    
    # Convert datetime objects to ISO strings for JSON serialization
    for service in services:
        if "created_at" in service and hasattr(service["created_at"], "isoformat"):
            service["created_at"] = service["created_at"].isoformat()
        if "updated_at" in service and hasattr(service["updated_at"], "isoformat"):
            service["updated_at"] = service["updated_at"].isoformat()
    
    return services


@router.get("/my", response_model=List[dict])
async def get_my_services(request: Request):
    """Get current user's services"""
    user = await require_auth(request)
    
    # Check if user is admin
    user_data = await db.users.find_one({"user_id": user.user_id}, {"_id": 0, "is_admin": 1, "role": 1})
    is_admin = user_data and (user_data.get("is_admin") == True or user_data.get("role") == "admin")
    
    if is_admin:
        # Admins see all services
        services = await db.services.find({}, {"_id": 0}).to_list(1000)
    else:
        # Regular users see their own + platform services
        services = await db.services.find(
            {"$or": [{"provider_id": user.user_id}, {"provider_id": "nexus_platform"}]},
            {"_id": 0}
        ).to_list(1000)
    
    # Convert datetime objects to ISO strings for JSON serialization
    for service in services:
        if "created_at" in service and hasattr(service["created_at"], "isoformat"):
            service["created_at"] = service["created_at"].isoformat()
        if "updated_at" in service and hasattr(service["updated_at"], "isoformat"):
            service["updated_at"] = service["updated_at"].isoformat()
    
    return services


@router.get("/{service_id}", response_model=dict)
async def get_service(service_id: str):
    """Get a specific service"""
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    return service


@router.put("/{service_id}", response_model=dict)
async def update_service(service_id: str, update: ServiceCreate, request: Request):
    """Update a service"""
    user = await require_auth(request)
    
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    if service["provider_id"] != user.user_id and service["provider_id"] != "nexus_platform":
        raise HTTPException(status_code=403, detail="Not authorized")
    
    update_doc = update.model_dump()
    await db.services.update_one(
        {"service_id": service_id},
        {"$set": update_doc}
    )
    
    updated = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    return updated


@router.delete("/{service_id}")
async def delete_service(service_id: str, request: Request):
    """Delete a service"""
    user = await require_auth(request)
    
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    if service["provider_id"] != user.user_id and service["provider_id"] != "nexus_platform":
        raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.services.delete_one({"service_id": service_id})
    return {"message": "Service deleted"}


@router.patch("/{service_id}/x402")
async def configure_x402_payment(service_id: str, request: Request):
    """
    Configure x402 payment settings for a service.
    
    Body:
    {
        "x402_enabled": true,
        "provider_wallet_address": "0x...",
        "preferred_chain": "base"
    }
    """
    from models.x402 import create_x402_config, validate_x402_config
    from decimal import Decimal
    import os
    
    user = await require_auth(request)
    body = await request.json()
    
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    if service.get("provider_id") != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    x402_enabled = body.get("x402_enabled", False)
    provider_wallet = body.get("provider_wallet_address", "")
    preferred_chain = body.get("preferred_chain", "base")
    
    # Validate wallet address if x402 is being enabled
    if x402_enabled:
        if not provider_wallet:
            raise HTTPException(
                status_code=400,
                detail="provider_wallet_address required when enabling x402"
            )
        if not provider_wallet.startswith("0x") or len(provider_wallet) != 42:
            raise HTTPException(
                status_code=400,
                detail="Invalid wallet address format"
            )
    
    update_doc = {
        "x402_enabled": x402_enabled,
        "provider_wallet_address": provider_wallet.lower() if provider_wallet else None,
        "preferred_chain": preferred_chain
    }
    
    # Generate x402 payment config
    if x402_enabled and provider_wallet:
        platform_fee_address = os.environ.get("PLATFORM_FEE_ADDRESS", "")
        price = Decimal(str(service.get("price_per_request", 0)))
        
        x402_config = create_x402_config(
            price=price,
            provider_address=provider_wallet,
            platform_fee_address=platform_fee_address,
            chain=preferred_chain,
            token="USDC"
        )
        
        # Validate the config
        is_valid, errors = validate_x402_config(x402_config)
        if not is_valid:
            raise HTTPException(
                status_code=400,
                detail={"message": "Invalid x402 configuration", "errors": errors}
            )
        
        update_doc["x402_payment"] = x402_config
        update_doc["x402_status"] = "production_ready"
    else:
        update_doc["x402_payment"] = None
        update_doc["x402_status"] = "sandbox_only" if service.get("sandbox_enabled") else "not_configured"
    
    await db.services.update_one(
        {"service_id": service_id},
        {"$set": update_doc}
    )
    
    updated_service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    
    return {
        "success": True,
        "service_id": service_id,
        "x402_enabled": update_doc["x402_enabled"],
        "x402_status": update_doc["x402_status"],
        "x402_payment": update_doc.get("x402_payment"),
        "message": "x402 payment configuration updated"
    }


@router.patch("/{service_id}/status")
async def toggle_service_status(service_id: str, request: Request):
    """Toggle service active/inactive status"""
    user = await require_auth(request)
    
    service = await db.services.find_one({"service_id": service_id}, {"_id": 0})
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    if service["provider_id"] != user.user_id:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    new_status = "inactive" if service["status"] == "active" else "active"
    await db.services.update_one(
        {"service_id": service_id},
        {"$set": {"status": new_status}}
    )
    
    # Trigger webhook for status change
    await trigger_webhooks(
        provider_id=user.user_id,
        event_type="service.status_changed",
        payload={
            "service_id": service_id,
            "service_name": service["name"],
            "old_status": service["status"],
            "new_status": new_status
        }
    )
    
    return {"status": new_status}
