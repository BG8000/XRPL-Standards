"""
Test suite for x402 Ecosystem and MCP Registry endpoints
Tests the following features:
- x402 ecosystem tools (clients, servers, wallets, analytics)
- x402 supported networks
- x402 trending services
- MCP registry servers (50+ mock servers)
- MCP registry categories
- MCP registry popular imports
- MCP registry search
"""
import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')


class TestX402EcosystemTools:
    """Tests for GET /api/x402/ecosystem/tools"""
    
    def test_ecosystem_tools_returns_200(self):
        """Verify endpoint returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/x402/ecosystem/tools")
        assert response.status_code == 200
    
    def test_ecosystem_tools_has_ecosystem_object(self):
        """Verify response contains ecosystem object with categories"""
        response = requests.get(f"{BASE_URL}/api/x402/ecosystem/tools")
        data = response.json()
        
        assert "ecosystem" in data
        assert isinstance(data["ecosystem"], dict)
        
        # Verify all 4 categories exist
        ecosystem = data["ecosystem"]
        assert "clients" in ecosystem
        assert "servers" in ecosystem
        assert "wallets" in ecosystem
        assert "analytics" in ecosystem
    
    def test_ecosystem_clients_has_4_sdks(self):
        """Verify clients category has 4 SDKs (js, py, go, rust)"""
        response = requests.get(f"{BASE_URL}/api/x402/ecosystem/tools")
        data = response.json()
        
        clients = data["ecosystem"]["clients"]
        assert len(clients) == 4
        
        client_names = [c["name"] for c in clients]
        assert "x402-js" in client_names
        assert "x402-py" in client_names
        assert "x402-go" in client_names
        assert "x402-rust" in client_names
    
    def test_ecosystem_servers_has_3_middleware(self):
        """Verify servers category has 3 middleware options"""
        response = requests.get(f"{BASE_URL}/api/x402/ecosystem/tools")
        data = response.json()
        
        servers = data["ecosystem"]["servers"]
        assert len(servers) == 3
        
        server_names = [s["name"] for s in servers]
        assert "x402-middleware" in server_names
        assert "x402-fastapi" in server_names
        assert "x402-proxy" in server_names
    
    def test_ecosystem_wallets_has_3_wallets(self):
        """Verify wallets category has 3 wallets (Coinbase, MetaMask, Rainbow)"""
        response = requests.get(f"{BASE_URL}/api/x402/ecosystem/tools")
        data = response.json()
        
        wallets = data["ecosystem"]["wallets"]
        assert len(wallets) == 3
        
        wallet_names = [w["name"] for w in wallets]
        assert "Coinbase Wallet" in wallet_names
        assert "MetaMask" in wallet_names
        assert "Rainbow" in wallet_names
    
    def test_ecosystem_total_tools_count(self):
        """Verify total_tools count is correct"""
        response = requests.get(f"{BASE_URL}/api/x402/ecosystem/tools")
        data = response.json()
        
        assert "total_tools" in data
        assert data["total_tools"] == 12  # 4 clients + 3 servers + 3 wallets + 2 analytics


class TestX402Networks:
    """Tests for GET /api/x402/ecosystem/networks"""
    
    def test_networks_returns_200(self):
        """Verify endpoint returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/x402/ecosystem/networks")
        assert response.status_code == 200
    
    def test_networks_returns_6_networks(self):
        """Verify response contains 6 supported networks"""
        response = requests.get(f"{BASE_URL}/api/x402/ecosystem/networks")
        data = response.json()
        
        assert "networks" in data
        assert isinstance(data["networks"], list)
        assert len(data["networks"]) == 6
        assert data["total"] == 6
    
    def test_networks_have_required_fields(self):
        """Verify each network has required fields"""
        response = requests.get(f"{BASE_URL}/api/x402/ecosystem/networks")
        data = response.json()
        
        for network in data["networks"]:
            assert "id" in network
            assert "name" in network
            assert "chain_id" in network
            assert "currency" in network
            assert "status" in network
    
    def test_networks_include_expected_chains(self):
        """Verify expected networks are present"""
        response = requests.get(f"{BASE_URL}/api/x402/ecosystem/networks")
        data = response.json()
        
        network_ids = [n["id"] for n in data["networks"]]
        assert "base-mainnet" in network_ids
        assert "ethereum" in network_ids
        assert "polygon" in network_ids
        assert "arbitrum" in network_ids
        assert "optimism" in network_ids
        assert "base-sepolia" in network_ids
    
    def test_active_networks_filter(self):
        """Verify active_networks only contains active status networks"""
        response = requests.get(f"{BASE_URL}/api/x402/ecosystem/networks")
        data = response.json()
        
        assert "active_networks" in data
        for network in data["active_networks"]:
            assert network["status"] == "active"


