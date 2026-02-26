"""
Test suite for External Integrations API endpoints
Tests Tier 1 (GitHub, OpenAPI, Postman) and Tier 2 (MCP, LangChain, LlamaIndex, Hugging Face) integrations
"""
import pytest
import requests
import os
import json

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://agent-marketplace-38.preview.emergentagent.com').rstrip('/')
SESSION_TOKEN = "integrations_test"

@pytest.fixture
def api_client():
    """Shared requests session with auth"""
    session = requests.Session()
    session.headers.update({
        "Content-Type": "application/json",
        "Authorization": f"Bearer {SESSION_TOKEN}"
    })
    session.cookies.set("session_token", SESSION_TOKEN)
    return session


class TestGitHubIntegration:
    """Test GitHub metadata fetching endpoints"""
    
    def test_github_metadata_valid_repo(self, api_client):
        """Test fetching metadata from a valid GitHub repository"""
        repo_url = "https://github.com/modelcontextprotocol/servers"
        response = api_client.get(f"{BASE_URL}/api/integrations/github/metadata?repo_url={repo_url}")
        
        assert response.status_code == 200
        data = response.json()
        assert data.get("success") == True
        assert "metadata" in data
        
        metadata = data["metadata"]
        assert "stars" in metadata
        assert "forks" in metadata
        assert "language" in metadata
        print(f"GitHub metadata: stars={metadata.get('stars')}, forks={metadata.get('forks')}, language={metadata.get('language')}")
    
    def test_github_metadata_invalid_repo(self, api_client):
        """Test fetching metadata from an invalid GitHub repository"""
        repo_url = "https://github.com/nonexistent-user-12345/nonexistent-repo-67890"
        response = api_client.get(f"{BASE_URL}/api/integrations/github/metadata?repo_url={repo_url}")
        
        assert response.status_code == 200
        data = response.json()
        # Should return success=False for invalid repos
        assert data.get("success") == False or "error" in data
        print(f"Invalid repo response: {data}")
    
    def test_github_readme_import(self, api_client):
        """Test importing README content from GitHub"""
        repo_url = "https://github.com/modelcontextprotocol/servers"
        response = api_client.get(f"{BASE_URL}/api/integrations/github/readme?repo_url={repo_url}")
        
        assert response.status_code == 200
        data = response.json()
        assert data.get("success") == True
        # Should have title or description extracted
        print(f"README import: title={data.get('title')}, description_length={len(data.get('description', ''))}")


