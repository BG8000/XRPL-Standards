"""
Test x402 Protocol Integration
Tests for x402 ecosystem tools, networks, trending data, registry, and service configuration.
"""
import pytest
import requests
import os
import uuid
from datetime import datetime, timezone, timedelta

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test user credentials
TEST_USER_ID = f"test-x402-user-{int(datetime.now().timestamp())}"
TEST_SESSION_TOKEN = f"test_x402_session_{int(datetime.now().timestamp())}"
TEST_EMAIL = f"test.x402.{int(datetime.now().timestamp())}@example.com"


@pytest.fixture(scope="module")
def setup_test_user():
    """Create test user and session in MongoDB"""
    import subprocess
    
    # Create test user and session
    mongo_script = f'''
    use('test_database');
    db.users.deleteMany({{user_id: /^test-x402-user-/}});
    db.user_sessions.deleteMany({{session_token: /^test_x402_session_/}});
    db.users.insertOne({{
        user_id: "{TEST_USER_ID}",
        email: "{TEST_EMAIL}",
        name: "Test x402 User",
        picture: "https://via.placeholder.com/150",
        role: "provider",
        created_at: new Date()
    }});
    db.user_sessions.insertOne({{
        user_id: "{TEST_USER_ID}",
        session_token: "{TEST_SESSION_TOKEN}",
        expires_at: new Date(Date.now() + 7*24*60*60*1000),
        created_at: new Date()
    }});
    print("Test user created: {TEST_USER_ID}");
    '''
    
    result = subprocess.run(
        ['mongosh', '--eval', mongo_script],
        capture_output=True,
        text=True
    )
    
    yield {
        "user_id": TEST_USER_ID,
        "session_token": TEST_SESSION_TOKEN,
        "email": TEST_EMAIL
    }
    
    # Cleanup
    cleanup_script = f'''
    use('test_database');
    db.users.deleteMany({{user_id: /^test-x402-user-/}});
    db.user_sessions.deleteMany({{session_token: /^test_x402_session_/}});
    db.services.deleteMany({{provider_id: /^test-x402-user-/}});
    print("Cleanup completed");
    '''
    subprocess.run(['mongosh', '--eval', cleanup_script], capture_output=True)


@pytest.fixture
def auth_headers(setup_test_user):
    """Get authentication headers"""
    return {
        "Authorization": f"Bearer {setup_test_user['session_token']}",
        "Content-Type": "application/json"
    }


@pytest.fixture
def auth_cookies(setup_test_user):
    """Get authentication cookies"""
    return {"session_token": setup_test_user['session_token']}


