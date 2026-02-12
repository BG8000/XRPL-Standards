"""
Gelato Bundler Service - ERC-4337 Account Abstraction

Implements:
- UserOperation construction and submission via REST API
- Gas estimation without RPC access
- Gelato Paymaster/Gas Tank integration for sponsored transactions
- Transaction status tracking

This service enables gas-abstracted on-chain execution for AI agents
without requiring direct blockchain RPC connections.

Deployment Note:
- Requires GELATO_API_KEY in environment
- All operations use REST API (K8s compatible)
- Supports Base Sepolia testnet initially
"""

import os
import logging
import httpx
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from database import db

logger = logging.getLogger(__name__)

# Feature flag for Gelato bundler functionality
GELATO_ENABLED = bool(os.environ.get("GELATO_API_KEY"))

# Chain configurations
CHAIN_CONFIGS = {
    84532: {  # Base Sepolia
        "name": "base-sepolia",
        "display_name": "Base Sepolia",
        "entry_point": "0x0000000071727De22E5E9d8BAf0edAc6f37da032",  # EntryPoint v0.7
        "bundler_url": "https://api.gelato.digital/bundler/base-sepolia/rpc",
        "paymaster_url": "https://api.gelato.digital/paymaster/base-sepolia/rpc",
        "explorer": "https://sepolia.basescan.org",
        "is_testnet": True
    },
    8453: {  # Base Mainnet
        "name": "base",
        "display_name": "Base",
        "entry_point": "0x0000000071727De22E5E9d8BAf0edAc6f37da032",
        "bundler_url": "https://api.gelato.digital/bundler/base/rpc",
        "paymaster_url": "https://api.gelato.digital/paymaster/base/rpc",
        "explorer": "https://basescan.org",
        "is_testnet": False
    }
}

# Default chain
DEFAULT_CHAIN_ID = int(os.environ.get("AA_CHAIN_ID", "84532"))


