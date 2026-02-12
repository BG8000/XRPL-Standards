"""
ANP Subscriptions API Tests
Tests for WebSocket and REST endpoints for ANP event streaming
"""

import pytest
import requests
import os

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestANPSubscriptionsStats:
    """Test ANP Subscriptions stats endpoint"""
    
    def test_get_stats_returns_200(self):
        """GET /api/anp/subscriptions/stats - Returns subscription statistics"""
        response = requests.get(f"{BASE_URL}/api/anp/subscriptions/stats")
        assert response.status_code == 200
        
        data = response.json()
        assert "active_connections" in data
        assert "total_connections" in data
        assert "total_events_broadcast" in data
        assert "total_events_filtered" in data
        assert "connected_agents" in data
        assert isinstance(data["connected_agents"], list)
        print(f"Stats: active={data['active_connections']}, total={data['total_connections']}, broadcast={data['total_events_broadcast']}")


class TestANPSubscriptionsEventTypes:
    """Test ANP Subscriptions event-types endpoint"""
    
    def test_get_event_types_returns_200(self):
        """GET /api/anp/subscriptions/event-types - Returns available event types"""
        response = requests.get(f"{BASE_URL}/api/anp/subscriptions/event-types")
        assert response.status_code == 200
        
        data = response.json()
        assert "event_types" in data
        assert "total_types" in data
        assert isinstance(data["event_types"], list)
        assert data["total_types"] >= 0
        print(f"Total event types: {data['total_types']}")
    
    def test_event_types_have_required_fields(self):
        """Event types should have type, description, and count fields"""
        response = requests.get(f"{BASE_URL}/api/anp/subscriptions/event-types")
        assert response.status_code == 200
        
        data = response.json()
        if data["event_types"]:
            event_type = data["event_types"][0]
            assert "type" in event_type
            assert "description" in event_type
            assert "count" in event_type
            print(f"Sample event type: {event_type['type']} - {event_type['description']} (count: {event_type['count']})")


class TestANPSubscriptionsFeed:
    """Test ANP Subscriptions feed endpoint"""
    
    def test_get_feed_returns_200(self):
        """GET /api/anp/subscriptions/feed - Returns event feed"""
        response = requests.get(f"{BASE_URL}/api/anp/subscriptions/feed")
        assert response.status_code == 200
        
        data = response.json()
        assert "events" in data
        assert "count" in data
        assert "last_timestamp" in data
        assert "has_more" in data
        assert isinstance(data["events"], list)
        print(f"Feed: {data['count']} events, has_more={data['has_more']}")
    
    def test_feed_with_limit(self):
        """GET /api/anp/subscriptions/feed?limit=10 - Returns limited events"""
        response = requests.get(f"{BASE_URL}/api/anp/subscriptions/feed?limit=10")
        assert response.status_code == 200
        
        data = response.json()
        assert data["count"] <= 10
        print(f"Feed with limit=10: {data['count']} events returned")
    
    def test_feed_with_event_types_filter(self):
        """GET /api/anp/subscriptions/feed?event_types=service.health.updated - Filters by event type"""
        response = requests.get(f"{BASE_URL}/api/anp/subscriptions/feed?event_types=service.health.updated&limit=5")
        assert response.status_code == 200
        
        data = response.json()
        # All returned events should match the filter
        for event in data["events"]:
            assert event.get("event_type") == "service.health.updated"
        print(f"Filtered feed: {data['count']} service.health.updated events")


class TestANPSubscriptionsRecent:
    """Test ANP Subscriptions recent endpoint"""
    
    def test_get_recent_returns_200(self):
        """GET /api/anp/subscriptions/recent - Returns recent events"""
        response = requests.get(f"{BASE_URL}/api/anp/subscriptions/recent")
        assert response.status_code == 200
        
        data = response.json()
        assert "events" in data
        assert "count" in data
        assert "filters" in data
        print(f"Recent: {data['count']} events")
    
    def test_recent_with_limit(self):
        """GET /api/anp/subscriptions/recent?limit=5 - Returns limited recent events"""
        response = requests.get(f"{BASE_URL}/api/anp/subscriptions/recent?limit=5")
        assert response.status_code == 200
        
        data = response.json()
        assert data["count"] <= 5
        print(f"Recent with limit=5: {data['count']} events")
    
    def test_recent_with_event_type_filter(self):
        """GET /api/anp/subscriptions/recent?event_type=agent.registered - Filters by event type"""
        response = requests.get(f"{BASE_URL}/api/anp/subscriptions/recent?event_type=agent.registered&limit=5")
        assert response.status_code == 200
        
        data = response.json()
        for event in data["events"]:
            assert event.get("event_type") == "agent.registered"
        print(f"Recent filtered: {data['count']} agent.registered events")


class TestANPSubscriptionsExamples:
    """Test ANP Subscriptions examples endpoint"""
    
    def test_get_examples_returns_200(self):
        """GET /api/anp/subscriptions/examples - Returns subscription examples"""
        response = requests.get(f"{BASE_URL}/api/anp/subscriptions/examples")
        assert response.status_code == 200
        
        data = response.json()
        assert "websocket_url" in data
        assert "examples" in data
        assert "available_filters" in data
        print(f"Examples endpoint working, has {len(data['examples'])} code examples")
    
    def test_examples_have_code_samples(self):
        """Examples should include Python, JavaScript, and curl samples"""
        response = requests.get(f"{BASE_URL}/api/anp/subscriptions/examples")
        assert response.status_code == 200
        
        data = response.json()
        examples = data["examples"]
        assert "python" in examples
        assert "javascript" in examples
        assert "curl_polling" in examples
        print("All code examples present: python, javascript, curl_polling")


class TestANPSubscriptionsWebSocketEndpoint:
    """Test that WebSocket endpoint exists (can't fully test WS with requests)"""
    
    def test_websocket_endpoint_exists(self):
        """WebSocket endpoint should be documented in examples"""
        response = requests.get(f"{BASE_URL}/api/anp/subscriptions/examples")
        assert response.status_code == 200
        
        data = response.json()
        ws_url = data.get("websocket_url", "")
        assert "/api/anp/subscriptions/ws" in ws_url
        assert "agent_id" in ws_url
        assert "agent_name" in ws_url
        print(f"WebSocket URL documented: {ws_url}")


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
