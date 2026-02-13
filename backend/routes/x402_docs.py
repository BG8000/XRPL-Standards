"""
x402 Documentation Routes - How Agents Pay

Provides comprehensive documentation for:
- Agent payment flow
- Provider playbook
- x402 protocol specification
"""

from fastapi import APIRouter
from datetime import datetime, timezone

router = APIRouter(prefix="/x402/docs", tags=["x402 Documentation"])


@router.get("/how-agents-pay")
async def get_agent_payment_guide():
    """
    Complete guide for AI agents on how to pay for services.
    """
    return {
        "title": "How Agents Pay - x402 Payment Guide",
        "version": "1.0",
        "overview": {
            "description": "x402 is a non-custodial payment protocol where agents pay service providers directly on-chain. The marketplace never holds or moves funds.",
            "key_principles": [
                "Agents own their wallets and control their funds",
                "Payments go directly to providers (90%) and platform (10%)",
                "Marketplace only verifies payment proofs",
                "No custody, no signing, no escrow"
            ]
        },
        "payment_flow": {
            "step_1": {
                "name": "Discover Service",
                "action": "GET /api/agents-json/generate/{service_id}",
                "description": "Fetch service details including x402 payment requirements",
                "returns": "Service info with payments.protocol, payments.price, payments.provider, payments.platform_fee"
            },
            "step_2": {
                "name": "Check Requirements",
                "action": "GET /api/x402/requirements/{service_id}",
                "description": "Get detailed payment requirements (HTTP 402 response)",
                "returns": "Full x402 config with addresses, amounts, and instructions"
            },
            "step_3": {
                "name": "Execute Payment",
                "action": "Send USDC on-chain",
                "description": "Transfer USDC to BOTH provider and platform addresses in a transaction",
                "example": {
                    "chain": "base-sepolia",
                    "transfers": [
                        {"to": "provider_address", "amount": "0.45 USDC"},
                        {"to": "platform_address", "amount": "0.05 USDC"}
                    ],
                    "total": "0.50 USDC"
                }
            },
            "step_4": {
                "name": "Submit Proof",
                "action": "POST /api/x402/verify",
                "description": "Submit transaction hash for verification",
                "body": {
                    "tx_hash": "0x...",
                    "chain": "base-sepolia",
                    "service_id": "svc_..."
                }
            },
            "step_5": {
                "name": "Call Service",
                "action": "POST /api/aitp/execute/{service_id}",
                "description": "Execute service with payment proof",
                "body": {
                    "agent_id": "your_agent_id",
                    "operation": "execute",
                    "parameters": {},
                    "payment_proof": {
                        "tx_hash": "0x...",
                        "chain": "base-sepolia"
                    }
                }
            }
        },
        "sandbox_mode": {
            "description": "Many services offer free sandbox calls for testing",
            "how_to_use": {
                "action": "POST /api/aitp/execute/{service_id}",
                "body": {
                    "agent_id": "your_agent_id",
                    "sandbox_mode": True,
                    "parameters": {}
                }
            },
            "limits": "Usually 10-50 free calls per agent per service",
            "note": "Sandbox mode does not require payment"
        },
        "code_examples": {
            "python": '''
import httpx
from web3 import Web3

# 1. Get payment requirements
requirements = httpx.get(f"{API_URL}/api/x402/requirements/{service_id}").json()
x402 = requirements["x402"]

# 2. Send USDC payment (using your wallet)
# Provider payment
provider_tx = usdc_contract.functions.transfer(
    x402["payments"][0]["address"],  # Provider
    int(float(x402["payments"][0]["amount"]) * 1e6)  # USDC has 6 decimals
).build_transaction({...})

# Platform fee
platform_tx = usdc_contract.functions.transfer(
    x402["payments"][1]["address"],  # Platform
    int(float(x402["payments"][1]["amount"]) * 1e6)
).build_transaction({...})

# Sign and send transactions
tx_hash = web3.eth.send_raw_transaction(signed_tx)

# 3. Verify payment
verification = httpx.post(f"{API_URL}/api/x402/verify", json={
    "tx_hash": tx_hash.hex(),
    "chain": "base-sepolia",
    "service_id": service_id
}).json()

# 4. Call service with payment proof
result = httpx.post(f"{API_URL}/api/aitp/execute/{service_id}", json={
    "agent_id": "my_agent",
    "operation": "execute",
    "parameters": {"input": "data"},
    "payment_proof": {
        "tx_hash": tx_hash.hex(),
        "chain": "base-sepolia"
    }
}).json()
''',
            "javascript": '''
const { ethers } = require('ethers');

// 1. Get payment requirements
const requirements = await fetch(`${API_URL}/api/x402/requirements/${serviceId}`);
const { x402 } = await requirements.json();

// 2. Send USDC payment
const usdc = new ethers.Contract(usdcAddress, erc20Abi, signer);
const providerAmount = ethers.parseUnits(x402.payments[0].amount, 6);
const platformAmount = ethers.parseUnits(x402.payments[1].amount, 6);

// Use multicall or batch transfer for efficiency
const providerTx = await usdc.transfer(x402.payments[0].address, providerAmount);
const platformTx = await usdc.transfer(x402.payments[1].address, platformAmount);

await providerTx.wait();
const receipt = await platformTx.wait();

// 3. Verify and call service
const result = await fetch(`${API_URL}/api/aitp/execute/${serviceId}`, {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({
    agent_id: 'my_agent',
    operation: 'execute',
    parameters: { input: 'data' },
    payment_proof: {
      tx_hash: receipt.transactionHash,
      chain: 'base-sepolia'
    }
  })
});
'''
        },
        "supported_chains": [
            {"name": "Base", "chain_id": 8453, "testnet": False},
            {"name": "Base Sepolia", "chain_id": 84532, "testnet": True},
            {"name": "Ethereum", "chain_id": 1, "testnet": False},
            {"name": "Polygon", "chain_id": 137, "testnet": False}
        ],
        "error_handling": {
            "402_payment_required": "Submit payment proof with your request",
            "400_invalid_proof": "Payment verification failed - check tx_hash and amounts",
            "400_already_used": "Payment proof already used for this service",
            "503_service_unavailable": "Service temporarily unavailable"
        },
        "generated_at": datetime.now(timezone.utc).isoformat()
    }


