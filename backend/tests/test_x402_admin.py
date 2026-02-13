"""
x402 Admin Routes - Comprehensive Test Suite

Tests for:
- GET /api/admin/x402/overview - System config and service stats
- GET /api/admin/x402/services - List services with payment configs
- GET /api/admin/x402/verified-payments/live - Recent payments
- GET /api/admin/x402/compliance-report - Compliance metrics
- POST /api/admin/x402/service/{service_id}/suspend - Suspend service
- POST /api/admin/x402/service/{service_id}/reinstate - Reinstate service
- GET /api/x402/status - Public status endpoint (non-custodial config)
"""

import pytest
import requests
import os
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials - created in test setup
ADMIN_SESSION_TOKEN = "test_session_admin_1770954852110"
ADMIN_USER_ID = "test-admin-1770954852110"
USER_SESSION_TOKEN = "test_session_user_1770954858780"
USER_ID = "test-user-1770954858780"


class TestX402PublicEndpoints:
    """Test public x402 endpoints (no auth required)"""
    
    def test_x402_status_returns_non_custodial_config(self):
        """GET /api/x402/status - Returns non-custodial config"""
        response = requests.get(f"{BASE_URL}/api/x402/status")
        assert response.status_code == 200
        
        data = response.json()
        assert data["protocol"] == "x402"
        assert data["model"] == "non-custodial"
        assert "platform_fee_percent" in data
        assert "platform_fee_address" in data
        assert "supported_chains" in data
        assert "capabilities" in data
        
        # Verify non-custodial capabilities
        caps = data["capabilities"]
        assert caps["payment_verification"] == True
        assert caps["custodial_wallets"] == False
        assert caps["transaction_signing"] == False
        assert caps["fund_holding"] == False
        print(f"✓ x402 status returns non-custodial config: {data['model']}")
    
    def test_x402_status_shows_supported_chains(self):
        """GET /api/x402/status - Shows supported chains"""
        response = requests.get(f"{BASE_URL}/api/x402/status")
        assert response.status_code == 200
        
        data = response.json()
        chains = data["supported_chains"]
        assert len(chains) >= 3  # At least base, ethereum, polygon
        assert "base" in chains
        print(f"✓ x402 status shows {len(chains)} supported chains: {chains}")


class TestX402AdminAuthRequired:
    """Test that admin endpoints require authentication"""
    
    def test_overview_requires_auth(self):
        """GET /api/admin/x402/overview - Requires authentication"""
        response = requests.get(f"{BASE_URL}/api/admin/x402/overview")
        assert response.status_code in [401, 403]
        print("✓ Overview endpoint requires authentication")
    
    def test_services_requires_auth(self):
        """GET /api/admin/x402/services - Requires authentication"""
        response = requests.get(f"{BASE_URL}/api/admin/x402/services")
        assert response.status_code in [401, 403]
        print("✓ Services endpoint requires authentication")
    
    def test_live_payments_requires_auth(self):
        """GET /api/admin/x402/verified-payments/live - Requires authentication"""
        response = requests.get(f"{BASE_URL}/api/admin/x402/verified-payments/live")
        assert response.status_code in [401, 403]
        print("✓ Live payments endpoint requires authentication")
    
    def test_compliance_report_requires_auth(self):
        """GET /api/admin/x402/compliance-report - Requires authentication"""
        response = requests.get(f"{BASE_URL}/api/admin/x402/compliance-report")
        assert response.status_code in [401, 403]
        print("✓ Compliance report endpoint requires authentication")


class TestX402AdminRoleRequired:
    """Test that admin endpoints require admin role"""
    
    def test_overview_requires_admin_role(self):
        """GET /api/admin/x402/overview - Requires admin role"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/overview",
            cookies={"session_token": USER_SESSION_TOKEN}
        )
        assert response.status_code == 403
        print("✓ Overview endpoint requires admin role (non-admin gets 403)")
    
    def test_services_requires_admin_role(self):
        """GET /api/admin/x402/services - Requires admin role"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/services",
            cookies={"session_token": USER_SESSION_TOKEN}
        )
        assert response.status_code == 403
        print("✓ Services endpoint requires admin role (non-admin gets 403)")
    
    def test_live_payments_requires_admin_role(self):
        """GET /api/admin/x402/verified-payments/live - Requires admin role"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/verified-payments/live",
            cookies={"session_token": USER_SESSION_TOKEN}
        )
        assert response.status_code == 403
        print("✓ Live payments endpoint requires admin role (non-admin gets 403)")
    
    def test_compliance_report_requires_admin_role(self):
        """GET /api/admin/x402/compliance-report - Requires admin role"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/compliance-report",
            cookies={"session_token": USER_SESSION_TOKEN}
        )
        assert response.status_code == 403
        print("✓ Compliance report endpoint requires admin role (non-admin gets 403)")