class TestX402EcosystemTools:
    """Tests for GET /api/x402/ecosystem/tools endpoint"""
    
    def test_get_all_ecosystem_tools(self):
        """Test getting all ecosystem tools returns clients, servers, wallets, analytics"""
        response = requests.get(f"{BASE_URL}/api/x402/ecosystem/tools")
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "categories" in data
        assert "tools" in data
        assert "source" in data
        
        # Verify all categories present
        categories = data["categories"]
        assert "clients" in categories
        assert "servers" in categories
        assert "wallets" in categories
        assert "analytics" in categories
        
        # Verify tools structure
        tools = data["tools"]
        assert "clients" in tools
        assert "servers" in tools
        assert "wallets" in tools
        assert "analytics" in tools
        
        # Verify clients have expected fields
        clients = tools["clients"]
        assert len(clients) >= 1
        assert "name" in clients[0]
        assert "description" in clients[0]
        assert "url" in clients[0]
        
        print(f"✓ Ecosystem tools returned {len(categories)} categories")
    
    def test_get_ecosystem_tools_by_category_clients(self):
        """Test filtering ecosystem tools by 'clients' category"""
        response = requests.get(f"{BASE_URL}/api/x402/ecosystem/tools?category=clients")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["category"] == "clients"
        assert "tools" in data
        assert len(data["tools"]) >= 1
        
        # Verify client tool structure
        client = data["tools"][0]
        assert "name" in client
        assert "type" in client
        assert client["type"] == "sdk"
        
        print(f"✓ Clients category returned {len(data['tools'])} tools")
    
    def test_get_ecosystem_tools_by_category_servers(self):
        """Test filtering ecosystem tools by 'servers' category"""
        response = requests.get(f"{BASE_URL}/api/x402/ecosystem/tools?category=servers")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["category"] == "servers"
        assert "tools" in data
        
        # Verify server tool structure
        server = data["tools"][0]
        assert "name" in server
        assert "type" in server
        assert server["type"] == "middleware"
        
        print(f"✓ Servers category returned {len(data['tools'])} tools")
    
    def test_get_ecosystem_tools_by_category_wallets(self):
        """Test filtering ecosystem tools by 'wallets' category"""
        response = requests.get(f"{BASE_URL}/api/x402/ecosystem/tools?category=wallets")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["category"] == "wallets"
        assert "tools" in data
        
        # Verify wallet tool structure
        wallet = data["tools"][0]
        assert "name" in wallet
        assert "type" in wallet
        assert wallet["type"] == "wallet"
        
        print(f"✓ Wallets category returned {len(data['tools'])} tools")
    
    def test_get_ecosystem_tools_by_category_analytics(self):
        """Test filtering ecosystem tools by 'analytics' category"""
        response = requests.get(f"{BASE_URL}/api/x402/ecosystem/tools?category=analytics")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["category"] == "analytics"
        assert "tools" in data
        
        # Verify analytics tool structure
        analytics = data["tools"][0]
        assert "name" in analytics
        assert "features" in analytics
        
        print(f"✓ Analytics category returned {len(data['tools'])} tools")


class TestX402Networks:
    """Tests for GET /api/x402/ecosystem/networks endpoint"""
    
    def test_get_supported_networks(self):
        """Test getting supported x402 networks"""
        response = requests.get(f"{BASE_URL}/api/x402/ecosystem/networks")
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "networks" in data
        assert "default" in data
        
        networks = data["networks"]
        
        # Verify expected networks
        assert "base-mainnet" in networks
        assert "base-sepolia" in networks
        assert "ethereum" in networks
        assert "polygon" in networks
        
        # Verify network structure
        base_mainnet = networks["base-mainnet"]
        assert "name" in base_mainnet
        assert "chain_id" in base_mainnet
        assert "explorer" in base_mainnet
        assert base_mainnet["chain_id"] == 8453
        
        # Verify default network
        assert data["default"] == "base-mainnet"
        
        print(f"✓ Networks endpoint returned {len(networks)} networks")
    
    def test_network_chain_ids(self):
        """Test that network chain IDs are correct"""
        response = requests.get(f"{BASE_URL}/api/x402/ecosystem/networks")
        
        assert response.status_code == 200
        networks = response.json()["networks"]
        
        # Verify chain IDs
        assert networks["base-mainnet"]["chain_id"] == 8453
        assert networks["base-sepolia"]["chain_id"] == 84532
        assert networks["ethereum"]["chain_id"] == 1
        assert networks["polygon"]["chain_id"] == 137
        
        print("✓ All network chain IDs verified")


