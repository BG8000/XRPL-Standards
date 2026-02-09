"""
Test suite for Admin Dashboard endpoints
Tests: /api/admin/stats, /api/admin/activity-timeline, /api/admin/top-services, 
       /api/admin/top-agents, /api/admin/system-health, /api/admin/transactions
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')
SESSION_TOKEN = "test_session_1770603846690"

@pytest.fixture
def api_client():
    """Shared requests session with auth cookie"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    session.cookies.set("session_token", SESSION_TOKEN)
    return session


class TestAdminStats:
    """Tests for /api/admin/stats endpoint"""
    
    def test_admin_stats_returns_200(self, api_client):
        """Test that admin stats endpoint returns 200"""
        response = api_client.get(f"{BASE_URL}/api/admin/stats")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    
    def test_admin_stats_structure(self, api_client):
        """Test that admin stats returns correct structure"""
        response = api_client.get(f"{BASE_URL}/api/admin/stats")
        data = response.json()
        
        # Check top-level keys
        assert "services" in data, "Missing 'services' key"
        assert "transactions" in data, "Missing 'transactions' key"
        assert "users" in data, "Missing 'users' key"
        assert "fee_percent" in data, "Missing 'fee_percent' key"
        
        # Check services structure
        assert "total" in data["services"], "Missing services.total"
        assert "active" in data["services"], "Missing services.active"
        
        # Check transactions structure
        assert "count" in data["transactions"], "Missing transactions.count"
        assert "volume" in data["transactions"], "Missing transactions.volume"
        assert "marketplace_fees" in data["transactions"], "Missing transactions.marketplace_fees"
        assert "provider_payouts" in data["transactions"], "Missing transactions.provider_payouts"
        
        # Check users structure
        assert "providers" in data["users"], "Missing users.providers"
        assert "agents" in data["users"], "Missing users.agents"
    
    def test_admin_stats_values(self, api_client):
        """Test that admin stats returns valid values"""
        response = api_client.get(f"{BASE_URL}/api/admin/stats")
        data = response.json()
        
        # Verify numeric values
        assert isinstance(data["services"]["total"], int)
        assert isinstance(data["services"]["active"], int)
        assert isinstance(data["transactions"]["count"], int)
        assert isinstance(data["transactions"]["volume"], (int, float))
        assert data["fee_percent"] == 10, "Fee percent should be 10"


class TestActivityTimeline:
    """Tests for /api/admin/activity-timeline endpoint"""
    
    def test_activity_timeline_returns_200(self, api_client):
        """Test that activity timeline endpoint returns 200"""
        response = api_client.get(f"{BASE_URL}/api/admin/activity-timeline?days=30")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    
    def test_activity_timeline_structure(self, api_client):
        """Test that activity timeline returns correct structure"""
        response = api_client.get(f"{BASE_URL}/api/admin/activity-timeline?days=30")
        data = response.json()
        
        assert "data" in data, "Missing 'data' key"
        assert "period" in data, "Missing 'period' key"
        assert isinstance(data["data"], list), "data should be a list"
    
    def test_activity_timeline_data_structure(self, api_client):
        """Test that each data point has correct structure"""
        response = api_client.get(f"{BASE_URL}/api/admin/activity-timeline?days=7")
        data = response.json()
        
        if len(data["data"]) > 0:
            item = data["data"][0]
            assert "date" in item, "Missing 'date' in data item"
            assert "transactions" in item, "Missing 'transactions' in data item"
            assert "volume" in item, "Missing 'volume' in data item"
            assert "fees" in item, "Missing 'fees' in data item"
            assert "provider_payouts" in item, "Missing 'provider_payouts' in data item"
    
    def test_activity_timeline_different_periods(self, api_client):
        """Test activity timeline with different day periods"""
        for days in [7, 14, 30, 90]:
            response = api_client.get(f"{BASE_URL}/api/admin/activity-timeline?days={days}")
            assert response.status_code == 200, f"Failed for days={days}"
            data = response.json()
            assert data["period"] == f"last_{days}_days"


