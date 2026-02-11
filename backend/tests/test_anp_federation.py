"""
ANP Federation-Ready Tests
Tests for the Agent Network Protocol federation-ready implementation.
Features tested:
- GET /api/anp/config - Federation config with feed endpoints
- GET /api/anp/network/info - Network info with capabilities
- GET /api/anp/feed/export - JSON format export
- GET /api/anp/feed/export?format=ndjson - NDJSON format export
- GET /api/anp/feed/events - ANP events stream
- GET /api/anp/services - Services with anp_global_id
- GET /api/anp/discover - Discovery with protocol_version
- Globally unique service identifiers (anp://{network_id}/{service_id})
- Standardized event schemas
"""

import pytest
import requests
import os
import uuid
from datetime import datetime

# Get BASE_URL from environment
BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test constants
ANP_NETWORK_ID = "nexus-primary"  # Expected from .env
ANP_PROTOCOL_VERSION = "1.0"
ANP_FEED_VERSION = "1.0"


class TestANPConfig:
    """Tests for GET /api/anp/config endpoint"""
    
    def test_config_returns_200(self):
        """Test that /api/anp/config returns 200"""
        response = requests.get(f"{BASE_URL}/api/anp/config")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: /api/anp/config returns 200")
    
    def test_config_federation_ready(self):
        """Test that config shows federation_ready: true"""
        response = requests.get(f"{BASE_URL}/api/anp/config")
        data = response.json()
        assert data.get("federation_ready") == True, f"Expected federation_ready=True, got {data.get('federation_ready')}"
        print("PASS: federation_ready is True")
    
    def test_config_federation_status_outbound_only(self):
        """Test that federation_status is 'outbound_only' for MVP"""
        response = requests.get(f"{BASE_URL}/api/anp/config")
        data = response.json()
        assert data.get("federation_status") == "outbound_only", f"Expected 'outbound_only', got {data.get('federation_status')}"
        print("PASS: federation_status is 'outbound_only'")
    
    def test_config_has_feed_endpoints(self):
        """Test that config includes feed_endpoints with JSON and NDJSON URLs"""
        response = requests.get(f"{BASE_URL}/api/anp/config")
        data = response.json()
        
        assert "feed_endpoints" in data, "Missing feed_endpoints in config"
        feed_endpoints = data["feed_endpoints"]
        
        assert "json" in feed_endpoints, "Missing 'json' in feed_endpoints"
        assert "ndjson" in feed_endpoints, "Missing 'ndjson' in feed_endpoints"
        assert "events" in feed_endpoints, "Missing 'events' in feed_endpoints"
        
        assert feed_endpoints["json"] == "/api/anp/feed/export", f"Unexpected json endpoint: {feed_endpoints['json']}"
        assert feed_endpoints["ndjson"] == "/api/anp/feed/export?format=ndjson", f"Unexpected ndjson endpoint: {feed_endpoints['ndjson']}"
        assert feed_endpoints["events"] == "/api/anp/feed/events", f"Unexpected events endpoint: {feed_endpoints['events']}"
        
        print("PASS: feed_endpoints contains json, ndjson, and events URLs")
    
    def test_config_has_network_id(self):
        """Test that config includes network_id"""
        response = requests.get(f"{BASE_URL}/api/anp/config")
        data = response.json()
        
        assert "network_id" in data, "Missing network_id in config"
        assert data["network_id"] == ANP_NETWORK_ID, f"Expected network_id={ANP_NETWORK_ID}, got {data['network_id']}"
        print(f"PASS: network_id is '{ANP_NETWORK_ID}'")
    
    def test_config_has_protocol_version(self):
        """Test that config includes version"""
        response = requests.get(f"{BASE_URL}/api/anp/config")
        data = response.json()
        
        assert "version" in data, "Missing version in config"
        assert data["version"] == ANP_PROTOCOL_VERSION, f"Expected version={ANP_PROTOCOL_VERSION}, got {data['version']}"
        print(f"PASS: version is '{ANP_PROTOCOL_VERSION}'")
    
    def test_config_has_global_id_format(self):
        """Test that config includes global_id_format"""
        response = requests.get(f"{BASE_URL}/api/anp/config")
        data = response.json()
        
        assert "global_id_format" in data, "Missing global_id_format in config"
        assert "anp://" in data["global_id_format"], f"global_id_format should contain 'anp://', got {data['global_id_format']}"
        print(f"PASS: global_id_format is '{data['global_id_format']}'")