class TestX402ScanTrending:
    """Tests for GET /api/x402/scan/trending endpoint"""
    
    def test_get_trending_services(self):
        """Test getting trending services from x402scan (mocked)"""
        response = requests.get(f"{BASE_URL}/api/x402/scan/trending")
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "trending" in data
        assert "source" in data
        assert "updated_at" in data
        
        trending = data["trending"]
        assert len(trending) >= 1
        
        # Verify trending item structure
        item = trending[0]
        assert "resource_id" in item
        assert "name" in item
        assert "description" in item
        assert "price_usd" in item
        assert "network" in item
        assert "payment_address" in item
        assert "24h_transactions" in item
        assert "24h_volume_usd" in item
        assert "trending_rank" in item
        assert "verified" in item
        assert "x402scan_url" in item
        
        print(f"✓ Trending endpoint returned {len(trending)} services")
    
    def test_trending_services_ranked(self):
        """Test that trending services are properly ranked"""
        response = requests.get(f"{BASE_URL}/api/x402/scan/trending")
        
        assert response.status_code == 200
        trending = response.json()["trending"]
        
        # Verify ranking order
        for i, item in enumerate(trending):
            assert item["trending_rank"] == i + 1
        
        print("✓ Trending services are properly ranked")


class TestX402Registry:
    """Tests for GET /api/x402/registry endpoint"""
    
    def test_get_x402_registry_empty(self):
        """Test getting x402 registry (may be empty initially)"""
        response = requests.get(f"{BASE_URL}/api/x402/registry")
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "services" in data
        assert "count" in data
        assert "filters" in data
        
        print(f"✓ Registry returned {data['count']} x402-enabled services")
    
    def test_get_x402_registry_with_network_filter(self):
        """Test filtering registry by network"""
        response = requests.get(f"{BASE_URL}/api/x402/registry?network=base-mainnet")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["filters"]["network"] == "base-mainnet"
        
        # All returned services should be on base-mainnet
        for service in data["services"]:
            assert service.get("x402_network") == "base-mainnet"
        
        print(f"✓ Registry filter by network working")
    
    def test_get_x402_registry_verified_only(self):
        """Test filtering registry for verified services only"""
        response = requests.get(f"{BASE_URL}/api/x402/registry?verified_only=true")
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["filters"]["verified_only"] == True
        
        # All returned services should be verified
        for service in data["services"]:
            assert service.get("x402scan_verified") == True
        
        print(f"✓ Registry filter for verified only working")


class TestX402ServiceConfig:
    """Tests for PUT /api/x402/service/{service_id}/x402-config endpoint"""
    
    @pytest.fixture
    def test_service(self, setup_test_user, auth_headers, auth_cookies):
        """Create a test service for x402 configuration"""
        service_data = {
            "name": f"TEST_x402_Service_{uuid.uuid4().hex[:8]}",
            "description": "Test service for x402 configuration",
            "endpoint_url": "https://api.example.com/test",
            "input_schema": {"query": {"type": "string"}},
            "output_schema": {"result": {"type": "string"}},
            "price_per_request": 0.05,
            "category": "test",
            "tags": ["test", "x402"]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/services/",
            json=service_data,
            headers=auth_headers,
            cookies=auth_cookies
        )
        
        assert response.status_code == 200
        service = response.json()
        
        yield service
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/services/{service['service_id']}",
            headers=auth_headers,
            cookies=auth_cookies
        )
    
    def test_configure_x402_service(self, test_service, auth_headers, auth_cookies):
        """Test configuring x402 settings for a service"""
        service_id = test_service["service_id"]
        
        x402_config = {
            "x402_enabled": True,
            "x402_payment_address": "0x1234567890abcdef1234567890abcdef12345678",
            "x402_network": "base-mainnet",
            "x402_asset": "USDC"
        }
        
        response = requests.put(
            f"{BASE_URL}/api/x402/service/{service_id}/x402-config",
            json=x402_config,
            headers=auth_headers,
            cookies=auth_cookies
        )
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["message"] == "x402 configuration updated"
        assert data["service_id"] == service_id
        assert "x402_config" in data
        
        config = data["x402_config"]
        assert config["x402_enabled"] == True
        assert config["x402_payment_address"] == x402_config["x402_payment_address"]
        assert config["x402_network"] == "base-mainnet"
        assert config["x402_asset"] == "USDC"
        assert "x402_resource_id" in config
        assert "x402scan_url" in config
        
        print(f"✓ x402 configuration updated for service {service_id}")
    
    def test_configure_x402_invalid_network(self, test_service, auth_headers, auth_cookies):
        """Test configuring x402 with invalid network returns error"""
        service_id = test_service["service_id"]
        
        x402_config = {
            "x402_enabled": True,
            "x402_payment_address": "0x1234567890abcdef1234567890abcdef12345678",
            "x402_network": "invalid-network",
            "x402_asset": "USDC"
        }
        
        response = requests.put(
            f"{BASE_URL}/api/x402/service/{service_id}/x402-config",
            json=x402_config,
            headers=auth_headers,
            cookies=auth_cookies
        )
        
        assert response.status_code == 400
        assert "Invalid network" in response.json()["detail"]
        
        print("✓ Invalid network rejected correctly")
    
    def test_configure_x402_requires_auth(self, test_service):
        """Test that x402 configuration requires authentication"""
        service_id = test_service["service_id"]
        
        response = requests.put(
            f"{BASE_URL}/api/x402/service/{service_id}/x402-config",
            json={"x402_enabled": True}
        )
        
        assert response.status_code == 401
        
        print("✓ x402 configuration requires authentication")
    
    def test_configure_x402_not_found(self, auth_headers, auth_cookies):
        """Test configuring x402 for non-existent service"""
        response = requests.put(
            f"{BASE_URL}/api/x402/service/nonexistent_service/x402-config",
            json={"x402_enabled": True},
            headers=auth_headers,
            cookies=auth_cookies
        )
        
        assert response.status_code == 404
        
        print("✓ Non-existent service returns 404")


