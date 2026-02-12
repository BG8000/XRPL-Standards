"""
Test suite for Recommendation Engine API endpoints

Tests:
- GET /api/recommendations/strategies - List available strategies
- GET /api/recommendations/trending - Get trending services
- GET /api/recommendations/similar/{service_id} - Find similar services
- POST /api/recommendations/intent - AI-powered intent matching
- GET /api/recommendations/all - Combined recommendations
"""

import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')


class TestRecommendationStrategies:
    """Test /api/recommendations/strategies endpoint"""
    
    def test_list_strategies_returns_200(self):
        """GET /api/recommendations/strategies returns 200"""
        response = requests.get(f"{BASE_URL}/api/recommendations/strategies")
        assert response.status_code == 200
        
    def test_list_strategies_returns_all_strategies(self):
        """GET /api/recommendations/strategies returns all 6 strategies"""
        response = requests.get(f"{BASE_URL}/api/recommendations/strategies")
        data = response.json()
        
        assert "strategies" in data
        assert len(data["strategies"]) == 6
        
        strategy_names = [s["name"] for s in data["strategies"]]
        assert "intent" in strategy_names
        assert "similar" in strategy_names
        assert "collaborative" in strategy_names
        assert "trending" in strategy_names
        assert "personalized" in strategy_names
        assert "all" in strategy_names
        
    def test_list_strategies_includes_ai_providers(self):
        """GET /api/recommendations/strategies includes AI providers"""
        response = requests.get(f"{BASE_URL}/api/recommendations/strategies")
        data = response.json()
        
        assert "ai_providers" in data
        assert "openai" in data["ai_providers"]
        assert "anthropic" in data["ai_providers"]
        assert "gemini" in data["ai_providers"]
        
    def test_list_strategies_includes_default_limit(self):
        """GET /api/recommendations/strategies includes default_limit"""
        response = requests.get(f"{BASE_URL}/api/recommendations/strategies")
        data = response.json()
        
        assert "default_limit" in data
        assert data["default_limit"] == 10


class TestTrendingRecommendations:
    """Test /api/recommendations/trending endpoint"""
    
    def test_trending_returns_200(self):
        """GET /api/recommendations/trending returns 200"""
        response = requests.get(f"{BASE_URL}/api/recommendations/trending")
        assert response.status_code == 200
        
    def test_trending_returns_period(self):
        """GET /api/recommendations/trending returns period"""
        response = requests.get(f"{BASE_URL}/api/recommendations/trending")
        data = response.json()
        
        assert "period" in data
        assert data["period"] in ["24h", "7d"]
        
    def test_trending_returns_recommendations_list(self):
        """GET /api/recommendations/trending returns recommendations list"""
        response = requests.get(f"{BASE_URL}/api/recommendations/trending")
        data = response.json()
        
        assert "recommendations" in data
        assert isinstance(data["recommendations"], list)
        
    def test_trending_with_limit_parameter(self):
        """GET /api/recommendations/trending respects limit parameter"""
        response = requests.get(f"{BASE_URL}/api/recommendations/trending?limit=3")
        data = response.json()
        
        assert len(data["recommendations"]) <= 3
        
    def test_trending_with_period_24h(self):
        """GET /api/recommendations/trending with period=24h"""
        response = requests.get(f"{BASE_URL}/api/recommendations/trending?period=24h")
        data = response.json()
        
        assert response.status_code == 200
        assert data["period"] == "24h"
        
    def test_trending_with_period_7d(self):
        """GET /api/recommendations/trending with period=7d"""
        response = requests.get(f"{BASE_URL}/api/recommendations/trending?period=7d")
        data = response.json()
        
        assert response.status_code == 200
        assert data["period"] == "7d"
        
    def test_trending_recommendation_structure(self):
        """GET /api/recommendations/trending returns proper recommendation structure"""
        response = requests.get(f"{BASE_URL}/api/recommendations/trending?limit=1")
        data = response.json()
        
        if data["recommendations"]:
            rec = data["recommendations"][0]
            assert "rank" in rec
            assert "service_id" in rec
            assert "name" in rec
            assert "category" in rec
            assert "price" in rec
            assert "reason" in rec


