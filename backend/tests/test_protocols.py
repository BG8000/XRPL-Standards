"""
Protocol Integration Tests - ACP, A2A, ANP, AG-UI
Tests for unified protocol integration endpoints
"""
import pytest
import requests
import os
import uuid
from datetime import datetime, timezone, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test agent ID from credentials
TEST_AGENT_ID = "agent_6e2112734522"


class TestACPProtocol:
    """ACP - Agent Communication Protocol Tests"""
    
    def test_acp_config(self):
        """GET /api/acp/config - Returns ACP configuration"""
        response = requests.get(f"{BASE_URL}/api/acp/config")
        assert response.status_code == 200
        
        data = response.json()
        assert data["protocol"] == "ACP"
        assert "capabilities" in data
        assert "health" in data["capabilities"]
        assert "validate" in data["capabilities"]
        assert "describe" in data["capabilities"]
        assert "negotiate" in data["capabilities"]
        assert "ping" in data["capabilities"]
        assert "default_timeout" in data
        assert data["default_timeout"] == 10
        print(f"✓ ACP config: {data['capabilities']}")
    
    def test_acp_services_list(self):
        """GET /api/acp/services - Lists ACP-enabled services"""
        response = requests.get(f"{BASE_URL}/api/acp/services")
        assert response.status_code == 200
        
        data = response.json()
        assert "services" in data
        assert "total" in data
        assert isinstance(data["services"], list)
        print(f"✓ ACP services: {data['total']} services found")
    
    def test_acp_message_ping(self, acp_service_id):
        """POST /api/acp/message/{service_id} - Send ping message"""
        if not acp_service_id:
            pytest.skip("No ACP-enabled service available")
        
        response = requests.post(
            f"{BASE_URL}/api/acp/message/{acp_service_id}",
            json={
                "type": "ping",
                "agent_id": TEST_AGENT_ID,
                "sandbox_mode": True
            }
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] == True
        assert data["message_type"] == "ping"
        assert "response" in data
        assert data["response"]["pong"] == True
        print(f"✓ ACP ping response: {data['response']}")
    
    def test_acp_message_health(self, acp_service_id):
        """POST /api/acp/message/{service_id} - Send health check"""
        if not acp_service_id:
            pytest.skip("No ACP-enabled service available")
        
        response = requests.post(
            f"{BASE_URL}/api/acp/message/{acp_service_id}",
            json={
                "type": "health",
                "agent_id": TEST_AGENT_ID,
                "sandbox_mode": True
            }
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] == True
        assert data["message_type"] == "health"
        assert "response" in data
        assert data["response"]["status"] == "healthy"
        print(f"✓ ACP health response: {data['response']}")
    
    def test_acp_message_describe(self, acp_service_id):
        """POST /api/acp/message/{service_id} - Send describe request"""
        if not acp_service_id:
            pytest.skip("No ACP-enabled service available")
        
        response = requests.post(
            f"{BASE_URL}/api/acp/message/{acp_service_id}",
            json={
                "type": "describe",
                "agent_id": TEST_AGENT_ID,
                "sandbox_mode": True
            }
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] == True
        assert data["message_type"] == "describe"
        assert "response" in data
        assert "name" in data["response"]
        assert "description" in data["response"]
        print(f"✓ ACP describe response: {data['response']['name']}")
    
    def test_acp_message_validate(self, acp_service_id):
        """POST /api/acp/message/{service_id} - Send validate request"""
        if not acp_service_id:
            pytest.skip("No ACP-enabled service available")
        
        response = requests.post(
            f"{BASE_URL}/api/acp/message/{acp_service_id}",
            json={
                "type": "validate",
                "agent_id": TEST_AGENT_ID,
                "sandbox_mode": True
            }
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] == True
        assert data["message_type"] == "validate"
        assert data["response"]["valid"] == True
        print(f"✓ ACP validate response: {data['response']}")
    
    def test_acp_message_invalid_type(self, acp_service_id):
        """POST /api/acp/message/{service_id} - Invalid message type returns 400"""
        if not acp_service_id:
            pytest.skip("No ACP-enabled service available")
        
        response = requests.post(
            f"{BASE_URL}/api/acp/message/{acp_service_id}",
            json={
                "type": "invalid_type",
                "agent_id": TEST_AGENT_ID
            }
        )
        assert response.status_code == 400
        print("✓ ACP invalid message type returns 400")
    
    def test_acp_message_missing_agent_id(self, acp_service_id):
        """POST /api/acp/message/{service_id} - Missing agent_id returns 400"""
        if not acp_service_id:
            pytest.skip("No ACP-enabled service available")
        
        response = requests.post(
            f"{BASE_URL}/api/acp/message/{acp_service_id}",
            json={"type": "ping"}
        )
        assert response.status_code == 400
        print("✓ ACP missing agent_id returns 400")
    
    def test_acp_health_endpoint(self, acp_service_id):
        """GET /api/acp/health/{service_id} - Quick health check"""
        if not acp_service_id:
            pytest.skip("No ACP-enabled service available")
        
        response = requests.get(f"{BASE_URL}/api/acp/health/{acp_service_id}")
        assert response.status_code == 200
        
        data = response.json()
        assert data["service_id"] == acp_service_id
        assert "name" in data
        assert "acp_health_status" in data
        assert "acp_message_count" in data
        print(f"✓ ACP health endpoint: status={data['acp_health_status']}")
    
    def test_acp_stats_requires_auth(self, acp_service_id):
        """GET /api/acp/stats/{service_id} - Requires authentication"""
        if not acp_service_id:
            pytest.skip("No ACP-enabled service available")
        
        response = requests.get(f"{BASE_URL}/api/acp/stats/{acp_service_id}")
        assert response.status_code == 401
        print("✓ ACP stats requires authentication")


