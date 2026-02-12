"""
Onboarding Agent - Automatically tests new services and generates tutorials

Purpose:
- Auto-test newly registered services
- Generate sample API calls
- Create quick-start guides
- Reduce friction for providers
- Accelerate service adoption

Protocols Used:
- ACP (testing)
- A2A (integration testing)
- ANP (emit onboarding events)
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import uuid
import json

from database import db
from services.anp_events import emit_anp_event, ANPEventType
from .base import BaseAgent

logger = logging.getLogger(__name__)


class OnboardingAgent(BaseAgent):
    """
    Agent that helps onboard new services with automated testing and documentation.
    """
    
    AGENT_TYPE = "onboarding"
    AGENT_NAME = "Onboarding Agent"
    
    # Rate limits
    MAX_ACTIONS_PER_MINUTE = 10
    MAX_ACTIONS_PER_HOUR = 60
    MAX_ACTIONS_PER_DAY = 200
    
    def get_capabilities(self) -> List[str]:
        return [
            "service_testing",
            "sample_generation",
            "tutorial_creation",
            "integration_validation",
            "quick_start_guides",
            "anp_broadcast"
        ]
    
    async def run(self) -> Dict[str, Any]:
        """Execute onboarding cycle for new services"""
        if not await self.can_execute():
            return {"status": "rate_limited", "onboarded": 0}
        
        results = {
            "status": "completed",
            "services_onboarded": 0,
            "samples_generated": 0,
            "tutorials_created": 0,
            "errors": []
        }
        
        try:
            # Find services without onboarding data
            services = await db.services.find(
                {
                    "status": "active",
                    "$or": [
                        {"onboarding_complete": {"$exists": False}},
                        {"onboarding_complete": False}
                    ]
                },
                {"_id": 0}
            ).limit(20).to_list(20)
            
            for service in services:
                try:
                    onboarding_result = await self._onboard_service(service)
                    results["services_onboarded"] += 1
                    results["samples_generated"] += onboarding_result.get("samples", 0)
                    results["tutorials_created"] += 1 if onboarding_result.get("tutorial") else 0
                    
                except Exception as e:
                    results["errors"].append(f"Error onboarding {service['service_id']}: {str(e)}")
            
            await self.record_action("onboarding_cycle", results)
            
            logger.info(f"Onboarding cycle completed: {results['services_onboarded']} services")
            
        except Exception as e:
            logger.error(f"Onboarding cycle error: {e}")
            results["status"] = "error"
            results["errors"].append(str(e))
        
        return results
    
    async def _onboard_service(self, service: Dict[str, Any]) -> Dict[str, Any]:
        """Onboard a single service"""
        service_id = service["service_id"]
        now = datetime.now(timezone.utc).isoformat()
        
        result = {
            "service_id": service_id,
            "samples": 0,
            "tutorial": False,
            "test_passed": False
        }
        
        # Step 1: Generate sample API calls
        samples = await self._generate_sample_calls(service)
        result["samples"] = len(samples)
        
        # Step 2: Test the service
        test_result = await self._test_service(service)
        result["test_passed"] = test_result.get("passed", False)
        
        # Step 3: Generate quick-start tutorial
        tutorial = await self._generate_tutorial(service, samples, test_result)
        result["tutorial"] = True
        
        # Step 4: Generate SDK snippets
        sdk_snippets = await self._generate_sdk_snippets(service)
        
        # Store onboarding data
        onboarding_doc = {
            "service_id": service_id,
            "samples": samples,
            "test_result": test_result,
            "tutorial": tutorial,
            "sdk_snippets": sdk_snippets,
            "onboarded_at": now,
            "onboarded_by": self.agent_id
        }
        
        await db.service_onboarding.update_one(
            {"service_id": service_id},
            {"$set": onboarding_doc},
            upsert=True
        )
        
        # Update service as onboarded
        await db.services.update_one(
            {"service_id": service_id},
            {
                "$set": {
                    "onboarding_complete": True,
                    "onboarding_data": {
                        "samples_count": len(samples),
                        "test_passed": result["test_passed"],
                        "has_tutorial": True,
                        "onboarded_at": now
                    }
                }
            }
        )
        
        # Emit ANP event
        await emit_anp_event(
            event_type="service.onboarded",
            service_id=service_id,
            agent_id=self.agent_id,
            payload={
                "service_name": service.get("name"),
                "samples_generated": len(samples),
                "test_passed": result["test_passed"]
            }
        )
        
        return result
    
    async def _generate_sample_calls(self, service: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate sample API calls for a service"""
        samples = []
        input_schema = service.get("input_schema", {})
        
        # Generate basic sample
        basic_sample = {
            "name": "Basic Call",
            "description": f"Simple call to {service.get('name')}",
            "request": {
                "method": "POST",
                "endpoint": f"/api/mcp/call",
                "headers": {
                    "Content-Type": "application/json",
                    "X-Agent-ID": "your-agent-id",
                    "X-Payment-Proof": "your-payment-proof"
                },
                "body": {
                    "tool_name": service.get("name", "").lower().replace(" ", "_"),
                    "arguments": self._generate_sample_arguments(input_schema)
                }
            },
            "expected_response": {
                "status": 200,
                "body": service.get("output_schema", {"result": "..."})
            }
        }
        samples.append(basic_sample)
        
        # Generate sandbox sample
        if service.get("sandbox_enabled"):
            sandbox_sample = {
                "name": "Sandbox Call (Free)",
                "description": f"Free sandbox call to try {service.get('name')}",
                "request": {
                    "method": "POST",
                    "endpoint": f"/api/sandbox/call/{service['service_id']}",
                    "headers": {
                        "Content-Type": "application/json",
                        "X-Agent-ID": "your-agent-id"
                    },
                    "body": {
                        "input": self._generate_sample_arguments(input_schema)
                    }
                },
                "expected_response": {
                    "status": 200,
                    "body": {"sandbox": True, "result": "..."}
                }
            }
            samples.append(sandbox_sample)
        
        return samples
    
    def _generate_sample_arguments(self, schema: Dict) -> Dict:
        """Generate sample arguments from schema"""
        sample = {}
        for key, value in schema.items():
            field_type = value.get("type", "string") if isinstance(value, dict) else "string"
            
            if field_type == "string":
                sample[key] = f"sample_{key}"
            elif field_type == "number" or field_type == "integer":
                sample[key] = 42
            elif field_type == "boolean":
                sample[key] = True
            elif field_type == "array":
                sample[key] = ["item1", "item2"]
            elif field_type == "object":
                sample[key] = {"nested": "value"}
            else:
                sample[key] = f"sample_{key}"
        
        return sample if sample else {"input": "sample_input"}
    
    async def _test_service(self, service: Dict[str, Any]) -> Dict[str, Any]:
        """Test the service and return results"""
        test_result = {
            "passed": True,
            "tests": [],
            "timestamp": datetime.now(timezone.utc).isoformat()
        }
        
        # Test 1: Schema validation
        schema_test = {
            "name": "Schema Validation",
            "passed": bool(service.get("input_schema") or service.get("description")),
            "message": "Input schema or description is defined"
        }
        test_result["tests"].append(schema_test)
        
        # Test 2: Endpoint configuration
        endpoint_test = {
            "name": "Endpoint Configuration",
            "passed": bool(service.get("endpoint_url") or service.get("sandbox_enabled")),
            "message": "Endpoint URL or sandbox is configured"
        }
        test_result["tests"].append(endpoint_test)
        
        # Test 3: Pricing configuration
        pricing_test = {
            "name": "Pricing Configuration",
            "passed": service.get("price_per_request", -1) >= 0,
            "message": "Price per request is set"
        }
        test_result["tests"].append(pricing_test)
        
        # Test 4: Protocol support
        has_protocol = any([
            service.get("mcp_compatible"),
            service.get("acp_enabled"),
            service.get("a2a_enabled")
        ])
        protocol_test = {
            "name": "Protocol Support",
            "passed": has_protocol,
            "message": "At least one protocol is enabled"
        }
        test_result["tests"].append(protocol_test)
        
        # Overall pass/fail
        test_result["passed"] = all(t["passed"] for t in test_result["tests"])
        test_result["score"] = sum(1 for t in test_result["tests"] if t["passed"]) / len(test_result["tests"]) * 100
        
        return test_result
    
    async def _generate_tutorial(
        self,
        service: Dict[str, Any],
        samples: List[Dict],
        test_result: Dict
    ) -> Dict[str, Any]:
        """Generate a quick-start tutorial"""
        service_name = service.get("name", "Service")
        
        tutorial = {
            "title": f"Quick Start: {service_name}",
            "sections": [
                {
                    "title": "Overview",
                    "content": service.get("description", f"Welcome to {service_name}.")
                },
                {
                    "title": "Pricing",
                    "content": f"This service costs {service.get('price_per_request', 0)} credits per request."
                }
            ]
        }
        
        # Add sandbox section if available
        if service.get("sandbox_enabled"):
            tutorial["sections"].append({
                "title": "Try for Free",
                "content": f"You can make up to {service.get('sandbox_call_limit', 10)} free calls to test this service before paying."
            })
        
        # Add sample code section
        if samples:
            tutorial["sections"].append({
                "title": "Example Request",
                "content": json.dumps(samples[0]["request"], indent=2),
                "type": "code"
            })
        
        # Add protocols section
        protocols = []
        if service.get("mcp_compatible"):
            protocols.append("MCP")
        if service.get("acp_enabled"):
            protocols.append("ACP")
        if service.get("a2a_enabled"):
            protocols.append("A2A")
        
        if protocols:
            tutorial["sections"].append({
                "title": "Supported Protocols",
                "content": f"This service supports: {', '.join(protocols)}"
            })
        
        return tutorial
    
    async def _generate_sdk_snippets(self, service: Dict[str, Any]) -> Dict[str, str]:
        """Generate SDK code snippets for the service"""
        service_id = service["service_id"]
        service_name = service.get("name", "service").lower().replace(" ", "_")
        
        snippets = {
            "python": f'''from nexus_agent_sdk import NexusClient

client = NexusClient(api_key="your-api-key")

# Call the service
result = client.call(
    service_id="{service_id}",
    input={{"query": "your input"}}
)
print(result)
''',
            "javascript": f'''import {{ NexusClient }} from 'nexus-agent-sdk';

const client = new NexusClient({{ apiKey: 'your-api-key' }});

// Call the service
const result = await client.call({{
    serviceId: '{service_id}',
    input: {{ query: 'your input' }}
}});
console.log(result);
''',
            "curl": f'''curl -X POST "{service.get('endpoint_url', 'https://api.nexus.ai')}/api/mcp/call" \\
  -H "Content-Type: application/json" \\
  -H "X-Agent-ID: your-agent-id" \\
  -d '{{"tool_name": "{service_name}", "arguments": {{"query": "your input"}}}}'
'''
        }
        
        return snippets
    
    async def get_onboarding_data(self, service_id: str) -> Optional[Dict]:
        """Get onboarding data for a service"""
        return await db.service_onboarding.find_one(
            {"service_id": service_id},
            {"_id": 0}
        )
    
    async def onboard_single_service(self, service_id: str) -> Dict[str, Any]:
        """Onboard a specific service (event-triggered)"""
        if not await self.can_execute():
            return {"status": "rate_limited"}
        
        service = await db.services.find_one(
            {"service_id": service_id},
            {"_id": 0}
        )
        
        if not service:
            return {"status": "error", "error": "Service not found"}
        
        result = await self._onboard_service(service)
        await self.record_action("single_onboarding", {"service_id": service_id, **result})
        
        return result
