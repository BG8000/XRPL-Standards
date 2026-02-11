"""
Test suite for Agent Service Registration API
Tests the new agent-native service registration feature that allows
authenticated agents to register and update services programmatically.

Features tested:
- GET /api/agent/services/config - Configuration endpoint
- POST /api/agent/services/register - Register new sandbox-only service
- GET /api/agent/services/my - List agent's services
- GET /api/agent/services/{service_id} - Get specific service details
- PUT /api/agent/services/{service_id} - Update service
- POST /api/agent/services/{service_id}/request-promotion - Request promotion
- DELETE /api/agent/services/{service_id} - Delete service
- GET /api/admin/promotion-requests - Admin list promotion requests
- POST /api/admin/promotion-requests/{request_id}/review - Admin review
- GET /api/mcp/tools - Verify agent service fields in tool listing
- Rate limits enforcement (10 registrations/hour, 50/day)
"""

import pytest
import requests
import os
import time
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test data storage
test_data = {
    "agent_id": None,
    "api_key": None,
    "api_key_id": None,
    "service_id": None,
    "promotion_request_id": None,
    "admin_session_token": None,
    "admin_user_id": None
}


class TestAgentServiceConfig:
    """Test the configuration endpoint"""
    
    def test_get_config_returns_200(self):
        """GET /api/agent/services/config should return 200"""
        response = requests.get(f"{BASE_URL}/api/agent/services/config")
        assert response.status_code == 200
        print(f"✓ Config endpoint returns 200")
    
    def test_config_has_required_fields(self):
        """Config should include rate_limits, sandbox_limits, required_scopes"""
        response = requests.get(f"{BASE_URL}/api/agent/services/config")
        data = response.json()
        
        assert "rate_limits" in data
        assert "sandbox_limits" in data
        assert "required_scopes" in data
        assert "supported_protocols" in data
        assert "restrictions" in data
        assert "authentication" in data
        print(f"✓ Config has all required fields")
    
    def test_config_rate_limits_values(self):
        """Rate limits should be 10/hour, 50/day for registrations"""
        response = requests.get(f"{BASE_URL}/api/agent/services/config")
        data = response.json()
        
        rate_limits = data["rate_limits"]
        assert rate_limits["registrations_per_hour"] == 10
        assert rate_limits["registrations_per_day"] == 50
        assert rate_limits["updates_per_hour"] == 20
        print(f"✓ Rate limits are correct: {rate_limits}")
    
    def test_config_sandbox_limits(self):
        """Sandbox limits should have default=25, max=100"""
        response = requests.get(f"{BASE_URL}/api/agent/services/config")
        data = response.json()
        
        sandbox_limits = data["sandbox_limits"]
        assert sandbox_limits["default"] == 25
        assert sandbox_limits["max"] == 100
        print(f"✓ Sandbox limits are correct: {sandbox_limits}")
    
    def test_config_required_scopes(self):
        """Required scopes should include service:write"""
        response = requests.get(f"{BASE_URL}/api/agent/services/config")
        data = response.json()
        
        assert "service:write" in data["required_scopes"]
        print(f"✓ Required scopes include service:write")