class TestSimilarRecommendations:
    """Test /api/recommendations/similar/{service_id} endpoint"""
    
    @pytest.fixture
    def existing_service_id(self):
        """Get an existing service ID from trending"""
        response = requests.get(f"{BASE_URL}/api/recommendations/trending?limit=1")
        data = response.json()
        if data["recommendations"]:
            return data["recommendations"][0]["service_id"]
        pytest.skip("No services available for testing")
        
    def test_similar_returns_200_for_existing_service(self, existing_service_id):
        """GET /api/recommendations/similar/{service_id} returns 200"""
        response = requests.get(f"{BASE_URL}/api/recommendations/similar/{existing_service_id}")
        assert response.status_code == 200
        
    def test_similar_returns_404_for_nonexistent_service(self):
        """GET /api/recommendations/similar/{service_id} returns 404 for nonexistent"""
        response = requests.get(f"{BASE_URL}/api/recommendations/similar/nonexistent_service_123")
        assert response.status_code == 404
        
    def test_similar_returns_source_service(self, existing_service_id):
        """GET /api/recommendations/similar/{service_id} returns source service info"""
        response = requests.get(f"{BASE_URL}/api/recommendations/similar/{existing_service_id}")
        data = response.json()
        
        assert "source_service" in data
        assert data["source_service"]["service_id"] == existing_service_id
        assert "name" in data["source_service"]
        
    def test_similar_returns_similar_services_list(self, existing_service_id):
        """GET /api/recommendations/similar/{service_id} returns similar_services list"""
        response = requests.get(f"{BASE_URL}/api/recommendations/similar/{existing_service_id}")
        data = response.json()
        
        assert "similar_services" in data
        assert isinstance(data["similar_services"], list)
        
    def test_similar_with_limit_parameter(self, existing_service_id):
        """GET /api/recommendations/similar/{service_id} respects limit parameter"""
        response = requests.get(f"{BASE_URL}/api/recommendations/similar/{existing_service_id}?limit=2")
        data = response.json()
        
        assert len(data["similar_services"]) <= 2
        
    def test_similar_service_structure(self, existing_service_id):
        """GET /api/recommendations/similar/{service_id} returns proper structure"""
        response = requests.get(f"{BASE_URL}/api/recommendations/similar/{existing_service_id}?limit=1")
        data = response.json()
        
        if data["similar_services"]:
            svc = data["similar_services"][0]
            assert "service_id" in svc
            assert "name" in svc
            assert "similarity_score" in svc
            assert "reason" in svc


class TestIntentRecommendations:
    """Test /api/recommendations/intent endpoint (AI-powered)"""
    
    def test_intent_post_returns_200(self):
        """POST /api/recommendations/intent returns 200"""
        response = requests.post(
            f"{BASE_URL}/api/recommendations/intent",
            json={"query": "I need a weather API", "limit": 5}
        )
        assert response.status_code == 200
        
    def test_intent_returns_query_echo(self):
        """POST /api/recommendations/intent echoes the query"""
        query = "I need a service for text translation"
        response = requests.post(
            f"{BASE_URL}/api/recommendations/intent",
            json={"query": query, "limit": 5}
        )
        data = response.json()
        
        assert "query" in data
        assert data["query"] == query
        
    def test_intent_returns_ai_classification(self):
        """POST /api/recommendations/intent returns AI classification"""
        response = requests.post(
            f"{BASE_URL}/api/recommendations/intent",
            json={"query": "I need sentiment analysis for customer reviews", "limit": 5}
        )
        data = response.json()
        
        # Should have intent and confidence from AI
        assert "intent" in data
        assert "confidence" in data
        assert isinstance(data["confidence"], (int, float))
        
    def test_intent_returns_recommendations(self):
        """POST /api/recommendations/intent returns recommendations list"""
        response = requests.post(
            f"{BASE_URL}/api/recommendations/intent",
            json={"query": "I need data analytics", "limit": 5}
        )
        data = response.json()
        
        assert "recommendations" in data
        assert isinstance(data["recommendations"], list)
        
    def test_intent_returns_ai_provider_info(self):
        """POST /api/recommendations/intent returns AI provider info"""
        response = requests.post(
            f"{BASE_URL}/api/recommendations/intent",
            json={"query": "I need image processing", "limit": 3}
        )
        data = response.json()
        
        # Should indicate which AI provider was used
        assert "ai_provider" in data or "method" in data
        
    def test_intent_with_specific_provider(self):
        """POST /api/recommendations/intent with specific provider"""
        response = requests.post(
            f"{BASE_URL}/api/recommendations/intent",
            json={"query": "I need a payment API", "limit": 3, "provider": "openai"}
        )
        data = response.json()
        
        assert response.status_code == 200
        # If AI is available, should use specified provider
        if "ai_provider" in data:
            assert data["ai_provider"] == "openai"
            
    def test_intent_get_endpoint(self):
        """GET /api/recommendations/intent also works"""
        response = requests.get(
            f"{BASE_URL}/api/recommendations/intent",
            params={"query": "I need email service", "limit": 3}
        )
        assert response.status_code == 200
        data = response.json()
        assert "query" in data


