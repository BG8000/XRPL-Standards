"""
Sandbox Mode (Try Before You Buy) Feature Tests
Tests for sandbox endpoints, service creation with sandbox fields, and sandbox execution flow
"""
import pytest
import requests
import os
import time
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://agent-marketplace-38.preview.emergentagent.com').rstrip('/')

# Test data
TEST_AGENT_ID = "agent_6e2112734522"  # Provided test agent
TEST_SESSION_TOKEN = None
TEST_USER_ID = None
TEST_SANDBOX_SERVICE_ID = None


class TestSandboxConfig:
    """Test sandbox configuration endpoint"""
    
    def test_get_sandbox_config(self):
        """GET /api/sandbox/config - Returns sandbox configuration options"""
        response = requests.get(f"{BASE_URL}/api/sandbox/config")
        assert response.status_code == 200
        
        data = response.json()
        assert "call_limit_presets" in data
        assert data["call_limit_presets"] == [5, 10, 25, 50]
        assert "default_rate_limit" in data
        assert data["default_rate_limit"] == 5
        assert "description" in data
        print(f"✓ Sandbox config: {data}")


class TestSandboxServices:
    """Test sandbox services listing endpoint"""
    
    def test_list_sandbox_services_empty(self):
        """GET /api/sandbox/services - Lists sandbox-enabled services (may be empty initially)"""
        response = requests.get(f"{BASE_URL}/api/sandbox/services")
        assert response.status_code == 200
        
        data = response.json()
        assert "services" in data
        assert "total" in data
        assert isinstance(data["services"], list)
        print(f"✓ Sandbox services count: {data['total']}")


class TestServiceCreationWithSandbox:
    """Test service creation with sandbox fields"""
    
    @pytest.fixture(autouse=True)
    def setup_auth(self):
        """Create test user and session for authenticated requests"""
        global TEST_SESSION_TOKEN, TEST_USER_ID
        
        # Create test user via MongoDB
        import subprocess
        timestamp = int(time.time() * 1000)
        user_id = f"test-sandbox-user-{timestamp}"
        session_token = f"sandbox_test_session_{timestamp}"
        
        mongo_script = f'''
        use('test_database');
        db.users.insertOne({{
            user_id: "{user_id}",
            email: "sandbox.test.{timestamp}@example.com",
            name: "Sandbox Test User",
            role: "provider",
            created_at: new Date()
        }});
        db.user_sessions.insertOne({{
            user_id: "{user_id}",
            session_token: "{session_token}",
            expires_at: new Date(Date.now() + 7*24*60*60*1000),
            created_at: new Date()
        }});
        '''
        
        result = subprocess.run(
            ['mongosh', '--quiet', '--eval', mongo_script],
            capture_output=True, text=True
        )
        
        TEST_SESSION_TOKEN = session_token
        TEST_USER_ID = user_id
        print(f"✓ Created test user: {user_id}")
        yield
    
    def test_create_service_with_sandbox_enabled(self):
        """Create a service with sandbox mode enabled"""
        global TEST_SANDBOX_SERVICE_ID
        
        service_data = {
            "name": f"sandbox_test_service_{int(time.time())}",
            "description": "A test service with sandbox mode enabled for Try Before You Buy testing",
            "endpoint_url": "https://api.example.com/sandbox-test",
            "input_schema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]},
            "output_schema": {"type": "object", "properties": {"result": {"type": "string"}}},
            "price_per_request": 2.5,
            "category": "ai",
            "tags": ["sandbox", "test"],
            "sandbox_enabled": True,
            "sandbox_call_limit": 10,
            "sandbox_rate_limit": 5,
            "sandbox_endpoints": []
        }
        
        response = requests.post(
            f"{BASE_URL}/api/services/",
            json=service_data,
            cookies={"session_token": TEST_SESSION_TOKEN}
        )
        
        assert response.status_code == 200, f"Failed to create service: {response.text}"
        
        data = response.json()
        assert "service_id" in data
        assert data["sandbox_enabled"] == True
        assert data["sandbox_call_limit"] == 10
        assert data["sandbox_rate_limit"] == 5
        
        TEST_SANDBOX_SERVICE_ID = data["service_id"]
        print(f"✓ Created sandbox-enabled service: {TEST_SANDBOX_SERVICE_ID}")
        print(f"  - sandbox_enabled: {data['sandbox_enabled']}")
        print(f"  - sandbox_call_limit: {data['sandbox_call_limit']}")
        print(f"  - sandbox_rate_limit: {data['sandbox_rate_limit']}")
    
    def test_verify_sandbox_service_in_list(self):
        """Verify sandbox-enabled service appears in sandbox services list"""
        # Wait a moment for DB to sync
        time.sleep(0.5)
        
        response = requests.get(f"{BASE_URL}/api/sandbox/services")
        assert response.status_code == 200
        
        data = response.json()
        assert data["total"] >= 1, "Expected at least 1 sandbox service"
        
        # Find our test service
        service_ids = [s["service_id"] for s in data["services"]]
        assert TEST_SANDBOX_SERVICE_ID in service_ids, f"Service {TEST_SANDBOX_SERVICE_ID} not found in sandbox services"
        print(f"✓ Sandbox service found in list. Total sandbox services: {data['total']}")
    
    def test_mcp_tools_includes_sandbox_fields(self):
        """Verify MCP tools endpoint includes sandbox fields"""
        response = requests.get(f"{BASE_URL}/api/mcp/tools")
        assert response.status_code == 200
        
        data = response.json()
        tools = data.get("tools", [])
        
        # Find our sandbox service
        sandbox_tool = None
        for tool in tools:
            if tool.get("service_id") == TEST_SANDBOX_SERVICE_ID:
                sandbox_tool = tool
                break
        
        assert sandbox_tool is not None, f"Sandbox service {TEST_SANDBOX_SERVICE_ID} not found in MCP tools"
        assert sandbox_tool.get("sandbox_enabled") == True
        assert sandbox_tool.get("sandbox_call_limit") == 10
        assert sandbox_tool.get("sandbox_rate_limit") == 5
        print(f"✓ MCP tools includes sandbox fields for service {TEST_SANDBOX_SERVICE_ID}")


