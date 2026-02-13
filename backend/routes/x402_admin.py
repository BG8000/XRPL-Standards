"""
x402 Admin Routes - Payment Configuration Management

Admin endpoints for:
- Viewing service payment configurations
- Live transaction proofs display
- Suspending non-compliant services
- Fee enforcement monitoring
"""

from fastapi import APIRouter, HTTPException, Request, Query
from typing import Optional, List
from datetime import datetime, timezone, timedelta
from decimal import Decimal
import logging

from database import db
from routes.auth import require_auth
from services.x402_payment_verifier import (
    PLATFORM_FEE_ADDRESS,
    PLATFORM_FEE_PERCENT,
    SUPPORTED_CHAINS
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/admin/x402", tags=["Admin x402"])


async def require_admin(request: Request):
    """Verify user has admin privileges"""
    user = await require_auth(request)
    user_data = await db.users.find_one({"user_id": user.user_id}, {"_id": 0})
    if not user_data or user_data.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user


@router.get("/overview")
async def get_x402_overview(request: Request):
    """
    Get x402 payment system overview for admin dashboard.
    
    Returns:
    - Total services with x402 enabled
    - Total verified payments
    - Total revenue processed
    - Compliance statistics
    """
    await require_admin(request)
    
    # Count x402-enabled services
    x402_enabled = await db.services.count_documents({
        "$or": [
            {"x402_payment": {"$exists": True}},
            {"provider_wallet_address": {"$exists": True, "$ne": ""}}
        ]
    })
    
    # Count total services
    total_services = await db.services.count_documents({})
    
    # Get verified payments stats
    verified_payments = await db.verified_payments.count_documents({})
    
    # Aggregate payment volume
    pipeline = [
        {"$group": {
            "_id": None,
            "total_payments": {"$sum": 1},
            "unique_services": {"$addToSet": "$service_id"}
        }}
    ]
    payment_stats = await db.verified_payments.aggregate(pipeline).to_list(1)
    
    # Count services by x402 status
    production_ready = await db.services.count_documents({
        "x402_status": "production_ready"
    })
    sandbox_only = await db.services.count_documents({
        "x402_status": "sandbox_only"
    })
    not_configured = await db.services.count_documents({
        "x402_status": {"$in": [None, "not_configured"]}
    })
    
    # Count suspended services
    suspended = await db.services.count_documents({
        "x402_suspended": True
    })
    
    return {
        "system": {
            "protocol": "x402",
            "version": "1.0",
            "model": "non-custodial",
            "platform_fee_percent": str(PLATFORM_FEE_PERCENT),
            "platform_fee_address": PLATFORM_FEE_ADDRESS or "Not configured",
            "supported_chains": list(SUPPORTED_CHAINS.keys())
        },
        "services": {
            "total": total_services,
            "x402_enabled": x402_enabled,
            "production_ready": production_ready,
            "sandbox_only": sandbox_only,
            "not_configured": not_configured,
            "suspended": suspended
        },
        "payments": {
            "total_verified": verified_payments,
            "unique_services_paid": len(payment_stats[0]["unique_services"]) if payment_stats else 0
        }
    }


@router.get("/services")
async def list_x402_services(
    request: Request,
    status: Optional[str] = Query(None, description="Filter by x402_status"),
    suspended: Optional[bool] = Query(None, description="Filter by suspension status"),
    has_wallet: Optional[bool] = Query(None, description="Filter by wallet configuration"),
    limit: int = Query(50, ge=1, le=200),
    skip: int = Query(0, ge=0)
):
    """
    List services with x402 payment configuration details.
    
    Filters:
    - status: production_ready, sandbox_only, not_configured
    - suspended: true/false
    - has_wallet: true/false (has provider wallet configured)
    """
    await require_admin(request)
    
    query = {}
    
    if status:
        query["x402_status"] = status
    
    if suspended is not None:
        query["x402_suspended"] = suspended
    
    if has_wallet is not None:
        if has_wallet:
            query["provider_wallet_address"] = {"$exists": True, "$ne": ""}
        else:
            query["$or"] = [
                {"provider_wallet_address": {"$exists": False}},
                {"provider_wallet_address": ""}
            ]
    
    services = await db.services.find(
        query,
        {
            "_id": 0,
            "service_id": 1,
            "name": 1,
            "provider_id": 1,
            "status": 1,
            "pricing": 1,
            "price_per_request": 1,
            "provider_wallet_address": 1,
            "preferred_chain": 1,
            "x402_status": 1,
            "x402_payment": 1,
            "x402_suspended": 1,
            "x402_suspension_reason": 1,
            "x402_suspended_at": 1,
            "sandbox_enabled": 1,
            "created_at": 1
        }
    ).sort("created_at", -1).skip(skip).limit(limit).to_list(limit)
    
    total = await db.services.count_documents(query)
    
    # Enrich with payment verification counts
    for service in services:
        payment_count = await db.verified_payments.count_documents({
            "service_id": service["service_id"]
        })
        service["verified_payment_count"] = payment_count
        
        # Calculate compliance score
        compliance = calculate_compliance_score(service)
        service["compliance"] = compliance
    
    return {
        "services": services,
        "total": total,
        "limit": limit,
        "skip": skip,
        "filters": {
            "status": status,
            "suspended": suspended,
            "has_wallet": has_wallet
        }
    }


def calculate_compliance_score(service: dict) -> dict:
    """Calculate x402 compliance score for a service"""
    issues = []
    score = 100
    
    # Check wallet configuration
    if not service.get("provider_wallet_address"):
        issues.append("No provider wallet configured")
        score -= 40
    
    # Check pricing
    price = (
        service.get("price_per_request") or 
        service.get("pricing", {}).get("price_per_call") or 
        service.get("pricing", {}).get("price_per_request") or 
        0
    )
    if float(price) <= 0 and service.get("x402_status") == "production_ready":
        issues.append("Production service with zero price")
        score -= 30
    
    # Check x402 status
    if service.get("x402_status") == "not_configured":
        issues.append("x402 not configured")
        score -= 20
    
    # Check if suspended
    if service.get("x402_suspended"):
        issues.append("Service is suspended")
        score -= 50
    
    status = "compliant" if score >= 80 else "warning" if score >= 50 else "non_compliant"
    
    return {
        "score": max(0, score),
        "status": status,
        "issues": issues
    }


@router.get("/verified-payments")
async def list_verified_payments(
    request: Request,
    service_id: Optional[str] = Query(None),
    chain: Optional[str] = Query(None),
    days: int = Query(7, ge=1, le=90),
    limit: int = Query(50, ge=1, le=200),
    skip: int = Query(0, ge=0)
):
    """
    List verified payment proofs across all services.
    
    Returns transaction details with verification status.
    """
    await require_admin(request)
    
    query = {}
    
    if service_id:
        query["service_id"] = service_id
    
    if chain:
        query["chain"] = chain
    
    # Filter by date range
    start_date = datetime.now(timezone.utc) - timedelta(days=days)
    query["verified_at"] = {"$gte": start_date}
    
    payments = await db.verified_payments.find(
        query,
        {"_id": 0}
    ).sort("verified_at", -1).skip(skip).limit(limit).to_list(limit)
    
    # Convert datetime objects to ISO strings
    for payment in payments:
        if payment.get("verified_at"):
            if isinstance(payment["verified_at"], datetime):
                payment["verified_at"] = payment["verified_at"].isoformat()
    
    total = await db.verified_payments.count_documents(query)
    
    # Get chain distribution
    chain_pipeline = [
        {"$match": query},
        {"$group": {"_id": "$chain", "count": {"$sum": 1}}}
    ]
    chain_stats = await db.verified_payments.aggregate(chain_pipeline).to_list(10)
    
    return {
        "payments": payments,
        "total": total,
        "limit": limit,
        "skip": skip,
        "chain_distribution": {s["_id"]: s["count"] for s in chain_stats},
        "filters": {
            "service_id": service_id,
            "chain": chain,
            "days": days
        }
    }


@router.get("/verified-payments/live")
async def get_live_payments(
    request: Request,
    limit: int = Query(20, ge=1, le=50)
):
    """
    Get the most recent verified payments for live display.
    
    Optimized for real-time dashboard updates.
    """
    await require_admin(request)
    
    payments = await db.verified_payments.find(
        {},
        {"_id": 0}
    ).sort("verified_at", -1).limit(limit).to_list(limit)
    
    # Enrich with service names
    for payment in payments:
        service = await db.services.find_one(
            {"service_id": payment.get("service_id")},
            {"_id": 0, "name": 1}
        )
        payment["service_name"] = service.get("name") if service else "Unknown"
        
        if payment.get("verified_at"):
            if isinstance(payment["verified_at"], datetime):
                payment["verified_at"] = payment["verified_at"].isoformat()
    
    return {
        "payments": payments,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@router.get("/service/{service_id}/payments")
async def get_service_payment_history(
    service_id: str,
    request: Request,
    limit: int = Query(50, ge=1, le=200)
):
    """
    Get payment history for a specific service.
    """
    await require_admin(request)
    
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    payments = await db.verified_payments.find(
        {"service_id": service_id},
        {"_id": 0}
    ).sort("verified_at", -1).limit(limit).to_list(limit)
    
    for payment in payments:
        if payment.get("verified_at") and isinstance(payment["verified_at"], datetime):
            payment["verified_at"] = payment["verified_at"].isoformat()
    
    # Calculate totals
    total_payments = len(payments)
    
    return {
        "service_id": service_id,
        "service_name": service.get("name"),
        "x402_config": service.get("x402_payment"),
        "provider_wallet": service.get("provider_wallet_address"),
        "x402_status": service.get("x402_status", "not_configured"),
        "payments": payments,
        "total_payments": total_payments
    }


@router.post("/service/{service_id}/suspend")
async def suspend_service(
    service_id: str,
    request: Request
):
    """
    Suspend a service from x402 payment processing.
    
    Used for non-compliant services or fee bypass attempts.
    """
    admin = await require_admin(request)
    
    body = await request.json()
    reason = body.get("reason", "Administrative suspension")
    
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0, "name": 1, "x402_suspended": 1}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    if service.get("x402_suspended"):
        raise HTTPException(status_code=400, detail="Service is already suspended")
    
    now = datetime.now(timezone.utc).isoformat()
    
    await db.services.update_one(
        {"service_id": service_id},
        {
            "$set": {
                "x402_suspended": True,
                "x402_suspension_reason": reason,
                "x402_suspended_at": now,
                "x402_suspended_by": admin.user_id
            }
        }
    )
    
    # Log the suspension
    await db.x402_admin_logs.insert_one({
        "action": "service_suspended",
        "service_id": service_id,
        "service_name": service.get("name"),
        "reason": reason,
        "admin_id": admin.user_id,
        "timestamp": now
    })
    
    logger.info(f"Service {service_id} suspended by admin {admin.user_id}: {reason}")
    
    return {
        "success": True,
        "service_id": service_id,
        "action": "suspended",
        "reason": reason,
        "suspended_at": now,
        "suspended_by": admin.user_id
    }


@router.post("/service/{service_id}/reinstate")
async def reinstate_service(
    service_id: str,
    request: Request
):
    """
    Reinstate a previously suspended service.
    """
    admin = await require_admin(request)
    
    body = await request.json()
    notes = body.get("notes", "")
    
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0, "name": 1, "x402_suspended": 1}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    if not service.get("x402_suspended"):
        raise HTTPException(status_code=400, detail="Service is not suspended")
    
    now = datetime.now(timezone.utc).isoformat()
    
    await db.services.update_one(
        {"service_id": service_id},
        {
            "$set": {
                "x402_suspended": False,
                "x402_reinstated_at": now,
                "x402_reinstated_by": admin.user_id,
                "x402_reinstatement_notes": notes
            },
            "$unset": {
                "x402_suspension_reason": "",
                "x402_suspended_at": "",
                "x402_suspended_by": ""
            }
        }
    )
    
    # Log the reinstatement
    await db.x402_admin_logs.insert_one({
        "action": "service_reinstated",
        "service_id": service_id,
        "service_name": service.get("name"),
        "notes": notes,
        "admin_id": admin.user_id,
        "timestamp": now
    })
    
    logger.info(f"Service {service_id} reinstated by admin {admin.user_id}")
    
    return {
        "success": True,
        "service_id": service_id,
        "action": "reinstated",
        "notes": notes,
        "reinstated_at": now,
        "reinstated_by": admin.user_id
    }


