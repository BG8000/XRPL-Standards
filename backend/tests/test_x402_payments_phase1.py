"""
x402 Non-Custodial Payment Tests - Phase 1

Tests for:
- GET /api/x402/status - Returns non-custodial model with capabilities
- GET /api/x402/chains - Returns supported chains (base, ethereum, polygon, base-sepolia)
- GET /api/x402/calculate-split?price=1.00 - Returns 90/10 fee split
- GET /api/x402/requirements/{service_id} - Returns 402 Payment Required with x402 config
- POST /api/aitp/execute/{service_id} without payment_proof - Returns HTTP 402 with full x402 config
- POST /api/aitp/execute/{service_id} with sandbox_mode=true - Returns success with sandbox_info
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test service ID with x402 configured
TEST_SERVICE_ID = "svc_67c3b1181fba"


class TestX402Status:
    """Test GET /api/x402/status endpoint"""
    
    def test_x402_status_returns_non_custodial_model(self):
        """Verify x402 status returns non-custodial model"""
        response = requests.get(f"{BASE_URL}/api/x402/status")
        assert response.status_code == 200
        
        data = response.json()
        assert data["protocol"] == "x402"
        assert data["version"] == "1.0"
        assert data["model"] == "non-custodial"
        assert "description" in data
        
    def test_x402_status_has_capabilities(self):
        """Verify x402 status includes capabilities"""
        response = requests.get(f"{BASE_URL}/api/x402/status")
        assert response.status_code == 200
        
        data = response.json()
        capabilities = data.get("capabilities", {})
        
        # Non-custodial model should have these capabilities
        assert capabilities.get("payment_verification") == True
        assert capabilities.get("custodial_wallets") == False
        assert capabilities.get("transaction_signing") == False
        assert capabilities.get("fund_holding") == False
        
    def test_x402_status_has_platform_fee(self):
        """Verify x402 status includes platform fee info"""
        response = requests.get(f"{BASE_URL}/api/x402/status")
        assert response.status_code == 200
        
        data = response.json()
        assert "platform_fee_percent" in data
        assert data["platform_fee_percent"] == "10"
        assert "platform_fee_address" in data
        
    def test_x402_status_has_supported_tokens(self):
        """Verify x402 status includes supported tokens"""
        response = requests.get(f"{BASE_URL}/api/x402/status")
        assert response.status_code == 200
        
        data = response.json()
        assert "supported_tokens" in data
        assert "USDC" in data["supported_tokens"]


class TestX402Chains:
    """Test GET /api/x402/chains endpoint"""
    
    def test_x402_chains_returns_supported_chains(self):
        """Verify chains endpoint returns all supported chains"""
        response = requests.get(f"{BASE_URL}/api/x402/chains")
        assert response.status_code == 200
        
        data = response.json()
        assert "chains" in data
        chains = data["chains"]
        
        # Should have at least 4 chains
        assert len(chains) >= 4
        
        # Extract chain IDs
        chain_ids = [c["id"] for c in chains]
        assert "base" in chain_ids
        assert "ethereum" in chain_ids
        assert "polygon" in chain_ids
        assert "base-sepolia" in chain_ids
        
    def test_x402_chains_have_required_fields(self):
        """Verify each chain has required fields"""
        response = requests.get(f"{BASE_URL}/api/x402/chains")
        assert response.status_code == 200
        
        data = response.json()
        for chain in data["chains"]:
            assert "id" in chain
            assert "name" in chain
            assert "chain_id" in chain
            assert "usdc_address" in chain
            assert "is_testnet" in chain
            assert "explorer_url" in chain
            
    def test_x402_chains_base_sepolia_is_testnet(self):
        """Verify base-sepolia is marked as testnet"""
        response = requests.get(f"{BASE_URL}/api/x402/chains")
        assert response.status_code == 200
        
        data = response.json()
        base_sepolia = next((c for c in data["chains"] if c["id"] == "base-sepolia"), None)
        
        assert base_sepolia is not None
        assert base_sepolia["is_testnet"] == True
        assert base_sepolia["chain_id"] == 84532


class TestX402CalculateSplit:
    """Test GET /api/x402/calculate-split endpoint"""
    
    def test_calculate_split_returns_90_10_split(self):
        """Verify 90/10 fee split for $1.00"""
        response = requests.get(f"{BASE_URL}/api/x402/calculate-split?price=1.00")
        assert response.status_code == 200
        
        data = response.json()
        assert data["input_price"] == 1.0
        
        split = data["split"]
        assert split["provider_receives"] == "0.9"
        assert split["platform_fee"] == "0.1"
        assert split["platform_fee_percent"] == "10"
        
    def test_calculate_split_with_different_prices(self):
        """Verify fee split calculation for various prices"""
        test_cases = [
            (0.50, 0.45, 0.05),
            (10.00, 9.0, 1.0),
            (100.00, 90.0, 10.0),
        ]
        
        for price, expected_provider, expected_platform in test_cases:
            response = requests.get(f"{BASE_URL}/api/x402/calculate-split?price={price}")
            assert response.status_code == 200
            
            data = response.json()
            split = data["split"]
            # Compare as floats to handle decimal formatting differences
            assert float(split["provider_receives"]) == expected_provider
            assert float(split["platform_fee"]) == expected_platform
            
    def test_calculate_split_requires_positive_price(self):
        """Verify endpoint rejects non-positive prices"""
        response = requests.get(f"{BASE_URL}/api/x402/calculate-split?price=0")
        assert response.status_code == 422  # Validation error
        
        response = requests.get(f"{BASE_URL}/api/x402/calculate-split?price=-1")
        assert response.status_code == 422


class TestX402Requirements:
    """Test GET /api/x402/requirements/{service_id} endpoint"""
    
    def test_requirements_returns_402_status(self):
        """Verify requirements endpoint returns 402 status in body"""
        response = requests.get(f"{BASE_URL}/api/x402/requirements/{TEST_SERVICE_ID}")
        assert response.status_code == 200  # HTTP status is 200, but body has 402
        
        data = response.json()
        assert data["status"] == 402
        assert data["message"] == "Payment Required"
        
    def test_requirements_has_x402_config(self):
        """Verify requirements includes full x402 config"""
        response = requests.get(f"{BASE_URL}/api/x402/requirements/{TEST_SERVICE_ID}")
        assert response.status_code == 200
        
        data = response.json()
        x402 = data.get("x402", {})
        
        assert x402["protocol"] == "x402"
        assert x402["version"] == "1.0"
        assert x402["token"] == "USDC"
        assert "chain" in x402
        assert "chain_id" in x402
        assert "usdc_contract" in x402
        
    def test_requirements_has_payments_array(self):
        """Verify requirements includes payments array with provider and platform"""
        response = requests.get(f"{BASE_URL}/api/x402/requirements/{TEST_SERVICE_ID}")
        assert response.status_code == 200
        
        data = response.json()
        payments = data.get("x402", {}).get("payments", [])
        
        assert len(payments) == 2
        
        # Find provider and platform payments
        provider_payment = next((p for p in payments if p["recipient"] == "provider"), None)
        platform_payment = next((p for p in payments if p["recipient"] == "platform"), None)
        
        assert provider_payment is not None
        assert "address" in provider_payment
        assert "amount" in provider_payment
        assert provider_payment["address"].startswith("0x")
        
        assert platform_payment is not None
        assert "address" in platform_payment
        assert "amount" in platform_payment
        assert platform_payment["address"].startswith("0x")
        
    def test_requirements_has_instructions(self):
        """Verify requirements includes payment instructions"""
        response = requests.get(f"{BASE_URL}/api/x402/requirements/{TEST_SERVICE_ID}")
        assert response.status_code == 200
        
        data = response.json()
        assert "instructions" in data
        assert len(data["instructions"]) > 0
        
    def test_requirements_404_for_nonexistent_service(self):
        """Verify 404 for non-existent service"""
        response = requests.get(f"{BASE_URL}/api/x402/requirements/nonexistent_service_xyz")
        assert response.status_code == 404


class TestAITPExecuteWithoutPayment:
    """Test POST /api/aitp/execute/{service_id} without payment_proof"""
    
    def test_execute_without_payment_returns_402(self):
        """Verify execute without payment returns HTTP 402"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": "test_agent_pytest",
                "operation": "execute",
                "parameters": {"location": "New York"}
            }
        )
        assert response.status_code == 402
        
    def test_execute_without_payment_has_x402_config(self):
        """Verify 402 response includes full x402 config"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": "test_agent_pytest",
                "operation": "execute",
                "parameters": {}
            }
        )
        assert response.status_code == 402
        
        data = response.json()
        assert data["status"] == 402
        assert data["message"] == "Payment Required"
        assert "x402" in data
        
        x402 = data["x402"]
        assert x402["protocol"] == "x402"
        assert "payments" in x402
        assert len(x402["payments"]) == 2
        
    def test_execute_without_payment_has_retry_instructions(self):
        """Verify 402 response includes retry instructions"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": "test_agent_pytest",
                "operation": "execute",
                "parameters": {}
            }
        )
        assert response.status_code == 402
        
        data = response.json()
        assert "instructions" in data
        assert "retry_with" in data
        assert "payment_proof" in data["retry_with"]


