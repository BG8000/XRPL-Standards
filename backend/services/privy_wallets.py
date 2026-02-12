"""
Privy Server Wallets Service - AI Agent Wallet Management

Implements:
- Server-side wallet creation for AI agents via REST API
- Transaction signing without direct RPC access
- ERC-4337 UserOperation signing
- Wallet balance and status tracking

This service enables AI agents to have their own blockchain wallets
that can be controlled programmatically without exposing private keys.

Deployment Note:
- Requires PRIVY_APP_ID and PRIVY_APP_SECRET in environment
- All operations use REST API (K8s compatible)
"""

import os
import base64
import logging
import httpx
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from database import db

logger = logging.getLogger(__name__)

# Feature flag for Privy wallet functionality
PRIVY_ENABLED = bool(os.environ.get("PRIVY_APP_ID")) and bool(os.environ.get("PRIVY_APP_SECRET"))


class PrivyWalletsService:
    """
    Service for managing AI agent wallets via Privy REST API.
    All operations are performed via HTTP - no RPC required.
    """
    
    def __init__(self):
        self.app_id = os.environ.get("PRIVY_APP_ID", "")
        self.app_secret = os.environ.get("PRIVY_APP_SECRET", "")
        self.base_url = "https://api.privy.io/v1"
        self._enabled = PRIVY_ENABLED
        self._http_client: Optional[httpx.AsyncClient] = None
    
    @property
    def is_enabled(self) -> bool:
        """Check if Privy wallet features are enabled"""
        return self._enabled
    
    def _get_auth_headers(self) -> Dict[str, str]:
        """Create authentication headers for Privy API"""
        credentials = f"{self.app_id}:{self.app_secret}"
        encoded = base64.b64encode(credentials.encode()).decode()
        return {
            "Authorization": f"Basic {encoded}",
            "privy-app-id": self.app_id,
            "Content-Type": "application/json"
        }
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client"""
        if self._http_client is None or self._http_client.is_closed:
            self._http_client = httpx.AsyncClient(timeout=30.0)
        return self._http_client
    
    async def close(self):
        """Close HTTP client"""
        if self._http_client and not self._http_client.is_closed:
            await self._http_client.aclose()
    
    def _disabled_response(self, method: str) -> Dict[str, Any]:
        """Return standard disabled response"""
        return {
            "error": "Privy wallet features are disabled",
            "enabled": False,
            "method": method,
            "message": "Set PRIVY_APP_ID and PRIVY_APP_SECRET to enable agent wallets"
        }
    
    async def create_wallet(
        self,
        agent_id: str,
        agent_name: str,
        chain_type: str = "ethereum"
    ) -> Dict[str, Any]:
        """
        Create a new wallet for an AI agent.
        
        Args:
            agent_id: Unique identifier for the agent
            agent_name: Human-readable agent name
            chain_type: Blockchain type (ethereum, base, etc.)
        
        Returns:
            Wallet details including address and privy_wallet_id
        """
        if not self._enabled:
            return self._disabled_response("create_wallet")
        
        try:
            client = await self._get_client()
            
            # Check if agent already has a wallet
            existing = await db.agent_wallets.find_one({
                "agent_id": agent_id,
                "chain_type": chain_type
            }, {"_id": 0})
            
            if existing:
                logger.info(f"Wallet already exists for agent {agent_id}")
                return {
                    "status": "exists",
                    "wallet_address": existing.get("wallet_address"),
                    "privy_wallet_id": existing.get("privy_wallet_id"),
                    "agent_id": agent_id,
                    "chain_type": chain_type
                }
            
            # Create wallet via Privy API
            payload = {
                "chain_type": chain_type
            }
            
            response = await client.post(
                f"{self.base_url}/wallets",
                headers=self._get_auth_headers(),
                json=payload
            )
            
            if response.status_code != 200:
                logger.error(f"Privy API error: {response.status_code} - {response.text}")
                raise Exception(f"Privy API error: {response.status_code}")
            
            wallet_data = response.json()
            
            # Store wallet in database
            wallet_doc = {
                "agent_id": agent_id,
                "agent_name": agent_name,
                "privy_wallet_id": wallet_data.get("id"),
                "wallet_address": wallet_data.get("address"),
                "chain_type": chain_type,
                "is_active": True,
                "created_at": datetime.now(timezone.utc),
                "updated_at": datetime.now(timezone.utc),
                "balance_wei": "0",
                "transaction_count": 0
            }
            
            await db.agent_wallets.insert_one(wallet_doc)
            
            logger.info(f"Created wallet for agent {agent_id}: {wallet_data.get('address')}")
            
            return {
                "status": "created",
                "wallet_address": wallet_data.get("address"),
                "privy_wallet_id": wallet_data.get("id"),
                "agent_id": agent_id,
                "agent_name": agent_name,
                "chain_type": chain_type
            }
            
        except Exception as e:
            logger.error(f"Failed to create wallet: {e}")
            raise
    
    async def sign_message(
        self,
        wallet_id: str,
        message: str,
        encoding: str = "utf-8"
    ) -> Dict[str, Any]:
        """
        Sign a message using an agent's wallet.
        
        Args:
            wallet_id: Privy wallet ID
            message: Message to sign
            encoding: Message encoding (utf-8 or hex)
        
        Returns:
            Signature and encoding details
        """
        if not self._enabled:
            return self._disabled_response("sign_message")
        
        try:
            client = await self._get_client()
            
            payload = {
                "method": "personal_sign",
                "params": {
                    "message": message,
                    "encoding": encoding
                }
            }
            
            response = await client.post(
                f"{self.base_url}/wallets/{wallet_id}/rpc",
                headers=self._get_auth_headers(),
                json=payload
            )
            
            if response.status_code != 200:
                raise Exception(f"Privy signing error: {response.status_code}")
            
            result = response.json()
            
            # Update last used timestamp
            await db.agent_wallets.update_one(
                {"privy_wallet_id": wallet_id},
                {"$set": {"updated_at": datetime.now(timezone.utc)}}
            )
            
            return {
                "signature": result.get("data", {}).get("signature"),
                "encoding": result.get("data", {}).get("encoding", "hex")
            }
            
        except Exception as e:
            logger.error(f"Failed to sign message: {e}")
            raise
    
    async def sign_user_operation(
        self,
        wallet_id: str,
        user_operation: Dict[str, Any],
        entry_point: str,
        chain_id: int
    ) -> Dict[str, Any]:
        """
        Sign an ERC-4337 UserOperation for account abstraction.
        
        Args:
            wallet_id: Privy wallet ID
            user_operation: The UserOperation to sign
            entry_point: EntryPoint contract address
            chain_id: Chain ID for the operation
        
        Returns:
            Signed UserOperation with signature
        """
        if not self._enabled:
            return self._disabled_response("sign_user_operation")
        
        try:
            client = await self._get_client()
            
            payload = {
                "method": "eth_signUserOperation",
                "params": {
                    "user_operation": user_operation,
                    "entry_point": entry_point,
                    "chain_id": str(chain_id)
                }
            }
            
            response = await client.post(
                f"{self.base_url}/wallets/{wallet_id}/rpc",
                headers=self._get_auth_headers(),
                json=payload
            )
            
            if response.status_code != 200:
                raise Exception(f"Privy UserOp signing error: {response.status_code}")
            
            result = response.json()
            
            logger.info(f"Signed UserOperation for wallet {wallet_id}")
            
            return {
                "signature": result.get("data", {}).get("signature"),
                "user_operation": user_operation
            }
            
        except Exception as e:
            logger.error(f"Failed to sign UserOperation: {e}")
            raise
    
    async def get_wallet_balance(
        self,
        wallet_id: str,
        chain_type: str = "ethereum"
    ) -> Dict[str, Any]:
        """
        Get wallet balance via Privy API.
        
        Args:
            wallet_id: Privy wallet ID
            chain_type: Blockchain type
        
        Returns:
            Balance in native currency and USD
        """
        if not self._enabled:
            return self._disabled_response("get_wallet_balance")
        
        try:
            client = await self._get_client()
            
            response = await client.get(
                f"{self.base_url}/wallets/{wallet_id}/balance",
                headers=self._get_auth_headers(),
                params={"chain": chain_type}
            )
            
            if response.status_code != 200:
                raise Exception(f"Privy balance error: {response.status_code}")
            
            result = response.json()
            
            # Update cached balance
            await db.agent_wallets.update_one(
                {"privy_wallet_id": wallet_id},
                {"$set": {
                    "balance_wei": result.get("balance", "0"),
                    "updated_at": datetime.now(timezone.utc)
                }}
            )
            
            return {
                "balance": result.get("balance", "0"),
                "balance_formatted": result.get("balance_formatted", "0"),
                "balance_usd": result.get("balance_usd", 0)
            }
            
        except Exception as e:
            logger.error(f"Failed to get balance: {e}")
            raise
    
    async def list_agent_wallets(
        self,
        agent_id: Optional[str] = None,
        limit: int = 50
    ) -> List[Dict[str, Any]]:
        """
        List wallets for agents.
        
        Args:
            agent_id: Optional filter by agent ID
            limit: Maximum number of results
        
        Returns:
            List of wallet records
        """
        query = {}
        if agent_id:
            query["agent_id"] = agent_id
        
        cursor = db.agent_wallets.find(query, {"_id": 0}).limit(limit)
        wallets = await cursor.to_list(length=limit)
        
        return wallets
    
    async def get_wallet_by_agent(
        self,
        agent_id: str,
        chain_type: str = "ethereum"
    ) -> Optional[Dict[str, Any]]:
        """
        Get wallet for a specific agent.
        
        Args:
            agent_id: Agent identifier
            chain_type: Blockchain type
        
        Returns:
            Wallet details or None
        """
        wallet = await db.agent_wallets.find_one({
            "agent_id": agent_id,
            "chain_type": chain_type
        }, {"_id": 0})
        
        return wallet


# Singleton instance
privy_wallets_service = PrivyWalletsService()


def get_privy_wallets_service() -> PrivyWalletsService:
    """Get the Privy wallets service instance"""
    return privy_wallets_service
