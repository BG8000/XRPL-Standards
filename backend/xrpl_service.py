"""
XRPL Service Module - Real XRP Ledger Testnet Integration
Handles wallet operations, escrow transactions, and balance queries
"""

import asyncio
from xrpl.asyncio.clients import AsyncJsonRpcClient
from xrpl.asyncio.transaction import submit_and_wait
from xrpl.asyncio.account import get_balance
from xrpl.wallet import Wallet, generate_faucet_wallet
from xrpl.models.transactions import Payment, EscrowCreate, EscrowFinish, EscrowCancel
from xrpl.models.requests import AccountInfo, AccountTx, AccountObjects
from xrpl.utils import xrp_to_drops, drops_to_xrp
from xrpl.core.keypairs import generate_seed
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)

# XRPL Testnet Configuration
TESTNET_URL = "https://s.altnet.rippletest.net:51234"
RIPPLE_EPOCH = 946684800  # Jan 1, 2000 00:00:00 UTC

class XRPLService:
    def __init__(self):
        self.client = AsyncJsonRpcClient(TESTNET_URL)
    
    async def generate_funded_wallet(self) -> Dict[str, Any]:
        """
        Generate a new wallet and fund it from the testnet faucet.
        Returns wallet address, seed, and initial balance.
        """
        try:
            # Generate wallet and fund via faucet
            wallet = await generate_faucet_wallet(self.client, debug=False)
            
            # Get the funded balance
            balance = await get_balance(wallet.address, self.client)
            balance_xrp = drops_to_xrp(str(balance))
            
            logger.info(f"Generated funded wallet: {wallet.address} with {balance_xrp} XRP")
            
            return {
                "success": True,
                "address": wallet.address,
                "seed": wallet.seed,
                "public_key": wallet.public_key,
                "balance_xrp": balance_xrp,
                "balance_drops": str(balance),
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
        try:
            balance = await get_balance(address, self.client)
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
        try:
            request = AccountInfo(account=address, ledger_index="validated")
            response = await self.client.request(request)
            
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
        cancel_after_seconds: int = 86400  # 24 hours default
    ) -> Dict[str, Any]:
        """
        Create an escrow transaction on the XRPL.
        
        Args:
            sender_seed: The sender's wallet seed
            recipient_address: The destination address
            amount_xrp: Amount to escrow in XRP
            release_after_seconds: Seconds until escrow can be finished (default 60s for demo)
            cancel_after_seconds: Seconds until escrow can be cancelled
        
        Returns:
            Transaction result with escrow details
        """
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
            response = await submit_and_wait(escrow_create, self.client, sender_wallet)
            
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
        
        Args:
            finisher_seed: The wallet seed of the account finishing the escrow
            escrow_owner: The address that created the escrow
            escrow_sequence: The sequence number of the escrow
        
        Returns:
            Transaction result
        """
        try:
            finisher_wallet = Wallet.from_seed(finisher_seed)
            
            escrow_finish = EscrowFinish(
                account=finisher_wallet.address,
                owner=escrow_owner,
                offer_sequence=escrow_sequence
            )
            
            response = await submit_and_wait(escrow_finish, self.client, finisher_wallet)
            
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
                # Check if escrow time hasn't passed yet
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
        Only works after the cancel_after time has passed.
        """
        try:
            canceller_wallet = Wallet.from_seed(canceller_seed)
            
            escrow_cancel = EscrowCancel(
                account=canceller_wallet.address,
                owner=escrow_owner,
                offer_sequence=escrow_sequence
            )
            
            response = await submit_and_wait(escrow_cancel, self.client, canceller_wallet)
            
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
        try:
            request = AccountObjects(
                account=address,
                ledger_index="validated",
                type="escrow"
            )
            response = await self.client.request(request)
            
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
    
    async def send_payment(
        self,
        sender_seed: str,
        recipient_address: str,
        amount_xrp: float
    ) -> Dict[str, Any]:
        """
        Send a direct XRP payment.
        """
        try:
            sender_wallet = Wallet.from_seed(sender_seed)
            
            payment = Payment(
                account=sender_wallet.address,
                destination=recipient_address,
                amount=xrp_to_drops(amount_xrp)
            )
            
            response = await submit_and_wait(payment, self.client, sender_wallet)
            
            if response.is_successful():
                tx_hash = response.result.get("hash", "")
                
                return {
                    "success": True,
                    "tx_hash": tx_hash,
                    "sender": sender_wallet.address,
                    "recipient": recipient_address,
                    "amount_xrp": amount_xrp,
                    "network": "testnet",
                    "explorer_url": f"https://testnet.xrpl.org/transactions/{tx_hash}"
                }
            else:
                return {
                    "success": False,
                    "error": response.result.get("engine_result_message", "Transaction failed")
                }
                
        except Exception as e:
            logger.error(f"Failed to send payment: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    async def get_transaction_history(self, address: str, limit: int = 20) -> Dict[str, Any]:
        """
        Get recent transaction history for an account.
        """
        try:
            request = AccountTx(
                account=address,
                ledger_index_min=-1,
                ledger_index_max=-1,
                limit=limit
            )
            response = await self.client.request(request)
            
            if response.is_successful():
                transactions = []
                for tx_obj in response.result.get("transactions", []):
                    tx = tx_obj.get("tx", {})
                    transactions.append({
                        "hash": tx.get("hash"),
                        "type": tx.get("TransactionType"),
                        "account": tx.get("Account"),
                        "destination": tx.get("Destination"),
                        "amount": drops_to_xrp(tx.get("Amount", "0")) if isinstance(tx.get("Amount"), str) else None,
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
