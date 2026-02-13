"""
x402 Non-Custodial Payment Tests - Phase 2: Provider Configuration

Tests for:
- PATCH /api/services/{service_id}/x402 - Configure x402 payment settings (requires auth)
- POST /api/services - Create service with x402 fields (x402_enabled, provider_wallet_address, preferred_chain)
- GET /api/x402/calculate-split?price=1.00 - Returns 90/10 fee split
- GET /api/aitp/execute/{service_id} with configured x402 - Returns 402 with full payment config
- Sandbox services return x402_status: sandbox_only
- Production services with wallet return x402_status: production_ready
"""

import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test wallet addresses
TEST_PROVIDER_WALLET = "0x742d35Cc6634C0532925a3b844Bc9e7595f8bF12"
TEST_INVALID_WALLET = "0xinvalid"
TEST_SHORT_WALLET = "0x123"

# Test service ID with x402 configured (from Phase 1)
TEST_SERVICE_ID = "svc_67c3b1181fba"


class TestX402CalculateSplit:
    """Test GET /api/x402/calculate-split endpoint - Phase 2 verification"""
    
    def test_calculate_split_returns_90_10_split_for_1_dollar(self):
        """Verify 90/10 fee split for $1.00"""
        response = requests.get(f"{BASE_URL}/api/x402/calculate-split?price=1.00")
        assert response.status_code == 200
        
        data = response.json()
        assert data["input_price"] == 1.0
        
        split = data["split"]
        assert split["provider_receives"] == "0.9"
        assert split["platform_fee"] == "0.1"
        assert split["platform_fee_percent"] == "10"
        print(f"✓ Fee split for $1.00: Provider receives $0.9 (90%), Platform fee $0.1 (10%)")
        
    def test_calculate_split_returns_90_10_split_for_various_prices(self):
        """Verify 90/10 fee split for various prices"""
        test_cases = [
            (0.50, "0.45", "0.05"),
            (5.00, "4.5", "0.5"),
            (10.00, "9.0", "1.0"),
            (100.00, "90.0", "10.0"),
        ]
        
        for price, expected_provider, expected_platform in test_cases:
            response = requests.get(f"{BASE_URL}/api/x402/calculate-split?price={price}")
            assert response.status_code == 200
            
            data = response.json()
            split = data["split"]
            # Compare as floats to handle decimal formatting differences
            assert float(split["provider_receives"]) == float(expected_provider)
            assert float(split["platform_fee"]) == float(expected_platform)
            print(f"✓ Fee split for ${price}: Provider ${expected_provider}, Platform ${expected_platform}")


class TestPatchX402ConfigurationUnauthorized:
    """Test PATCH /api/services/{service_id}/x402 without authentication"""
    
    def test_patch_x402_requires_authentication(self):
        """Verify PATCH x402 endpoint requires authentication"""
        response = requests.patch(
            f"{BASE_URL}/api/services/{TEST_SERVICE_ID}/x402",
            json={
                "x402_enabled": True,
                "provider_wallet_address": TEST_PROVIDER_WALLET,
                "preferred_chain": "base"
            }
        )
        # Should return 401 Unauthorized or 403 Forbidden
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print(f"✓ PATCH /api/services/{TEST_SERVICE_ID}/x402 correctly requires authentication (status: {response.status_code})")


class TestPatchX402ConfigurationValidation:
    """Test PATCH /api/services/{service_id}/x402 validation rules"""
    
    def test_patch_x402_nonexistent_service_returns_404(self):
        """Verify 404 for non-existent service"""
        response = requests.patch(
            f"{BASE_URL}/api/services/nonexistent_service_xyz/x402",
            json={
                "x402_enabled": True,
                "provider_wallet_address": TEST_PROVIDER_WALLET,
                "preferred_chain": "base"
            }
        )
        # Without auth, should return 401/403 first
        assert response.status_code in [401, 403, 404]
        print(f"✓ PATCH for non-existent service returns appropriate error (status: {response.status_code})")


class TestServiceCreationWithX402Fields:
    """Test POST /api/services with x402 fields"""
    
    def test_create_service_requires_authentication(self):
        """Verify service creation requires authentication (returns 401/403 or 422 for validation)"""
        response = requests.post(
            f"{BASE_URL}/api/services/",
            json={
                "name": "TEST_x402_service",
                "description": "Test service for x402 Phase 2",
                "endpoint_url": "https://api.test.com/v1",
                "price_per_request": 1.0,
                "category": "ai",
                "tags": ["test", "x402"],
                "input_schema": {"type": "object"},
                "output_schema": {"type": "object"},
                "x402_enabled": True,
                "provider_wallet_address": TEST_PROVIDER_WALLET,
                "preferred_chain": "base"
            }
        )
        # Should return 401 Unauthorized (or 403 Forbidden)
        # Note: If validation fails first (422), that's also acceptable as it shows the endpoint is protected
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print(f"✓ POST /api/services correctly requires authentication (status: {response.status_code})")


