"""
Test AP2 (Agent Payments Protocol) and IPFS Service Endpoints

Tests:
- AP2 Agent Card endpoint at /api/well-known/agent.json
- AP2 Config endpoint at /api/ap2/config
- AP2 Mandate Verification endpoint at /api/ap2/mandates/verify (cart and intent)
- AP2 Payment Settlement endpoint at /api/ap2/payments/settle
- AP2 Payment Status endpoint at /api/ap2/payments/{mandate_id}/status
- AP2 Stats endpoint at /api/ap2/stats
- IPFS Service endpoint at /api/ipfs/pin/json
- IPFS Health endpoint at /api/ipfs/health
"""

import pytest
import requests
import os
import uuid
from datetime import datetime, timezone, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')


@pytest.fixture
def api_client():
    """Shared requests session"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session


class TestAP2AgentCard:
    """Test AP2 Agent Card endpoint - /.well-known/agent.json"""
    
    def test_agent_card_endpoint_returns_200(self, api_client):
        """Test that agent card endpoint returns 200"""
        response = api_client.get(f"{BASE_URL}/api/well-known/agent.json")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        print("✓ AP2 Agent Card endpoint returns 200")
    
    def test_agent_card_has_required_fields(self, api_client):
        """Test that agent card has all required AP2 fields"""
        response = api_client.get(f"{BASE_URL}/api/well-known/agent.json")
        assert response.status_code == 200
        
        data = response.json()
        
        # Check required identity fields
        assert "name" in data, "Missing 'name' field"
        assert "description" in data, "Missing 'description' field"
        assert "url" in data, "Missing 'url' field"
        assert "version" in data, "Missing 'version' field"
        
        # Check AP2 specific fields
        assert "supports_ap2_mandates" in data, "Missing 'supports_ap2_mandates' field"
        assert data["supports_ap2_mandates"] == True, "supports_ap2_mandates should be True"
        
        assert "payment_capabilities" in data, "Missing 'payment_capabilities' field"
        assert "merchant_id" in data, "Missing 'merchant_id' field"
        assert "actions" in data, "Missing 'actions' field"
        
        print(f"✓ Agent Card has all required fields: name={data['name']}")
    
    def test_agent_card_payment_capabilities(self, api_client):
        """Test that payment capabilities are properly configured"""
        response = api_client.get(f"{BASE_URL}/api/well-known/agent.json")
        assert response.status_code == 200
        
        data = response.json()
        payment_caps = data.get("payment_capabilities", {})
        
        # Check payment methods
        assert "supported_payment_methods" in payment_caps
        payment_methods = payment_caps["supported_payment_methods"]
        assert len(payment_methods) >= 1, "Should have at least one payment method"
        
        # Check for USDC support
        usdc_method = next((m for m in payment_methods if m.get("type") == "usdc"), None)
        assert usdc_method is not None, "Should support USDC payment method"
        assert "base" in usdc_method.get("networks", []), "USDC should support base network"
        
        # Check mandate support
        assert "supported_mandates" in payment_caps
        mandates = payment_caps["supported_mandates"]
        mandate_types = [m.get("type") for m in mandates]
        assert "cart" in mandate_types, "Should support cart mandates"
        assert "intent" in mandate_types, "Should support intent mandates"
        
        # Check endpoints
        assert "verification_endpoint" in payment_caps
        assert "payment_endpoint" in payment_caps
        
        print(f"✓ Payment capabilities configured: {len(payment_methods)} methods, {len(mandates)} mandate types")
    
    def test_agent_card_actions(self, api_client):
        """Test that agent card exposes required actions"""
        response = api_client.get(f"{BASE_URL}/api/well-known/agent.json")
        assert response.status_code == 200
        
        data = response.json()
        actions = data.get("actions", [])
        action_names = [a.get("name") for a in actions]
        
        # Check required actions
        assert "verify_mandate" in action_names, "Should have verify_mandate action"
        assert "settle_payment" in action_names, "Should have settle_payment action"
        assert "check_payment_status" in action_names, "Should have check_payment_status action"
        
        print(f"✓ Agent Card exposes {len(actions)} actions: {action_names}")
    
    def test_agent_card_protocols(self, api_client):
        """Test that agent card lists supported protocols"""
        response = api_client.get(f"{BASE_URL}/api/well-known/agent.json")
        assert response.status_code == 200
        
        data = response.json()
        protocols = data.get("protocols", [])
        
        assert "AP2" in protocols, "Should list AP2 protocol"
        assert "x402" in protocols, "Should list x402 protocol"
        
        print(f"✓ Agent Card supports protocols: {protocols}")


class TestAP2Config:
    """Test AP2 Config endpoint - /api/ap2/config"""
    
    def test_config_endpoint_returns_200(self, api_client):
        """Test that config endpoint returns 200"""
        response = api_client.get(f"{BASE_URL}/api/ap2/config")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        print("✓ AP2 Config endpoint returns 200")
    
    def test_config_has_required_fields(self, api_client):
        """Test that config has all required fields"""
        response = api_client.get(f"{BASE_URL}/api/ap2/config")
        assert response.status_code == 200
        
        data = response.json()
        
        assert data.get("protocol") == "AP2", "Protocol should be AP2"
        assert data.get("version") == "1.0", "Version should be 1.0"
        assert "marketplace" in data, "Should have marketplace name"
        assert "endpoints" in data, "Should have endpoints"
        assert "supported_mandate_types" in data, "Should have supported_mandate_types"
        assert "supported_chains" in data, "Should have supported_chains"
        
        print(f"✓ AP2 Config: protocol={data['protocol']}, version={data['version']}")
    
    def test_config_endpoints(self, api_client):
        """Test that config lists all AP2 endpoints"""
        response = api_client.get(f"{BASE_URL}/api/ap2/config")
        assert response.status_code == 200
        
        data = response.json()
        endpoints = data.get("endpoints", {})
        
        assert "agent_card" in endpoints, "Should have agent_card endpoint"
        assert "mandate_verification" in endpoints, "Should have mandate_verification endpoint"
        assert "payment_settlement" in endpoints, "Should have payment_settlement endpoint"
        assert "payment_status" in endpoints, "Should have payment_status endpoint"
        assert "stats" in endpoints, "Should have stats endpoint"
        
        print(f"✓ AP2 Config lists {len(endpoints)} endpoints")
    
    def test_config_mandate_types(self, api_client):
        """Test that config supports cart and intent mandates"""
        response = api_client.get(f"{BASE_URL}/api/ap2/config")
        assert response.status_code == 200
        
        data = response.json()
        mandate_types = data.get("supported_mandate_types", [])
        
        assert "cart" in mandate_types, "Should support cart mandates"
        assert "intent" in mandate_types, "Should support intent mandates"
        
        print(f"✓ AP2 Config supports mandate types: {mandate_types}")


class TestAP2MandateVerification:
    """Test AP2 Mandate Verification endpoint - /api/ap2/mandates/verify"""
    
    def test_cart_mandate_verification_success(self, api_client):
        """Test cart mandate verification with valid data"""
        mandate_id = f"test_cart_{uuid.uuid4().hex[:8]}"
        
        request_data = {
            "mandate_id": mandate_id,
            "mandate_type": "cart",
            "mandate_content": {
                "mandate_id": mandate_id,
                "user_id": "did:example:user123",
                "agent_id": "agent_test_001",
                "merchant_id": "0x1234567890123456789012345678901234567890",
                "items": [
                    {"sku": "ai_research", "name": "AI Research", "price": 0.50, "quantity": 1}
                ],
                "total_amount": 0.50,
                "currency": "USD",
                "human_present": True,
                "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
            },
            "user_signature": {
                "algorithm": "ECDSA",
                "signature_value": "sandbox_test_signature",
                "timestamp": datetime.now(timezone.utc).isoformat()
            },
            "user_did": "did:example:user123",
            "agent_id": "agent_test_001"
        }
        
        response = api_client.post(f"{BASE_URL}/api/ap2/mandates/verify", json=request_data)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data.get("is_valid") == True, f"Mandate should be valid: {data}"
        assert data.get("mandate_id") == mandate_id
        assert data.get("mandate_type") == "cart"
        assert "verification_record_id" in data
        
        print(f"✓ Cart mandate verification successful: {mandate_id}")
        return data.get("verification_record_id")
    
    def test_intent_mandate_verification_success(self, api_client):
        """Test intent mandate verification with valid data"""
        mandate_id = f"test_intent_{uuid.uuid4().hex[:8]}"
        
        request_data = {
            "mandate_id": mandate_id,
            "mandate_type": "intent",
            "mandate_content": {
                "mandate_id": mandate_id,
                "user_id": "did:example:user456",
                "agent_id": "agent_test_002",
                "natural_language_intent": "Purchase AI services up to $10",
                "max_price": 10.00,
                "price_currency": "USD",
                "time_window_start": datetime.now(timezone.utc).isoformat(),
                "time_window_end": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat(),
                "human_present": False,
                "expires_at": (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
            },
            "user_signature": {
                "algorithm": "ECDSA",
                "signature_value": "sandbox_intent_signature",
                "timestamp": datetime.now(timezone.utc).isoformat()
            },
            "user_did": "did:example:user456",
            "agent_id": "agent_test_002"
        }
        
        response = api_client.post(f"{BASE_URL}/api/ap2/mandates/verify", json=request_data)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data.get("is_valid") == True, f"Mandate should be valid: {data}"
        assert data.get("mandate_id") == mandate_id
        assert data.get("mandate_type") == "intent"
        
        print(f"✓ Intent mandate verification successful: {mandate_id}")
    
    def test_mandate_verification_missing_signature(self, api_client):
        """Test mandate verification fails without signature"""
        mandate_id = f"test_nosig_{uuid.uuid4().hex[:8]}"
        
        request_data = {
            "mandate_id": mandate_id,
            "mandate_type": "cart",
            "mandate_content": {
                "mandate_id": mandate_id,
                "user_id": "did:example:user789",
                "agent_id": "agent_test_003",
                "merchant_id": "0x1234567890123456789012345678901234567890",
                "items": [],
                "total_amount": 0.50,
                "currency": "USD",
                "human_present": True,
                "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
            },
            "user_signature": {
                "algorithm": "ECDSA",
                "signature_value": "",  # Empty signature
                "timestamp": datetime.now(timezone.utc).isoformat()
            },
            "user_did": "did:example:user789",
            "agent_id": "agent_test_003"
        }
        
        response = api_client.post(f"{BASE_URL}/api/ap2/mandates/verify", json=request_data)
        assert response.status_code == 200  # Returns 200 with is_valid=False
        
        data = response.json()
        assert data.get("is_valid") == False, "Mandate should be invalid without signature"
        assert len(data.get("errors", [])) > 0, "Should have errors"
        
        print(f"✓ Mandate verification correctly rejects empty signature")
    
    def test_mandate_verification_expired(self, api_client):
        """Test mandate verification fails for expired mandate"""
        mandate_id = f"test_expired_{uuid.uuid4().hex[:8]}"
        
        request_data = {
            "mandate_id": mandate_id,
            "mandate_type": "cart",
            "mandate_content": {
                "mandate_id": mandate_id,
                "user_id": "did:example:user_expired",
                "agent_id": "agent_test_004",
                "merchant_id": "0x1234567890123456789012345678901234567890",
                "items": [{"sku": "test", "name": "Test", "price": 1.0, "quantity": 1}],
                "total_amount": 1.0,
                "currency": "USD",
                "human_present": True,
                "expires_at": (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()  # Expired
            },
            "user_signature": {
                "algorithm": "ECDSA",
                "signature_value": "sandbox_expired_test",
                "timestamp": datetime.now(timezone.utc).isoformat()
            },
            "user_did": "did:example:user_expired",
            "agent_id": "agent_test_004"
        }
        
        response = api_client.post(f"{BASE_URL}/api/ap2/mandates/verify", json=request_data)
        assert response.status_code == 200
        
        data = response.json()
        assert data.get("is_valid") == False, "Expired mandate should be invalid"
        
        print(f"✓ Mandate verification correctly rejects expired mandate")


class TestAP2PaymentSettlement:
    """Test AP2 Payment Settlement endpoint - /api/ap2/payments/settle"""
    
    def test_payment_settlement_success(self, api_client):
        """Test payment settlement with verified mandate"""
        # First create and verify a mandate
        mandate_id = f"test_settle_{uuid.uuid4().hex[:8]}"
        
        verify_request = {
            "mandate_id": mandate_id,
            "mandate_type": "cart",
            "mandate_content": {
                "mandate_id": mandate_id,
                "user_id": "did:example:payer123",
                "agent_id": "agent_settle_001",
                "merchant_id": "0x1234567890123456789012345678901234567890",
                "items": [{"sku": "ai_service", "name": "AI Service", "price": 0.25, "quantity": 1}],
                "total_amount": 0.25,
                "currency": "USD",
                "human_present": True,
                "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
            },
            "user_signature": {
                "algorithm": "ECDSA",
                "signature_value": "sandbox_settle_signature",
                "timestamp": datetime.now(timezone.utc).isoformat()
            },
            "user_did": "did:example:payer123",
            "agent_id": "agent_settle_001"
        }
        
        verify_response = api_client.post(f"{BASE_URL}/api/ap2/mandates/verify", json=verify_request)
        assert verify_response.status_code == 200
        verify_data = verify_response.json()
        assert verify_data.get("is_valid") == True
        verification_record_id = verify_data.get("verification_record_id")
        
        # Now settle the payment
        settle_request = {
            "mandate_id": mandate_id,
            "mandate_type": "cart",
            "verification_record_id": verification_record_id,
            "amount": 0.25,
            "currency": "USD",
            "payer_address": "0xPayer123456789012345678901234567890123456",
            "recipient_address": "0xRecipient12345678901234567890123456789012",
            "chain": "base"
        }
        
        settle_response = api_client.post(f"{BASE_URL}/api/ap2/payments/settle", json=settle_request)
        assert settle_response.status_code == 200, f"Expected 200, got {settle_response.status_code}: {settle_response.text}"
        
        settle_data = settle_response.json()
        assert settle_data.get("mandate_id") == mandate_id
        assert settle_data.get("payment_status") in ["pending", "confirmed"]
        
        print(f"✓ Payment settlement successful: {mandate_id}, status={settle_data.get('payment_status')}")
    
    def test_payment_settlement_invalid_mandate(self, api_client):
        """Test payment settlement fails for non-existent mandate"""
        settle_request = {
            "mandate_id": "nonexistent_mandate_12345",
            "mandate_type": "cart",
            "verification_record_id": "nonexistent_verification",
            "amount": 1.0,
            "currency": "USD",
            "payer_address": "0xPayer123456789012345678901234567890123456",
            "recipient_address": "0xRecipient12345678901234567890123456789012",
            "chain": "base"
        }
        
        response = api_client.post(f"{BASE_URL}/api/ap2/payments/settle", json=settle_request)
        assert response.status_code == 404, f"Expected 404 for non-existent mandate, got {response.status_code}"
        
        print(f"✓ Payment settlement correctly rejects non-existent mandate")


class TestAP2PaymentStatus:
    """Test AP2 Payment Status endpoint - /api/ap2/payments/{mandate_id}/status"""
    
    def test_payment_status_after_settlement(self, api_client):
        """Test payment status retrieval after settlement"""
        # Create, verify, and settle a mandate
        mandate_id = f"test_status_{uuid.uuid4().hex[:8]}"
        
        # Verify mandate
        verify_request = {
            "mandate_id": mandate_id,
            "mandate_type": "cart",
            "mandate_content": {
                "mandate_id": mandate_id,
                "user_id": "did:example:status_user",
                "agent_id": "agent_status_001",
                "merchant_id": "0x1234567890123456789012345678901234567890",
                "items": [{"sku": "test", "name": "Test", "price": 0.10, "quantity": 1}],
                "total_amount": 0.10,
                "currency": "USD",
                "human_present": True,
                "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
            },
            "user_signature": {
                "algorithm": "ECDSA",
                "signature_value": "sandbox_status_signature",
                "timestamp": datetime.now(timezone.utc).isoformat()
            },
            "user_did": "did:example:status_user",
            "agent_id": "agent_status_001"
        }
        
        verify_response = api_client.post(f"{BASE_URL}/api/ap2/mandates/verify", json=verify_request)
        verify_data = verify_response.json()
        verification_record_id = verify_data.get("verification_record_id")
        
        # Settle payment
        settle_request = {
            "mandate_id": mandate_id,
            "mandate_type": "cart",
            "verification_record_id": verification_record_id,
            "amount": 0.10,
            "currency": "USD",
            "payer_address": "0xStatusPayer12345678901234567890123456789",
            "recipient_address": "0xStatusRecipient123456789012345678901234",
            "chain": "base"
        }
        api_client.post(f"{BASE_URL}/api/ap2/payments/settle", json=settle_request)
        
        # Check status
        status_response = api_client.get(f"{BASE_URL}/api/ap2/payments/{mandate_id}/status")
        assert status_response.status_code == 200, f"Expected 200, got {status_response.status_code}"
        
        status_data = status_response.json()
        assert status_data.get("mandate_id") == mandate_id
        assert "payment_status" in status_data
        assert "settlement_timestamp" in status_data
        
        print(f"✓ Payment status retrieved: {mandate_id}, status={status_data.get('payment_status')}")
    
    def test_payment_status_not_found(self, api_client):
        """Test payment status returns 404 for non-existent mandate"""
        response = api_client.get(f"{BASE_URL}/api/ap2/payments/nonexistent_mandate_xyz/status")
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        
        print(f"✓ Payment status correctly returns 404 for non-existent mandate")


class TestAP2Stats:
    """Test AP2 Stats endpoint - /api/ap2/stats"""
    
    def test_stats_endpoint_returns_200(self, api_client):
        """Test that stats endpoint returns 200"""
        response = api_client.get(f"{BASE_URL}/api/ap2/stats")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        print("✓ AP2 Stats endpoint returns 200")
    
    def test_stats_has_required_fields(self, api_client):
        """Test that stats has all required fields"""
        response = api_client.get(f"{BASE_URL}/api/ap2/stats")
        assert response.status_code == 200
        
        data = response.json()
        
        assert data.get("protocol") == "AP2", "Protocol should be AP2"
        assert data.get("version") == "1.0", "Version should be 1.0"
        assert "verifications" in data, "Should have verifications stats"
        assert "by_mandate_type" in data, "Should have by_mandate_type stats"
        assert "payments" in data, "Should have payments stats"
        assert "timestamp" in data, "Should have timestamp"
        
        print(f"✓ AP2 Stats has all required fields")
    
    def test_stats_verification_metrics(self, api_client):
        """Test that stats includes verification metrics"""
        response = api_client.get(f"{BASE_URL}/api/ap2/stats")
        assert response.status_code == 200
        
        data = response.json()
        verifications = data.get("verifications", {})
        
        assert "total" in verifications, "Should have total verifications"
        assert "valid" in verifications, "Should have valid verifications"
        assert "invalid" in verifications, "Should have invalid verifications"
        assert "success_rate" in verifications, "Should have success_rate"
        
        print(f"✓ AP2 Stats verifications: total={verifications.get('total')}, valid={verifications.get('valid')}")
    
    def test_stats_payment_metrics(self, api_client):
        """Test that stats includes payment metrics"""
        response = api_client.get(f"{BASE_URL}/api/ap2/stats")
        assert response.status_code == 200
        
        data = response.json()
        payments = data.get("payments", {})
        
        assert "total" in payments, "Should have total payments"
        assert "pending" in payments, "Should have pending payments"
        assert "confirmed" in payments, "Should have confirmed payments"
        
        print(f"✓ AP2 Stats payments: total={payments.get('total')}, pending={payments.get('pending')}")


class TestIPFSService:
    """Test IPFS Service endpoints - /api/ipfs/*"""
    
    def test_ipfs_health_endpoint(self, api_client):
        """Test IPFS health endpoint"""
        response = api_client.get(f"{BASE_URL}/api/ipfs/health")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "status" in data, "Should have status field"
        assert "provider" in data, "Should have provider field"
        assert data.get("provider") == "Pinata", "Provider should be Pinata"
        
        print(f"✓ IPFS Health: status={data.get('status')}, provider={data.get('provider')}")
    
    def test_ipfs_service_info(self, api_client):
        """Test IPFS service info endpoint"""
        response = api_client.get(f"{BASE_URL}/api/ipfs/")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data.get("service") == "IPFS Storage Service", "Should be IPFS Storage Service"
        assert "operations" in data, "Should list operations"
        assert "payment_info" in data, "Should have payment info"
        
        operations = data.get("operations", [])
        operation_names = [op.get("name") for op in operations]
        assert "Pin JSON" in operation_names, "Should have Pin JSON operation"
        
        print(f"✓ IPFS Service Info: {len(operations)} operations available")
    
    def test_ipfs_pin_json_requires_payment(self, api_client):
        """Test IPFS pin JSON requires payment proof"""
        request_data = {
            "content": {"test": "data"},
            "name": "test_pin"
        }
        
        # Without payment proof
        response = api_client.post(f"{BASE_URL}/api/ipfs/pin/json", json=request_data)
        assert response.status_code == 402, f"Expected 402 Payment Required, got {response.status_code}"
        
        print(f"✓ IPFS Pin JSON correctly requires payment (402)")
    
    def test_ipfs_pin_json_with_sandbox_payment(self, api_client):
        """Test IPFS pin JSON with sandbox payment"""
        request_data = {
            "content": {
                "message": "Hello IPFS from test!",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "test_id": f"test_{uuid.uuid4().hex[:8]}"
            },
            "name": "test_pin_sandbox"
        }
        
        headers = {"X-Payment-Proof": "sandbox_test"}
        response = api_client.post(
            f"{BASE_URL}/api/ipfs/pin/json",
            json=request_data,
            headers=headers
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data.get("success") == True, "Should be successful"
        assert "cid" in data, "Should return CID"
        assert "gateway_url" in data, "Should return gateway URL"
        
        print(f"✓ IPFS Pin JSON successful: CID={data.get('cid')[:20]}...")
    
    def test_ipfs_list_pins(self, api_client):
        """Test IPFS list pins endpoint"""
        response = api_client.get(f"{BASE_URL}/api/ipfs/pins")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data.get("success") == True, "Should be successful"
        assert "pins" in data, "Should have pins list"
        assert "count" in data, "Should have count"
        
        print(f"✓ IPFS List Pins: {data.get('count')} pins returned")


class TestIPFSIntegrationWithOriginalServices:
    """Test IPFS service integration with Original Services page"""
    
    def test_original_services_endpoint(self, api_client):
        """Test that original services endpoint returns IPFS service"""
        response = api_client.get(f"{BASE_URL}/api/original-services/")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "services" in data, "Should have services list"
        
        print(f"✓ Original Services endpoint returns {len(data.get('services', []))} services")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
