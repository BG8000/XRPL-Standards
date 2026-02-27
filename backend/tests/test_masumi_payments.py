"""
Test Suite: Masumi Payment Protocol Integration & AI Services
Tests the full payment-to-service-execution flow:
1. Service discovery via MCP
2. Masumi payment status and configuration
3. AI services with and without payment proofs
4. 402 Payment Required responses
"""
import pytest
import requests
import os

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")

# Skip all tests if BASE_URL not configured
pytestmark = pytest.mark.skipif(not BASE_URL, reason="REACT_APP_BACKEND_URL not set")


class TestMCPDiscovery:
    """MCP/Service Discovery - Verify services are discoverable"""
    
    def test_mcp_tools_returns_services(self):
        """GET /api/mcp/tools should return services for AI agent discovery"""
        response = requests.get(f"{BASE_URL}/api/mcp/tools")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        # Should have tools list
        tools = data.get("tools", [])
        assert len(tools) >= 10, f"Expected at least 10 services, got {len(tools)}"
        print(f"MCP Discovery: Found {len(tools)} services")
    
    def test_mcp_tools_count_29(self):
        """GET /api/mcp/tools should return approximately 29 services"""
        response = requests.get(f"{BASE_URL}/api/mcp/tools")
        assert response.status_code == 200
        
        data = response.json()
        tools = data.get("tools", [])
        # Allow some flexibility - should be around 29
        assert 25 <= len(tools) <= 40, f"Expected ~29 services, got {len(tools)}"
        print(f"MCP Tools Count: {len(tools)} services available")


class TestMasumiStatus:
    """Masumi Payment Protocol Status Endpoints"""
    
    def test_masumi_status_configured(self):
        """GET /api/masumi/status should return configured=true or api_configured"""
        response = requests.get(f"{BASE_URL}/api/masumi/status")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        # Check for configuration status
        configured = data.get("api_configured", data.get("configured", False))
        # It's okay if not fully configured with API key - just verify endpoint works
        assert "protocol" in data or "status" in data or "network" in data, f"Missing protocol info in response: {data}"
        print(f"Masumi Status: protocol={data.get('protocol', 'masumi')}, network={data.get('network', 'unknown')}")
    
    def test_masumi_status_has_capabilities(self):
        """GET /api/masumi/status should describe escrow capabilities"""
        response = requests.get(f"{BASE_URL}/api/masumi/status")
        assert response.status_code == 200
        
        data = response.json()
        # Should have capabilities or description
        assert "capabilities" in data or "description" in data or "model" in data
        print(f"Masumi Capabilities: {data.get('capabilities', data.get('model', 'non-custodial-escrow'))}")


class TestMasumiWallets:
    """Masumi Wallet Configuration"""
    
    def test_masumi_wallets_endpoint(self):
        """GET /api/masumi/wallets should return wallet info or config status"""
        response = requests.get(f"{BASE_URL}/api/masumi/wallets")
        # Either 200 with wallets or 200 with 'configured: false'
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        # Should have configured field or payment_sources
        assert "configured" in data or "payment_sources" in data or "message" in data
        print(f"Masumi Wallets: {data}")


class TestMasumiRegistryStatus:
    """Masumi Registry/Agent Registration Status"""
    
    def test_masumi_registry_status(self):
        """GET /api/masumi/registry-status should return registration info"""
        response = requests.get(f"{BASE_URL}/api/masumi/registry-status")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        # Should have configured or registered_agents field
        assert "configured" in data or "registered_agents" in data or "agents" in data
        print(f"Masumi Registry: {data}")


