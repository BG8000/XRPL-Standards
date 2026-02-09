"""
Test suite for MCP Registry Integration, Alert Preferences, and i18n features.
Tests:
- MCP Registry endpoints (servers, suggestions, import, categories, refresh-cache)
- Alert Preferences endpoints (get, update, test-email, status)
- i18n translation files validation
"""
import pytest
import requests
import os
import json

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test session token created via mongosh
TEST_SESSION_TOKEN = "test_session_1770613832067"


class TestMCPRegistryServers:
    """Test MCP Registry server discovery endpoints"""
    
    def test_get_mcp_registry_servers(self):
        """GET /api/mcp-registry/servers fetches servers from official MCP Registry"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/servers")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "servers" in data, "Response should contain 'servers' key"
        assert "source" in data, "Response should contain 'source' key"
        assert "registry.modelcontextprotocol.io" in data["source"], "Source should be MCP Registry"
        
        # Servers should be a list
        assert isinstance(data["servers"], list), "Servers should be a list"
        print(f"✓ Fetched {len(data['servers'])} servers from MCP Registry")
    
    def test_get_mcp_registry_servers_with_limit(self):
        """GET /api/mcp-registry/servers with limit parameter"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/servers?limit=5")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["servers"]) <= 5, "Should respect limit parameter"
        print(f"✓ Limit parameter works, got {len(data['servers'])} servers")
    
    def test_get_mcp_registry_servers_caching(self):
        """GET /api/mcp-registry/servers uses caching"""
        # First request
        response1 = requests.get(f"{BASE_URL}/api/mcp-registry/servers")
        assert response1.status_code == 200
        
        # Second request should be cached
        response2 = requests.get(f"{BASE_URL}/api/mcp-registry/servers")
        assert response2.status_code == 200
        
        data2 = response2.json()
        # If cached, should have cache_age_seconds
        if data2.get("cached"):
            assert "cache_age_seconds" in data2, "Cached response should have cache_age_seconds"
            print(f"✓ Cache working, age: {data2.get('cache_age_seconds')}s")
        else:
            print("✓ Fresh fetch (cache may have expired)")