class TestA2AProtocol:
    """A2A - Agent-to-Agent Protocol Tests"""
    
    def test_a2a_config(self):
        """GET /api/a2a/config - Returns A2A configuration"""
        response = requests.get(f"{BASE_URL}/api/a2a/config")
        assert response.status_code == 200
        
        data = response.json()
        assert data["protocol"] == "A2A"
        assert "max_chain_depth" in data
        assert data["max_chain_depth"] == 5
        assert "callable_by_options" in data
        assert "any" in data["callable_by_options"]
        assert "verified" in data["callable_by_options"]
        assert "allowlist" in data["callable_by_options"]
        print(f"✓ A2A config: max_chain_depth={data['max_chain_depth']}")
    
    def test_a2a_services_list(self):
        """GET /api/a2a/services - Lists A2A-enabled services"""
        response = requests.get(f"{BASE_URL}/api/a2a/services")
        assert response.status_code == 200
        
        data = response.json()
        assert "services" in data
        assert "total" in data
        assert isinstance(data["services"], list)
        print(f"✓ A2A services: {data['total']} services found")
    
    def test_a2a_call_sandbox(self, a2a_service_id):
        """POST /api/a2a/call/{target_service_id} - Execute A2A call in sandbox"""
        if not a2a_service_id:
            pytest.skip("No A2A-enabled service available")
        
        response = requests.post(
            f"{BASE_URL}/api/a2a/call/{a2a_service_id}",
            json={
                "caller_agent_id": TEST_AGENT_ID,
                "parameters": {"test": "data"},
                "sandbox_mode": True
            }
        )
        
        # May return 200 or 400 if sandbox not enabled
        if response.status_code == 200:
            data = response.json()
            assert data["success"] == True
            assert data["sandbox_mode"] == True
            assert "response" in data
            print(f"✓ A2A sandbox call successful: {data['response']}")
        elif response.status_code == 400:
            data = response.json()
            print(f"✓ A2A sandbox not enabled for service: {data.get('detail')}")
        else:
            assert False, f"Unexpected status code: {response.status_code}"
    
    def test_a2a_call_missing_caller(self, a2a_service_id):
        """POST /api/a2a/call/{target_service_id} - Missing caller_agent_id returns 400"""
        if not a2a_service_id:
            pytest.skip("No A2A-enabled service available")
        
        response = requests.post(
            f"{BASE_URL}/api/a2a/call/{a2a_service_id}",
            json={"parameters": {"test": "data"}}
        )
        assert response.status_code == 400
        print("✓ A2A missing caller_agent_id returns 400")
    
    def test_a2a_call_chain_depth_limit(self, a2a_service_id):
        """POST /api/a2a/call/{target_service_id} - Chain depth limit enforced"""
        if not a2a_service_id:
            pytest.skip("No A2A-enabled service available")
        
        response = requests.post(
            f"{BASE_URL}/api/a2a/call/{a2a_service_id}",
            json={
                "caller_agent_id": TEST_AGENT_ID,
                "parameters": {},
                "chain_depth": 5  # At max limit
            }
        )
        assert response.status_code == 400
        data = response.json()
        assert "chain depth" in data["detail"].lower()
        print("✓ A2A chain depth limit enforced")
    
    def test_a2a_workflows_list(self):
        """GET /api/a2a/workflows - List services with workflow metadata"""
        response = requests.get(f"{BASE_URL}/api/a2a/workflows")
        assert response.status_code == 200
        
        data = response.json()
        assert "workflows" in data
        assert "total" in data
        print(f"✓ A2A workflows: {data['total']} workflows found")
    
    def test_a2a_stats_requires_auth(self, a2a_service_id):
        """GET /api/a2a/stats/{service_id} - Requires authentication"""
        if not a2a_service_id:
            pytest.skip("No A2A-enabled service available")
        
        response = requests.get(f"{BASE_URL}/api/a2a/stats/{a2a_service_id}")
        assert response.status_code == 401
        print("✓ A2A stats requires authentication")
    
    def test_a2a_graph(self):
        """GET /api/a2a/graph - Get A2A service dependency graph"""
        response = requests.get(f"{BASE_URL}/api/a2a/graph")
        assert response.status_code == 200
        
        data = response.json()
        assert "nodes" in data
        assert "edges" in data
        assert "total_services" in data
        assert "total_connections" in data
        print(f"✓ A2A graph: {data['total_services']} nodes, {data['total_connections']} edges")