class TestTopServices:
    """Tests for /api/admin/top-services endpoint"""
    
    def test_top_services_returns_200(self, api_client):
        """Test that top services endpoint returns 200"""
        response = api_client.get(f"{BASE_URL}/api/admin/top-services?limit=5")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    
    def test_top_services_structure(self, api_client):
        """Test that top services returns correct structure"""
        response = api_client.get(f"{BASE_URL}/api/admin/top-services?limit=5")
        data = response.json()
        
        assert "by_volume" in data, "Missing 'by_volume' key"
        assert isinstance(data["by_volume"], list), "by_volume should be a list"
    
    def test_top_services_item_structure(self, api_client):
        """Test that each service item has correct structure"""
        response = api_client.get(f"{BASE_URL}/api/admin/top-services?limit=5")
        data = response.json()
        
        if len(data["by_volume"]) > 0:
            item = data["by_volume"][0]
            assert "service_id" in item, "Missing 'service_id'"
            assert "name" in item, "Missing 'name'"
            assert "calls" in item, "Missing 'calls'"
            assert "volume" in item, "Missing 'volume'"
            assert "fees" in item, "Missing 'fees'"
    
    def test_top_services_sorted_by_volume(self, api_client):
        """Test that services are sorted by volume descending"""
        response = api_client.get(f"{BASE_URL}/api/admin/top-services?limit=10")
        data = response.json()
        
        volumes = [s["volume"] for s in data["by_volume"]]
        assert volumes == sorted(volumes, reverse=True), "Services should be sorted by volume descending"


class TestTopAgents:
    """Tests for /api/admin/top-agents endpoint"""
    
    def test_top_agents_returns_200(self, api_client):
        """Test that top agents endpoint returns 200"""
        response = api_client.get(f"{BASE_URL}/api/admin/top-agents?limit=5")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    
    def test_top_agents_structure(self, api_client):
        """Test that top agents returns correct structure"""
        response = api_client.get(f"{BASE_URL}/api/admin/top-agents?limit=5")
        data = response.json()
        
        assert "top_agents" in data, "Missing 'top_agents' key"
        assert isinstance(data["top_agents"], list), "top_agents should be a list"
    
    def test_top_agents_item_structure(self, api_client):
        """Test that each agent item has correct structure"""
        response = api_client.get(f"{BASE_URL}/api/admin/top-agents?limit=5")
        data = response.json()
        
        if len(data["top_agents"]) > 0:
            item = data["top_agents"][0]
            assert "agent_id" in item, "Missing 'agent_id'"
            assert "total_calls" in item, "Missing 'total_calls'"
            assert "total_spent" in item, "Missing 'total_spent'"
            assert "services_count" in item, "Missing 'services_count'"
            assert "tier" in item, "Missing 'tier'"
    
    def test_top_agents_sorted_by_spending(self, api_client):
        """Test that agents are sorted by spending descending"""
        response = api_client.get(f"{BASE_URL}/api/admin/top-agents?limit=10")
        data = response.json()
        
        spending = [a["total_spent"] for a in data["top_agents"]]
        assert spending == sorted(spending, reverse=True), "Agents should be sorted by spending descending"


