"""
XRPL Service Module - Real XRP Ledger Testnet Integration
Handles wallet operations, escrow transactions, and balance queries
"""

from xrpl.asyncio.clients import AsyncJsonRpcClient
from xrpl.asyncio.transaction import submit_and_wait
from xrpl.asyncio.account import get_balance
from xrpl.wallet import Wallet
from xrpl.models.transactions import EscrowCreate, EscrowFinish, EscrowCancel
from xrpl.models.requests import AccountInfo, AccountTx, AccountObjects
from xrpl.utils import xrp_to_drops, drops_to_xrp
from xrpl.core.keypairs import generate_seed, derive_keypair, derive_classic_address
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any
import logging
import httpx
import asyncio

logger = logging.getLogger(__name__)

# XRPL Testnet Configuration
TESTNET_URL = "https://s.altnet.rippletest.net:51234"
FAUCET_URL = "https://faucet.altnet.rippletest.net/accounts"
RIPPLE_EPOCH = 946684800  # Jan 1, 2000 00:00:00 UTC

class XRPLService:
    def __init__(self):
        self.testnet_url = TESTNET_URL
    
    def _get_client(self):
        """Create a fresh client for each request"""
        return AsyncJsonRpcClient(self.testnet_url)
    
    async def generate_funded_wallet(self) -> Dict[str, Any]:
        """
        Generate a new wallet and fund it from the testnet faucet.
        Returns wallet address, seed, and initial balance.
        """
        try:
            # Generate seed and derive keys manually
            seed = generate_seed()
            public_key, private_key = derive_keypair(seed)
            address = derive_classic_address(public_key)
            
            # Fund via faucet using httpx
            async with httpx.AsyncClient(timeout=30.0) as http_client:
                response = await http_client.post(
                    FAUCET_URL,
                    json={"destination": address, "xrpAmount": "1000"}
                )
                
                if response.status_code != 200:
                    # Try alternative funding method
                    response = await http_client.post(
                        FAUCET_URL,
                        json={"destination": address}
                    )
            
            # Wait a moment for funding to complete
            await asyncio.sleep(2)
            
            # Get balance
            client = self._get_client()
            try:
                balance = await get_balance(address, client)
                balance_xrp = drops_to_xrp(str(balance))
            except Exception as e:
                logger.warning(f"Could not fetch balance immediately: {e}")
                balance_xrp = "1000"  # Default testnet faucet amount
            
            logger.info(f"Generated funded wallet: {address} with {balance_xrp} XRP")
            
            return {
                "success": True,
                "address": address,
                "seed": seed,
                "public_key": public_key,
                "balance_xrp": balance_xrp,
                "network": "testnet"
            }
        except Exception as e:
            logger.error(f"Failed to generate funded wallet: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_account_balance(self, address: str) -> Dict[str, Any]:
        """
        Get the XRP balance for an account from the ledger.
        """
        client = self._get_client()
        try:
            balance = await get_balance(address, client)
            balance_xrp = drops_to_xrp(str(balance))
            
            return {
                "success": True,
                "address": address,
                "balance_xrp": balance_xrp,
                "balance_drops": str(balance),
                "network": "testnet"
            }
        except Exception as e:
            logger.error(f"Failed to get balance for {address}: {e}")
            return {
                "success": False,
                "error": str(e),
                "address": address
            }
    
    async def get_account_info(self, address: str) -> Dict[str, Any]:
        """
        Get detailed account information from the ledger.
        """
        client = self._get_client()
        try:
            request = AccountInfo(account=address, ledger_index="validated")
            response = await client.request(request)
            
            if response.is_successful():
                account_data = response.result.get("account_data", {})
                return {
                    "success": True,
                    "address": address,
                    "balance_xrp": drops_to_xrp(account_data.get("Balance", "0")),
                    "sequence": account_data.get("Sequence", 0),
                    "owner_count": account_data.get("OwnerCount", 0),
                    "network": "testnet"
                }
            else:
                return {
                    "success": False,
                    "error": "Account not found or not activated"
                }
        except Exception as e:
            logger.error(f"Failed to get account info for {address}: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def create_escrow(
        self,
        sender_seed: str,
        recipient_address: str,
        amount_xrp: float,
        release_after_seconds: int = 60,
        cancel_after_seconds: int = 86400
    ) -> Dict[str, Any]:
        """
        Create an escrow transaction on the XRPL.
        """
        client = self._get_client()
        try:
            sender_wallet = Wallet.from_seed(sender_seed)
            
            # Calculate finish and cancel times
            now = datetime.now(timezone.utc)
            finish_after = int((now + timedelta(seconds=release_after_seconds)).timestamp()) - RIPPLE_EPOCH
            cancel_after = int((now + timedelta(seconds=cancel_after_seconds)).timestamp()) - RIPPLE_EPOCH
            
            # Create escrow transaction
            escrow_create = EscrowCreate(
                account=sender_wallet.address,
                destination=recipient_address,
                amount=xrp_to_drops(amount_xrp),
                finish_after=finish_after,
                cancel_after=cancel_after
            )
            
            # Submit and wait for validation
            response = await submit_and_wait(escrow_create, client, sender_wallet)
            
            if response.is_successful():
                result = response.result
                tx_hash = result.get("hash", "")
                sequence = result.get("Sequence", 0)
                
                logger.info(f"Escrow created: {tx_hash}, sequence: {sequence}")
                
                return {
                    "success": True,
                    "tx_hash": tx_hash,
                    "sequence": sequence,
                    "sender": sender_wallet.address,
                    "recipient": recipient_address,
                    "amount_xrp": amount_xrp,
                    "finish_after": finish_after + RIPPLE_EPOCH,
                    "cancel_after": cancel_after + RIPPLE_EPOCH,
                    "status": "created",
                    "network": "testnet",
                    "explorer_url": f"https://testnet.xrpl.org/transactions/{tx_hash}"
                }
            else:
                return {
                    "success": False,
                    "error": response.result.get("engine_result_message", "Transaction failed")
                }
                
        except Exception as e:
            logger.error(f"Failed to create escrow: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def finish_escrow(
        self,
        finisher_seed: str,
        escrow_owner: str,
        escrow_sequence: int
    ) -> Dict[str, Any]:
        """
        Complete/finish an escrow transaction, releasing funds to recipient.
        """
        client = self._get_client()
        try:
            finisher_wallet = Wallet.from_seed(finisher_seed)
            
            escrow_finish = EscrowFinish(
                account=finisher_wallet.address,
                owner=escrow_owner,
                offer_sequence=escrow_sequence
            )
            
            response = await submit_and_wait(escrow_finish, client, finisher_wallet)
            
            if response.is_successful():
                tx_hash = response.result.get("hash", "")
                logger.info(f"Escrow finished: {tx_hash}")
                
                return {
                    "success": True,
                    "tx_hash": tx_hash,
                    "status": "released",
                    "network": "testnet",
                    "explorer_url": f"https://testnet.xrpl.org/transactions/{tx_hash}"
                }
            else:
                error_msg = response.result.get("engine_result_message", "Transaction failed")
                if "tecNO_PERMISSION" in str(response.result):
                    error_msg = "Escrow release time has not yet passed"
                return {
                    "success": False,
                    "error": error_msg
                }
                
        except Exception as e:
            logger.error(f"Failed to finish escrow: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def cancel_escrow(
        self,
        canceller_seed: str,
        escrow_owner: str,
        escrow_sequence: int
    ) -> Dict[str, Any]:
        """
        Cancel an escrow transaction, returning funds to sender.
        """
        client = self._get_client()
        try:
            canceller_wallet = Wallet.from_seed(canceller_seed)
            
            escrow_cancel = EscrowCancel(
                account=canceller_wallet.address,
                owner=escrow_owner,
                offer_sequence=escrow_sequence
            )
            
            response = await submit_and_wait(escrow_cancel, client, canceller_wallet)
            
            if response.is_successful():
                tx_hash = response.result.get("hash", "")
                logger.info(f"Escrow cancelled: {tx_hash}")
                
                return {
                    "success": True,
                    "tx_hash": tx_hash,
                    "status": "cancelled",
                    "network": "testnet",
                    "explorer_url": f"https://testnet.xrpl.org/transactions/{tx_hash}"
                }
            else:
                return {
                    "success": False,
                    "error": response.result.get("engine_result_message", "Transaction failed")
                }
                
        except Exception as e:
            logger.error(f"Failed to cancel escrow: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_account_escrows(self, address: str) -> Dict[str, Any]:
        """
        Get all pending escrow objects for an account.
        """
        client = self._get_client()
        try:
            request = AccountObjects(
                account=address,
                ledger_index="validated",
                type="escrow"
            )
            response = await client.request(request)
            
            if response.is_successful():
                escrows = []
                for obj in response.result.get("account_objects", []):
                    escrows.append({
                        "destination": obj.get("Destination"),
                        "amount_xrp": drops_to_xrp(obj.get("Amount", "0")),
                        "finish_after": obj.get("FinishAfter"),
                        "cancel_after": obj.get("CancelAfter"),
                        "sequence": obj.get("Sequence"),
                        "previous_txn_id": obj.get("PreviousTxnID")
                    })
                
                return {
                    "success": True,
                    "address": address,
                    "escrows": escrows,
                    "count": len(escrows)
                }
            else:
                return {
                    "success": False,
                    "error": "Failed to fetch escrows"
                }
                
        except Exception as e:
            logger.error(f"Failed to get escrows for {address}: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_transaction_history(self, address: str, limit: int = 20) -> Dict[str, Any]:
        """
        Get recent transaction history for an account.
        """
        client = self._get_client()
        try:
            request = AccountTx(
                account=address,
                ledger_index_min=-1,
                ledger_index_max=-1,
                limit=limit
            )
            response = await client.request(request)
            
            if response.is_successful():
                transactions = []
                for tx_obj in response.result.get("transactions", []):
                    tx = tx_obj.get("tx", {})
                    amount = tx.get("Amount")
                    if isinstance(amount, str):
                        amount = drops_to_xrp(amount)
                    else:
                        amount = None
                    
                    transactions.append({
                        "hash": tx.get("hash"),
                        "type": tx.get("TransactionType"),
                        "account": tx.get("Account"),
                        "destination": tx.get("Destination"),
                        "amount": amount,
                        "date": tx.get("date"),
                        "validated": tx_obj.get("validated", False)
                    })
                
                return {
                    "success": True,
                    "address": address,
                    "transactions": transactions,
                    "count": len(transactions)
                }
            else:
                return {
                    "success": False,
                    "error": "Failed to fetch transactions"
                }
                
        except Exception as e:
            logger.error(f"Failed to get transactions for {address}: {e}")
            return {
                "success": False,
                "error": str(e)
            }


# Singleton instance
xrpl_service = XRPLService()