class TestANPProtocol:
    """ANP - Agent Network Protocol Tests (Federation-Ready)"""
    
    def test_anp_config(self):
        """GET /api/anp/config - Returns ANP configuration"""
        response = requests.get(f"{BASE_URL}/api/anp/config")
        assert response.status_code == 200
        
        data = response.json()
        assert data["protocol"] == "ANP"
        assert data["federation_ready"] == True
        assert "event_types" in data
        assert "availability" in data["event_types"]
        assert "update" in data["event_types"]
        assert "deprecation" in data["event_types"]
        assert "discovery" in data["event_types"]
        print(f"✓ ANP config: federation_ready={data['federation_ready']}")
    
    def test_anp_services_list(self):
        """GET /api/anp/services - Lists ANP-enabled services"""
        response = requests.get(f"{BASE_URL}/api/anp/services")
        assert response.status_code == 200
        
        data = response.json()
        assert "services" in data
        assert "total" in data
        print(f"✓ ANP services: {data['total']} services found")
    
    def test_anp_discover(self):
        """GET /api/anp/discover - Agent network discovery endpoint"""
        response = requests.get(f"{BASE_URL}/api/anp/discover")
        assert response.status_code == 200
        
        data = response.json()
        assert "network_id" in data
        assert data["network_id"] == "nexus-marketplace-primary"
        assert "services" in data
        assert "total" in data
        assert data["federation_compatible"] == True
        
        # Check that services include protocols object
        if data["services"]:
            service = data["services"][0]
            assert "protocols" in service
            assert "mcp" in service["protocols"]
            assert "acp" in service["protocols"]
            assert "a2a" in service["protocols"]
            assert "anp" in service["protocols"]
            assert "agui" in service["protocols"]
        print(f"✓ ANP discover: {data['total']} services, federation_compatible=True")
    
    def test_anp_discover_with_agent_id(self):
        """GET /api/anp/discover?agent_id=xxx - Discovery with agent tracking"""
        response = requests.get(f"{BASE_URL}/api/anp/discover?agent_id={TEST_AGENT_ID}")
        assert response.status_code == 200
        
        data = response.json()
        assert "services" in data
        print(f"✓ ANP discover with agent_id: {data['total']} services")
    
    def test_anp_feed(self):
        """GET /api/anp/feed - Network event feed"""
        response = requests.get(f"{BASE_URL}/api/anp/feed")
        assert response.status_code == 200
        
        data = response.json()
        assert "events" in data
        assert "total" in data
        assert "network_id" in data
        print(f"✓ ANP feed: {data['total']} events")
    
    def test_anp_feed_with_filter(self):
        """GET /api/anp/feed?event_type=availability - Filtered feed"""
        response = requests.get(f"{BASE_URL}/api/anp/feed?event_type=availability")
        assert response.status_code == 200
        
        data = response.json()
        assert "events" in data
        print(f"✓ ANP feed filtered: {data['total']} availability events")
    
    def test_anp_broadcast_requires_auth(self):
        """POST /api/anp/broadcast - Requires authentication"""
        response = requests.post(
            f"{BASE_URL}/api/anp/broadcast",
            json={
                "service_id": "test_service",
                "event_type": "availability",
                "data": {}
            }
        )
        assert response.status_code == 401
        print("✓ ANP broadcast requires authentication")


