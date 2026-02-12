"""
Base Blockchain Service - On-Chain USDC Payments

Implements:
- USDC transfers on Base Sepolia testnet
- 90/10 fee split (provider/platform)
- Transaction verification and monitoring
- Wallet balance checking

Base Sepolia Configuration:
- Chain ID: 84532 (0x14a34)
- USDC Contract: 0x036CbD53842c5426634E7929541eC2318f3dcf7e
- Block Explorer: https://sepolia.basescan.org

Deployment Note:
- Blockchain features are OPTIONAL and disabled by default
- Set BLOCKCHAIN_ENABLED=true in .env to enable
- Requires web3 package and RPC connection
"""

import os
import logging
import asyncio
from datetime import datetime, timezone
from typing import Optional, Dict, Any, Tuple
import json

from database import db

logger = logging.getLogger(__name__)

# Feature flag for blockchain functionality
BLOCKCHAIN_ENABLED = os.environ.get("BLOCKCHAIN_ENABLED", "false").lower() == "true"

# Conditional web3 imports - only load if blockchain is enabled
Web3 = None
Contract = None
Account = None

if BLOCKCHAIN_ENABLED:
    try:
        from web3 import Web3 as _Web3
        from web3.contract import Contract as _Contract
        from eth_account import Account as _Account
        Web3 = _Web3
        Contract = _Contract
        Account = _Account
        logger.info("Blockchain support enabled - web3 loaded successfully")
    except ImportError as e:
        logger.warning(f"Blockchain enabled but web3 not available: {e}")
        BLOCKCHAIN_ENABLED = False
else:
    logger.info("Blockchain support disabled (set BLOCKCHAIN_ENABLED=true to enable)")

# Base Sepolia Configuration
BASE_SEPOLIA_CONFIG = {
    "chain_id": 84532,
    "chain_id_hex": "0x14a34",
    "chain_name": "Base Sepolia",
    "rpc_url": os.environ.get("BASE_SEPOLIA_RPC", "https://sepolia.base.org"),
    "explorer_url": "https://sepolia.basescan.org",
    "usdc_address": "0x036CbD53842c5426634E7929541eC2318f3dcf7e",
    "usdc_decimals": 6,
    "native_currency": {
        "name": "Sepolia ETH",
        "symbol": "ETH",
        "decimals": 18
    }
}

# ERC-20 ABI for USDC interactions
ERC20_ABI = json.loads('''[
    {
        "constant": true,
        "inputs": [{"name": "_owner", "type": "address"}],
        "name": "balanceOf",
        "outputs": [{"name": "balance", "type": "uint256"}],
        "type": "function"
    },
    {
        "constant": false,
        "inputs": [
            {"name": "_to", "type": "address"},
            {"name": "_value", "type": "uint256"}
        ],
        "name": "transfer",
        "outputs": [{"name": "", "type": "bool"}],
        "type": "function"
    },
    {
        "constant": false,
        "inputs": [
            {"name": "_from", "type": "address"},
            {"name": "_to", "type": "address"},
            {"name": "_value", "type": "uint256"}
        ],
        "name": "transferFrom",
        "outputs": [{"name": "", "type": "bool"}],
        "type": "function"
    },
    {
        "constant": false,
        "inputs": [
            {"name": "_spender", "type": "address"},
            {"name": "_value", "type": "uint256"}
        ],
        "name": "approve",
        "outputs": [{"name": "", "type": "bool"}],
        "type": "function"
    },
    {
        "constant": true,
        "inputs": [
            {"name": "_owner", "type": "address"},
            {"name": "_spender", "type": "address"}
        ],
        "name": "allowance",
        "outputs": [{"name": "", "type": "uint256"}],
        "type": "function"
    },
    {
        "constant": true,
        "inputs": [],
        "name": "decimals",
        "outputs": [{"name": "", "type": "uint8"}],
        "type": "function"
    },
    {
        "constant": true,
        "inputs": [],
        "name": "symbol",
        "outputs": [{"name": "", "type": "string"}],
        "type": "function"
    }
]''')