@router.get("/compliance-report")
async def get_compliance_report(request: Request):
    """
    Generate a compliance report for all x402-enabled services.
    
    Shows:
    - Services without proper wallet configuration
    - Services with fee issues
    - Suspended services
    - Overall compliance metrics
    """
    await require_admin(request)
    
    # Get all services
    services = await db.services.find(
        {},
        {
            "_id": 0,
            "service_id": 1,
            "name": 1,
            "provider_wallet_address": 1,
            "x402_status": 1,
            "x402_suspended": 1,
            "price_per_request": 1,
            "pricing": 1
        }
    ).to_list(1000)
    
    compliant = []
    warnings = []
    non_compliant = []
    
    for service in services:
        compliance = calculate_compliance_score(service)
        service["compliance"] = compliance
        
        if compliance["status"] == "compliant":
            compliant.append(service)
        elif compliance["status"] == "warning":
            warnings.append(service)
        else:
            non_compliant.append(service)
    
    return {
        "summary": {
            "total_services": len(services),
            "compliant": len(compliant),
            "warnings": len(warnings),
            "non_compliant": len(non_compliant),
            "compliance_rate": round(len(compliant) / len(services) * 100, 1) if services else 0
        },
        "compliant_services": compliant[:10],
        "warning_services": warnings,
        "non_compliant_services": non_compliant,
        "generated_at": datetime.now(timezone.utc).isoformat()
    }


@router.get("/admin-logs")
async def get_admin_logs(
    request: Request,
    action: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200)
):
    """
    Get x402 admin action logs.
    """
    await require_admin(request)
    
    query = {}
    if action:
        query["action"] = action
    
    logs = await db.x402_admin_logs.find(
        query,
        {"_id": 0}
    ).sort("timestamp", -1).limit(limit).to_list(limit)
    
    return {
        "logs": logs,
        "total": len(logs)
    }
