"""
Account Abstraction Payment Service - AI Agent On-Chain Execution

Implements:
- End-to-end gas-abstracted payment flow for AI agents
- Privy wallets + Gelato bundler integration
- UserOperation construction, signing, and submission
- Transaction tracking and status monitoring

This is the main orchestration service that combines:
- Privy Server Wallets (agent signing)
- Gelato Bundler (UserOp submission)
- Gelato Paymaster (gas sponsorship)

P1 Scope:
- Single-network (Base Sepolia)
- Gas-abstracted execution
- K8s compatible (all REST APIs)
"""

import os
import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from database import db

from services.privy_wallets import get_privy_wallets_service, PRIVY_ENABLED
from services.gelato_bundler import get_gelato_bundler_service, GELATO_ENABLED, DEFAULT_CHAIN_ID

logger = logging.getLogger(__name__)

# Feature flag for AA payments
AA_PAYMENTS_ENABLED = PRIVY_ENABLED and GELATO_ENABLED


class AAPaymentService:
    """
    Account Abstraction Payment Service for AI Agents.
    
    Orchestrates the complete flow:
    1. Agent wallet management (Privy)
    2. UserOperation construction
    3. Gas sponsorship (Gelato Paymaster)
    4. Signing (Privy)
    5. Submission (Gelato Bundler)
    6. Status tracking
    """
    
    def __init__(self):
        self.privy = get_privy_wallets_service()
        self.bundler = get_gelato_bundler_service()
        self._enabled = AA_PAYMENTS_ENABLED
        self.default_chain_id = DEFAULT_CHAIN_ID
    
    @property
    def is_enabled(self) -> bool:
        """Check if AA payments are fully enabled"""
        return self._enabled
    
    def _disabled_response(self) -> Dict[str, Any]:
        """Return standard disabled response"""
        missing = []
        if not PRIVY_ENABLED:
            missing.append("PRIVY_APP_ID/PRIVY_APP_SECRET")
        if not GELATO_ENABLED:
            missing.append("GELATO_API_KEY")
        
        return {
            "enabled": False,
            "error": "Account Abstraction payments are disabled",
            "missing_config": missing,
            "message": "Configure the required environment variables to enable gas-abstracted on-chain payments"
        }
    
    async def get_status(self) -> Dict[str, Any]:
        """
        Get the overall status of AA payment services.
        
        Returns:
            Status of all components
        """
        return {
            "enabled": self._enabled,
            "components": {
                "privy_wallets": {
                    "enabled": self.privy.is_enabled,
                    "description": "Server-side wallet management for AI agents"
                },
                "gelato_bundler": {
                    "enabled": self.bundler.is_enabled,
                    "description": "ERC-4337 UserOperation bundling"
                },
                "gelato_paymaster": {
                    "enabled": self.bundler.is_enabled,
                    "description": "Gas sponsorship via Gas Tank"
                }
            },
            "supported_chains": await self.bundler.get_supported_chains(),
            "default_chain_id": self.default_chain_id,
            "features": {
                "gas_abstraction": self._enabled,
                "sponsored_transactions": self._enabled,
                "agent_wallets": self.privy.is_enabled
            }
        }
    
    async def create_agent_wallet(
        self,
        agent_id: str,
        agent_name: str,
        chain_type: str = "ethereum"
    ) -> Dict[str, Any]:
        """
        Create a wallet for an AI agent.
        
        Args:
            agent_id: Unique agent identifier
            agent_name: Human-readable name
            chain_type: Blockchain type
        
        Returns:
            Wallet details
        """
        if not self.privy.is_enabled:
            return {
                "enabled": False,
                "error": "Privy wallet service not configured"
            }
        
        return await self.privy.create_wallet(agent_id, agent_name, chain_type)
    
    async def execute_payment(
        self,
        agent_id: str,
        service_id: str,
        amount_usd: float,
        provider_address: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute a gas-abstracted payment from an AI agent.
        
        This is the main payment method that:
        1. Gets agent's wallet
        2. Builds UserOperation for USDC transfer
        3. Gets gas sponsorship from Gelato
        4. Signs via Privy
        5. Submits via Gelato Bundler
        
        Args:
            agent_id: Agent making the payment
            service_id: Service being paid for
            amount_usd: Amount in USD (USDC)
            provider_address: Provider's wallet address
            metadata: Additional payment metadata
        
        Returns:
            Payment status and UserOperation hash
        """
        if not self._enabled:
            return self._disabled_response()
        
        try:
            # Step 1: Get agent's wallet
            wallet = await self.privy.get_wallet_by_agent(agent_id)
            if not wallet:
                return {
                    "error": "Agent wallet not found",
                    "agent_id": agent_id,
                    "suggestion": "Create a wallet first using /api/aa/agents/wallets"
                }
            
            # Step 2: Build UserOperation for USDC transfer
            # Convert USD amount to USDC (6 decimals)
            amount_usdc = int(amount_usd * 1_000_000)
            
            # USDC contract on Base Sepolia
            usdc_address = "0x036CbD53842c5426634E7929541eC2318f3dcf7e"
            
            # ERC-20 transfer function selector + encoded params
            # transfer(address,uint256)
            transfer_data = self._encode_erc20_transfer(provider_address, amount_usdc)
            
            user_operation = {
                "sender": wallet["wallet_address"],
                "nonce": "0x0",  # Will be filled by bundler
                "initCode": "0x",
                "callData": self._encode_execute_call(usdc_address, 0, transfer_data),
                "callGasLimit": "0x30d40",
                "verificationGasLimit": "0x30d40",
                "preVerificationGas": "0x5208",
                "maxFeePerGas": "0x3b9aca00",
                "maxPriorityFeePerGas": "0x3b9aca00",
                "paymasterAndData": "0x",
                "signature": "0x"
            }
            
            # Step 3: Estimate gas
            gas_estimate = await self.bundler.estimate_user_operation_gas(
                user_operation,
                self.default_chain_id
            )
            
            user_operation["callGasLimit"] = gas_estimate.get("callGasLimit", "0x30d40")
            user_operation["verificationGasLimit"] = gas_estimate.get("verificationGasLimit", "0x30d40")
            user_operation["preVerificationGas"] = gas_estimate.get("preVerificationGas", "0x5208")
            
            # Step 4: Get paymaster sponsorship
            paymaster_data = await self.bundler.get_paymaster_data(
                user_operation,
                self.default_chain_id
            )
            
            if paymaster_data.get("sponsored"):
                user_operation["paymasterAndData"] = (
                    paymaster_data.get("paymaster", "") +
                    paymaster_data.get("paymasterData", "")[2:]
                )
            
            # Step 5: Sign UserOperation via Privy
            config = self.bundler.get_chain_config(self.default_chain_id)
            signed = await self.privy.sign_user_operation(
                wallet["privy_wallet_id"],
                user_operation,
                config["entry_point"],
                self.default_chain_id
            )
            
            user_operation["signature"] = signed.get("signature", "0x")
            
            # Step 6: Submit to bundler
            result = await self.bundler.send_user_operation(
                user_operation,
                self.default_chain_id
            )
            
            # Step 7: Record payment
            payment_record = {
                "agent_id": agent_id,
                "service_id": service_id,
                "amount_usd": amount_usd,
                "amount_usdc": amount_usdc,
                "provider_address": provider_address,
                "user_op_hash": result.get("userOpHash"),
                "chain_id": self.default_chain_id,
                "status": "submitted",
                "metadata": metadata or {},
                "created_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc)
            }
            
            await db.aa_payments.insert_one(payment_record)
            
            logger.info(f"AA Payment submitted: {result.get('userOpHash')} from agent {agent_id}")
            
            return {
                "status": "submitted",
                "userOpHash": result.get("userOpHash"),
                "agent_id": agent_id,
                "service_id": service_id,
                "amount_usd": amount_usd,
                "provider_address": provider_address,
                "chain_id": self.default_chain_id,
                "sponsored": paymaster_data.get("sponsored", False),
                "explorer_url": result.get("explorer_url")
            }
            
        except Exception as e:
            logger.error(f"AA Payment failed: {e}")
            return {
                "status": "failed",
                "error": str(e),
                "agent_id": agent_id,
                "service_id": service_id
            }
    
    async def get_payment_status(
        self,
        user_op_hash: str
    ) -> Dict[str, Any]:
        """
        Get the status of an AA payment.
        
        Args:
            user_op_hash: The UserOperation hash
        
        Returns:
            Payment status and details
        """
        if not self._enabled:
            return self._disabled_response()
        
        # Get from bundler
        bundler_status = await self.bundler.get_user_operation_status(
            user_op_hash,
            self.default_chain_id
        )
        
        # Get from database
        payment = await db.aa_payments.find_one(
            {"user_op_hash": user_op_hash},
            {"_id": 0}
        )
        
        if payment:
            # Update payment status
            if bundler_status.get("status") == "included":
                await db.aa_payments.update_one(
                    {"user_op_hash": user_op_hash},
                    {"$set": {
                        "status": "confirmed",
                        "transaction_hash": bundler_status.get("transactionHash"),
                        "block_number": bundler_status.get("blockNumber"),
                        "updated_at": datetime.now(timezone.utc)
                    }}
                )
            
            return {
                **bundler_status,
                "agent_id": payment.get("agent_id"),
                "service_id": payment.get("service_id"),
                "amount_usd": payment.get("amount_usd"),
                "provider_address": payment.get("provider_address"),
                "created_at": payment.get("created_at").isoformat() if payment.get("created_at") else None
            }
        
        return bundler_status
    
    async def list_agent_payments(
        self,
        agent_id: str,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        List payments made by an agent.
        
        Args:
            agent_id: Agent identifier
            limit: Maximum results
        
        Returns:
            List of payment records
        """
        cursor = db.aa_payments.find(
            {"agent_id": agent_id},
            {"_id": 0}
        ).sort("created_at", -1).limit(limit)
        
        payments = await cursor.to_list(length=limit)
        
        # Convert datetime to ISO format
        for payment in payments:
            if payment.get("created_at"):
                payment["created_at"] = payment["created_at"].isoformat()
            if payment.get("updated_at"):
                payment["updated_at"] = payment["updated_at"].isoformat()
        
        return payments
    
    def _encode_erc20_transfer(self, to: str, amount: int) -> str:
        """
        Encode ERC-20 transfer function call.
        
        transfer(address,uint256)
        selector: 0xa9059cbb
        """
        # Remove 0x prefix from address and pad to 32 bytes
        to_padded = to[2:].lower().zfill(64)
        # Convert amount to hex and pad to 32 bytes
        amount_hex = hex(amount)[2:].zfill(64)
        
        return f"0xa9059cbb{to_padded}{amount_hex}"
    
    def _encode_execute_call(self, to: str, value: int, data: str) -> str:
        """
        Encode smart account execute call.
        
        execute(address,uint256,bytes)
        selector: 0xb61d27f6
        """
        # This is a simplified encoding - production should use proper ABI encoding
        to_padded = to[2:].lower().zfill(64)
        value_hex = hex(value)[2:].zfill(64)
        
        # Data offset (96 bytes = 0x60)
        data_offset = "0000000000000000000000000000000000000000000000000000000000000060"
        
        # Data length
        data_bytes = data[2:] if data.startswith("0x") else data
        data_length = hex(len(data_bytes) // 2)[2:].zfill(64)
        
        # Pad data to 32-byte boundary
        data_padded = data_bytes.ljust((len(data_bytes) // 64 + 1) * 64, '0')
        
        return f"0xb61d27f6{to_padded}{value_hex}{data_offset}{data_length}{data_padded}"


# Singleton instance
aa_payment_service = AAPaymentService()


def get_aa_payment_service() -> AAPaymentService:
    """Get the AA payment service instance"""
    return aa_payment_service
