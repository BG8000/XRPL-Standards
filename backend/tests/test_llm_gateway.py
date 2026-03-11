"""
Test LLM Gateway Service and Agentverse Router

Tests for:
- POST /api/original-services/llm-gateway - Multi-model LLM routing with tiers
- GET /api/original-services/llm-gateway/models - List models and pricing
- GET /api/original-services/llm-gateway/stats - Usage statistics
- POST /api/agentverse/chat/simple - Keyword-based routing to llm-gateway
- GET /api/agentverse/status - Service health with 31 services
- GET /api/agentverse/services - List all 31 services
"""

import pytest
import requests
import os
import time

# Base URL from environment variable
BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
PAYMENT_HEADER = {"X-Payment-Proof": "sandbox_test"}


class TestLLMGatewayModelsEndpoint:
    """GET /api/original-services/llm-gateway/models tests"""

    def test_get_models_returns_all_five_models(self):
        """Should return all 5 models: gpt-5.2, gpt-4o, gpt-4o-mini, claude-sonnet-4-5, claude-haiku-4-5"""
        response = requests.get(f"{BASE_URL}/api/original-services/llm-gateway/models")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "models" in data, "Response should have 'models' key"
        assert data["total_models"] == 5, f"Expected 5 models, got {data['total_models']}"
        
        model_names = [m["model"] for m in data["models"]]
        expected_models = ["gpt-5.2", "gpt-4o", "gpt-4o-mini", "claude-sonnet-4-5", "claude-haiku-4-5"]
        for model in expected_models:
            assert model in model_names, f"Model {model} missing from response"
        
        print(f"PASS: All 5 models returned: {model_names}")

    def test_models_have_tier_and_pricing_info(self):
        """Each model should have tier, quality_score, speed, and pricing"""
        response = requests.get(f"{BASE_URL}/api/original-services/llm-gateway/models")
        assert response.status_code == 200
        
        data = response.json()
        for model in data["models"]:
            assert "tier" in model, f"Model {model['model']} missing tier"
            assert "quality_score" in model, f"Model {model['model']} missing quality_score"
            assert "speed" in model, f"Model {model['model']} missing speed"
            assert "cost_per_1k_tokens" in model, f"Model {model['model']} missing cost_per_1k_tokens"
            assert "provider" in model, f"Model {model['model']} missing provider"
        
        # Verify tier pricing
        assert "tiers" in data, "Response should have 'tiers' key"
        expected_tiers = ["economy", "standard", "premium", "auto"]
        for tier in expected_tiers:
            assert tier in data["tiers"], f"Tier {tier} missing from tiers"
        
        print(f"PASS: All models have required fields. Tiers: {list(data['tiers'].keys())}")

    def test_model_tier_categorization(self):
        """Verify correct tier assignment: economy (mini/haiku), standard (4o/sonnet), premium (5.2)"""
        response = requests.get(f"{BASE_URL}/api/original-services/llm-gateway/models")
        assert response.status_code == 200
        
        data = response.json()
        tier_map = {m["model"]: m["tier"] for m in data["models"]}
        
        # Premium tier
        assert tier_map["gpt-5.2"] == "premium", "gpt-5.2 should be premium tier"
        
        # Standard tier  
        assert tier_map["gpt-4o"] == "standard", "gpt-4o should be standard tier"
        assert tier_map["claude-sonnet-4-5"] == "standard", "claude-sonnet-4-5 should be standard tier"
        
        # Economy tier
        assert tier_map["gpt-4o-mini"] == "economy", "gpt-4o-mini should be economy tier"
        assert tier_map["claude-haiku-4-5"] == "economy", "claude-haiku-4-5 should be economy tier"
        
        print(f"PASS: Tier categorization correct: {tier_map}")


class TestLLMGatewayStatsEndpoint:
    """GET /api/original-services/llm-gateway/stats tests"""

    def test_get_stats_returns_usage_data(self):
        """Should return usage statistics structure"""
        response = requests.get(f"{BASE_URL}/api/original-services/llm-gateway/stats")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "total_requests" in data, "Response should have 'total_requests' key"
        
        # Either has usage data or message saying no usage
        if data["total_requests"] == 0:
            assert "message" in data, "Should have message when no usage"
            print(f"PASS: Stats endpoint working - No usage yet")
        else:
            assert "by_model" in data, "Should have 'by_model' breakdown"
            assert "by_tier" in data, "Should have 'by_tier' breakdown"
            assert "fallback_rate" in data, "Should have 'fallback_rate'"
            print(f"PASS: Stats endpoint working - {data['total_requests']} total requests")


class TestLLMGatewayPaymentRequired:
    """Test 402 Payment Required without X-Payment-Proof header"""

    def test_returns_402_without_payment_header(self):
        """Should return 402 Payment Required without X-Payment-Proof header"""
        response = requests.post(
            f"{BASE_URL}/api/original-services/llm-gateway",
            json={"prompt": "Hello", "tier": "auto"}
            # No X-Payment-Proof header
        )
        assert response.status_code == 402, f"Expected 402, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "detail" in data, "Error response should have 'detail'"
        detail = data["detail"]
        assert detail.get("error") == "Payment Required", f"Expected 'Payment Required', got {detail.get('error')}"
        assert "available_tiers" in detail, "Should include available_tiers in error"
        assert "instructions" in detail, "Should include payment instructions"
        
        print(f"PASS: 402 returned without payment header. Instructions: {detail.get('instructions', [])[:1]}")


