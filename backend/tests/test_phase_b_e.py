"""
Test Phase B (Quality Agents) and Phase E (Advanced Mechanics) APIs

Phase B Agents:
- QualityAuditAgent - Tests service output accuracy and quality
- TestSuiteAgent - Runs regression tests and awards reliability badges
- UsageAnalyticsAgent - Tracks trends and provides data insights

Phase E Features:
- Agent Reputation System - Portable reputation scores
- Bounty System - Providers post bounties for agent achievements
- Time-Limited Promotions - "Happy Hour" discounts
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL').rstrip('/')


class TestAgentEconomyStatus:
    """Test Agent Economy Status API - Verify all 10 agents are present"""
    
    def test_status_returns_operational(self):
        """GET /api/agent-economy/status returns operational status"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/status")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "operational"
    
    def test_status_includes_all_10_agents(self):
        """GET /api/agent-economy/status includes all 10 agents"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/status")
        assert response.status_code == 200
        data = response.json()
        
        agents = data.get("agents", {})
        assert len(agents) == 10, f"Expected 10 agents, got {len(agents)}"
        
        expected_agents = [
            "discovery", "health_check", "workflow",
            "recommendation", "benchmark", "onboarding", "documentation",
            "quality_audit", "test_suite", "usage_analytics"
        ]
        for agent_type in expected_agents:
            assert agent_type in agents, f"Missing agent: {agent_type}"
    
    def test_status_includes_phase_b_agents(self):
        """GET /api/agent-economy/status includes Phase B agents"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/status")
        assert response.status_code == 200
        data = response.json()
        
        agents = data.get("agents", {})
        
        # Phase B agents
        assert "quality_audit" in agents
        assert "test_suite" in agents
        assert "usage_analytics" in agents
        
        # Verify they have correct structure
        for agent_type in ["quality_audit", "test_suite", "usage_analytics"]:
            agent = agents[agent_type]
            assert "agent_id" in agent
            assert "agent_name" in agent
            assert "status" in agent
            assert agent["status"] == "active"


class TestQualityAuditAgent:
    """Test Quality Audit Agent API"""
    
    def test_get_quality_audit_agent_details(self):
        """GET /api/agent-economy/agents/quality_audit returns agent details"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/agents/quality_audit")
        assert response.status_code == 200
        data = response.json()
        
        assert "agent" in data
        agent = data["agent"]
        assert agent["agent_type"] == "quality_audit"
        assert agent["agent_name"] == "Quality Audit Agent"
        assert agent["status"] == "active"
    
    def test_quality_audit_agent_has_recent_actions(self):
        """GET /api/agent-economy/agents/quality_audit includes recent actions"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/agents/quality_audit")
        assert response.status_code == 200
        data = response.json()
        
        assert "recent_actions" in data
        # Agent should have run at least once
        if len(data["recent_actions"]) > 0:
            action = data["recent_actions"][0]
            assert "action_type" in action
            assert action["action_type"] == "quality_audit_cycle"


class TestTestSuiteAgent:
    """Test Test Suite Agent API"""
    
    def test_get_test_suite_agent_details(self):
        """GET /api/agent-economy/agents/test_suite returns agent details"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/agents/test_suite")
        assert response.status_code == 200
        data = response.json()
        
        assert "agent" in data
        agent = data["agent"]
        assert agent["agent_type"] == "test_suite"
        assert agent["agent_name"] == "Test Suite Agent"
        assert agent["status"] == "active"
    
    def test_test_suite_agent_has_recent_actions(self):
        """GET /api/agent-economy/agents/test_suite includes recent actions"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/agents/test_suite")
        assert response.status_code == 200
        data = response.json()
        
        assert "recent_actions" in data
        if len(data["recent_actions"]) > 0:
            action = data["recent_actions"][0]
            assert "action_type" in action
            assert action["action_type"] == "test_suite_cycle"


class TestUsageAnalyticsAgent:
    """Test Usage Analytics Agent API"""
    
    def test_get_usage_analytics_agent_details(self):
        """GET /api/agent-economy/agents/usage_analytics returns agent details"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/agents/usage_analytics")
        assert response.status_code == 200
        data = response.json()
        
        assert "agent" in data
        agent = data["agent"]
        assert agent["agent_type"] == "usage_analytics"
        assert agent["agent_name"] == "Usage Analytics Agent"
        assert agent["status"] == "active"
    
    def test_usage_analytics_agent_has_recent_actions(self):
        """GET /api/agent-economy/agents/usage_analytics includes recent actions"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/agents/usage_analytics")
        assert response.status_code == 200
        data = response.json()
        
        assert "recent_actions" in data
        if len(data["recent_actions"]) > 0:
            action = data["recent_actions"][0]
            assert "action_type" in action
            assert action["action_type"] == "analytics_cycle"