class TestANPNetworkInfo:
    """Tests for GET /api/anp/network/info endpoint"""
    
    def test_network_info_returns_200(self):
        """Test that /api/anp/network/info returns 200"""
        response = requests.get(f"{BASE_URL}/api/anp/network/info")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: /api/anp/network/info returns 200")
    
    def test_network_info_has_capabilities(self):
        """Test that network info includes capabilities"""
        response = requests.get(f"{BASE_URL}/api/anp/network/info")
        data = response.json()
        
        assert "capabilities" in data, "Missing capabilities in network info"
        capabilities = data["capabilities"]
        
        assert "export_feed" in capabilities, "Missing export_feed capability"
        assert "export_events" in capabilities, "Missing export_events capability"
        assert "inbound_federation" in capabilities, "Missing inbound_federation capability"
        assert "cross_network_discovery" in capabilities, "Missing cross_network_discovery capability"
        
        print("PASS: network info has all required capabilities")
    
    def test_network_info_inbound_federation_false(self):
        """Test that inbound_federation is false (deferred for MVP)"""
        response = requests.get(f"{BASE_URL}/api/anp/network/info")
        data = response.json()
        
        capabilities = data.get("capabilities", {})
        assert capabilities.get("inbound_federation") == False, f"Expected inbound_federation=False, got {capabilities.get('inbound_federation')}"
        print("PASS: inbound_federation is False (deferred for MVP)")
    
    def test_network_info_cross_network_discovery_false(self):
        """Test that cross_network_discovery is false (deferred for MVP)"""
        response = requests.get(f"{BASE_URL}/api/anp/network/info")
        data = response.json()
        
        capabilities = data.get("capabilities", {})
        assert capabilities.get("cross_network_discovery") == False, f"Expected cross_network_discovery=False, got {capabilities.get('cross_network_discovery')}"
        print("PASS: cross_network_discovery is False (deferred for MVP)")
    
    def test_network_info_export_capabilities_true(self):
        """Test that export capabilities are true"""
        response = requests.get(f"{BASE_URL}/api/anp/network/info")
        data = response.json()
        
        capabilities = data.get("capabilities", {})
        assert capabilities.get("export_feed") == True, f"Expected export_feed=True, got {capabilities.get('export_feed')}"
        assert capabilities.get("export_events") == True, f"Expected export_events=True, got {capabilities.get('export_events')}"
        print("PASS: export_feed and export_events are True")
    
    def test_network_info_has_statistics(self):
        """Test that network info includes statistics"""
        response = requests.get(f"{BASE_URL}/api/anp/network/info")
        data = response.json()
        
        assert "statistics" in data, "Missing statistics in network info"
        stats = data["statistics"]
        
        assert "service_count" in stats, "Missing service_count in statistics"
        assert "event_count" in stats, "Missing event_count in statistics"
        print("PASS: network info has statistics with service_count and event_count")
    
    def test_network_info_has_feed_endpoints(self):
        """Test that network info includes feed_endpoints"""
        response = requests.get(f"{BASE_URL}/api/anp/network/info")
        data = response.json()
        
        assert "feed_endpoints" in data, "Missing feed_endpoints in network info"
        feed_endpoints = data["feed_endpoints"]
        
        assert "json" in feed_endpoints, "Missing json endpoint"
        assert "ndjson" in feed_endpoints, "Missing ndjson endpoint"
        assert "events" in feed_endpoints, "Missing events endpoint"
        print("PASS: network info has feed_endpoints")
    
    def test_network_info_federation_status(self):
        """Test that federation_status is outbound_only"""
        response = requests.get(f"{BASE_URL}/api/anp/network/info")
        data = response.json()
        
        assert data.get("federation_status") == "outbound_only", f"Expected 'outbound_only', got {data.get('federation_status')}"
        print("PASS: federation_status is 'outbound_only'")


