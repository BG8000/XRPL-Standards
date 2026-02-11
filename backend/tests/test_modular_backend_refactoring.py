"""
Test Suite for Backend Modular Refactoring and Programmatic Access APIs
Tests all routes after migration from monolith to modular architecture

Covers:
- Health check (version 2.0.0, modular architecture)
- Programmatic Search APIs (Phase 1)
- Metrics APIs (Phase 1)
- Registry APIs (Phase 1)
- Agent Keys APIs (Phase 3)
- Webhook Subscriptions APIs (Phase 2)
- Rate Limiting APIs (Phase 5)
- Existing endpoints (MCP, Trending, Sandbox, ANP)
"""
import pytest
import requests
import os
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')


class TestHealthCheck:
    """Test health check endpoint returns correct version and architecture"""
    
    def test_health_check_returns_200(self):
        """GET /api/health - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        print(f"✓ Health check returned 200")
    
    def test_health_check_version_2_0_0(self):
        """GET /api/health - Returns version 2.0.0"""
        response = requests.get(f"{BASE_URL}/api/health")
        data = response.json()
        assert data.get("version") == "2.0.0", f"Expected version 2.0.0, got {data.get('version')}"
        print(f"✓ Version is 2.0.0")
    
    def test_health_check_modular_architecture(self):
        """GET /api/health - Returns modular architecture"""
        response = requests.get(f"{BASE_URL}/api/health")
        data = response.json()
        assert data.get("architecture") == "modular", f"Expected modular architecture, got {data.get('architecture')}"
        print(f"✓ Architecture is modular")
    
    def test_health_check_features(self):
        """GET /api/health - Returns expected features"""
        response = requests.get(f"{BASE_URL}/api/health")
        data = response.json()
        features = data.get("features", [])
        assert "programmatic_access" in features, "Missing programmatic_access feature"
        assert "realtime_feeds" in features, "Missing realtime_feeds feature"
        assert "rate_limiting" in features, "Missing rate_limiting feature"
        print(f"✓ All expected features present: {features}")


class TestProgrammaticSearchAPIs:
    """Test Programmatic Search APIs (Phase 1)"""
    
    def test_search_services_returns_200(self):
        """GET /api/search - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/search")
        assert response.status_code == 200
        print(f"✓ Search endpoint returned 200")
    
    def test_search_services_structure(self):
        """GET /api/search - Returns correct structure"""
        response = requests.get(f"{BASE_URL}/api/search")
        data = response.json()
        assert "results" in data, "Missing 'results' field"
        assert "total" in data, "Missing 'total' field"
        assert "limit" in data, "Missing 'limit' field"
        assert "offset" in data, "Missing 'offset' field"
        assert "query" in data, "Missing 'query' field"
        print(f"✓ Search response has correct structure")
    
    def test_search_with_protocol_filter(self):
        """GET /api/search?protocol=mcp - Filters by protocol"""
        response = requests.get(f"{BASE_URL}/api/search?protocol=mcp")
        assert response.status_code == 200
        data = response.json()
        assert data["query"]["protocol"] == "mcp"
        print(f"✓ Protocol filter works, found {data['total']} MCP services")
    
    def test_search_with_sandbox_filter(self):
        """GET /api/search?sandbox=true - Filters by sandbox availability"""
        response = requests.get(f"{BASE_URL}/api/search?sandbox=true")
        assert response.status_code == 200
        data = response.json()
        assert data["query"]["sandbox"] == True
        print(f"✓ Sandbox filter works, found {data['total']} sandbox services")
    
    def test_search_with_category_filter(self):
        """GET /api/search?category=ai - Filters by category"""
        response = requests.get(f"{BASE_URL}/api/search?category=ai")
        assert response.status_code == 200
        data = response.json()
        assert data["query"]["category"] == "ai"
        print(f"✓ Category filter works, found {data['total']} AI services")
    
    def test_search_protocols_list(self):
        """GET /api/search/protocols - Lists all supported protocols"""
        response = requests.get(f"{BASE_URL}/api/search/protocols")
        assert response.status_code == 200
        data = response.json()
        assert "protocols" in data, "Missing 'protocols' field"
        protocols = data["protocols"]
        assert len(protocols) >= 7, f"Expected at least 7 protocols, got {len(protocols)}"
        
        # Check for expected protocols
        protocol_keys = [p["key"] for p in protocols]
        expected_protocols = ["mcp", "x402", "acp", "a2a", "anp", "aitp", "agents_json"]
        for expected in expected_protocols:
            assert expected in protocol_keys, f"Missing protocol: {expected}"
        
        print(f"✓ Found {len(protocols)} protocols: {protocol_keys}")
    
    def test_search_categories_list(self):
        """GET /api/search/categories - Lists all categories"""
        response = requests.get(f"{BASE_URL}/api/search/categories")
        assert response.status_code == 200
        data = response.json()
        assert "categories" in data, "Missing 'categories' field"
        print(f"✓ Found {len(data['categories'])} categories")


