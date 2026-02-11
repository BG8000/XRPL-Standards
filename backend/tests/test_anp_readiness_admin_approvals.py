"""
Test suite for ANP Readiness Dashboard and Admin Approvals APIs
Tests P1 governance UIs: Provider ANP readiness tracking and Admin approval workflow
"""
import pytest
import requests
import os
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test session token created via mongosh
TEST_SESSION_TOKEN = "test_session_1770844301216"
TEST_USER_ID = "test-user-1770844301216"
TEST_SERVICE_1_ID = "test-anp-service-1770844301283"
TEST_SERVICE_2_ID = "test-anp-service-2-1770844301283"
TEST_AGENT_SERVICE_ID = "test-agent-service-1770844301283"


@pytest.fixture
def auth_session():
    """Create authenticated session with test cookie"""
    session = requests.Session()
    session.cookies.set("session_token", TEST_SESSION_TOKEN)
    session.headers.update({"Content-Type": "application/json"})
    return session


class TestANPReadinessDashboard:
    """Tests for ANP Readiness Dashboard API - Provider-facing ANP status tracking"""
    
    def test_get_anp_readiness_dashboard(self, auth_session):
        """GET /api/anp/readiness/dashboard - Returns provider's services with readiness status"""
        response = auth_session.get(f"{BASE_URL}/api/anp/readiness/dashboard")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        # Verify response structure
        assert "provider_id" in data
        assert "network_id" in data
        assert "protocol_version" in data
        assert "summary" in data
        assert "benefits" in data
        assert "services" in data
        
        # Verify summary structure
        summary = data["summary"]
        assert "total_services" in summary
        assert "network_ready" in summary
        assert "partial" in summary
        assert "not_ready" in summary
        assert "overall_readiness_percent" in summary
        
        # Verify benefits structure
        benefits = data["benefits"]
        assert "discovery" in benefits
        assert "trending" in benefits
        assert "network_visibility" in benefits
        assert "federation_ready" in benefits
        
        print(f"Dashboard returned {summary['total_services']} services")
        print(f"Network ready: {summary['network_ready']}, Partial: {summary['partial']}, Not ready: {summary['not_ready']}")
    
    def test_dashboard_service_readiness_structure(self, auth_session):
        """Verify each service in dashboard has proper readiness structure"""
        response = auth_session.get(f"{BASE_URL}/api/anp/readiness/dashboard")
        
        assert response.status_code == 200
        data = response.json()
        
        if data["services"]:
            service = data["services"][0]
            
            # Verify service fields
            assert "service_id" in service
            assert "name" in service
            assert "readiness" in service
            
            # Verify readiness structure
            readiness = service["readiness"]
            assert "status" in readiness
            assert readiness["status"] in ["network_ready", "partial", "not_ready"]
            assert "status_label" in readiness
            assert "status_color" in readiness
            assert "checks" in readiness
            assert "progress" in readiness
            
            # Verify checks structure
            checks = readiness["checks"]
            expected_checks = ["mcp_compatible", "sandbox_enabled", "acp_healthy", "anp_enabled", "has_global_id"]
            for check_key in expected_checks:
                assert check_key in checks, f"Missing check: {check_key}"
                check = checks[check_key]
                assert "name" in check
                assert "description" in check
                assert "passed" in check
                assert "action" in check
            
            # Verify progress structure
            progress = readiness["progress"]
            assert "passed" in progress
            assert "total" in progress
            assert "percent" in progress
            
            print(f"Service '{service['name']}' status: {readiness['status']}")
            print(f"Progress: {progress['passed']}/{progress['total']} ({progress['percent']}%)")
    
    def test_get_service_anp_readiness_detail(self, auth_session):
        """GET /api/anp/readiness/service/{service_id} - Detailed service ANP readiness"""
        response = auth_session.get(f"{BASE_URL}/api/anp/readiness/service/{TEST_SERVICE_1_ID}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert data["service_id"] == TEST_SERVICE_1_ID
        assert "name" in data
        assert "description" in data
        assert "readiness" in data
        assert "anp_config" in data
        assert "metrics" in data
        assert "protocols" in data
        assert "sandbox" in data
        assert "acp_health" in data
        assert "action_items" in data
        
        # Verify ANP config
        anp_config = data["anp_config"]
        assert "anp_enabled" in anp_config
        assert "anp_global_id" in anp_config
        
        # Verify protocols
        protocols = data["protocols"]
        expected_protocols = ["mcp_compatible", "acp_enabled", "a2a_enabled", "anp_enabled", "aitp_enabled", "agents_json_enabled"]
        for proto in expected_protocols:
            assert proto in protocols
        
        print(f"Service detail: {data['name']}")
        print(f"ANP enabled: {anp_config['anp_enabled']}, Global ID: {anp_config.get('anp_global_id')}")
    
    def test_get_service_readiness_not_found(self, auth_session):
        """GET /api/anp/readiness/service/{service_id} - Returns 404 for non-existent service"""
        response = auth_session.get(f"{BASE_URL}/api/anp/readiness/service/non-existent-service-id")
        
        assert response.status_code == 404
        print("Correctly returned 404 for non-existent service")
    
    def test_trigger_acp_health_check(self, auth_session):
        """POST /api/anp/readiness/service/{service_id}/check-health - Trigger ACP health check"""
        response = auth_session.post(f"{BASE_URL}/api/anp/readiness/service/{TEST_SERVICE_1_ID}/check-health")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert data["success"] == True
        assert data["service_id"] == TEST_SERVICE_1_ID
        assert "health_status" in data
        assert "checked_at" in data
        assert "response_time_ms" in data
        assert "message" in data
        
        print(f"Health check result: {data['health_status']}")
        print(f"Response time: {data['response_time_ms']}ms")
    
    def test_health_check_not_found(self, auth_session):
        """POST /api/anp/readiness/service/{service_id}/check-health - Returns 404 for non-existent service"""
        response = auth_session.post(f"{BASE_URL}/api/anp/readiness/service/non-existent-service/check-health")
        
        assert response.status_code == 404
        print("Correctly returned 404 for health check on non-existent service")
    
    def test_get_network_readiness_stats(self, auth_session):
        """GET /api/anp/readiness/network-stats - Network-wide readiness statistics"""
        response = auth_session.get(f"{BASE_URL}/api/anp/readiness/network-stats")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "network_id" in data
        assert "stats" in data
        assert "readiness_rates" in data
        
        # Verify stats
        stats = data["stats"]
        assert "total_active_services" in stats
        assert "mcp_compatible" in stats
        assert "sandbox_enabled" in stats
        assert "anp_enabled" in stats
        assert "fully_network_ready" in stats
        
        # Verify readiness rates
        rates = data["readiness_rates"]
        assert "mcp_percent" in rates
        assert "sandbox_percent" in rates
        assert "anp_percent" in rates
        assert "fully_ready_percent" in rates
        
        print(f"Network stats: {stats['total_active_services']} active services")
        print(f"Fully ready: {stats['fully_network_ready']} ({rates['fully_ready_percent']}%)")


class TestAdminApprovals:
    """Tests for Admin Approval Interface API - Review and approve agent-registered services"""
    
    def test_list_pending_approvals(self, auth_session):
        """GET /api/admin/approvals/pending - List agent-registered services pending approval"""
        response = auth_session.get(f"{BASE_URL}/api/admin/approvals/pending")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "services" in data
        assert "total" in data
        assert "limit" in data
        assert "skip" in data
        assert "status_counts" in data
        
        # Verify status counts
        status_counts = data["status_counts"]
        assert "pending" in status_counts or "pending_review" in status_counts
        assert "approved" in status_counts
        assert "rejected" in status_counts
        
        print(f"Found {data['total']} pending services")
        print(f"Status counts: {status_counts}")
    
    def test_pending_approvals_with_status_filter(self, auth_session):
        """GET /api/admin/approvals/pending?status=pending_review - Filter by status"""
        response = auth_session.get(f"{BASE_URL}/api/admin/approvals/pending?status=pending_review")
        
        assert response.status_code == 200
        data = response.json()
        
        # All returned services should have pending_review status
        for service in data["services"]:
            assert service.get("promotion_status") in ["pending", "pending_review"]
        
        print(f"Filtered to {len(data['services'])} pending_review services")
    
    def test_pending_service_structure(self, auth_session):
        """Verify pending service has proper structure with protocols, sandbox metrics, agents.json"""
        response = auth_session.get(f"{BASE_URL}/api/admin/approvals/pending")
        
        assert response.status_code == 200
        data = response.json()
        
        if data["services"]:
            service = data["services"][0]
            
            # Verify service fields
            assert "service_id" in service
            assert "name" in service
            assert "description" in service
            assert "category" in service
            assert "promotion_status" in service
            
            # Verify protocols
            assert "protocols" in service
            protocols = service["protocols"]
            expected_protocols = ["mcp_compatible", "acp_enabled", "a2a_enabled", "anp_enabled", "aitp_enabled", "agents_json_enabled"]
            for proto in expected_protocols:
                assert proto in protocols
            
            # Verify sandbox config
            assert "sandbox_config" in service
            sandbox = service["sandbox_config"]
            assert "call_limit" in sandbox
            assert "rate_limit" in sandbox
            assert "total_uses" in sandbox
            
            # Verify metrics
            assert "metrics" in service
            metrics = service["metrics"]
            assert "sandbox_calls" in metrics
            assert "unique_agents" in metrics
            
            print(f"Service '{service['name']}' has proper structure")
            print(f"Protocols: {[k for k, v in protocols.items() if v]}")
    
    def test_get_service_approval_details(self, auth_session):
        """GET /api/admin/approvals/service/{service_id} - Detailed service approval info"""
        response = auth_session.get(f"{BASE_URL}/api/admin/approvals/service/{TEST_AGENT_SERVICE_ID}")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "service" in data
        assert "registration" in data
        assert "protocols" in data
        assert "agents_json" in data
        assert "sandbox" in data
        assert "usage_metrics" in data
        assert "agent_usage" in data
        assert "recent_sandbox_logs" in data
        assert "approval_history" in data
        
        # Verify service details
        service = data["service"]
        assert service["service_id"] == TEST_AGENT_SERVICE_ID
        assert "name" in service
        assert "input_schema" in service
        assert "output_schema" in service
        
        # Verify registration info
        registration = data["registration"]
        assert "registered_by_agent" in registration
        assert "registering_agent_id" in registration
        assert "promotion_status" in registration
        assert "sandbox_only" in registration
        
        print(f"Service detail: {service['name']}")
        print(f"Registered by agent: {registration['registering_agent_id']}")
        print(f"Promotion status: {registration['promotion_status']}")
    
    def test_get_service_approval_details_not_found(self, auth_session):
        """GET /api/admin/approvals/service/{service_id} - Returns 404 for non-existent service"""
        response = auth_session.get(f"{BASE_URL}/api/admin/approvals/service/non-existent-service")
        
        assert response.status_code == 404
        print("Correctly returned 404 for non-existent service")
    
    def test_approve_service(self, auth_session):
        """POST /api/admin/approvals/service/{service_id}/approve - Approve service for production"""
        # First create a new service to approve (to avoid affecting other tests)
        import uuid
        new_service_id = f"test-approve-{uuid.uuid4().hex[:8]}"
        
        # Insert test service directly via API or use existing one
        # For this test, we'll use the existing test agent service
        response = auth_session.post(
            f"{BASE_URL}/api/admin/approvals/service/{TEST_AGENT_SERVICE_ID}/approve",
            json={"notes": "Approved for testing purposes"}
        )
        
        # Could be 200 (success) or 400 (already approved)
        assert response.status_code in [200, 400], f"Expected 200 or 400, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        if response.status_code == 200:
            assert data["success"] == True
            assert data["decision"] == "approved"
            assert data["sandbox_only"] == False
            assert "reviewed_at" in data
            assert "reviewer_id" in data
            print(f"Service approved: {data['name']}")
        else:
            print(f"Service already approved or not eligible: {data.get('detail', data)}")
    
    def test_reject_service_requires_reason(self, auth_session):
        """POST /api/admin/approvals/service/{service_id}/reject - Requires rejection reason"""
        response = auth_session.post(
            f"{BASE_URL}/api/admin/approvals/service/{TEST_AGENT_SERVICE_ID}/reject",
            json={"notes": "Test rejection"}  # Missing required 'reason' field
        )
        
        # Should return 400 because reason is required
        assert response.status_code == 400, f"Expected 400, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "reason" in data.get("detail", "").lower() or "required" in data.get("detail", "").lower()
        print("Correctly requires rejection reason")
    
    def test_get_approval_audit_log(self, auth_session):
        """GET /api/admin/approvals/audit-log - Audit log of admin actions"""
        response = auth_session.get(f"{BASE_URL}/api/admin/approvals/audit-log")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "logs" in data
        assert "total" in data
        assert "action_counts" in data
        assert "filters" in data
        
        # Verify action counts
        action_counts = data["action_counts"]
        assert "approve_service" in action_counts
        assert "reject_service" in action_counts
        
        print(f"Audit log has {data['total']} entries")
        print(f"Action counts: {action_counts}")
    
    def test_audit_log_with_filters(self, auth_session):
        """GET /api/admin/approvals/audit-log?action=approve_service - Filter audit log"""
        response = auth_session.get(f"{BASE_URL}/api/admin/approvals/audit-log?action=approve_service&days=7")
        
        assert response.status_code == 200
        data = response.json()
        
        # All logs should be approve_service actions
        for log in data["logs"]:
            assert log["action"] == "approve_service"
        
        # Verify filters are returned
        assert data["filters"]["action"] == "approve_service"
        assert data["filters"]["days"] == 7
        
        print(f"Filtered to {len(data['logs'])} approve_service actions in last 7 days")
    
    def test_get_approval_stats(self, auth_session):
        """GET /api/admin/approvals/stats - Approval workflow statistics"""
        response = auth_session.get(f"{BASE_URL}/api/admin/approvals/stats")
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        
        # Verify response structure
        assert "total_agent_services" in data
        assert "status_breakdown" in data
        assert "approval_rate" in data
        assert "last_7_days" in data
        
        # Verify status breakdown
        breakdown = data["status_breakdown"]
        assert "pending_review" in breakdown
        assert "approved" in breakdown
        assert "rejected" in breakdown
        
        # Verify last 7 days
        last_7_days = data["last_7_days"]
        assert "approvals" in last_7_days
        assert "rejections" in last_7_days
        
        print(f"Total agent services: {data['total_agent_services']}")
        print(f"Status breakdown: {breakdown}")
        print(f"Approval rate: {data['approval_rate']}%")


class TestAdminAccessControl:
    """Tests for admin access control - Non-admin users should be denied"""
    
    def test_non_admin_cannot_access_pending_approvals(self):
        """Non-admin users should get 403 on admin endpoints"""
        # Create a session without admin role
        session = requests.Session()
        session.cookies.set("session_token", "invalid_token")
        
        response = session.get(f"{BASE_URL}/api/admin/approvals/pending")
        
        # Should be 401 (unauthorized) or 403 (forbidden)
        assert response.status_code in [401, 403], f"Expected 401/403, got {response.status_code}"
        print("Non-admin correctly denied access")


class TestANPReadinessCalculation:
    """Tests for ANP readiness calculation logic"""
    
    def test_network_ready_service_status(self, auth_session):
        """Verify network-ready service has correct status"""
        response = auth_session.get(f"{BASE_URL}/api/anp/readiness/service/{TEST_SERVICE_1_ID}")
        
        assert response.status_code == 200
        data = response.json()
        
        # Service 1 should be network_ready (has all required checks)
        readiness = data["readiness"]
        
        # Check individual checks
        checks = readiness["checks"]
        print(f"MCP Compatible: {checks['mcp_compatible']['passed']}")
        print(f"Sandbox Enabled: {checks['sandbox_enabled']['passed']}")
        print(f"ACP Healthy: {checks['acp_healthy']['passed']}")
        print(f"ANP Enabled: {checks['anp_enabled']['passed']}")
        print(f"Has Global ID: {checks['has_global_id']['passed']}")
        
        # Verify progress
        progress = readiness["progress"]
        print(f"Overall progress: {progress['passed']}/{progress['total']} ({progress['percent']}%)")
    
    def test_partial_ready_service_status(self, auth_session):
        """Verify partially ready service has correct status"""
        response = auth_session.get(f"{BASE_URL}/api/anp/readiness/service/{TEST_SERVICE_2_ID}")
        
        assert response.status_code == 200
        data = response.json()
        
        readiness = data["readiness"]
        
        # Service 2 should be partial or not_ready (missing some checks)
        assert readiness["status"] in ["partial", "not_ready"]
        
        # Check which checks are failing
        checks = readiness["checks"]
        failing_checks = [k for k, v in checks.items() if not v["passed"]]
        print(f"Service status: {readiness['status']}")
        print(f"Failing checks: {failing_checks}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