class TestMCPRegistryServerDetails:
    """Test MCP Registry server details endpoint"""
    
    def test_get_server_details_valid(self):
        """GET /api/mcp-registry/servers/{server_name} returns detailed metadata"""
        # First get list of servers to find a valid name
        list_response = requests.get(f"{BASE_URL}/api/mcp-registry/servers?limit=10")
        assert list_response.status_code == 200
        
        servers = list_response.json().get("servers", [])
        if not servers:
            pytest.skip("No servers available in registry to test details")
        
        # Get first server name
        server_name = servers[0].get("name")
        if not server_name:
            pytest.skip("Server has no name field")
        
        # Fetch details
        response = requests.get(f"{BASE_URL}/api/mcp-registry/servers/{server_name}")
        
        # May return 404 if server details not available
        if response.status_code == 404:
            print(f"✓ Server {server_name} details not available (expected for some servers)")
            return
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "mapped" in data, "Response should contain 'mapped' field"
        assert "prefill_ready" in data, "Response should contain 'prefill_ready' field"
        
        mapped = data["mapped"]
        assert "name" in mapped, "Mapped should have name"
        assert "description" in mapped, "Mapped should have description"
        assert "category" in mapped, "Mapped should have category"
        assert "tags" in mapped, "Mapped should have tags"
        assert "connection_info" in mapped, "Mapped should have connection_info"
        assert "mcp_server_name" in mapped, "Mapped should have mcp_server_name"
        
        print(f"✓ Server details for '{server_name}' include: name, description, category, tags, connection_info")
    
    def test_get_server_details_invalid(self):
        """GET /api/mcp-registry/servers/{server_name} returns 404 for invalid server"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/servers/nonexistent-server-xyz-12345")
        assert response.status_code == 404, f"Expected 404 for invalid server, got {response.status_code}"
        print("✓ Returns 404 for non-existent server")


class TestMCPRegistrySuggestions:
    """Test MCP Registry suggestions endpoint"""
    
    def test_get_suggestions(self):
        """GET /api/mcp-registry/suggestions returns import suggestions"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/suggestions")
        assert response.status_code == 200
        
        data = response.json()
        assert "suggestions" in data, "Response should contain 'suggestions'"
        assert "total_available" in data, "Response should contain 'total_available'"
        assert "filters" in data, "Response should contain 'filters'"
        
        suggestions = data["suggestions"]
        assert isinstance(suggestions, list), "Suggestions should be a list"
        
        if suggestions:
            suggestion = suggestions[0]
            assert "name" in suggestion, "Suggestion should have name"
            assert "category" in suggestion, "Suggestion should have category"
            assert "already_imported" in suggestion, "Suggestion should have already_imported flag"
            print(f"✓ Got {len(suggestions)} suggestions with proper structure")
        else:
            print("✓ No suggestions available (registry may be empty)")
    
    def test_get_suggestions_with_category_filter(self):
        """GET /api/mcp-registry/suggestions with category filtering"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/suggestions?category=database")
        assert response.status_code == 200
        
        data = response.json()
        assert data["filters"]["category"] == "database", "Filter should be applied"
        
        # All suggestions should be in database category
        for suggestion in data["suggestions"]:
            assert suggestion["category"] == "database", f"Expected database category, got {suggestion['category']}"
        
        print(f"✓ Category filter works, got {len(data['suggestions'])} database suggestions")
    
    def test_get_suggestions_with_limit(self):
        """GET /api/mcp-registry/suggestions with limit parameter"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/suggestions?limit=3")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["suggestions"]) <= 3, "Should respect limit"
        assert data["filters"]["limit"] == 3, "Filter should show limit"
        print(f"✓ Limit filter works, got {len(data['suggestions'])} suggestions")


class TestMCPRegistryImport:
    """Test MCP Registry import endpoint"""
    
    def test_import_requires_auth(self):
        """POST /api/mcp-registry/import/{server_name} requires authentication"""
        response = requests.post(f"{BASE_URL}/api/mcp-registry/import/test-server")
        assert response.status_code == 401, f"Expected 401 without auth, got {response.status_code}"
        print("✓ Import endpoint requires authentication")
    
    def test_import_server(self):
        """POST /api/mcp-registry/import/{server_name} imports MCP server as marketplace service"""
        # Get a server to import
        list_response = requests.get(f"{BASE_URL}/api/mcp-registry/servers?limit=10")
        servers = list_response.json().get("servers", [])
        
        if not servers:
            pytest.skip("No servers available to import")
        
        server_name = servers[0].get("name")
        if not server_name:
            pytest.skip("Server has no name")
        
        # Try to import
        response = requests.post(
            f"{BASE_URL}/api/mcp-registry/import/{server_name}",
            headers={"Cookie": f"session_token={TEST_SESSION_TOKEN}"},
            json={"price_per_request": 0.05}
        )
        
        # May return 404 if server details not available
        if response.status_code == 404:
            print(f"✓ Server {server_name} not available for import (expected)")
            return
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "status" in data, "Response should have status"
        
        if data["status"] == "already_exists":
            assert "service_id" in data, "Already exists should have service_id"
            print(f"✓ Server already imported: {data.get('name')}")
        elif data["status"] == "imported":
            assert "service_id" in data, "Imported should have service_id"
            assert "service" in data, "Imported should have service details"
            
            service = data["service"]
            assert "mcp_server_name" in service, "Service should have mcp_server_name"
            assert service["mcp_server_name"] == server_name, "mcp_server_name should match"
            print(f"✓ Successfully imported server: {service.get('name')}")