class TestAITPExecuteSandboxMode:
    """Test POST /api/aitp/execute/{service_id} with sandbox_mode=true"""
    
    def test_sandbox_mode_returns_success(self):
        """Verify sandbox mode returns success"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": "test_agent_sandbox_pytest",
                "operation": "execute",
                "parameters": {"location": "London"},
                "sandbox_mode": True
            }
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] == True
        assert data["sandbox_mode"] == True
        
    def test_sandbox_mode_has_sandbox_info(self):
        """Verify sandbox response includes sandbox_info"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": "test_agent_sandbox_info_pytest",
                "operation": "execute",
                "parameters": {},
                "sandbox_mode": True
            }
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "sandbox_info" in data
        
        sandbox_info = data["sandbox_info"]
        assert "calls_used" in sandbox_info
        assert "calls_remaining" in sandbox_info
        assert "call_limit" in sandbox_info
        
    def test_sandbox_mode_has_transaction_id(self):
        """Verify sandbox response includes transaction_id"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": "test_agent_txn_pytest",
                "operation": "execute",
                "parameters": {},
                "sandbox_mode": True
            }
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "transaction_id" in data
        assert data["transaction_id"].startswith("aitp_txn_")
        
    def test_sandbox_mode_has_result(self):
        """Verify sandbox response includes result"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": "test_agent_result_pytest",
                "operation": "execute",
                "parameters": {"test": "value"},
                "sandbox_mode": True
            }
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "result" in data
        
        result = data["result"]
        assert result["status"] == "success"
        assert result["sandbox_mode"] == True
        assert "parameters_received" in result


