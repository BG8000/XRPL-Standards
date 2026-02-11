"""
Test Suite for SPA Routing and Protocol Analytics
Tests:
1. SPA routing - Direct URL access returns 200 for all routes
2. Protocol Analytics endpoint - Returns correct metrics structure
"""

import pytest
import requests
import os
from datetime import datetime, timezone, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
TEST_SESSION_TOKEN = None
TEST_USER_ID = None
TEST_SERVICE_ID = None


class TestSPARouting:
    """Test SPA routing - Direct URL access should return 200"""
    
    def test_registry_route_returns_200(self):
        """Direct URL access to /registry returns 200"""
        response = requests.get(f"{BASE_URL}/registry", timeout=10)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("SUCCESS: /registry returns 200")
    
    def test_dashboard_route_returns_200(self):
        """Direct URL access to /dashboard returns 200"""
        response = requests.get(f"{BASE_URL}/dashboard", timeout=10)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("SUCCESS: /dashboard returns 200")
    
    def test_services_route_returns_200(self):
        """Direct URL access to /services returns 200"""
        response = requests.get(f"{BASE_URL}/services", timeout=10)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("SUCCESS: /services returns 200")
    
    def test_analytics_route_returns_200(self):
        """Direct URL access to /analytics returns 200"""
        response = requests.get(f"{BASE_URL}/analytics", timeout=10)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("SUCCESS: /analytics returns 200")
    
    def test_admin_route_returns_200(self):
        """Direct URL access to /admin returns 200"""
        response = requests.get(f"{BASE_URL}/admin", timeout=10)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("SUCCESS: /admin returns 200")