class BaseBlockchainService:
    """
    Service for interacting with Base Sepolia blockchain.
    Handles USDC transfers, balance checks, and transaction verification.
    
    Feature Flag:
    - Set BLOCKCHAIN_ENABLED=true in .env to enable
    - When disabled, all methods return appropriate disabled responses
    """
    
    def __init__(self):
        self.config = BASE_SEPOLIA_CONFIG
        self.w3 = None
        self.usdc_contract = None
        self.platform_wallet: Optional[str] = None
        self.platform_account = None
        self._initialized = False
        self._enabled = BLOCKCHAIN_ENABLED
    
    @property
    def is_enabled(self) -> bool:
        """Check if blockchain features are enabled"""
        return self._enabled
    
    def initialize(self) -> bool:
        """Initialize Web3 connection and contracts"""
        if not self._enabled:
            logger.info("Blockchain service disabled - skipping initialization")
            return False
        
        if Web3 is None:
            logger.error("web3 package not available")
            return False
        
        try:
            # Connect to Base Sepolia
            self.w3 = Web3(Web3.HTTPProvider(self.config["rpc_url"]))
            
            if not self.w3.is_connected():
                logger.error("Failed to connect to Base Sepolia RPC")
                return False
            
            # Initialize USDC contract
            self.usdc_contract = self.w3.eth.contract(
                address=Web3.to_checksum_address(self.config["usdc_address"]),
                abi=ERC20_ABI
            )
            
            # Load platform wallet (for receiving fees)
            platform_private_key = os.environ.get("PLATFORM_WALLET_PRIVATE_KEY")
            if platform_private_key:
                self.platform_account = Account.from_key(platform_private_key)
                self.platform_wallet = self.platform_account.address
                logger.info(f"Platform wallet initialized: {self.platform_wallet[:10]}...")
            else:
                # Use a default address for development/demo
                self.platform_wallet = os.environ.get(
                    "PLATFORM_WALLET_ADDRESS",
                    "0x0000000000000000000000000000000000000000"
                )
                logger.warning("Platform wallet private key not set - using address only mode")
            
            self._initialized = True
            logger.info(f"Base blockchain service initialized - Chain ID: {self.config['chain_id']}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize blockchain service: {e}")
            return False
    
    @property
    def is_initialized(self) -> bool:
        return self._enabled and self._initialized and self.w3 is not None and self.w3.is_connected()
    
    def _disabled_response(self, method: str) -> Dict[str, Any]:
        """Return a standard disabled response"""
        return {
            "error": "Blockchain features are disabled",
            "enabled": False,
            "method": method,
            "message": "Set BLOCKCHAIN_ENABLED=true to enable on-chain payments"
        }
    
    def usdc_to_wei(self, amount: float) -> int:
        """Convert USDC amount to smallest units"""
        return int(amount * (10 ** self.config["usdc_decimals"]))
    
    def wei_to_usdc(self, amount: int) -> float:
        """Convert smallest units to USDC amount"""
        return amount / (10 ** self.config["usdc_decimals"])
    
    def get_explorer_tx_url(self, tx_hash: str) -> str:
        """Get block explorer URL for a transaction"""
        return f"{self.config['explorer_url']}/tx/{tx_hash}"
    
    def get_explorer_address_url(self, address: str) -> str:
        """Get block explorer URL for an address"""
        return f"{self.config['explorer_url']}/address/{address}"
    
    # ==================== Balance Operations ====================
    
    def get_usdc_balance(self, address: str) -> Dict[str, Any]:
        """Get USDC balance for an address"""
        if not self.is_initialized:
            return {"error": "Blockchain service not initialized", "balance": 0}
        
        try:
            checksum_address = Web3.to_checksum_address(address)
            balance_wei = self.usdc_contract.functions.balanceOf(checksum_address).call()
            balance_usdc = self.wei_to_usdc(balance_wei)
            
            return {
                "address": address,
                "balance_wei": balance_wei,
                "balance_usdc": balance_usdc,
                "symbol": "USDC",
                "decimals": self.config["usdc_decimals"]
            }
        except Exception as e:
            logger.error(f"Failed to get USDC balance: {e}")
            return {"error": str(e), "balance": 0}
    
    def get_eth_balance(self, address: str) -> Dict[str, Any]:
        """Get native ETH balance for gas"""
        if not self.is_initialized:
            return {"error": "Blockchain service not initialized", "balance": 0}
        
        try:
            checksum_address = Web3.to_checksum_address(address)
            balance_wei = self.w3.eth.get_balance(checksum_address)
            balance_eth = self.w3.from_wei(balance_wei, 'ether')
            
            return {
                "address": address,
                "balance_wei": balance_wei,
                "balance_eth": float(balance_eth),
                "symbol": "ETH"
            }
        except Exception as e:
            logger.error(f"Failed to get ETH balance: {e}")
            return {"error": str(e), "balance": 0}
    
    # ==================== Transaction Building ====================
    
    def build_transfer_tx(
        self,
        from_address: str,
        to_address: str,
        amount_usdc: float
    ) -> Dict[str, Any]:
        """
        Build a USDC transfer transaction for signing by the user's wallet.
        Returns transaction data that can be signed client-side.
        """
        if not self.is_initialized:
            return {"error": "Blockchain service not initialized"}
        
        try:
            from_address = Web3.to_checksum_address(from_address)
            to_address = Web3.to_checksum_address(to_address)
            amount_wei = self.usdc_to_wei(amount_usdc)
            
            # Build the transfer transaction
            tx_data = self.usdc_contract.functions.transfer(
                to_address,
                amount_wei
            ).build_transaction({
                'chainId': self.config["chain_id"],
                'from': from_address,
                'nonce': self.w3.eth.get_transaction_count(from_address),
                'gas': 100000,  # Standard ERC-20 transfer gas
                'gasPrice': self.w3.eth.gas_price
            })
            
            return {
                "to": self.config["usdc_address"],
                "data": tx_data["data"],
                "value": "0x0",
                "gas": hex(tx_data["gas"]),
                "gasPrice": hex(tx_data["gasPrice"]),
                "chainId": hex(self.config["chain_id"]),
                "nonce": hex(tx_data["nonce"]),
                "from": from_address,
                "amount_usdc": amount_usdc,
                "amount_wei": amount_wei,
                "recipient": to_address
            }
        except Exception as e:
            logger.error(f"Failed to build transfer transaction: {e}")
            return {"error": str(e)}
    
    def build_split_payment_txs(
        self,
        from_address: str,
        provider_address: str,
        total_amount_usdc: float,
        provider_percent: float = 90.0
    ) -> Dict[str, Any]:
        """
        Build transactions for a split payment (90/10 by default).
        Returns two transaction objects for provider and platform.
        """
        if not self.is_initialized:
            return {"error": "Blockchain service not initialized"}
        
        try:
            # Calculate split
            provider_amount = total_amount_usdc * (provider_percent / 100)
            platform_amount = total_amount_usdc - provider_amount
            
            from_address = Web3.to_checksum_address(from_address)
            provider_address = Web3.to_checksum_address(provider_address)
            platform_address = Web3.to_checksum_address(self.platform_wallet)
            
            nonce = self.w3.eth.get_transaction_count(from_address)
            gas_price = self.w3.eth.gas_price
            
            # Build provider transfer
            provider_tx = self.usdc_contract.functions.transfer(
                provider_address,
                self.usdc_to_wei(provider_amount)
            ).build_transaction({
                'chainId': self.config["chain_id"],
                'from': from_address,
                'nonce': nonce,
                'gas': 100000,
                'gasPrice': gas_price
            })
            
            # Build platform fee transfer
            platform_tx = self.usdc_contract.functions.transfer(
                platform_address,
                self.usdc_to_wei(platform_amount)
            ).build_transaction({
                'chainId': self.config["chain_id"],
                'from': from_address,
                'nonce': nonce + 1,
                'gas': 100000,
                'gasPrice': gas_price
            })
            
            return {
                "total_amount_usdc": total_amount_usdc,
                "provider_amount_usdc": provider_amount,
                "platform_amount_usdc": platform_amount,
                "provider_percent": provider_percent,
                "platform_percent": 100 - provider_percent,
                "provider_tx": {
                    "to": self.config["usdc_address"],
                    "data": provider_tx["data"],
                    "value": "0x0",
                    "gas": hex(provider_tx["gas"]),
                    "gasPrice": hex(provider_tx["gasPrice"]),
                    "chainId": hex(self.config["chain_id"]),
                    "nonce": hex(provider_tx["nonce"]),
                    "from": from_address,
                    "recipient": provider_address,
                    "amount_usdc": provider_amount
                },
                "platform_tx": {
                    "to": self.config["usdc_address"],
                    "data": platform_tx["data"],
                    "value": "0x0",
                    "gas": hex(platform_tx["gas"]),
                    "gasPrice": hex(platform_tx["gasPrice"]),
                    "chainId": hex(self.config["chain_id"]),
                    "nonce": hex(platform_tx["nonce"]),
                    "from": from_address,
                    "recipient": platform_address,
                    "amount_usdc": platform_amount
                },
                "gas_estimate_eth": self.w3.from_wei(gas_price * 200000, 'ether')
            }
        except Exception as e:
            logger.error(f"Failed to build split payment transactions: {e}")
            return {"error": str(e)}
    
    # ==================== Transaction Verification ====================
    
    def get_transaction(self, tx_hash: str) -> Dict[str, Any]:
        """Get transaction details by hash"""
        if not self.is_initialized:
            return {"error": "Blockchain service not initialized"}
        
        try:
            tx = self.w3.eth.get_transaction(tx_hash)
            
            if tx is None:
                return {"error": "Transaction not found", "tx_hash": tx_hash}
            
            return {
                "tx_hash": tx_hash,
                "from": tx["from"],
                "to": tx["to"],
                "value": str(tx["value"]),
                "gas": tx["gas"],
                "gasPrice": str(tx["gasPrice"]),
                "nonce": tx["nonce"],
                "blockNumber": tx.get("blockNumber"),
                "status": "pending" if tx.get("blockNumber") is None else "mined",
                "explorer_url": self.get_explorer_tx_url(tx_hash)
            }
        except Exception as e:
            logger.error(f"Failed to get transaction: {e}")
            return {"error": str(e)}
    
    def get_transaction_receipt(self, tx_hash: str) -> Dict[str, Any]:
        """Get transaction receipt for confirmation status"""
        if not self.is_initialized:
            return {"error": "Blockchain service not initialized"}
        
        try:
            receipt = self.w3.eth.get_transaction_receipt(tx_hash)
            
            if receipt is None:
                return {
                    "tx_hash": tx_hash,
                    "status": "pending",
                    "confirmed": False
                }
            
            current_block = self.w3.eth.block_number
            confirmations = current_block - receipt["blockNumber"]
            
            return {
                "tx_hash": tx_hash,
                "status": "success" if receipt["status"] == 1 else "failed",
                "confirmed": confirmations >= 12,
                "confirmations": confirmations,
                "blockNumber": receipt["blockNumber"],
                "gasUsed": receipt["gasUsed"],
                "effectiveGasPrice": str(receipt.get("effectiveGasPrice", 0)),
                "explorer_url": self.get_explorer_tx_url(tx_hash)
            }
        except Exception as e:
            logger.error(f"Failed to get transaction receipt: {e}")
            return {"error": str(e)}
    
    async def wait_for_confirmation(
        self,
        tx_hash: str,
        required_confirmations: int = 12,
        timeout_seconds: int = 300
    ) -> Dict[str, Any]:
        """Wait for transaction confirmation"""
        if not self.is_initialized:
            return {"error": "Blockchain service not initialized"}
        
        start_time = datetime.now(timezone.utc)
        check_interval = 5  # seconds
        
        while True:
            receipt = self.get_transaction_receipt(tx_hash)
            
            if "error" not in receipt:
                if receipt.get("confirmed"):
                    return {
                        "tx_hash": tx_hash,
                        "status": "confirmed",
                        "confirmations": receipt["confirmations"],
                        "blockNumber": receipt["blockNumber"]
                    }
                
                if receipt.get("status") == "failed":
                    return {
                        "tx_hash": tx_hash,
                        "status": "failed",
                        "error": "Transaction reverted"
                    }
            
            # Check timeout
            elapsed = (datetime.now(timezone.utc) - start_time).total_seconds()
            if elapsed > timeout_seconds:
                return {
                    "tx_hash": tx_hash,
                    "status": "timeout",
                    "error": f"Transaction not confirmed within {timeout_seconds}s"
                }
            
            await asyncio.sleep(check_interval)
    
    # ==================== Payment Recording ====================
    
    async def record_payment(
        self,
        payment_id: str,
        agent_address: str,
        provider_address: str,
        service_id: str,
        total_amount_usdc: float,
        provider_tx_hash: Optional[str] = None,
        platform_tx_hash: Optional[str] = None
    ) -> Dict[str, Any]:
        """Record a payment in the database"""
        try:
            provider_amount = total_amount_usdc * 0.9
            platform_amount = total_amount_usdc * 0.1
            
            payment_doc = {
                "payment_id": payment_id,
                "agent_address": agent_address.lower(),
                "provider_address": provider_address.lower(),
                "platform_address": self.platform_wallet.lower() if self.platform_wallet else None,
                "service_id": service_id,
                "chain_id": self.config["chain_id"],
                "chain_name": self.config["chain_name"],
                "token_address": self.config["usdc_address"],
                "token_symbol": "USDC",
                "total_amount_usdc": total_amount_usdc,
                "provider_amount_usdc": provider_amount,
                "platform_amount_usdc": platform_amount,
                "provider_percent": 90,
                "platform_percent": 10,
                "provider_tx_hash": provider_tx_hash,
                "platform_tx_hash": platform_tx_hash,
                "status": "pending",
                "confirmations": 0,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "confirmed_at": None,
                "explorer_url": self.get_explorer_tx_url(provider_tx_hash) if provider_tx_hash else None
            }
            
            await db.onchain_payments.insert_one(payment_doc)
            
            return payment_doc
            
        except Exception as e:
            logger.error(f"Failed to record payment: {e}")
            return {"error": str(e)}
    
    async def update_payment_status(
        self,
        payment_id: str,
        status: str,
        provider_tx_hash: Optional[str] = None,
        platform_tx_hash: Optional[str] = None,
        confirmations: int = 0
    ) -> bool:
        """Update payment status in database"""
        try:
            update = {
                "status": status,
                "confirmations": confirmations,
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
            
            if provider_tx_hash:
                update["provider_tx_hash"] = provider_tx_hash
                update["explorer_url"] = self.get_explorer_tx_url(provider_tx_hash)
            
            if platform_tx_hash:
                update["platform_tx_hash"] = platform_tx_hash
            
            if status == "confirmed":
                update["confirmed_at"] = datetime.now(timezone.utc).isoformat()
            
            await db.onchain_payments.update_one(
                {"payment_id": payment_id},
                {"$set": update}
            )
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to update payment status: {e}")
            return False


# Global service instance
base_blockchain_service = BaseBlockchainService()


def get_blockchain_service() -> BaseBlockchainService:
    """Get or initialize the blockchain service"""
    if not base_blockchain_service.is_initialized:
        base_blockchain_service.initialize()
    return base_blockchain_service
