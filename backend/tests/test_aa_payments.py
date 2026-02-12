"""
Test Account Abstraction Payments API Endpoints

Tests for:
- GET /api/aa/status - Service status with components
- GET /api/aa/chains - Supported chains
- GET /api/aa/agents/wallets - List agent wallets
- GET /api/aa/integration-guide - SDK integration guide
- GET /api/aa/gas/tank - Gas Tank status
- POST /api/aa/agents/wallets - Create wallet (503 when not configured)
- POST /api/aa/payments/execute - Execute payment (503 when not configured)
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')


class TestAAPaymentsStatus:
    """Test AA Payments status and configuration endpoints"""
    
    def test_get_aa_status(self):
        """GET /api/aa/status - Returns service status with components"""
        response = requests.get(f"{BASE_URL}/api/aa/status")
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "enabled" in data
        assert "components" in data
        assert "supported_chains" in data
        assert "default_chain_id" in data
        assert "features" in data
        
        # Verify components structure
        components = data["components"]
        assert "privy_wallets" in components
        assert "gelato_bundler" in components
        assert "gelato_paymaster" in components
        
        # Each component should have enabled and description
        for comp_name, comp_data in components.items():
            assert "enabled" in comp_data, f"Component {comp_name} missing 'enabled'"
            assert "description" in comp_data, f"Component {comp_name} missing 'description'"
        
        # Since API keys are not configured, all should be disabled
        assert data["enabled"] == False, "AA should be disabled when API keys not configured"
        assert components["privy_wallets"]["enabled"] == False
        assert components["gelato_bundler"]["enabled"] == False
        assert components["gelato_paymaster"]["enabled"] == False
        
        # Verify features
        features = data["features"]
        assert "gas_abstraction" in features
        assert "sponsored_transactions" in features
        assert "agent_wallets" in features
        
        print(f"✓ AA Status: enabled={data['enabled']}, components verified")
    
    def test_get_supported_chains(self):
        """GET /api/aa/chains - Returns supported chains with Base Sepolia as default"""
        response = requests.get(f"{BASE_URL}/api/aa/chains")
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "chains" in data
        assert "default_chain_id" in data
        
        chains = data["chains"]
        assert isinstance(chains, list)
        assert len(chains) > 0
        
        # Verify Base Sepolia is present
        chain_ids = [c["chain_id"] for c in chains]
        assert 84532 in chain_ids, "Base Sepolia (84532) should be in supported chains"
        
        # Verify default chain is Base Sepolia
        assert data["default_chain_id"] == 84532, "Default chain should be Base Sepolia (84532)"
        
        # Verify chain structure
        for chain in chains:
            assert "chain_id" in chain
            assert "name" in chain
            assert "display_name" in chain
            assert "is_testnet" in chain
            assert "explorer" in chain
        
        # Find Base Sepolia and verify it's a testnet
        base_sepolia = next((c for c in chains if c["chain_id"] == 84532), None)
        assert base_sepolia is not None
        assert base_sepolia["is_testnet"] == True
        assert base_sepolia["name"] == "base-sepolia"
        
        print(f"✓ Chains: {len(chains)} chains, default={data['default_chain_id']}")


class TestAAAgentWallets:
    """Test AA Agent Wallet endpoints"""
    
    def test_list_agent_wallets_empty(self):
        """GET /api/aa/agents/wallets - Returns empty list initially"""
        response = requests.get(f"{BASE_URL}/api/aa/agents/wallets")
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "wallets" in data
        assert "count" in data
        
        # Wallets should be a list
        assert isinstance(data["wallets"], list)
        assert data["count"] == len(data["wallets"])
        
        print(f"✓ Agent Wallets: {data['count']} wallets found")
    
    def test_create_wallet_returns_503_when_not_configured(self):
        """POST /api/aa/agents/wallets - Returns 503/520 when Privy not configured"""
        response = requests.post(
            f"{BASE_URL}/api/aa/agents/wallets",
            json={
                "agent_id": "test_agent_001",
                "agent_name": "Test Agent"
            }
        )
        
        # Should return 503 Service Unavailable when Privy not configured
        # Note: 520 is returned by some CDN/proxy configurations for 503
        assert response.status_code in [503, 520], f"Expected 503 or 520, got {response.status_code}"
        
        data = response.json()
        assert "detail" in data
        # Verify error message mentions Privy configuration
        detail_str = str(data["detail"]).lower()
        assert "privy" in detail_str or "PRIVY" in str(data["detail"])
        
        print(f"✓ Create Wallet: Correctly returns {response.status_code} when Privy not configured")
    
    def test_get_agent_wallet_not_found(self):
        """GET /api/aa/agents/{agent_id}/wallet - Returns 404 for non-existent agent"""
        response = requests.get(f"{BASE_URL}/api/aa/agents/nonexistent_agent/wallet")
        
        assert response.status_code == 404
        data = response.json()
        assert "detail" in data
        
        print(f"✓ Get Agent Wallet: Correctly returns 404 for non-existent agent")


class TestAAPayments:
    """Test AA Payment execution endpoints"""
    
    def test_execute_payment_returns_503_when_not_configured(self):
        """POST /api/aa/payments/execute - Returns 503/520 when AA not fully configured"""
        response = requests.post(
            f"{BASE_URL}/api/aa/payments/execute",
            json={
                "agent_id": "test_agent_001",
                "service_id": "test_service_001",
                "amount_usd": 1.00,
                "provider_address": "0x1234567890123456789012345678901234567890"
            }
        )
        
        # Should return 503 Service Unavailable when AA not configured
        # Note: 520 is returned by some CDN/proxy configurations for 503
        assert response.status_code in [503, 520], f"Expected 503 or 520, got {response.status_code}"
        
        data = response.json()
        assert "detail" in data
        
        # Verify error includes component status
        if isinstance(data["detail"], dict):
            assert "error" in data["detail"] or "components" in data["detail"]
        
        print(f"✓ Execute Payment: Correctly returns {response.status_code} when AA not configured")


class TestAAGasAndIntegration:
    """Test AA Gas Tank and Integration Guide endpoints"""
    
    def test_get_gas_tank_status(self):
        """GET /api/aa/gas/tank - Returns Gas Tank status"""
        response = requests.get(f"{BASE_URL}/api/aa/gas/tank")
        
        assert response.status_code == 200
        data = response.json()
        
        # When not configured, should return disabled status
        assert "enabled" in data or "message" in data
        
        # If enabled is present, it should be False when not configured
        if "enabled" in data:
            assert data["enabled"] == False
        
        print(f"✓ Gas Tank: Status returned correctly")
    
    def test_get_integration_guide(self):
        """GET /api/aa/integration-guide - Returns full SDK integration guide"""
        response = requests.get(f"{BASE_URL}/api/aa/integration-guide")
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "title" in data
        assert "description" in data
        assert "status" in data
        assert "sdk_usage" in data
        assert "api_endpoints" in data
        assert "benefits" in data
        assert "requirements" in data
        
        # Verify SDK usage has Python and JavaScript examples
        sdk_usage = data["sdk_usage"]
        assert "python" in sdk_usage
        assert "javascript" in sdk_usage
        
        # Verify Python example contains key methods
        python_example = sdk_usage["python"]
        assert "create_wallet" in python_example
        assert "execute_payment" in python_example
        assert "get_payment_status" in python_example
        
        # Verify JavaScript example contains key methods
        js_example = sdk_usage["javascript"]
        assert "createWallet" in js_example
        assert "executePayment" in js_example
        assert "getPaymentStatus" in js_example
        
        # Verify API endpoints
        api_endpoints = data["api_endpoints"]
        assert "create_wallet" in api_endpoints
        assert "execute_payment" in api_endpoints
        assert "get_status" in api_endpoints
        assert "list_payments" in api_endpoints
        
        # Verify benefits list
        benefits = data["benefits"]
        assert isinstance(benefits, list)
        assert len(benefits) > 0
        
        print(f"✓ Integration Guide: Complete guide with SDK examples returned")


class TestAAValidation:
    """Test AA endpoint validation"""
    
    def test_execute_payment_validation_amount(self):
        """POST /api/aa/payments/execute - Validates amount_usd > 0"""
        response = requests.post(
            f"{BASE_URL}/api/aa/payments/execute",
            json={
                "agent_id": "test_agent",
                "service_id": "test_service",
                "amount_usd": 0,  # Invalid: must be > 0
                "provider_address": "0x1234567890123456789012345678901234567890"
            }
        )
        
        # Should return 422 for validation error (amount must be > 0)
        assert response.status_code == 422, f"Expected 422 for invalid amount, got {response.status_code}"
        
        print(f"✓ Payment Validation: Correctly rejects amount_usd <= 0")
    
    def test_execute_payment_validation_missing_fields(self):
        """POST /api/aa/payments/execute - Validates required fields"""
        response = requests.post(
            f"{BASE_URL}/api/aa/payments/execute",
            json={
                "agent_id": "test_agent"
                # Missing: service_id, amount_usd, provider_address
            }
        )
        
        # Should return 422 for missing required fields
        assert response.status_code == 422, f"Expected 422 for missing fields, got {response.status_code}"
        
        print(f"✓ Payment Validation: Correctly rejects missing required fields")
    
    def test_create_wallet_validation_missing_fields(self):
        """POST /api/aa/agents/wallets - Validates required fields"""
        response = requests.post(
            f"{BASE_URL}/api/aa/agents/wallets",
            json={
                "agent_id": "test_agent"
                # Missing: agent_name
            }
        )
        
        # Should return 422 for missing required fields
        assert response.status_code == 422, f"Expected 422 for missing fields, got {response.status_code}"
        
        print(f"✓ Wallet Validation: Correctly rejects missing required fields")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