class TestANPFeedExport:
    """Tests for GET /api/anp/feed/export endpoint"""
    
    def test_feed_export_json_returns_200(self):
        """Test that /api/anp/feed/export returns 200"""
        response = requests.get(f"{BASE_URL}/api/anp/feed/export")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: /api/anp/feed/export returns 200")
    
    def test_feed_export_json_has_metadata(self):
        """Test that JSON export has metadata section"""
        response = requests.get(f"{BASE_URL}/api/anp/feed/export")
        data = response.json()
        
        assert "metadata" in data, "Missing metadata in JSON export"
        metadata = data["metadata"]
        
        assert "network_id" in metadata, "Missing network_id in metadata"
        assert "protocol_version" in metadata, "Missing protocol_version in metadata"
        assert "feed_version" in metadata, "Missing feed_version in metadata"
        assert "service_count" in metadata, "Missing service_count in metadata"
        assert "generated_at" in metadata, "Missing generated_at in metadata"
        assert "federation_status" in metadata, "Missing federation_status in metadata"
        
        print("PASS: JSON export has complete metadata")
    
    def test_feed_export_json_has_services_array(self):
        """Test that JSON export has services array"""
        response = requests.get(f"{BASE_URL}/api/anp/feed/export")
        data = response.json()
        
        assert "services" in data, "Missing services in JSON export"
        assert isinstance(data["services"], list), "services should be a list"
        print(f"PASS: JSON export has services array with {len(data['services'])} services")
    
    def test_feed_export_json_metadata_values(self):
        """Test that JSON export metadata has correct values"""
        response = requests.get(f"{BASE_URL}/api/anp/feed/export")
        data = response.json()
        metadata = data["metadata"]
        
        assert metadata["network_id"] == ANP_NETWORK_ID, f"Expected network_id={ANP_NETWORK_ID}"
        assert metadata["protocol_version"] == ANP_PROTOCOL_VERSION, f"Expected protocol_version={ANP_PROTOCOL_VERSION}"
        assert metadata["feed_version"] == ANP_FEED_VERSION, f"Expected feed_version={ANP_FEED_VERSION}"
        assert metadata["federation_status"] == "outbound_only", "Expected federation_status=outbound_only"
        
        print("PASS: JSON export metadata has correct values")
    
    def test_feed_export_ndjson_returns_200(self):
        """Test that /api/anp/feed/export?format=ndjson returns 200"""
        response = requests.get(f"{BASE_URL}/api/anp/feed/export?format=ndjson")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: /api/anp/feed/export?format=ndjson returns 200")
    
    def test_feed_export_ndjson_content_type(self):
        """Test that NDJSON export has correct content type"""
        response = requests.get(f"{BASE_URL}/api/anp/feed/export?format=ndjson")
        content_type = response.headers.get("Content-Type", "")
        
        assert "ndjson" in content_type or "json" in content_type, f"Expected ndjson content type, got {content_type}"
        print(f"PASS: NDJSON export content type: {content_type}")
    
    def test_feed_export_ndjson_format(self):
        """Test that NDJSON export is valid JSON Lines format"""
        response = requests.get(f"{BASE_URL}/api/anp/feed/export?format=ndjson")
        lines = response.text.strip().split("\n")
        
        assert len(lines) >= 1, "NDJSON should have at least metadata line"
        
        # Parse first line (metadata)
        import json
        first_line = json.loads(lines[0])
        assert first_line.get("type") == "metadata", f"First line should be metadata, got {first_line.get('type')}"
        assert "network_id" in first_line, "Metadata should have network_id"
        assert "protocol_version" in first_line, "Metadata should have protocol_version"
        
        print(f"PASS: NDJSON export has {len(lines)} lines with valid format")
    
    def test_feed_export_ndjson_service_entries(self):
        """Test that NDJSON service entries have correct structure"""
        response = requests.get(f"{BASE_URL}/api/anp/feed/export?format=ndjson")
        lines = response.text.strip().split("\n")
        
        import json
        service_lines = [json.loads(line) for line in lines if json.loads(line).get("type") == "service"]
        
        for service_entry in service_lines:
            assert service_entry.get("type") == "service", "Service entry should have type=service"
            assert "data" in service_entry, "Service entry should have data field"
            
            data = service_entry["data"]
            assert "anp_global_id" in data, "Service data should have anp_global_id"
            assert data["anp_global_id"].startswith(f"anp://{ANP_NETWORK_ID}/"), f"anp_global_id should start with anp://{ANP_NETWORK_ID}/"
        
        print(f"PASS: NDJSON has {len(service_lines)} service entries with correct structure")


