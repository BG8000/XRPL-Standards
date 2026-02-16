#!/usr/bin/env python3

import requests
import json
import time
from datetime import datetime
import pymongo

class WebhookIntegrationTester:
    def __init__(self, base_url="https://agent-marketplace-26.preview.emergentagent.com"):
        self.base_url = base_url
        self.api_url = f"{base_url}/api"
        self.session_token = None
        self.user_id = None
        self.service_id = None
        self.webhook_id = None
        self.agent_id = None

    def setup_test_auth(self):
        """Create test user and session"""
        print("🔧 Setting up test authentication...")
        
        try:
            client = pymongo.MongoClient("mongodb://localhost:27017")
            db = client["test_database"]
            
            timestamp = int(datetime.now().timestamp() * 1000)
            self.user_id = f"test_user_{timestamp}"
            test_email = f"test.user.{timestamp}@example.com"
            
            now = datetime.now()
            expires_at = now.replace(year=2027)
            
            user_doc = {
                "user_id": self.user_id,
                "email": test_email,
                "name": "Test User",
                "picture": "https://via.placeholder.com/150",
                "role": "provider",
                "created_at": now.isoformat()
            }
            
            db.users.insert_one(user_doc)
            
            self.session_token = f"test_session_{timestamp}"
            session_doc = {
                "user_id": self.user_id,
                "session_token": self.session_token,
                "expires_at": expires_at.isoformat(),
                "created_at": now.isoformat()
            }
            
            db.user_sessions.insert_one(session_doc)
            
            print(f"   Created test user: {self.user_id}")
            return True
            
        except Exception as e:
            print(f"   Failed to setup auth: {e}")
            return False

    def create_test_service(self):
        """Create a test service"""
        print("📦 Creating test service...")
        
        service_data = {
            "name": f"Webhook Test Service {int(datetime.now().timestamp())}",
            "description": "A test service for webhook integration testing",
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
            "tags": ["test", "webhook"]
        }
        
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.session_token}'
        }
        
        try:
            response = requests.post(
                f"{self.api_url}/services/",
                json=service_data,
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                self.service_id = data["service_id"]
                print(f"   Service created: {self.service_id}")
                return True
            else:
                print(f"   Failed to create service: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"   Error creating service: {e}")
            return False

    def create_test_webhook(self):
        """Create a test webhook"""
        print("🔗 Creating test webhook...")
        
        webhook_data = {
            "url": "https://webhook.site/unique-id-test",  # This is a test webhook URL
            "events": ["service.called", "payment.received"],
            "is_active": True
        }
        
        headers = {
            'Content-Type': 'application/json',
            'Authorization': f'Bearer {self.session_token}'
        }
        
        try:
            response = requests.post(
                f"{self.api_url}/webhooks/",
                json=webhook_data,
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                self.webhook_id = data["webhook_id"]
                print(f"   Webhook created: {self.webhook_id}")
                return True
            else:
                print(f"   Failed to create webhook: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"   Error creating webhook: {e}")
            return False

    def register_test_agent(self):
        """Register a test agent"""
        print("🤖 Registering test agent...")
        
        agent_data = {
            "agent_id": f"test_agent_{int(datetime.now().timestamp())}"
        }
        
        try:
            response = requests.post(
                f"{self.api_url}/agent/register",
                json=agent_data,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                self.agent_id = data["agent_id"]
                print(f"   Agent registered: {self.agent_id}")
                return True
            else:
                print(f"   Failed to register agent: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"   Error registering agent: {e}")
            return False

    def execute_service_via_mcp(self):
        """Execute the service via MCP to trigger webhooks"""
        print("⚡ Executing service via MCP to trigger webhooks...")
        
        # First generate payment proof
        proof_data = {
            "agent_id": self.agent_id,
            "amount": 1.0
        }
        
        try:
            proof_response = requests.post(
                f"{self.api_url}/agent/generate-proof",
                json=proof_data,
                timeout=10
            )
            
            if proof_response.status_code != 200:
                print(f"   Failed to generate payment proof: {proof_response.status_code}")
                return False
                
            proof_data = proof_response.json()
            
            # Now execute the service
            execute_data = {
                "tool_name": self.service_id,  # Use service_id as tool name
                "parameters": {"query": "test webhook trigger"},
                "payment_proof": proof_data["payment_proof"],
                "agent_id": self.agent_id
            }
            
            response = requests.post(
                f"{self.api_url}/mcp/execute",
                json=execute_data,
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get("success"):
                    print(f"   Service executed successfully: {data.get('transaction_id')}")
                    return True
                else:
                    print(f"   Service execution failed: {data.get('error')}")
                    return False
            else:
                print(f"   Failed to execute service: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"   Error executing service: {e}")
            return False

    def check_webhook_deliveries(self):
        """Check if webhook deliveries were created"""
        print("📬 Checking webhook deliveries...")
        
        headers = {
            'Authorization': f'Bearer {self.session_token}'
        }
        
        try:
            response = requests.get(
                f"{self.api_url}/webhooks/{self.webhook_id}/deliveries",
                headers=headers,
                timeout=10
            )
            
            if response.status_code == 200:
                deliveries = response.json()
                print(f"   Found {len(deliveries)} webhook deliveries")
                
                for delivery in deliveries:
                    print(f"   - Event: {delivery['event_type']}, Status: {delivery['status']}")
                    
                return len(deliveries) > 0
            else:
                print(f"   Failed to get deliveries: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"   Error checking deliveries: {e}")
            return False

    def test_webhook_integration(self):
        """Test complete webhook integration"""
        print("🚀 Testing Webhook Integration")
        print("=" * 50)
        
        # Setup
        if not self.setup_test_auth():
            return False
            
        if not self.create_test_service():
            return False
            
        if not self.create_test_webhook():
            return False
            
        if not self.register_test_agent():
            return False
        
        # Execute service to trigger webhooks
        if not self.execute_service_via_mcp():
            return False
            
        # Wait a bit for webhook delivery
        print("⏳ Waiting for webhook delivery...")
        time.sleep(3)
        
        # Check if webhooks were delivered
        if self.check_webhook_deliveries():
            print("✅ Webhook integration test PASSED")
            return True
        else:
            print("❌ Webhook integration test FAILED - No deliveries found")
            return False

def main():
    tester = WebhookIntegrationTester()
    success = tester.test_webhook_integration()
    return 0 if success else 1

if __name__ == "__main__":
    import sys
    sys.exit(main())