class TestX402ScanServiceInfo:
    """Tests for GET /api/x402/scan/service/{service_id} endpoint"""
    
    @pytest.fixture
    def x402_enabled_service(self, setup_test_user, auth_headers, auth_cookies):
        """Create a test service with x402 enabled"""
        # Create service
        service_data = {
            "name": f"TEST_x402_Enabled_{uuid.uuid4().hex[:8]}",
            "description": "Test service with x402 enabled",
            "endpoint_url": "https://api.example.com/x402test",
            "input_schema": {"query": {"type": "string"}},
            "output_schema": {"result": {"type": "string"}},
            "price_per_request": 0.10,
            "category": "test",
            "tags": ["test", "x402"]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/services/",
            json=service_data,
            headers=auth_headers,
            cookies=auth_cookies
        )
        
        assert response.status_code == 200
        service = response.json()
        
        # Enable x402
        x402_config = {
            "x402_enabled": True,
            "x402_payment_address": "0xabcdef1234567890abcdef1234567890abcdef12",
            "x402_network": "base-mainnet",
            "x402_asset": "USDC"
        }
        
        requests.put(
            f"{BASE_URL}/api/x402/service/{service['service_id']}/x402-config",
            json=x402_config,
            headers=auth_headers,
            cookies=auth_cookies
        )
        
        yield service
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/services/{service['service_id']}",
            headers=auth_headers,
            cookies=auth_cookies
        )
    
    def test_get_x402_service_info(self, x402_enabled_service):
        """Test getting x402 verification info for a service"""
        service_id = x402_enabled_service["service_id"]
        
        response = requests.get(f"{BASE_URL}/api/x402/scan/service/{service_id}")
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert data["service_id"] == service_id
        assert "service_name" in data
        assert "x402_enabled" in data
        assert "x402_resource_id" in data
        assert "x402_payment_address" in data
        assert "x402_network" in data
        assert "x402_asset" in data
        assert "links" in data
        
        # Verify x402 is enabled
        assert data["x402_enabled"] == True
        
        # Verify links
        links = data["links"]
        assert "x402scan_resource" in links
        assert "x402scan_address" in links
        assert "network_explorer" in links
        
        print(f"✓ x402 service info retrieved for {service_id}")
    
    def test_get_x402_service_info_not_found(self):
        """Test getting x402 info for non-existent service"""
        response = requests.get(f"{BASE_URL}/api/x402/scan/service/nonexistent_service")
        
        assert response.status_code == 404
        
        print("✓ Non-existent service returns 404")