class TestRegistryAPIs:
    """Test Registry APIs (Phase 1)"""
    
    def test_registry_agents_json_returns_200(self):
        """GET /api/registry/agents.json - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/registry/agents.json")
        assert response.status_code == 200
        print(f"✓ Registry agents.json returned 200")
    
    def test_registry_agents_json_structure(self):
        """GET /api/registry/agents.json - Returns correct structure"""
        response = requests.get(f"{BASE_URL}/api/registry/agents.json")
        data = response.json()
        assert "registry" in data, "Missing 'registry' field"
        assert "agents" in data, "Missing 'agents' field"
        assert "total" in data, "Missing 'total' field"
        assert "query_filters" in data, "Missing 'query_filters' field"
        assert "pagination" in data, "Missing 'pagination' field"
        
        # Check registry metadata
        registry = data["registry"]
        assert "name" in registry, "Missing registry name"
        assert "version" in registry, "Missing registry version"
        assert "network_id" in registry, "Missing network_id"
        print(f"✓ Registry agents.json has correct structure with {data['total']} agents")
    
    def test_registry_agents_json_with_protocol_filter(self):
        """GET /api/registry/agents.json?protocol=mcp - Filters by protocol"""
        response = requests.get(f"{BASE_URL}/api/registry/agents.json?protocol=mcp")
        assert response.status_code == 200
        data = response.json()
        assert data["query_filters"]["protocol"] == "mcp"
        print(f"✓ Registry protocol filter works")
    
    def test_registry_stats_returns_200(self):
        """GET /api/registry/stats - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/registry/stats")
        assert response.status_code == 200
        print(f"✓ Registry stats returned 200")
    
    def test_registry_stats_structure(self):
        """GET /api/registry/stats - Returns correct structure"""
        response = requests.get(f"{BASE_URL}/api/registry/stats")
        data = response.json()
        assert "registry" in data, "Missing 'registry' field"
        assert "total_services" in data, "Missing 'total_services' field"
        assert "protocols" in data, "Missing 'protocols' field"
        assert "categories" in data, "Missing 'categories' field"
        assert "endpoints" in data, "Missing 'endpoints' field"
        print(f"✓ Registry stats has correct structure, {data['total_services']} total services")