class TestOpenAPIIntegration:
    """Test OpenAPI/Swagger validation endpoints"""
    
    def test_openapi_validate_valid_spec(self, api_client):
        """Test validating a valid OpenAPI specification"""
        # Use a well-known public OpenAPI spec
        payload = {
            "spec_url": "https://petstore3.swagger.io/api/v3/openapi.json"
        }
        response = api_client.post(f"{BASE_URL}/api/integrations/openapi/validate", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        assert data.get("success") == True
        assert "validation" in data
        
        validation = data["validation"]
        assert validation.get("is_valid") == True
        assert "endpoints_count" in validation
        print(f"OpenAPI validation: valid={validation.get('is_valid')}, endpoints={validation.get('endpoints_count')}")
    
    def test_openapi_validate_invalid_url(self, api_client):
        """Test validating an invalid OpenAPI URL"""
        payload = {
            "spec_url": "https://invalid-url-that-does-not-exist.com/openapi.json"
        }
        response = api_client.post(f"{BASE_URL}/api/integrations/openapi/validate", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        # The endpoint returns success=True but validation.is_valid=False for invalid specs
        # This is correct behavior - the request succeeded but the spec is invalid
        if data.get("success") == True:
            assert data.get("validation", {}).get("is_valid") == False
        else:
            assert "error" in data
        print(f"Invalid OpenAPI response: {data}")


class TestHuggingFaceIntegration:
    """Test Hugging Face model and space metadata endpoints"""
    
    def test_huggingface_model_fetch(self, api_client):
        """Test fetching metadata for a Hugging Face model"""
        model_id = "openai/whisper-large-v3"
        response = api_client.get(f"{BASE_URL}/api/integrations/huggingface/model?model_id={model_id}")
        
        assert response.status_code == 200
        data = response.json()
        assert data.get("success") == True
        assert "metadata" in data
        
        metadata = data["metadata"]
        assert "downloads" in metadata or "pipeline_tag" in metadata
        print(f"HuggingFace model: downloads={metadata.get('downloads')}, pipeline={metadata.get('pipeline_tag')}")
    
    def test_huggingface_model_invalid(self, api_client):
        """Test fetching metadata for an invalid model"""
        model_id = "nonexistent-org-12345/nonexistent-model-67890"
        response = api_client.get(f"{BASE_URL}/api/integrations/huggingface/model?model_id={model_id}")
        
        assert response.status_code == 200
        data = response.json()
        # Should return success=False for invalid models
        assert data.get("success") == False or "error" in data
        print(f"Invalid model response: {data}")
    
    def test_huggingface_space_fetch(self, api_client):
        """Test fetching metadata for a Hugging Face space"""
        space_id = "stabilityai/stable-diffusion"
        response = api_client.get(f"{BASE_URL}/api/integrations/huggingface/space?space_id={space_id}")
        
        assert response.status_code == 200
        data = response.json()
        # Space may or may not exist, but endpoint should work
        print(f"HuggingFace space response: {data}")


class TestFrameworkSnippets:
    """Test code snippet generation for LangChain/LlamaIndex"""
    
    def test_generate_snippets(self, api_client):
        """Test generating framework code snippets"""
        payload = {
            "service_name": "Test Weather API",
            "endpoint_url": "https://api.example.com/weather",
            "description": "Get weather data for any location"
        }
        response = api_client.post(f"{BASE_URL}/api/integrations/generate-snippets", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        
        # Should have LangChain and LlamaIndex snippets
        assert "langchain_snippet" in data
        assert "llamaindex_snippet" in data
        
        # Snippets should contain the service name
        assert "Test Weather API" in data["langchain_snippet"] or "weather" in data["langchain_snippet"].lower()
        assert "Test Weather API" in data["llamaindex_snippet"] or "weather" in data["llamaindex_snippet"].lower()
        
        print(f"LangChain snippet length: {len(data['langchain_snippet'])}")
        print(f"LlamaIndex snippet length: {len(data['llamaindex_snippet'])}")


class TestServiceWithIntegrations:
    """Test creating and updating services with integration fields"""
    
    def test_create_service_with_integrations(self, api_client):
        """Test creating a service with all integration fields"""
        payload = {
            "name": "TEST_Integration_Service",
            "description": "A test service with all integration fields",
            "endpoint_url": "https://api.example.com/test",
            "input_schema": {"query": "string"},
            "output_schema": {"result": "string"},
            "price_per_request": 1.0,
            "category": "ai",
            "tags": ["test", "integration"],
            # Tier 1: Developer Integrations
            "github_repo_url": "https://github.com/test/repo",
            "github_metadata": {"stars": 100, "forks": 20, "language": "Python", "is_manual": True},
            "openapi_spec_url": "https://api.example.com/openapi.json",
            "postman_collection_url": "https://postman.com/collections/test",
            # Tier 2: AI Agent Ecosystem
            "mcp_compatible": True,
            "mcp_server_name": "test-mcp-server",
            "langchain_compatible": True,
            "langchain_snippet": "# LangChain code here",
            "llamaindex_compatible": True,
            "llamaindex_snippet": "# LlamaIndex code here",
            "huggingface_model_id": "test/model",
            "huggingface_space_id": "test/space"
        }
        
        response = api_client.post(f"{BASE_URL}/api/services/", json=payload)
        
        assert response.status_code in [200, 201]
        data = response.json()
        
        # Verify integration fields are saved
        assert data.get("github_repo_url") == payload["github_repo_url"]
        assert data.get("mcp_compatible") == True
        assert data.get("langchain_compatible") == True
        assert data.get("llamaindex_compatible") == True
        assert data.get("huggingface_model_id") == payload["huggingface_model_id"]
        
        print(f"Created service with ID: {data.get('service_id')}")
        return data.get("service_id")
    
    def test_get_service_with_integrations(self, api_client):
        """Test that integration fields are returned when fetching a service"""
        # First create a service
        payload = {
            "name": "TEST_Integration_Fetch_Service",
            "description": "Test service for fetching",
            "endpoint_url": "https://api.example.com/fetch-test",
            "input_schema": {},
            "output_schema": {},
            "price_per_request": 0.5,
            "category": "utility",
            "tags": [],
            "mcp_compatible": True,
            "langchain_compatible": True
        }
        
        create_response = api_client.post(f"{BASE_URL}/api/services/", json=payload)
        assert create_response.status_code in [200, 201]
        service_id = create_response.json().get("service_id")
        
        # Fetch the service
        get_response = api_client.get(f"{BASE_URL}/api/services/{service_id}")
        assert get_response.status_code == 200
        
        data = get_response.json()
        assert data.get("mcp_compatible") == True
        assert data.get("langchain_compatible") == True
        
        print(f"Fetched service: {data.get('name')}, mcp_compatible={data.get('mcp_compatible')}")


class TestMCPToolsWithIntegrations:
    """Test that MCP tools endpoint returns integration badges"""
    
    def test_mcp_tools_include_integration_fields(self, api_client):
        """Test that /api/mcp/tools returns integration fields for tools"""
        response = api_client.get(f"{BASE_URL}/api/mcp/tools")
        
        assert response.status_code == 200
        data = response.json()
        
        assert "tools" in data
        tools = data["tools"]
        
        if len(tools) > 0:
            # Check that tools have integration-related fields
            tool = tools[0]
            print(f"Tool fields: {list(tool.keys())}")
            # Integration fields may be present if service has them
            print(f"Sample tool: {tool.get('name')}, mcp_compatible={tool.get('mcp_compatible', 'N/A')}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
