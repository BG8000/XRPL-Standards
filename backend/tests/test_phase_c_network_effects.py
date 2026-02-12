"""
Test Phase C: CurationAgent, FederationAgent, ArbitrageAgent
and Network Effect Mechanics: Staking, Guilds, Syndication

Tests:
- Agent Economy Status API returns all 13 agents
- Staking Config API
- Staking Leaderboard APIs
- Guilds List API
- Guilds Leaderboard API
- Syndication Networks API (4 networks)
- Syndication Stats API
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')


class TestAgentEconomyPhaseC:
    """Test Agent Economy with Phase C agents (13 total)"""
    
    def test_agent_economy_status_returns_13_agents(self):
        """Verify agent economy status returns all 13 agents including Phase C"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/status")
        assert response.status_code == 200
        
        data = response.json()
        assert data.get("status") == "operational"
        assert "agents" in data
        
        agents = data["agents"]
        # Should have 13 agents total
        assert len(agents) == 13, f"Expected 13 agents, got {len(agents)}"
        
        # Verify Phase C agents are present
        agent_types = list(agents.keys())
        assert "curation" in agent_types, "Curation agent missing"
        assert "federation" in agent_types, "Federation agent missing"
        assert "arbitrage" in agent_types, "Arbitrage agent missing"
        
        # Verify all agents have status
        for agent_type, agent_data in agents.items():
            assert "status" in agent_data, f"Agent {agent_type} missing status"
    
    def test_curation_agent_details(self):
        """Test curation agent details endpoint"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/agents/curation")
        assert response.status_code == 200
        
        data = response.json()
        assert "agent" in data
        agent = data["agent"]
        assert agent.get("agent_type") == "curation"
    
    def test_federation_agent_details(self):
        """Test federation agent details endpoint"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/agents/federation")
        assert response.status_code == 200
        
        data = response.json()
        assert "agent" in data
        agent = data["agent"]
        assert agent.get("agent_type") == "federation"
    
    def test_arbitrage_agent_details(self):
        """Test arbitrage agent details endpoint"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/agents/arbitrage")
        assert response.status_code == 200
        
        data = response.json()
        assert "agent" in data
        agent = data["agent"]
        assert agent.get("agent_type") == "arbitrage"


class TestStakingAPIs:
    """Test Staking System APIs"""
    
    def test_staking_config(self):
        """Test staking config endpoint returns configuration"""
        response = requests.get(f"{BASE_URL}/api/staking/config")
        assert response.status_code == 200
        
        data = response.json()
        assert "config" in data
        config = data["config"]
        
        # Verify required config fields
        assert "min_stake" in config
        assert "reward_rate_daily" in config
        assert "lock_period_hours" in config
        assert "penalty_rate" in config
        assert "quality_threshold" in config
        
        # Verify reasonable values
        assert config["min_stake"] >= 1
        assert config["reward_rate_daily"] > 0
        assert config["lock_period_hours"] > 0
    
    def test_staking_leaderboard_stakers(self):
        """Test stakers leaderboard endpoint"""
        response = requests.get(f"{BASE_URL}/api/staking/leaderboard/stakers")
        assert response.status_code == 200
        
        data = response.json()
        assert "leaderboard" in data
        assert "total" in data
        
        # Leaderboard should be a list (may be empty initially)
        assert isinstance(data["leaderboard"], list)
    
    def test_staking_leaderboard_services(self):
        """Test most staked services leaderboard endpoint"""
        response = requests.get(f"{BASE_URL}/api/staking/leaderboard/services")
        assert response.status_code == 200
        
        data = response.json()
        assert "leaderboard" in data
        assert "total" in data
        
        # Leaderboard should be a list (may be empty initially)
        assert isinstance(data["leaderboard"], list)


class TestGuildsAPIs:
    """Test Agent Guilds APIs"""
    
    def test_guilds_list(self):
        """Test guilds list endpoint"""
        response = requests.get(f"{BASE_URL}/api/guilds/")
        assert response.status_code == 200
        
        data = response.json()
        assert "guilds" in data
        assert "total" in data
        
        # Guilds should be a list (may be empty initially)
        assert isinstance(data["guilds"], list)
    
    def test_guilds_leaderboard(self):
        """Test guilds leaderboard endpoint"""
        response = requests.get(f"{BASE_URL}/api/guilds/leaderboard")
        assert response.status_code == 200
        
        data = response.json()
        assert "leaderboard" in data
        assert "total" in data
        
        # Leaderboard should be a list (may be empty initially)
        assert isinstance(data["leaderboard"], list)
    
    def test_guilds_config(self):
        """Test guilds config endpoint"""
        response = requests.get(f"{BASE_URL}/api/guilds/config")
        assert response.status_code == 200
        
        data = response.json()
        assert "config" in data
        config = data["config"]
        
        # Verify required config fields
        assert "min_members_for_benefits" in config
        assert "max_members" in config
        assert "discount_tiers" in config


class TestSyndicationAPIs:
    """Test Cross-Network Syndication APIs"""
    
    def test_syndication_networks_returns_4(self):
        """Test syndication networks endpoint returns 4 networks"""
        response = requests.get(f"{BASE_URL}/api/syndication/networks")
        assert response.status_code == 200
        
        data = response.json()
        assert "networks" in data
        assert "total" in data
        
        networks = data["networks"]
        assert len(networks) == 4, f"Expected 4 networks, got {len(networks)}"
        
        # Verify expected networks are present
        network_ids = [n["network_id"] for n in networks]
        assert "mcp-registry" in network_ids, "MCP Registry network missing"
        assert "agent-tools-hub" in network_ids, "Agent Tools Hub network missing"
        assert "openapi-directory" in network_ids, "OpenAPI Directory network missing"
        
        # Verify network structure
        for network in networks:
            assert "network_id" in network
            assert "name" in network
            assert "type" in network
            assert "status" in network
    
    def test_syndication_stats(self):
        """Test syndication stats endpoint"""
        response = requests.get(f"{BASE_URL}/api/syndication/stats")
        assert response.status_code == 200
        
        data = response.json()
        assert "total_syndicated_services" in data
        assert "supported_networks" in data
        
        # Should have 4 supported networks
        assert data["supported_networks"] == 4
    
    def test_syndication_config(self):
        """Test syndication config endpoint"""
        response = requests.get(f"{BASE_URL}/api/syndication/config")
        assert response.status_code == 200
        
        data = response.json()
        assert "config" in data
        assert "networks" in data
        
        # Verify 4 networks in config
        assert len(data["networks"]) == 4


class TestAgentTriggerEndpoints:
    """Test Phase C agent trigger endpoints (require auth)"""
    
    def test_trigger_curation_requires_auth(self):
        """Test curation trigger requires authentication"""
        response = requests.post(f"{BASE_URL}/api/agent-economy/trigger/curation")
        assert response.status_code == 401
    
    def test_trigger_federation_requires_auth(self):
        """Test federation trigger requires authentication"""
        response = requests.post(f"{BASE_URL}/api/agent-economy/trigger/federation")
        assert response.status_code == 401
    
    def test_trigger_arbitrage_requires_auth(self):
        """Test arbitrage trigger requires authentication"""
        response = requests.post(f"{BASE_URL}/api/agent-economy/trigger/arbitrage")
        assert response.status_code == 401


class TestSchedulerConfiguration:
    """Test scheduler has Phase C agents configured"""
    
    def test_scheduler_has_phase_c_schedules(self):
        """Verify scheduler status includes Phase C agent schedules"""
        response = requests.get(f"{BASE_URL}/api/agent-economy/status")
        assert response.status_code == 200
        
        data = response.json()
        scheduler = data.get("scheduler", {})
        schedules = scheduler.get("schedules", {})
        
        # Verify Phase C agents have schedules
        assert "curation" in schedules, "Curation schedule missing"
        assert "federation" in schedules, "Federation schedule missing"
        assert "arbitrage" in schedules, "Arbitrage schedule missing"
        
        # Verify schedules are reasonable (in seconds)
        assert schedules["curation"] > 0
        assert schedules["federation"] > 0
        assert schedules["arbitrage"] > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