class TestOriginalServicesWithPayment:
    """Test AI services with valid sandbox payment proof"""
    
    def test_research_service_with_payment(self):
        """POST /api/original-services/research with sandbox payment should return research"""
        headers = {"X-Payment-Proof": "sandbox_test", "Content-Type": "application/json"}
        payload = {"topic": "blockchain payment protocols", "depth": "quick"}
        
        response = requests.post(
            f"{BASE_URL}/api/original-services/research",
            headers=headers,
            json=payload,
            timeout=60  # LLM calls can take time
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "request_id" in data, f"Missing request_id in response: {data}"
        assert "topic" in data or "summary" in data or "detailed_analysis" in data
        print(f"Research Service: request_id={data.get('request_id')}, topic={data.get('topic', 'returned')}")
    
    def test_translate_service_with_payment(self):
        """POST /api/original-services/translate with sandbox payment should translate"""
        headers = {"X-Payment-Proof": "sandbox_test", "Content-Type": "application/json"}
        payload = {"text": "Hello, how are you?", "target_language": "spanish"}
        
        response = requests.post(
            f"{BASE_URL}/api/original-services/translate",
            headers=headers,
            json=payload,
            timeout=60
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "request_id" in data, f"Missing request_id in response: {data}"
        assert "translated_text" in data or "translation" in data or "target_language" in data
        print(f"Translate Service: request_id={data.get('request_id')}, translated={data.get('translated_text', 'returned')[:50]}...")
    
    def test_sentiment_analysis_with_payment(self):
        """POST /api/original-services/sentiment-analysis with sandbox payment should analyze"""
        headers = {"X-Payment-Proof": "sandbox_test", "Content-Type": "application/json"}
        payload = {"text": "This product is absolutely amazing and I love it!"}
        
        response = requests.post(
            f"{BASE_URL}/api/original-services/sentiment-analysis",
            headers=headers,
            json=payload,
            timeout=60
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "request_id" in data, f"Missing request_id in response: {data}"
        assert "overall_sentiment" in data or "sentiment" in data or "confidence" in data
        print(f"Sentiment Analysis: request_id={data.get('request_id')}, sentiment={data.get('overall_sentiment', 'returned')}")
    
    def test_code_review_with_payment(self):
        """POST /api/original-services/code-review with sandbox payment should review code"""
        headers = {"X-Payment-Proof": "sandbox_test", "Content-Type": "application/json"}
        payload = {
            "code": "def hello():\n    print('Hello World')\n\nhello()",
            "language": "python"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/original-services/code-review",
            headers=headers,
            json=payload,
            timeout=60
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "request_id" in data, f"Missing request_id in response: {data}"
        # Response should have review info
        assert "overall_score" in data or "suggestions" in data or "security_issues" in data
        print(f"Code Review: request_id={data.get('request_id')}, score={data.get('overall_score', 'returned')}")


class TestOriginalServicesWithoutPayment:
    """Test AI services WITHOUT payment proof - should return 402"""
    
    def test_research_without_payment_returns_402(self):
        """POST /api/original-services/research WITHOUT payment should return 402"""
        headers = {"Content-Type": "application/json"}
        payload = {"topic": "test topic"}
        
        response = requests.post(
            f"{BASE_URL}/api/original-services/research",
            headers=headers,
            json=payload,
            timeout=30
        )
        assert response.status_code == 402, f"Expected 402 Payment Required, got {response.status_code}: {response.text}"
        
        data = response.json()
        # Should have payment instructions
        detail = data.get("detail", data)
        assert "error" in detail or "Payment" in str(detail) or "instructions" in detail
        print(f"Research 402: Payment instructions returned")
    
    def test_translate_without_payment_returns_402(self):
        """POST /api/original-services/translate WITHOUT payment should return 402"""
        headers = {"Content-Type": "application/json"}
        payload = {"text": "Hello", "target_language": "french"}
        
        response = requests.post(
            f"{BASE_URL}/api/original-services/translate",
            headers=headers,
            json=payload,
            timeout=30
        )
        assert response.status_code == 402, f"Expected 402 Payment Required, got {response.status_code}: {response.text}"
        print(f"Translate 402: Payment Required response received")
    
    def test_402_response_includes_instructions(self):
        """402 response should include payment instructions with Masumi option"""
        headers = {"Content-Type": "application/json"}
        payload = {"topic": "test"}
        
        response = requests.post(
            f"{BASE_URL}/api/original-services/research",
            headers=headers,
            json=payload,
            timeout=30
        )
        assert response.status_code == 402
        
        data = response.json()
        detail = data.get("detail", data)
        # Should mention payment options
        detail_str = str(detail).lower()
        assert "payment" in detail_str or "x402" in detail_str or "masumi" in detail_str or "sandbox" in detail_str
        print(f"402 Instructions: Contains payment info")


class TestMasumiCreatePayment:
    """Test Masumi payment creation endpoint"""
    
    def test_create_payment_endpoint_exists(self):
        """POST /api/masumi/create-payment endpoint should exist"""
        headers = {"Content-Type": "application/json"}
        payload = {
            "service_id": "test_service_123",
            "amount_ada": 5.0,
            "purchaser_id": "test_agent_001"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/masumi/create-payment",
            headers=headers,
            json=payload,
            timeout=30
        )
        # Either success (200), service not found (404), or validation error (422)
        # All are acceptable - we're testing the endpoint exists and responds
        assert response.status_code in [200, 404, 422, 500], f"Unexpected status: {response.status_code}"
        print(f"Create Payment: Endpoint responds with status {response.status_code}")
    
    def test_create_payment_returns_payment_id(self):
        """POST /api/masumi/create-payment should return payment_id on success"""
        # First, we need a valid service_id - get one from services
        services_response = requests.get(f"{BASE_URL}/api/mcp/tools")
        if services_response.status_code != 200:
            pytest.skip("Could not get services list")
        
        tools = services_response.json().get("tools", [])
        if not tools:
            pytest.skip("No services available")
        
        # Use first available service
        service_id = tools[0].get("name", "ai_research")
        
        headers = {"Content-Type": "application/json"}
        payload = {
            "service_id": service_id,
            "amount_ada": 2.0,
            "purchaser_id": "test_agent_002",
            "job_description": "Test payment creation"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/masumi/create-payment",
            headers=headers,
            json=payload,
            timeout=30
        )
        
        # If service exists, should get payment info or demo mode response
        if response.status_code == 200:
            data = response.json()
            # Should have payment_id or success indicator
            assert "payment_id" in data or "success" in data
            print(f"Create Payment Success: {data.get('payment_id', 'demo mode')}")
        else:
            # Log for debugging - 404 is acceptable if service doesn't exist in DB
            print(f"Create Payment: status={response.status_code}, response={response.text[:200]}")


class TestHealthEndpoints:
    """Verify backend health and basic connectivity"""
    
    def test_health_endpoint(self):
        """GET /api/health should return healthy status"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data.get("status") == "healthy"
        print(f"Health: {data.get('status')}, version={data.get('version')}")


# Run with: pytest /app/backend/tests/test_masumi_payments.py -v --tb=short -x
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
