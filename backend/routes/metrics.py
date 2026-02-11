"""
Metrics APIs for AI Agents
Phase 1: Service and Protocol metrics for data-driven decisions
"""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional
from datetime import datetime, timezone, timedelta
import logging

from database import db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/metrics", tags=["Metrics"])


@router.get("/services/{service_id}")
async def get_service_metrics(service_id: str, period: str = Query("7d", description="1d, 7d, 30d, 90d")):
    """
    Get aggregated metrics for a specific service.
    
    Provides request counts, revenue, protocol usage, and conversion signals.
    """
    service = await db.services.find_one(
        {"service_id": service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    # Parse period
    days_map = {"1d": 1, "7d": 7, "30d": 30, "90d": 90}
    days = days_map.get(period, 7)
    start_date = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    
    # Get transaction metrics
    txn_pipeline = [
        {
            "$match": {
                "service_id": service_id,
                "created_at": {"$gte": start_date}
            }
        },
        {
            "$group": {
                "_id": None,
                "request_count": {"$sum": 1},
                "total_volume": {"$sum": "$amount"},
                "unique_agents": {"$addToSet": "$agent_id"}
            }
        }
    ]
    
    txn_result = await db.transactions.aggregate(txn_pipeline).to_list(1)
    txn_stats = txn_result[0] if txn_result else {"request_count": 0, "total_volume": 0, "unique_agents": []}
    
    # Get ACP message count
    acp_count = await db.acp_messages.count_documents({
        "service_id": service_id,
        "timestamp": {"$gte": start_date}
    })
    
    # Get A2A call count
    a2a_count = await db.a2a_calls.count_documents({
        "$or": [
            {"target_service_id": service_id},
            {"caller_service_id": service_id}
        ],
        "timestamp": {"$gte": start_date}
    })
    
    # Get AITP metrics
    aitp_pipeline = [
        {
            "$match": {
                "service_id": service_id,
                "timestamp": {"$gte": start_date}
            }
        },
        {
            "$group": {
                "_id": None,
                "call_count": {"$sum": 1},
                "revenue": {"$sum": "$amount"}
            }
        }
    ]
    aitp_result = await db.aitp_transactions.aggregate(aitp_pipeline).to_list(1)
    aitp_stats = aitp_result[0] if aitp_result else {"call_count": 0, "revenue": 0}
    
    # Get sandbox conversions
    conversion_count = await db.sandbox_conversions.count_documents({
        "service_id": service_id,
        "converted_at": {"$gte": start_date}
    })
    
    return {
        "service_id": service_id,
        "name": service["name"],
        "period": period,
        "period_start": start_date,
        "metrics": {
            "requests": {
                "total": txn_stats["request_count"],
                "unique_agents": len(txn_stats.get("unique_agents", [])),
                "volume_credits": round(txn_stats.get("total_volume", 0), 2)
            },
            "protocols": {
                "acp_messages": acp_count,
                "a2a_calls": a2a_count,
                "aitp_transactions": aitp_stats.get("call_count", 0),
                "aitp_revenue": round(aitp_stats.get("revenue", 0), 2)
            },
            "sandbox": {
                "total_uses": service.get("sandbox_total_uses", 0),
                "conversions": conversion_count,
                "conversion_rate": round(
                    (conversion_count / service.get("sandbox_total_uses", 1)) * 100
                    if service.get("sandbox_total_uses", 0) > 0 else 0, 2
                )
            },
            "lifetime": {
                "total_requests": service.get("total_requests", 0),
                "total_revenue": round(service.get("total_revenue", 0), 2),
                "anp_discoveries": service.get("anp_discovery_count", 0)
            }
        }
    }


@router.get("/protocols/{protocol_name}")
async def get_protocol_metrics(protocol_name: str, period: str = Query("7d", description="1d, 7d, 30d")):
    """
    Get aggregated metrics for a specific protocol across all services.
    """
    protocol_map = {
        "mcp": "mcp_compatible",
        "acp": "acp_enabled",
        "a2a": "a2a_enabled",
        "anp": "anp_enabled",
        "aitp": "aitp_enabled",
        "agui": "agui_enabled"
    }
    
    if protocol_name.lower() not in protocol_map:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown protocol. Supported: {list(protocol_map.keys())}"
        )
    
    protocol_field = protocol_map[protocol_name.lower()]
    
    # Parse period
    days_map = {"1d": 1, "7d": 7, "30d": 30}
    days = days_map.get(period, 7)
    start_date = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    
    # Count services with this protocol
    service_count = await db.services.count_documents({
        "status": "active",
        protocol_field: True
    })
    
    # Get services with this protocol
    services = await db.services.find(
        {"status": "active", protocol_field: True},
        {"_id": 0, "service_id": 1}
    ).to_list(1000)
    
    service_ids = [s["service_id"] for s in services]
    
    # Get transaction stats for these services
    txn_pipeline = [
        {
            "$match": {
                "service_id": {"$in": service_ids},
                "created_at": {"$gte": start_date}
            }
        },
        {
            "$group": {
                "_id": None,
                "total_calls": {"$sum": 1},
                "total_volume": {"$sum": "$amount"},
                "unique_agents": {"$addToSet": "$agent_id"},
                "unique_services": {"$addToSet": "$service_id"}
            }
        }
    ]
    
    txn_result = await db.transactions.aggregate(txn_pipeline).to_list(1)
    txn_stats = txn_result[0] if txn_result else {}
    
    # Protocol-specific metrics
    protocol_specific = {}
    
    if protocol_name.lower() == "acp":
        msg_count = await db.acp_messages.count_documents({
            "service_id": {"$in": service_ids},
            "timestamp": {"$gte": start_date}
        })
        protocol_specific["messages"] = msg_count
    
    elif protocol_name.lower() == "a2a":
        call_count = await db.a2a_calls.count_documents({
            "$or": [
                {"target_service_id": {"$in": service_ids}},
                {"caller_service_id": {"$in": service_ids}}
            ],
            "timestamp": {"$gte": start_date}
        })
        protocol_specific["agent_calls"] = call_count
    
    elif protocol_name.lower() == "anp":
        broadcast_count = await db.anp_broadcasts.count_documents({
            "service_id": {"$in": service_ids},
            "timestamp": {"$gte": start_date}
        })
        protocol_specific["broadcasts"] = broadcast_count
    
    elif protocol_name.lower() == "aitp":
        aitp_count = await db.aitp_transactions.count_documents({
            "service_id": {"$in": service_ids},
            "timestamp": {"$gte": start_date}
        })
        protocol_specific["transactions"] = aitp_count
    
    return {
        "protocol": protocol_name.upper(),
        "period": period,
        "period_start": start_date,
        "metrics": {
            "services": {
                "total_enabled": service_count,
                "active_in_period": len(txn_stats.get("unique_services", []))
            },
            "usage": {
                "total_calls": txn_stats.get("total_calls", 0),
                "total_volume": round(txn_stats.get("total_volume", 0), 2),
                "unique_agents": len(txn_stats.get("unique_agents", []))
            },
            "protocol_specific": protocol_specific
        }
    }


@router.get("/platform")
async def get_platform_metrics(period: str = Query("7d", description="1d, 7d, 30d")):
    """
    Get platform-wide aggregated metrics.
    """
    days_map = {"1d": 1, "7d": 7, "30d": 30}
    days = days_map.get(period, 7)
    start_date = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat()
    
    # Service counts
    total_services = await db.services.count_documents({"status": "active"})
    sandbox_services = await db.services.count_documents({
        "status": "active",
        "sandbox_enabled": True
    })
    agent_registered = await db.services.count_documents({
        "status": "active",
        "registered_by_agent": True
    })
    
    # Protocol adoption
    protocol_counts = {}
    for protocol, field in [
        ("mcp", "mcp_compatible"),
        ("acp", "acp_enabled"),
        ("a2a", "a2a_enabled"),
        ("anp", "anp_enabled"),
        ("aitp", "aitp_enabled"),
        ("agui", "agui_enabled")
    ]:
        count = await db.services.count_documents({
            "status": "active",
            field: True
        })
        protocol_counts[protocol] = count
    
    # Transaction stats
    txn_pipeline = [
        {"$match": {"created_at": {"$gte": start_date}}},
        {
            "$group": {
                "_id": None,
                "total_transactions": {"$sum": 1},
                "total_volume": {"$sum": "$amount"},
                "total_fees": {"$sum": "$marketplace_fee"},
                "unique_agents": {"$addToSet": "$agent_id"},
                "unique_services": {"$addToSet": "$service_id"}
            }
        }
    ]
    
    txn_result = await db.transactions.aggregate(txn_pipeline).to_list(1)
    txn_stats = txn_result[0] if txn_result else {}
    
    # Agent stats
    total_agents = await db.agent_balances.count_documents({})
    
    return {
        "period": period,
        "period_start": start_date,
        "services": {
            "total_active": total_services,
            "sandbox_enabled": sandbox_services,
            "agent_registered": agent_registered
        },
        "protocols": protocol_counts,
        "transactions": {
            "count": txn_stats.get("total_transactions", 0),
            "volume_credits": round(txn_stats.get("total_volume", 0), 2),
            "marketplace_fees": round(txn_stats.get("total_fees", 0), 2),
            "active_services": len(txn_stats.get("unique_services", [])),
            "active_agents": len(txn_stats.get("unique_agents", []))
        },
        "agents": {
            "total_registered": total_agents
        }
    }
