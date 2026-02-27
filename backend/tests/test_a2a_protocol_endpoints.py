"""
A2A Protocol Endpoint Tests
Tests for the new A2A agent-cards, agent-card, invoke, and seed-services endpoints.
All 28 AI services are exposed via A2A protocol with Masumi payment support.
"""

import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://masumi-payments.preview.emergentagent.com').rstrip('/')


class TestA2AAgentCards:
    """Tests for GET /api/a2a/agent-cards - list all services with A2A URLs"""
    
    def test_agent_cards_returns_200(self):
        """GET /api/a2a/agent-cards should return 200"""
        response = requests.get(f"{BASE_URL}/api/a2a/agent-cards")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print(f"PASS: /api/a2a/agent-cards returns 200")
    
    def test_agent_cards_returns_list(self):
        """GET /api/a2a/agent-cards should return a list of agents"""
        response = requests.get(f"{BASE_URL}/api/a2a/agent-cards")
        data = response.json()
        
        assert "agents" in data, "Response should have 'agents' key"
        assert isinstance(data["agents"], list), "'agents' should be a list"
        assert len(data["agents"]) >= 25, f"Expected at least 25 services, got {len(data['agents'])}"
        print(f"PASS: agent-cards returns {len(data['agents'])} agents")
    
    def test_agent_cards_has_proper_fields(self):
        """Each agent card should have proper A2A fields"""
        response = requests.get(f"{BASE_URL}/api/a2a/agent-cards")
        data = response.json()
        
        # Check first agent has all required fields
        first_agent = data["agents"][0]
        required_fields = ["id", "name", "description", "url", "agent_card_url", "price"]
        
        for field in required_fields:
            assert field in first_agent, f"Agent missing field: {field}"
        
        # Verify URLs are proper A2A invoke/agent-card URLs
        assert "/api/a2a/invoke/" in first_agent["url"], "url should contain /api/a2a/invoke/"
        assert "/api/a2a/agent-card/" in first_agent["agent_card_url"], "agent_card_url should contain /api/a2a/agent-card/"
        print(f"PASS: Agent cards have proper A2A fields")
    
    def test_agent_cards_protocol_info(self):
        """Response should have protocol info"""
        response = requests.get(f"{BASE_URL}/api/a2a/agent-cards")
        data = response.json()
        
        assert data.get("protocol") == "A2A", "Protocol should be A2A"
        assert "total" in data, "Response should have 'total' count"
        assert data["total"] >= 25, f"Total should be at least 25, got {data['total']}"
        print(f"PASS: Protocol is A2A with {data['total']} services")