class TestSystemHealth:
    """Tests for /api/admin/system-health endpoint"""
    
    def test_system_health_returns_200(self, api_client):
        """Test that system health endpoint returns 200"""
        response = api_client.get(f"{BASE_URL}/api/admin/system-health")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    
    def test_system_health_structure(self, api_client):
        """Test that system health returns correct structure"""
        response = api_client.get(f"{BASE_URL}/api/admin/system-health")
        data = response.json()
        
        assert "status" in data, "Missing 'status' key"
        assert "last_24h" in data, "Missing 'last_24h' key"
        assert "services" in data, "Missing 'services' key"
        assert "uptime" in data, "Missing 'uptime' key"
    
    def test_system_health_last_24h_structure(self, api_client):
        """Test that last_24h has correct structure"""
        response = api_client.get(f"{BASE_URL}/api/admin/system-health")
        data = response.json()
        
        last_24h = data["last_24h"]
        assert "transactions" in last_24h, "Missing 'transactions' in last_24h"
        assert "webhooks_delivered" in last_24h, "Missing 'webhooks_delivered' in last_24h"
        assert "webhooks_failed" in last_24h, "Missing 'webhooks_failed' in last_24h"
    
    def test_system_health_services_structure(self, api_client):
        """Test that services has correct structure"""
        response = api_client.get(f"{BASE_URL}/api/admin/system-health")
        data = response.json()
        
        services = data["services"]
        assert "active" in services, "Missing 'active' in services"
        assert "inactive" in services, "Missing 'inactive' in services"
        assert "health_percent" in services, "Missing 'health_percent' in services"
    
    def test_system_health_status_value(self, api_client):
        """Test that status is a valid value"""
        response = api_client.get(f"{BASE_URL}/api/admin/system-health")
        data = response.json()
        
        assert data["status"] in ["healthy", "degraded", "unhealthy"], "Invalid status value"


class TestAdminTransactions:
    """Tests for /api/admin/transactions endpoint"""
    
    def test_transactions_returns_200(self, api_client):
        """Test that transactions endpoint returns 200"""
        response = api_client.get(f"{BASE_URL}/api/admin/transactions?limit=10")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
    
    def test_transactions_structure(self, api_client):
        """Test that transactions returns correct structure"""
        response = api_client.get(f"{BASE_URL}/api/admin/transactions?limit=10")
        data = response.json()
        
        assert "transactions" in data, "Missing 'transactions' key"
        assert "total" in data, "Missing 'total' key"
        assert "limit" in data, "Missing 'limit' key"
        assert "skip" in data, "Missing 'skip' key"
    
    def test_transactions_item_structure(self, api_client):
        """Test that each transaction has correct structure"""
        response = api_client.get(f"{BASE_URL}/api/admin/transactions?limit=10")
        data = response.json()
        
        if len(data["transactions"]) > 0:
            txn = data["transactions"][0]
            assert "transaction_id" in txn, "Missing 'transaction_id'"
            assert "service_id" in txn, "Missing 'service_id'"
            assert "service_name" in txn, "Missing 'service_name'"
            assert "agent_id" in txn, "Missing 'agent_id'"
            assert "amount" in txn, "Missing 'amount'"
            assert "marketplace_fee" in txn, "Missing 'marketplace_fee'"
            assert "provider_amount" in txn, "Missing 'provider_amount'"
            assert "status" in txn, "Missing 'status'"
            assert "created_at" in txn, "Missing 'created_at'"
    
    def test_transactions_pagination(self, api_client):
        """Test that pagination works correctly"""
        response = api_client.get(f"{BASE_URL}/api/admin/transactions?limit=5&skip=0")
        data = response.json()
        
        assert data["limit"] == 5, "Limit should be 5"
        assert data["skip"] == 0, "Skip should be 0"
        assert len(data["transactions"]) <= 5, "Should return at most 5 transactions"


class TestAuthRequired:
    """Tests for authentication requirement"""
    
    def test_stats_requires_auth(self):
        """Test that stats endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/admin/stats")
        assert response.status_code == 401, "Should return 401 without auth"
    
    def test_activity_timeline_requires_auth(self):
        """Test that activity timeline endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/admin/activity-timeline")
        assert response.status_code == 401, "Should return 401 without auth"
    
    def test_top_services_requires_auth(self):
        """Test that top services endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/admin/top-services")
        assert response.status_code == 401, "Should return 401 without auth"
    
    def test_top_agents_requires_auth(self):
        """Test that top agents endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/admin/top-agents")
        assert response.status_code == 401, "Should return 401 without auth"
    
    def test_system_health_requires_auth(self):
        """Test that system health endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/admin/system-health")
        assert response.status_code == 401, "Should return 401 without auth"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