class TestAllRecommendations:
    """Test /api/recommendations/all endpoint"""
    
    def test_all_returns_200(self):
        """GET /api/recommendations/all returns 200"""
        response = requests.get(f"{BASE_URL}/api/recommendations/all")
        assert response.status_code == 200
        
    def test_all_returns_strategies_list(self):
        """GET /api/recommendations/all returns strategies list"""
        response = requests.get(f"{BASE_URL}/api/recommendations/all")
        data = response.json()
        
        assert "strategies" in data
        assert isinstance(data["strategies"], list)
        
    def test_all_returns_recommendations_dict(self):
        """GET /api/recommendations/all returns recommendations dict"""
        response = requests.get(f"{BASE_URL}/api/recommendations/all")
        data = response.json()
        
        assert "recommendations" in data
        assert isinstance(data["recommendations"], dict)
        
    def test_all_includes_trending(self):
        """GET /api/recommendations/all always includes trending"""
        response = requests.get(f"{BASE_URL}/api/recommendations/all")
        data = response.json()
        
        assert "trending" in data["strategies"]
        assert "trending" in data["recommendations"]
        
    def test_all_with_query_includes_intent(self):
        """GET /api/recommendations/all with query includes intent_based"""
        response = requests.get(
            f"{BASE_URL}/api/recommendations/all",
            params={"query": "I need analytics", "limit": 3}
        )
        data = response.json()
        
        assert "intent_based" in data["strategies"]
        assert "intent_based" in data["recommendations"]
        
    def test_all_with_agent_id_includes_personalized(self):
        """GET /api/recommendations/all with agent_id includes personalized"""
        response = requests.get(
            f"{BASE_URL}/api/recommendations/all",
            params={"agent_id": "test_agent_123", "limit": 3}
        )
        data = response.json()
        
        assert "personalized" in data["strategies"]
        assert "collaborative" in data["strategies"]
        
    def test_all_respects_limit(self):
        """GET /api/recommendations/all respects limit parameter"""
        response = requests.get(f"{BASE_URL}/api/recommendations/all?limit=2")
        data = response.json()
        
        # Check trending recommendations respect limit
        if "trending" in data["recommendations"]:
            trending = data["recommendations"]["trending"]
            if "recommendations" in trending:
                assert len(trending["recommendations"]) <= 2


class TestCollaborativeRecommendations:
    """Test /api/recommendations/collaborative/{agent_id} endpoint"""
    
    def test_collaborative_returns_200(self):
        """GET /api/recommendations/collaborative/{agent_id} returns 200"""
        response = requests.get(f"{BASE_URL}/api/recommendations/collaborative/test_agent_123")
        assert response.status_code == 200
        
    def test_collaborative_returns_recommendations(self):
        """GET /api/recommendations/collaborative/{agent_id} returns recommendations"""
        response = requests.get(f"{BASE_URL}/api/recommendations/collaborative/test_agent_123")
        data = response.json()
        
        # Should return recommendations (may fallback to trending if no history)
        assert "recommendations" in data
        
    def test_collaborative_with_limit(self):
        """GET /api/recommendations/collaborative/{agent_id} respects limit"""
        response = requests.get(f"{BASE_URL}/api/recommendations/collaborative/test_agent_123?limit=3")
        data = response.json()
        
        assert response.status_code == 200


class TestPersonalizedRecommendations:
    """Test /api/recommendations/personalized/{agent_id} endpoint"""
    
    def test_personalized_returns_200(self):
        """GET /api/recommendations/personalized/{agent_id} returns 200"""
        response = requests.get(f"{BASE_URL}/api/recommendations/personalized/test_agent_123")
        assert response.status_code == 200
        
    def test_personalized_returns_recommendations(self):
        """GET /api/recommendations/personalized/{agent_id} returns recommendations"""
        response = requests.get(f"{BASE_URL}/api/recommendations/personalized/test_agent_123")
        data = response.json()
        
        assert "recommendations" in data
        
    def test_personalized_with_limit(self):
        """GET /api/recommendations/personalized/{agent_id} respects limit"""
        response = requests.get(f"{BASE_URL}/api/recommendations/personalized/test_agent_123?limit=3")
        data = response.json()
        
        assert response.status_code == 200


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