class TestAITPExecuteValidation:
    """Test validation for AITP execute endpoint"""
    
    def test_execute_requires_agent_id(self):
        """Verify execute requires agent_id"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "operation": "execute",
                "parameters": {}
            }
        )
        assert response.status_code == 400
        
    def test_execute_404_for_nonexistent_service(self):
        """Verify 404 for non-existent service"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/nonexistent_service_xyz",
            json={
                "agent_id": "test_agent",
                "operation": "execute",
                "parameters": {}
            }
        )
        assert response.status_code == 404


class TestX402PaymentVerification:
    """Test POST /api/x402/verify endpoint"""
    
    def test_verify_requires_all_fields(self):
        """Verify endpoint requires tx_hash, chain, and service_id"""
        # Missing tx_hash - Pydantic returns 422, but some implementations return 400
        response = requests.post(
            f"{BASE_URL}/api/x402/verify",
            json={
                "chain": "base",
                "service_id": TEST_SERVICE_ID
            }
        )
        assert response.status_code in [400, 422]
        
    def test_verify_returns_verification_result(self):
        """Verify endpoint returns verification result for valid request"""
        # This will fail verification since it's a fake tx_hash
        response = requests.post(
            f"{BASE_URL}/api/x402/verify",
            json={
                "tx_hash": "0x1234567890abcdef1234567890abcdef1234567890abcdef1234567890abcdef",
                "chain": "base",
                "service_id": TEST_SERVICE_ID
            }
        )
        # Should return 200 with verification result (failed verification)
        # or 400 if validation fails
        assert response.status_code in [200, 400]
        
        data = response.json()
        # Either has status field or error/detail field
        assert "status" in data or "detail" in data or "error" in data


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
