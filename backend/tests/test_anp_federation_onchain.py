"""
Test Suite for ANP Federation and On-Chain Payments Endpoints

Tests:
1. ANP Federation - Network info, peers, discovery, stats, outbound services
2. ANP Federation - Reputation export and verify
3. On-Chain Payments - Config, status, stats, balance
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')


class TestANPFederationNetwork:
    """ANP Federation Network endpoints tests"""
    
    def test_network_info(self):
        """Test GET /api/anp/federation/network/info"""
        response = requests.get(f"{BASE_URL}/api/anp/federation/network/info")
        assert response.status_code == 200
        
        data = response.json()
        # Verify required fields
        assert "network_id" in data
        assert "network_name" in data
        assert "protocol_version" in data
        assert "capabilities" in data
        assert "endpoints" in data
        assert "stats" in data
        assert "trust_requirements" in data
        
        # Verify network_id matches expected
        assert data["network_id"] == "nexus-primary"
        assert data["network_name"] == "NEXUS AI Agent Marketplace"
        
        # Verify capabilities
        assert "service_discovery" in data["capabilities"]
        assert "inbound_federation" in data["capabilities"]
        assert "outbound_federation" in data["capabilities"]
        assert "reputation_portability" in data["capabilities"]
        
        # Verify stats structure
        assert "total_services" in data["stats"]
        assert "healthy_services" in data["stats"]
        assert "federated_services" in data["stats"]
        assert "peer_networks" in data["stats"]
        
        print(f"SUCCESS: Network info returned - {data['network_name']}")
    
    def test_network_peers(self):
        """Test GET /api/anp/federation/network/peers"""
        response = requests.get(f"{BASE_URL}/api/anp/federation/network/peers")
        assert response.status_code == 200
        
        data = response.json()
        # Verify required fields
        assert "peers" in data
        assert "total" in data
        assert "local_network" in data
        
        # Verify local_network matches
        assert data["local_network"] == "nexus-primary"
        
        # Peers should be a list
        assert isinstance(data["peers"], list)
        assert data["total"] == len(data["peers"])
        
        print(f"SUCCESS: Network peers returned - {data['total']} peers")


class TestANPFederationDiscovery:
    """ANP Federation Discovery endpoints tests"""
    
    def test_cross_network_discovery(self):
        """Test POST /api/anp/federation/discover"""
        response = requests.post(
            f"{BASE_URL}/api/anp/federation/discover",
            json={"query": "test", "limit": 10}
        )
        assert response.status_code == 200
        
        data = response.json()
        # Verify required fields
        assert "results" in data
        assert "total" in data
        assert "sources" in data
        assert "query" in data
        
        # Verify sources structure
        assert "local" in data["sources"]
        assert "federated_cached" in data["sources"]
        assert "federated_live" in data["sources"]
        
        # Verify query echo
        assert data["query"]["text"] == "test"
        
        print(f"SUCCESS: Discovery returned {data['total']} results")
    
    def test_cross_network_discovery_with_category(self):
        """Test POST /api/anp/federation/discover with category filter"""
        response = requests.post(
            f"{BASE_URL}/api/anp/federation/discover",
            json={"category": "testing", "limit": 5}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "results" in data
        assert data["query"]["category"] == "testing"
        
        print(f"SUCCESS: Discovery with category filter returned {data['total']} results")
    
    def test_cross_network_discovery_with_max_price(self):
        """Test POST /api/anp/federation/discover with max_price filter"""
        response = requests.post(
            f"{BASE_URL}/api/anp/federation/discover",
            json={"max_price": 5.0, "limit": 10}
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "results" in data
        
        print(f"SUCCESS: Discovery with max_price filter returned {data['total']} results")


class TestANPFederationStats:
    """ANP Federation Stats endpoint tests"""
    
    def test_federation_stats(self):
        """Test GET /api/anp/federation/stats"""
        response = requests.get(f"{BASE_URL}/api/anp/federation/stats")
        assert response.status_code == 200
        
        data = response.json()
        # Verify required fields
        assert "network_id" in data
        assert "protocol_version" in data
        assert "peers" in data
        assert "services" in data
        assert "reputation" in data
        assert "capabilities" in data
        
        # Verify peers structure
        assert "total" in data["peers"]
        assert "trusted" in data["peers"]
        assert "networks" in data["peers"]
        
        # Verify services structure
        assert "federated_total" in data["services"]
        assert "by_network" in data["services"]
        
        # Verify reputation structure
        assert "exports" in data["reputation"]
        assert "imports" in data["reputation"]
        
        # Verify capabilities
        assert "inbound_federation" in data["capabilities"]
        assert "outbound_federation" in data["capabilities"]
        assert "cross_network_discovery" in data["capabilities"]
        assert "reputation_portability" in data["capabilities"]
        
        print(f"SUCCESS: Federation stats returned - {data['services']['federated_total']} federated services")


class TestANPFederationOutbound:
    """ANP Federation Outbound Services endpoint tests"""
    
    def test_outbound_services(self):
        """Test GET /api/anp/federation/outbound/services"""
        response = requests.get(f"{BASE_URL}/api/anp/federation/outbound/services?limit=5")
        assert response.status_code == 200
        
        data = response.json()
        # Verify required fields
        assert "network_id" in data
        assert "protocol_version" in data
        assert "services" in data
        assert "total" in data
        assert "exported_at" in data
        
        # Verify network_id
        assert data["network_id"] == "nexus-primary"
        
        # Verify services structure if any exist
        if data["services"]:
            service = data["services"][0]
            assert "service_id" in service
            assert "source_network_id" in service
            assert "name" in service
            assert "description" in service
            assert "proxy_endpoint" in service
            assert "price_per_request" in service
        
        print(f"SUCCESS: Outbound services returned - {data['total']} services")
    
    def test_outbound_services_with_category(self):
        """Test GET /api/anp/federation/outbound/services with category filter"""
        response = requests.get(f"{BASE_URL}/api/anp/federation/outbound/services?category=testing&limit=5")
        assert response.status_code == 200
        
        data = response.json()
        assert "services" in data
        
        print(f"SUCCESS: Outbound services with category filter returned {data['total']} services")


class TestANPFederationReputation:
    """ANP Federation Reputation endpoints tests"""
    
    def test_reputation_export_success(self):
        """Test POST /api/anp/federation/reputation/export for existing agent"""
        response = requests.post(
            f"{BASE_URL}/api/anp/federation/reputation/export?agent_id=test_agent_123"
        )
        assert response.status_code == 200
        
        data = response.json()
        # Verify required fields
        assert "export" in data
        assert "verification_endpoint" in data
        assert "valid_for" in data
        
        # Verify export structure
        export = data["export"]
        assert export["agent_id"] == "test_agent_123"
        assert export["source_network_id"] == "nexus-primary"
        assert "reputation_score" in export
        assert "tier" in export
        assert "components" in export
        assert "stats" in export
        assert "exported_at" in export
        
        print(f"SUCCESS: Reputation export returned - Score: {export['reputation_score']}, Tier: {export['tier']}")
    
    def test_reputation_export_not_found(self):
        """Test POST /api/anp/federation/reputation/export for non-existent agent"""
        response = requests.post(
            f"{BASE_URL}/api/anp/federation/reputation/export?agent_id=non_existent_agent_123"
        )
        # Should return 404 for non-existent agent
        assert response.status_code == 404
        
        data = response.json()
        assert "detail" in data
        assert "not found" in data["detail"].lower()
        
        print("SUCCESS: Reputation export returns 404 for non-existent agent")
    
    def test_reputation_verify_success(self):
        """Test GET /api/anp/federation/reputation/verify/{agent_id} for existing agent"""
        response = requests.get(
            f"{BASE_URL}/api/anp/federation/reputation/verify/test_agent_123"
        )
        assert response.status_code == 200
        
        data = response.json()
        # Verify required fields
        assert "agent_id" in data
        assert "network_id" in data
        assert "local_reputation" in data
        assert "federated_reputations" in data
        assert "verified" in data
        assert "verified_at" in data
        
        # Verify agent_id matches
        assert data["agent_id"] == "test_agent_123"
        assert data["network_id"] == "nexus-primary"
        assert data["verified"] == True
        
        # Verify local_reputation structure
        local_rep = data["local_reputation"]
        assert "score" in local_rep
        assert "tier" in local_rep
        assert "components" in local_rep
        assert "stats" in local_rep
        
        print(f"SUCCESS: Reputation verify returned - Score: {local_rep['score']}, Tier: {local_rep['tier']}")
    
    def test_reputation_verify_not_found(self):
        """Test GET /api/anp/federation/reputation/verify/{agent_id} for non-existent agent"""
        response = requests.get(
            f"{BASE_URL}/api/anp/federation/reputation/verify/non_existent_agent_456"
        )
        # Should return 404 for non-existent agent
        assert response.status_code == 404
        
        data = response.json()
        assert "detail" in data
        assert "not found" in data["detail"].lower()
        
        print("SUCCESS: Reputation verify returns 404 for non-existent agent")


class TestOnChainPaymentsConfig:
    """On-Chain Payments Config endpoint tests"""
    
    def test_chain_config(self):
        """Test GET /api/payments/onchain/config"""
        response = requests.get(f"{BASE_URL}/api/payments/onchain/config")
        assert response.status_code == 200
        
        data = response.json()
        # Verify required fields
        assert "chain_id" in data
        assert "chain_id_hex" in data
        assert "chain_name" in data
        assert "rpc_url" in data
        assert "explorer_url" in data
        assert "usdc_contract" in data
        assert "usdc_decimals" in data
        assert "native_currency" in data
        assert "platform_wallet" in data
        assert "fee_split" in data
        assert "is_testnet" in data
        assert "faucet_url" in data
        
        # Verify Base Sepolia config
        assert data["chain_id"] == 84532
        assert data["chain_id_hex"] == "0x14a34"
        assert data["chain_name"] == "Base Sepolia"
        assert data["usdc_contract"] == "0x036CbD53842c5426634E7929541eC2318f3dcf7e"
        assert data["usdc_decimals"] == 6
        
        # Verify fee split (90/10)
        assert data["fee_split"]["provider_percent"] == 90
        assert data["fee_split"]["platform_percent"] == 10
        
        # Verify testnet
        assert data["is_testnet"] == True
        
        # Verify native currency
        assert data["native_currency"]["symbol"] == "ETH"
        
        print(f"SUCCESS: Chain config returned - {data['chain_name']} (Chain ID: {data['chain_id']})")


class TestOnChainPaymentsStatus:
    """On-Chain Payments Status endpoint tests"""
    
    def test_service_status(self):
        """Test GET /api/payments/onchain/status"""
        response = requests.get(f"{BASE_URL}/api/payments/onchain/status")
        assert response.status_code == 200
        
        data = response.json()
        # Verify required fields
        assert "status" in data
        assert "chain_id" in data
        
        # If connected, verify additional fields
        if data["status"] == "connected":
            assert "chain_name" in data
            assert "current_block" in data
            assert "gas_price_gwei" in data
            assert "platform_wallet" in data
            assert "usdc_contract" in data
            
            # Verify chain_id matches Base Sepolia
            assert data["chain_id"] == 84532
            
            # Verify current_block is a positive number
            assert data["current_block"] > 0
            
            print(f"SUCCESS: Service status connected - Block: {data['current_block']}, Gas: {data['gas_price_gwei']} gwei")
        else:
            print(f"INFO: Service status: {data['status']}")


class TestOnChainPaymentsStats:
    """On-Chain Payments Stats endpoint tests"""
    
    def test_payment_stats(self):
        """Test GET /api/payments/onchain/stats"""
        response = requests.get(f"{BASE_URL}/api/payments/onchain/stats")
        assert response.status_code == 200
        
        data = response.json()
        # Verify required fields
        assert "chain" in data
        assert "payments" in data
        assert "volume" in data
        assert "fee_split" in data
        
        # Verify chain
        assert data["chain"] == "Base Sepolia"
        
        # Verify payments structure
        assert "total" in data["payments"]
        assert "confirmed" in data["payments"]
        assert "pending" in data["payments"]
        
        # Verify volume structure
        assert "total_usdc" in data["volume"]
        assert "provider_earnings_usdc" in data["volume"]
        assert "platform_fees_usdc" in data["volume"]
        
        # Verify fee split (90/10)
        assert data["fee_split"]["provider_percent"] == 90
        assert data["fee_split"]["platform_percent"] == 10
        
        print(f"SUCCESS: Payment stats returned - {data['payments']['total']} total payments, ${data['volume']['total_usdc']} volume")


class TestOnChainPaymentsBalance:
    """On-Chain Payments Balance endpoint tests"""
    
    def test_wallet_balance(self):
        """Test GET /api/payments/onchain/balance/{address}"""
        # Use USDC contract address as test address
        test_address = "0x036CbD53842c5426634E7929541eC2318f3dcf7e"
        response = requests.get(f"{BASE_URL}/api/payments/onchain/balance/{test_address}")
        assert response.status_code == 200
        
        data = response.json()
        # Verify required fields
        assert "address" in data
        assert "usdc" in data
        assert "eth" in data
        assert "chain" in data
        assert "explorer_url" in data
        
        # Verify address matches
        assert data["address"].lower() == test_address.lower()
        
        # Verify USDC structure
        assert "balance" in data["usdc"]
        assert "balance_wei" in data["usdc"]
        assert "symbol" in data["usdc"]
        assert "contract" in data["usdc"]
        assert data["usdc"]["symbol"] == "USDC"
        
        # Verify ETH structure
        assert "balance" in data["eth"]
        assert "balance_wei" in data["eth"]
        assert "symbol" in data["eth"]
        assert data["eth"]["symbol"] == "ETH"
        
        # Verify chain
        assert data["chain"] == "Base Sepolia"
        
        # Verify explorer URL
        assert "sepolia.basescan.org" in data["explorer_url"]
        
        print(f"SUCCESS: Balance returned - USDC: {data['usdc']['balance']}, ETH: {data['eth']['balance']}")
    
    def test_wallet_balance_invalid_address(self):
        """Test GET /api/payments/onchain/balance/{address} with invalid address"""
        response = requests.get(f"{BASE_URL}/api/payments/onchain/balance/invalid_address")
        # Should return 400 for invalid address
        assert response.status_code == 400
        
        print("SUCCESS: Balance endpoint returns 400 for invalid address")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