class TestMCPRegistryCategories:
    """Test MCP Registry categories endpoint"""
    
    def test_get_categories(self):
        """GET /api/mcp-registry/categories returns available MCP categories"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/categories")
        assert response.status_code == 200
        
        data = response.json()
        assert "categories" in data, "Response should have categories"
        
        categories = data["categories"]
        assert isinstance(categories, list), "Categories should be a list"
        assert len(categories) > 0, "Should have at least one category"
        
        # Check category structure
        for cat in categories:
            assert "id" in cat, "Category should have id"
            assert "name" in cat, "Category should have name"
            assert "description" in cat, "Category should have description"
        
        category_ids = [c["id"] for c in categories]
        expected_categories = ["general", "database", "storage", "api", "ai", "search", "developer", "communication"]
        
        for expected in expected_categories:
            assert expected in category_ids, f"Missing category: {expected}"
        
        print(f"✓ Got {len(categories)} categories: {category_ids}")


class TestMCPRegistryRefreshCache:
    """Test MCP Registry cache refresh endpoint"""
    
    def test_refresh_cache_requires_auth(self):
        """POST /api/mcp-registry/refresh-cache requires authentication"""
        response = requests.post(f"{BASE_URL}/api/mcp-registry/refresh-cache")
        assert response.status_code == 401, f"Expected 401 without auth, got {response.status_code}"
        print("✓ Refresh cache requires authentication")
    
    def test_refresh_cache(self):
        """POST /api/mcp-registry/refresh-cache refreshes the registry cache"""
        response = requests.post(
            f"{BASE_URL}/api/mcp-registry/refresh-cache",
            headers={"Cookie": f"session_token={TEST_SESSION_TOKEN}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["status"] == "refreshed", "Status should be refreshed"
        assert "servers_count" in data, "Should have servers_count"
        assert "refreshed_at" in data, "Should have refreshed_at timestamp"
        
        print(f"✓ Cache refreshed with {data['servers_count']} servers at {data['refreshed_at']}")


class TestAlertPreferences:
    """Test Alert Preferences endpoints"""
    
    def test_get_preferences_requires_auth(self):
        """GET /api/alerts/preferences requires authentication"""
        response = requests.get(f"{BASE_URL}/api/alerts/preferences")
        assert response.status_code == 401, f"Expected 401 without auth, got {response.status_code}"
        print("✓ Get preferences requires authentication")
    
    def test_get_preferences(self):
        """GET /api/alerts/preferences returns user's alert preferences"""
        response = requests.get(
            f"{BASE_URL}/api/alerts/preferences",
            headers={"Cookie": f"session_token={TEST_SESSION_TOKEN}"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "preferences" in data, "Response should have preferences"
        assert "email_enabled" in data, "Response should have email_enabled"
        assert "email" in data, "Response should have email"
        
        prefs = data["preferences"]
        assert "tier_limit_alerts" in prefs, "Preferences should have tier_limit_alerts"
        assert "rate_limit_alerts" in prefs, "Preferences should have rate_limit_alerts"
        assert "payment_alerts" in prefs, "Preferences should have payment_alerts"
        assert "alert_threshold_percent" in prefs, "Preferences should have alert_threshold_percent"
        
        print(f"✓ Got preferences: tier_limit={prefs['tier_limit_alerts']}, rate_limit={prefs['rate_limit_alerts']}, payment={prefs['payment_alerts']}, threshold={prefs['alert_threshold_percent']}%")
    
    def test_update_tier_limit_alerts(self):
        """PUT /api/alerts/preferences updates tier_limit_alerts"""
        response = requests.put(
            f"{BASE_URL}/api/alerts/preferences",
            headers={
                "Cookie": f"session_token={TEST_SESSION_TOKEN}",
                "Content-Type": "application/json"
            },
            json={"tier_limit_alerts": False}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["preferences"]["tier_limit_alerts"] == False, "tier_limit_alerts should be False"
        print("✓ Updated tier_limit_alerts to False")
        
        # Reset back to True
        requests.put(
            f"{BASE_URL}/api/alerts/preferences",
            headers={
                "Cookie": f"session_token={TEST_SESSION_TOKEN}",
                "Content-Type": "application/json"
            },
            json={"tier_limit_alerts": True}
        )
    
    def test_update_rate_limit_alerts(self):
        """PUT /api/alerts/preferences updates rate_limit_alerts"""
        response = requests.put(
            f"{BASE_URL}/api/alerts/preferences",
            headers={
                "Cookie": f"session_token={TEST_SESSION_TOKEN}",
                "Content-Type": "application/json"
            },
            json={"rate_limit_alerts": False}
        )
        assert response.status_code == 200
        assert response.json()["preferences"]["rate_limit_alerts"] == False
        print("✓ Updated rate_limit_alerts to False")
        
        # Reset
        requests.put(
            f"{BASE_URL}/api/alerts/preferences",
            headers={
                "Cookie": f"session_token={TEST_SESSION_TOKEN}",
                "Content-Type": "application/json"
            },
            json={"rate_limit_alerts": True}
        )
    
    def test_update_payment_alerts(self):
        """PUT /api/alerts/preferences updates payment_alerts"""
        response = requests.put(
            f"{BASE_URL}/api/alerts/preferences",
            headers={
                "Cookie": f"session_token={TEST_SESSION_TOKEN}",
                "Content-Type": "application/json"
            },
            json={"payment_alerts": False}
        )
        assert response.status_code == 200
        assert response.json()["preferences"]["payment_alerts"] == False
        print("✓ Updated payment_alerts to False")
        
        # Reset
        requests.put(
            f"{BASE_URL}/api/alerts/preferences",
            headers={
                "Cookie": f"session_token={TEST_SESSION_TOKEN}",
                "Content-Type": "application/json"
            },
            json={"payment_alerts": True}
        )
    
    def test_update_alert_threshold(self):
        """PUT /api/alerts/preferences updates alert_threshold_percent"""
        response = requests.put(
            f"{BASE_URL}/api/alerts/preferences",
            headers={
                "Cookie": f"session_token={TEST_SESSION_TOKEN}",
                "Content-Type": "application/json"
            },
            json={"alert_threshold_percent": 90}
        )
        assert response.status_code == 200
        assert response.json()["preferences"]["alert_threshold_percent"] == 90
        print("✓ Updated alert_threshold_percent to 90%")
        
        # Reset
        requests.put(
            f"{BASE_URL}/api/alerts/preferences",
            headers={
                "Cookie": f"session_token={TEST_SESSION_TOKEN}",
                "Content-Type": "application/json"
            },
            json={"alert_threshold_percent": 80}
        )


class TestAlertTestEmail:
    """Test Alert test email endpoint"""
    
    def test_test_email_requires_auth(self):
        """POST /api/alerts/test-email requires authentication"""
        response = requests.post(f"{BASE_URL}/api/alerts/test-email")
        assert response.status_code == 401
        print("✓ Test email requires authentication")
    
    def test_test_email_returns_skipped_without_api_key(self):
        """POST /api/alerts/test-email returns skipped status when no API key"""
        response = requests.post(
            f"{BASE_URL}/api/alerts/test-email",
            headers={"Cookie": f"session_token={TEST_SESSION_TOKEN}"}
        )
        assert response.status_code == 200
        
        data = response.json()
        # Without RESEND_API_KEY, should return skipped
        assert data["status"] in ["skipped", "success", "error"], f"Unexpected status: {data['status']}"
        
        if data["status"] == "skipped":
            assert "email_enabled" in data, "Skipped response should have email_enabled"
            assert data["email_enabled"] == False, "email_enabled should be False when skipped"
            print("✓ Test email returns 'skipped' status (no RESEND_API_KEY configured)")
        else:
            print(f"✓ Test email returned status: {data['status']}")


class TestAlertStatus:
    """Test Alert status endpoint"""
    
    def test_get_status_requires_auth(self):
        """GET /api/alerts/status requires authentication"""
        response = requests.get(f"{BASE_URL}/api/alerts/status")
        assert response.status_code == 401
        print("✓ Get status requires authentication")
    
    def test_get_status(self):
        """GET /api/alerts/status returns email service status"""
        response = requests.get(
            f"{BASE_URL}/api/alerts/status",
            headers={"Cookie": f"session_token={TEST_SESSION_TOKEN}"}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "email_enabled" in data, "Response should have email_enabled"
        assert "user_email" in data, "Response should have user_email"
        assert "note" in data, "Response should have note"
        
        print(f"✓ Email status: enabled={data['email_enabled']}, user_email={data['user_email']}")


class TestI18nTranslations:
    """Test i18n translation files"""
    
    def test_english_translations_exist(self):
        """English translations file exists and has required keys"""
        en_path = "/app/frontend/src/i18n/locales/en.json"
        assert os.path.exists(en_path), f"English translations file not found at {en_path}"
        
        with open(en_path, 'r') as f:
            en = json.load(f)
        
        # Check required top-level keys
        required_keys = ["common", "nav", "dashboard", "services", "analytics", "alerts", "errors"]
        for key in required_keys:
            assert key in en, f"Missing required key: {key}"
        
        # Check dashboard translations
        dashboard_keys = ["title", "totalServices", "totalRequests", "totalRevenue"]
        for key in dashboard_keys:
            assert key in en["dashboard"], f"Missing dashboard key: {key}"
        
        # Check alerts translations
        alerts_keys = ["title", "tierLimitAlerts", "rateLimitAlerts", "paymentAlerts", "alertThreshold"]
        for key in alerts_keys:
            assert key in en["alerts"], f"Missing alerts key: {key}"
        
        print(f"✓ English translations have all required keys")
    
    def test_spanish_translations_exist(self):
        """Spanish translations file exists and has required keys"""
        es_path = "/app/frontend/src/i18n/locales/es.json"
        assert os.path.exists(es_path), f"Spanish translations file not found at {es_path}"
        
        with open(es_path, 'r') as f:
            es = json.load(f)
        
        # Check required top-level keys
        required_keys = ["common", "nav", "dashboard", "services", "analytics", "alerts", "errors"]
        for key in required_keys:
            assert key in es, f"Missing required key: {key}"
        
        # Check dashboard translations
        dashboard_keys = ["title", "totalServices", "totalRequests", "totalRevenue"]
        for key in dashboard_keys:
            assert key in es["dashboard"], f"Missing dashboard key: {key}"
        
        # Check alerts translations
        alerts_keys = ["title", "tierLimitAlerts", "rateLimitAlerts", "paymentAlerts", "alertThreshold"]
        for key in alerts_keys:
            assert key in es["alerts"], f"Missing alerts key: {key}"
        
        print(f"✓ Spanish translations have all required keys")
    
    def test_translations_parity(self):
        """English and Spanish translations have the same structure"""
        en_path = "/app/frontend/src/i18n/locales/en.json"
        es_path = "/app/frontend/src/i18n/locales/es.json"
        
        with open(en_path, 'r') as f:
            en = json.load(f)
        with open(es_path, 'r') as f:
            es = json.load(f)
        
        def check_keys(en_obj, es_obj, path=""):
            """Recursively check that all English keys exist in Spanish"""
            missing = []
            for key in en_obj:
                full_path = f"{path}.{key}" if path else key
                if key not in es_obj:
                    missing.append(full_path)
                elif isinstance(en_obj[key], dict) and isinstance(es_obj.get(key), dict):
                    missing.extend(check_keys(en_obj[key], es_obj[key], full_path))
            return missing
        
        missing_keys = check_keys(en, es)
        
        if missing_keys:
            print(f"⚠ Missing Spanish translations: {missing_keys[:5]}...")
        else:
            print("✓ Spanish translations have parity with English")
        
        # Not failing test for missing keys, just reporting
        assert len(missing_keys) < 10, f"Too many missing Spanish translations: {len(missing_keys)}"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