class TestMetricsAPIs:
    """Test Metrics APIs (Phase 1)"""
    
    def test_platform_metrics_returns_200(self):
        """GET /api/metrics/platform - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/metrics/platform")
        assert response.status_code == 200
        print(f"✓ Platform metrics returned 200")
    
    def test_platform_metrics_structure(self):
        """GET /api/metrics/platform - Returns correct structure"""
        response = requests.get(f"{BASE_URL}/api/metrics/platform")
        data = response.json()
        assert "period" in data, "Missing 'period' field"
        assert "services" in data, "Missing 'services' field"
        assert "protocols" in data, "Missing 'protocols' field"
        assert "transactions" in data, "Missing 'transactions' field"
        assert "agents" in data, "Missing 'agents' field"
        
        # Check services structure
        services = data["services"]
        assert "total_active" in services, "Missing total_active in services"
        assert "sandbox_enabled" in services, "Missing sandbox_enabled in services"
        print(f"✓ Platform metrics has correct structure")
    
    def test_platform_metrics_with_period(self):
        """GET /api/metrics/platform?period=30d - Accepts period parameter"""
        response = requests.get(f"{BASE_URL}/api/metrics/platform?period=30d")
        assert response.status_code == 200
        data = response.json()
        assert data["period"] == "30d"
        print(f"✓ Platform metrics accepts period parameter")
    
    def test_protocol_metrics_returns_200(self):
        """GET /api/metrics/protocols/mcp - Returns 200 for valid protocol"""
        response = requests.get(f"{BASE_URL}/api/metrics/protocols/mcp")
        assert response.status_code == 200
        print(f"✓ Protocol metrics for MCP returned 200")
    
    def test_protocol_metrics_structure(self):
        """GET /api/metrics/protocols/mcp - Returns correct structure"""
        response = requests.get(f"{BASE_URL}/api/metrics/protocols/mcp")
        data = response.json()
        assert "protocol" in data, "Missing 'protocol' field"
        assert "period" in data, "Missing 'period' field"
        assert "metrics" in data, "Missing 'metrics' field"
        
        metrics = data["metrics"]
        assert "services" in metrics, "Missing 'services' in metrics"
        assert "usage" in metrics, "Missing 'usage' in metrics"
        print(f"✓ Protocol metrics has correct structure")
    
    def test_protocol_metrics_invalid_protocol(self):
        """GET /api/metrics/protocols/invalid - Returns 400 for invalid protocol"""
        response = requests.get(f"{BASE_URL}/api/metrics/protocols/invalid_protocol")
        assert response.status_code == 400
        print(f"✓ Invalid protocol returns 400")


class TestAgentKeysAPIs:
    """Test Agent API Keys APIs (Phase 3)"""
    
    def test_agent_keys_scopes_returns_200(self):
        """GET /api/agent-keys/scopes - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/agent-keys/scopes")
        assert response.status_code == 200
        print(f"✓ Agent keys scopes returned 200")
    
    def test_agent_keys_scopes_structure(self):
        """GET /api/agent-keys/scopes - Returns correct structure"""
        response = requests.get(f"{BASE_URL}/api/agent-keys/scopes")
        data = response.json()
        assert "scopes" in data, "Missing 'scopes' field"
        assert "default_scopes" in data, "Missing 'default_scopes' field"
        
        scopes = data["scopes"]
        assert len(scopes) >= 5, f"Expected at least 5 scopes, got {len(scopes)}"
        
        # Check for expected scopes
        scope_names = [s["name"] for s in scopes]
        expected_scopes = ["discovery", "registration", "metrics", "execute", "sandbox"]
        for expected in expected_scopes:
            assert expected in scope_names, f"Missing scope: {expected}"
        
        print(f"✓ Agent keys scopes has correct structure with {len(scopes)} scopes")


