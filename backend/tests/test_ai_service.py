"""
Test AI Service Endpoints - Multi-Provider LLM Integration

Tests for:
- AI providers endpoint (GPT-5.2, Claude Sonnet 4.5, Gemini 3 Flash)
- AI status endpoint
- AI enhance-description with all providers
- AI generate-schema endpoint
- AI classify-intent endpoint
- AI models endpoint
"""

import pytest
import requests
import os
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')


class TestAIProviders:
    """Test AI providers endpoint - returns all 3 providers"""
    
    def test_get_providers_returns_all_three(self):
        """GET /api/ai/providers - Returns all 3 providers"""
        response = requests.get(f"{BASE_URL}/api/ai/providers", allow_redirects=True)
        assert response.status_code == 200
        
        data = response.json()
        assert "providers" in data
        assert len(data["providers"]) == 3
        
        # Verify all providers are present
        provider_names = [p["provider"] for p in data["providers"]]
        assert "openai" in provider_names
        assert "anthropic" in provider_names
        assert "gemini" in provider_names
        
        # Verify models
        for provider in data["providers"]:
            if provider["provider"] == "openai":
                assert provider["model"] == "gpt-5.2"
                assert provider["status"] == "available"
            elif provider["provider"] == "anthropic":
                assert provider["model"] == "claude-sonnet-4-5-20250929"
                assert provider["status"] == "available"
            elif provider["provider"] == "gemini":
                assert provider["model"] == "gemini-3-flash-preview"
                assert provider["status"] == "available"
        
        # Verify default and fallback order
        assert data["default"] == "openai"
        assert data["fallback_order"] == ["openai", "anthropic", "gemini"]


class TestAIStatus:
    """Test AI status endpoint"""
    
    def test_get_status_shows_available(self):
        """GET /api/ai/status - Shows available: true"""
        response = requests.get(f"{BASE_URL}/api/ai/status", allow_redirects=True)
        assert response.status_code == 200
        
        data = response.json()
        assert data["available"] == True
        assert "stats" in data
        
        # Verify stats structure
        stats = data["stats"]
        assert "total_requests" in stats
        assert "by_provider" in stats
        assert "available_providers" in stats


class TestAIModels:
    """Test AI models endpoint"""
    
    def test_list_available_models(self):
        """GET /api/ai/models - Lists all available models"""
        response = requests.get(f"{BASE_URL}/api/ai/models", allow_redirects=True)
        assert response.status_code == 200
        
        data = response.json()
        assert "models" in data
        assert len(data["models"]) == 3
        
        # Verify model details
        for model in data["models"]:
            assert "provider" in model
            assert "model" in model
            assert "capabilities" in model
            assert "speed" in model
            assert "quality" in model
            
            # Verify capabilities include expected features
            assert "text_generation" in model["capabilities"]
            assert "schema_generation" in model["capabilities"]
            assert "documentation" in model["capabilities"]
        
        # Verify default and fallback
        assert data["default"] == "openai/gpt-5.2"
        assert data["fallback_enabled"] == True


class TestAIEnhanceDescription:
    """Test AI enhance-description endpoint with all providers"""
    
    def test_enhance_with_openai(self):
        """POST /api/ai/enhance-description - OpenAI GPT-5.2"""
        payload = {
            "name": "Weather API",
            "description": "Get weather data for any location",
            "category": "data",
            "provider": "openai"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/ai/enhance-description",
            json=payload,
            allow_redirects=True,
            timeout=60
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] == True
        assert data["provider"] == "openai"
        assert data["model"] == "gpt-5.2"
        
        # Verify original data preserved
        assert data["original"]["name"] == "Weather API"
        assert data["original"]["description"] == "Get weather data for any location"
        
        # Verify enhanced data structure
        assert "enhanced" in data
        enhanced = data["enhanced"]
        assert "enhanced_description" in enhanced or len(enhanced) > 0
    
    def test_enhance_with_anthropic(self):
        """POST /api/ai/enhance-description - Anthropic Claude"""
        payload = {
            "name": "Translation Service",
            "description": "Translate text between languages",
            "category": "ai",
            "provider": "anthropic"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/ai/enhance-description",
            json=payload,
            allow_redirects=True,
            timeout=60
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] == True
        assert data["provider"] == "anthropic"
        assert data["model"] == "claude-sonnet-4-5-20250929"
        
        # Verify enhanced data
        assert "enhanced" in data
    
    def test_enhance_with_gemini(self):
        """POST /api/ai/enhance-description - Gemini"""
        payload = {
            "name": "Image Analyzer",
            "description": "Analyze images and extract information",
            "category": "ai",
            "provider": "gemini"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/ai/enhance-description",
            json=payload,
            allow_redirects=True,
            timeout=60
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] == True
        assert data["provider"] == "gemini"
        assert data["model"] == "gemini-3-flash-preview"
        
        # Verify enhanced data
        assert "enhanced" in data
    
    def test_enhance_with_default_provider(self):
        """POST /api/ai/enhance-description - Default provider (no provider specified)"""
        payload = {
            "name": "Data Processing API",
            "description": "Process and transform data",
            "category": "utility"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/ai/enhance-description",
            json=payload,
            allow_redirects=True,
            timeout=60
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] == True
        # Should use default provider (openai) or fallback
        assert data["provider"] in ["openai", "anthropic", "gemini"]


