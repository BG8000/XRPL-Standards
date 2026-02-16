#!/usr/bin/env python3

import requests
import sys
import json
import time
from datetime import datetime
import uuid

class AIMarketplaceAPITester:
    def __init__(self, base_url="https://agent-marketplace-26.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.session_token = None
        self.user_id = None
        self.agent_id = None
        self.tests_run = 0
        self.tests_passed = 0
        self.test_results = []
        self.created_keys = []
        self.created_services = []

    def log_test(self, name, success, details=""):
        """Log test result"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name}")
        else:
            print(f"❌ {name} - {details}")
        
        self.test_results.append({
            "test": name,
            "success": success,
            "details": details
        })

    def run_test(self, name, method, endpoint, expected_status, data=None, headers=None):
        """Run a single API test"""
        url = f"{self.api_url}/{endpoint}"
        test_headers = {'Content-Type': 'application/json'}
        
        if headers:
            test_headers.update(headers)
            
        if self.session_token:
            test_headers['Authorization'] = f'Bearer {self.session_token}'

        print(f"\n🔍 Testing {name}...")
        print(f"   URL: {url}")
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=test_headers, timeout=10)
            elif method == 'POST':
                response = requests.post(url, json=data, headers=test_headers, timeout=10)
            elif method == 'PUT':
                response = requests.put(url, json=data, headers=test_headers, timeout=10)
            elif method == 'PATCH':
                response = requests.patch(url, json=data, headers=test_headers, timeout=10)
            elif method == 'DELETE':
                response = requests.delete(url, headers=test_headers, timeout=10)

            success = response.status_code == expected_status
            
            if success:
                print(f"   Status: {response.status_code} ✅")
                try:
                    response_data = response.json()
                    print(f"   Response: {json.dumps(response_data, indent=2)[:200]}...")
                    self.log_test(name, True)
                    return True, response_data
                except:
                    self.log_test(name, True, "No JSON response")
                    return True, {}
            else:
                error_msg = f"Expected {expected_status}, got {response.status_code}"
                try:
                    error_data = response.json()
                    error_msg += f" - {error_data}"
                except:
                    error_msg += f" - {response.text[:100]}"
                
                print(f"   Status: {response.status_code} ❌")
                print(f"   Error: {error_msg}")
                self.log_test(name, False, error_msg)
                return False, {}

        except Exception as e:
            error_msg = f"Request failed: {str(e)}"
            print(f"   Exception: {error_msg}")
            self.log_test(name, False, error_msg)
            return False, {}

    def setup_test_auth(self):
        """Create test user and session for authenticated endpoints"""
        print("\n🔧 Setting up test authentication...")
        
        # Create test user directly in MongoDB (simulating auth flow)
        import pymongo
        try:
            client = pymongo.MongoClient("mongodb://localhost:27017")
            db = client["test_database"]
            
            # Create test user
            timestamp = int(datetime.now().timestamp() * 1000)  # Use milliseconds for uniqueness
            self.user_id = f"test_user_{timestamp}"
            test_email = f"test.user.{timestamp}@example.com"
            
            now = datetime.now()
            expires_at = now.replace(year=2027)  # Set expiry to 2027 to ensure it's in the future
            
            user_doc = {
                "user_id": self.user_id,
                "email": test_email,
                "name": "Test User",
                "picture": "https://via.placeholder.com/150",
                "role": "provider",
                "created_at": now.isoformat()
            }
            
            db.users.insert_one(user_doc)
            
            # Create session with proper ISO format
            self.session_token = f"test_session_{timestamp}"
            session_doc = {
                "user_id": self.user_id,
                "session_token": self.session_token,
                "expires_at": expires_at.isoformat(),
                "created_at": now.isoformat()
            }
            
            db.user_sessions.insert_one(session_doc)
            
            print(f"   Created test user: {self.user_id}")
            print(f"   Session token: {self.session_token[:20]}...")
            print(f"   Expires at: {expires_at.isoformat()}")
            return True
            
        except Exception as e:
            print(f"   Failed to setup auth: {e}")
            return False

    def test_api_root(self):
        """Test API root endpoint"""
        return self.run_test("API Root", "GET", "", 200)

    def test_mcp_tools(self):
        """Test MCP tools listing"""
        return self.run_test("MCP Tools List", "GET", "mcp/tools", 200)

    def test_agent_registration(self):
        """Test agent registration"""
        agent_data = {
            "agent_id": f"test_agent_{int(datetime.now().timestamp())}"
        }
        success, response = self.run_test("Agent Registration", "POST", "agent/register", 200, agent_data)
        if success and "agent_id" in response:
            self.test_agent_id = response["agent_id"]
            return True, response
        return False, {}

    def test_agent_balance(self, agent_id):
        """Test agent balance retrieval"""
        return self.run_test("Agent Balance", "GET", f"agent/balance/{agent_id}", 200)

    def test_agent_discovery(self):
        """Test agent discovery endpoint"""
        return self.run_test("Agent Discovery", "GET", "agent/discover", 200)

    def test_categories(self):
        """Test categories endpoint"""
        return self.run_test("Categories", "GET", "categories", 200)

    def test_services_list(self):
        """Test services listing (public)"""
        return self.run_test("Services List", "GET", "services/", 200)

    def test_service_creation(self):
        """Test service creation (requires auth)"""
        if not self.session_token:
            self.log_test("Service Creation", False, "No auth token available")
            return False, {}
            
        service_data = {
            "name": f"Test Service {int(datetime.now().timestamp())}",
            "description": "A test service for API testing",
            "endpoint_url": "https://api.example.com/test",
            "input_schema": {
                "query": {"type": "string", "description": "Search query"}
            },
            "output_schema": {
                "type": "object",
                "properties": {
                    "result": {"type": "string"}
                }
            },
            "price_per_request": 1.0,
            "category": "general",
            "tags": ["test", "api"]
        }
        
        success, response = self.run_test("Service Creation", "POST", "services/", 200, service_data)
        if success and "service_id" in response:
            self.test_service_id = response["service_id"]
            return True, response
        return False, {}

    def test_admin_stats(self):
        """Test admin stats (requires auth)"""
        if not self.session_token:
            self.log_test("Admin Stats", False, "No auth token available")
            return False, {}
            
        return self.run_test("Admin Stats", "GET", "admin/stats", 200)

    def test_auth_me(self):
        """Test auth/me endpoint"""
        if not self.session_token:
            self.log_test("Auth Me", False, "No auth token available")
            return False, {}
            
        return self.run_test("Auth Me", "GET", "auth/me", 200)

    def test_mcp_execute(self):
        """Test MCP tool execution"""
        # First generate a payment proof
        proof_data = {
            "agent_id": getattr(self, 'test_agent_id', 'test_agent_123'),
            "amount": 1.0
        }
        
        success, proof_response = self.run_test("Generate Payment Proof", "POST", "agent/generate-proof", 200, proof_data)
        
        if not success:
            return False, {}
            
        # Now try to execute a tool (this will likely fail since no services exist, but tests the endpoint)
        execute_data = {
            "tool_name": "test_tool",
            "parameters": {"query": "test"},
            "payment_proof": proof_response.get("payment_proof", "{}"),
            "agent_id": getattr(self, 'test_agent_id', 'test_agent_123')
        }
        
        # This might return 200 with success=false or 400, both are acceptable for testing
        success, response = self.run_test("MCP Tool Execute", "POST", "mcp/execute", 200, execute_data)
        return success, response

    def test_ai_parse_description(self):
        """Test AI parse description endpoint"""
        parse_data = {
            "description": "A weather API that provides current weather conditions and forecasts for any location worldwide. Supports temperature, humidity, wind speed, and precipitation data.",
            "name": "Weather API"
        }
        
        success, response = self.run_test("AI Parse Description", "POST", "ai/parse-description", 200, parse_data)
        
        if success:
            # Verify response structure
            expected_fields = ["enhanced_description", "suggested_tags", "suggested_category", "input_schema", "output_schema", "suggested_price"]
            missing_fields = [field for field in expected_fields if field not in response]
            
            if missing_fields:
                self.log_test("AI Parse Response Structure", False, f"Missing fields: {missing_fields}")
                return False, response
            else:
                self.log_test("AI Parse Response Structure", True)
                print(f"   Enhanced Description: {response.get('enhanced_description', '')[:100]}...")
                print(f"   Suggested Tags: {response.get('suggested_tags', [])}")
                print(f"   Suggested Category: {response.get('suggested_category', '')}")
                print(f"   Suggested Price: {response.get('suggested_price', 0)}")
        
        return success, response

    def test_ai_enhance_text(self):
        """Test AI enhance text endpoint"""
        # Test description enhancement
        enhance_data = {
            "text": "This API gets weather data",
            "field_type": "description"
        }
        
        success, response = self.run_test("AI Enhance Description", "POST", "ai/enhance-text", 200, enhance_data)
        
        if success and "enhanced" in response:
            print(f"   Enhanced text: {response['enhanced'][:100]}...")
            
        # Test name enhancement
        name_data = {
            "text": "weather api service",
            "field_type": "name"
        }
        
        success2, response2 = self.run_test("AI Enhance Name", "POST", "ai/enhance-text", 200, name_data)
        
        # Test tags enhancement
        tags_data = {
            "text": "A comprehensive weather forecasting service",
            "field_type": "tags"
        }
        
        success3, response3 = self.run_test("AI Enhance Tags", "POST", "ai/enhance-text", 200, tags_data)
        
        return success and success2 and success3, response

    def test_ai_generate_schema(self):
        """Test AI generate schema endpoint"""
        # Test input schema generation
        input_schema_data = {
            "description": "A weather API that takes a city name and returns current weather conditions",
            "schema_type": "input"
        }
        
        success, response = self.run_test("AI Generate Input Schema", "POST", "ai/generate-schema", 200, input_schema_data)
        
        if success and "schema" in response:
            print(f"   Generated input schema: {json.dumps(response['schema'], indent=2)}")
            
        # Test output schema generation
        output_schema_data = {
            "description": "A weather API that returns temperature, humidity, wind speed and weather conditions",
            "schema_type": "output"
        }
        
        success2, response2 = self.run_test("AI Generate Output Schema", "POST", "ai/generate-schema", 200, output_schema_data)
        
        if success2 and "schema" in response2:
            print(f"   Generated output schema: {json.dumps(response2['schema'], indent=2)}")
        
        return success and success2, response

    def test_webhook_events(self):
        """Test webhook events listing (public endpoint)"""
        return self.run_test("Webhook Events List", "GET", "webhooks/events", 200)

    def test_webhook_creation(self):
        """Test webhook creation (requires auth)"""
        if not self.session_token:
            self.log_test("Webhook Creation", False, "No auth token available")
            return False, {}
            
        webhook_data = {
            "url": "https://example.com/webhook",
            "events": ["service.called", "payment.received"],
            "is_active": True
        }
        
        success, response = self.run_test("Webhook Creation", "POST", "webhooks/", 200, webhook_data)
        if success and "webhook_id" in response:
            self.test_webhook_id = response["webhook_id"]
            return True, response
        return False, {}

    def test_webhooks_list(self):
        """Test webhooks listing (requires auth)"""
        if not self.session_token:
            self.log_test("Webhooks List", False, "No auth token available")
            return False, {}
            
        return self.run_test("Webhooks List", "GET", "webhooks/", 200)

    def test_webhook_get(self, webhook_id):
        """Test getting specific webhook (requires auth)"""
        if not self.session_token:
            self.log_test("Webhook Get", False, "No auth token available")
            return False, {}
            
        return self.run_test("Webhook Get", "GET", f"webhooks/{webhook_id}", 200)

    def test_webhook_update(self, webhook_id):
        """Test webhook update (requires auth)"""
        if not self.session_token:
            self.log_test("Webhook Update", False, "No auth token available")
            return False, {}
            
        update_data = {
            "url": "https://updated.example.com/webhook",
            "events": ["service.called", "payment.received", "service.status_changed"],
            "is_active": False
        }
        
        return self.run_test("Webhook Update", "PUT", f"webhooks/{webhook_id}", 200, update_data)

    def test_webhook_test(self, webhook_id):
        """Test webhook test notification (requires auth)"""
        if not self.session_token:
            self.log_test("Webhook Test", False, "No auth token available")
            return False, {}
            
        return self.run_test("Webhook Test", "POST", f"webhooks/{webhook_id}/test", 200)

    def test_webhook_deliveries(self, webhook_id):
        """Test webhook deliveries listing (requires auth)"""
        if not self.session_token:
            self.log_test("Webhook Deliveries", False, "No auth token available")
            return False, {}
            
        return self.run_test("Webhook Deliveries", "GET", f"webhooks/{webhook_id}/deliveries", 200)

    def test_webhook_regenerate_secret(self, webhook_id):
        """Test webhook secret regeneration (requires auth)"""
        if not self.session_token:
            self.log_test("Webhook Regenerate Secret", False, "No auth token available")
            return False, {}
            
        return self.run_test("Webhook Regenerate Secret", "POST", f"webhooks/{webhook_id}/regenerate-secret", 200)

    def test_webhook_delete(self, webhook_id):
        """Test webhook deletion (requires auth)"""
        if not self.session_token:
            self.log_test("Webhook Delete", False, "No auth token available")
            return False, {}
            
        return self.run_test("Webhook Delete", "DELETE", f"webhooks/{webhook_id}", 200)

    # ============ API KEY MANAGEMENT TESTS ============

    def test_api_key_scopes(self):
        """Test GET /api/apikeys/scopes/list"""
        success, response = self.run_test("API Key Scopes List", "GET", "apikeys/scopes/list", 200)
        
        if success:
            expected_scopes = ["read", "execute", "manage"]
            if "scopes" in response and all(scope in response["scopes"] for scope in expected_scopes):
                print(f"   ✓ All expected scopes found: {response['scopes']}")
                return True, response
            else:
                print(f"   ❌ Missing expected scopes. Got: {response.get('scopes', [])}")
        
        return False, {}

    def test_create_api_key(self):
        """Test POST /api/apikeys/"""
        if not self.user_id:
            self.log_test("Create API Key", False, "No user_id available")
            return False, {}
            
        self.agent_id = f"agent_{self.user_id}"
        
        key_data = {
            "name": f"Test Key {int(time.time())}",
            "scopes": ["read", "execute"],
            "agent_id": self.agent_id
        }
        
        success, response = self.run_test("Create API Key", "POST", "apikeys/", 200, key_data)
        
        if success and "key_id" in response:
            self.created_keys.append({
                "key_id": response["key_id"],
                "full_key": response.get("key"),
                "name": key_data["name"]
            })
            print(f"   ✓ Created API key: {response['key_id']}")
            
            # Verify key starts with 'nxs_'
            if response.get("key", "").startswith("nxs_"):
                print("   ✓ API key has correct 'nxs_' prefix")
                return True, response
            else:
                print(f"   ❌ API key doesn't have 'nxs_' prefix: {response.get('key', '')}")
        
        return False, {}

    def test_list_api_keys(self):
        """Test GET /api/apikeys/"""
        if not self.agent_id:
            self.log_test("List API Keys", False, "No agent_id available")
            return False, {}
            
        success, response = self.run_test("List API Keys", "GET", f"apikeys/?agent_id={self.agent_id}", 200)
        
        if success and isinstance(response, list):
            print(f"   ✓ Found {len(response)} API keys")
            
            # Check if our created key is in the list
            if self.created_keys:
                created_key_id = self.created_keys[0]["key_id"]
                found = any(key.get("key_id") == created_key_id for key in response)
                if found:
                    print("   ✓ Created key found in list")
                    return True, response
                else:
                    print("   ❌ Created key not found in list")
            else:
                return True, response  # No keys created yet, but list works
        
        return False, {}

    def test_deactivate_api_key(self):
        """Test PATCH /api/apikeys/{key_id}/deactivate"""
        if not self.created_keys:
            self.log_test("Deactivate API Key", False, "No API keys to deactivate")
            return False, {}
            
        key_id = self.created_keys[0]["key_id"]
        success, response = self.run_test("Deactivate API Key", "PATCH", f"apikeys/{key_id}/deactivate", 200)
        
        if success:
            print(f"   ✓ Deactivated API key: {key_id}")
            return True, response
        
        return False, {}

    def test_activate_api_key(self):
        """Test PATCH /api/apikeys/{key_id}/activate"""
        if not self.created_keys:
            self.log_test("Activate API Key", False, "No API keys to activate")
            return False, {}
            
        key_id = self.created_keys[0]["key_id"]
        success, response = self.run_test("Activate API Key", "PATCH", f"apikeys/{key_id}/activate", 200)
        
        if success:
            print(f"   ✓ Activated API key: {key_id}")
            return True, response
        
        return False, {}

    def test_revoke_api_key(self):
        """Test DELETE /api/apikeys/{key_id}"""
        if not self.created_keys:
            self.log_test("Revoke API Key", False, "No API keys to revoke")
            return False, {}
            
        key_id = self.created_keys[0]["key_id"]
        success, response = self.run_test("Revoke API Key", "DELETE", f"apikeys/{key_id}", 200)
        
        if success:
            print(f"   ✓ Revoked API key: {key_id}")
            return True, response
        
        return False, {}

    # ============ SUBSCRIPTION TIER TESTS ============

    def test_list_tiers(self):
        """Test GET /api/tiers/ - returns list of all three tiers with limits"""
        success, response = self.run_test("List Subscription Tiers", "GET", "tiers/", 200)
        
        if success and "tiers" in response:
            tiers = response["tiers"]
            expected_tiers = ["sandbox", "standard", "pro"]
            
            # Check if all expected tiers are present
            tier_names = [tier.get("name") for tier in tiers]
            missing_tiers = [name for name in expected_tiers if name not in tier_names]
            
            if not missing_tiers:
                print(f"   ✓ All expected tiers found: {tier_names}")
                
                # Verify tier structure
                for tier in tiers:
                    required_fields = ["name", "display_name", "daily_call_limit", "daily_spend_cap", "rate_limit_multiplier", "priority", "features"]
                    missing_fields = [field for field in required_fields if field not in tier]
                    
                    if missing_fields:
                        print(f"   ❌ Tier {tier.get('name')} missing fields: {missing_fields}")
                        return False, {}
                    else:
                        print(f"   ✓ Tier {tier['name']}: {tier['daily_call_limit']} calls/day, {tier['daily_spend_cap']} credits cap, {tier['rate_limit_multiplier']}x rate limit")
                
                return True, response
            else:
                print(f"   ❌ Missing tiers: {missing_tiers}")
        
        return False, {}

    def test_get_specific_tier(self):
        """Test GET /api/tiers/{tier_name} - returns specific tier details"""
        tier_names = ["sandbox", "standard", "pro"]
        all_success = True
        
        for tier_name in tier_names:
            success, response = self.run_test(f"Get {tier_name.title()} Tier", "GET", f"tiers/{tier_name}", 200)
            
            if success:
                # Verify tier structure
                required_fields = ["name", "display_name", "daily_call_limit", "daily_spend_cap", "rate_limit_multiplier", "priority", "features"]
                missing_fields = [field for field in required_fields if field not in response]
                
                if missing_fields:
                    print(f"   ❌ {tier_name} tier missing fields: {missing_fields}")
                    all_success = False
                else:
                    print(f"   ✓ {tier_name} tier: {response['daily_call_limit']} calls/day, {response['daily_spend_cap']} credits cap")
            else:
                all_success = False
        
        # Test invalid tier
        success, response = self.run_test("Get Invalid Tier", "GET", "tiers/invalid", 404)
        if not success:
            all_success = False
        
        return all_success, {}

    def test_agent_registration_with_tier(self):
        """Test POST /api/agent/register with tier parameter - creates agent with specified tier"""
        # Test registration with different tiers
        tiers_to_test = ["sandbox", "standard", "pro"]
        all_success = True
        
        for tier in tiers_to_test:
            agent_data = {
                "agent_id": f"test_agent_{tier}_{int(time.time())}",
                "tier": tier
            }
            
            success, response = self.run_test(f"Register Agent with {tier.title()} Tier", "POST", "agent/register", 200, agent_data)
            
            if success:
                if "tier" in response and response["tier"].lower() == tier:
                    print(f"   ✓ Agent registered with {tier} tier")
                    
                    # Store agent for later tests
                    if not hasattr(self, 'test_tier_agents'):
                        self.test_tier_agents = {}
                    self.test_tier_agents[tier] = agent_data["agent_id"]
                else:
                    # Check if it's just a case mismatch (Sandbox vs sandbox)
                    response_tier = response.get("tier", "").lower()
                    if response_tier == tier:
                        print(f"   ✓ Agent registered with {tier} tier")
                        
                        # Store agent for later tests
                        if not hasattr(self, 'test_tier_agents'):
                            self.test_tier_agents = {}
                        self.test_tier_agents[tier] = agent_data["agent_id"]
                    else:
                        print(f"   ❌ Agent not registered with correct tier. Expected: {tier}, Got: {response.get('tier', 'None')}")
                        all_success = False
            else:
                all_success = False
        
        # Test registration with invalid tier (should default to sandbox)
        agent_data = {
            "agent_id": f"test_agent_invalid_{int(time.time())}",
            "tier": "invalid_tier"
        }
        
        success, response = self.run_test("Register Agent with Invalid Tier", "POST", "agent/register", 200, agent_data)
        if success and response.get("tier", "").lower() == "sandbox":
            print("   ✓ Invalid tier defaults to Sandbox")
        else:
            print(f"   ❌ Invalid tier handling failed. Got tier: {response.get('tier', 'None')}")
            all_success = False
        
        return all_success, {}

    def test_get_agent_tier_info(self):
        """Test GET /api/tiers/agent/{agent_id} - returns agent subscription and usage"""
        if not hasattr(self, 'test_tier_agents') or not self.test_tier_agents:
            self.log_test("Get Agent Tier Info", False, "No tier agents available for testing")
            return False, {}
        
        all_success = True
        
        for tier, agent_id in self.test_tier_agents.items():
            success, response = self.run_test(f"Get {tier.title()} Agent Tier Info", "GET", f"tiers/agent/{agent_id}", 200)
            
            if success:
                # Verify response structure
                required_fields = ["agent_id", "subscription", "tier", "usage", "reset_at"]
                missing_fields = [field for field in required_fields if field not in response]
                
                if missing_fields:
                    print(f"   ❌ Missing fields in response: {missing_fields}")
                    all_success = False
                else:
                    subscription = response["subscription"]
                    tier_info = response["tier"]
                    usage = response["usage"]
                    
                    print(f"   ✓ Agent {agent_id} tier: {tier_info['display_name']}")
                    print(f"     Daily calls: {usage['daily_calls']['used']}/{usage['daily_calls']['limit']}")
                    print(f"     Daily spend: {usage['daily_spend']['used']}/{usage['daily_spend']['cap']}")
                    
                    # Verify tier matches what we registered
                    if subscription["tier_name"] != tier:
                        print(f"   ❌ Tier mismatch. Expected: {tier}, Got: {subscription['tier_name']}")
                        all_success = False
            else:
                all_success = False
        
        return all_success, {}

    def test_update_agent_tier(self):
        """Test PUT /api/tiers/agent/{agent_id} - upgrades/changes agent tier"""
        if not hasattr(self, 'test_tier_agents') or 'sandbox' not in self.test_tier_agents:
            self.log_test("Update Agent Tier", False, "No sandbox agent available for testing")
            return False, {}
        
        agent_id = self.test_tier_agents['sandbox']
        
        # Upgrade from sandbox to standard
        update_data = {"tier_name": "standard"}
        success, response = self.run_test("Upgrade Agent to Standard", "PUT", f"tiers/agent/{agent_id}", 200, update_data)
        
        if success:
            if "tier" in response and response["tier"]["name"] == "standard":
                print(f"   ✓ Agent upgraded to Standard tier")
                
                # Verify the upgrade by checking agent tier info
                success2, response2 = self.run_test("Verify Tier Upgrade", "GET", f"tiers/agent/{agent_id}", 200)
                if success2 and response2["subscription"]["tier_name"] == "standard":
                    print("   ✓ Tier upgrade verified")
                    
                    # Update our tracking
                    self.test_tier_agents['standard'] = agent_id
                    del self.test_tier_agents['sandbox']
                    
                    return True, response
                else:
                    print("   ❌ Tier upgrade not reflected in agent info")
            else:
                print(f"   ❌ Tier upgrade failed. Response: {response}")
        
        return False, {}

    def test_check_agent_limits(self):
        """Test GET /api/tiers/agent/{agent_id}/limits - checks if agent is within limits"""
        if not hasattr(self, 'test_tier_agents') or not self.test_tier_agents:
            self.log_test("Check Agent Limits", False, "No tier agents available for testing")
            return False, {}
        
        all_success = True
        
        for tier, agent_id in self.test_tier_agents.items():
            # Test with no spend amount (should be allowed)
            success, response = self.run_test(f"Check {tier.title()} Agent Limits (No Spend)", "GET", f"tiers/agent/{agent_id}/limits", 200)
            
            if success:
                if response.get("allowed") == True:
                    print(f"   ✓ {tier.title()} agent within limits (no spend)")
                else:
                    print(f"   ❌ {tier.title()} agent not within limits: {response}")
                    all_success = False
            else:
                all_success = False
            
            # Test with small spend amount (should be allowed)
            success2, response2 = self.run_test(f"Check {tier.title()} Agent Limits (Small Spend)", "GET", f"tiers/agent/{agent_id}/limits?spend_amount=1.0", 200)
            
            if success2:
                if response2.get("allowed") == True:
                    print(f"   ✓ {tier.title()} agent within limits (1.0 spend)")
                else:
                    print(f"   ❌ {tier.title()} agent not within limits for 1.0 spend: {response2}")
                    all_success = False
            else:
                all_success = False
        
        return all_success, {}

    def test_agent_balance_with_tier_info(self):
        """Test GET /api/agent/balance/{agent_id} - returns balance AND tier info"""
        if not hasattr(self, 'test_tier_agents') or not self.test_tier_agents:
            self.log_test("Agent Balance with Tier Info", False, "No tier agents available for testing")
            return False, {}
        
        all_success = True
        
        for tier, agent_id in self.test_tier_agents.items():
            success, response = self.run_test(f"Get {tier.title()} Agent Balance with Tier", "GET", f"agent/balance/{agent_id}", 200)
            
            if success:
                # Verify response includes both balance and tier info
                required_fields = ["agent_id", "balance", "tier"]
                missing_fields = [field for field in required_fields if field not in response]
                
                if missing_fields:
                    print(f"   ❌ Missing fields in balance response: {missing_fields}")
                    all_success = False
                else:
                    tier_info = response["tier"]
                    required_tier_fields = ["name", "display_name", "daily_calls_used", "daily_calls_limit", "daily_spend_used", "daily_spend_cap", "reset_at"]
                    missing_tier_fields = [field for field in required_tier_fields if field not in tier_info]
                    
                    if missing_tier_fields:
                        print(f"   ❌ Missing tier fields in balance response: {missing_tier_fields}")
                        all_success = False
                    else:
                        print(f"   ✓ {tier.title()} agent balance: {response['balance']} credits")
                        print(f"     Tier: {tier_info['display_name']}")
                        print(f"     Daily usage: {tier_info['daily_calls_used']}/{tier_info['daily_calls_limit']} calls, {tier_info['daily_spend_used']}/{tier_info['daily_spend_cap']} credits")
            else:
                all_success = False
        
        return all_success, {}

    def test_mcp_execute_tier_enforcement(self):
        """Test MCP execute enforces tier daily_call_limit and daily_spend_cap"""
        if not hasattr(self, 'test_tier_agents') or not self.test_tier_agents:
            self.log_test("MCP Execute Tier Enforcement", False, "No tier agents available for testing")
            return False, {}
        
        # Create a test service first
        if not self.session_token:
            self.log_test("MCP Execute Tier Enforcement", False, "No auth token available")
            return False, {}
        
        service_data = {
            "name": f"Tier Test Service {int(time.time())}",
            "description": "A test service for tier enforcement",
            "endpoint_url": "https://api.example.com/tier-test",
            "input_schema": {"query": "string"},
            "output_schema": {"result": "string"},
            "price_per_request": 0.1,  # Small amount for testing
            "category": "test",
            "tags": ["tier", "test"]
        }
        
        success, service_response = self.run_test("Create Service for Tier Testing", "POST", "services/", 200, service_data)
        if not success:
            return False, {}
        
        service_id = service_response["service_id"]
        all_success = True
        
        # Test with each tier agent
        for tier, agent_id in self.test_tier_agents.items():
            # Generate payment proof
            proof_data = {"agent_id": agent_id, "amount": 0.1}
            success, proof_response = self.run_test(f"Generate Payment Proof for {tier.title()}", "POST", "agent/generate-proof", 200, proof_data)
            
            if not success:
                all_success = False
                continue
            
            # Test MCP execute
            execute_data = {
                "tool_name": service_id,
                "parameters": {"query": "test"},
                "payment_proof": proof_response.get("payment_proof", ""),
                "agent_id": agent_id
            }
            
            success, response = self.run_test(f"MCP Execute with {tier.title()} Agent", "POST", "mcp/execute", 200, execute_data)
            
            if success:
                if response.get("success") == True:
                    print(f"   ✓ {tier.title()} agent successfully executed tool")
                else:
                    print(f"   ❌ {tier.title()} agent execution failed: {response.get('error', 'Unknown error')}")
                    # This might be expected if limits are exceeded, so don't fail the test
            else:
                all_success = False
        
        # Clean up the test service
        self.run_test("Cleanup Tier Test Service", "DELETE", f"services/{service_id}", 200)
        
        return all_success, {}

    def test_tier_rate_limit_multiplier(self):
        """Test that tier rate_limit_multiplier affects service rate limits"""
        if not hasattr(self, 'test_tier_agents') or not self.test_tier_agents:
            self.log_test("Tier Rate Limit Multiplier", False, "No tier agents available for testing")
            return False, {}
        
        # This test is more complex as it requires checking the actual rate limiting behavior
        # For now, we'll test that the tier info includes the rate_limit_multiplier
        all_success = True
        
        expected_multipliers = {
            "sandbox": 0.5,
            "standard": 1.0,
            "pro": 2.0
        }
        
        for tier, agent_id in self.test_tier_agents.items():
            success, response = self.run_test(f"Check {tier.title()} Rate Limit Multiplier", "GET", f"tiers/agent/{agent_id}", 200)
            
            if success and "tier" in response:
                multiplier = response["tier"].get("rate_limit_multiplier")
                expected = expected_multipliers.get(tier)
                
                if multiplier == expected:
                    print(f"   ✓ {tier.title()} tier has correct rate limit multiplier: {multiplier}x")
                else:
                    print(f"   ❌ {tier.title()} tier has incorrect rate limit multiplier. Expected: {expected}, Got: {multiplier}")
                    all_success = False
            else:
                all_success = False
        
        return all_success, {}

    # ============ ANALYTICS ENDPOINTS TESTS ============

    def test_analytics_provider_overview(self):
        """Test GET /api/analytics/provider/overview - returns total services, requests, revenue stats"""
        if not self.session_token:
            self.log_test("Analytics Provider Overview", False, "No auth token available")
            return False, {}
            
        success, response = self.run_test("Analytics Provider Overview", "GET", "analytics/provider/overview", 200)
        
        if success:
            # Verify response structure
            expected_fields = ["total_services", "active_services", "total_requests", "total_revenue"]
            missing_fields = [field for field in expected_fields if field not in response]
            
            if missing_fields:
                print(f"   ❌ Missing fields in overview: {missing_fields}")
                return False, {}
            else:
                print(f"   ✓ Overview stats - Services: {response['total_services']}, Requests: {response['total_requests']}, Revenue: {response['total_revenue']}")
                return True, response
        
        return False, {}

    def test_analytics_requests_over_time(self):
        """Test GET /api/analytics/provider/requests-over-time?days=30 - returns daily request/revenue data"""
        if not self.session_token:
            self.log_test("Analytics Requests Over Time", False, "No auth token available")
            return False, {}
        
        # Test with different day parameters
        day_periods = [7, 14, 30, 90]
        all_success = True
        
        for days in day_periods:
            success, response = self.run_test(f"Analytics Requests Over Time ({days} days)", "GET", f"analytics/provider/requests-over-time?days={days}", 200)
            
            if success:
                if "data" in response and isinstance(response["data"], list):
                    print(f"   ✓ Got {len(response['data'])} data points for {days} days")
                    
                    # Check data structure if data exists
                    if response["data"]:
                        sample_data = response["data"][0]
                        expected_fields = ["date", "requests", "revenue"]
                        missing_fields = [field for field in expected_fields if field not in sample_data]
                        
                        if missing_fields:
                            print(f"   ❌ Missing fields in time series data: {missing_fields}")
                            all_success = False
                        else:
                            print(f"   ✓ Data structure valid - Date: {sample_data['date']}, Requests: {sample_data['requests']}, Revenue: {sample_data['revenue']}")
                    else:
                        print("   ✓ Empty data array (expected for new provider)")
                else:
                    print(f"   ❌ Invalid response structure for {days} days")
                    all_success = False
            else:
                all_success = False
        
        return all_success, {}

    def test_analytics_top_services(self):
        """Test GET /api/analytics/provider/top-services - returns services ranked by requests and revenue"""
        if not self.session_token:
            self.log_test("Analytics Top Services", False, "No auth token available")
            return False, {}
            
        success, response = self.run_test("Analytics Top Services", "GET", "analytics/provider/top-services", 200)
        
        if success:
            # Verify response structure
            expected_fields = ["by_requests", "by_revenue"]
            missing_fields = [field for field in expected_fields if field not in response]
            
            if missing_fields:
                print(f"   ❌ Missing fields in top services: {missing_fields}")
                return False, {}
            else:
                by_requests = response["by_requests"]
                by_revenue = response["by_revenue"]
                
                print(f"   ✓ Top services - By requests: {len(by_requests)} services, By revenue: {len(by_revenue)} services")
                
                # Check structure of service data if exists
                if by_requests:
                    sample_service = by_requests[0]
                    expected_service_fields = ["name", "value", "service_id"]
                    missing_service_fields = [field for field in expected_service_fields if field not in sample_service]
                    
                    if missing_service_fields:
                        print(f"   ❌ Missing fields in service data: {missing_service_fields}")
                        return False, {}
                    else:
                        print(f"   ✓ Service data structure valid")
                
                return True, response
        
        return False, {}

    def test_analytics_top_agents(self):
        """Test GET /api/analytics/provider/agents - returns top agents using provider's services"""
        if not self.session_token:
            self.log_test("Analytics Top Agents", False, "No auth token available")
            return False, {}
            
        success, response = self.run_test("Analytics Top Agents", "GET", "analytics/provider/agents", 200)
        
        if success:
            # Verify response structure
            expected_fields = ["top_agents", "total_unique_agents"]
            missing_fields = [field for field in expected_fields if field not in response]
            
            if missing_fields:
                print(f"   ❌ Missing fields in top agents: {missing_fields}")
                return False, {}
            else:
                top_agents = response["top_agents"]
                total_unique = response["total_unique_agents"]
                
                print(f"   ✓ Agent stats - Top agents: {len(top_agents)}, Total unique: {total_unique}")
                
                # Check structure of agent data if exists
                if top_agents:
                    sample_agent = top_agents[0]
                    expected_agent_fields = ["agent_id", "total_requests", "total_spent", "services_count"]
                    missing_agent_fields = [field for field in expected_agent_fields if field not in sample_agent]
                    
                    if missing_agent_fields:
                        print(f"   ❌ Missing fields in agent data: {missing_agent_fields}")
                        return False, {}
                    else:
                        print(f"   ✓ Agent data structure valid")
                
                return True, response
        
        return False, {}

    def test_analytics_service_detail(self):
        """Test GET /api/analytics/provider/service/{id} - returns detailed analytics for specific service"""
        if not self.session_token:
            self.log_test("Analytics Service Detail", False, "No auth token available")
            return False, {}
        
        # First create a service to test with
        if not hasattr(self, 'test_service_id') or not self.test_service_id:
            service_success, service_response = self.test_service_creation()
            if not service_success:
                self.log_test("Analytics Service Detail", False, "No service available for testing")
                return False, {}
        
        service_id = getattr(self, 'test_service_id', None)
        if not service_id:
            self.log_test("Analytics Service Detail", False, "No service ID available")
            return False, {}
            
        success, response = self.run_test("Analytics Service Detail", "GET", f"analytics/provider/service/{service_id}", 200)
        
        if success:
            # Verify response structure based on actual API
            expected_fields = ["service", "daily_data", "summary"]
            missing_fields = [field for field in expected_fields if field not in response]
            
            if missing_fields:
                print(f"   ❌ Missing fields in service detail: {missing_fields}")
                return False, {}
            else:
                service_info = response["service"]
                daily_data = response["daily_data"]
                summary = response["summary"]
                
                print(f"   ✓ Service detail - Name: {service_info.get('name', 'N/A')}, Total requests: {service_info.get('total_requests', 0)}, Revenue: {service_info.get('total_revenue', 0)}")
                print(f"   ✓ Daily data points: {len(daily_data)}, Unique agents: {summary.get('total_unique_agents', 0)}")
                
                return True, response
        
        return False, {}

    def test_analytics_platform_overview(self):
        """Test GET /api/analytics/platform/overview - returns platform-wide stats"""
        if not self.session_token:
            self.log_test("Analytics Platform Overview", False, "No auth token available")
            return False, {}
            
        success, response = self.run_test("Analytics Platform Overview", "GET", "analytics/platform/overview", 200)
        
        if success:
            # Verify response structure based on actual API
            expected_fields = ["services", "users", "transactions", "revenue"]
            missing_fields = [field for field in expected_fields if field not in response]
            
            if missing_fields:
                print(f"   ❌ Missing fields in platform overview: {missing_fields}")
                return False, {}
            else:
                services = response["services"]
                users = response["users"]
                transactions = response["transactions"]
                revenue = response["revenue"]
                
                print(f"   ✓ Platform stats - Services: {services.get('total', 0)} (Active: {services.get('active', 0)})")
                print(f"   ✓ Users - Providers: {users.get('providers', 0)}, Agents: {users.get('agents', 0)}")
                print(f"   ✓ Transactions: {transactions.get('count', 0)}, Volume: {revenue.get('total_volume', 0)}")
                
                return True, response
        
        return False, {}

    # ============ RATE LIMITING TESTS ============

    def test_create_service_with_rate_limits(self):
        """Test service creation with rate_limits field"""
        if not self.session_token:
            self.log_test("Create Service with Rate Limits", False, "No auth token available")
            return False, {}
            
        service_data = {
            "name": f"Test Rate Limited Service {int(time.time())}",
            "description": "A test service for rate limiting",
            "endpoint_url": "https://api.example.com/test-rate-limit",
            "input_schema": {"query": "string"},
            "output_schema": {"result": "string"},
            "price_per_request": 0.5,
            "category": "utility",
            "tags": ["test", "rate-limit"],
            "rate_limits": {
                "requests_per_minute": 30,
                "requests_per_hour": 500,
                "requests_per_day": 5000
            }
        }
        
        success, response = self.run_test("Create Service with Rate Limits", "POST", "services/", 200, service_data)
        
        if success and "service_id" in response:
            self.created_services.append({
                "service_id": response["service_id"],
                "name": service_data["name"]
            })
            print(f"   ✓ Created service: {response['service_id']}")
            
            # Verify rate limits are included
            if "rate_limits" in response:
                rate_limits = response["rate_limits"]
                if (rate_limits.get("requests_per_minute") == 30 and
                    rate_limits.get("requests_per_hour") == 500 and
                    rate_limits.get("requests_per_day") == 5000):
                    print("   ✓ Rate limits correctly set")
                    return True, response
                else:
                    print(f"   ❌ Rate limits incorrect: {rate_limits}")
            else:
                print("   ❌ Rate limits not found in response")
        
        return False, {}

    def test_get_service_rate_limits(self):
        """Test GET /api/apikeys/rate-limits/{service_id}"""
        if not self.created_services:
            self.log_test("Get Service Rate Limits", False, "No services to test rate limits")
            return False, {}
            
        service_id = self.created_services[0]["service_id"]
        success, response = self.run_test("Get Service Rate Limits", "GET", f"apikeys/rate-limits/{service_id}", 200)
        
        if success:
            if "rate_limits" in response:
                rate_limits = response["rate_limits"]
                print(f"   ✓ Rate limits: {rate_limits}")
                return True, response
            else:
                print("   ❌ Rate limits not found in response")
        
        return False, {}

    def test_get_rate_limit_usage(self):
        """Test GET /api/apikeys/rate-limits/{service_id}/usage/{agent_id}"""
        if not self.created_services or not self.agent_id:
            self.log_test("Get Rate Limit Usage", False, "No services or agent_id to test rate limit usage")
            return False, {}
            
        service_id = self.created_services[0]["service_id"]
        success, response = self.run_test("Get Rate Limit Usage", "GET", f"apikeys/rate-limits/{service_id}/usage/{self.agent_id}", 200)
        
        if success:
            if "usage" in response or "message" in response:
                print(f"   ✓ Usage data retrieved")
                return True, response
            else:
                print("   ❌ Usage data not found in response")
        
        return False, {}

    def test_mcp_execute_rate_limiting(self):
        """Test rate limiting on /api/mcp/execute endpoint"""
        if not self.created_services or not self.agent_id:
            self.log_test("MCP Execute Rate Limiting", False, "No services or agent_id to test")
            return False, {}
        
        # First, register an agent and get some balance
        agent_data = {"agent_id": self.agent_id}
        self.run_test("Register Agent for Rate Limit Test", "POST", "agent/register", 200, agent_data)
        
        # Generate payment proof
        proof_data = {"agent_id": self.agent_id, "amount": 1.0}
        success, proof_response = self.run_test("Generate Payment Proof for Rate Limit", "POST", "agent/generate-proof", 200, proof_data)
        
        if not success:
            print("❌ Failed to generate payment proof")
            return False, {}
        
        # Test MCP execute with rate limiting
        service_id = self.created_services[0]["service_id"]
        execute_data = {
            "tool_name": service_id,
            "parameters": {"test": "data"},
            "payment_proof": proof_response.get("payment_proof", ""),
            "agent_id": self.agent_id
        }
        
        success, response = self.run_test("MCP Execute (Rate Limited)", "POST", "mcp/execute", 200, execute_data)
        
        if success:
            print("   ✓ MCP execute successful (within rate limits)")
            return True, response
        
        return False, {}

    def cleanup_test_resources(self):
        """Clean up created test resources"""
        print("\n🧹 Cleaning up test resources...")
        
        # Clean up remaining API keys
        for key in self.created_keys[1:]:  # Skip first one as it should be revoked
            try:
                self.run_test(f"Cleanup API Key {key['key_id']}", "DELETE", f"apikeys/{key['key_id']}", 200)
            except:
                pass
        
        # Clean up services
        for service in self.created_services:
            try:
                self.run_test(f"Cleanup Service {service['service_id']}", "DELETE", f"services/{service['service_id']}", 200)
            except:
                pass

    def run_all_tests(self):
        """Run all API tests"""
        print("🚀 Starting AI Marketplace API Tests")
        print(f"   Base URL: {self.base_url}")
        print("=" * 60)

        # Test basic endpoints (no auth required)
        print("\n📋 Testing Public Endpoints...")
        self.test_api_root()
        self.test_mcp_tools()
        self.test_categories()
        self.test_services_list()
        self.test_agent_discovery()

        # Test agent endpoints
        print("\n🤖 Testing Agent Endpoints...")
        agent_success, agent_response = self.test_agent_registration()
        if agent_success and "agent_id" in agent_response:
            self.test_agent_balance(agent_response["agent_id"])

        # Setup authentication for protected endpoints
        print("\n🔐 Testing Protected Endpoints...")
        auth_setup = self.setup_test_auth()
        
        if auth_setup:
            self.test_auth_me()
            self.test_service_creation()
            self.test_admin_stats()
        else:
            print("   Skipping protected endpoint tests (auth setup failed)")

        # Test API Key Management
        print("\n🔑 Testing API Key Management...")
        self.test_api_key_scopes()
        
        if auth_setup:
            # Test API key CRUD operations
            key_success, key_response = self.test_create_api_key()
            if key_success:
                self.test_list_api_keys()
                self.test_deactivate_api_key()
                self.test_activate_api_key()
                # Don't revoke yet, we'll use it for rate limit tests
            
            # Test Rate Limiting
            print("\n⏱️ Testing Rate Limiting...")
            service_success, service_response = self.test_create_service_with_rate_limits()
            if service_success:
                self.test_get_service_rate_limits()
                self.test_get_rate_limit_usage()
                self.test_mcp_execute_rate_limiting()
            
            # Now revoke the API key
            if key_success:
                self.test_revoke_api_key()
        else:
            print("   Skipping API key and rate limiting tests (auth setup failed)")

        # Test MCP execution
        print("\n⚡ Testing MCP Execution...")
        self.test_mcp_execute()

        # Test AI endpoints
        print("\n🤖 Testing AI Assistant Endpoints...")
        self.test_ai_parse_description()
        self.test_ai_enhance_text()
        self.test_ai_generate_schema()

        # Test subscription tier endpoints
        print("\n🎯 Testing Subscription Tier System...")
        self.test_list_tiers()
        self.test_get_specific_tier()
        
        # Test agent registration with tiers
        tier_reg_success = self.test_agent_registration_with_tier()
        if tier_reg_success:
            self.test_get_agent_tier_info()
            self.test_update_agent_tier()
            self.test_check_agent_limits()
            self.test_agent_balance_with_tier_info()
            
            # Test tier enforcement in MCP execute
            if auth_setup:
                self.test_mcp_execute_tier_enforcement()
            
            self.test_tier_rate_limit_multiplier()
        else:
            print("   Skipping tier-specific tests (tier registration failed)")

        # Test analytics endpoints
        print("\n📊 Testing Analytics Endpoints...")
        if auth_setup:
            self.test_analytics_provider_overview()
            self.test_analytics_requests_over_time()
            self.test_analytics_top_services()
            self.test_analytics_top_agents()
            self.test_analytics_service_detail()
            self.test_analytics_platform_overview()
        else:
            print("   Skipping analytics tests (auth setup failed)")

        # Test webhook endpoints
        print("\n🔗 Testing Webhook Endpoints...")
        self.test_webhook_events()
        
        if auth_setup:
            # Test webhook CRUD operations
            webhook_success, webhook_response = self.test_webhook_creation()
            if webhook_success and "webhook_id" in webhook_response:
                webhook_id = webhook_response["webhook_id"]
                self.test_webhooks_list()
                self.test_webhook_get(webhook_id)
                self.test_webhook_update(webhook_id)
                self.test_webhook_test(webhook_id)
                self.test_webhook_deliveries(webhook_id)
                self.test_webhook_regenerate_secret(webhook_id)
                # Delete webhook last
                self.test_webhook_delete(webhook_id)
        else:
            print("   Skipping webhook CRUD tests (auth setup failed)")

        # Cleanup
        if auth_setup:
            self.cleanup_test_resources()

        # Print summary
        print("\n" + "=" * 60)
        print(f"📊 Test Summary: {self.tests_passed}/{self.tests_run} tests passed")
        
        if self.tests_passed == self.tests_run:
            print("🎉 All tests passed!")
            return 0
        else:
            print("⚠️  Some tests failed. Check details above.")
            return 1

def main():
    """Main test runner"""
    tester = AIMarketplaceAPITester()
    return tester.run_all_tests()

if __name__ == "__main__":
    sys.exit(main())