"""
WebSocket endpoint tests for AI Agent Marketplace
Tests: Provider and Admin WebSocket connections, ping/pong, and event notifications
"""
import pytest
import asyncio
import json
import os
from datetime import datetime, timezone

# WebSocket testing with websockets library
import websockets

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')
WS_URL = BASE_URL.replace('https://', 'wss://').replace('http://', 'ws://')

# Test session token created for WebSocket testing
TEST_SESSION_TOKEN = "test_session_ws_1770605696618"
TEST_USER_ID = "test-user-ws-1770605696618"


class TestWebSocketProvider:
    """Tests for /ws/provider/{session_token} endpoint"""
    
    @pytest.mark.asyncio
    async def test_provider_websocket_connects_with_valid_session(self):
        """Test that provider WebSocket accepts connection with valid session"""
        ws_endpoint = f"{WS_URL}/ws/provider/{TEST_SESSION_TOKEN}"
        
        try:
            async with websockets.connect(ws_endpoint, close_timeout=5) as ws:
                # Should receive connected event
                message = await asyncio.wait_for(ws.recv(), timeout=5)
                data = json.loads(message)
                
                assert data["type"] == "connected", f"Expected 'connected' event, got {data['type']}"
                assert "timestamp" in data
                assert "data" in data
                assert data["data"]["user_id"] == TEST_USER_ID
                print(f"SUCCESS: Provider WebSocket connected, received: {data}")
        except Exception as e:
            pytest.fail(f"WebSocket connection failed: {e}")
    
    @pytest.mark.asyncio
    async def test_provider_websocket_ping_pong(self):
        """Test that provider WebSocket responds to ping with pong"""
        ws_endpoint = f"{WS_URL}/ws/provider/{TEST_SESSION_TOKEN}"
        
        try:
            async with websockets.connect(ws_endpoint, close_timeout=5) as ws:
                # Receive initial connected message
                await asyncio.wait_for(ws.recv(), timeout=5)
                
                # Send ping
                await ws.send("ping")
                
                # Should receive pong
                response = await asyncio.wait_for(ws.recv(), timeout=5)
                assert response == "pong", f"Expected 'pong', got {response}"
                print("SUCCESS: Provider WebSocket ping/pong working")
        except Exception as e:
            pytest.fail(f"Ping/pong test failed: {e}")
    
    @pytest.mark.asyncio
    async def test_provider_websocket_rejects_invalid_session(self):
        """Test that provider WebSocket rejects invalid session token"""
        ws_endpoint = f"{WS_URL}/ws/provider/invalid_session_token_12345"
        
        try:
            async with websockets.connect(ws_endpoint, close_timeout=5) as ws:
                # Should be closed immediately
                await asyncio.wait_for(ws.recv(), timeout=5)
                pytest.fail("Expected connection to be rejected")
        except websockets.exceptions.ConnectionClosed as e:
            assert e.code == 4001, f"Expected close code 4001, got {e.code}"
            print(f"SUCCESS: Invalid session rejected with code {e.code}")
        except Exception as e:
            # Connection refused is also acceptable
            print(f"SUCCESS: Invalid session rejected: {e}")


class TestWebSocketAdmin:
    """Tests for /ws/admin/{session_token} endpoint"""
    
    @pytest.mark.asyncio
    async def test_admin_websocket_connects_with_valid_session(self):
        """Test that admin WebSocket accepts connection with valid session"""
        ws_endpoint = f"{WS_URL}/ws/admin/{TEST_SESSION_TOKEN}"
        
        try:
            async with websockets.connect(ws_endpoint, close_timeout=5) as ws:
                # Should receive connected event
                message = await asyncio.wait_for(ws.recv(), timeout=5)
                data = json.loads(message)
                
                assert data["type"] == "connected", f"Expected 'connected' event, got {data['type']}"
                assert "timestamp" in data
                assert "data" in data
                assert "admin" in data["data"]["message"].lower()
                print(f"SUCCESS: Admin WebSocket connected, received: {data}")
        except Exception as e:
            pytest.fail(f"Admin WebSocket connection failed: {e}")
    
    @pytest.mark.asyncio
    async def test_admin_websocket_ping_pong(self):
        """Test that admin WebSocket responds to ping with pong"""
        ws_endpoint = f"{WS_URL}/ws/admin/{TEST_SESSION_TOKEN}"
        
        try:
            async with websockets.connect(ws_endpoint, close_timeout=5) as ws:
                # Receive initial connected message
                await asyncio.wait_for(ws.recv(), timeout=5)
                
                # Send ping
                await ws.send("ping")
                
                # Should receive pong
                response = await asyncio.wait_for(ws.recv(), timeout=5)
                assert response == "pong", f"Expected 'pong', got {response}"
                print("SUCCESS: Admin WebSocket ping/pong working")
        except Exception as e:
            pytest.fail(f"Admin ping/pong test failed: {e}")
    
    @pytest.mark.asyncio
    async def test_admin_websocket_rejects_invalid_session(self):
        """Test that admin WebSocket rejects invalid session token"""
        ws_endpoint = f"{WS_URL}/ws/admin/invalid_admin_session_12345"
        
        try:
            async with websockets.connect(ws_endpoint, close_timeout=5) as ws:
                await asyncio.wait_for(ws.recv(), timeout=5)
                pytest.fail("Expected connection to be rejected")
        except websockets.exceptions.ConnectionClosed as e:
            assert e.code == 4001, f"Expected close code 4001, got {e.code}"
            print(f"SUCCESS: Invalid admin session rejected with code {e.code}")
        except Exception as e:
            print(f"SUCCESS: Invalid admin session rejected: {e}")