class TestANPFeedEvents:
    """Tests for GET /api/anp/feed/events endpoint"""
    
    def test_feed_events_returns_200(self):
        """Test that /api/anp/feed/events returns 200"""
        response = requests.get(f"{BASE_URL}/api/anp/feed/events")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: /api/anp/feed/events returns 200")
    
    def test_feed_events_has_network_id(self):
        """Test that events response has network_id"""
        response = requests.get(f"{BASE_URL}/api/anp/feed/events")
        data = response.json()
        
        assert "network_id" in data, "Missing network_id in events response"
        assert data["network_id"] == ANP_NETWORK_ID, f"Expected network_id={ANP_NETWORK_ID}"
        print("PASS: events response has correct network_id")
    
    def test_feed_events_has_protocol_version(self):
        """Test that events response has protocol_version"""
        response = requests.get(f"{BASE_URL}/api/anp/feed/events")
        data = response.json()
        
        assert "protocol_version" in data, "Missing protocol_version in events response"
        assert data["protocol_version"] == ANP_PROTOCOL_VERSION, f"Expected protocol_version={ANP_PROTOCOL_VERSION}"
        print("PASS: events response has correct protocol_version")
    
    def test_feed_events_has_events_array(self):
        """Test that events response has events array"""
        response = requests.get(f"{BASE_URL}/api/anp/feed/events")
        data = response.json()
        
        assert "events" in data, "Missing events array"
        assert isinstance(data["events"], list), "events should be a list"
        print(f"PASS: events response has events array with {len(data['events'])} events")
    
    def test_feed_events_federation_compatible(self):
        """Test that events response indicates federation compatibility"""
        response = requests.get(f"{BASE_URL}/api/anp/feed/events")
        data = response.json()
        
        assert data.get("federation_compatible") == True, f"Expected federation_compatible=True"
        print("PASS: events response has federation_compatible=True")


class TestANPServices:
    """Tests for GET /api/anp/services endpoint"""
    
    def test_services_returns_200(self):
        """Test that /api/anp/services returns 200"""
        response = requests.get(f"{BASE_URL}/api/anp/services")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: /api/anp/services returns 200")
    
    def test_services_has_network_id(self):
        """Test that services response has network_id"""
        response = requests.get(f"{BASE_URL}/api/anp/services")
        data = response.json()
        
        assert "network_id" in data, "Missing network_id"
        assert data["network_id"] == ANP_NETWORK_ID, f"Expected network_id={ANP_NETWORK_ID}"
        print("PASS: services response has correct network_id")
    
    def test_services_has_services_array(self):
        """Test that services response has services array"""
        response = requests.get(f"{BASE_URL}/api/anp/services")
        data = response.json()
        
        assert "services" in data, "Missing services array"
        assert isinstance(data["services"], list), "services should be a list"
        print(f"PASS: services response has services array")
    
    def test_services_have_anp_global_id(self):
        """Test that services have anp_global_id in correct format"""
        response = requests.get(f"{BASE_URL}/api/anp/services")
        data = response.json()
        
        for service in data.get("services", []):
            assert "anp_global_id" in service, f"Service {service.get('service_id')} missing anp_global_id"
            anp_global_id = service["anp_global_id"]
            assert anp_global_id.startswith(f"anp://{ANP_NETWORK_ID}/"), f"anp_global_id should start with anp://{ANP_NETWORK_ID}/, got {anp_global_id}"
        
        print(f"PASS: All {len(data.get('services', []))} services have valid anp_global_id format")
    
    def test_services_federation_compatible(self):
        """Test that services response indicates federation compatibility"""
        response = requests.get(f"{BASE_URL}/api/anp/services")
        data = response.json()
        
        assert data.get("federation_compatible") == True, f"Expected federation_compatible=True"
        print("PASS: services response has federation_compatible=True")


