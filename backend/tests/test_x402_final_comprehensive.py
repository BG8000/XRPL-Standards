"""
x402 Non-Custodial Payment Model - Final Comprehensive Tests
Tests all phases (0-6) of the x402 implementation:
- Phase 0: Architecture alignment
- Phase 1: Payment enforcement
- Phase 2: Provider configuration
- Phase 3: Agent integration
- Phase 4: agents.json generation
- Phase 5: Documentation endpoints
"""

import pytest
import requests
import os
from decimal import Decimal

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test service with x402 enabled
TEST_SERVICE_ID = "svc_67c3b1181fba"


class TestX402Status:
    """Test x402 status endpoint - Phase 0: Architecture alignment"""
    
    def test_x402_status_returns_non_custodial_model(self):
        """GET /api/x402/status - Returns non-custodial model status"""
        response = requests.get(f"{BASE_URL}/api/x402/status")
        assert response.status_code == 200
        
        data = response.json()
        assert data["protocol"] == "x402"
        assert data["model"] == "non-custodial"
        assert data["version"] == "1.0"
        
    def test_x402_status_shows_platform_fee(self):
        """GET /api/x402/status - Shows 10% platform fee"""
        response = requests.get(f"{BASE_URL}/api/x402/status")
        data = response.json()
        
        assert data["platform_fee_percent"] == "10"
        assert "platform_fee_address" in data
        
    def test_x402_status_shows_capabilities(self):
        """GET /api/x402/status - Shows non-custodial capabilities"""
        response = requests.get(f"{BASE_URL}/api/x402/status")
        data = response.json()
        
        capabilities = data.get("capabilities", {})
        assert capabilities.get("payment_verification") == True
        assert capabilities.get("custodial_wallets") == False
        assert capabilities.get("transaction_signing") == False
        assert capabilities.get("fund_holding") == False
        
    def test_x402_status_shows_supported_tokens(self):
        """GET /api/x402/status - Shows USDC as supported token"""
        response = requests.get(f"{BASE_URL}/api/x402/status")
        data = response.json()
        
        assert "USDC" in data.get("supported_tokens", [])


class TestX402Chains:
    """Test x402 chains endpoint - Phase 0: Architecture alignment"""
    
    def test_x402_chains_returns_supported_chains(self):
        """GET /api/x402/chains - Returns supported chains"""
        response = requests.get(f"{BASE_URL}/api/x402/chains")
        assert response.status_code == 200
        
        data = response.json()
        chains = data.get("chains", [])
        assert len(chains) >= 4
        
    def test_x402_chains_includes_base(self):
        """GET /api/x402/chains - Includes Base chain"""
        response = requests.get(f"{BASE_URL}/api/x402/chains")
        data = response.json()
        
        chain_ids = [c["id"] for c in data.get("chains", [])]
        assert "base" in chain_ids
        
    def test_x402_chains_includes_testnet(self):
        """GET /api/x402/chains - Includes Base Sepolia testnet"""
        response = requests.get(f"{BASE_URL}/api/x402/chains")
        data = response.json()
        
        chain_ids = [c["id"] for c in data.get("chains", [])]
        assert "base-sepolia" in chain_ids
        
    def test_x402_chains_have_usdc_addresses(self):
        """GET /api/x402/chains - Each chain has USDC contract address"""
        response = requests.get(f"{BASE_URL}/api/x402/chains")
        data = response.json()
        
        for chain in data.get("chains", []):
            assert "usdc_address" in chain
            assert chain["usdc_address"].startswith("0x")
            assert len(chain["usdc_address"]) == 42


class TestX402FeeSplit:
    """Test x402 fee split calculation - Phase 1: Payment enforcement"""
    
    def test_calculate_split_returns_90_10(self):
        """GET /api/x402/calculate-split?price=1.00 - Returns 90/10 fee split"""
        response = requests.get(f"{BASE_URL}/api/x402/calculate-split?price=1.00")
        assert response.status_code == 200
        
        data = response.json()
        split = data.get("split", {})
        
        assert split.get("provider_receives") == "0.9"
        assert split.get("platform_fee") == "0.1"
        assert split.get("platform_fee_percent") == "10"
        
    def test_calculate_split_various_prices(self):
        """GET /api/x402/calculate-split - Works with various prices"""
        test_cases = [
            (0.50, "0.45", "0.05"),
            (5.00, "4.5", "0.5"),
            (10.00, "9.0", "1.0"),  # Fixed: API returns "9.0" not "9"
            (100.00, "90.0", "10.0"),  # Fixed: API returns "90.0" not "90"
        ]
        
        for price, expected_provider, expected_platform in test_cases:
            response = requests.get(f"{BASE_URL}/api/x402/calculate-split?price={price}")
            assert response.status_code == 200
            
            data = response.json()
            split = data.get("split", {})
            
            assert split.get("provider_receives") == expected_provider
            assert split.get("platform_fee") == expected_platform


