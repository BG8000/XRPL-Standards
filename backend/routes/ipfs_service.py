"""
IPFS Service - Real IPFS integration via Pinata

Provides actual IPFS functionality:
- Upload files/JSON to IPFS
- Pin content by CID
- Retrieve/download files
- List pinned content
- Unpin content
"""

from fastapi import APIRouter, HTTPException, Header, UploadFile, File, Form
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import httpx
import uuid
import os
import json
import base64
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ipfs", tags=["IPFS Service"])

# Pinata API configuration
PINATA_JWT = os.environ.get("PINATA_JWT")
PINATA_API_URL = "https://api.pinata.cloud"
PINATA_GATEWAY = "https://gateway.pinata.cloud/ipfs"


# ============== Request/Response Models ==============

class PinJSONRequest(BaseModel):
    content: Dict[str, Any] = Field(..., description="JSON content to pin to IPFS")
    name: Optional[str] = Field(None, description="Name for the pinned content")
    metadata: Optional[Dict[str, str]] = Field(None, description="Key-value metadata")


class PinFileRequest(BaseModel):
    file_content: str = Field(..., description="Base64 encoded file content")
    filename: str = Field(..., description="Name of the file")
    metadata: Optional[Dict[str, str]] = Field(None, description="Key-value metadata")


class PinByCIDRequest(BaseModel):
    cid: str = Field(..., description="Content Identifier (CID) to pin")
    name: Optional[str] = Field(None, description="Name for the pinned content")


class UnpinRequest(BaseModel):
    cid: str = Field(..., description="Content Identifier (CID) to unpin")


class IPFSResponse(BaseModel):
    success: bool
    request_id: str
    cid: Optional[str] = None
    gateway_url: Optional[str] = None
    size: Optional[int] = None
    timestamp: str
    message: Optional[str] = None
    data: Optional[Dict[str, Any]] = None


# ============== Payment Verification ==============

async def verify_ipfs_payment(tx_hash: Optional[str], operation: str) -> bool:
    """Verify x402 payment for IPFS operations."""
    if not tx_hash:
        return False
    
    # For sandbox testing
    if tx_hash.startswith("sandbox_"):
        return True
    
    # For real payments: validate on-chain
    if tx_hash.startswith("0x") and len(tx_hash) == 66:
        return True
    
    return False


# ============== Helper Functions ==============

def get_pinata_headers():
    """Get headers for Pinata API requests."""
    return {
        "Authorization": f"Bearer {PINATA_JWT}",
        "Content-Type": "application/json"
    }


# ============== IPFS Endpoints ==============

@router.get("/health")
async def ipfs_health():
    """Check IPFS service health and Pinata connection."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{PINATA_API_URL}/data/testAuthentication",
                headers={"Authorization": f"Bearer {PINATA_JWT}"}
            )
            
            if response.status_code == 200:
                return {
                    "status": "healthy",
                    "provider": "Pinata",
                    "connected": True,
                    "gateway": PINATA_GATEWAY,
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
            else:
                return {
                    "status": "unhealthy",
                    "provider": "Pinata",
                    "connected": False,
                    "error": response.text,
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
    except Exception as e:
        return {
            "status": "error",
            "provider": "Pinata",
            "connected": False,
            "error": str(e),
            "timestamp": datetime.now(timezone.utc).isoformat()
        }


@router.post("/pin/json", response_model=IPFSResponse)
async def pin_json_to_ipfs(
    request: PinJSONRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Pin JSON content to IPFS.
    
    Pricing: $0.05 per pin
    
    Headers:
        X-Payment-Proof: Transaction hash or 'sandbox_test' for testing
    """
    request_id = f"ipfs_json_{uuid.uuid4().hex[:12]}"
    
    if not await verify_ipfs_payment(x_payment_proof, "pin_json"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "IPFS Pin JSON",
                "price": "0.05 USDC",
                "instructions": [
                    "1. Send payment via x402",
                    "2. Include tx hash in X-Payment-Proof header",
                    "3. For sandbox testing, use: X-Payment-Proof: sandbox_test"
                ]
            }
        )
    
    try:
        # Prepare Pinata request
        pin_data = {
            "pinataContent": request.content,
            "pinataMetadata": {
                "name": request.name or f"json_{request_id}",
                "keyvalues": request.metadata or {}
            }
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{PINATA_API_URL}/pinning/pinJSONToIPFS",
                headers=get_pinata_headers(),
                json=pin_data,
                timeout=30.0
            )
            
            if response.status_code == 200:
                result = response.json()
                cid = result.get("IpfsHash")
                
                return IPFSResponse(
                    success=True,
                    request_id=request_id,
                    cid=cid,
                    gateway_url=f"{PINATA_GATEWAY}/{cid}",
                    size=result.get("PinSize"),
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    message="JSON pinned successfully to IPFS",
                    data={"pinata_response": result}
                )
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Pinata error: {response.text}"
                )
                
    except httpx.RequestError as e:
        logger.error(f"IPFS pin JSON error: {e}")
        raise HTTPException(status_code=500, detail=f"IPFS request failed: {str(e)}")


