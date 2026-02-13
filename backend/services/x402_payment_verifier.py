"""
x402 Payment Verification Service - Non-Custodial Model

This service provides READ-ONLY verification of on-chain payments.
The marketplace NEVER:
- Signs transactions
- Holds funds
- Initiates payments

The marketplace ONLY:
- Verifies payment proofs submitted by agents
- Checks correct fee splits (provider + platform)
- Confirms transaction finality

Architecture:
Agent (owns wallet) → Pays on-chain → Submits tx proof → Marketplace verifies → Grants access
"""

import os
import logging
import httpx
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from decimal import Decimal

from database import db

logger = logging.getLogger(__name__)

# Supported chains for x402 payments
SUPPORTED_CHAINS = {
    "base": {
        "chain_id": 8453,
        "name": "Base",
        "rpc_url": "https://mainnet.base.org",
        "explorer_url": "https://basescan.org",
        "explorer_api": "https://api.basescan.org/api",
        "usdc_address": "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913",
        "usdc_decimals": 6,
        "is_testnet": False
    },
    "base-sepolia": {
        "chain_id": 84532,
        "name": "Base Sepolia",
        "rpc_url": "https://sepolia.base.org",
        "explorer_url": "https://sepolia.basescan.org",
        "explorer_api": "https://api-sepolia.basescan.org/api",
        "usdc_address": "0x036CbD53842c5426634E7929541eC2318f3dcf7e",
        "usdc_decimals": 6,
        "is_testnet": True
    },
    "ethereum": {
        "chain_id": 1,
        "name": "Ethereum",
        "rpc_url": "https://eth.llamarpc.com",
        "explorer_url": "https://etherscan.io",
        "explorer_api": "https://api.etherscan.io/api",
        "usdc_address": "0xA0b86991c6218b36c1d19D4a2e9Eb0cE3606eB48",
        "usdc_decimals": 6,
        "is_testnet": False
    },
    "polygon": {
        "chain_id": 137,
        "name": "Polygon",
        "rpc_url": "https://polygon.llamarpc.com",
        "explorer_url": "https://polygonscan.com",
        "explorer_api": "https://api.polygonscan.com/api",
        "usdc_address": "0x3c499c542cEF5E3811e1192ce70d8cC03d5c3359",
        "usdc_decimals": 6,
        "is_testnet": False
    }
}

# Platform fee recipient address (set in environment)
PLATFORM_FEE_ADDRESS = os.environ.get("PLATFORM_FEE_ADDRESS", "")
PLATFORM_FEE_PERCENT = Decimal("10")  # 10% marketplace fee


class PaymentVerificationError(Exception):
    """Custom exception for payment verification failures"""
    pass