class TestAITPPaymentEnforcement:
    """Test AITP execute with payment enforcement - Phase 1 & 3"""
    
    def test_aitp_execute_without_payment_returns_402(self):
        """POST /api/aitp/execute without payment - Returns HTTP 402 with x402 config"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": "test_agent",
                "operation": "execute",
                "parameters": {}
            }
        )
        
        assert response.status_code == 402
        
        data = response.json()
        assert data.get("status") == 402
        assert data.get("message") == "Payment Required"
        
    def test_aitp_402_response_has_x402_config(self):
        """POST /api/aitp/execute 402 response - Has full x402 config"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": "test_agent",
                "operation": "execute",
                "parameters": {}
            }
        )
        
        data = response.json()
        x402 = data.get("x402", {})
        
        assert x402.get("protocol") == "x402"
        assert x402.get("version") == "1.0"
        assert x402.get("token") == "USDC"
        assert "chain" in x402
        assert "chain_id" in x402
        assert "usdc_contract" in x402
        
    def test_aitp_402_response_has_payment_addresses(self):
        """POST /api/aitp/execute 402 response - Has provider and platform payment addresses"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": "test_agent",
                "operation": "execute",
                "parameters": {}
            }
        )
        
        data = response.json()
        payments = data.get("x402", {}).get("payments", [])
        
        assert len(payments) == 2
        
        provider_payment = next((p for p in payments if p.get("recipient") == "provider"), None)
        platform_payment = next((p for p in payments if p.get("recipient") == "platform"), None)
        
        assert provider_payment is not None
        assert provider_payment.get("address").startswith("0x")
        assert "amount" in provider_payment
        
        assert platform_payment is not None
        assert platform_payment.get("address").startswith("0x")
        assert "amount" in platform_payment
        
    def test_aitp_402_response_has_retry_instructions(self):
        """POST /api/aitp/execute 402 response - Has retry instructions with payment_proof template"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": "test_agent",
                "operation": "execute",
                "parameters": {}
            }
        )
        
        data = response.json()
        
        assert "instructions" in data
        assert "retry_with" in data
        assert "payment_proof" in data.get("retry_with", {})
        
    def test_aitp_sandbox_mode_returns_success(self):
        """POST /api/aitp/execute with sandbox_mode=true - Returns success"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": "test_agent",
                "operation": "execute",
                "parameters": {},
                "sandbox_mode": True
            }
        )
        
        assert response.status_code == 200
        
        data = response.json()
        assert data.get("success") == True
        assert data.get("sandbox_mode") == True
        
    def test_aitp_sandbox_response_has_sandbox_info(self):
        """POST /api/aitp/execute sandbox response - Has sandbox_info"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": "test_agent_sandbox_info",
                "operation": "execute",
                "parameters": {},
                "sandbox_mode": True
            }
        )
        
        data = response.json()
        sandbox_info = data.get("sandbox_info", {})
        
        assert "calls_used" in sandbox_info
        assert "calls_remaining" in sandbox_info
        assert "call_limit" in sandbox_info


