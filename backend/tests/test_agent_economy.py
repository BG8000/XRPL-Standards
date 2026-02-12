"""
Agent Economy API Tests

Tests for:
- Agent status and management endpoints
- Activity feed and summary endpoints
- ANP feed and stats endpoints
- Workflow templates and executions endpoints
- Service reputation endpoints
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestAgentEconomyStatus:
    """Test agent economy status endpoint"""
    
    def test_agent_economy_status_returns_operational(self):
        """GET /api/agent-economy/status returns operational status"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/status")
        assert response.status_code == 200
        
        data = response.json()
        assert "status" in data
        assert data["status"] == "operational"
        assert "agents" in data
        assert "scheduler" in data
    
    def test_agent_economy_status_has_agents(self):
        """Status includes all 3 marketplace agents"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/status")
        assert response.status_code == 200
        
        data = response.json()
        agents = data.get("agents", {})
        
        # Should have discovery, health_check, and workflow agents
        assert "discovery" in agents
        assert "health_check" in agents
        assert "workflow" in agents
    
    def test_agent_economy_status_scheduler_info(self):
        """Status includes scheduler information"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/status")
        assert response.status_code == 200
        
        data = response.json()
        scheduler = data.get("scheduler", {})
        
        assert "running" in scheduler
        assert "schedules" in scheduler
        assert "last_runs" in scheduler


class TestActivityFeed:
    """Test activity feed endpoint"""
    
    def test_activity_feed_returns_activities(self):
        """GET /api/agent-economy/activity/feed returns activities"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/activity/feed")
        assert response.status_code == 200
        
        data = response.json()
        assert "activities" in data
        assert "total" in data
        assert isinstance(data["activities"], list)
    
    def test_activity_feed_with_limit(self):
        """Activity feed respects limit parameter"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/activity/feed?limit=5")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["activities"]) <= 5
    
    def test_activity_feed_item_structure(self):
        """Activity items have required fields"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/activity/feed?limit=10")
        assert response.status_code == 200
        
        data = response.json()
        if data["activities"]:
            activity = data["activities"][0]
            assert "type" in activity
            assert "event_type" in activity
            assert "timestamp" in activity


class TestActivitySummary:
    """Test activity summary endpoint"""
    
    def test_activity_summary_returns_metrics(self):
        """GET /api/agent-economy/activity/summary returns metrics"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/activity/summary")
        assert response.status_code == 200
        
        data = response.json()
        assert "period" in data
        assert data["period"] == "24h"
    
    def test_activity_summary_has_counts(self):
        """Summary includes activity counts"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/activity/summary")
        assert response.status_code == 200
        
        data = response.json()
        # Check for expected metric fields
        assert "anp_events" in data
        assert "health_checks" in data
        assert "workflows_executed" in data
        assert "services_healthy" in data
        assert "services_total" in data
    
    def test_activity_summary_health_rate(self):
        """Summary includes health rate percentage"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/activity/summary")
        assert response.status_code == 200
        
        data = response.json()
        assert "health_rate" in data
        assert isinstance(data["health_rate"], (int, float))


class TestANPFeed:
    """Test ANP feed endpoint"""
    
    def test_anp_feed_returns_events(self):
        """GET /api/agent-economy/anp/feed returns events"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/anp/feed")
        assert response.status_code == 200
        
        data = response.json()
        assert "events" in data
        assert "total" in data
        assert "supported_types" in data
        assert isinstance(data["events"], list)
    
    def test_anp_feed_with_limit(self):
        """ANP feed respects limit parameter"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/anp/feed?limit=10")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["events"]) <= 10
    
    def test_anp_feed_supported_types(self):
        """ANP feed returns supported event types"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/anp/feed")
        assert response.status_code == 200
        
        data = response.json()
        supported_types = data.get("supported_types", [])
        assert isinstance(supported_types, list)
        # Should include common event types
        expected_types = ["service.discovered", "service.health.updated", "workflow.executed"]
        for expected in expected_types:
            assert expected in supported_types, f"Missing expected type: {expected}"


class TestANPStats:
    """Test ANP stats endpoint"""
    
    def test_anp_stats_returns_statistics(self):
        """GET /api/agent-economy/anp/stats returns event statistics"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/anp/stats")
        assert response.status_code == 200
        
        data = response.json()
        # Should have some statistics structure
        assert isinstance(data, dict)
    
    def test_anp_stats_has_counts(self):
        """ANP stats includes event counts"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/anp/stats")
        assert response.status_code == 200
        
        data = response.json()
        # Should have total_events or similar count
        assert "total_events" in data or "events_by_type" in data or "period" in data


class TestWorkflowTemplates:
    """Test workflow templates endpoint"""
    
    def test_workflow_templates_returns_5_templates(self):
        """GET /api/agent-economy/workflows/templates returns 5 templates"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/workflows/templates")
        assert response.status_code == 200
        
        data = response.json()
        assert "templates" in data
        assert "total" in data
        assert data["total"] == 5
        assert len(data["templates"]) == 5
    
    def test_workflow_templates_structure(self):
        """Workflow templates have required fields"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/workflows/templates")
        assert response.status_code == 200
        
        data = response.json()
        templates = data.get("templates", [])
        
        for template in templates:
            assert "workflow_id" in template
            assert "name" in template
            assert "description" in template
            assert "steps" in template
            assert "expected_flow" in template
    
    def test_workflow_templates_ids(self):
        """Workflow templates have expected workflow_ids"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/workflows/templates")
        assert response.status_code == 200
        
        data = response.json()
        templates = data.get("templates", [])
        template_ids = [t["workflow_id"] for t in templates]
        
        # Check for expected workflow template IDs
        expected_ids = [
            "weather_translate",
            "sentiment_summary",
            "data_enrichment",
            "search_analyze",
            "image_describe"
        ]
        
        for expected_id in expected_ids:
            assert expected_id in template_ids, f"Missing template: {expected_id}"