class TestProtocolAnalyticsEndpoint:
    """Test Protocol Analytics API endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup_auth(self):
        """Setup authentication for tests"""
        global TEST_SESSION_TOKEN, TEST_USER_ID, TEST_SERVICE_ID
        
        # Create test user and session via MongoDB
        import subprocess
        timestamp = int(datetime.now().timestamp() * 1000)
        
        result = subprocess.run([
            'mongosh', '--quiet', '--eval', f'''
            use('test_database');
            var userId = 'test-protocol-api-{timestamp}';
            var sessionToken = 'test_session_api_{timestamp}';
            db.users.insertOne({{
              user_id: userId,
              email: 'test.api.{timestamp}@example.com',
              name: 'Protocol API Test User',
              role: 'provider',
              created_at: new Date()
            }});
            db.user_sessions.insertOne({{
              user_id: userId,
              session_token: sessionToken,
              expires_at: new Date(Date.now() + 7*24*60*60*1000),
              created_at: new Date()
            }});
            print('SESSION=' + sessionToken);
            print('USERID=' + userId);
            '''
        ], capture_output=True, text=True)
        
        for line in result.stdout.split('\n'):
            if line.startswith('SESSION='):
                TEST_SESSION_TOKEN = line.split('=')[1]
            elif line.startswith('USERID='):
                TEST_USER_ID = line.split('=')[1]
        
        yield
        
        # Cleanup
        if TEST_USER_ID:
            subprocess.run([
                'mongosh', '--quiet', '--eval', f'''
                use('test_database');
                db.users.deleteOne({{user_id: '{TEST_USER_ID}'}});
                db.user_sessions.deleteMany({{user_id: '{TEST_USER_ID}'}});
                db.services.deleteMany({{provider_id: '{TEST_USER_ID}'}});
                '''
            ], capture_output=True, text=True)
    
    def test_protocol_analytics_requires_auth(self):
        """Protocol analytics endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/analytics/provider/protocols", timeout=10)
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        print("SUCCESS: Protocol analytics requires auth (401)")
    
    def test_protocol_analytics_returns_correct_structure(self):
        """Protocol analytics returns correct structure with auth"""
        headers = {"Authorization": f"Bearer {TEST_SESSION_TOKEN}"}
        response = requests.get(
            f"{BASE_URL}/api/analytics/provider/protocols",
            headers=headers,
            timeout=10
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        data = response.json()
        
        # Verify top-level structure
        assert "protocols" in data, "Missing 'protocols' key"
        assert "sandbox" in data, "Missing 'sandbox' key"
        
        # Verify protocols structure
        protocols = data["protocols"]
        assert "acp" in protocols, "Missing 'acp' in protocols"
        assert "a2a" in protocols, "Missing 'a2a' in protocols"
        assert "anp" in protocols, "Missing 'anp' in protocols"
        assert "agui" in protocols, "Missing 'agui' in protocols"
        
        print("SUCCESS: Protocol analytics returns correct structure")
    
    def test_acp_stats_structure(self):
        """ACP stats include enabled_services, total_messages, success_rate"""
        headers = {"Authorization": f"Bearer {TEST_SESSION_TOKEN}"}
        response = requests.get(
            f"{BASE_URL}/api/analytics/provider/protocols",
            headers=headers,
            timeout=10
        )
        
        assert response.status_code == 200
        data = response.json()
        acp = data["protocols"]["acp"]
        
        assert "enabled_services" in acp, "Missing 'enabled_services' in ACP stats"
        assert "total_messages" in acp, "Missing 'total_messages' in ACP stats"
        assert "success_rate" in acp, "Missing 'success_rate' in ACP stats"
        
        # Verify types
        assert isinstance(acp["enabled_services"], int), "enabled_services should be int"
        assert isinstance(acp["total_messages"], int), "total_messages should be int"
        assert isinstance(acp["success_rate"], (int, float)), "success_rate should be numeric"
        
        print(f"SUCCESS: ACP stats structure correct - enabled: {acp['enabled_services']}, messages: {acp['total_messages']}, rate: {acp['success_rate']}%")
    
    def test_a2a_stats_structure(self):
        """A2A stats include enabled_services, total_calls, unique_callers"""
        headers = {"Authorization": f"Bearer {TEST_SESSION_TOKEN}"}
        response = requests.get(
            f"{BASE_URL}/api/analytics/provider/protocols",
            headers=headers,
            timeout=10
        )
        
        assert response.status_code == 200
        data = response.json()
        a2a = data["protocols"]["a2a"]
        
        assert "enabled_services" in a2a, "Missing 'enabled_services' in A2A stats"
        assert "total_calls" in a2a, "Missing 'total_calls' in A2A stats"
        assert "unique_callers" in a2a, "Missing 'unique_callers' in A2A stats"
        
        print(f"SUCCESS: A2A stats structure correct - enabled: {a2a['enabled_services']}, calls: {a2a['total_calls']}, callers: {a2a['unique_callers']}")
    
    def test_anp_stats_structure(self):
        """ANP stats include enabled_services, total_discoveries, broadcasts"""
        headers = {"Authorization": f"Bearer {TEST_SESSION_TOKEN}"}
        response = requests.get(
            f"{BASE_URL}/api/analytics/provider/protocols",
            headers=headers,
            timeout=10
        )
        
        assert response.status_code == 200
        data = response.json()
        anp = data["protocols"]["anp"]
        
        assert "enabled_services" in anp, "Missing 'enabled_services' in ANP stats"
        assert "total_discoveries" in anp, "Missing 'total_discoveries' in ANP stats"
        assert "broadcasts" in anp, "Missing 'broadcasts' in ANP stats"
        
        print(f"SUCCESS: ANP stats structure correct - enabled: {anp['enabled_services']}, discoveries: {anp['total_discoveries']}, broadcasts: {anp['broadcasts']}")
    
    def test_agui_stats_structure(self):
        """AG-UI stats include enabled_services, interactions"""
        headers = {"Authorization": f"Bearer {TEST_SESSION_TOKEN}"}
        response = requests.get(
            f"{BASE_URL}/api/analytics/provider/protocols",
            headers=headers,
            timeout=10
        )
        
        assert response.status_code == 200
        data = response.json()
        agui = data["protocols"]["agui"]
        
        assert "enabled_services" in agui, "Missing 'enabled_services' in AG-UI stats"
        assert "interactions" in agui, "Missing 'interactions' in AG-UI stats"
        
        print(f"SUCCESS: AG-UI stats structure correct - enabled: {agui['enabled_services']}, interactions: {agui['interactions']}")
    
    def test_sandbox_stats_structure(self):
        """Sandbox stats include enabled_services, total_uses, conversion_potential"""
        headers = {"Authorization": f"Bearer {TEST_SESSION_TOKEN}"}
        response = requests.get(
            f"{BASE_URL}/api/analytics/provider/protocols",
            headers=headers,
            timeout=10
        )
        
        assert response.status_code == 200
        data = response.json()
        sandbox = data["sandbox"]
        
        assert "enabled_services" in sandbox, "Missing 'enabled_services' in Sandbox stats"
        assert "total_uses" in sandbox, "Missing 'total_uses' in Sandbox stats"
        assert "conversion_potential" in sandbox, "Missing 'conversion_potential' in Sandbox stats"
        
        print(f"SUCCESS: Sandbox stats structure correct - enabled: {sandbox['enabled_services']}, uses: {sandbox['total_uses']}, potential: {sandbox['conversion_potential']}")
    
    def test_protocol_analytics_with_service(self):
        """Protocol analytics reflects service with protocols enabled"""
        headers = {"Authorization": f"Bearer {TEST_SESSION_TOKEN}"}
        
        # Create a service with all protocols enabled
        service_data = {
            "name": "TEST_Protocol Analytics Service",
            "description": "Service for testing protocol analytics",
            "endpoint_url": "https://api.example.com/test",
            "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}},
            "output_schema": {"type": "object", "properties": {"result": {"type": "string"}}},
            "price_per_request": 1.0,
            "category": "testing",
            "tags": ["test"],
            "acp_enabled": True,
            "acp_capabilities": ["health", "validate"],
            "a2a_enabled": True,
            "a2a_callable_by": ["any"],
            "anp_enabled": True,
            "anp_broadcast_events": ["availability"],
            "agui_enabled": True,
            "sandbox_enabled": True,
            "sandbox_call_limit": 10
        }
        
        create_response = requests.post(
            f"{BASE_URL}/api/services/",
            headers=headers,
            json=service_data,
            timeout=10
        )
        
        assert create_response.status_code == 200, f"Failed to create service: {create_response.status_code}"
        global TEST_SERVICE_ID
        TEST_SERVICE_ID = create_response.json().get("service_id")
        
        # Now check protocol analytics
        response = requests.get(
            f"{BASE_URL}/api/analytics/provider/protocols",
            headers=headers,
            timeout=10
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify counts increased
        assert data["protocols"]["acp"]["enabled_services"] >= 1, "ACP enabled_services should be >= 1"
        assert data["protocols"]["a2a"]["enabled_services"] >= 1, "A2A enabled_services should be >= 1"
        assert data["protocols"]["anp"]["enabled_services"] >= 1, "ANP enabled_services should be >= 1"
        assert data["protocols"]["agui"]["enabled_services"] >= 1, "AG-UI enabled_services should be >= 1"
        assert data["sandbox"]["enabled_services"] >= 1, "Sandbox enabled_services should be >= 1"
        
        print("SUCCESS: Protocol analytics reflects service with protocols enabled")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