class TestAGUIProtocol:
    """AG-UI - Agent-User Interaction Protocol Tests"""
    
    def test_agui_config(self):
        """GET /api/agui/config - Returns AG-UI configuration"""
        response = requests.get(f"{BASE_URL}/api/agui/config")
        assert response.status_code == 200
        
        data = response.json()
        assert data["protocol"] == "AG-UI"
        assert "interaction_types" in data
        assert "approval" in data["interaction_types"]
        assert "monitoring" in data["interaction_types"]
        assert "notification" in data["interaction_types"]
        assert "preview" in data["interaction_types"]
        print(f"✓ AG-UI config: {data['interaction_types']}")
    
    def test_agui_services_list(self):
        """GET /api/agui/services - Lists AG-UI enabled services"""
        response = requests.get(f"{BASE_URL}/api/agui/services")
        assert response.status_code == 200
        
        data = response.json()
        assert "services" in data
        assert "total" in data
        
        # Check service structure if any exist
        if data["services"]:
            service = data["services"][0]
            assert "service_id" in service
            assert "name" in service
            assert "agui_requires_approval" in service
        print(f"✓ AG-UI services: {data['total']} services found")


class TestMCPToolsProtocols:
    """Test that MCP tools endpoint includes protocol information"""
    
    def test_mcp_tools_includes_protocols(self):
        """GET /api/mcp/tools - Includes protocols object for each tool"""
        response = requests.get(f"{BASE_URL}/api/mcp/tools")
        assert response.status_code == 200
        
        data = response.json()
        assert "tools" in data
        assert "protocols_available" in data
        
        # Check protocols_available structure
        protocols_available = data["protocols_available"]
        assert "acp" in protocols_available
        assert "a2a" in protocols_available
        assert "anp" in protocols_available
        assert "agui" in protocols_available
        
        # Check individual tool has protocols object
        if data["tools"]:
            tool = data["tools"][0]
            assert "protocols" in tool
            assert "mcp" in tool["protocols"]
            assert "x402" in tool["protocols"]
            assert "acp" in tool["protocols"]
            assert "a2a" in tool["protocols"]
            assert "anp" in tool["protocols"]
            assert "agui" in tool["protocols"]
        
        print(f"✓ MCP tools includes protocols: {protocols_available}")


