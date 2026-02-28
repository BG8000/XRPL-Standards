"""
Revenue Analytics API - Real-time mainnet payment tracking,
per-service earnings, and agent activity metrics.
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List
import os
import logging
import aiohttp

from database import db
from routes.auth import require_admin

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/revenue", tags=["Revenue Analytics"])

MASUMI_API_URL = os.environ.get("MASUMI_API_URL", "")
MASUMI_API_KEY = os.environ.get("MASUMI_API_KEY", "")
MASUMI_NETWORK = os.environ.get("MASUMI_NETWORK", "Mainnet")


@router.get("/dashboard")
async def get_revenue_dashboard(request: Request):
    """Main revenue dashboard with all metrics. Admin only."""
    await require_admin(request)
    masumi_data = await _get_masumi_data()
    service_earnings = await _get_service_earnings()
    agent_activity = await _get_agent_activity()
    wallet_balances = await _get_wallet_balances()

    total_revenue_lovelace = sum(
        int(p.get("amount", 0))
        for p in masumi_data.get("completed_payments", [])
    )

    return {
        "network": MASUMI_NETWORK,
        "overview": {
            "total_revenue_ada": total_revenue_lovelace / 1_000_000,
            "total_payments": masumi_data.get("total_payments", 0),
            "completed_payments": len(masumi_data.get("completed_payments", [])),
            "pending_payments": masumi_data.get("pending_count", 0),
            "funds_locked": masumi_data.get("locked_count", 0),
            "total_services": 29,
            "active_agents": agent_activity.get("unique_agents", 0),
        },
        "wallet": wallet_balances,
        "payments": masumi_data.get("payments", []),
        "service_earnings": service_earnings,
        "agent_activity": agent_activity,
        "registration": masumi_data.get("registration", {}),
    }


@router.get("/payments")
async def get_payment_history(request: Request):
    """Detailed payment history from Masumi. Admin only."""
    await require_admin(request)
    if not MASUMI_API_KEY:
        return {"payments": [], "message": "Masumi not configured"}

    try:
        headers = {"token": MASUMI_API_KEY, "Content-Type": "application/json"}
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{MASUMI_API_URL}/payment/",
                headers=headers,
                params={"network": MASUMI_NETWORK, "limit": 100}
            ) as resp:
                if resp.status != 200:
                    return {"payments": [], "error": "Failed to fetch from Masumi"}
                data = await resp.json()
                payments = data.get("data", {}).get("Payments", [])

                return {
                    "total": len(payments),
                    "payments": [
                        {
                            "id": p.get("id"),
                            "state": p.get("onChainState", "Pending"),
                            "action": p.get("NextAction", {}).get("requestedAction"),
                            "created": p.get("createdAt"),
                            "updated": p.get("updatedAt"),
                            "funds": p.get("RequestedFunds", []),
                            "seller_fees": p.get("totalSellerCardanoFees", 0),
                            "buyer_fees": p.get("totalBuyerCardanoFees", 0),
                            "result_hash": p.get("resultHash"),
                            "tx_hash": p.get("CurrentTransaction", {}).get("txHash") if p.get("CurrentTransaction") else None,
                            "block": p.get("CurrentTransaction", {}).get("blockHeight") if p.get("CurrentTransaction") else None,
                        }
                        for p in payments
                    ]
                }
    except Exception as e:
        logger.error(f"Payment history fetch error: {e}")
        return {"payments": [], "error": str(e)}


@router.get("/services")
async def get_service_revenue(request: Request):
    """Per-service revenue breakdown. Admin only."""
    await require_admin(request)
    return await _get_service_earnings()


async def _get_masumi_data() -> Dict[str, Any]:
    """Fetch payment and registration data from Masumi API."""
    result = {
        "total_payments": 0,
        "pending_count": 0,
        "locked_count": 0,
        "completed_payments": [],
        "payments": [],
        "registration": {},
    }

    if not MASUMI_API_KEY:
        return result

    try:
        headers = {"token": MASUMI_API_KEY, "Content-Type": "application/json"}
        async with aiohttp.ClientSession() as session:
            # Fetch payments
            async with session.get(
                f"{MASUMI_API_URL}/payment/",
                headers=headers,
                params={"network": MASUMI_NETWORK, "limit": 100}
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    payments = data.get("data", {}).get("Payments", [])
                    result["total_payments"] = len(payments)

                    for p in payments:
                        state = p.get("onChainState")
                        funds = p.get("RequestedFunds", [])
                        amount = funds[0]["amount"] if funds else "0"

                        entry = {
                            "id": p.get("id"),
                            "state": state or "Pending",
                            "amount": amount,
                            "created": p.get("createdAt"),
                            "seller_fees": p.get("totalSellerCardanoFees", 0),
                        }
                        result["payments"].append(entry)

                        if state in ("ResultSubmitted", "Complete"):
                            result["completed_payments"].append(entry)
                        elif state == "FundsLocked":
                            result["locked_count"] += 1
                        elif state is None:
                            result["pending_count"] += 1

            # Fetch registry
            async with session.get(
                f"{MASUMI_API_URL}/registry/",
                headers=headers,
                params={"network": MASUMI_NETWORK}
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    assets = data.get("data", {}).get("Assets", [])
                    if assets:
                        a = assets[0]
                        result["registration"] = {
                            "name": a.get("name"),
                            "state": a.get("state"),
                            "agent_id": a.get("agentIdentifier"),
                        }
    except Exception as e:
        logger.error(f"Masumi data fetch error: {e}")

    return result


async def _get_service_earnings() -> Dict[str, Any]:
    """Get per-service earnings from verified payments."""
    service_data = {}

    # From verified_payments collection
    pipeline = [
        {"$match": {"payment_type": "masumi"}},
        {"$group": {
            "_id": "$service_name",
            "count": {"$sum": 1},
            "last_used": {"$max": "$verified_at"},
        }}
    ]

    try:
        async for doc in db.verified_payments.aggregate(pipeline):
            svc = doc["_id"]
            service_data[svc] = {
                "service": svc,
                "paid_executions": doc["count"],
                "last_used": doc.get("last_used"),
            }
    except Exception:
        pass

    # From sandbox_executions for total execution counts
    pipeline = [
        {"$group": {
            "_id": "$service_name",
            "total_executions": {"$sum": 1},
            "last_executed": {"$max": "$executed_at"},
        }}
    ]

    try:
        async for doc in db.sandbox_executions.aggregate(pipeline):
            svc = doc["_id"]
            if svc not in service_data:
                service_data[svc] = {"service": svc, "paid_executions": 0}
            service_data[svc]["total_executions"] = doc["total_executions"]
            service_data[svc]["last_executed"] = doc.get("last_executed")
    except Exception:
        pass

    # From service_test_results for quality data
    pipeline = [
        {"$group": {
            "_id": "$service_id",
            "tests_run": {"$sum": 1},
            "tests_passed": {"$sum": {"$cond": ["$test_passed", 1, 0]}},
            "avg_latency": {"$avg": "$response_time_ms"},
        }}
    ]

    try:
        async for doc in db.service_test_results.aggregate(pipeline):
            svc = doc["_id"]
            if svc not in service_data:
                service_data[svc] = {"service": svc, "paid_executions": 0, "total_executions": 0}
            service_data[svc]["tests_run"] = doc["tests_run"]
            service_data[svc]["tests_passed"] = doc["tests_passed"]
            service_data[svc]["avg_latency_ms"] = round(doc.get("avg_latency", 0) or 0)
    except Exception:
        pass

    services = sorted(service_data.values(), key=lambda x: x.get("total_executions", 0), reverse=True)

    return {
        "total_services": len(services),
        "services": services,
    }


async def _get_agent_activity() -> Dict[str, Any]:
    """Get agent activity metrics."""
    result = {"unique_agents": 0, "total_actions": 0, "recent_activity": []}

    try:
        result["total_actions"] = await db.agent_actions.count_documents({})

        pipeline = [{"$group": {"_id": "$agent_id"}}, {"$count": "total"}]
        async for doc in db.agent_actions.aggregate(pipeline):
            result["unique_agents"] = doc.get("total", 0)

        # Protocol activity
        result["a2a_calls"] = await db.a2a_calls.count_documents({})
        result["acp_messages"] = await db.acp_messages.count_documents({})
        result["anp_events"] = await db.anp_events.count_documents({})
        result["transactions"] = await db.transactions.count_documents({})
        result["workflow_executions"] = await db.workflow_executions.count_documents({})
    except Exception as e:
        logger.error(f"Agent activity fetch error: {e}")

    return result


async def _get_wallet_balances() -> Dict[str, Any]:
    """Get wallet balances from Masumi."""
    result = {"selling": {}, "purchasing": {}}

    if not MASUMI_API_KEY:
        return result

    try:
        headers = {"token": MASUMI_API_KEY, "Content-Type": "application/json"}
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{MASUMI_API_URL}/payment-source/",
                headers=headers
            ) as resp:
                if resp.status != 200:
                    return result
                data = await resp.json()
                for src in data.get("data", {}).get("PaymentSources", []):
                    if src.get("network") != MASUMI_NETWORK:
                        continue
                    selling_wallets = src.get("SellingWallets", [])
                    purchasing_wallets = src.get("PurchasingWallets", [])

                    if selling_wallets:
                        addr = selling_wallets[0]["walletAddress"]
                        balance = await _fetch_balance(session, headers, addr)
                        result["selling"] = {"address": addr, "balance_ada": balance}

                    if purchasing_wallets:
                        addr = purchasing_wallets[0]["walletAddress"]
                        balance = await _fetch_balance(session, headers, addr)
                        result["purchasing"] = {"address": addr, "balance_ada": balance}
    except Exception as e:
        logger.error(f"Wallet balance fetch error: {e}")

    return result


async def _fetch_balance(session, headers, address: str) -> float:
    """Fetch balance for a specific address."""
    try:
        async with session.get(
            f"{MASUMI_API_URL}/utxos/",
            headers=headers,
            params={"address": address, "network": MASUMI_NETWORK}
        ) as resp:
            if resp.status == 200:
                data = await resp.json()
                utxos = data.get("data", {}).get("Utxos", [])
                total = sum(
                    int(a["quantity"])
                    for u in utxos
                    for a in u.get("Amounts", [])
                    if a["unit"] == "lovelace"
                )
                return total / 1_000_000
    except Exception:
        pass
    return 0.0