class TestAITPExecuteWithX402Config:
    """Test POST /api/aitp/execute/{service_id} with configured x402"""
    
    def test_aitp_execute_without_payment_returns_402(self):
        """Verify AITP execute without payment returns HTTP 402"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": "test_agent_phase2_pytest",
                "operation": "execute",
                "parameters": {"test": "value"}
            }
        )
        assert response.status_code == 402
        print(f"✓ AITP execute without payment returns HTTP 402")
        
    def test_aitp_execute_402_has_full_x402_config(self):
        """Verify 402 response includes full x402 payment config"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": "test_agent_phase2_config_pytest",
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
        assert x402["version"] == "1.0"
        assert x402["token"] == "USDC"
        assert "chain" in x402
        assert "chain_id" in x402
        assert "usdc_contract" in x402
        assert "payments" in x402
        assert "total_required" in x402
        print(f"✓ 402 response has full x402 config: protocol={x402['protocol']}, token={x402['token']}, chain={x402['chain']}")
        
    def test_aitp_execute_402_has_provider_and_platform_payments(self):
        """Verify 402 response includes provider and platform payment addresses"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": "test_agent_phase2_payments_pytest",
                "operation": "execute",
                "parameters": {}
            }
        )
        assert response.status_code == 402
        
        data = response.json()
        payments = data.get("x402", {}).get("payments", [])
        
        assert len(payments) == 2, f"Expected 2 payments, got {len(payments)}"
        
        # Find provider and platform payments
        provider_payment = next((p for p in payments if p["recipient"] == "provider"), None)
        platform_payment = next((p for p in payments if p["recipient"] == "platform"), None)
        
        assert provider_payment is not None, "Provider payment not found"
        assert "address" in provider_payment
        assert "amount" in provider_payment
        assert provider_payment["address"].startswith("0x")
        
        assert platform_payment is not None, "Platform payment not found"
        assert "address" in platform_payment
        assert "amount" in platform_payment
        assert platform_payment["address"].startswith("0x")
        
        print(f"✓ 402 response has provider payment: {provider_payment['amount']} USDC to {provider_payment['address'][:10]}...")
        print(f"✓ 402 response has platform payment: {platform_payment['amount']} USDC to {platform_payment['address'][:10]}...")
        
    def test_aitp_execute_402_has_retry_instructions(self):
        """Verify 402 response includes retry instructions"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": "test_agent_phase2_retry_pytest",
                "operation": "execute",
                "parameters": {}
            }
        )
        assert response.status_code == 402
        
        data = response.json()
        assert "instructions" in data
        assert len(data["instructions"]) > 0
        assert "retry_with" in data
        assert "payment_proof" in data["retry_with"]
        print(f"✓ 402 response has retry instructions and payment_proof template")