class TestServiceCreationWithProtocols:
    """Test service creation with protocol fields"""
    
    @pytest.fixture
    def auth_session(self):
        """Create authenticated session for testing"""
        import subprocess
        import json
        
        # Create test user and session
        timestamp = int(datetime.now().timestamp() * 1000)
        user_id = f"test-protocol-user-{timestamp}"
        session_token = f"test_protocol_session_{timestamp}"
        
        mongo_script = f"""
        use('test_database');
        db.users.insertOne({{
            user_id: '{user_id}',
            email: 'protocol.test.{timestamp}@example.com',
            name: 'Protocol Test User',
            role: 'provider',
            created_at: new Date()
        }});
        db.user_sessions.insertOne({{
            user_id: '{user_id}',
            session_token: '{session_token}',
            expires_at: new Date(Date.now() + 7*24*60*60*1000),
            created_at: new Date()
        }});
        """
        
        result = subprocess.run(
            ['mongosh', '--quiet', '--eval', mongo_script],
            capture_output=True,
            text=True
        )
        
        return {
            "user_id": user_id,
            "session_token": session_token
        }
    
    def test_create_service_with_all_protocols(self, auth_session):
        """Create service with all protocol fields enabled"""
        session = requests.Session()
        session.cookies.set("session_token", auth_session["session_token"])
        
        service_data = {
            "name": f"Protocol Test Service {uuid.uuid4().hex[:8]}",
            "description": "Test service with all protocols enabled",
            "endpoint_url": "https://api.example.com/test",
            "input_schema": {"query": "string"},
            "output_schema": {"result": "string"},
            "price_per_request": 1.0,
            "category": "general",
            "tags": ["test", "protocols"],
            # ACP
            "acp_enabled": True,
            "acp_endpoint": "https://api.example.com/acp",
            "acp_capabilities": ["health", "validate", "describe"],
            # A2A
            "a2a_enabled": True,
            "a2a_endpoint": "https://api.example.com/a2a",
            "a2a_callable_by": ["any"],
            # ANP
            "anp_enabled": True,
            "anp_broadcast_events": ["availability", "update"],
            # AG-UI
            "agui_enabled": True,
            "agui_requires_approval": True,
            "agui_preview_url": "https://example.com/preview"
        }
        
        response = session.post(
            f"{BASE_URL}/api/services/",
            json=service_data
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify protocol fields are saved
        assert data["acp_enabled"] == True
        assert data["a2a_enabled"] == True
        assert data["anp_enabled"] == True
        assert data["agui_enabled"] == True
        assert "health" in data["acp_capabilities"]
        assert "any" in data["a2a_callable_by"]
        assert "availability" in data["anp_broadcast_events"]
        assert data["agui_requires_approval"] == True
        
        print(f"✓ Service created with all protocols: {data['service_id']}")
        
        # Cleanup
        session.delete(f"{BASE_URL}/api/services/{data['service_id']}")
        return data["service_id"]


# Fixtures for getting protocol-enabled services
@pytest.fixture(scope="module")
def acp_service_id():
    """Get or create an ACP-enabled service for testing"""
    # First check if any ACP service exists
    response = requests.get(f"{BASE_URL}/api/acp/services")
    if response.status_code == 200:
        data = response.json()
        if data["services"]:
            return data["services"][0]["service_id"]
    
    # Create one if needed
    return create_test_protocol_service("acp")


@pytest.fixture(scope="module")
def a2a_service_id():
    """Get or create an A2A-enabled service for testing"""
    response = requests.get(f"{BASE_URL}/api/a2a/services")
    if response.status_code == 200:
        data = response.json()
        if data["services"]:
            return data["services"][0]["service_id"]
    
    return create_test_protocol_service("a2a")


def create_test_protocol_service(protocol_type):
    """Helper to create a test service with specific protocol enabled"""
    import subprocess
    
    timestamp = int(datetime.now().timestamp() * 1000)
    user_id = f"test-{protocol_type}-user-{timestamp}"
    session_token = f"test_{protocol_type}_session_{timestamp}"
    
    # Create user and session
    mongo_script = f"""
    use('test_database');
    db.users.insertOne({{
        user_id: '{user_id}',
        email: '{protocol_type}.test.{timestamp}@example.com',
        name: '{protocol_type.upper()} Test User',
        role: 'provider',
        created_at: new Date()
    }});
    db.user_sessions.insertOne({{
        user_id: '{user_id}',
        session_token: '{session_token}',
        expires_at: new Date(Date.now() + 7*24*60*60*1000),
        created_at: new Date()
    }});
    db.agent_balances.updateOne(
        {{ agent_id: '{TEST_AGENT_ID}' }},
        {{ $setOnInsert: {{ agent_id: '{TEST_AGENT_ID}', balance: 100.0, created_at: new Date() }} }},
        {{ upsert: true }}
    );
    """
    
    subprocess.run(['mongosh', '--quiet', '--eval', mongo_script], capture_output=True)
    
    # Create service with protocol enabled
    session = requests.Session()
    session.cookies.set("session_token", session_token)
    
    service_data = {
        "name": f"{protocol_type.upper()} Test Service {timestamp}",
        "description": f"Test service for {protocol_type.upper()} protocol testing",
        "endpoint_url": f"https://api.example.com/{protocol_type}",
        "input_schema": {"query": "string"},
        "output_schema": {"result": "string"},
        "price_per_request": 1.0,
        "category": "general",
        "tags": ["test", protocol_type],
        "sandbox_enabled": True,
        "sandbox_call_limit": 50,
        f"{protocol_type}_enabled": True
    }
    
    if protocol_type == "acp":
        service_data["acp_capabilities"] = ["health", "validate", "describe", "ping"]
    elif protocol_type == "a2a":
        service_data["a2a_callable_by"] = ["any"]
    elif protocol_type == "anp":
        service_data["anp_broadcast_events"] = ["availability"]
    elif protocol_type == "agui":
        service_data["agui_requires_approval"] = False
    
    response = session.post(f"{BASE_URL}/api/services/", json=service_data)
    
    if response.status_code == 200:
        return response.json()["service_id"]
    return None


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