class TestA2AIndividualAgentCard:
    """Tests for GET /api/a2a/agent-card/{service_slug} - full agent card"""
    
    def test_research_agent_card(self):
        """GET /api/a2a/agent-card/research should return full agent card"""
        response = requests.get(f"{BASE_URL}/api/a2a/agent-card/research")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["name"] == "AI Research Assistant", f"Name should be 'AI Research Assistant', got {data['name']}"
        assert data["protocol"] == "a2a", "Protocol should be 'a2a'"
        print(f"PASS: research agent card returns correct data")
    
    def test_sentiment_analysis_agent_card(self):
        """GET /api/a2a/agent-card/sentiment-analysis should return proper card"""
        response = requests.get(f"{BASE_URL}/api/a2a/agent-card/sentiment-analysis")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["name"] == "Sentiment Analysis API", f"Name should be 'Sentiment Analysis API', got {data['name']}"
        print(f"PASS: sentiment-analysis agent card returns correct data")
    
    def test_agent_card_has_skills(self):
        """Agent card should have skills array with input schema"""
        response = requests.get(f"{BASE_URL}/api/a2a/agent-card/research")
        data = response.json()
        
        assert "skills" in data, "Response should have 'skills' key"
        assert isinstance(data["skills"], list), "'skills' should be a list"
        assert len(data["skills"]) > 0, "Skills should not be empty"
        
        skill = data["skills"][0]
        assert "inputSchema" in skill, "Skill should have 'inputSchema'"
        assert "price" in skill, "Skill should have 'price'"
        print(f"PASS: Agent card has skills with input schema")
    
    def test_agent_card_has_authentication(self):
        """Agent card should have authentication info"""
        response = requests.get(f"{BASE_URL}/api/a2a/agent-card/research")
        data = response.json()
        
        assert "authentication" in data, "Response should have 'authentication' key"
        auth = data["authentication"]
        assert "schemes" in auth, "Auth should have 'schemes'"
        assert "masumi_payment" in auth["schemes"], "Auth schemes should include 'masumi_payment'"
        assert auth["header"] == "X-Payment-Proof", "Auth header should be 'X-Payment-Proof'"
        print(f"PASS: Agent card has proper authentication info")
    
    def test_agent_card_has_masumi_payment_info(self):
        """Agent card should have Masumi payment info (not x402)"""
        response = requests.get(f"{BASE_URL}/api/a2a/agent-card/research")
        data = response.json()
        
        skill = data["skills"][0]
        assert "payment" in skill, "Skill should have 'payment' info"
        payment = skill["payment"]
        
        assert payment["protocol"] == "masumi", f"Payment protocol should be 'masumi', got {payment['protocol']}"
        assert payment["chain"] == "cardano", f"Payment chain should be 'cardano', got {payment['chain']}"
        assert "/api/masumi/create-payment" in payment["endpoint"], "Payment endpoint should reference masumi"
        print(f"PASS: Agent card has proper Masumi payment info (not x402)")
    
    def test_agent_card_404_for_nonexistent(self):
        """GET /api/a2a/agent-card/nonexistent should return 404"""
        response = requests.get(f"{BASE_URL}/api/a2a/agent-card/nonexistent")
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print(f"PASS: Nonexistent agent card returns 404")