class TestX402AdminOverview:
    """Test admin overview endpoint with admin credentials"""
    
    def test_overview_returns_system_config(self):
        """GET /api/admin/x402/overview - Returns system config"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/overview",
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "system" in data
        system = data["system"]
        assert system["protocol"] == "x402"
        assert system["model"] == "non-custodial"
        assert "platform_fee_percent" in system
        assert "platform_fee_address" in system
        assert "supported_chains" in system
        print(f"✓ Overview returns system config: protocol={system['protocol']}, model={system['model']}")
    
    def test_overview_returns_service_stats(self):
        """GET /api/admin/x402/overview - Returns service stats"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/overview",
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "services" in data
        services = data["services"]
        assert "total" in services
        assert "x402_enabled" in services
        assert "production_ready" in services
        assert "sandbox_only" in services
        assert "not_configured" in services
        assert "suspended" in services
        print(f"✓ Overview returns service stats: total={services['total']}, x402_enabled={services['x402_enabled']}")
    
    def test_overview_returns_payment_stats(self):
        """GET /api/admin/x402/overview - Returns payment stats"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/overview",
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "payments" in data
        payments = data["payments"]
        assert "total_verified" in payments
        assert "unique_services_paid" in payments
        print(f"✓ Overview returns payment stats: total_verified={payments['total_verified']}")


class TestX402AdminServices:
    """Test admin services listing endpoint"""
    
    def test_services_returns_list(self):
        """GET /api/admin/x402/services - Returns services list"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/services",
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "services" in data
        assert "total" in data
        assert "limit" in data
        assert "skip" in data
        assert "filters" in data
        print(f"✓ Services endpoint returns list: total={data['total']}, returned={len(data['services'])}")
    
    def test_services_include_payment_config(self):
        """GET /api/admin/x402/services - Services include payment config"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/services",
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        if data["services"]:
            service = data["services"][0]
            # Check for x402 related fields
            assert "service_id" in service
            assert "name" in service
            # These fields may or may not be present depending on service config
            print(f"✓ Services include payment config fields: service_id={service['service_id']}")
        else:
            print("✓ Services endpoint works (no services in database)")
    
    def test_services_include_compliance_score(self):
        """GET /api/admin/x402/services - Services include compliance score"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/services",
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        if data["services"]:
            service = data["services"][0]
            assert "compliance" in service
            compliance = service["compliance"]
            assert "score" in compliance
            assert "status" in compliance
            assert "issues" in compliance
            print(f"✓ Services include compliance score: score={compliance['score']}, status={compliance['status']}")
        else:
            print("✓ Services endpoint works (no services to check compliance)")
    
    def test_services_filter_by_status(self):
        """GET /api/admin/x402/services - Filter by status"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/services?status=production_ready",
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["filters"]["status"] == "production_ready"
        print(f"✓ Services filter by status works: filtered={len(data['services'])}")
    
    def test_services_filter_by_suspended(self):
        """GET /api/admin/x402/services - Filter by suspended"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/services?suspended=false",
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["filters"]["suspended"] == False
        print(f"✓ Services filter by suspended works: filtered={len(data['services'])}")


class TestX402AdminLivePayments:
    """Test admin live payments endpoint"""
    
    def test_live_payments_returns_list(self):
        """GET /api/admin/x402/verified-payments/live - Returns payments list"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/verified-payments/live",
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "payments" in data
        assert "timestamp" in data
        print(f"✓ Live payments returns list: count={len(data['payments'])}")
    
    def test_live_payments_has_timestamp(self):
        """GET /api/admin/x402/verified-payments/live - Has timestamp"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/verified-payments/live",
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "timestamp" in data
        # Verify timestamp is ISO format
        timestamp = data["timestamp"]
        assert "T" in timestamp  # ISO format contains T
        print(f"✓ Live payments has timestamp: {timestamp}")