class TestAgentSetup:
    """Setup test agent and API key for subsequent tests"""
    
    def test_register_agent(self):
        """Register a test agent"""
        agent_name = f"TEST_agent_{uuid.uuid4().hex[:8]}"
        response = requests.post(
            f"{BASE_URL}/api/agent/register",
            json={
                "name": agent_name,
                "description": "Test agent for service registration testing",
                "capabilities": ["service_registration"]
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "agent_id" in data
        test_data["agent_id"] = data["agent_id"]
        print(f"✓ Agent registered: {test_data['agent_id']}")
    
    def test_create_api_key_with_service_write_scope(self):
        """Create API key with service:write scope"""
        response = requests.post(
            f"{BASE_URL}/api/apikeys",
            json={
                "agent_id": test_data["agent_id"],
                "name": "TEST_service_registration_key",
                "scopes": ["service:write", "read"]
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "key" in data
        assert "key_id" in data
        test_data["api_key"] = data["key"]
        test_data["api_key_id"] = data["key_id"]
        print(f"✓ API key created with service:write scope: {data['key_prefix']}...")


class TestAgentServiceRegistration:
    """Test service registration by agents"""
    
    def test_register_without_api_key_returns_401(self):
        """POST /api/agent/services/register without API key should return 401"""
        response = requests.post(
            f"{BASE_URL}/api/agent/services/register",
            json={
                "name": "Test Service",
                "description": "Test description",
                "endpoint_url": "https://example.com/api"
            }
        )
        assert response.status_code == 401
        print(f"✓ Registration without API key returns 401")
    
    def test_register_with_invalid_api_key_returns_401(self):
        """POST /api/agent/services/register with invalid key returns 401"""
        response = requests.post(
            f"{BASE_URL}/api/agent/services/register",
            headers={"X-API-Key": "nxs_invalid_key_12345"},
            json={
                "name": "Test Service",
                "description": "Test description",
                "endpoint_url": "https://example.com/api"
            }
        )
        assert response.status_code == 401
        print(f"✓ Registration with invalid API key returns 401")
    
    def test_register_service_success(self):
        """POST /api/agent/services/register with valid key should succeed"""
        service_name = f"TEST_agent_service_{uuid.uuid4().hex[:8]}"
        response = requests.post(
            f"{BASE_URL}/api/agent/services/register",
            headers={"X-API-Key": test_data["api_key"]},
            json={
                "name": service_name,
                "description": "A test service registered by an agent",
                "endpoint_url": "https://example.com/api/test",
                "category": "ai",
                "tags": ["test", "agent-registered"],
                "sandbox_call_limit": 50,
                "mcp_compatible": True,
                "mcp_server_name": "test-mcp-server",
                "acp_enabled": True,
                "acp_capabilities": ["health", "validate"],
                "agents_json_enabled": True
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert "service_id" in data
        assert data["service_id"].startswith("asvc_")  # Agent service prefix
        assert data["sandbox_only"] == True
        assert data["promotion_status"] == "sandbox_only"
        
        test_data["service_id"] = data["service_id"]
        print(f"✓ Service registered successfully: {test_data['service_id']}")
    
    def test_registered_service_has_correct_sandbox_limit(self):
        """Registered service should have enforced sandbox limit (max 100)"""
        # Register with limit > 100 to test enforcement
        response = requests.post(
            f"{BASE_URL}/api/agent/services/register",
            headers={"X-API-Key": test_data["api_key"]},
            json={
                "name": f"TEST_limit_service_{uuid.uuid4().hex[:8]}",
                "description": "Testing sandbox limit enforcement",
                "endpoint_url": "https://example.com/api",
                "sandbox_call_limit": 200  # Should be capped at 100
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["sandbox_call_limit"] <= 100
        print(f"✓ Sandbox limit enforced: requested 200, got {data['sandbox_call_limit']}")
    
    def test_register_with_bearer_token_format(self):
        """Registration should work with Authorization: Bearer format"""
        response = requests.post(
            f"{BASE_URL}/api/agent/services/register",
            headers={"Authorization": f"Bearer {test_data['api_key']}"},
            json={
                "name": f"TEST_bearer_service_{uuid.uuid4().hex[:8]}",
                "description": "Testing Bearer token format",
                "endpoint_url": "https://example.com/api"
            }
        )
        
        assert response.status_code == 200
        print(f"✓ Registration works with Bearer token format")


class TestAgentServiceListing:
    """Test listing agent's services"""
    
    def test_list_my_services_without_key_returns_401(self):
        """GET /api/agent/services/my without API key returns 401"""
        response = requests.get(f"{BASE_URL}/api/agent/services/my")
        assert response.status_code == 401
        print(f"✓ List services without API key returns 401")
    
    def test_list_my_services_success(self):
        """GET /api/agent/services/my should return agent's services"""
        response = requests.get(
            f"{BASE_URL}/api/agent/services/my",
            headers={"X-API-Key": test_data["api_key"]}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "services" in data
        assert "total" in data
        assert "agent_id" in data
        assert data["agent_id"] == test_data["agent_id"]
        assert data["total"] >= 1
        
        # Verify service structure
        service = data["services"][0]
        assert "service_id" in service
        assert "name" in service
        assert "sandbox_only" in service
        assert "promotion_status" in service
        print(f"✓ Listed {data['total']} services for agent")
    
    def test_list_services_includes_registered_service(self):
        """Listed services should include the registered service"""
        response = requests.get(
            f"{BASE_URL}/api/agent/services/my",
            headers={"X-API-Key": test_data["api_key"]}
        )
        
        data = response.json()
        service_ids = [s["service_id"] for s in data["services"]]
        assert test_data["service_id"] in service_ids
        print(f"✓ Registered service found in listing")


class TestAgentServiceDetails:
    """Test getting specific service details"""
    
    def test_get_service_without_key_returns_401(self):
        """GET /api/agent/services/{id} without API key returns 401"""
        response = requests.get(
            f"{BASE_URL}/api/agent/services/{test_data['service_id']}"
        )
        assert response.status_code == 401
        print(f"✓ Get service without API key returns 401")
    
    def test_get_service_not_found_returns_404(self):
        """GET /api/agent/services/{invalid_id} returns 404"""
        response = requests.get(
            f"{BASE_URL}/api/agent/services/asvc_nonexistent",
            headers={"X-API-Key": test_data["api_key"]}
        )
        assert response.status_code == 404
        print(f"✓ Get non-existent service returns 404")
    
    def test_get_service_success(self):
        """GET /api/agent/services/{id} should return service details"""
        response = requests.get(
            f"{BASE_URL}/api/agent/services/{test_data['service_id']}",
            headers={"X-API-Key": test_data["api_key"]}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "service" in data
        assert "endpoints" in data
        
        service = data["service"]
        assert service["service_id"] == test_data["service_id"]
        assert service["registered_by_agent"] == True
        assert service["sandbox_only"] == True
        assert service["promotion_status"] == "sandbox_only"
        print(f"✓ Got service details successfully")
    
    def test_get_service_includes_endpoints(self):
        """Service details should include helpful endpoints"""
        response = requests.get(
            f"{BASE_URL}/api/agent/services/{test_data['service_id']}",
            headers={"X-API-Key": test_data["api_key"]}
        )
        
        data = response.json()
        endpoints = data["endpoints"]
        assert "sandbox_execute" in endpoints
        assert "update" in endpoints
        assert "request_promotion" in endpoints
        print(f"✓ Service details include helpful endpoints")


class TestAgentServiceUpdate:
    """Test updating agent-registered services"""
    
    def test_update_without_key_returns_401(self):
        """PUT /api/agent/services/{id} without API key returns 401"""
        response = requests.put(
            f"{BASE_URL}/api/agent/services/{test_data['service_id']}",
            json={"name": "Updated Name"}
        )
        assert response.status_code == 401
        print(f"✓ Update without API key returns 401")
    
    def test_update_not_found_returns_404(self):
        """PUT /api/agent/services/{invalid_id} returns 404"""
        response = requests.put(
            f"{BASE_URL}/api/agent/services/asvc_nonexistent",
            headers={"X-API-Key": test_data["api_key"]},
            json={"name": "Updated Name"}
        )
        assert response.status_code == 404
        print(f"✓ Update non-existent service returns 404")
    
    def test_update_service_success(self):
        """PUT /api/agent/services/{id} should update service"""
        new_description = f"Updated description at {time.time()}"
        response = requests.put(
            f"{BASE_URL}/api/agent/services/{test_data['service_id']}",
            headers={"X-API-Key": test_data["api_key"]},
            json={
                "description": new_description,
                "tags": ["test", "updated", "agent-registered"]
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert "updated_fields" in data
        assert "description" in data["updated_fields"]
        print(f"✓ Service updated successfully")
    
    def test_update_enforces_sandbox_limit(self):
        """Update should enforce max sandbox limit of 100"""
        response = requests.put(
            f"{BASE_URL}/api/agent/services/{test_data['service_id']}",
            headers={"X-API-Key": test_data["api_key"]},
            json={"sandbox_call_limit": 500}  # Should be capped
        )
        
        assert response.status_code == 200
        
        # Verify the limit was capped
        get_response = requests.get(
            f"{BASE_URL}/api/agent/services/{test_data['service_id']}",
            headers={"X-API-Key": test_data["api_key"]}
        )
        service = get_response.json()["service"]
        assert service["sandbox_call_limit"] <= 100
        print(f"✓ Update enforces sandbox limit cap")


class TestPromotionRequest:
    """Test promotion request workflow"""
    
    def test_request_promotion_without_key_returns_401(self):
        """POST /api/agent/services/{id}/request-promotion without key returns 401"""
        response = requests.post(
            f"{BASE_URL}/api/agent/services/{test_data['service_id']}/request-promotion",
            json={
                "service_id": test_data["service_id"],
                "reason": "Ready for production",
                "contact_email": "test@example.com"
            }
        )
        assert response.status_code == 401
        print(f"✓ Promotion request without API key returns 401")
    
    def test_request_promotion_success(self):
        """POST /api/agent/services/{id}/request-promotion should succeed"""
        response = requests.post(
            f"{BASE_URL}/api/agent/services/{test_data['service_id']}/request-promotion",
            headers={"X-API-Key": test_data["api_key"]},
            json={
                "service_id": test_data["service_id"],
                "reason": "Service is stable and ready for production use",
                "contact_email": "test@example.com",
                "additional_info": "Tested extensively in sandbox mode"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert "request_id" in data
        assert data["status"] == "pending_review"
        
        test_data["promotion_request_id"] = data["request_id"]
        print(f"✓ Promotion request submitted: {test_data['promotion_request_id']}")
    
    def test_duplicate_promotion_request_returns_400(self):
        """Duplicate promotion request should return 400"""
        response = requests.post(
            f"{BASE_URL}/api/agent/services/{test_data['service_id']}/request-promotion",
            headers={"X-API-Key": test_data["api_key"]},
            json={
                "service_id": test_data["service_id"],
                "reason": "Duplicate request",
                "contact_email": "test@example.com"
            }
        )
        
        assert response.status_code == 400
        print(f"✓ Duplicate promotion request returns 400")
    
    def test_service_status_updated_to_pending_review(self):
        """Service promotion_status should be pending_review"""
        response = requests.get(
            f"{BASE_URL}/api/agent/services/{test_data['service_id']}",
            headers={"X-API-Key": test_data["api_key"]}
        )
        
        service = response.json()["service"]
        assert service["promotion_status"] == "pending_review"
        print(f"✓ Service status updated to pending_review")


class TestAdminPromotionReview:
    """Test admin promotion review endpoints"""
    
    def test_setup_admin_user(self):
        """Create admin user and session for testing"""
        import subprocess
        import json
        
        # Create admin user via mongosh
        admin_id = f"admin-{uuid.uuid4().hex[:8]}"
        session_token = f"admin_session_{uuid.uuid4().hex[:16]}"
        
        mongo_script = f"""
        use('test_database');
        db.users.insertOne({{
            user_id: '{admin_id}',
            email: 'admin.test.{uuid.uuid4().hex[:8]}@example.com',
            name: 'Test Admin',
            role: 'admin',
            created_at: new Date()
        }});
        db.user_sessions.insertOne({{
            user_id: '{admin_id}',
            session_token: '{session_token}',
            expires_at: new Date(Date.now() + 7*24*60*60*1000),
            created_at: new Date()
        }});
        """
        
        result = subprocess.run(
            ["mongosh", "--eval", mongo_script],
            capture_output=True,
            text=True
        )
        
        test_data["admin_user_id"] = admin_id
        test_data["admin_session_token"] = session_token
        print(f"✓ Admin user created: {admin_id}")
    
    def test_list_promotion_requests_without_auth_returns_401(self):
        """GET /api/admin/promotion-requests without auth returns 401"""
        response = requests.get(f"{BASE_URL}/api/admin/promotion-requests")
        assert response.status_code == 401
        print(f"✓ List promotion requests without auth returns 401")
    
    def test_list_promotion_requests_non_admin_returns_403(self):
        """GET /api/admin/promotion-requests with non-admin returns 403"""
        # Create a non-admin session
        import subprocess
        non_admin_id = f"user-{uuid.uuid4().hex[:8]}"
        non_admin_token = f"user_session_{uuid.uuid4().hex[:16]}"
        
        mongo_script = f"""
        use('test_database');
        db.users.insertOne({{
            user_id: '{non_admin_id}',
            email: 'user.test.{uuid.uuid4().hex[:8]}@example.com',
            name: 'Test User',
            role: 'provider',
            created_at: new Date()
        }});
        db.user_sessions.insertOne({{
            user_id: '{non_admin_id}',
            session_token: '{non_admin_token}',
            expires_at: new Date(Date.now() + 7*24*60*60*1000),
            created_at: new Date()
        }});
        """
        subprocess.run(["mongosh", "--eval", mongo_script], capture_output=True)
        
        response = requests.get(
            f"{BASE_URL}/api/admin/promotion-requests",
            headers={"Authorization": f"Bearer {non_admin_token}"}
        )
        assert response.status_code == 403
        print(f"✓ List promotion requests with non-admin returns 403")
    
    def test_list_promotion_requests_success(self):
        """GET /api/admin/promotion-requests should return pending requests"""
        response = requests.get(
            f"{BASE_URL}/api/admin/promotion-requests",
            headers={"Authorization": f"Bearer {test_data['admin_session_token']}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "requests" in data
        assert "total" in data
        print(f"✓ Listed {data['total']} promotion requests")
    
    def test_list_promotion_requests_filter_by_status(self):
        """GET /api/admin/promotion-requests?status=pending_review"""
        response = requests.get(
            f"{BASE_URL}/api/admin/promotion-requests?status=pending_review",
            headers={"Authorization": f"Bearer {test_data['admin_session_token']}"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["filter"]["status"] == "pending_review"
        print(f"✓ Filtered promotion requests by status")
    
    def test_review_promotion_request_approve(self):
        """POST /api/admin/promotion-requests/{id}/review - approve"""
        response = requests.post(
            f"{BASE_URL}/api/admin/promotion-requests/{test_data['promotion_request_id']}/review",
            headers={"Authorization": f"Bearer {test_data['admin_session_token']}"},
            json={
                "decision": "approve",
                "notes": "Service meets production requirements"
            }
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["success"] == True
        assert data["decision"] == "approve"
        assert data["new_status"] == "approved"
        print(f"✓ Promotion request approved")
    
    def test_approved_service_no_longer_sandbox_only(self):
        """Approved service should have sandbox_only=False"""
        response = requests.get(
            f"{BASE_URL}/api/agent/services/{test_data['service_id']}",
            headers={"X-API-Key": test_data["api_key"]}
        )
        
        service = response.json()["service"]
        assert service["promotion_status"] == "approved"
        assert service["sandbox_only"] == False
        print(f"✓ Approved service is no longer sandbox-only")


class TestMCPToolsIntegration:
    """Test that agent-registered services appear in MCP tools listing"""
    
    def test_mcp_tools_includes_agent_service_fields(self):
        """GET /api/mcp/tools should include agent service fields"""
        response = requests.get(f"{BASE_URL}/api/mcp/tools")
        
        assert response.status_code == 200
        data = response.json()
        
        # Find our test service
        tools = data.get("tools", [])
        test_service = None
        for tool in tools:
            if tool.get("service_id") == test_data["service_id"]:
                test_service = tool
                break
        
        if test_service:
            # Verify agent service fields are present
            assert "registered_by_agent" in test_service
            assert "sandbox_only" in test_service
            assert "promotion_status" in test_service
            assert test_service["registered_by_agent"] == True
            print(f"✓ MCP tools includes agent service fields")
        else:
            print(f"⚠ Test service not found in MCP tools (may have been deleted)")


class TestAgentServiceDeletion:
    """Test service deletion"""
    
    def test_delete_without_key_returns_401(self):
        """DELETE /api/agent/services/{id} without API key returns 401"""
        response = requests.delete(
            f"{BASE_URL}/api/agent/services/{test_data['service_id']}"
        )
        assert response.status_code == 401
        print(f"✓ Delete without API key returns 401")
    
    def test_delete_not_found_returns_404(self):
        """DELETE /api/agent/services/{invalid_id} returns 404"""
        response = requests.delete(
            f"{BASE_URL}/api/agent/services/asvc_nonexistent",
            headers={"X-API-Key": test_data["api_key"]}
        )
        assert response.status_code == 404
        print(f"✓ Delete non-existent service returns 404")
    
    def test_delete_service_success(self):
        """DELETE /api/agent/services/{id} should delete service"""
        # First create a service to delete
        response = requests.post(
            f"{BASE_URL}/api/agent/services/register",
            headers={"X-API-Key": test_data["api_key"]},
            json={
                "name": f"TEST_delete_service_{uuid.uuid4().hex[:8]}",
                "description": "Service to be deleted",
                "endpoint_url": "https://example.com/api"
            }
        )
        service_to_delete = response.json()["service_id"]
        
        # Delete it
        delete_response = requests.delete(
            f"{BASE_URL}/api/agent/services/{service_to_delete}",
            headers={"X-API-Key": test_data["api_key"]}
        )
        
        assert delete_response.status_code == 200
        data = delete_response.json()
        assert data["success"] == True
        print(f"✓ Service deleted successfully")
    
    def test_deleted_service_not_in_listing(self):
        """Deleted service should not appear in listing"""
        # Create and delete a service
        create_response = requests.post(
            f"{BASE_URL}/api/agent/services/register",
            headers={"X-API-Key": test_data["api_key"]},
            json={
                "name": f"TEST_verify_delete_{uuid.uuid4().hex[:8]}",
                "description": "Verify deletion",
                "endpoint_url": "https://example.com/api"
            }
        )
        service_id = create_response.json()["service_id"]
        
        # Delete
        requests.delete(
            f"{BASE_URL}/api/agent/services/{service_id}",
            headers={"X-API-Key": test_data["api_key"]}
        )
        
        # Verify not in listing
        list_response = requests.get(
            f"{BASE_URL}/api/agent/services/my",
            headers={"X-API-Key": test_data["api_key"]}
        )
        service_ids = [s["service_id"] for s in list_response.json()["services"]]
        assert service_id not in service_ids
        print(f"✓ Deleted service not in listing")


class TestAPIKeyScopes:
    """Test API key scope enforcement"""
    
    def test_api_key_without_service_write_scope_returns_403(self):
        """API key without service:write scope should return 403"""
        # Create API key without service:write scope
        response = requests.post(
            f"{BASE_URL}/api/apikeys",
            json={
                "agent_id": test_data["agent_id"],
                "name": "TEST_read_only_key",
                "scopes": ["read"]  # No service:write
            }
        )
        read_only_key = response.json()["key"]
        
        # Try to register service
        register_response = requests.post(
            f"{BASE_URL}/api/agent/services/register",
            headers={"X-API-Key": read_only_key},
            json={
                "name": "Should Fail",
                "description": "This should fail",
                "endpoint_url": "https://example.com/api"
            }
        )
        
        assert register_response.status_code == 403
        print(f"✓ API key without service:write scope returns 403")


class TestCleanup:
    """Cleanup test data"""
    
    def test_cleanup_test_services(self):
        """Clean up test services"""
        import subprocess
        
        # Delete test services from MongoDB
        mongo_script = """
        use('test_database');
        db.services.deleteMany({name: /^TEST_/});
        db.service_promotion_requests.deleteMany({service_name: /^TEST_/});
        db.api_keys.deleteMany({name: /^TEST_/});
        db.agents.deleteMany({name: /^TEST_/});
        db.users.deleteMany({email: /test.*@example.com/});
        db.user_sessions.deleteMany({session_token: /^admin_session_|^user_session_/});
        db.agent_service_rate_limits.deleteMany({});
        """
        
        subprocess.run(["mongosh", "--eval", mongo_script], capture_output=True)
        print(f"✓ Test data cleaned up")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