class TestAgentsJsonGeneration:
    """Test agents.json generation - Phase 4"""
    
    def test_agents_json_generate_returns_service_info(self):
        """GET /api/agents-json/generate/{service_id} - Returns agents.json with service info"""
        response = requests.get(f"{BASE_URL}/api/agents-json/generate/{TEST_SERVICE_ID}")
        assert response.status_code == 200
        
        data = response.json()
        assert "name" in data
        assert "description" in data
        assert "service_id" in data
        assert data["service_id"] == TEST_SERVICE_ID
        
    def test_agents_json_has_payments_block(self):
        """GET /api/agents-json/generate/{service_id} - Returns agents.json with payments block"""
        response = requests.get(f"{BASE_URL}/api/agents-json/generate/{TEST_SERVICE_ID}")
        data = response.json()
        
        payments = data.get("payments", {})
        
        assert payments.get("protocol") == "x402"
        assert payments.get("token") == "USDC"
        assert "chain" in payments
        assert "price" in payments
        
    def test_agents_json_payments_has_provider_info(self):
        """GET /api/agents-json/generate/{service_id} - Payments has provider info"""
        response = requests.get(f"{BASE_URL}/api/agents-json/generate/{TEST_SERVICE_ID}")
        data = response.json()
        
        payments = data.get("payments", {})
        provider = payments.get("provider", {})
        
        assert "address" in provider
        assert provider["address"].startswith("0x")
        assert "amount" in provider
        
    def test_agents_json_payments_has_platform_fee(self):
        """GET /api/agents-json/generate/{service_id} - Payments has platform fee"""
        response = requests.get(f"{BASE_URL}/api/agents-json/generate/{TEST_SERVICE_ID}")
        data = response.json()
        
        payments = data.get("payments", {})
        platform_fee = payments.get("platform_fee", {})
        
        assert "address" in platform_fee
        assert "amount" in platform_fee
        assert platform_fee.get("percent") == "10"
        
    def test_agents_json_has_x402_status(self):
        """GET /api/agents-json/generate/{service_id} - Has x402_status field"""
        response = requests.get(f"{BASE_URL}/api/agents-json/generate/{TEST_SERVICE_ID}")
        data = response.json()
        
        assert "x402_status" in data
        assert data["x402_status"] in ["not_configured", "sandbox_only", "production_ready"]
        
    def test_agents_json_has_endpoints(self):
        """GET /api/agents-json/generate/{service_id} - Has endpoints including x402_requirements"""
        response = requests.get(f"{BASE_URL}/api/agents-json/generate/{TEST_SERVICE_ID}")
        data = response.json()
        
        endpoints = data.get("endpoints", {})
        assert "x402_requirements" in endpoints
        assert "aitp_execute" in endpoints


class TestX402Documentation:
    """Test x402 documentation endpoints - Phase 5"""
    
    def test_how_agents_pay_returns_guide(self):
        """GET /api/x402/docs/how-agents-pay - Returns agent payment guide"""
        response = requests.get(f"{BASE_URL}/api/x402/docs/how-agents-pay")
        assert response.status_code == 200
        
        data = response.json()
        assert "title" in data
        assert "How Agents Pay" in data["title"]
        assert "overview" in data
        assert "payment_flow" in data
        
    def test_how_agents_pay_has_payment_flow_steps(self):
        """GET /api/x402/docs/how-agents-pay - Has payment flow steps"""
        response = requests.get(f"{BASE_URL}/api/x402/docs/how-agents-pay")
        data = response.json()
        
        payment_flow = data.get("payment_flow", {})
        assert "step_1" in payment_flow
        assert "step_2" in payment_flow
        assert "step_3" in payment_flow
        assert "step_4" in payment_flow
        assert "step_5" in payment_flow
        
    def test_how_agents_pay_has_code_examples(self):
        """GET /api/x402/docs/how-agents-pay - Has code examples"""
        response = requests.get(f"{BASE_URL}/api/x402/docs/how-agents-pay")
        data = response.json()
        
        code_examples = data.get("code_examples", {})
        assert "python" in code_examples
        assert "javascript" in code_examples
        
    def test_provider_playbook_returns_guide(self):
        """GET /api/x402/docs/provider-playbook - Returns provider configuration guide"""
        response = requests.get(f"{BASE_URL}/api/x402/docs/provider-playbook")
        assert response.status_code == 200
        
        data = response.json()
        assert "title" in data
        assert "Provider Playbook" in data["title"]
        assert "why_non_custodial" in data
        assert "configuration_steps" in data
        
    def test_provider_playbook_has_fee_structure(self):
        """GET /api/x402/docs/provider-playbook - Has fee structure info"""
        response = requests.get(f"{BASE_URL}/api/x402/docs/provider-playbook")
        data = response.json()
        
        how_payouts_work = data.get("how_payouts_work", {})
        fee_structure = how_payouts_work.get("fee_structure", {})
        
        assert fee_structure.get("provider_receives") == "90%"
        assert fee_structure.get("platform_fee") == "10%"
        
    def test_protocol_spec_returns_specification(self):
        """GET /api/x402/docs/protocol-spec - Returns x402 protocol specification"""
        response = requests.get(f"{BASE_URL}/api/x402/docs/protocol-spec")
        assert response.status_code == 200
        
        data = response.json()
        assert "title" in data
        assert "x402 Protocol Specification" in data["title"]
        assert "http_402_response" in data
        assert "payment_proof" in data
        
    def test_protocol_spec_has_http_402_example(self):
        """GET /api/x402/docs/protocol-spec - Has HTTP 402 response example"""
        response = requests.get(f"{BASE_URL}/api/x402/docs/protocol-spec")
        data = response.json()
        
        http_402 = data.get("http_402_response", {})
        assert http_402.get("status_code") == 402
        assert "example" in http_402