class TestANPDiscover:
    """Tests for GET /api/anp/discover endpoint"""
    
    def test_discover_returns_200(self):
        """Test that /api/anp/discover returns 200"""
        response = requests.get(f"{BASE_URL}/api/anp/discover")
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        print("PASS: /api/anp/discover returns 200")
    
    def test_discover_has_network_id(self):
        """Test that discover response has network_id"""
        response = requests.get(f"{BASE_URL}/api/anp/discover")
        data = response.json()
        
        assert "network_id" in data, "Missing network_id"
        assert data["network_id"] == ANP_NETWORK_ID, f"Expected network_id={ANP_NETWORK_ID}"
        print("PASS: discover response has correct network_id")
    
    def test_discover_has_protocol_version(self):
        """Test that discover response has protocol_version"""
        response = requests.get(f"{BASE_URL}/api/anp/discover")
        data = response.json()
        
        assert "protocol_version" in data, "Missing protocol_version"
        assert data["protocol_version"] == ANP_PROTOCOL_VERSION, f"Expected protocol_version={ANP_PROTOCOL_VERSION}"
        print("PASS: discover response has correct protocol_version")
    
    def test_discover_services_have_anp_global_id(self):
        """Test that discovered services have anp_global_id"""
        response = requests.get(f"{BASE_URL}/api/anp/discover")
        data = response.json()
        
        for service in data.get("services", []):
            assert "anp_global_id" in service, f"Service {service.get('service_id')} missing anp_global_id"
            anp_global_id = service["anp_global_id"]
            assert anp_global_id.startswith(f"anp://{ANP_NETWORK_ID}/"), f"Invalid anp_global_id format: {anp_global_id}"
        
        print(f"PASS: All discovered services have valid anp_global_id")
    
    def test_discover_federation_compatible(self):
        """Test that discover response indicates federation compatibility"""
        response = requests.get(f"{BASE_URL}/api/anp/discover")
        data = response.json()
        
        assert data.get("federation_compatible") == True, f"Expected federation_compatible=True"
        print("PASS: discover response has federation_compatible=True")
    
    def test_discover_federation_status(self):
        """Test that discover response has federation_status=outbound_only"""
        response = requests.get(f"{BASE_URL}/api/anp/discover")
        data = response.json()
        
        assert data.get("federation_status") == "outbound_only", f"Expected federation_status=outbound_only"
        print("PASS: discover response has federation_status=outbound_only")


class TestANPServiceSchema:
    """Tests for standardized service schema in export feed"""
    
    def test_export_service_has_protocols_field(self):
        """Test that exported services have protocols field"""
        response = requests.get(f"{BASE_URL}/api/anp/feed/export")
        data = response.json()
        
        for service in data.get("services", []):
            assert "protocols" in service, f"Service {service.get('service_id')} missing protocols field"
            protocols = service["protocols"]
            
            # Check expected protocol fields exist
            expected_protocols = ["mcp", "x402", "acp", "a2a", "anp", "agui"]
            for proto in expected_protocols:
                assert proto in protocols, f"Missing protocol field: {proto}"
        
        print("PASS: All exported services have protocols field with expected keys")
    
    def test_export_service_has_pricing_field(self):
        """Test that exported services have pricing field"""
        response = requests.get(f"{BASE_URL}/api/anp/feed/export")
        data = response.json()
        
        for service in data.get("services", []):
            assert "pricing" in service, f"Service {service.get('service_id')} missing pricing field"
            pricing = service["pricing"]
            
            assert "price_per_request" in pricing, "Missing price_per_request in pricing"
            assert "currency" in pricing, "Missing currency in pricing"
        
        print("PASS: All exported services have pricing field")
    
    def test_export_service_has_sandbox_field(self):
        """Test that exported services have sandbox field"""
        response = requests.get(f"{BASE_URL}/api/anp/feed/export")
        data = response.json()
        
        for service in data.get("services", []):
            assert "sandbox" in service, f"Service {service.get('service_id')} missing sandbox field"
            sandbox = service["sandbox"]
            
            assert "enabled" in sandbox, "Missing enabled in sandbox"
        
        print("PASS: All exported services have sandbox field")


class TestANPNetworkIDConfigurable:
    """Tests to verify ANP_NETWORK_ID is configurable"""
    
    def test_network_id_matches_env(self):
        """Test that network_id matches expected value from .env"""
        response = requests.get(f"{BASE_URL}/api/anp/config")
        data = response.json()
        
        # The expected value is 'nexus-primary' from .env
        assert data["network_id"] == "nexus-primary", f"Expected 'nexus-primary', got {data['network_id']}"
        print("PASS: network_id matches expected value 'nexus-primary'")
    
    def test_network_id_consistent_across_endpoints(self):
        """Test that network_id is consistent across all ANP endpoints"""
        endpoints = [
            "/api/anp/config",
            "/api/anp/network/info",
            "/api/anp/services",
            "/api/anp/discover",
            "/api/anp/feed/events"
        ]
        
        network_ids = []
        for endpoint in endpoints:
            response = requests.get(f"{BASE_URL}{endpoint}")
            data = response.json()
            network_ids.append(data.get("network_id"))
        
        # All should be the same
        assert all(nid == ANP_NETWORK_ID for nid in network_ids), f"Inconsistent network_ids: {network_ids}"
        print(f"PASS: network_id is consistent across all {len(endpoints)} endpoints")


# Run tests if executed directly
if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