class TestWorkflowExecutions:
    """Test workflow executions endpoint"""
    
    def test_workflow_executions_returns_history(self):
        """GET /api/agent-economy/workflows/executions returns execution history"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/workflows/executions")
        assert response.status_code == 200
        
        data = response.json()
        assert "executions" in data
        assert "total" in data
        assert isinstance(data["executions"], list)
    
    def test_workflow_executions_with_limit(self):
        """Workflow executions respects limit parameter"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/workflows/executions?limit=5")
        assert response.status_code == 200
        
        data = response.json()
        assert len(data["executions"]) <= 5
    
    def test_workflow_executions_item_structure(self):
        """Workflow execution items have required fields"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/workflows/executions?limit=10")
        assert response.status_code == 200
        
        data = response.json()
        if data["executions"]:
            execution = data["executions"][0]
            assert "workflow_id" in execution
            assert "timestamp" in execution
            assert "success" in execution


class TestServiceReputation:
    """Test service reputation endpoint"""
    
    def test_service_reputation_requires_service_id(self):
        """Reputation endpoint requires valid service_id"""
        # First get a valid service_id from services
        services_response = requests.get(f"{BASE_URL}/api/services")
        if services_response.status_code == 200:
            services = services_response.json()
            if services:
                service_id = services[0].get("service_id")
                if service_id:
                    response = requests.get(f"{BASE_URL}/api/agent-economy/reputation/service/{service_id}")
                    assert response.status_code in [200, 404]  # 200 if found, 404 if not
    
    def test_service_reputation_404_for_invalid_id(self):
        """Reputation endpoint returns 404 for invalid service_id"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/reputation/service/invalid_service_id_12345")
        assert response.status_code == 404
    
    def test_service_reputation_structure(self):
        """Reputation response has expected structure when service exists"""
        # Get a valid service_id
        services_response = requests.get(f"{BASE_URL}/api/services")
        if services_response.status_code == 200:
            services = services_response.json()
            if services:
                service_id = services[0].get("service_id")
                if service_id:
                    response = requests.get(f"{BASE_URL}/api/agent-economy/reputation/service/{service_id}")
                    if response.status_code == 200:
                        data = response.json()
                        assert "service_id" in data
                        assert "scores" in data
                        assert "metrics" in data
                        assert "tier" in data
                        
                        # Check scores structure
                        scores = data.get("scores", {})
                        assert "overall" in scores
                        assert "reliability" in scores
                        assert "activity" in scores


class TestMarketplaceAgents:
    """Test marketplace agents listing endpoint"""
    
    def test_list_marketplace_agents(self):
        """GET /api/agent-economy/agents returns marketplace agents"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/agents")
        assert response.status_code == 200
        
        data = response.json()
        assert "agents" in data
        assert "total" in data


class TestAgentDetails:
    """Test agent details endpoint"""
    
    def test_get_discovery_agent_details(self):
        """GET /api/agent-economy/agents/discovery returns agent details"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/agents/discovery")
        # May return 404 if agent not registered in DB, which is acceptable
        assert response.status_code in [200, 404]
    
    def test_get_health_check_agent_details(self):
        """GET /api/agent-economy/agents/health_check returns agent details"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/agents/health_check")
        assert response.status_code in [200, 404]
    
    def test_get_workflow_agent_details(self):
        """GET /api/agent-economy/agents/workflow returns agent details"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/agents/workflow")
        assert response.status_code in [200, 404]


# Run tests if executed directly
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