class TestX402ImportTrending:
    """Tests for POST /api/x402/import/trending endpoint"""
    
    def test_import_trending_requires_auth(self):
        """Test that importing trending services requires authentication"""
        response = requests.post(f"{BASE_URL}/api/x402/import/trending")
        
        assert response.status_code == 401
        
        print("✓ Import trending requires authentication")
    
    def test_import_trending_services(self, setup_test_user, auth_headers, auth_cookies):
        """Test importing trending services from x402scan"""
        response = requests.post(
            f"{BASE_URL}/api/x402/import/trending",
            headers=auth_headers,
            cookies=auth_cookies
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "message" in data
        assert "imported" in data
        assert "note" in data
        
        # Verify imported items
        imported = data["imported"]
        assert len(imported) >= 1
        
        for item in imported:
            assert "resource_id" in item
            assert "status" in item
            assert item["status"] in ["imported", "already_exists"]
        
        print(f"✓ Imported {len(imported)} trending services")
    
    def test_import_trending_idempotent(self, setup_test_user, auth_headers, auth_cookies):
        """Test that importing twice marks services as already_exists"""
        # First import
        response1 = requests.post(
            f"{BASE_URL}/api/x402/import/trending",
            headers=auth_headers,
            cookies=auth_cookies
        )
        assert response1.status_code == 200
        
        # Second import
        response2 = requests.post(
            f"{BASE_URL}/api/x402/import/trending",
            headers=auth_headers,
            cookies=auth_cookies
        )
        assert response2.status_code == 200
        
        # All should be already_exists
        imported = response2.json()["imported"]
        for item in imported:
            assert item["status"] == "already_exists"
        
        print("✓ Import is idempotent - duplicate imports handled correctly")


class TestX402PaymentInstructions:
    """Tests for GET /api/x402/payment-instructions/{service_id} endpoint"""
    
    @pytest.fixture
    def x402_payment_service(self, setup_test_user, auth_headers, auth_cookies):
        """Create a test service with x402 enabled for payment instructions"""
        # Create service
        service_data = {
            "name": f"TEST_x402_Payment_{uuid.uuid4().hex[:8]}",
            "description": "Test service for payment instructions",
            "endpoint_url": "https://api.example.com/payment-test",
            "input_schema": {"query": {"type": "string"}},
            "output_schema": {"result": {"type": "string"}},
            "price_per_request": 0.25,
            "category": "test",
            "tags": ["test", "x402", "payment"]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/services/",
            json=service_data,
            headers=auth_headers,
            cookies=auth_cookies
        )
        
        assert response.status_code == 200
        service = response.json()
        
        # Enable x402
        x402_config = {
            "x402_enabled": True,
            "x402_payment_address": "0x9876543210fedcba9876543210fedcba98765432",
            "x402_network": "ethereum",
            "x402_asset": "USDC"
        }
        
        requests.put(
            f"{BASE_URL}/api/x402/service/{service['service_id']}/x402-config",
            json=x402_config,
            headers=auth_headers,
            cookies=auth_cookies
        )
        
        yield service
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/services/{service['service_id']}",
            headers=auth_headers,
            cookies=auth_cookies
        )
    
    def test_get_payment_instructions(self, x402_payment_service):
        """Test getting x402 payment instructions for a service"""
        service_id = x402_payment_service["service_id"]
        
        response = requests.get(f"{BASE_URL}/api/x402/payment-instructions/{service_id}")
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert data["x402_version"] == "1"
        assert data["scheme"] == "exact"
        assert "network" in data
        assert "payment_details" in data
        assert "service" in data
        assert "verification" in data
        
        # Verify payment details
        payment = data["payment_details"]
        assert "recipient" in payment
        assert "amount" in payment
        assert "asset" in payment
        assert "chain_id" in payment
        
        # Verify service info
        service = data["service"]
        assert service["id"] == service_id
        assert "name" in service
        assert "endpoint" in service
        
        print(f"✓ Payment instructions retrieved for {service_id}")
    
    def test_payment_instructions_not_found(self):
        """Test getting payment instructions for non-existent service"""
        response = requests.get(f"{BASE_URL}/api/x402/payment-instructions/nonexistent_service")
        
        assert response.status_code == 404
        
        print("✓ Non-existent service returns 404")
    
    def test_payment_instructions_x402_disabled(self, setup_test_user, auth_headers, auth_cookies):
        """Test getting payment instructions for service without x402 enabled"""
        # Create service without x402
        service_data = {
            "name": f"TEST_No_x402_{uuid.uuid4().hex[:8]}",
            "description": "Test service without x402",
            "endpoint_url": "https://api.example.com/no-x402",
            "input_schema": {"query": {"type": "string"}},
            "output_schema": {"result": {"type": "string"}},
            "price_per_request": 0.10,
            "category": "test",
            "tags": ["test"]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/services/",
            json=service_data,
            headers=auth_headers,
            cookies=auth_cookies
        )
        
        assert response.status_code == 200
        service = response.json()
        service_id = service["service_id"]
        
        # Try to get payment instructions
        response = requests.get(f"{BASE_URL}/api/x402/payment-instructions/{service_id}")
        
        assert response.status_code == 400
        assert "does not support x402" in response.json()["detail"]
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/services/{service_id}",
            headers=auth_headers,
            cookies=auth_cookies
        )
        
        print("✓ Service without x402 returns 400")