class TestAIGenerateSchema:
    """Test AI generate-schema endpoint"""
    
    def test_generate_schema_from_description(self):
        """POST /api/ai/generate-schema - Works correctly"""
        payload = {
            "description": "A user registration form with email, password, and optional phone number",
            "example_input": '{"email": "user@example.com", "password": "secret123", "phone": "+1234567890"}'
        }
        
        response = requests.post(
            f"{BASE_URL}/api/ai/generate-schema",
            json=payload,
            allow_redirects=True,
            timeout=60
        )
        assert response.status_code == 200
        
        data = response.json()
        # Schema generation should return some schema data
        assert "schema" in data or "success" in data
    
    def test_generate_schema_without_example(self):
        """POST /api/ai/generate-schema - Works without example input"""
        payload = {
            "description": "An API endpoint that accepts a search query and returns matching results"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/ai/generate-schema",
            json=payload,
            allow_redirects=True,
            timeout=60
        )
        assert response.status_code == 200
        
        data = response.json()
        assert "schema" in data or "success" in data


class TestAIClassifyIntent:
    """Test AI classify-intent endpoint"""
    
    def test_classify_intent_works(self):
        """POST /api/ai/classify-intent - Works correctly"""
        payload = {
            "query": "I need to translate some text from English to Spanish",
            "limit": 10
        }
        
        response = requests.post(
            f"{BASE_URL}/api/ai/classify-intent",
            json=payload,
            allow_redirects=True,
            timeout=60
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] == True
        assert data["query"] == "I need to translate some text from English to Spanish"
        
        # Verify classification structure
        assert "classification" in data
        classification = data["classification"]
        assert "intent" in classification
        assert "confidence" in classification
        
        # Verify provider info
        assert data["provider"] in ["openai", "anthropic", "gemini"]
    
    def test_classify_intent_with_specific_provider(self):
        """POST /api/ai/classify-intent - With specific provider"""
        payload = {
            "query": "Find me a weather service",
            "limit": 5,
            "provider": "anthropic"
        }
        
        response = requests.post(
            f"{BASE_URL}/api/ai/classify-intent",
            json=payload,
            allow_redirects=True,
            timeout=60
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] == True
        # Should use anthropic or fallback
        assert data["provider"] in ["openai", "anthropic", "gemini"]


class TestAIGenerateDocs:
    """Test AI generate-docs endpoint"""
    
    def test_generate_docs_for_service(self):
        """POST /api/ai/generate-docs - Works for existing service"""
        # First get a service ID
        search_response = requests.get(
            f"{BASE_URL}/api/search?limit=1",
            allow_redirects=True
        )
        assert search_response.status_code == 200
        
        services = search_response.json().get("results", [])
        if not services:
            pytest.skip("No services available for testing")
        
        service_id = services[0]["service_id"]
        
        # Generate docs
        payload = {"service_id": service_id}
        
        response = requests.post(
            f"{BASE_URL}/api/ai/generate-docs",
            json=payload,
            allow_redirects=True,
            timeout=60
        )
        assert response.status_code == 200
        
        data = response.json()
        assert data["success"] == True
        assert "documentation" in data
        assert data["service_id"] == service_id
        
        # Documentation should be non-empty markdown
        assert len(data["documentation"]) > 100
    
    def test_generate_docs_for_nonexistent_service(self):
        """POST /api/ai/generate-docs - Returns 404 for non-existent service"""
        payload = {"service_id": "nonexistent_service_12345"}
        
        response = requests.post(
            f"{BASE_URL}/api/ai/generate-docs",
            json=payload,
            allow_redirects=True,
            timeout=60
        )
        assert response.status_code == 404


class TestAIProviderFallback:
    """Test AI provider fallback mechanism"""
    
    def test_fallback_order_is_correct(self):
        """Verify fallback order: OpenAI -> Anthropic -> Gemini"""
        response = requests.get(f"{BASE_URL}/api/ai/providers", allow_redirects=True)
        assert response.status_code == 200
        
        data = response.json()
        assert data["fallback_order"] == ["openai", "anthropic", "gemini"]


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
