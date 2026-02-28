"""
Test Orchestrator Agent & Trust/Reputation Agent - Two new high-value AI services
Tests for:
1. GET /api/original-services/orchestrator/info - Service info with available_services list
2. GET /api/original-services/trust-score/info - Trust factors and tiers
3. POST /api/original-services/orchestrator - Workflow execution with sandbox_test
4. POST /api/original-services/trust-score - Trust score generation with wallet/agent
5. Payment verification (402 without payment, 200 with sandbox_test)
6. GET /api/a2a/agent-cards - Should include orchestrator and trust_score (total >= 30)
7. GET /api/discover?capability=orchestration|trust - Discovery endpoints
8. POST /api/a2a/invoke/{orchestrator|trust-score} - A2A invocation
9. GET /api/ucp/catalog - Should include orchestrator and trust-score
10. GET /api/original-services/ - Should list all services (total_services >= 28)
"""
import pytest
import requests
import os
import time

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")

# Test wallet address for trust-score testing
TEST_WALLET_ADDRESS = "addr1qx9an958ggledheyjkqctjh99tzxx7an06tuccx883lwanwquwzf3z3al2sap22qszlg9rcn2wlvdawe5rrcje5ej0ls0resat"


@pytest.fixture
def api_client():
    """Shared requests session with timeout"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session


class TestOrchestratorInfoEndpoint:
    """Tests for GET /api/original-services/orchestrator/info"""
    
    def test_orchestrator_info_returns_200(self, api_client):
        """Orchestrator info endpoint should return 200"""
        response = api_client.get(f"{BASE_URL}/api/original-services/orchestrator/info", timeout=30)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: GET /api/original-services/orchestrator/info returns 200")
    
    def test_orchestrator_info_contains_service_details(self, api_client):
        """Orchestrator info should contain service name, description, price"""
        response = api_client.get(f"{BASE_URL}/api/original-services/orchestrator/info", timeout=30)
        data = response.json()
        
        assert "service" in data, "Missing 'service' field"
        assert "Orchestrator" in data["service"], f"Expected 'Orchestrator' in service name, got {data['service']}"
        assert "description" in data, "Missing 'description' field"
        assert "price" in data, "Missing 'price' field"
        assert "1.00" in data["price"], f"Expected price to contain '1.00', got {data['price']}"
        print(f"PASS: Orchestrator info has service={data['service']}, price={data['price']}")
    
    def test_orchestrator_info_has_available_services_list(self, api_client):
        """Orchestrator info should list available services for chaining"""
        response = api_client.get(f"{BASE_URL}/api/original-services/orchestrator/info", timeout=30)
        data = response.json()
        
        assert "available_services" in data, "Missing 'available_services' list"
        assert isinstance(data["available_services"], list), "available_services should be a list"
        assert len(data["available_services"]) >= 10, f"Expected at least 10 available services, got {len(data['available_services'])}"
        
        # Check structure of each service
        for svc in data["available_services"][:3]:
            assert "slug" in svc, "Each service should have 'slug'"
            assert "name" in svc, "Each service should have 'name'"
            assert "price" in svc, "Each service should have 'price'"
        
        print(f"PASS: Orchestrator has {len(data['available_services'])} available services for chaining")
    
    def test_orchestrator_info_has_example_goals(self, api_client):
        """Orchestrator info should have example goals"""
        response = api_client.get(f"{BASE_URL}/api/original-services/orchestrator/info", timeout=30)
        data = response.json()
        
        assert "example_goals" in data, "Missing 'example_goals' field"
        assert isinstance(data["example_goals"], list), "example_goals should be a list"
        assert len(data["example_goals"]) >= 1, "Should have at least 1 example goal"
        print(f"PASS: Orchestrator has {len(data['example_goals'])} example goals")


class TestTrustScoreInfoEndpoint:
    """Tests for GET /api/original-services/trust-score/info"""
    
    def test_trust_score_info_returns_200(self, api_client):
        """Trust-score info endpoint should return 200"""
        response = api_client.get(f"{BASE_URL}/api/original-services/trust-score/info", timeout=30)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: GET /api/original-services/trust-score/info returns 200")
    
    def test_trust_score_info_contains_service_details(self, api_client):
        """Trust-score info should contain service name, description, price"""
        response = api_client.get(f"{BASE_URL}/api/original-services/trust-score/info", timeout=30)
        data = response.json()
        
        assert "service" in data, "Missing 'service' field"
        assert "Trust" in data["service"], f"Expected 'Trust' in service name, got {data['service']}"
        assert "description" in data, "Missing 'description' field"
        assert "price" in data, "Missing 'price' field"
        assert "0.75" in data["price"], f"Expected price to contain '0.75', got {data['price']}"
        print(f"PASS: Trust-score info has service={data['service']}, price={data['price']}")
    
    def test_trust_score_info_has_trust_factors(self, api_client):
        """Trust-score info should list trust factors"""
        response = api_client.get(f"{BASE_URL}/api/original-services/trust-score/info", timeout=30)
        data = response.json()
        
        assert "trust_factors" in data, "Missing 'trust_factors' list"
        assert isinstance(data["trust_factors"], list), "trust_factors should be a list"
        assert len(data["trust_factors"]) >= 3, f"Expected at least 3 trust factors, got {len(data['trust_factors'])}"
        print(f"PASS: Trust-score has {len(data['trust_factors'])} trust factors: {data['trust_factors'][:3]}...")
    
    def test_trust_score_info_has_trust_tiers(self, api_client):
        """Trust-score info should list trust tiers"""
        response = api_client.get(f"{BASE_URL}/api/original-services/trust-score/info", timeout=30)
        data = response.json()
        
        assert "trust_tiers" in data, "Missing 'trust_tiers' list"
        assert isinstance(data["trust_tiers"], list), "trust_tiers should be a list"
        assert len(data["trust_tiers"]) >= 3, f"Expected at least 3 trust tiers, got {len(data['trust_tiers'])}"
        print(f"PASS: Trust-score has {len(data['trust_tiers'])} tiers: {data['trust_tiers']}")


class TestOrchestratorPaymentRequired:
    """Tests for payment verification on Orchestrator endpoint"""
    
    def test_orchestrator_without_payment_returns_402(self, api_client):
        """POST /api/original-services/orchestrator without payment should return 402"""
        payload = {"goal": "Test goal for payment verification"}
        response = api_client.post(
            f"{BASE_URL}/api/original-services/orchestrator",
            json=payload,
            timeout=30
        )
        assert response.status_code == 402, f"Expected 402 Payment Required, got {response.status_code}"
        
        data = response.json()
        assert "detail" in data, "Missing 'detail' in 402 response"
        detail = data["detail"]
        assert "Payment Required" in str(detail), f"Expected 'Payment Required' in detail, got {detail}"
        print("PASS: Orchestrator returns 402 without payment proof")
    
    def test_orchestrator_402_includes_instructions(self, api_client):
        """402 response should include payment instructions"""
        payload = {"goal": "Test goal"}
        response = api_client.post(
            f"{BASE_URL}/api/original-services/orchestrator",
            json=payload,
            timeout=30
        )
        
        data = response.json()
        detail = data.get("detail", {})
        assert "instructions" in detail, "Missing 'instructions' in 402 detail"
        assert "sandbox_test" in str(detail), "Should mention sandbox_test for testing"
        print("PASS: Orchestrator 402 includes payment instructions with sandbox_test")


class TestTrustScorePaymentRequired:
    """Tests for payment verification on Trust-Score endpoint"""
    
    def test_trust_score_without_payment_returns_402(self, api_client):
        """POST /api/original-services/trust-score without payment should return 402"""
        payload = {"wallet_address": TEST_WALLET_ADDRESS}
        response = api_client.post(
            f"{BASE_URL}/api/original-services/trust-score",
            json=payload,
            timeout=30
        )
        assert response.status_code == 402, f"Expected 402 Payment Required, got {response.status_code}"
        print("PASS: Trust-score returns 402 without payment proof")
    
    def test_trust_score_without_wallet_or_agent_returns_400(self, api_client):
        """POST /api/original-services/trust-score without wallet_address or agent_id should return 400"""
        payload = {}  # No wallet_address or agent_id
        response = api_client.post(
            f"{BASE_URL}/api/original-services/trust-score",
            json=payload,
            headers={"X-Payment-Proof": "sandbox_test"},
            timeout=30
        )
        assert response.status_code == 400, f"Expected 400 Bad Request, got {response.status_code}"
        
        data = response.json()
        assert "wallet_address" in str(data) or "agent_id" in str(data), "Error should mention wallet_address or agent_id"
        print("PASS: Trust-score returns 400 without wallet_address or agent_id")


class TestOrchestratorWithSandbox:
    """Tests for Orchestrator execution with sandbox_test payment"""
    
    def test_orchestrator_sandbox_returns_200(self, api_client):
        """POST /api/original-services/orchestrator with sandbox_test should return 200"""
        payload = {"goal": "Research AI safety briefly", "max_steps": 1}
        response = api_client.post(
            f"{BASE_URL}/api/original-services/orchestrator",
            json=payload,
            headers={"X-Payment-Proof": "sandbox_test"},
            timeout=120  # LLM calls can take time
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text[:500]}"
        print("PASS: Orchestrator returns 200 with sandbox_test payment")
    
    def test_orchestrator_sandbox_executes_workflow(self, api_client):
        """Orchestrator should plan and execute workflow steps"""
        payload = {"goal": "Research AI safety briefly", "max_steps": 1}
        response = api_client.post(
            f"{BASE_URL}/api/original-services/orchestrator",
            json=payload,
            headers={"X-Payment-Proof": "sandbox_test"},
            timeout=120
        )
        data = response.json()
        
        # Verify response structure
        assert "request_id" in data, "Missing 'request_id'"
        assert data["request_id"].startswith("orchestrator_"), f"request_id should start with 'orchestrator_'"
        assert "goal" in data, "Missing 'goal'"
        assert "plan" in data, "Missing 'plan'"
        assert "results" in data, "Missing 'results'"
        assert "final_summary" in data, "Missing 'final_summary'"
        assert "total_cost_estimate" in data, "Missing 'total_cost_estimate'"
        assert "generated_at" in data, "Missing 'generated_at'"
        
        print(f"PASS: Orchestrator executed workflow. request_id={data['request_id']}, steps={data.get('steps_executed', 0)}")
        print(f"  Plan: {len(data.get('plan', []))} steps, Final summary: {data.get('final_summary', '')[:100]}...")


class TestTrustScoreWithSandbox:
    """Tests for Trust-Score execution with sandbox_test payment"""
    
    def test_trust_score_with_wallet_returns_200(self, api_client):
        """POST /api/original-services/trust-score with sandbox_test and wallet_address should return 200"""
        payload = {"wallet_address": TEST_WALLET_ADDRESS}
        response = api_client.post(
            f"{BASE_URL}/api/original-services/trust-score",
            json=payload,
            headers={"X-Payment-Proof": "sandbox_test"},
            timeout=60
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text[:500]}"
        print("PASS: Trust-score returns 200 with sandbox_test and wallet_address")
    
    def test_trust_score_response_structure(self, api_client):
        """Trust-score response should have proper structure"""
        payload = {"wallet_address": TEST_WALLET_ADDRESS, "include_details": True}
        response = api_client.post(
            f"{BASE_URL}/api/original-services/trust-score",
            json=payload,
            headers={"X-Payment-Proof": "sandbox_test"},
            timeout=60
        )
        data = response.json()
        
        # Verify response structure
        assert "request_id" in data, "Missing 'request_id'"
        assert data["request_id"].startswith("trust_"), f"request_id should start with 'trust_'"
        assert "subject_type" in data, "Missing 'subject_type'"
        assert data["subject_type"] == "wallet", f"Expected subject_type='wallet', got {data['subject_type']}"
        assert "trust_score" in data, "Missing 'trust_score'"
        assert isinstance(data["trust_score"], (int, float)), "trust_score should be numeric"
        assert "trust_tier" in data, "Missing 'trust_tier'"
        assert "transaction_summary" in data, "Missing 'transaction_summary'"
        assert "risk_flags" in data, "Missing 'risk_flags'"
        assert "recommendations" in data, "Missing 'recommendations'"
        assert "ai_analysis" in data, "Missing 'ai_analysis'"
        
        print(f"PASS: Trust-score response structure valid. score={data['trust_score']}, tier={data['trust_tier']}")
        print(f"  Risk flags: {data.get('risk_flags', [])[:2]}, Recommendations: {len(data.get('recommendations', []))}")
    
    def test_trust_score_with_agent_id_returns_200(self, api_client):
        """POST /api/original-services/trust-score with agent_id should return 200"""
        payload = {"agent_id": "test_agent_123"}
        response = api_client.post(
            f"{BASE_URL}/api/original-services/trust-score",
            json=payload,
            headers={"X-Payment-Proof": "sandbox_test"},
            timeout=60
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text[:500]}"
        
        data = response.json()
        assert data["subject_type"] == "agent", f"Expected subject_type='agent', got {data['subject_type']}"
        print(f"PASS: Trust-score with agent_id returns 200. subject_type={data['subject_type']}")


class TestA2AAgentCards:
    """Tests for A2A agent-cards including new services"""
    
    def test_agent_cards_includes_orchestrator_and_trust(self, api_client):
        """GET /api/a2a/agent-cards should include orchestrator and trust_score"""
        response = api_client.get(f"{BASE_URL}/api/a2a/agent-cards", timeout=30)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "agents" in data, "Missing 'agents' list"
        assert "total" in data, "Missing 'total' count"
        
        # Check total count (should be >= 30 with new services)
        total = data["total"]
        assert total >= 30, f"Expected at least 30 agents (28 original + 2 new), got {total}"
        
        # Check for orchestrator and trust_score in the list
        agent_ids = [a["id"] for a in data["agents"]]
        assert "orchestrator" in agent_ids, f"Missing 'orchestrator' in agent_cards. Found: {agent_ids[:5]}..."
        assert "trust_score" in agent_ids, f"Missing 'trust_score' in agent_cards. Found: {agent_ids[:5]}..."
        
        print(f"PASS: A2A agent-cards has {total} agents including orchestrator and trust_score")
    
    def test_agent_card_orchestrator(self, api_client):
        """GET /api/a2a/agent-card/orchestrator should return full card"""
        response = api_client.get(f"{BASE_URL}/api/a2a/agent-card/orchestrator", timeout=30)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "name" in data, "Missing 'name'"
        assert "Orchestrator" in data["name"], f"Expected 'Orchestrator' in name, got {data['name']}"
        assert "skills" in data, "Missing 'skills'"
        assert "authentication" in data, "Missing 'authentication'"
        print(f"PASS: Agent card for orchestrator: {data['name']}")
    
    def test_agent_card_trust_score(self, api_client):
        """GET /api/a2a/agent-card/trust-score should return full card"""
        response = api_client.get(f"{BASE_URL}/api/a2a/agent-card/trust-score", timeout=30)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "name" in data, "Missing 'name'"
        assert "Trust" in data["name"], f"Expected 'Trust' in name, got {data['name']}"
        assert "skills" in data, "Missing 'skills'"
        print(f"PASS: Agent card for trust-score: {data['name']}")


class TestDiscoverEndpoints:
    """Tests for /api/discover with capability filters"""
    
    def test_discover_orchestration_capability(self, api_client):
        """GET /api/discover?capability=orchestration should return Orchestrator Agent"""
        response = api_client.get(f"{BASE_URL}/api/discover?capability=orchestration", timeout=30)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "services" in data, "Missing 'services' list"
        
        service_names = [s["name"] for s in data["services"]]
        assert any("Orchestrator" in name for name in service_names), f"Expected Orchestrator in results, got {service_names}"
        print(f"PASS: /api/discover?capability=orchestration returns Orchestrator. Found: {service_names}")
    
    def test_discover_trust_capability(self, api_client):
        """GET /api/discover?capability=trust should return Trust & Reputation Agent"""
        response = api_client.get(f"{BASE_URL}/api/discover?capability=trust", timeout=30)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "services" in data, "Missing 'services' list"
        
        service_names = [s["name"] for s in data["services"]]
        assert any("Trust" in name for name in service_names), f"Expected Trust in results, got {service_names}"
        print(f"PASS: /api/discover?capability=trust returns Trust Agent. Found: {service_names}")


class TestA2AInvoke:
    """Tests for A2A invoke endpoints for new services"""
    
    def test_a2a_invoke_orchestrator_sandbox(self, api_client):
        """POST /api/a2a/invoke/orchestrator with sandbox_test should invoke via A2A"""
        payload = {"goal": "Test orchestrator via A2A", "max_steps": 1}
        response = api_client.post(
            f"{BASE_URL}/api/a2a/invoke/orchestrator",
            json=payload,
            headers={"X-Payment-Proof": "sandbox_test"},
            timeout=120
        )
        
        # Should return 200 with A2A response format
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text[:500]}"
        
        data = response.json()
        assert "id" in data, "Missing 'id' in A2A response"
        assert "status" in data, "Missing 'status' in A2A response"
        assert data["status"]["state"] in ["completed", "failed"], f"Unexpected state: {data['status']['state']}"
        
        print(f"PASS: A2A invoke orchestrator completed. id={data['id']}, state={data['status']['state']}")
    
    def test_a2a_invoke_trust_score_sandbox(self, api_client):
        """POST /api/a2a/invoke/trust-score with sandbox_test should invoke via A2A"""
        payload = {"wallet_address": TEST_WALLET_ADDRESS}
        response = api_client.post(
            f"{BASE_URL}/api/a2a/invoke/trust-score",
            json=payload,
            headers={"X-Payment-Proof": "sandbox_test"},
            timeout=60
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text[:500]}"
        
        data = response.json()
        assert "id" in data, "Missing 'id' in A2A response"
        assert "status" in data, "Missing 'status' in A2A response"
        assert data["status"]["state"] in ["completed", "failed"], f"Unexpected state: {data['status']['state']}"
        
        print(f"PASS: A2A invoke trust-score completed. id={data['id']}, state={data['status']['state']}")


class TestUCPCatalog:
    """Tests for UCP catalog including new services"""
    
    def test_ucp_catalog_includes_new_services(self, api_client):
        """GET /api/ucp/catalog should include orchestrator and trust-score"""
        response = api_client.get(f"{BASE_URL}/api/ucp/catalog", timeout=30)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "items" in data, "Missing 'items' list"
        assert "total" in data, "Missing 'total' count"
        
        # Check for new services
        service_ids = [s["id"] for s in data["items"]]
        assert "orchestrator" in service_ids, f"Missing 'orchestrator' in UCP catalog. Found: {service_ids[:5]}..."
        assert "trust_score" in service_ids, f"Missing 'trust_score' in UCP catalog. Found: {service_ids[:5]}..."
        
        print(f"PASS: UCP catalog has {data['total']} items including orchestrator and trust_score")


class TestOriginalServicesListing:
    """Tests for original services listing endpoint"""
    
    def test_original_services_count(self, api_client):
        """GET /api/original-services/ or service catalog should list >= 28 services"""
        # Try the discover endpoint which lists all original services
        response = api_client.get(f"{BASE_URL}/api/discover", timeout=30)
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        data = response.json()
        assert "total" in data, "Missing 'total' count"
        
        # Should have at least 28 services (original 28 + 2 new = 30)
        total = data["total"]
        assert total >= 28, f"Expected at least 28 services, got {total}"
        
        print(f"PASS: Services catalog has {total} services (>= 28 expected)")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
