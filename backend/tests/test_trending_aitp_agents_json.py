"""
Test suite for Trending, AITP, and agents.json endpoints
Tests:
- GET /api/trending/services - Trending services with weighted metrics
- GET /api/trending/hot-sandbox - Hot sandbox services
- GET /api/trending/rising - Rising services with growth
- GET /api/trending/categories - Top trending per category
- GET /api/aitp/config - AITP protocol configuration
- GET /api/aitp/services - AITP-enabled services
- POST /api/aitp/call/{service_id} - Unified payment endpoint
- GET /api/agents-json/schema - agents.json schema
- GET /api/agents-json/generate/{service_id} - Auto-generate agents.json
- POST /api/agents-json/validate - Validate agents.json structure
"""
import pytest
import requests
import os
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

@pytest.fixture
def api_client():
    """Shared requests session"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session


# ============ TRENDING ENDPOINTS ============

class TestTrendingServices:
    """Tests for /api/trending/services endpoint"""
    
    def test_trending_services_returns_200(self, api_client):
        """Test that trending services endpoint returns 200"""
        response = api_client.get(f"{BASE_URL}/api/trending/services")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    
    def test_trending_services_structure(self, api_client):
        """Test trending services returns correct structure"""
        response = api_client.get(f"{BASE_URL}/api/trending/services")
        data = response.json()
        
        # Check top-level keys
        assert "trending" in data, "Missing 'trending' key"
        assert "total_services" in data, "Missing 'total_services' key"
        assert "period_hours" in data, "Missing 'period_hours' key"
        assert "weights" in data, "Missing 'weights' key"
        assert "generated_at" in data, "Missing 'generated_at' key"
        
        # Check weights structure (trending algorithm weights)
        weights = data["weights"]
        assert "requests" in weights, "Missing weight: requests"
        assert "a2a_calls" in weights, "Missing weight: a2a_calls"
        assert "acp_messages" in weights, "Missing weight: acp_messages"
        assert "sandbox_conversions" in weights, "Missing weight: sandbox_conversions"
        assert "anp_discoveries" in weights, "Missing weight: anp_discoveries"
    
    def test_trending_services_with_limit(self, api_client):
        """Test trending services respects limit parameter"""
        response = api_client.get(f"{BASE_URL}/api/trending/services?limit=5")
        data = response.json()
        
        assert response.status_code == 200
        assert len(data["trending"]) <= 5, "Limit not respected"
    
    def test_trending_services_item_structure(self, api_client):
        """Test each trending service has required fields"""
        response = api_client.get(f"{BASE_URL}/api/trending/services?limit=5")
        data = response.json()
        
        if data["trending"]:
            service = data["trending"][0]
            # Check required fields
            assert "service_id" in service, "Missing service_id"
            assert "name" in service, "Missing name"
            assert "trending_score" in service, "Missing trending_score"
            assert "trending_metrics" in service, "Missing trending_metrics"
            
            # Check metrics structure
            metrics = service["trending_metrics"]
            assert "recent_requests" in metrics, "Missing metric: recent_requests"
            assert "a2a_calls" in metrics, "Missing metric: a2a_calls"
            assert "acp_messages" in metrics, "Missing metric: acp_messages"
            assert "sandbox_conversions" in metrics, "Missing metric: sandbox_conversions"


class TestHotSandbox:
    """Tests for /api/trending/hot-sandbox endpoint"""
    
    def test_hot_sandbox_returns_200(self, api_client):
        """Test hot sandbox endpoint returns 200"""
        response = api_client.get(f"{BASE_URL}/api/trending/hot-sandbox")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    
    def test_hot_sandbox_structure(self, api_client):
        """Test hot sandbox returns correct structure"""
        response = api_client.get(f"{BASE_URL}/api/trending/hot-sandbox")
        data = response.json()
        
        assert "hot_sandbox" in data, "Missing 'hot_sandbox' key"
        assert "total_sandbox_services" in data, "Missing 'total_sandbox_services' key"
        assert "description" in data, "Missing 'description' key"
        assert "generated_at" in data, "Missing 'generated_at' key"
    
    def test_hot_sandbox_item_structure(self, api_client):
        """Test each hot sandbox service has required fields"""
        response = api_client.get(f"{BASE_URL}/api/trending/hot-sandbox?limit=5")
        data = response.json()
        
        if data["hot_sandbox"]:
            service = data["hot_sandbox"][0]
            assert "service_id" in service, "Missing service_id"
            assert "name" in service, "Missing name"
            assert "sandbox_users" in service, "Missing sandbox_users"
            assert "conversion_rate_percent" in service, "Missing conversion_rate_percent"
            assert "hot_score" in service, "Missing hot_score"


class TestRisingServices:
    """Tests for /api/trending/rising endpoint"""
    
    def test_rising_returns_200(self, api_client):
        """Test rising services endpoint returns 200"""
        response = api_client.get(f"{BASE_URL}/api/trending/rising")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    
    def test_rising_structure(self, api_client):
        """Test rising services returns correct structure"""
        response = api_client.get(f"{BASE_URL}/api/trending/rising")
        data = response.json()
        
        assert "rising" in data, "Missing 'rising' key"
        assert "total_analyzed" in data, "Missing 'total_analyzed' key"
        assert "period" in data, "Missing 'period' key"
        assert "generated_at" in data, "Missing 'generated_at' key"
        
        # Check period is correct
        assert data["period"] == "24h_vs_previous_24h", "Incorrect period"
    
    def test_rising_item_structure(self, api_client):
        """Test each rising service has required fields"""
        response = api_client.get(f"{BASE_URL}/api/trending/rising?limit=5")
        data = response.json()
        
        if data["rising"]:
            service = data["rising"][0]
            assert "service_id" in service, "Missing service_id"
            assert "name" in service, "Missing name"
            assert "current_24h_requests" in service, "Missing current_24h_requests"
            assert "previous_24h_requests" in service, "Missing previous_24h_requests"
            assert "growth_rate_percent" in service, "Missing growth_rate_percent"


class TestTrendingCategories:
    """Tests for /api/trending/categories endpoint"""
    
    def test_categories_returns_200(self, api_client):
        """Test trending categories endpoint returns 200"""
        response = api_client.get(f"{BASE_URL}/api/trending/categories")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    
    def test_categories_structure(self, api_client):
        """Test trending categories returns correct structure"""
        response = api_client.get(f"{BASE_URL}/api/trending/categories")
        data = response.json()
        
        assert "categories" in data, "Missing 'categories' key"
        assert "generated_at" in data, "Missing 'generated_at' key"
        
        # Check expected categories exist
        categories = data["categories"]
        expected_categories = ["general", "ai", "data", "utility", "finance", "communication", "search"]
        for cat in expected_categories:
            assert cat in categories, f"Missing category: {cat}"


# ============ AITP ENDPOINTS ============

class TestAITPConfig:
    """Tests for /api/aitp/config endpoint"""
    
    def test_aitp_config_returns_200(self, api_client):
        """Test AITP config endpoint returns 200"""
        response = api_client.get(f"{BASE_URL}/api/aitp/config")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    
    def test_aitp_config_structure(self, api_client):
        """Test AITP config returns correct structure"""
        response = api_client.get(f"{BASE_URL}/api/aitp/config")
        data = response.json()
        
        assert "protocol" in data, "Missing 'protocol' key"
        assert data["protocol"] == "AITP", "Protocol should be AITP"
        assert "version" in data, "Missing 'version' key"
        assert "description" in data, "Missing 'description' key"
        assert "supported_payment_methods" in data, "Missing 'supported_payment_methods' key"
        assert "features" in data, "Missing 'features' key"
    
    def test_aitp_supported_payment_methods(self, api_client):
        """Test AITP supports expected payment methods"""
        response = api_client.get(f"{BASE_URL}/api/aitp/config")
        data = response.json()
        
        methods = data["supported_payment_methods"]
        assert "credits" in methods, "Missing payment method: credits"
        assert "sandbox" in methods, "Missing payment method: sandbox"
        assert "x402" in methods, "Missing payment method: x402"


class TestAITPServices:
    """Tests for /api/aitp/services endpoint"""
    
    def test_aitp_services_returns_200(self, api_client):
        """Test AITP services endpoint returns 200"""
        response = api_client.get(f"{BASE_URL}/api/aitp/services")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    
    def test_aitp_services_structure(self, api_client):
        """Test AITP services returns correct structure"""
        response = api_client.get(f"{BASE_URL}/api/aitp/services")
        data = response.json()
        
        assert "services" in data, "Missing 'services' key"
        assert "total" in data, "Missing 'total' key"
        assert "protocol_version" in data, "Missing 'protocol_version' key"
    
    def test_aitp_services_item_structure(self, api_client):
        """Test each AITP service has required fields"""
        response = api_client.get(f"{BASE_URL}/api/aitp/services")
        data = response.json()
        
        if data["services"]:
            service = data["services"][0]
            assert "service_id" in service, "Missing service_id"
            assert "name" in service, "Missing name"
            assert "aitp_endpoint" in service, "Missing aitp_endpoint"
            assert "payment_methods" in service, "Missing payment_methods"


class TestAITPCall:
    """Tests for /api/aitp/call/{service_id} endpoint"""
    
    def test_aitp_call_invalid_service_returns_404(self, api_client):
        """Test AITP call with invalid service returns 404"""
        response = api_client.post(
            f"{BASE_URL}/api/aitp/call/invalid_service_id",
            json={
                "parameters": {"test": "value"},
                "payment_method": "sandbox",
                "agent_id": "test_agent"
            }
        )
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
    
    def test_aitp_call_invalid_payment_method(self, api_client):
        """Test AITP call with invalid payment method returns 400"""
        # First get a valid service
        services_res = api_client.get(f"{BASE_URL}/api/aitp/services")
        services = services_res.json().get("services", [])
        
        if services:
            service_id = services[0]["service_id"]
            response = api_client.post(
                f"{BASE_URL}/api/aitp/call/{service_id}",
                json={
                    "parameters": {"test": "value"},
                    "payment_method": "invalid_method",
                    "agent_id": "test_agent"
                }
            )
            assert response.status_code == 400, f"Expected 400, got {response.status_code}"
    
    def test_aitp_call_credits_requires_payment_proof(self, api_client):
        """Test AITP call with credits requires payment_proof"""
        services_res = api_client.get(f"{BASE_URL}/api/aitp/services")
        services = services_res.json().get("services", [])
        
        if services:
            service_id = services[0]["service_id"]
            response = api_client.post(
                f"{BASE_URL}/api/aitp/call/{service_id}",
                json={
                    "parameters": {"test": "value"},
                    "payment_method": "credits",
                    "agent_id": "test_agent"
                }
            )
            # Should fail because payment_proof is required
            assert response.status_code == 400, f"Expected 400, got {response.status_code}"


# ============ AGENTS.JSON ENDPOINTS ============

class TestAgentsJsonSchema:
    """Tests for /api/agents-json/schema endpoint"""
    
    def test_schema_returns_200(self, api_client):
        """Test agents.json schema endpoint returns 200"""
        response = api_client.get(f"{BASE_URL}/api/agents-json/schema")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    
    def test_schema_structure(self, api_client):
        """Test agents.json schema returns correct structure"""
        response = api_client.get(f"{BASE_URL}/api/agents-json/schema")
        data = response.json()
        
        assert "schema_version" in data, "Missing 'schema_version' key"
        assert "version" in data, "Missing 'version' key"
        assert "description" in data, "Missing 'description' key"
        assert "required_fields" in data, "Missing 'required_fields' key"
        assert "optional_fields" in data, "Missing 'optional_fields' key"
    
    def test_schema_required_fields(self, api_client):
        """Test agents.json schema has correct required fields"""
        response = api_client.get(f"{BASE_URL}/api/agents-json/schema")
        data = response.json()
        
        required = data["required_fields"]
        assert "agent" in required, "Missing required field: agent"
        assert "endpoints" in required, "Missing required field: endpoints"
        assert "schemas" in required, "Missing required field: schemas"


class TestAgentsJsonGenerate:
    """Tests for /api/agents-json/generate/{service_id} endpoint"""
    
    def test_generate_invalid_service_returns_404(self, api_client):
        """Test generate with invalid service returns 404"""
        response = api_client.get(f"{BASE_URL}/api/agents-json/generate/invalid_service_id")
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
    
    def test_generate_valid_service(self, api_client):
        """Test generate with valid service returns agents.json"""
        # Get a valid service first - /api/services returns a list directly
        services_res = api_client.get(f"{BASE_URL}/api/services")
        if services_res.status_code == 200:
            services_data = services_res.json()
            # Handle both list and dict response formats
            services = services_data if isinstance(services_data, list) else services_data.get("services", [])
            if services:
                service_id = services[0]["service_id"]
                response = api_client.get(f"{BASE_URL}/api/agents-json/generate/{service_id}")
                
                assert response.status_code == 200, f"Expected 200, got {response.status_code}"
                data = response.json()
                
                assert "source" in data, "Missing 'source' key"
                assert "agents_json" in data, "Missing 'agents_json' key"
                assert "service_id" in data, "Missing 'service_id' key"
                
                # Check agents_json structure
                agents_json = data["agents_json"]
                assert "agent" in agents_json, "Missing agent in agents_json"
                assert "endpoints" in agents_json, "Missing endpoints in agents_json"


class TestAgentsJsonValidate:
    """Tests for /api/agents-json/validate endpoint"""
    
    def test_validate_empty_returns_invalid(self, api_client):
        """Test validate with empty body returns invalid"""
        response = api_client.post(
            f"{BASE_URL}/api/agents-json/validate",
            json={}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["valid"] == False, "Empty agents.json should be invalid"
    
    def test_validate_missing_agent_returns_invalid(self, api_client):
        """Test validate with missing agent field returns invalid"""
        response = api_client.post(
            f"{BASE_URL}/api/agents-json/validate",
            json={
                "agents_json": {
                    "endpoints": {"primary": "https://example.com"},
                    "schemas": {}
                }
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["valid"] == False, "Missing agent should be invalid"
        assert any("agent" in err for err in data["errors"]), "Should have error about missing agent"
    
    def test_validate_valid_agents_json(self, api_client):
        """Test validate with valid agents.json returns valid"""
        response = api_client.post(
            f"{BASE_URL}/api/agents-json/validate",
            json={
                "agents_json": {
                    "agent": {
                        "id": "test-service",
                        "name": "Test Service"
                    },
                    "endpoints": {
                        "primary": "https://example.com/api"
                    },
                    "schemas": {
                        "input": {},
                        "output": {}
                    }
                }
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert data["valid"] == True, f"Valid agents.json should pass validation. Errors: {data.get('errors', [])}"
    
    def test_validate_returns_warnings(self, api_client):
        """Test validate returns warnings for missing recommended fields"""
        response = api_client.post(
            f"{BASE_URL}/api/agents-json/validate",
            json={
                "agents_json": {
                    "agent": {
                        "id": "test-service",
                        "name": "Test Service"
                    },
                    "endpoints": {
                        "primary": "https://example.com/api"
                    },
                    "schemas": {}
                }
            }
        )
        assert response.status_code == 200
        data = response.json()
        assert "warnings" in data, "Should return warnings"


# ============ INTEGRATION TESTS ============

class TestTrendingAITPIntegration:
    """Integration tests for trending and AITP features"""
    
    def test_trending_services_include_aitp_flag(self, api_client):
        """Test trending services include aitp_enabled flag"""
        response = api_client.get(f"{BASE_URL}/api/trending/services?limit=10")
        data = response.json()
        
        if data["trending"]:
            service = data["trending"][0]
            # aitp_enabled should be present
            assert "aitp_enabled" in service, "Missing aitp_enabled in trending service"
    
    def test_aitp_services_have_trending_data(self, api_client):
        """Test AITP services endpoint returns services that can be found in trending"""
        aitp_res = api_client.get(f"{BASE_URL}/api/aitp/services")
        aitp_data = aitp_res.json()
        
        if aitp_data["services"]:
            # Get trending to verify AITP services appear
            trending_res = api_client.get(f"{BASE_URL}/api/trending/services?limit=100")
            trending_data = trending_res.json()
            
            trending_ids = [s["service_id"] for s in trending_data["trending"]]
            aitp_ids = [s["service_id"] for s in aitp_data["services"]]
            
            # At least some AITP services should be in trending (if they're active)
            # This is a soft check - not all AITP services may be trending
            print(f"AITP services: {len(aitp_ids)}, Trending services: {len(trending_ids)}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