class TestWebhookSubscriptionsAPIs:
    """Test Webhook Subscriptions APIs (Phase 2)"""
    
    def test_webhook_events_returns_200(self):
        """GET /api/webhook-subscriptions/events - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/webhook-subscriptions/events")
        assert response.status_code == 200
        print(f"✓ Webhook events returned 200")
    
    def test_webhook_events_structure(self):
        """GET /api/webhook-subscriptions/events - Returns correct structure"""
        response = requests.get(f"{BASE_URL}/api/webhook-subscriptions/events")
        data = response.json()
        assert "events" in data, "Missing 'events' field"
        
        events = data["events"]
        assert len(events) >= 10, f"Expected at least 10 events, got {len(events)}"
        
        # Check for expected events
        event_names = [e["name"] for e in events]
        expected_events = ["service.registered", "service.updated", "payment.received", "sandbox.exhausted"]
        for expected in expected_events:
            assert expected in event_names, f"Missing event: {expected}"
        
        print(f"✓ Webhook events has correct structure with {len(events)} events")


class TestRateLimitingAPIs:
    """Test Rate Limiting APIs (Phase 5)"""
    
    def test_rate_limits_config_returns_200(self):
        """GET /api/rate-limits/config - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/rate-limits/config")
        assert response.status_code == 200
        print(f"✓ Rate limits config returned 200")
    
    def test_rate_limits_config_structure(self):
        """GET /api/rate-limits/config - Returns correct structure"""
        response = requests.get(f"{BASE_URL}/api/rate-limits/config")
        data = response.json()
        assert "limits_by_scope" in data, "Missing 'limits_by_scope' field"
        assert "abuse_protection" in data, "Missing 'abuse_protection' field"
        
        limits = data["limits_by_scope"]
        expected_scopes = ["sandbox", "discovery", "execute", "full"]
        for scope in expected_scopes:
            assert scope in limits, f"Missing scope in limits: {scope}"
            assert "requests_per_minute" in limits[scope], f"Missing requests_per_minute for {scope}"
            assert "requests_per_hour" in limits[scope], f"Missing requests_per_hour for {scope}"
            assert "requests_per_day" in limits[scope], f"Missing requests_per_day for {scope}"
        
        print(f"✓ Rate limits config has correct structure")


class TestMCPGatewayAPIs:
    """Test MCP Gateway APIs (existing functionality)"""
    
    def test_mcp_tools_returns_200(self):
        """GET /api/mcp/tools - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/mcp/tools")
        assert response.status_code == 200
        print(f"✓ MCP tools returned 200")
    
    def test_mcp_tools_structure(self):
        """GET /api/mcp/tools - Returns correct structure"""
        response = requests.get(f"{BASE_URL}/api/mcp/tools")
        data = response.json()
        assert "tools" in data, "Missing 'tools' field"
        assert "protocol" in data, "Missing 'protocol' field"
        assert "version" in data, "Missing 'version' field"
        assert data["protocol"] == "MCP", f"Expected protocol MCP, got {data['protocol']}"
        print(f"✓ MCP tools has correct structure with {len(data['tools'])} tools")
    
    def test_mcp_tools_include_agent_registration_fields(self):
        """GET /api/mcp/tools - Tools include agent registration fields"""
        response = requests.get(f"{BASE_URL}/api/mcp/tools")
        data = response.json()
        tools = data.get("tools", [])
        
        if tools:
            tool = tools[0]
            # Check for agent registration fields
            assert "registered_by_agent" in tool, "Missing registered_by_agent field"
            assert "sandbox_only" in tool, "Missing sandbox_only field"
            assert "protocols" in tool, "Missing protocols field"
        
        print(f"✓ MCP tools include agent registration fields")


class TestTrendingAPIs:
    """Test Trending APIs (existing functionality)"""
    
    def test_trending_services_returns_200(self):
        """GET /api/trending - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/trending")
        assert response.status_code == 200
        print(f"✓ Trending services returned 200")
    
    def test_trending_services_structure(self):
        """GET /api/trending - Returns correct structure"""
        response = requests.get(f"{BASE_URL}/api/trending")
        data = response.json()
        assert "trending" in data, "Missing 'trending' field"
        assert "total" in data, "Missing 'total' field"
        assert "algorithm" in data, "Missing 'algorithm' field"
        assert "weights" in data, "Missing 'weights' field"
        print(f"✓ Trending has correct structure with {data['total']} services")
    
    def test_trending_hot_sandbox_returns_200(self):
        """GET /api/trending/hot-sandbox - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/trending/hot-sandbox")
        assert response.status_code == 200
        print(f"✓ Hot sandbox returned 200")
    
    def test_trending_rising_returns_200(self):
        """GET /api/trending/rising - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/trending/rising")
        assert response.status_code == 200
        print(f"✓ Rising services returned 200")
    
    def test_trending_categories_returns_200(self):
        """GET /api/trending/categories - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/trending/categories")
        assert response.status_code == 200
        print(f"✓ Trending categories returned 200")


class TestSandboxAPIs:
    """Test Sandbox APIs (existing functionality)"""
    
    def test_sandbox_services_returns_200(self):
        """GET /api/sandbox/services - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/sandbox/services")
        assert response.status_code == 200
        print(f"✓ Sandbox services returned 200")
    
    def test_sandbox_services_structure(self):
        """GET /api/sandbox/services - Returns correct structure"""
        response = requests.get(f"{BASE_URL}/api/sandbox/services")
        data = response.json()
        assert "services" in data, "Missing 'services' field"
        assert "total" in data, "Missing 'total' field"
        print(f"✓ Sandbox services has correct structure with {data['total']} services")


