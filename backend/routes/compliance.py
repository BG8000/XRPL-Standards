"""
OFAC Compliance Screening API Routes

Provides endpoints for address screening and compliance checking.
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, timezone

from services.ofac_screening import ofac_service, check_address, screen_payment, get_screening_status

router = APIRouter(prefix="/compliance", tags=["Compliance"])


class AddressCheckRequest(BaseModel):
    address: str = Field(..., description="Cryptocurrency address to check")


class TransactionScreenRequest(BaseModel):
    from_address: str = Field(..., description="Sender address")
    to_address: str = Field(..., description="Receiver address")
    tx_hash: Optional[str] = Field(None, description="Transaction hash (optional)")


class BulkCheckRequest(BaseModel):
    addresses: List[str] = Field(..., description="List of addresses to check", max_items=100)


@router.get("/status")
async def get_compliance_status():
    """
    Get OFAC screening service status.
    
    Returns information about the sanctions list, update status, and screening statistics.
    """
    status = await get_screening_status()
    return {
        "service": "OFAC Compliance Screening",
        "provider": "US Treasury OFAC SDN List",
        "status": "operational" if status["initialized"] else "initializing",
        **status
    }


@router.post("/check-address")
async def check_single_address(request: AddressCheckRequest):
    """
    Check if a single address is on the OFAC sanctions list.
    
    Returns screening result with sanctioned status and action.
    """
    if not request.address or len(request.address) < 10:
        raise HTTPException(status_code=400, detail="Invalid address format")
    
    result = await check_address(request.address)
    return result


@router.post("/screen-transaction")
async def screen_transaction(request: TransactionScreenRequest):
    """
    Screen a transaction by checking both sender and receiver addresses.
    
    Returns comprehensive screening result for the transaction.
    """
    if not request.from_address or not request.to_address:
        raise HTTPException(status_code=400, detail="Both from_address and to_address are required")
    
    result = await screen_payment(
        from_addr=request.from_address,
        to_addr=request.to_address,
        tx_hash=request.tx_hash
    )
    return result


@router.post("/bulk-check")
async def bulk_check_addresses(request: BulkCheckRequest):
    """
    Check multiple addresses against the OFAC sanctions list.
    
    Maximum 100 addresses per request.
    """
    if not request.addresses:
        raise HTTPException(status_code=400, detail="No addresses provided")
    
    if len(request.addresses) > 100:
        raise HTTPException(status_code=400, detail="Maximum 100 addresses per request")
    
    results = []
    sanctioned_count = 0
    
    for addr in request.addresses:
        result = await check_address(addr)
        results.append(result)
        if result["sanctioned"]:
            sanctioned_count += 1
    
    return {
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "total_checked": len(results),
        "sanctioned_count": sanctioned_count,
        "clean_count": len(results) - sanctioned_count,
        "results": results
    }


@router.post("/refresh")
async def refresh_sanctions_list():
    """
    Force refresh the OFAC sanctions list from source.
    
    Use this to update the list immediately rather than waiting for automatic refresh.
    """
    result = await ofac_service.refresh()
    return {
        "message": "OFAC sanctions list refreshed",
        **result
    }


@router.get("/test")
async def test_screening():
    """
    Test the screening service with known sanctioned and clean addresses.
    
    Returns test results for verification.
    """
    # Known Tornado Cash address (sanctioned)
    sanctioned_addr = "0x8589427373d6d84e98730d7795d8f6f8731fda16"
    # Random clean address
    clean_addr = "0x742d35Cc6634C0532925a3b844Bc9e7595f8bDe0"
    
    sanctioned_result = await check_address(sanctioned_addr)
    clean_result = await check_address(clean_addr)
    
    return {
        "test_results": {
            "sanctioned_address_test": {
                "address": f"{sanctioned_addr[:10]}...{sanctioned_addr[-6:]}",
                "expected": "BLOCKED",
                "actual": sanctioned_result["action"],
                "passed": sanctioned_result["action"] == "BLOCKED"
            },
            "clean_address_test": {
                "address": f"{clean_addr[:10]}...{clean_addr[-6:]}",
                "expected": "ALLOWED",
                "actual": clean_result["action"],
                "passed": clean_result["action"] == "ALLOWED"
            }
        },
        "service_status": await get_screening_status()
    }


@router.get("/sanctioned-samples")
async def get_sanctioned_samples():
    """
    Get sample sanctioned addresses for reference (truncated for privacy).
    
    Useful for testing and verification purposes.
    """
    if not ofac_service._initialized:
        await ofac_service.initialize()
    
    samples = ofac_service.get_sample_sanctioned(10)
    
    return {
        "note": "These are truncated samples from the OFAC SDN list",
        "samples": samples,
        "total_in_list": len(ofac_service.sanctioned_addresses),
        "source": "US Treasury OFAC SDN List"
    }