class TestServiceModelX402Fields:
    """Tests to verify Service model includes x402 fields"""
    
    def test_service_has_x402_fields_after_config(self, setup_test_user, auth_headers, auth_cookies):
        """Test that service model includes x402 fields after configuration"""
        # Create service
        service_data = {
            "name": f"TEST_x402_Fields_{uuid.uuid4().hex[:8]}",
            "description": "Test service for x402 fields verification",
            "endpoint_url": "https://api.example.com/fields-test",
            "input_schema": {"query": {"type": "string"}},
            "output_schema": {"result": {"type": "string"}},
            "price_per_request": 0.15,
            "category": "test",
            "tags": ["test", "x402"]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/services/",
            json=service_data,
            headers=auth_headers,
            cookies=auth_cookies
        )
        
        assert response.status_code == 200
        service = response.json()
        service_id = service["service_id"]
        
        # Configure x402
        x402_config = {
            "x402_enabled": True,
            "x402_payment_address": "0xfedcba9876543210fedcba9876543210fedcba98",
            "x402_network": "polygon",
            "x402_asset": "USDC"
        }
        
        requests.put(
            f"{BASE_URL}/api/x402/service/{service_id}/x402-config",
            json=x402_config,
            headers=auth_headers,
            cookies=auth_cookies
        )
        
        # Get service and verify x402 fields
        response = requests.get(f"{BASE_URL}/api/services/{service_id}")
        
        assert response.status_code == 200
        service = response.json()
        
        # Verify x402 fields are present
        assert "x402_enabled" in service
        assert "x402_resource_id" in service
        assert "x402_payment_address" in service
        assert "x402_network" in service
        assert "x402_asset" in service
        
        # Verify values
        assert service["x402_enabled"] == True
        assert service["x402_payment_address"] == x402_config["x402_payment_address"]
        assert service["x402_network"] == "polygon"
        assert service["x402_asset"] == "USDC"
        
        # Cleanup
        requests.delete(
            f"{BASE_URL}/api/services/{service_id}",
            headers=auth_headers,
            cookies=auth_cookies
        )
        
        print("✓ Service model includes all x402 fields")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