class TestX402Trending:
    """Tests for GET /api/x402/scan/trending"""
    
    def test_trending_returns_200(self):
        """Verify endpoint returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/x402/scan/trending")
        assert response.status_code == 200
    
    def test_trending_returns_5_services(self):
        """Verify response contains 5 trending services (mock data)"""
        response = requests.get(f"{BASE_URL}/api/x402/scan/trending")
        data = response.json()
        
        assert "trending" in data
        assert isinstance(data["trending"], list)
        assert len(data["trending"]) == 5
    
    def test_trending_has_rank_field(self):
        """Verify trending items use 'rank' field (not 'trending_rank')"""
        response = requests.get(f"{BASE_URL}/api/x402/scan/trending")
        data = response.json()
        
        for item in data["trending"]:
            assert "rank" in item
            assert "trending_rank" not in item  # Should NOT have old field name
    
    def test_trending_items_have_required_fields(self):
        """Verify each trending item has required fields"""
        response = requests.get(f"{BASE_URL}/api/x402/scan/trending")
        data = response.json()
        
        for item in data["trending"]:
            assert "rank" in item
            assert "service_id" in item
            assert "name" in item
            assert "transactions_24h" in item
            assert "volume_24h" in item
            assert "unique_agents" in item
    
    def test_trending_ranks_are_sequential(self):
        """Verify ranks are 1-5 in order"""
        response = requests.get(f"{BASE_URL}/api/x402/scan/trending")
        data = response.json()
        
        ranks = [item["rank"] for item in data["trending"]]
        assert ranks == [1, 2, 3, 4, 5]
    
    def test_trending_has_period_and_timestamp(self):
        """Verify response includes period and timestamp"""
        response = requests.get(f"{BASE_URL}/api/x402/scan/trending")
        data = response.json()
        
        assert "period" in data
        assert data["period"] == "24h"
        assert "timestamp" in data


class TestX402Registry:
    """Tests for GET /api/x402/registry"""
    
    def test_registry_returns_200(self):
        """Verify endpoint returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/x402/registry")
        assert response.status_code == 200
    
    def test_registry_returns_services_array(self):
        """Verify response contains services array"""
        response = requests.get(f"{BASE_URL}/api/x402/registry")
        data = response.json()
        
        assert "services" in data
        assert isinstance(data["services"], list)
        assert "total" in data


class TestMCPRegistryServers:
    """Tests for GET /api/mcp-registry/servers"""
    
    def test_servers_returns_200(self):
        """Verify endpoint returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/servers")
        assert response.status_code == 200
    
    def test_servers_returns_50_plus_servers(self):
        """Verify response contains 50+ MCP servers"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/servers")
        data = response.json()
        
        assert "servers" in data
        assert isinstance(data["servers"], list)
        assert len(data["servers"]) >= 50
        assert data["total"] >= 50
    
    def test_servers_have_required_fields(self):
        """Verify each server has required fields"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/servers")
        data = response.json()
        
        for server in data["servers"][:10]:  # Check first 10
            assert "name" in server
            assert "description" in server
    
    def test_servers_include_anthropic_servers(self):
        """Verify Anthropic official servers are present"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/servers")
        data = response.json()
        
        server_names = [s["name"] for s in data["servers"]]
        assert "filesystem" in server_names
        assert "github" in server_names
        assert "postgres" in server_names
        assert "slack" in server_names
        assert "memory" in server_names
    
    def test_servers_have_categories(self):
        """Verify servers have category field"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/servers")
        data = response.json()
        
        assert "categories" in data
        assert isinstance(data["categories"], list)
        
        # Check some servers have categories
        servers_with_category = [s for s in data["servers"] if s.get("category")]
        assert len(servers_with_category) > 0


class TestMCPRegistryCategories:
    """Tests for GET /api/mcp-registry/categories"""
    
    def test_categories_returns_200(self):
        """Verify endpoint returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/categories")
        assert response.status_code == 200
    
    def test_categories_returns_list(self):
        """Verify response contains categories list"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/categories")
        data = response.json()
        
        assert "categories" in data
        assert isinstance(data["categories"], list)
        assert len(data["categories"]) > 0
    
    def test_categories_have_name_and_count(self):
        """Verify each category has name and count"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/categories")
        data = response.json()
        
        for category in data["categories"]:
            assert "name" in category
            assert "count" in category
            assert isinstance(category["count"], int)


class TestMCPRegistryPopularImports:
    """Tests for GET /api/mcp-registry/popular-imports"""
    
    def test_popular_imports_returns_200(self):
        """Verify endpoint returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/popular-imports")
        assert response.status_code == 200
    
    def test_popular_imports_returns_10_items(self):
        """Verify response contains 10 popular imports"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/popular-imports")
        data = response.json()
        
        assert "popular_imports" in data
        assert isinstance(data["popular_imports"], list)
        assert len(data["popular_imports"]) == 10
    
    def test_popular_imports_have_required_fields(self):
        """Verify each import has required fields"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/popular-imports")
        data = response.json()
        
        for item in data["popular_imports"]:
            assert "server_name" in item
            assert "import_count" in item
            assert "tier" in item
    
    def test_popular_imports_have_tier_counts(self):
        """Verify response includes tier counts"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/popular-imports")
        data = response.json()
        
        assert "tier_counts" in data
        assert "frequently_imported" in data["tier_counts"]
        assert "popular" in data["tier_counts"]
        assert "trending" in data["tier_counts"]


class TestMCPRegistrySearch:
    """Tests for GET /api/mcp-registry/search"""
    
    def test_search_returns_200(self):
        """Verify endpoint returns 200 status"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/search?query=github")
        assert response.status_code == 200
    
    def test_search_finds_github_server(self):
        """Verify search finds github server"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/search?query=github")
        data = response.json()
        
        assert "results" in data
        assert len(data["results"]) >= 1
        
        result_names = [r["name"] for r in data["results"]]
        assert "github" in result_names
    
    def test_search_returns_query_in_response(self):
        """Verify response includes the query"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/search?query=github")
        data = response.json()
        
        assert "query" in data
        assert data["query"] == "github"
    
    def test_search_empty_query_returns_all(self):
        """Verify empty query returns all servers"""
        response = requests.get(f"{BASE_URL}/api/mcp-registry/search?query=")
        data = response.json()
        
        assert "results" in data
        assert len(data["results"]) >= 50


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