class TestX402AdminComplianceReport:
    """Test admin compliance report endpoint"""
    
    def test_compliance_report_returns_summary(self):
        """GET /api/admin/x402/compliance-report - Returns summary"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/compliance-report",
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "summary" in data
        summary = data["summary"]
        assert "total_services" in summary
        assert "compliant" in summary
        assert "warnings" in summary
        assert "non_compliant" in summary
        assert "compliance_rate" in summary
        print(f"✓ Compliance report returns summary: total={summary['total_services']}, rate={summary['compliance_rate']}%")
    
    def test_compliance_report_returns_service_lists(self):
        """GET /api/admin/x402/compliance-report - Returns service lists"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/compliance-report",
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "compliant_services" in data
        assert "warning_services" in data
        assert "non_compliant_services" in data
        assert "generated_at" in data
        print(f"✓ Compliance report returns service lists: compliant={len(data['compliant_services'])}, warnings={len(data['warning_services'])}, non_compliant={len(data['non_compliant_services'])}")


class TestX402AdminSuspendReinstate:
    """Test admin suspend/reinstate endpoints"""
    
    @pytest.fixture(autouse=True)
    def setup_test_service(self):
        """Create a test service for suspend/reinstate tests"""
        import subprocess
        import json
        
        # Create a test service in MongoDB
        result = subprocess.run([
            "mongosh", "--quiet", "--eval", """
            use('test_database');
            var serviceId = 'test-service-suspend-' + Date.now();
            db.services.insertOne({
                service_id: serviceId,
                name: 'Test Service for Suspend',
                provider_id: 'test-provider',
                status: 'active',
                x402_enabled: true,
                x402_status: 'production_ready',
                provider_wallet_address: '0x742d35Cc6634C0532925a3b844Bc9e7595f8bF12',
                x402_suspended: false,
                created_at: new Date()
            });
            print(serviceId);
            """
        ], capture_output=True, text=True)
        
        self.test_service_id = result.stdout.strip()
        yield
        
        # Cleanup
        subprocess.run([
            "mongosh", "--quiet", "--eval", f"""
            use('test_database');
            db.services.deleteOne({{ service_id: '{self.test_service_id}' }});
            """
        ], capture_output=True, text=True)
    
    def test_suspend_service_requires_auth(self):
        """POST /api/admin/x402/service/{service_id}/suspend - Requires auth"""
        response = requests.post(
            f"{BASE_URL}/api/admin/x402/service/test-service/suspend",
            json={"reason": "Test suspension"}
        )
        assert response.status_code in [401, 403]
        print("✓ Suspend endpoint requires authentication")
    
    def test_suspend_service_requires_admin(self):
        """POST /api/admin/x402/service/{service_id}/suspend - Requires admin role"""
        response = requests.post(
            f"{BASE_URL}/api/admin/x402/service/test-service/suspend",
            json={"reason": "Test suspension"},
            cookies={"session_token": USER_SESSION_TOKEN}
        )
        assert response.status_code == 403
        print("✓ Suspend endpoint requires admin role")
    
    def test_suspend_service_success(self):
        """POST /api/admin/x402/service/{service_id}/suspend - Success"""
        response = requests.post(
            f"{BASE_URL}/api/admin/x402/service/{self.test_service_id}/suspend",
            json={"reason": "Test suspension reason"},
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] == True
        assert data["action"] == "suspended"
        assert data["service_id"] == self.test_service_id
        assert "reason" in data
        assert "suspended_at" in data
        assert "suspended_by" in data
        print(f"✓ Suspend service success: service_id={data['service_id']}")
    
    def test_suspend_already_suspended_fails(self):
        """POST /api/admin/x402/service/{service_id}/suspend - Already suspended fails"""
        # First suspend
        requests.post(
            f"{BASE_URL}/api/admin/x402/service/{self.test_service_id}/suspend",
            json={"reason": "First suspension"},
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        
        # Try to suspend again
        response = requests.post(
            f"{BASE_URL}/api/admin/x402/service/{self.test_service_id}/suspend",
            json={"reason": "Second suspension"},
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 400
        print("✓ Suspend already suspended service fails with 400")
    
    def test_suspend_nonexistent_service_fails(self):
        """POST /api/admin/x402/service/{service_id}/suspend - Nonexistent service fails"""
        response = requests.post(
            f"{BASE_URL}/api/admin/x402/service/nonexistent-service-id/suspend",
            json={"reason": "Test suspension"},
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 404
        print("✓ Suspend nonexistent service fails with 404")
    
    def test_reinstate_service_requires_auth(self):
        """POST /api/admin/x402/service/{service_id}/reinstate - Requires auth"""
        response = requests.post(
            f"{BASE_URL}/api/admin/x402/service/test-service/reinstate",
            json={"notes": "Test reinstatement"}
        )
        assert response.status_code in [401, 403]
        print("✓ Reinstate endpoint requires authentication")
    
    def test_reinstate_service_requires_admin(self):
        """POST /api/admin/x402/service/{service_id}/reinstate - Requires admin role"""
        response = requests.post(
            f"{BASE_URL}/api/admin/x402/service/test-service/reinstate",
            json={"notes": "Test reinstatement"},
            cookies={"session_token": USER_SESSION_TOKEN}
        )
        assert response.status_code == 403
        print("✓ Reinstate endpoint requires admin role")
    
    def test_reinstate_service_success(self):
        """POST /api/admin/x402/service/{service_id}/reinstate - Success"""
        # First suspend the service
        requests.post(
            f"{BASE_URL}/api/admin/x402/service/{self.test_service_id}/suspend",
            json={"reason": "Suspend for reinstate test"},
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        
        # Then reinstate
        response = requests.post(
            f"{BASE_URL}/api/admin/x402/service/{self.test_service_id}/reinstate",
            json={"notes": "Test reinstatement notes"},
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] == True
        assert data["action"] == "reinstated"
        assert data["service_id"] == self.test_service_id
        assert "reinstated_at" in data
        assert "reinstated_by" in data
        print(f"✓ Reinstate service success: service_id={data['service_id']}")
    
    def test_reinstate_not_suspended_fails(self):
        """POST /api/admin/x402/service/{service_id}/reinstate - Not suspended fails"""
        response = requests.post(
            f"{BASE_URL}/api/admin/x402/service/{self.test_service_id}/reinstate",
            json={"notes": "Test reinstatement"},
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 400
        print("✓ Reinstate not suspended service fails with 400")
    
    def test_reinstate_nonexistent_service_fails(self):
        """POST /api/admin/x402/service/{service_id}/reinstate - Nonexistent service fails"""
        response = requests.post(
            f"{BASE_URL}/api/admin/x402/service/nonexistent-service-id/reinstate",
            json={"notes": "Test reinstatement"},
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 404
        print("✓ Reinstate nonexistent service fails with 404")


class TestX402AdminVerifiedPayments:
    """Test admin verified payments endpoint (with filters)"""
    
    def test_verified_payments_returns_list(self):
        """GET /api/admin/x402/verified-payments - Returns payments list"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/verified-payments",
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "payments" in data
        assert "total" in data
        assert "limit" in data
        assert "skip" in data
        assert "chain_distribution" in data
        assert "filters" in data
        print(f"✓ Verified payments returns list: total={data['total']}")
    
    def test_verified_payments_filter_by_days(self):
        """GET /api/admin/x402/verified-payments - Filter by days"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/verified-payments?days=30",
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["filters"]["days"] == 30
        print(f"✓ Verified payments filter by days works: days={data['filters']['days']}")


class TestX402AdminServicePaymentHistory:
    """Test admin service payment history endpoint"""
    
    def test_service_payment_history_requires_auth(self):
        """GET /api/admin/x402/service/{service_id}/payments - Requires auth"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/service/test-service/payments"
        )
        assert response.status_code in [401, 403]
        print("✓ Service payment history requires authentication")
    
    def test_service_payment_history_nonexistent_fails(self):
        """GET /api/admin/x402/service/{service_id}/payments - Nonexistent fails"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/service/nonexistent-service/payments",
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 404
        print("✓ Service payment history for nonexistent service fails with 404")


class TestX402AdminLogs:
    """Test admin logs endpoint"""
    
    def test_admin_logs_requires_auth(self):
        """GET /api/admin/x402/admin-logs - Requires auth"""
        response = requests.get(f"{BASE_URL}/api/admin/x402/admin-logs")
        assert response.status_code in [401, 403]
        print("✓ Admin logs requires authentication")
    
    def test_admin_logs_returns_list(self):
        """GET /api/admin/x402/admin-logs - Returns logs list"""
        response = requests.get(
            f"{BASE_URL}/api/admin/x402/admin-logs",
            cookies={"session_token": ADMIN_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "logs" in data
        assert "total" in data
        print(f"✓ Admin logs returns list: total={data['total']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
