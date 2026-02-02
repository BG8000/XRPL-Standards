"""
XUMM Wallet Service - Sign-in and Transaction Signing via XUMM Mobile App
"""

import os
import logging
import httpx
from typing import Dict, Any, Optional
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

# XUMM API Configuration
XUMM_API_URL = "https://xumm.app/api/v1/platform"

class XummService:
    def __init__(self):
        self.api_key = os.environ.get('XUMM_API_KEY', '')
        self.api_secret = os.environ.get('XUMM_API_SECRET', '')
        
    def _get_headers(self) -> Dict[str, str]:
        return {
            "X-API-Key": self.api_key,
            "X-API-Secret": self.api_secret,
            "Content-Type": "application/json"
        }
    
    async def create_signin_payload(self, callback_url: Optional[str] = None) -> Dict[str, Any]:
        """
        Create a sign-in payload for XUMM wallet authentication.
        Returns QR code and deeplink for user to scan/click.
        """
        try:
            payload = {
                "txjson": {
                    "TransactionType": "SignIn"
                },
                "options": {
                    "submit": False,
                    "expire": 5  # 5 minutes
                },
                "custom_meta": {
                    "instruction": "Sign in to XRP Marketplace",
                    "blob": {"type": "signin"}
                }
            }
            
            if callback_url:
                payload["options"]["return_url"] = {
                    "web": callback_url,
                    "app": callback_url
                }
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{XUMM_API_URL}/payload",
                    headers=self._get_headers(),
                    json=payload
                )
                
                if response.status_code == 200:
                    data = response.json()
                    refs = data.get("refs", {}) or {}
                    next_urls = data.get("next", {}) or {}
                    pushed = data.get("pushed", {}) or {}
                    
                    return {
                        "success": True,
                        "payload_uuid": data.get("uuid"),
                        "qr_png": refs.get("qr_png"),
                        "qr_matrix": refs.get("qr_matrix"),
                        "deeplink": next_urls.get("always") if isinstance(next_urls, dict) else None,
                        "websocket_url": refs.get("websocket_status"),
                        "expires_at": pushed.get("expires_at") if isinstance(pushed, dict) else None
                    }
                else:
                    logger.error(f"XUMM API error: {response.status_code} - {response.text}")
                    return {
                        "success": False,
                        "error": f"XUMM API error: {response.status_code}"
                    }
                    
        except Exception as e:
            logger.error(f"Failed to create signin payload: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def create_payment_payload(
        self,
        destination: str,
        amount_xrp: float,
        memo: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a payment transaction payload for user to sign.
        """
        try:
            # Convert XRP to drops
            amount_drops = str(int(amount_xrp * 1_000_000))
            
            txjson = {
                "TransactionType": "Payment",
                "Destination": destination,
                "Amount": amount_drops
            }
            
            if memo:
                memo_hex = memo.encode().hex().upper()
                txjson["Memos"] = [{
                    "Memo": {
                        "MemoData": memo_hex
                    }
                }]
            
            payload = {
                "txjson": txjson,
                "options": {
                    "submit": True,
                    "expire": 10  # 10 minutes
                },
                "custom_meta": {
                    "instruction": f"Pay {amount_xrp} XRP to {destination[:10]}...",
                    "blob": {
                        "type": "payment",
                        "amount": amount_xrp,
                        "destination": destination
                    }
                }
            }
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{XUMM_API_URL}/payload",
                    headers=self._get_headers(),
                    json=payload
                )
                
                if response.status_code == 200:
                    data = response.json()
                    refs = data.get("refs", {}) or {}
                    next_urls = data.get("next", {}) or {}
                    
                    return {
                        "success": True,
                        "payload_uuid": data.get("uuid"),
                        "qr_png": refs.get("qr_png"),
                        "deeplink": next_urls.get("always") if isinstance(next_urls, dict) else None,
                        "websocket_url": refs.get("websocket_status")
                    }
                else:
                    return {
                        "success": False,
                        "error": f"XUMM API error: {response.status_code}"
                    }
                    
        except Exception as e:
            logger.error(f"Failed to create payment payload: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def create_escrow_payload(
        self,
        destination: str,
        amount_xrp: float,
        finish_after_seconds: int = 120,
        cancel_after_seconds: int = 86400
    ) -> Dict[str, Any]:
        """
        Create an escrow transaction payload for user to sign.
        """
        try:
            # Convert XRP to drops
            amount_drops = str(int(amount_xrp * 1_000_000))
            
            # Calculate times in Ripple epoch (seconds since 2000-01-01)
            RIPPLE_EPOCH = 946684800
            now = int(datetime.now(timezone.utc).timestamp())
            finish_after = now + finish_after_seconds - RIPPLE_EPOCH
            cancel_after = now + cancel_after_seconds - RIPPLE_EPOCH
            
            txjson = {
                "TransactionType": "EscrowCreate",
                "Destination": destination,
                "Amount": amount_drops,
                "FinishAfter": finish_after,
                "CancelAfter": cancel_after
            }
            
            payload = {
                "txjson": txjson,
                "options": {
                    "submit": True,
                    "expire": 10
                },
                "custom_meta": {
                    "instruction": f"Create escrow of {amount_xrp} XRP",
                    "blob": {
                        "type": "escrow",
                        "amount": amount_xrp,
                        "destination": destination
                    }
                }
            }
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{XUMM_API_URL}/payload",
                    headers=self._get_headers(),
                    json=payload
                )
                
                if response.status_code == 200:
                    data = response.json()
                    refs = data.get("refs", {}) or {}
                    next_urls = data.get("next", {}) or {}
                    
                    return {
                        "success": True,
                        "payload_uuid": data.get("uuid"),
                        "qr_png": refs.get("qr_png"),
                        "deeplink": next_urls.get("always") if isinstance(next_urls, dict) else None,
                        "websocket_url": refs.get("websocket_status")
                    }
                else:
                    return {
                        "success": False,
                        "error": f"XUMM API error: {response.status_code}"
                    }
                    
        except Exception as e:
            logger.error(f"Failed to create escrow payload: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_payload_status(self, payload_uuid: str) -> Dict[str, Any]:
        """
        Check the status of a payload (pending, signed, rejected, expired).
        """
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(
                    f"{XUMM_API_URL}/payload/{payload_uuid}",
                    headers=self._get_headers()
                )
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Extract relevant status info
                    meta = data.get("meta", {})
                    response_data = data.get("response", {})
                    payload_data = data.get("payload", {})
                    
                    signed = meta.get("signed", False)
                    resolved = meta.get("resolved", False)
                    expired = meta.get("expired", False)
                    cancelled = meta.get("cancelled", False)
                    
                    status = "pending"
                    if signed:
                        status = "signed"
                    elif cancelled:
                        status = "cancelled"
                    elif expired:
                        status = "expired"
                    elif resolved and not signed:
                        status = "rejected"
                    
                    return {
                        "success": True,
                        "payload_uuid": payload_uuid,
                        "status": status,
                        "signed": signed,
                        "resolved": resolved,
                        "expired": expired,
                        "txid": response_data.get("txid"),
                        "account": response_data.get("account"),
                        "user_token": response_data.get("user_token"),
                        "dispatched_to": response_data.get("dispatched_to"),
                        "tx_type": payload_data.get("tx_type")
                    }
                elif response.status_code == 404:
                    return {
                        "success": False,
                        "error": "Payload not found"
                    }
                else:
                    return {
                        "success": False,
                        "error": f"XUMM API error: {response.status_code}"
                    }
                    
        except Exception as e:
            logger.error(f"Failed to get payload status: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def ping(self) -> Dict[str, Any]:
        """
        Test XUMM API connection and verify credentials.
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{XUMM_API_URL}/ping",
                    headers=self._get_headers()
                )
                
                if response.status_code == 200:
                    data = response.json()
                    return {
                        "success": True,
                        "pong": True,
                        "app_name": data.get("application", {}).get("name"),
                        "app_description": data.get("application", {}).get("description")
                    }
                else:
                    return {
                        "success": False,
                        "error": f"API error: {response.status_code}"
                    }
                    
        except Exception as e:
            logger.error(f"XUMM ping failed: {e}")
            return {
                "success": False,
                "error": str(e)
            }


# Singleton instance
xumm_service = XummService()