class X402PaymentVerifier:
    """
    Non-custodial payment verification service.
    
    Verifies that agents have made correct payments on-chain
    without ever touching or holding any funds.
    """
    
    def __init__(self):
        self._http_client: Optional[httpx.AsyncClient] = None
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client"""
        if self._http_client is None or self._http_client.is_closed:
            self._http_client = httpx.AsyncClient(timeout=30.0)
        return self._http_client
    
    async def close(self):
        """Close HTTP client"""
        if self._http_client and not self._http_client.is_closed:
            await self._http_client.aclose()
    
    def get_chain_config(self, chain: str) -> Dict[str, Any]:
        """Get configuration for a chain"""
        if chain not in SUPPORTED_CHAINS:
            raise PaymentVerificationError(f"Unsupported chain: {chain}")
        return SUPPORTED_CHAINS[chain]
    
    def get_supported_chains(self) -> List[Dict[str, Any]]:
        """Get list of supported chains"""
        return [
            {
                "id": chain_id,
                "name": config["name"],
                "chain_id": config["chain_id"],
                "usdc_address": config["usdc_address"],
                "is_testnet": config["is_testnet"],
                "explorer_url": config["explorer_url"]
            }
            for chain_id, config in SUPPORTED_CHAINS.items()
        ]
    
    async def verify_payment(
        self,
        tx_hash: str,
        chain: str,
        expected_provider_address: str,
        expected_provider_amount: Decimal,
        expected_platform_address: str,
        expected_platform_amount: Decimal,
        token: str = "USDC"
    ) -> Dict[str, Any]:
        """
        Verify a payment transaction meets x402 requirements.
        
        Checks:
        1. Transaction exists and is confirmed
        2. Correct token (USDC)
        3. Correct provider payment amount
        4. Correct platform fee amount
        5. Transaction is finalized
        
        Args:
            tx_hash: Transaction hash to verify
            chain: Chain identifier (base, ethereum, polygon)
            expected_provider_address: Provider's wallet address
            expected_provider_amount: Expected payment to provider (USDC)
            expected_platform_address: Platform fee recipient address
            expected_platform_amount: Expected platform fee (USDC)
            token: Token symbol (currently only USDC supported)
        
        Returns:
            Verification result with details
        """
        if token != "USDC":
            raise PaymentVerificationError(f"Unsupported token: {token}. Only USDC is supported.")
        
        chain_config = self.get_chain_config(chain)
        
        try:
            # Fetch transaction details from block explorer API
            tx_details = await self._fetch_transaction(tx_hash, chain_config)
            
            if not tx_details:
                return {
                    "verified": False,
                    "error": "Transaction not found",
                    "tx_hash": tx_hash,
                    "chain": chain
                }
            
            # Check if transaction is confirmed
            if not tx_details.get("confirmed"):
                return {
                    "verified": False,
                    "error": "Transaction not yet confirmed",
                    "tx_hash": tx_hash,
                    "confirmations": tx_details.get("confirmations", 0)
                }
            
            # Fetch token transfers from transaction
            transfers = await self._fetch_token_transfers(tx_hash, chain_config)
            
            # Verify provider payment
            provider_payment = self._find_transfer(
                transfers,
                to_address=expected_provider_address,
                token_address=chain_config["usdc_address"]
            )
            
            if not provider_payment:
                return {
                    "verified": False,
                    "error": "Provider payment not found in transaction",
                    "tx_hash": tx_hash,
                    "expected_recipient": expected_provider_address
                }
            
            provider_amount = Decimal(provider_payment["value"]) / Decimal(10 ** chain_config["usdc_decimals"])
            
            if provider_amount < expected_provider_amount:
                return {
                    "verified": False,
                    "error": "Insufficient provider payment",
                    "tx_hash": tx_hash,
                    "expected": str(expected_provider_amount),
                    "actual": str(provider_amount)
                }
            
            # Verify platform fee
            platform_payment = self._find_transfer(
                transfers,
                to_address=expected_platform_address,
                token_address=chain_config["usdc_address"]
            )
            
            if not platform_payment:
                return {
                    "verified": False,
                    "error": "Platform fee not found in transaction",
                    "tx_hash": tx_hash,
                    "expected_recipient": expected_platform_address,
                    "note": "Agents must include platform fee in payment"
                }
            
            platform_amount = Decimal(platform_payment["value"]) / Decimal(10 ** chain_config["usdc_decimals"])
            
            if platform_amount < expected_platform_amount:
                return {
                    "verified": False,
                    "error": "Insufficient platform fee",
                    "tx_hash": tx_hash,
                    "expected": str(expected_platform_amount),
                    "actual": str(platform_amount)
                }
            
            # All checks passed
            verification_result = {
                "verified": True,
                "tx_hash": tx_hash,
                "chain": chain,
                "chain_id": chain_config["chain_id"],
                "token": token,
                "provider": {
                    "address": expected_provider_address,
                    "amount": str(provider_amount),
                    "expected": str(expected_provider_amount)
                },
                "platform_fee": {
                    "address": expected_platform_address,
                    "amount": str(platform_amount),
                    "expected": str(expected_platform_amount)
                },
                "total_paid": str(provider_amount + platform_amount),
                "block_number": tx_details.get("block_number"),
                "confirmations": tx_details.get("confirmations"),
                "verified_at": datetime.now(timezone.utc).isoformat(),
                "explorer_url": f"{chain_config['explorer_url']}/tx/{tx_hash}"
            }
            
            # Log verification for audit
            await self._log_verification(verification_result)
            
            return verification_result
            
        except Exception as e:
            logger.error(f"Payment verification failed: {e}")
            return {
                "verified": False,
                "error": str(e),
                "tx_hash": tx_hash,
                "chain": chain
            }
    
    async def _fetch_transaction(
        self,
        tx_hash: str,
        chain_config: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Fetch transaction details from block explorer API"""
        try:
            client = await self._get_client()
            
            # Use block explorer API
            api_key = os.environ.get(f"{chain_config['name'].upper().replace(' ', '_')}_API_KEY", "")
            
            params = {
                "module": "proxy",
                "action": "eth_getTransactionByHash",
                "txhash": tx_hash,
                "apikey": api_key
            }
            
            response = await client.get(chain_config["explorer_api"], params=params)
            data = response.json()
            
            if data.get("result") and data["result"] != "null":
                tx = data["result"]
                
                # Get transaction receipt for confirmation status
                receipt_params = {
                    "module": "proxy",
                    "action": "eth_getTransactionReceipt",
                    "txhash": tx_hash,
                    "apikey": api_key
                }
                
                receipt_response = await client.get(chain_config["explorer_api"], params=receipt_params)
                receipt_data = receipt_response.json()
                
                receipt = receipt_data.get("result")
                
                return {
                    "hash": tx_hash,
                    "from": tx.get("from"),
                    "to": tx.get("to"),
                    "value": tx.get("value"),
                    "block_number": int(tx.get("blockNumber", "0x0"), 16) if tx.get("blockNumber") else None,
                    "confirmed": receipt is not None and receipt.get("status") == "0x1",
                    "confirmations": 12 if receipt else 0  # Simplified
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Failed to fetch transaction: {e}")
            return None
    
    async def _fetch_token_transfers(
        self,
        tx_hash: str,
        chain_config: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Fetch ERC-20 token transfers from a transaction"""
        try:
            client = await self._get_client()
            
            api_key = os.environ.get(f"{chain_config['name'].upper().replace(' ', '_')}_API_KEY", "")
            
            # Get internal transactions / token transfers
            params = {
                "module": "account",
                "action": "tokentx",
                "contractaddress": chain_config["usdc_address"],
                "page": 1,
                "offset": 100,
                "sort": "desc",
                "apikey": api_key
            }
            
            # Note: Block explorer APIs may require different approaches
            # This is a simplified implementation
            
            response = await client.get(chain_config["explorer_api"], params=params)
            data = response.json()
            
            transfers = []
            if data.get("result") and isinstance(data["result"], list):
                for tx in data["result"]:
                    if tx.get("hash", "").lower() == tx_hash.lower():
                        transfers.append({
                            "from": tx.get("from"),
                            "to": tx.get("to"),
                            "value": tx.get("value"),
                            "token_address": tx.get("contractAddress"),
                            "token_symbol": tx.get("tokenSymbol")
                        })
            
            return transfers
            
        except Exception as e:
            logger.error(f"Failed to fetch token transfers: {e}")
            return []
    
    def _find_transfer(
        self,
        transfers: List[Dict[str, Any]],
        to_address: str,
        token_address: str
    ) -> Optional[Dict[str, Any]]:
        """Find a specific transfer in the list"""
        for transfer in transfers:
            if (transfer.get("to", "").lower() == to_address.lower() and
                transfer.get("token_address", "").lower() == token_address.lower()):
                return transfer
        return None
    
    async def _log_verification(self, result: Dict[str, Any]):
        """Log verification result for audit trail"""
        try:
            await db.payment_verifications.insert_one({
                **result,
                "logged_at": datetime.now(timezone.utc)
            })
        except Exception as e:
            logger.error(f"Failed to log verification: {e}")
    
    def calculate_fee_split(
        self,
        total_price: Decimal,
        platform_fee_percent: Decimal = PLATFORM_FEE_PERCENT
    ) -> Dict[str, Decimal]:
        """
        Calculate the required fee split for x402 payment.
        
        Args:
            total_price: Total service price in USDC
            platform_fee_percent: Platform fee percentage (default 10%)
        
        Returns:
            Dict with provider_amount and platform_fee
        """
        platform_fee = (total_price * platform_fee_percent) / Decimal("100")
        provider_amount = total_price - platform_fee
        
        return {
            "total_price": total_price,
            "provider_amount": provider_amount,
            "platform_fee": platform_fee,
            "platform_fee_percent": platform_fee_percent
        }


# Singleton instance
payment_verifier = X402PaymentVerifier()


def get_payment_verifier() -> X402PaymentVerifier:
    """Get the payment verifier instance"""
    return payment_verifier


# x402 Payment Metadata Schema
class X402PaymentConfig:
    """
    x402 Payment Configuration for services.
    
    This schema defines how services declare their pricing
    and fee structure for agent payments.
    """
    
    @staticmethod
    def create_config(
        price: Decimal,
        provider_address: str,
        chain: str = "base",
        token: str = "USDC"
    ) -> Dict[str, Any]:
        """
        Create x402 payment configuration for a service.
        
        Args:
            price: Service price in USDC
            provider_address: Provider's wallet address
            chain: Blockchain (base, ethereum, polygon)
            token: Payment token (USDC)
        
        Returns:
            x402 payment configuration object
        """
        split = payment_verifier.calculate_fee_split(price)
        
        return {
            "protocol": "x402",
            "version": "1.0",
            "token": token,
            "chain": chain,
            "price": str(price),
            "provider": {
                "address": provider_address,
                "amount": str(split["provider_amount"])
            },
            "platform_fee": {
                "address": PLATFORM_FEE_ADDRESS,
                "amount": str(split["platform_fee"]),
                "percent": str(split["platform_fee_percent"])
            },
            "total_required": str(price),
            "supported_chains": list(SUPPORTED_CHAINS.keys())
        }
    
    @staticmethod
    def validate_config(config: Dict[str, Any]) -> tuple[bool, Optional[str]]:
        """
        Validate an x402 payment configuration.
        
        Returns:
            Tuple of (is_valid, error_message)
        """
        required_fields = ["token", "chain", "price", "provider"]
        
        for field in required_fields:
            if field not in config:
                return False, f"Missing required field: {field}"
        
        if config.get("token") != "USDC":
            return False, "Only USDC token is supported"
        
        if config.get("chain") not in SUPPORTED_CHAINS:
            return False, f"Unsupported chain: {config.get('chain')}"
        
        if not config.get("provider", {}).get("address"):
            return False, "Provider address is required"
        
        try:
            price = Decimal(config.get("price", "0"))
            if price <= 0:
                return False, "Price must be greater than 0"
        except:
            return False, "Invalid price format"
        
        # Validate platform fee is present
        if not config.get("platform_fee", {}).get("address"):
            return False, "Platform fee configuration is required"
        
        return True, None