class TestANPProtocolAPIs:
    """Test ANP Protocol APIs (existing functionality)"""
    
    def test_anp_services_returns_200(self):
        """GET /api/anp/services - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/anp/services")
        assert response.status_code == 200
        print(f"✓ ANP services returned 200")
    
    def test_anp_services_structure(self):
        """GET /api/anp/services - Returns correct structure"""
        response = requests.get(f"{BASE_URL}/api/anp/services")
        data = response.json()
        assert "network_id" in data, "Missing 'network_id' field"
        assert "services" in data, "Missing 'services' field"
        assert "total" in data, "Missing 'total' field"
        assert "protocol_version" in data, "Missing 'protocol_version' field"
        print(f"✓ ANP services has correct structure with {data['total']} services")
    
    def test_anp_config_returns_200(self):
        """GET /api/anp/config - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/anp/config")
        assert response.status_code == 200
        print(f"✓ ANP config returned 200")
    
    def test_anp_discover_returns_200(self):
        """GET /api/anp/discover - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/anp/discover")
        assert response.status_code == 200
        print(f"✓ ANP discover returned 200")
    
    def test_anp_stats_returns_200(self):
        """GET /api/anp/stats - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/anp/stats")
        assert response.status_code == 200
        print(f"✓ ANP stats returned 200")


class TestOpenAPIEndpoint:
    """Test OpenAPI specification endpoint"""
    
    def test_openapi_json_returns_200(self):
        """GET /api/openapi.json - Returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/openapi.json")
        assert response.status_code == 200
        print(f"✓ OpenAPI JSON returned 200")
    
    def test_openapi_json_structure(self):
        """GET /api/openapi.json - Returns valid OpenAPI spec"""
        response = requests.get(f"{BASE_URL}/api/openapi.json")
        data = response.json()
        assert "openapi" in data or "info" in data, "Missing OpenAPI fields"
        assert "paths" in data, "Missing 'paths' field"
        print(f"✓ OpenAPI JSON has valid structure")


class TestRootEndpoint:
    """Test root endpoint - Note: / returns frontend HTML, API info is in /api/health"""
    
    def test_root_returns_200(self):
        """GET / - Returns 200 status (frontend HTML)"""
        response = requests.get(f"{BASE_URL}/")
        assert response.status_code == 200
        print(f"✓ Root endpoint returned 200 (frontend HTML)")
    
    def test_api_health_has_programmatic_access_info(self):
        """GET /api/health - Returns programmatic access info"""
        response = requests.get(f"{BASE_URL}/api/health")
        data = response.json()
        assert "version" in data, "Missing 'version' field"
        assert "features" in data, "Missing 'features' field"
        assert data["version"] == "2.0.0", f"Expected version 2.0.0, got {data['version']}"
        assert "programmatic_access" in data.get("features", []), "Missing programmatic_access feature"
        print(f"✓ API health endpoint has correct structure")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