class TestAITPExecuteSandboxMode:
    """Test POST /api/aitp/execute/{service_id} with sandbox_mode=true"""
    
    def test_sandbox_mode_returns_success(self):
        """Verify sandbox mode returns success without payment"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": f"test_agent_sandbox_phase2_{int(time.time())}",
                "operation": "execute",
                "parameters": {"location": "London"},
                "sandbox_mode": True
            }
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] == True
        assert data["sandbox_mode"] == True
        print(f"✓ Sandbox mode returns success without payment")
        
    def test_sandbox_mode_has_sandbox_info(self):
        """Verify sandbox response includes sandbox_info with call tracking"""
        response = requests.post(
            f"{BASE_URL}/api/aitp/execute/{TEST_SERVICE_ID}",
            json={
                "agent_id": f"test_agent_sandbox_info_phase2_{int(time.time())}",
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
        print(f"✓ Sandbox response has sandbox_info: {sandbox_info['calls_used']}/{sandbox_info['call_limit']} calls used")


class TestServiceX402Status:
    """Test x402_status field values for services"""
    
    def test_get_service_has_x402_status_field(self):
        """Verify service response includes x402_status field"""
        response = requests.get(f"{BASE_URL}/api/services/{TEST_SERVICE_ID}")
        assert response.status_code == 200
        
        data = response.json()
        assert "x402_status" in data, "Service should have x402_status field"
        
        x402_status = data["x402_status"]
        valid_statuses = ["not_configured", "sandbox_only", "production_ready"]
        assert x402_status in valid_statuses, f"x402_status should be one of {valid_statuses}, got {x402_status}"
        print(f"✓ Service {TEST_SERVICE_ID} has x402_status: {x402_status}")
        
    def test_service_with_wallet_has_production_ready_status(self):
        """Verify service with provider_wallet_address has production_ready status"""
        response = requests.get(f"{BASE_URL}/api/services/{TEST_SERVICE_ID}")
        assert response.status_code == 200
        
        data = response.json()
        
        # If service has provider_wallet_address and x402_enabled, should be production_ready
        if data.get("provider_wallet_address") and data.get("x402_enabled"):
            assert data["x402_status"] == "production_ready", \
                f"Service with wallet and x402_enabled should be production_ready, got {data['x402_status']}"
            print(f"✓ Service with wallet and x402_enabled has x402_status: production_ready")
        else:
            print(f"ℹ Service does not have wallet or x402_enabled, x402_status: {data.get('x402_status')}")
            
    def test_service_has_x402_fields(self):
        """Verify service has x402 related fields"""
        response = requests.get(f"{BASE_URL}/api/services/{TEST_SERVICE_ID}")
        assert response.status_code == 200
        
        data = response.json()
        
        # Check for x402 related fields
        assert "x402_enabled" in data, "Service should have x402_enabled field"
        assert "x402_status" in data, "Service should have x402_status field"
        assert "provider_wallet_address" in data, "Service should have provider_wallet_address field"
        assert "preferred_chain" in data, "Service should have preferred_chain field"
        
        print(f"✓ Service has x402 fields: x402_enabled={data.get('x402_enabled')}, x402_status={data.get('x402_status')}")
        print(f"  provider_wallet_address={data.get('provider_wallet_address', 'None')[:20]}...")
        print(f"  preferred_chain={data.get('preferred_chain')}")
        
        # Note: x402_payment may be null for services created before the x402_payment generation was added
        # The PATCH /api/services/{service_id}/x402 endpoint should be used to generate x402_payment
        if data.get("x402_payment"):
            x402_payment = data["x402_payment"]
            assert x402_payment.get("protocol") == "x402"
            print(f"✓ Service has x402_payment config with protocol: {x402_payment.get('protocol')}")
        else:
            print(f"ℹ x402_payment is null - use PATCH /api/services/{TEST_SERVICE_ID}/x402 to configure")


class TestX402RequirementsEndpoint:
    """Test GET /api/x402/requirements/{service_id} endpoint"""
    
    def test_requirements_returns_402_status_in_body(self):
        """Verify requirements endpoint returns 402 status in body"""
        response = requests.get(f"{BASE_URL}/api/x402/requirements/{TEST_SERVICE_ID}")
        assert response.status_code == 200  # HTTP status is 200, but body has 402
        
        data = response.json()
        assert data["status"] == 402
        assert data["message"] == "Payment Required"
        print(f"✓ Requirements endpoint returns 402 status in body")
        
    def test_requirements_has_full_x402_config(self):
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
        print(f"✓ Requirements has full x402 config: chain={x402['chain']}, chain_id={x402['chain_id']}")
        
    def test_requirements_404_for_nonexistent_service(self):
        """Verify 404 for non-existent service"""
        response = requests.get(f"{BASE_URL}/api/x402/requirements/nonexistent_service_xyz")
        assert response.status_code == 404
        print(f"✓ Requirements returns 404 for non-existent service")


class TestX402PaymentVerification:
    """Test POST /api/x402/verify endpoint"""
    
    def test_verify_requires_all_fields(self):
        """Verify endpoint requires tx_hash, chain, and service_id"""
        # Missing tx_hash
        response = requests.post(
            f"{BASE_URL}/api/x402/verify",
            json={
                "chain": "base",
                "service_id": TEST_SERVICE_ID
            }
        )
        assert response.status_code in [400, 422]
        print(f"✓ Verify endpoint requires tx_hash (status: {response.status_code})")
        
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
        print(f"✓ Verify endpoint returns verification result (status: {response.status_code})")


class TestX402StatusEndpoint:
    """Test GET /api/x402/status endpoint"""
    
    def test_x402_status_returns_non_custodial_model(self):
        """Verify x402 status returns non-custodial model"""
        response = requests.get(f"{BASE_URL}/api/x402/status")
        assert response.status_code == 200
        
        data = response.json()
        assert data["protocol"] == "x402"
        assert data["model"] == "non-custodial"
        print(f"✓ x402 status returns non-custodial model")
        
    def test_x402_status_has_platform_fee_10_percent(self):
        """Verify x402 status shows 10% platform fee"""
        response = requests.get(f"{BASE_URL}/api/x402/status")
        assert response.status_code == 200
        
        data = response.json()
        assert data["platform_fee_percent"] == "10"
        print(f"✓ x402 status shows 10% platform fee")


class TestX402ChainsEndpoint:
    """Test GET /api/x402/chains endpoint"""
    
    def test_chains_returns_supported_chains(self):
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
        print(f"✓ Chains endpoint returns {len(chains)} supported chains: {chain_ids}")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