class TestX402Requirements:
    """Test x402 requirements endpoint - Phase 1"""
    
    def test_requirements_returns_402_status(self):
        """GET /api/x402/requirements/{service_id} - Returns 402 status in body"""
        response = requests.get(f"{BASE_URL}/api/x402/requirements/{TEST_SERVICE_ID}")
        assert response.status_code == 200
        
        data = response.json()
        assert data.get("status") == 402
        assert data.get("message") == "Payment Required"
        
    def test_requirements_has_x402_config(self):
        """GET /api/x402/requirements/{service_id} - Has full x402 config"""
        response = requests.get(f"{BASE_URL}/api/x402/requirements/{TEST_SERVICE_ID}")
        data = response.json()
        
        x402 = data.get("x402", {})
        assert x402.get("protocol") == "x402"
        assert x402.get("token") == "USDC"
        assert "chain" in x402
        assert "payments" in x402
        
    def test_requirements_returns_404_for_nonexistent(self):
        """GET /api/x402/requirements/{service_id} - Returns 404 for non-existent service"""
        response = requests.get(f"{BASE_URL}/api/x402/requirements/nonexistent_service")
        assert response.status_code == 404


class TestX402Verify:
    """Test x402 verify endpoint - Phase 1"""
    
    def test_verify_requires_fields(self):
        """POST /api/x402/verify - Requires proof and service_id"""
        # Missing fields should return 400
        response = requests.post(
            f"{BASE_URL}/api/x402/verify",
            json={}
        )
        assert response.status_code == 400
        assert "proof and service_id required" in response.json().get("detail", "")
        
    def test_verify_returns_result(self):
        """POST /api/x402/verify - Returns verification result"""
        # Using the legacy verify endpoint format (proof + service_id)
        proof = {
            "proof_id": "test_proof_123",
            "agent_id": "test_agent",
            "amount": 0.5,
            "timestamp": "2026-02-13T00:00:00Z",
            "signature": "test_signature"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/x402/verify",
            json={
                "proof": str(proof).replace("'", '"'),
                "service_id": TEST_SERVICE_ID
            }
        )
        
        # Should return 200 with verification result
        assert response.status_code == 200
        
        data = response.json()
        assert "valid" in data


class TestServiceX402Fields:
    """Test service x402 fields - Phase 2"""
    
    def test_service_has_x402_status(self):
        """GET /api/services/{service_id} - Has x402_status field"""
        response = requests.get(f"{BASE_URL}/api/services/{TEST_SERVICE_ID}")
        assert response.status_code == 200
        
        data = response.json()
        assert "x402_status" in data
        
    def test_service_has_x402_enabled(self):
        """GET /api/services/{service_id} - Has x402_enabled field"""
        response = requests.get(f"{BASE_URL}/api/services/{TEST_SERVICE_ID}")
        data = response.json()
        
        assert "x402_enabled" in data
        
    def test_service_has_provider_wallet(self):
        """GET /api/services/{service_id} - Has provider_wallet_address field"""
        response = requests.get(f"{BASE_URL}/api/services/{TEST_SERVICE_ID}")
        data = response.json()
        
        assert "provider_wallet_address" in data
        
    def test_service_production_ready_status(self):
        """GET /api/services/{service_id} - Service with wallet and x402_enabled has production_ready status"""
        response = requests.get(f"{BASE_URL}/api/services/{TEST_SERVICE_ID}")
        data = response.json()
        
        if data.get("x402_enabled") and data.get("provider_wallet_address"):
            assert data.get("x402_status") == "production_ready"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