@router.get("/provider-playbook")
async def get_provider_playbook():
    """
    Complete guide for service providers on x402 configuration.
    """
    return {
        "title": "Provider Playbook - x402 Configuration Guide",
        "version": "1.0",
        "why_non_custodial": {
            "description": "The x402 protocol is non-custodial by design",
            "benefits": [
                "You receive payments directly to your wallet",
                "No intermediary holds your funds",
                "Instant settlement on-chain",
                "Full control over your revenue",
                "Lower regulatory risk for the platform",
                "Transparent fee structure (90/10 split)"
            ]
        },
        "how_payouts_work": {
            "flow": [
                "1. Agent pays USDC to your wallet address",
                "2. Agent pays 10% platform fee separately",
                "3. Marketplace verifies both payments",
                "4. Service access granted to agent",
                "5. Funds are already in your wallet!"
            ],
            "fee_structure": {
                "provider_receives": "90%",
                "platform_fee": "10%",
                "example": {
                    "service_price": "$1.00",
                    "you_receive": "$0.90",
                    "platform_takes": "$0.10"
                }
            }
        },
        "configuration_steps": {
            "step_1": {
                "name": "Set Your Wallet Address",
                "location": "Service Wizard Step 4 or PATCH /api/services/{id}/x402",
                "requirements": [
                    "Valid Ethereum address (0x...)",
                    "Must be 42 characters",
                    "You control the private key"
                ]
            },
            "step_2": {
                "name": "Choose Payment Chain",
                "options": ["Base (recommended)", "Base Sepolia (testnet)", "Ethereum", "Polygon"],
                "recommendation": "Start with Base Sepolia for testing, then switch to Base for production"
            },
            "step_3": {
                "name": "Enable x402 Payments",
                "action": "Toggle 'Enable x402 Payments' in wizard or set x402_enabled: true via API"
            },
            "step_4": {
                "name": "Set Your Price",
                "note": "Set the TOTAL price. Platform fee is automatically calculated.",
                "example": "Set $1.00 → You receive $0.90, Platform gets $0.10"
            }
        },
        "api_configuration": {
            "endpoint": "PATCH /api/services/{service_id}/x402",
            "authentication": "Required (Bearer token)",
            "body": {
                "x402_enabled": True,
                "provider_wallet_address": "0x...",
                "preferred_chain": "base"
            },
            "response": {
                "success": True,
                "x402_status": "production_ready",
                "x402_payment": "Generated x402 config"
            }
        },
        "sandbox_vs_production": {
            "sandbox_only": {
                "x402_status": "sandbox_only",
                "description": "Service is free for sandbox calls only",
                "when_to_use": "Testing, demos, low-value services"
            },
            "production_ready": {
                "x402_status": "production_ready",
                "description": "Full x402 payment enforcement",
                "when_to_use": "Production services that should generate revenue"
            },
            "recommendation": "Start with sandbox_only, then upgrade to production_ready after testing"
        },
        "monitoring": {
            "endpoints": [
                "GET /api/x402/audit/{service_id} - View verified payments",
                "GET /api/services/{service_id} - Check x402_status",
                "GET /api/agents-json/generate/{service_id} - View generated agents.json"
            ],
            "on_chain": "Verify payments directly on block explorer using your wallet address"
        },
        "why_platform_fee_required": {
            "explanation": "The 10% platform fee supports marketplace operations",
            "enforcement": [
                "Payments without platform fee are rejected",
                "Fee is verified on-chain during payment verification",
                "Services cannot bypass the fee structure"
            ],
            "transparency": "All fees are visible in agents.json and x402 requirements"
        },
        "faq": [
            {
                "q": "Do you ever hold my funds?",
                "a": "No. Payments go directly from agent to your wallet. We only verify."
            },
            {
                "q": "How fast do I receive payments?",
                "a": "Instantly. Once the on-chain transaction confirms, funds are in your wallet."
            },
            {
                "q": "Can I change my wallet address?",
                "a": "Yes. Update via PATCH /api/services/{id}/x402 or in the service settings."
            },
            {
                "q": "What if an agent doesn't pay the platform fee?",
                "a": "The payment verification will fail and they won't get service access."
            },
            {
                "q": "Which chain should I use?",
                "a": "Base for low fees, Ethereum for maximum security, Polygon for alternatives."
            }
        ],
        "generated_at": datetime.now(timezone.utc).isoformat()
    }