class TestLLMGatewayAutoTierCodeTask:
    """Test auto tier routing for code tasks"""

    def test_auto_tier_code_task_routes_to_gpt52(self):
        """Auto tier with code task_type should route to gpt-5.2"""
        response = requests.post(
            f"{BASE_URL}/api/original-services/llm-gateway",
            headers=PAYMENT_HEADER,
            json={
                "prompt": "Write a Python function to sort a list",
                "tier": "auto",
                "task_type": "code"
            },
            timeout=30  # LLM calls can take 1-3 seconds
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "model" in data, "Response should have 'model'"
        assert "provider" in data, "Response should have 'provider'"
        assert "response" in data, "Response should have 'response'"
        assert "routing_reason" in data, "Response should have 'routing_reason'"
        assert "latency_ms" in data, "Response should have 'latency_ms'"
        
        # Auto tier for code should select gpt-5.2 (best for code)
        assert data["model"] == "gpt-5.2", f"Auto+code should route to gpt-5.2, got {data['model']}"
        assert data["provider"] == "openai", f"gpt-5.2 provider should be openai, got {data['provider']}"
        assert "code" in data["routing_reason"].lower(), "Routing reason should mention code task"
        
        print(f"PASS: Auto tier + code task routed to {data['model']}. Reason: {data['routing_reason'][:80]}")


class TestLLMGatewayEconomyTier:
    """Test economy tier routing"""

    def test_economy_tier_routes_to_economy_model(self):
        """Economy tier should route to gpt-4o-mini or claude-haiku-4-5"""
        response = requests.post(
            f"{BASE_URL}/api/original-services/llm-gateway",
            headers=PAYMENT_HEADER,
            json={
                "prompt": "What is 2+2?",
                "tier": "economy",
                "task_type": "general"
            },
            timeout=30
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        economy_models = ["gpt-4o-mini", "claude-haiku-4-5"]
        assert data["model"] in economy_models, f"Economy tier should use {economy_models}, got {data['model']}"
        assert "economy" in data["tier"], f"Tier should be economy, got {data['tier']}"
        
        print(f"PASS: Economy tier routed to {data['model']}. Price charged: {data.get('price_charged')}")


class TestLLMGatewayPremiumTier:
    """Test premium tier routing"""

    def test_premium_tier_routes_to_gpt52(self):
        """Premium tier should route to gpt-5.2"""
        response = requests.post(
            f"{BASE_URL}/api/original-services/llm-gateway",
            headers=PAYMENT_HEADER,
            json={
                "prompt": "Explain quantum computing in simple terms",
                "tier": "premium",
                "task_type": "reasoning"
            },
            timeout=30
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["model"] == "gpt-5.2", f"Premium tier should use gpt-5.2, got {data['model']}"
        assert data["provider"] == "openai", f"Provider should be openai, got {data['provider']}"
        assert data["tier"] == "premium", f"Tier should be premium, got {data['tier']}"
        
        print(f"PASS: Premium tier routed to {data['model']}. Latency: {data.get('latency_ms')}ms")


class TestLLMGatewayModelOverride:
    """Test specific model override"""

    def test_model_override_uses_specified_model(self):
        """Specifying model parameter should override tier-based routing"""
        response = requests.post(
            f"{BASE_URL}/api/original-services/llm-gateway",
            headers=PAYMENT_HEADER,
            json={
                "prompt": "Write a haiku about programming",
                "tier": "economy",  # Would normally use mini/haiku
                "model": "claude-sonnet-4-5"  # Override to standard model
            },
            timeout=30
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["model"] == "claude-sonnet-4-5", f"Model override should use claude-sonnet-4-5, got {data['model']}"
        assert data["provider"] == "anthropic", f"Provider should be anthropic, got {data['provider']}"
        
        print(f"PASS: Model override worked - used {data['model']} instead of economy tier default")


class TestLLMGatewayOpenAIFormat:
    """Test OpenAI-compatible messages array format"""

    def test_openai_messages_format_works(self):
        """Should accept OpenAI-compatible messages array"""
        response = requests.post(
            f"{BASE_URL}/api/original-services/llm-gateway",
            headers=PAYMENT_HEADER,
            json={
                "prompt": "",  # Empty prompt, using messages instead
                "messages": [
                    {"role": "system", "content": "You are a helpful assistant."},
                    {"role": "user", "content": "What is the capital of France?"}
                ],
                "tier": "economy"
            },
            timeout=30
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "response" in data, "Should have response field"
        assert len(data["response"]) > 0, "Response should not be empty"
        # Should mention Paris in response
        response_lower = data["response"].lower()
        assert "paris" in response_lower, f"Response should mention Paris: {data['response'][:200]}"
        
        print(f"PASS: OpenAI messages format worked. Response preview: {data['response'][:100]}...")


class TestLLMGatewayResponseFields:
    """Test that all required response fields are present"""

    def test_response_contains_all_required_fields(self):
        """Response should include: model, provider, tier, routing_reason, tokens_estimated, cost_usd, price_charged, latency_ms"""
        response = requests.post(
            f"{BASE_URL}/api/original-services/llm-gateway",
            headers=PAYMENT_HEADER,
            json={
                "prompt": "Say hello",
                "tier": "economy"
            },
            timeout=30
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        required_fields = [
            "request_id", "model", "provider", "tier", "response", 
            "routing_reason", "tokens_estimated", "cost_usd", 
            "price_charged", "latency_ms", "available_models", "generated_at"
        ]
        
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"
        
        # Validate field types/formats
        assert isinstance(data["tokens_estimated"], int), "tokens_estimated should be int"
        assert isinstance(data["latency_ms"], int), "latency_ms should be int"
        assert data["cost_usd"].startswith("$"), f"cost_usd should start with $, got {data['cost_usd']}"
        assert data["price_charged"].startswith("$"), f"price_charged should start with $, got {data['price_charged']}"
        assert len(data["available_models"]) == 5, f"Should list 5 available models, got {len(data['available_models'])}"
        
        print(f"PASS: All required fields present. Request ID: {data['request_id']}")


class TestAgentverseStatus:
    """GET /api/agentverse/status tests"""

    def test_agentverse_status_shows_31_services(self):
        """Should show 31 services available"""
        response = requests.get(f"{BASE_URL}/api/agentverse/status")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["status"] == "OK", f"Status should be OK, got {data['status']}"
        assert "services_available" in data, "Should have services_available count"
        assert data["services_available"] == 31, f"Expected 31 services, got {data['services_available']}"
        
        print(f"PASS: Agentverse status OK with {data['services_available']} services")


class TestAgentverseServices:
    """GET /api/agentverse/services tests"""

    def test_agentverse_lists_31_services_including_llm_gateway(self):
        """Should list 31 services including llm-gateway"""
        response = requests.get(f"{BASE_URL}/api/agentverse/services")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "services" in data, "Response should have 'services' key"
        assert data["total"] == 31, f"Expected 31 services, got {data['total']}"
        
        service_names = [s["name"] for s in data["services"]]
        assert "llm-gateway" in service_names, f"llm-gateway should be in services list: {service_names}"
        
        # Verify llm-gateway has correct description
        llm_gateway = next((s for s in data["services"] if s["name"] == "llm-gateway"), None)
        assert llm_gateway is not None, "llm-gateway service not found"
        assert "gpt" in llm_gateway["description"].lower() or "llm" in llm_gateway["description"].lower(), \
            f"llm-gateway description should mention GPT or LLM: {llm_gateway['description']}"
        
        print(f"PASS: 31 services listed. llm-gateway: {llm_gateway['description'][:60]}")


class TestAgentverseChatSimpleRouting:
    """POST /api/agentverse/chat/simple keyword routing tests"""

    def test_ai_model_keywords_route_to_llm_gateway(self):
        """Message with 'ai model' or 'gpt' should route to llm-gateway"""
        response = requests.post(
            f"{BASE_URL}/api/agentverse/chat/simple",
            json={"message": "Ask the AI model about the weather in Paris"},
            timeout=30
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert "service_used" in data, "Response should have 'service_used'"
        assert data["service_used"] == "llm-gateway", f"Should route to llm-gateway, got {data['service_used']}"
        assert "message" in data, "Response should have 'message'"
        assert len(data["message"]) > 0, "Response message should not be empty"
        
        print(f"PASS: 'AI model' message routed to {data['service_used']}. Response preview: {data['message'][:100]}...")

    def test_gpt_keyword_routes_to_llm_gateway(self):
        """Message with 'gpt' keyword should route to llm-gateway"""
        # Note: Using prompt with gpt but avoiding other service keywords like 'explain'
        response = requests.post(
            f"{BASE_URL}/api/agentverse/chat/simple",
            json={"message": "Chat with GPT about the best restaurants in Tokyo"},
            timeout=30
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["service_used"] == "llm-gateway", f"GPT keyword should route to llm-gateway, got {data['service_used']}"
        
        print(f"PASS: 'GPT' keyword routed to {data['service_used']}")

    def test_claude_keyword_routes_to_llm_gateway(self):
        """Message with 'claude' keyword should route to llm-gateway"""
        response = requests.post(
            f"{BASE_URL}/api/agentverse/chat/simple",
            json={"message": "Ask Claude about quantum physics"},
            timeout=30
        )
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        
        data = response.json()
        assert data["service_used"] == "llm-gateway", f"Claude keyword should route to llm-gateway, got {data['service_used']}"
        
        print(f"PASS: 'Claude' keyword routed to {data['service_used']}")


# Run tests if executed directly
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