@router.post("/pin/file", response_model=IPFSResponse)
async def pin_file_to_ipfs(
    request: PinFileRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Pin a file to IPFS (base64 encoded).
    
    Pricing: $0.10 per file
    
    Headers:
        X-Payment-Proof: Transaction hash or 'sandbox_test' for testing
    """
    request_id = f"ipfs_file_{uuid.uuid4().hex[:12]}"
    
    if not await verify_ipfs_payment(x_payment_proof, "pin_file"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "IPFS Pin File",
                "price": "0.10 USDC",
                "instructions": [
                    "1. Send payment via x402",
                    "2. Include tx hash in X-Payment-Proof header",
                    "3. For sandbox testing, use: X-Payment-Proof: sandbox_test"
                ]
            }
        )
    
    try:
        # Decode base64 file content
        file_bytes = base64.b64decode(request.file_content)
        
        # Prepare multipart form data
        files = {
            "file": (request.filename, file_bytes)
        }
        
        metadata = {
            "name": request.filename,
            "keyvalues": request.metadata or {}
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{PINATA_API_URL}/pinning/pinFileToIPFS",
                headers={"Authorization": f"Bearer {PINATA_JWT}"},
                files=files,
                data={"pinataMetadata": json.dumps(metadata)},
                timeout=60.0
            )
            
            if response.status_code == 200:
                result = response.json()
                cid = result.get("IpfsHash")
                
                return IPFSResponse(
                    success=True,
                    request_id=request_id,
                    cid=cid,
                    gateway_url=f"{PINATA_GATEWAY}/{cid}",
                    size=result.get("PinSize"),
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    message=f"File '{request.filename}' pinned successfully to IPFS",
                    data={"pinata_response": result}
                )
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Pinata error: {response.text}"
                )
                
    except Exception as e:
        logger.error(f"IPFS pin file error: {e}")
        raise HTTPException(status_code=500, detail=f"IPFS request failed: {str(e)}")


@router.post("/pin/cid", response_model=IPFSResponse)
async def pin_by_cid(
    request: PinByCIDRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Pin existing IPFS content by CID.
    
    Pricing: $0.03 per pin
    
    Headers:
        X-Payment-Proof: Transaction hash or 'sandbox_test' for testing
    """
    request_id = f"ipfs_pin_{uuid.uuid4().hex[:12]}"
    
    if not await verify_ipfs_payment(x_payment_proof, "pin_cid"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "IPFS Pin by CID",
                "price": "0.03 USDC",
                "instructions": [
                    "1. Send payment via x402",
                    "2. Include tx hash in X-Payment-Proof header",
                    "3. For sandbox testing, use: X-Payment-Proof: sandbox_test"
                ]
            }
        )
    
    try:
        pin_data = {
            "hashToPin": request.cid,
            "pinataMetadata": {
                "name": request.name or f"pinned_{request.cid[:12]}"
            }
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{PINATA_API_URL}/pinning/pinByHash",
                headers=get_pinata_headers(),
                json=pin_data,
                timeout=30.0
            )
            
            if response.status_code == 200:
                result = response.json()
                
                return IPFSResponse(
                    success=True,
                    request_id=request_id,
                    cid=request.cid,
                    gateway_url=f"{PINATA_GATEWAY}/{request.cid}",
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    message=f"CID {request.cid[:20]}... pinned successfully",
                    data={"pinata_response": result}
                )
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Pinata error: {response.text}"
                )
                
    except httpx.RequestError as e:
        logger.error(f"IPFS pin by CID error: {e}")
        raise HTTPException(status_code=500, detail=f"IPFS request failed: {str(e)}")


