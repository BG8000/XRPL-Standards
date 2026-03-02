"""
Unified Payment Verification Module
Supports Masumi (Cardano) escrowed payments and sandbox mode.

Flow for Masumi:
1. Agent calls POST /api/masumi/create-payment -> gets payment_id
2. Agent locks funds in escrow via Masumi purchase API
3. Agent calls service with X-Payment-Proof: {payment_id}
4. This module verifies on-chain FundsLocked status
5. Service executes
6. Auto-submits result hash to release escrow
"""
import os
import logging
import hashlib
from typing import Optional
from datetime import datetime, timezone
from motor.motor_asyncio import AsyncIOMotorClient

logger = logging.getLogger(__name__)

MONGO_URL = os.environ.get("MONGO_URL")
DB_NAME = os.environ.get("DB_NAME", "nexus_db")
client = AsyncIOMotorClient(MONGO_URL)
db = client[DB_NAME]

MASUMI_API_URL = os.environ.get("MASUMI_API_URL", "")
MASUMI_API_KEY = os.environ.get("MASUMI_API_KEY", "")
MASUMI_NETWORK = os.environ.get("MASUMI_NETWORK", "Preprod")


async def verify_payment(tx_hash: Optional[str], service_name: str) -> bool:
    """
    Unified payment verification.
    Accepts:
      - "sandbox_test" or "sandbox_*" -> sandbox mode (always passes)
      - Long hex string (>100 chars) -> Masumi blockchain identifier
    """
    if not tx_hash:
        return False

    # Sandbox mode
    if tx_hash.startswith("sandbox_"):
        return True

    # Masumi payment (long blockchain identifier)
    if len(tx_hash) > 100 and all(c in '0123456789abcdef' for c in tx_hash.lower()):
        return await _verify_masumi(tx_hash, service_name)

    return False


async def _verify_masumi(payment_id: str, service_name: str) -> bool:
    """
    Verify a Masumi payment by checking on-chain status.
    Payment must have FundsLocked state to be accepted.
    """
    # Check if already used
    existing = await db.verified_payments.find_one({"tx_hash": payment_id})
    if existing:
        logger.warning(f"Masumi payment already used: {payment_id[:40]}...")
        return False

    # Check local DB first
    local_payment = await db.masumi_payments.find_one(
        {"payment_id": payment_id},
        {"_id": 0}
    )

    # Check on-chain status via Masumi API
    on_chain_state = None
    if MASUMI_API_KEY:
        try:
            import aiohttp
            headers = {"token": MASUMI_API_KEY, "Content-Type": "application/json"}
            async with aiohttp.ClientSession() as session:
                async with session.get(
                    f"{MASUMI_API_URL}/payment/",
                    headers=headers,
                    params={"network": MASUMI_NETWORK, "limit": 50}
                ) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        for p in data.get("data", {}).get("Payments", []):
                            if p.get("blockchainIdentifier") == payment_id:
                                on_chain_state = p.get("onChainState")
                                break
        except Exception as e:
            logger.error(f"Masumi API check failed: {e}")

    # Accept if funds are locked or result already submitted
    valid_states = {"FundsLocked", "ResultSubmitted"}
    if on_chain_state in valid_states:
        await db.verified_payments.insert_one({
            "tx_hash": payment_id,
            "service_name": service_name,
            "verified_at": datetime.now(timezone.utc),
            "status": "verified",
            "payment_type": "masumi",
            "on_chain_state": on_chain_state
        })

        if local_payment:
            await db.masumi_payments.update_one(
                {"payment_id": payment_id},
                {"$set": {
                    "status": "funds_locked" if on_chain_state == "FundsLocked" else "result_submitted",
                    "on_chain_state": on_chain_state,
                    "service_executed": service_name,
                    "executed_at": datetime.now(timezone.utc).isoformat()
                }}
            )
        return True

    # Also check local DB status as fallback
    if local_payment and local_payment.get("status") in ("funds_locked", "result_submitted"):
        await db.verified_payments.insert_one({
            "tx_hash": payment_id,
            "service_name": service_name,
            "verified_at": datetime.now(timezone.utc),
            "status": "verified",
            "payment_type": "masumi",
            "on_chain_state": local_payment.get("status")
        })

        await db.masumi_payments.update_one(
            {"payment_id": payment_id},
            {"$set": {
                "service_executed": service_name,
                "executed_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        return True

    logger.warning(f"Masumi payment not in valid state. On-chain: {on_chain_state}, Local: {local_payment}")
    return False


async def complete_masumi_payment(payment_id: str, service_result: str) -> bool:
    """
    After service execution, submit result hash to release escrow.
    Called automatically after a service successfully processes a request.
    """
    if not MASUMI_API_KEY or len(payment_id) < 100:
        return False

    try:
        import aiohttp
        result_hash = hashlib.sha256(service_result.encode()).hexdigest()
        headers = {"token": MASUMI_API_KEY, "Content-Type": "application/json"}

        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{MASUMI_API_URL}/payment/submit-result/",
                headers=headers,
                json={
                    "network": MASUMI_NETWORK,
                    "blockchainIdentifier": payment_id,
                    "submitResultHash": result_hash
                }
            ) as resp:
                data = await resp.json()
                if data.get("status") == "success":
                    logger.info(f"Masumi escrow release initiated for {payment_id[:40]}...")
                    await db.masumi_payments.update_one(
                        {"payment_id": payment_id},
                        {"$set": {
                            "result_hash": result_hash,
                            "result_submitted_at": datetime.now(timezone.utc).isoformat(),
                            "status": "completed",
                            "on_chain_state": "ResultSubmitted"
                        }}
                    )
                    await db.verified_payments.update_one(
                        {"tx_hash": payment_id},
                        {"$set": {
                            "on_chain_state": "ResultSubmitted",
                            "result_submitted_at": datetime.now(timezone.utc).isoformat()
                        }}
                    )
                    return True
                else:
                    logger.error(f"Masumi result submission failed: {data}")
                    return False
    except Exception as e:
        logger.error(f"Failed to complete Masumi payment: {e}")
        return False