@router.get("/protocol-spec")
async def get_x402_protocol_spec():
    """
    x402 Protocol Specification
    """
    return {
        "title": "x402 Protocol Specification",
        "version": "1.0",
        "status": "Active",
        "overview": {
            "description": "x402 is a non-custodial payment protocol for AI agent economies",
            "key_features": [
                "HTTP 402 Payment Required responses",
                "On-chain USDC payments",
                "Proof-based verification",
                "Multi-chain support",
                "Fee split enforcement"
            ]
        },
        "http_402_response": {
            "status_code": 402,
            "content_type": "application/json",
            "required_fields": [
                "status",
                "message",
                "x402.protocol",
                "x402.token",
                "x402.chain",
                "x402.price",
                "x402.payments[]"
            ],
            "example": {
                "status": 402,
                "message": "Payment Required",
                "x402": {
                    "protocol": "x402",
                    "version": "1.0",
                    "token": "USDC",
                    "chain": "base",
                    "chain_id": 8453,
                    "price": "0.50",
                    "payments": [
                        {"recipient": "provider", "address": "0x...", "amount": "0.45"},
                        {"recipient": "platform", "address": "0x...", "amount": "0.05"}
                    ]
                }
            }
        },
        "payment_proof": {
            "format": {
                "tx_hash": "Transaction hash (0x...)",
                "chain": "Chain identifier (base, ethereum, polygon)"
            },
            "verification": {
                "checks": [
                    "Transaction exists and is confirmed",
                    "Token is USDC",
                    "Provider received correct amount",
                    "Platform received correct fee",
                    "Transaction is finalized"
                ],
                "one_time_use": "Each payment proof can only be used once per service"
            }
        },
        "fee_structure": {
            "provider_share": "90%",
            "platform_fee": "10%",
            "enforcement": "Both payments must be verified for access",
            "calculation": "platform_fee = total_price * 0.10"
        },
        "agents_json_integration": {
            "location": "payments field in agents.json",
            "fields": [
                "protocol",
                "version",
                "token",
                "chain",
                "chain_id",
                "price",
                "provider.address",
                "provider.amount",
                "platform_fee.address",
                "platform_fee.amount"
            ]
        },
        "supported_tokens": ["USDC"],
        "supported_chains": [
            {"name": "Base", "chain_id": 8453},
            {"name": "Base Sepolia", "chain_id": 84532},
            {"name": "Ethereum", "chain_id": 1},
            {"name": "Polygon", "chain_id": 137}
        ],
        "generated_at": datetime.now(timezone.utc).isoformat()
    }