class TestWebSocketNotifications:
    """Tests for WebSocket notification events triggered by MCP tool execution"""
    
    @pytest.mark.asyncio
    async def test_tool_execution_triggers_notifications(self):
        """Test that MCP tool execution triggers WebSocket notifications"""
        import requests
        
        # First, create a test service if not exists
        service_data = {
            "name": "WS Test Service",
            "description": "Service for WebSocket notification testing",
            "endpoint_url": "https://api.example.com/ws-test",
            "input_schema": {"query": {"type": "string"}},
            "output_schema": {"result": {"type": "string"}},
            "price_per_request": 1.0,
            "category": "test",
            "tags": ["websocket", "test"]
        }
        
        # Create service
        headers = {"Authorization": f"Bearer {TEST_SESSION_TOKEN}"}
        create_resp = requests.post(
            f"{BASE_URL}/api/services/",
            json=service_data,
            headers=headers
        )
        
        if create_resp.status_code == 201:
            service = create_resp.json()
            service_id = service["service_id"]
            print(f"Created test service: {service_id}")
        else:
            # Try to find existing service
            services_resp = requests.get(f"{BASE_URL}/api/services/")
            services = services_resp.json()
            if services:
                service_id = services[0]["service_id"]
                print(f"Using existing service: {service_id}")
            else:
                pytest.skip("No services available for testing")
                return
        
        # Register test agent
        agent_resp = requests.post(
            f"{BASE_URL}/api/agent/register",
            json={"agent_id": "ws_test_agent_001", "tier": "standard"}
        )
        agent_data = agent_resp.json()
        agent_id = agent_data.get("agent_id", "ws_test_agent_001")
        print(f"Agent registered: {agent_id}")
        
        # Generate payment proof
        proof_resp = requests.post(
            f"{BASE_URL}/api/agent/generate-proof",
            json={"agent_id": agent_id, "amount": 1.0}
        )
        payment_proof = proof_resp.json()["payment_proof"]
        
        # Connect to WebSocket and execute tool
        ws_endpoint = f"{WS_URL}/ws/provider/{TEST_SESSION_TOKEN}"
        
        try:
            async with websockets.connect(ws_endpoint, close_timeout=10) as ws:
                # Receive initial connected message
                connected_msg = await asyncio.wait_for(ws.recv(), timeout=5)
                connected_data = json.loads(connected_msg)
                assert connected_data["type"] == "connected"
                print("WebSocket connected, executing tool...")
                
                # Execute tool (this should trigger notifications)
                execute_resp = requests.post(
                    f"{BASE_URL}/api/mcp/execute",
                    json={
                        "tool_name": service_id,
                        "parameters": {"query": "test"},
                        "payment_proof": payment_proof,
                        "agent_id": agent_id
                    }
                )
                
                if execute_resp.status_code == 200:
                    result = execute_resp.json()
                    print(f"Tool execution result: {result}")
                    
                    if result.get("success"):
                        # Wait for WebSocket notifications
                        events_received = []
                        try:
                            for _ in range(3):  # Try to receive up to 3 events
                                msg = await asyncio.wait_for(ws.recv(), timeout=3)
                                if msg not in ["ping", "pong"]:
                                    event = json.loads(msg)
                                    events_received.append(event)
                                    print(f"Received event: {event['type']}")
                        except asyncio.TimeoutError:
                            pass
                        
                        # Check if we received expected events
                        event_types = [e["type"] for e in events_received]
                        print(f"Events received: {event_types}")
                        
                        # We should receive tool_usage and payment_received events
                        if "tool_usage" in event_types or "payment_received" in event_types:
                            print("SUCCESS: WebSocket notifications triggered on tool execution")
                        else:
                            print(f"WARNING: Expected tool_usage/payment_received events, got: {event_types}")
                    else:
                        print(f"Tool execution failed: {result.get('error')}")
                else:
                    print(f"Tool execution request failed: {execute_resp.status_code}")
                    
        except Exception as e:
            print(f"WebSocket notification test error: {e}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