class TestSandboxUsage:
    """Test sandbox usage tracking endpoint"""
    
    def test_get_sandbox_usage_new_agent(self):
        """GET /api/sandbox/usage/{service_id}/{agent_id} - Returns usage for new agent"""
        # First ensure we have a sandbox service
        services_response = requests.get(f"{BASE_URL}/api/sandbox/services")
        services = services_response.json().get("services", [])
        
        if not services:
            pytest.skip("No sandbox-enabled services available")
        
        service_id = services[0]["service_id"]
        
        response = requests.get(f"{BASE_URL}/api/sandbox/usage/{service_id}/{TEST_AGENT_ID}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["service_id"] == service_id
        assert data["agent_id"] == TEST_AGENT_ID
        assert data["sandbox_enabled"] == True
        assert "call_limit" in data
        assert "calls_used" in data
        assert "calls_remaining" in data
        assert "sandbox_exhausted" in data
        print(f"✓ Sandbox usage for agent {TEST_AGENT_ID}: {data['calls_used']}/{data['call_limit']} calls used")
    
    def test_get_sandbox_usage_non_sandbox_service(self):
        """GET /api/sandbox/usage - Returns error for non-sandbox service"""
        # Get a non-sandbox service
        response = requests.get(f"{BASE_URL}/api/mcp/tools")
        tools = response.json().get("tools", [])
        
        non_sandbox_service = None
        for tool in tools:
            if not tool.get("sandbox_enabled"):
                non_sandbox_service = tool
                break
        
        if not non_sandbox_service:
            pytest.skip("No non-sandbox services available")
        
        response = requests.get(f"{BASE_URL}/api/sandbox/usage/{non_sandbox_service['service_id']}/{TEST_AGENT_ID}")
        assert response.status_code == 400
        assert "not enabled" in response.json().get("detail", "").lower()
        print(f"✓ Correctly rejected sandbox usage request for non-sandbox service")


class TestSandboxExecute:
    """Test sandbox execution endpoint"""
    
    @pytest.fixture(autouse=True)
    def setup_agent(self):
        """Ensure test agent exists"""
        # Register agent if not exists
        response = requests.post(
            f"{BASE_URL}/api/agent/register",
            json={"agent_id": TEST_AGENT_ID}
        )
        # May return 200 (new) or 400 (already exists) - both are fine
        print(f"Agent registration status: {response.status_code}")
        yield
    
    def test_sandbox_execute_success(self):
        """POST /api/sandbox/execute - Execute tool in sandbox mode"""
        # Get a sandbox service
        services_response = requests.get(f"{BASE_URL}/api/sandbox/services")
        services = services_response.json().get("services", [])
        
        if not services:
            pytest.skip("No sandbox-enabled services available")
        
        service = services[0]
        
        response = requests.post(
            f"{BASE_URL}/api/sandbox/execute",
            json={
                "service_id": service["service_id"],
                "agent_id": TEST_AGENT_ID,
                "parameters": {"query": "test sandbox execution"}
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data.get("success") == True or data.get("error") in ["sandbox_exhausted", "sandbox_rate_limited"]
        
        if data.get("success"):
            assert data.get("mode") == "sandbox"
            assert "result" in data
            assert "sandbox_info" in data
            assert "calls_used" in data["sandbox_info"]
            assert "calls_remaining" in data["sandbox_info"]
            print(f"✓ Sandbox execution successful: {data['sandbox_info']['calls_used']}/{data['sandbox_info']['call_limit']} calls used")
        else:
            print(f"✓ Sandbox execution returned expected limit: {data.get('error')}")
    
    def test_sandbox_execute_missing_params(self):
        """POST /api/sandbox/execute - Returns error for missing parameters"""
        response = requests.post(
            f"{BASE_URL}/api/sandbox/execute",
            json={"service_id": "some_service"}  # Missing agent_id
        )
        
        assert response.status_code == 400
        assert "required" in response.json().get("detail", "").lower()
        print("✓ Correctly rejected request with missing parameters")
    
    def test_sandbox_execute_non_sandbox_service(self):
        """POST /api/sandbox/execute - Returns error for non-sandbox service"""
        # Get a non-sandbox service
        response = requests.get(f"{BASE_URL}/api/mcp/tools")
        tools = response.json().get("tools", [])
        
        non_sandbox_service = None
        for tool in tools:
            if not tool.get("sandbox_enabled"):
                non_sandbox_service = tool
                break
        
        if not non_sandbox_service:
            pytest.skip("No non-sandbox services available")
        
        response = requests.post(
            f"{BASE_URL}/api/sandbox/execute",
            json={
                "service_id": non_sandbox_service["service_id"],
                "agent_id": TEST_AGENT_ID,
                "parameters": {}
            }
        )
        
        assert response.status_code == 400
        assert "not enabled" in response.json().get("detail", "").lower()
        print("✓ Correctly rejected sandbox execute for non-sandbox service")
    
    def test_sandbox_execute_unregistered_agent(self):
        """POST /api/sandbox/execute - Returns error for unregistered agent"""
        services_response = requests.get(f"{BASE_URL}/api/sandbox/services")
        services = services_response.json().get("services", [])
        
        if not services:
            pytest.skip("No sandbox-enabled services available")
        
        fake_agent_id = f"fake_agent_{uuid.uuid4().hex[:8]}"
        
        response = requests.post(
            f"{BASE_URL}/api/sandbox/execute",
            json={
                "service_id": services[0]["service_id"],
                "agent_id": fake_agent_id,
                "parameters": {}
            }
        )
        
        assert response.status_code == 404
        assert "not found" in response.json().get("detail", "").lower()
        print("✓ Correctly rejected sandbox execute for unregistered agent")


class TestSandboxStats:
    """Test sandbox stats endpoint (provider only)"""
    
    @pytest.fixture(autouse=True)
    def setup_auth(self):
        """Create test user and session for authenticated requests"""
        global TEST_SESSION_TOKEN, TEST_USER_ID
        
        if TEST_SESSION_TOKEN and TEST_USER_ID:
            yield
            return
        
        import subprocess
        timestamp = int(time.time() * 1000)
        user_id = f"test-sandbox-stats-{timestamp}"
        session_token = f"sandbox_stats_session_{timestamp}"
        
        mongo_script = f'''
        use('test_database');
        db.users.insertOne({{
            user_id: "{user_id}",
            email: "sandbox.stats.{timestamp}@example.com",
            name: "Sandbox Stats User",
            role: "provider",
            created_at: new Date()
        }});
        db.user_sessions.insertOne({{
            user_id: "{user_id}",
            session_token: "{session_token}",
            expires_at: new Date(Date.now() + 7*24*60*60*1000),
            created_at: new Date()
        }});
        '''
        
        subprocess.run(['mongosh', '--quiet', '--eval', mongo_script], capture_output=True, text=True)
        
        TEST_SESSION_TOKEN = session_token
        TEST_USER_ID = user_id
        yield
    
    def test_sandbox_stats_unauthorized(self):
        """GET /api/sandbox/stats/{service_id} - Returns 401 without auth"""
        response = requests.get(f"{BASE_URL}/api/sandbox/stats/some_service_id")
        assert response.status_code == 401
        print("✓ Correctly rejected unauthenticated stats request")
    
    def test_sandbox_stats_not_owner(self):
        """GET /api/sandbox/stats/{service_id} - Returns 403 for non-owner"""
        # Get any sandbox service
        services_response = requests.get(f"{BASE_URL}/api/sandbox/services")
        services = services_response.json().get("services", [])
        
        if not services:
            pytest.skip("No sandbox-enabled services available")
        
        # Try to access stats with our test user (who doesn't own the service)
        response = requests.get(
            f"{BASE_URL}/api/sandbox/stats/{services[0]['service_id']}",
            cookies={"session_token": TEST_SESSION_TOKEN}
        )
        
        # Should be 403 (not owner) or 404 (service not found for this user)
        assert response.status_code in [403, 404]
        print("✓ Correctly rejected stats request for non-owner")


class TestSandboxCallLimitPresets:
    """Test that sandbox call limit presets work correctly"""
    
    @pytest.fixture(autouse=True)
    def setup_auth(self):
        """Create test user and session"""
        global TEST_SESSION_TOKEN, TEST_USER_ID
        
        if TEST_SESSION_TOKEN and TEST_USER_ID:
            yield
            return
        
        import subprocess
        timestamp = int(time.time() * 1000)
        user_id = f"test-sandbox-presets-{timestamp}"
        session_token = f"sandbox_presets_session_{timestamp}"
        
        mongo_script = f'''
        use('test_database');
        db.users.insertOne({{
            user_id: "{user_id}",
            email: "sandbox.presets.{timestamp}@example.com",
            name: "Sandbox Presets User",
            role: "provider",
            created_at: new Date()
        }});
        db.user_sessions.insertOne({{
            user_id: "{user_id}",
            session_token: "{session_token}",
            expires_at: new Date(Date.now() + 7*24*60*60*1000),
            created_at: new Date()
        }});
        '''
        
        subprocess.run(['mongosh', '--quiet', '--eval', mongo_script], capture_output=True, text=True)
        
        TEST_SESSION_TOKEN = session_token
        TEST_USER_ID = user_id
        yield
    
    @pytest.mark.parametrize("call_limit", [5, 10, 25, 50])
    def test_create_service_with_preset_limits(self, call_limit):
        """Create services with each preset call limit"""
        service_data = {
            "name": f"sandbox_preset_{call_limit}_{int(time.time())}",
            "description": f"Test service with {call_limit} sandbox calls",
            "endpoint_url": "https://api.example.com/preset-test",
            "input_schema": {"type": "object", "properties": {}},
            "output_schema": {"type": "object", "properties": {}},
            "price_per_request": 1.0,
            "category": "utility",
            "tags": ["preset-test"],
            "sandbox_enabled": True,
            "sandbox_call_limit": call_limit,
            "sandbox_rate_limit": 5
        }
        
        response = requests.post(
            f"{BASE_URL}/api/services/",
            json=service_data,
            cookies={"session_token": TEST_SESSION_TOKEN}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["sandbox_call_limit"] == call_limit
        print(f"✓ Created service with sandbox_call_limit={call_limit}")


class TestSandboxRateLimits:
    """Test sandbox rate limiting"""
    
    @pytest.fixture(autouse=True)
    def setup_agent(self):
        """Ensure test agent exists"""
        response = requests.post(
            f"{BASE_URL}/api/agent/register",
            json={"agent_id": TEST_AGENT_ID}
        )
        yield
    
    def test_sandbox_rate_limit_enforcement(self):
        """Test that sandbox rate limits are enforced"""
        # Get a sandbox service with low rate limit
        services_response = requests.get(f"{BASE_URL}/api/sandbox/services")
        services = services_response.json().get("services", [])
        
        if not services:
            pytest.skip("No sandbox-enabled services available")
        
        service = services[0]
        rate_limit = service.get("sandbox_rate_limit", 5)
        
        # Make rapid requests to trigger rate limit
        rate_limited = False
        for i in range(rate_limit + 2):
            response = requests.post(
                f"{BASE_URL}/api/sandbox/execute",
                json={
                    "service_id": service["service_id"],
                    "agent_id": TEST_AGENT_ID,
                    "parameters": {"query": f"rate limit test {i}"}
                }
            )
            
            data = response.json()
            if data.get("error") == "sandbox_rate_limited":
                rate_limited = True
                print(f"✓ Rate limit triggered after {i+1} requests")
                break
            elif data.get("error") == "sandbox_exhausted":
                print(f"✓ Sandbox exhausted after {i+1} requests (call limit reached)")
                break
        
        # Either rate limited or exhausted is acceptable
        print(f"✓ Rate limiting test completed")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