class GelatoBundlerService:
    """
    Service for submitting UserOperations via Gelato Bundler.
    All operations use REST API - no direct RPC required.
    """
    
    def __init__(self):
        self.api_key = os.environ.get("GELATO_API_KEY", "")
        self._enabled = GELATO_ENABLED
        self._http_client: Optional[httpx.AsyncClient] = None
        self.default_chain_id = DEFAULT_CHAIN_ID
    
    @property
    def is_enabled(self) -> bool:
        """Check if Gelato bundler features are enabled"""
        return self._enabled
    
    def get_chain_config(self, chain_id: int) -> Dict[str, Any]:
        """Get configuration for a specific chain"""
        return CHAIN_CONFIGS.get(chain_id, CHAIN_CONFIGS[DEFAULT_CHAIN_ID])
    
    def _get_headers(self) -> Dict[str, str]:
        """Create headers for Gelato API requests"""
        return {
            "Content-Type": "application/json",
            "X-API-KEY": self.api_key
        }
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client"""
        if self._http_client is None or self._http_client.is_closed:
            self._http_client = httpx.AsyncClient(timeout=60.0)
        return self._http_client
    
    async def close(self):
        """Close HTTP client"""
        if self._http_client and not self._http_client.is_closed:
            await self._http_client.aclose()
    
    def _disabled_response(self, method: str) -> Dict[str, Any]:
        """Return standard disabled response"""
        return {
            "error": "Gelato bundler features are disabled",
            "enabled": False,
            "method": method,
            "message": "Set GELATO_API_KEY to enable gas-abstracted transactions"
        }
    
    async def estimate_user_operation_gas(
        self,
        user_operation: Dict[str, Any],
        chain_id: int = None
    ) -> Dict[str, Any]:
        """
        Estimate gas for a UserOperation via Gelato Bundler.
        
        Args:
            user_operation: The UserOperation to estimate
            chain_id: Target chain ID
        
        Returns:
            Gas estimates for preVerification, verification, and call
        """
        if not self._enabled:
            return self._disabled_response("estimate_user_operation_gas")
        
        chain_id = chain_id or self.default_chain_id
        config = self.get_chain_config(chain_id)
        
        try:
            client = await self._get_client()
            
            payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "eth_estimateUserOperationGas",
                "params": [user_operation, config["entry_point"]]
            }
            
            response = await client.post(
                config["bundler_url"],
                headers=self._get_headers(),
                json=payload
            )
            
            result = response.json()
            
            if "error" in result:
                raise Exception(result["error"].get("message", "Gas estimation failed"))
            
            gas_result = result.get("result", {})
            
            return {
                "preVerificationGas": gas_result.get("preVerificationGas", "0x5208"),
                "verificationGasLimit": gas_result.get("verificationGasLimit", "0x30d40"),
                "callGasLimit": gas_result.get("callGasLimit", "0x30d40"),
                "paymasterVerificationGasLimit": gas_result.get("paymasterVerificationGasLimit", "0x0"),
                "paymasterPostOpGasLimit": gas_result.get("paymasterPostOpGasLimit", "0x0")
            }
            
        except Exception as e:
            logger.error(f"Gas estimation failed: {e}")
            # Return default estimates for testing
            return {
                "preVerificationGas": "0x5208",
                "verificationGasLimit": "0x30d40",
                "callGasLimit": "0x30d40",
                "paymasterVerificationGasLimit": "0x0",
                "paymasterPostOpGasLimit": "0x0",
                "estimated": False,
                "error": str(e)
            }
    
    async def get_paymaster_data(
        self,
        user_operation: Dict[str, Any],
        chain_id: int = None
    ) -> Dict[str, Any]:
        """
        Get paymaster data for gas sponsorship via Gelato Gas Tank.
        
        Args:
            user_operation: The UserOperation to sponsor
            chain_id: Target chain ID
        
        Returns:
            Paymaster and data for sponsored transaction
        """
        if not self._enabled:
            return self._disabled_response("get_paymaster_data")
        
        chain_id = chain_id or self.default_chain_id
        config = self.get_chain_config(chain_id)
        
        try:
            client = await self._get_client()
            
            payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "pm_sponsorUserOperation",
                "params": [user_operation, config["entry_point"]]
            }
            
            response = await client.post(
                config["paymaster_url"],
                headers=self._get_headers(),
                json=payload
            )
            
            result = response.json()
            
            if "error" in result:
                raise Exception(result["error"].get("message", "Paymaster sponsorship failed"))
            
            pm_result = result.get("result", {})
            
            return {
                "paymaster": pm_result.get("paymaster"),
                "paymasterData": pm_result.get("paymasterData"),
                "paymasterVerificationGasLimit": pm_result.get("paymasterVerificationGasLimit"),
                "paymasterPostOpGasLimit": pm_result.get("paymasterPostOpGasLimit"),
                "sponsored": True
            }
            
        except Exception as e:
            logger.error(f"Paymaster sponsorship failed: {e}")
            return {
                "paymaster": None,
                "paymasterData": "0x",
                "sponsored": False,
                "error": str(e)
            }
    
    async def send_user_operation(
        self,
        user_operation: Dict[str, Any],
        chain_id: int = None
    ) -> Dict[str, Any]:
        """
        Submit a signed UserOperation to the Gelato Bundler.
        
        Args:
            user_operation: The signed UserOperation to submit
            chain_id: Target chain ID
        
        Returns:
            UserOperation hash and submission status
        """
        if not self._enabled:
            return self._disabled_response("send_user_operation")
        
        chain_id = chain_id or self.default_chain_id
        config = self.get_chain_config(chain_id)
        
        try:
            client = await self._get_client()
            
            payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "eth_sendUserOperation",
                "params": [user_operation, config["entry_point"]]
            }
            
            response = await client.post(
                config["bundler_url"],
                headers=self._get_headers(),
                json=payload
            )
            
            result = response.json()
            
            if "error" in result:
                raise Exception(result["error"].get("message", "UserOp submission failed"))
            
            user_op_hash = result.get("result")
            
            # Store in database for tracking
            op_record = {
                "user_op_hash": user_op_hash,
                "sender": user_operation.get("sender"),
                "nonce": user_operation.get("nonce"),
                "chain_id": chain_id,
                "status": "submitted",
                "submitted_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc),
                "transaction_hash": None,
                "block_number": None,
                "gas_used": None
            }
            
            await db.user_operations.insert_one(op_record)
            
            logger.info(f"UserOperation submitted: {user_op_hash}")
            
            return {
                "userOpHash": user_op_hash,
                "status": "submitted",
                "chain_id": chain_id,
                "explorer_url": f"{config['explorer']}/tx/{user_op_hash}"
            }
            
        except Exception as e:
            logger.error(f"UserOperation submission failed: {e}")
            raise
    
    async def get_user_operation_status(
        self,
        user_op_hash: str,
        chain_id: int = None
    ) -> Dict[str, Any]:
        """
        Get the status of a submitted UserOperation.
        
        Args:
            user_op_hash: The UserOperation hash
            chain_id: Chain ID where it was submitted
        
        Returns:
            Current status and transaction details
        """
        if not self._enabled:
            return self._disabled_response("get_user_operation_status")
        
        chain_id = chain_id or self.default_chain_id
        config = self.get_chain_config(chain_id)
        
        try:
            # Check database first
            db_record = await db.user_operations.find_one(
                {"user_op_hash": user_op_hash},
                {"_id": 0}
            )
            
            client = await self._get_client()
            
            # Query bundler for latest status
            payload = {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "eth_getUserOperationByHash",
                "params": [user_op_hash]
            }
            
            response = await client.post(
                config["bundler_url"],
                headers=self._get_headers(),
                json=payload
            )
            
            result = response.json()
            
            if "error" in result:
                # Not found in bundler, check receipt
                receipt_payload = {
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "eth_getUserOperationReceipt",
                    "params": [user_op_hash]
                }
                
                receipt_response = await client.post(
                    config["bundler_url"],
                    headers=self._get_headers(),
                    json=receipt_payload
                )
                
                receipt_result = receipt_response.json()
                
                if "result" in receipt_result and receipt_result["result"]:
                    receipt = receipt_result["result"]
                    
                    # Update database
                    await db.user_operations.update_one(
                        {"user_op_hash": user_op_hash},
                        {"$set": {
                            "status": "included",
                            "transaction_hash": receipt.get("receipt", {}).get("transactionHash"),
                            "block_number": receipt.get("receipt", {}).get("blockNumber"),
                            "gas_used": receipt.get("actualGasUsed"),
                            "updated_at": datetime.now(timezone.utc)
                        }}
                    )
                    
                    return {
                        "userOpHash": user_op_hash,
                        "status": "included",
                        "transactionHash": receipt.get("receipt", {}).get("transactionHash"),
                        "blockNumber": receipt.get("receipt", {}).get("blockNumber"),
                        "gasUsed": receipt.get("actualGasUsed"),
                        "success": receipt.get("success", True)
                    }
            
            bundler_result = result.get("result")
            
            if bundler_result:
                return {
                    "userOpHash": user_op_hash,
                    "status": "pending",
                    "sender": bundler_result.get("sender"),
                    "nonce": bundler_result.get("nonce")
                }
            
            # Return database record if available
            if db_record:
                return {
                    "userOpHash": user_op_hash,
                    "status": db_record.get("status", "unknown"),
                    "transactionHash": db_record.get("transaction_hash"),
                    "submittedAt": db_record.get("submitted_at").isoformat() if db_record.get("submitted_at") else None
                }
            
            return {
                "userOpHash": user_op_hash,
                "status": "not_found"
            }
            
        except Exception as e:
            logger.error(f"Failed to get UserOp status: {e}")
            return {
                "userOpHash": user_op_hash,
                "status": "error",
                "error": str(e)
            }
    
    async def get_supported_chains(self) -> List[Dict[str, Any]]:
        """Get list of supported chains"""
        return [
            {
                "chain_id": chain_id,
                "name": config["name"],
                "display_name": config["display_name"],
                "is_testnet": config["is_testnet"],
                "explorer": config["explorer"]
            }
            for chain_id, config in CHAIN_CONFIGS.items()
        ]
    
    async def get_gas_tank_balance(self) -> Dict[str, Any]:
        """
        Get Gelato Gas Tank balance for sponsorship.
        
        Returns:
            Gas Tank balance and status
        """
        if not self._enabled:
            return self._disabled_response("get_gas_tank_balance")
        
        # Note: This would query Gelato's Gas Tank API
        # For now, return a placeholder
        return {
            "balance_usd": 0,
            "chains": list(CHAIN_CONFIGS.keys()),
            "message": "Configure Gas Tank at https://relay.gelato.network/",
            "enabled": self._enabled
        }


# Singleton instance
gelato_bundler_service = GelatoBundlerService()


def get_gelato_bundler_service() -> GelatoBundlerService:
    """Get the Gelato bundler service instance"""
    return gelato_bundler_service
