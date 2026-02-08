"""
Analytics API Tests for AI Agent Marketplace
Tests all analytics endpoints for provider and platform analytics
"""
import pytest
import requests
import os
from datetime import datetime

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test session token created via mongosh
TEST_SESSION_TOKEN = "test_session_1770593956959"
TEST_USER_ID = "test-user-1770593956959"


class TestAnalyticsProviderOverview:
    """Test /api/analytics/provider/overview endpoint"""
    
    def test_overview_requires_auth(self):
        """Test that overview endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/analytics/provider/overview")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
    
    def test_overview_returns_correct_structure(self):
        """Test that overview returns correct data structure"""
        response = requests.get(
            f"{BASE_URL}/api/analytics/provider/overview",
            cookies={"session_token": TEST_SESSION_TOKEN}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        # Verify all required fields exist
        assert "total_services" in data, "Missing total_services field"
        assert "total_requests" in data, "Missing total_requests field"
        assert "total_revenue" in data, "Missing total_revenue field"
        assert "avg_price" in data, "Missing avg_price field"
        assert "active_services" in data, "Missing active_services field"
        
        # Verify data types
        assert isinstance(data["total_services"], int), "total_services should be int"
        assert isinstance(data["total_requests"], int), "total_requests should be int"
        assert isinstance(data["total_revenue"], (int, float)), "total_revenue should be numeric"
        assert isinstance(data["avg_price"], (int, float)), "avg_price should be numeric"
        assert isinstance(data["active_services"], int), "active_services should be int"


class TestAnalyticsRequestsOverTime:
    """Test /api/analytics/provider/requests-over-time endpoint"""
    
    def test_requests_over_time_requires_auth(self):
        """Test that requests-over-time endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/analytics/provider/requests-over-time")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
    
    def test_requests_over_time_default_period(self):
        """Test requests-over-time with default 30 day period"""
        response = requests.get(
            f"{BASE_URL}/api/analytics/provider/requests-over-time",
            cookies={"session_token": TEST_SESSION_TOKEN}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "data" in data, "Missing data field"
        assert "period" in data, "Missing period field"
        assert data["period"] == "last_30_days", f"Expected last_30_days, got {data['period']}"
    
    @pytest.mark.parametrize("days,expected_period", [
        (7, "last_7_days"),
        (14, "last_14_days"),
        (30, "last_30_days"),
        (90, "last_90_days"),
    ])
    def test_requests_over_time_different_periods(self, days, expected_period):
        """Test requests-over-time with different time periods"""
        response = requests.get(
            f"{BASE_URL}/api/analytics/provider/requests-over-time?days={days}",
            cookies={"session_token": TEST_SESSION_TOKEN}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["period"] == expected_period, f"Expected {expected_period}, got {data['period']}"
        
        # Verify data array length is approximately correct (days + 1)
        assert len(data["data"]) >= days, f"Expected at least {days} data points, got {len(data['data'])}"
    
    def test_requests_over_time_data_structure(self):
        """Test that each data point has correct structure"""
        response = requests.get(
            f"{BASE_URL}/api/analytics/provider/requests-over-time?days=7",
            cookies={"session_token": TEST_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        if data["data"]:
            for point in data["data"]:
                assert "date" in point, "Missing date field in data point"
                assert "requests" in point, "Missing requests field in data point"
                assert "revenue" in point, "Missing revenue field in data point"


class TestAnalyticsTopServices:
    """Test /api/analytics/provider/top-services endpoint"""
    
    def test_top_services_requires_auth(self):
        """Test that top-services endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/analytics/provider/top-services")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
    
    def test_top_services_returns_correct_structure(self):
        """Test that top-services returns correct data structure"""
        response = requests.get(
            f"{BASE_URL}/api/analytics/provider/top-services?limit=5",
            cookies={"session_token": TEST_SESSION_TOKEN}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "by_requests" in data, "Missing by_requests field"
        assert "by_revenue" in data, "Missing by_revenue field"
        assert isinstance(data["by_requests"], list), "by_requests should be a list"
        assert isinstance(data["by_revenue"], list), "by_revenue should be a list"
    
    def test_top_services_item_structure(self):
        """Test that each service item has correct structure"""
        response = requests.get(
            f"{BASE_URL}/api/analytics/provider/top-services?limit=5",
            cookies={"session_token": TEST_SESSION_TOKEN}
        )
        assert response.status_code == 200
        
        data = response.json()
        for service in data["by_requests"]:
            assert "name" in service, "Missing name field"
            assert "service_id" in service, "Missing service_id field"
            assert "value" in service, "Missing value field"
            assert "category" in service, "Missing category field"


class TestAnalyticsAgents:
    """Test /api/analytics/provider/agents endpoint"""
    
    def test_agents_requires_auth(self):
        """Test that agents endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/analytics/provider/agents")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
    
    def test_agents_returns_correct_structure(self):
        """Test that agents endpoint returns correct data structure"""
        response = requests.get(
            f"{BASE_URL}/api/analytics/provider/agents?limit=5",
            cookies={"session_token": TEST_SESSION_TOKEN}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "top_agents" in data, "Missing top_agents field"
        assert "total_unique_agents" in data, "Missing total_unique_agents field"
        assert isinstance(data["top_agents"], list), "top_agents should be a list"
        assert isinstance(data["total_unique_agents"], int), "total_unique_agents should be int"


class TestAnalyticsPlatformOverview:
    """Test /api/analytics/platform/overview endpoint"""
    
    def test_platform_overview_requires_auth(self):
        """Test that platform overview endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/analytics/platform/overview")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
    
    def test_platform_overview_returns_correct_structure(self):
        """Test that platform overview returns correct data structure"""
        response = requests.get(
            f"{BASE_URL}/api/analytics/platform/overview",
            cookies={"session_token": TEST_SESSION_TOKEN}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "services" in data, "Missing services field"
        assert "users" in data, "Missing users field"
        assert "transactions" in data, "Missing transactions field"
        assert "revenue" in data, "Missing revenue field"
        
        # Verify nested structure
        assert "total" in data["services"], "Missing services.total"
        assert "active" in data["services"], "Missing services.active"
        assert "providers" in data["users"], "Missing users.providers"
        assert "agents" in data["users"], "Missing users.agents"


class TestAnalyticsServiceDetail:
    """Test /api/analytics/provider/service/{service_id} endpoint"""
    
    def test_service_analytics_requires_auth(self):
        """Test that service analytics endpoint requires authentication"""
        response = requests.get(f"{BASE_URL}/api/analytics/provider/service/svc_test123")
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
    
    def test_service_analytics_not_found(self):
        """Test that non-existent service returns 404"""
        response = requests.get(
            f"{BASE_URL}/api/analytics/provider/service/svc_nonexistent",
            cookies={"session_token": TEST_SESSION_TOKEN}
        )
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