class TestAdvancedMechanicsBounties:
    """Test Bounty System API (Phase E)"""
    
    def test_list_bounties_returns_array(self):
        """GET /api/advanced/bounties returns bounties array"""
        response = requests.get(f"{BASE_URL}/api/advanced/bounties")
        assert response.status_code == 200
        data = response.json()
        
        assert "bounties" in data
        assert isinstance(data["bounties"], list)
        assert "total" in data
    
    def test_list_bounties_with_status_filter(self):
        """GET /api/advanced/bounties supports status filter"""
        response = requests.get(f"{BASE_URL}/api/advanced/bounties?status=active")
        assert response.status_code == 200
        data = response.json()
        assert "bounties" in data
        
        response = requests.get(f"{BASE_URL}/api/advanced/bounties?status=completed")
        assert response.status_code == 200
        
        response = requests.get(f"{BASE_URL}/api/advanced/bounties?status=all")
        assert response.status_code == 200
    
    def test_get_bounty_not_found(self):
        """GET /api/advanced/bounties/{id} returns 404 for invalid ID"""
        response = requests.get(f"{BASE_URL}/api/advanced/bounties/invalid_bounty_id")
        assert response.status_code == 404


class TestAdvancedMechanicsPromotions:
    """Test Promotions System API (Phase E)"""
    
    def test_list_promotions_returns_array(self):
        """GET /api/advanced/promotions returns promotions array"""
        response = requests.get(f"{BASE_URL}/api/advanced/promotions")
        assert response.status_code == 200
        data = response.json()
        
        assert "promotions" in data
        assert isinstance(data["promotions"], list)
        assert "total" in data
    
    def test_list_promotions_with_active_filter(self):
        """GET /api/advanced/promotions supports active_only filter"""
        response = requests.get(f"{BASE_URL}/api/advanced/promotions?active_only=true")
        assert response.status_code == 200
        data = response.json()
        assert "promotions" in data
        
        response = requests.get(f"{BASE_URL}/api/advanced/promotions?active_only=false")
        assert response.status_code == 200


class TestAdvancedMechanicsReputation:
    """Test Reputation System API (Phase E)"""
    
    def test_reputation_leaderboard_returns_array(self):
        """GET /api/advanced/reputation/leaderboard returns leaderboard array"""
        response = requests.get(f"{BASE_URL}/api/advanced/reputation/leaderboard")
        assert response.status_code == 200
        data = response.json()
        
        assert "leaderboard" in data
        assert isinstance(data["leaderboard"], list)
        assert "total" in data
    
    def test_reputation_leaderboard_with_limit(self):
        """GET /api/advanced/reputation/leaderboard supports limit parameter"""
        response = requests.get(f"{BASE_URL}/api/advanced/reputation/leaderboard?limit=5")
        assert response.status_code == 200
        data = response.json()
        assert "leaderboard" in data
    
    def test_agent_reputation_returns_score(self):
        """GET /api/advanced/reputation/agent/{id} returns reputation data"""
        # Test with a sample agent ID
        response = requests.get(f"{BASE_URL}/api/advanced/reputation/agent/test_agent_123")
        assert response.status_code == 200
        data = response.json()
        
        # Should return reputation structure even for new agents
        assert "agent_id" in data
        assert "reputation_score" in data
        assert "tier" in data
        assert "components" in data


class TestTriggerEndpoints:
    """Test trigger endpoints exist (require auth)"""
    
    def test_trigger_quality_audit_requires_auth(self):
        """POST /api/agent-economy/trigger/quality-audit requires authentication"""
        response = requests.post(f"{BASE_URL}/api/agent-economy/trigger/quality-audit")
        # Should return 401 without auth
        assert response.status_code == 401
    
    def test_trigger_test_suite_requires_auth(self):
        """POST /api/agent-economy/trigger/test-suite requires authentication"""
        response = requests.post(f"{BASE_URL}/api/agent-economy/trigger/test-suite")
        assert response.status_code == 401
    
    def test_trigger_usage_analytics_requires_auth(self):
        """POST /api/agent-economy/trigger/usage-analytics requires authentication"""
        response = requests.post(f"{BASE_URL}/api/agent-economy/trigger/usage-analytics")
        assert response.status_code == 401


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