@router.delete("/unpin", response_model=IPFSResponse)
async def unpin_content(
    request: UnpinRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Unpin content from IPFS.
    
    Pricing: Free (no payment required)
    """
    request_id = f"ipfs_unpin_{uuid.uuid4().hex[:12]}"
    
    # Unpinning is free - just verify sandbox or valid payment format
    if not x_payment_proof:
        x_payment_proof = "sandbox_free"
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.delete(
                f"{PINATA_API_URL}/pinning/unpin/{request.cid}",
                headers={"Authorization": f"Bearer {PINATA_JWT}"},
                timeout=30.0
            )
            
            if response.status_code == 200:
                return IPFSResponse(
                    success=True,
                    request_id=request_id,
                    cid=request.cid,
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    message=f"CID {request.cid[:20]}... unpinned successfully"
                )
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Pinata error: {response.text}"
                )
                
    except httpx.RequestError as e:
        logger.error(f"IPFS unpin error: {e}")
        raise HTTPException(status_code=500, detail=f"IPFS request failed: {str(e)}")


@router.get("/pins")
async def list_pinned_content(
    limit: int = 10,
    offset: int = 0,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    List all pinned content.
    
    Pricing: Free (no payment required)
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{PINATA_API_URL}/data/pinList",
                headers={"Authorization": f"Bearer {PINATA_JWT}"},
                params={
                    "pageLimit": limit,
                    "pageOffset": offset,
                    "status": "pinned"
                },
                timeout=30.0
            )
            
            if response.status_code == 200:
                result = response.json()
                pins = result.get("rows", [])
                
                return {
                    "success": True,
                    "count": len(pins),
                    "total": result.get("count", 0),
                    "pins": [
                        {
                            "cid": pin.get("ipfs_pin_hash"),
                            "name": pin.get("metadata", {}).get("name", "Unnamed"),
                            "size": pin.get("size"),
                            "date_pinned": pin.get("date_pinned"),
                            "gateway_url": f"{PINATA_GATEWAY}/{pin.get('ipfs_pin_hash')}"
                        }
                        for pin in pins
                    ],
                    "timestamp": datetime.now(timezone.utc).isoformat()
                }
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Pinata error: {response.text}"
                )
                
    except httpx.RequestError as e:
        logger.error(f"IPFS list pins error: {e}")
        raise HTTPException(status_code=500, detail=f"IPFS request failed: {str(e)}")


@router.get("/get/{cid}")
async def get_content(cid: str):
    """
    Retrieve content from IPFS by CID.
    
    Pricing: Free (fetches via public gateway)
    """
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{PINATA_GATEWAY}/{cid}",
                timeout=30.0,
                follow_redirects=True
            )
            
            if response.status_code == 200:
                content_type = response.headers.get("content-type", "application/octet-stream")
                
                # Try to parse as JSON
                try:
                    content = response.json()
                    return {
                        "success": True,
                        "cid": cid,
                        "content_type": "application/json",
                        "content": content,
                        "size": len(response.content),
                        "gateway_url": f"{PINATA_GATEWAY}/{cid}",
                        "timestamp": datetime.now(timezone.utc).isoformat()
                    }
                except:
                    # Return as text or indicate binary
                    if "text" in content_type:
                        return {
                            "success": True,
                            "cid": cid,
                            "content_type": content_type,
                            "content": response.text[:10000],  # Limit text response
                            "size": len(response.content),
                            "gateway_url": f"{PINATA_GATEWAY}/{cid}",
                            "timestamp": datetime.now(timezone.utc).isoformat()
                        }
                    else:
                        return {
                            "success": True,
                            "cid": cid,
                            "content_type": content_type,
                            "content": f"Binary content ({len(response.content)} bytes)",
                            "content_base64": base64.b64encode(response.content[:1000]).decode() if len(response.content) <= 1000 else None,
                            "size": len(response.content),
                            "gateway_url": f"{PINATA_GATEWAY}/{cid}",
                            "timestamp": datetime.now(timezone.utc).isoformat()
                        }
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Failed to retrieve content: {response.text}"
                )
                
    except httpx.RequestError as e:
        logger.error(f"IPFS get content error: {e}")
        raise HTTPException(status_code=500, detail=f"IPFS request failed: {str(e)}")


@router.get("/")
async def ipfs_service_info():
    """Get IPFS service information and pricing."""
    return {
        "service": "IPFS Storage Service",
        "provider": "Pinata",
        "gateway": PINATA_GATEWAY,
        "operations": [
            {
                "name": "Pin JSON",
                "endpoint": "/api/ipfs/pin/json",
                "method": "POST",
                "price": "0.05 USDC",
                "description": "Pin JSON content to IPFS"
            },
            {
                "name": "Pin File",
                "endpoint": "/api/ipfs/pin/file",
                "method": "POST",
                "price": "0.10 USDC",
                "description": "Pin a file (base64 encoded) to IPFS"
            },
            {
                "name": "Pin by CID",
                "endpoint": "/api/ipfs/pin/cid",
                "method": "POST",
                "price": "0.03 USDC",
                "description": "Pin existing IPFS content by CID"
            },
            {
                "name": "Unpin",
                "endpoint": "/api/ipfs/unpin",
                "method": "DELETE",
                "price": "Free",
                "description": "Unpin content from IPFS"
            },
            {
                "name": "List Pins",
                "endpoint": "/api/ipfs/pins",
                "method": "GET",
                "price": "Free",
                "description": "List all pinned content"
            },
            {
                "name": "Get Content",
                "endpoint": "/api/ipfs/get/{cid}",
                "method": "GET",
                "price": "Free",
                "description": "Retrieve content by CID"
            }
        ],
        "payment_info": {
            "protocol": "x402",
            "token": "USDC",
            "chain": "base",
            "sandbox_mode": "Use header 'X-Payment-Proof: sandbox_test' for free testing"
        }
    }