class TestA2AInvoke:
    """Tests for POST /api/a2a/invoke/{service_slug} - execute services"""
    
    def test_invoke_without_payment_returns_payment_required(self):
        """POST /api/a2a/invoke/research without X-Payment-Proof should return payment_required"""
        response = requests.post(
            f"{BASE_URL}/api/a2a/invoke/research",
            json={"topic": "AI agents"},
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["status"]["state"] == "payment_required", f"State should be 'payment_required', got {data['status']['state']}"
        print(f"PASS: Invoke without payment returns payment_required")
    
    def test_invoke_payment_required_has_masumi_instructions(self):
        """Payment required response should have Masumi payment instructions"""
        response = requests.post(
            f"{BASE_URL}/api/a2a/invoke/research",
            json={"topic": "test"},
            headers={"Content-Type": "application/json"}
        )
        data = response.json()
        
        assert "payment" in data, "Response should have 'payment' key"
        payment = data["payment"]
        
        assert payment["protocol"] == "masumi", f"Payment protocol should be 'masumi', got {payment['protocol']}"
        assert "/api/masumi/create-payment" in payment["create_endpoint"], "Should reference masumi create-payment"
        assert payment["header"] == "X-Payment-Proof", "Header should be X-Payment-Proof"
        print(f"PASS: Payment required response has Masumi instructions")
    
    def test_invoke_with_sandbox_returns_completed(self):
        """POST /api/a2a/invoke/sentiment-analysis with sandbox_test should execute"""
        response = requests.post(
            f"{BASE_URL}/api/a2a/invoke/sentiment-analysis",
            json={"text": "Great product! I love it!"},
            headers={
                "Content-Type": "application/json",
                "X-Payment-Proof": "sandbox_test"
            },
            timeout=60
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["status"]["state"] == "completed", f"State should be 'completed', got {data['status']['state']}"
        assert "output" in data, "Response should have 'output' with results"
        print(f"PASS: Sandbox invoke returns completed status")
    
    def test_invoke_sandbox_returns_sentiment_data(self):
        """Sandbox invoke should return actual sentiment data"""
        response = requests.post(
            f"{BASE_URL}/api/a2a/invoke/sentiment-analysis",
            json={"text": "This is terrible!"},
            headers={
                "Content-Type": "application/json",
                "X-Payment-Proof": "sandbox_test"
            },
            timeout=60
        )
        data = response.json()
        output = data.get("output", {})
        
        # Verify sentiment data structure
        assert "overall_sentiment" in output, "Output should have 'overall_sentiment'"
        assert "sentiment_scores" in output, "Output should have 'sentiment_scores'"
        assert "confidence" in output, "Output should have 'confidence'"
        print(f"PASS: Sandbox invoke returns actual sentiment data: {output['overall_sentiment']}")
    
    def test_invoke_invalid_service_returns_404(self):
        """POST /api/a2a/invoke/nonexistent should return 404"""
        response = requests.post(
            f"{BASE_URL}/api/a2a/invoke/nonexistent",
            json={"data": "test"},
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        print(f"PASS: Invoke for nonexistent service returns 404")


class TestA2ASeedServices:
    """Tests for POST /api/a2a/seed-services - seed/update services in DB"""
    
    def test_seed_services_returns_success(self):
        """POST /api/a2a/seed-services should seed services in DB"""
        response = requests.post(
            f"{BASE_URL}/api/a2a/seed-services",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["success"] == True, "Response should indicate success"
        assert data["total_services"] >= 25, f"Should have at least 25 services, got {data['total_services']}"
        print(f"PASS: Seed services successful with {data['total_services']} services")
    
    def test_seed_services_has_sample_urls(self):
        """Seed response should have sample A2A URLs"""
        response = requests.post(
            f"{BASE_URL}/api/a2a/seed-services",
            headers={"Content-Type": "application/json"}
        )
        data = response.json()
        
        assert "sample_a2a_endpoint" in data, "Response should have sample_a2a_endpoint"
        assert "sample_agent_card" in data, "Response should have sample_agent_card"
        assert "discovery_url" in data, "Response should have discovery_url"
        
        assert "/api/a2a/invoke/" in data["sample_a2a_endpoint"], "Sample endpoint should be A2A invoke URL"
        assert "/api/a2a/agent-card/" in data["sample_agent_card"], "Sample agent card should be agent-card URL"
        print(f"PASS: Seed response has sample A2A URLs")


class TestPreviousFeaturesStillWork:
    """Regression tests for previous features"""
    
    def test_health_endpoint(self):
        """GET /api/health should still work"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["status"] == "healthy", f"Status should be 'healthy', got {data['status']}"
        print(f"PASS: Health endpoint returns healthy")
    
    def test_revenue_dashboard_returns_mainnet(self):
        """GET /api/revenue/dashboard should return Mainnet data"""
        response = requests.get(f"{BASE_URL}/api/revenue/dashboard")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert data["network"] == "Mainnet", f"Network should be 'Mainnet', got {data['network']}"
        assert "overview" in data, "Response should have 'overview'"
        assert "wallet" in data, "Response should have 'wallet'"
        print(f"PASS: Revenue dashboard returns Mainnet data")


class TestA2AServiceCoverage:
    """Test that all expected services are available via A2A"""
    
    def test_all_key_services_have_agent_cards(self):
        """Verify key services are available via A2A"""
        key_services = [
            "research",
            "code-review",
            "sentiment-analysis",
            "summarize",
            "translate",
            "content-generator",
            "text-to-sql",
            "teammate",
            "mcp-bridge"
        ]
        
        for service in key_services:
            response = requests.get(f"{BASE_URL}/api/a2a/agent-card/{service}")
            assert response.status_code == 200, f"Agent card for {service} should return 200, got {response.status_code}"
        
        print(f"PASS: All {len(key_services)} key services have agent cards")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
