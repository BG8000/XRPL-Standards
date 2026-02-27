"""
Test Revenue Dashboard APIs and x402 Removal
=============================================

P0 Tests:
- Revenue Dashboard backend API at /api/revenue/dashboard returns proper data with network=Mainnet
- Revenue Dashboard backend API at /api/revenue/payments returns payment history
- Revenue Dashboard backend API at /api/revenue/services returns service revenue data

P1 Tests:
- x402 router endpoints are removed - /api/x402/config should return 404 or not found
- x402 payment verification endpoints removed - /api/x402/verify should return 404
- /api/well-known/agents.json references Masumi instead of x402 in payments section
- /api/ai-metadata references Masumi instead of x402
- /api/original-services payment info references masumi not x402
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')


class TestRevenueDashboard:
    """P0: Revenue Dashboard API Tests"""
    
    def test_revenue_dashboard_endpoint_exists(self):
        """Test that /api/revenue/dashboard endpoint exists and returns data"""
        response = requests.get(f"{BASE_URL}/api/revenue/dashboard")
        print(f"Revenue Dashboard Status: {response.status_code}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        print(f"Revenue Dashboard Response Keys: {list(data.keys())}")
        
        # Check expected fields
        assert "network" in data, "Missing 'network' field"
        assert "overview" in data, "Missing 'overview' field"
        
        # Verify network is Mainnet as per requirements
        print(f"Network: {data.get('network')}")
        assert data.get("network") == "Mainnet", f"Expected network=Mainnet, got {data.get('network')}"
        
    def test_revenue_dashboard_overview_fields(self):
        """Test that overview contains expected revenue fields"""
        response = requests.get(f"{BASE_URL}/api/revenue/dashboard")
        assert response.status_code == 200
        
        data = response.json()
        overview = data.get("overview", {})
        print(f"Overview fields: {list(overview.keys())}")
        
        # Check expected overview fields
        expected_fields = ["total_revenue_ada", "total_payments", "total_services"]
        for field in expected_fields:
            assert field in overview, f"Missing overview field: {field}"
            print(f"  {field}: {overview.get(field)}")
    
    def test_revenue_dashboard_wallet_info(self):
        """Test that wallet info is included in dashboard"""
        response = requests.get(f"{BASE_URL}/api/revenue/dashboard")
        assert response.status_code == 200
        
        data = response.json()
        assert "wallet" in data, "Missing 'wallet' field in dashboard"
        print(f"Wallet info: {data.get('wallet')}")
        
    def test_revenue_payments_endpoint(self):
        """Test that /api/revenue/payments returns payment history"""
        response = requests.get(f"{BASE_URL}/api/revenue/payments")
        print(f"Revenue Payments Status: {response.status_code}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        print(f"Payments Response Keys: {list(data.keys())}")
        
        # Should have payments list
        assert "payments" in data, "Missing 'payments' field"
        print(f"Number of payments: {len(data.get('payments', []))}")
        
    def test_revenue_services_endpoint(self):
        """Test that /api/revenue/services returns service revenue data"""
        response = requests.get(f"{BASE_URL}/api/revenue/services")
        print(f"Revenue Services Status: {response.status_code}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        print(f"Services Response Keys: {list(data.keys())}")
        
        # Should have services list
        assert "services" in data or "total_services" in data, "Missing services data"


class TestX402Removal:
    """P1: x402 Router Endpoints Removed Tests"""
    
    def test_x402_config_endpoint_removed(self):
        """Test that /api/x402/config returns 404 (removed)"""
        response = requests.get(f"{BASE_URL}/api/x402/config")
        print(f"x402 config status: {response.status_code}")
        
        # Should return 404 as x402 routes are removed
        assert response.status_code == 404, f"Expected 404 (removed), got {response.status_code}"
        print("PASS: x402/config endpoint correctly removed")
        
    def test_x402_verify_endpoint_removed(self):
        """Test that /api/x402/verify returns 404 (removed)"""
        response = requests.post(f"{BASE_URL}/api/x402/verify", json={"tx_hash": "test"})
        print(f"x402 verify status: {response.status_code}")
        
        # Should return 404 as x402 routes are removed
        assert response.status_code == 404, f"Expected 404 (removed), got {response.status_code}"
        print("PASS: x402/verify endpoint correctly removed")
        
    def test_x402_providers_endpoint_removed(self):
        """Test that /api/x402/providers returns 404 (removed)"""
        response = requests.get(f"{BASE_URL}/api/x402/providers")
        print(f"x402 providers status: {response.status_code}")
        
        # Should return 404 as x402 routes are removed
        assert response.status_code == 404, f"Expected 404 (removed), got {response.status_code}"
        print("PASS: x402/providers endpoint correctly removed")


class TestAgentsJsonMasumiReferences:
    """P1: Check agents.json and ai-metadata reference Masumi"""
    
    def test_agents_json_payments_mentions_masumi(self):
        """Test that /api/well-known/agents.json payments section references Masumi"""
        response = requests.get(f"{BASE_URL}/api/well-known/agents.json")
        print(f"agents.json status: {response.status_code}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        
        # Check payments section mentions Masumi
        payments = data.get("payments", {})
        print(f"Payments section: {payments}")
        
        # Check protocol is masumi
        protocol = payments.get("protocol", "")
        print(f"Payment protocol: {protocol}")
        assert "masumi" in protocol.lower(), f"Expected payment protocol to be 'masumi', got '{protocol}'"
        
        # Check that x402 is NOT mentioned in payments
        payments_str = str(payments).lower()
        assert "x402" not in payments_str, "x402 should not be mentioned in payments section"
        print("PASS: agents.json payments section references Masumi, not x402")
        
    def test_agents_json_protocols_has_masumi(self):
        """Test that protocols_supported includes masumi"""
        response = requests.get(f"{BASE_URL}/api/well-known/agents.json")
        assert response.status_code == 200
        
        data = response.json()
        protocols = data.get("protocols_supported", {})
        print(f"Protocols supported: {list(protocols.keys())}")
        
        assert "masumi" in protocols, "Expected 'masumi' in protocols_supported"
        print(f"Masumi protocol info: {protocols.get('masumi')}")
        
    def test_ai_metadata_references_masumi(self):
        """Test that /api/ai-metadata references Masumi instead of x402"""
        response = requests.get(f"{BASE_URL}/api/ai-metadata")
        print(f"ai-metadata status: {response.status_code}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        data_str = str(data).lower()
        
        # Should reference Masumi
        assert "masumi" in data_str, "Expected Masumi to be mentioned in ai-metadata"
        print("PASS: ai-metadata references Masumi")
        
        # Check for payment_model property
        additional_props = data.get("additionalProperty", [])
        payment_model = None
        for prop in additional_props:
            if prop.get("name") == "payment_model":
                payment_model = prop.get("value")
                break
        
        if payment_model:
            print(f"Payment model: {payment_model}")
            assert "masumi" in payment_model.lower() or "cardano" in payment_model.lower(), \
                f"Expected payment model to mention Masumi/Cardano, got '{payment_model}'"


class TestOriginalServicesPaymentInfo:
    """P1: Check original services return masumi payment info"""
    
    def test_research_service_402_mentions_masumi(self):
        """Test that research service 402 response mentions Masumi, not x402"""
        response = requests.post(
            f"{BASE_URL}/api/original-services/research",
            json={"topic": "test"}
            # No payment proof - should get 402
        )
        
        print(f"Research (no payment) status: {response.status_code}")
        assert response.status_code == 402, f"Expected 402, got {response.status_code}"
        
        data = response.json()
        detail = data.get("detail", {})
        instructions = detail.get("instructions", [])
        instructions_str = " ".join(instructions).lower()
        
        print(f"402 instructions: {instructions}")
        
        # Should mention Masumi payment creation
        assert "masumi" in instructions_str, "Expected 402 instructions to mention Masumi"
        print("PASS: 402 response mentions Masumi payment")


class TestHealthAndBasicEndpoints:
    """Basic health check tests"""
    
    def test_health_endpoint(self):
        """Test health endpoint"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        print(f"Health: {response.json()}")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
