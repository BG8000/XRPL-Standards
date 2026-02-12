"""
Documentation Agent - Auto-generates SDK examples and usage guides

Purpose:
- Generate SDK examples from API schemas
- Create usage guides and tutorials
- Maintain up-to-date documentation
- Lower integration barrier for developers

Protocols Used:
- ANP (emit documentation events)
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import json

from database import db
from services.anp_events import emit_anp_event
from .base import BaseAgent

logger = logging.getLogger(__name__)


class DocumentationAgent(BaseAgent):
    """
    Agent that auto-generates documentation and SDK examples.
    """
    
    AGENT_TYPE = "documentation"
    AGENT_NAME = "Documentation Agent"
    
    # Rate limits
    MAX_ACTIONS_PER_MINUTE = 10
    MAX_ACTIONS_PER_HOUR = 60
    MAX_ACTIONS_PER_DAY = 200
    
    def get_capabilities(self) -> List[str]:
        return [
            "sdk_example_generation",
            "usage_guide_creation",
            "api_documentation",
            "code_snippet_generation",
            "anp_broadcast"
        ]
    
    async def run(self) -> Dict[str, Any]:
        """Execute documentation generation cycle"""
        if not await self.can_execute():
            return {"status": "rate_limited", "documented": 0}
        
        results = {
            "status": "completed",
            "services_documented": 0,
            "examples_generated": 0,
            "guides_created": 0,
            "errors": []
        }
        
        try:
            # Find services without documentation
            services = await db.services.find(
                {
                    "status": "active",
                    "$or": [
                        {"documentation_generated": {"$exists": False}},
                        {"documentation_generated": False}
                    ]
                },
                {"_id": 0}
            ).limit(30).to_list(30)
            
            for service in services:
                try:
                    doc_result = await self._generate_documentation(service)
                    results["services_documented"] += 1
                    results["examples_generated"] += doc_result.get("examples", 0)
                    results["guides_created"] += 1 if doc_result.get("guide") else 0
                    
                except Exception as e:
                    results["errors"].append(f"Error documenting {service['service_id']}: {str(e)}")
            
            await self.record_action("documentation_cycle", results)
            
            logger.info(f"Documentation cycle completed: {results['services_documented']} services")
            
        except Exception as e:
            logger.error(f"Documentation cycle error: {e}")
            results["status"] = "error"
            results["errors"].append(str(e))
        
        return results
    
    async def _generate_documentation(self, service: Dict[str, Any]) -> Dict[str, Any]:
        """Generate documentation for a single service"""
        service_id = service["service_id"]
        service_name = service.get("name", "Service")
        now = datetime.now(timezone.utc).isoformat()
        
        result = {
            "service_id": service_id,
            "examples": 0,
            "guide": False
        }
        
        # Generate SDK examples for multiple languages
        sdk_examples = self._generate_sdk_examples(service)
        result["examples"] = len(sdk_examples)
        
        # Generate API reference
        api_reference = self._generate_api_reference(service)
        
        # Generate integration guide
        integration_guide = self._generate_integration_guide(service)
        result["guide"] = True
        
        # Generate curl examples
        curl_examples = self._generate_curl_examples(service)
        
        # Generate error handling guide
        error_guide = self._generate_error_guide(service)
        
        # Store documentation
        doc = {
            "service_id": service_id,
            "service_name": service_name,
            "sdk_examples": sdk_examples,
            "api_reference": api_reference,
            "integration_guide": integration_guide,
            "curl_examples": curl_examples,
            "error_guide": error_guide,
            "generated_at": now,
            "generated_by": self.agent_id
        }
        
        await db.service_documentation.update_one(
            {"service_id": service_id},
            {"$set": doc},
            upsert=True
        )
        
        # Update service
        await db.services.update_one(
            {"service_id": service_id},
            {
                "$set": {
                    "documentation_generated": True,
                    "documentation_updated_at": now,
                    "has_sdk_examples": True
                }
            }
        )
        
        return result
    
    def _generate_sdk_examples(self, service: Dict[str, Any]) -> Dict[str, Dict]:
        """Generate SDK examples for multiple languages"""
        service_id = service["service_id"]
        service_name = service.get("name", "service")
        input_schema = service.get("input_schema", {})
        
        sample_input = self._schema_to_sample(input_schema)
        
        examples = {
            "python": {
                "language": "python",
                "title": "Python SDK",
                "install": "pip install nexus-agent-sdk",
                "code": f'''from nexus_agent_sdk import NexusClient

# Initialize client
client = NexusClient(api_key="your-api-key")

# Make a request to {service_name}
response = client.call(
    service_id="{service_id}",
    input={json.dumps(sample_input, indent=4)}
)

print(response)

# With sandbox mode (free calls)
sandbox_response = client.sandbox_call(
    service_id="{service_id}",
    input={json.dumps(sample_input, indent=4)}
)
'''
            },
            "javascript": {
                "language": "javascript",
                "title": "JavaScript/TypeScript SDK",
                "install": "npm install nexus-agent-sdk",
                "code": f'''import {{ NexusClient }} from 'nexus-agent-sdk';

// Initialize client
const client = new NexusClient({{ apiKey: 'your-api-key' }});

// Make a request to {service_name}
const response = await client.call({{
    serviceId: '{service_id}',
    input: {json.dumps(sample_input, indent=4)}
}});

console.log(response);

// With sandbox mode (free calls)
const sandboxResponse = await client.sandboxCall({{
    serviceId: '{service_id}',
    input: {json.dumps(sample_input, indent=4)}
}});
'''
            },
            "typescript": {
                "language": "typescript",
                "title": "TypeScript with Types",
                "install": "npm install nexus-agent-sdk",
                "code": f'''import {{ NexusClient, ServiceResponse }} from 'nexus-agent-sdk';

const client = new NexusClient({{ apiKey: 'your-api-key' }});

interface {service_name.replace(" ", "")}Input {{
{self._generate_ts_interface(input_schema)}
}}

const input: {service_name.replace(" ", "")}Input = {json.dumps(sample_input, indent=4)};

const response: ServiceResponse = await client.call({{
    serviceId: '{service_id}',
    input
}});
'''
            }
        }
        
        return examples
    
    def _generate_api_reference(self, service: Dict[str, Any]) -> Dict[str, Any]:
        """Generate API reference documentation"""
        return {
            "endpoint": f"/api/mcp/call",
            "method": "POST",
            "headers": {
                "Content-Type": "application/json",
                "X-Agent-ID": "Your agent identifier",
                "X-Payment-Proof": "x402 payment proof (required for paid calls)"
            },
            "request_body": {
                "tool_name": service.get("name", "").lower().replace(" ", "_"),
                "arguments": service.get("input_schema", {})
            },
            "response": {
                "success": {
                    "status": 200,
                    "body": service.get("output_schema", {"result": "Service response"})
                },
                "error": {
                    "status": 400,
                    "body": {"error": "Error message", "code": "ERROR_CODE"}
                }
            },
            "rate_limits": {
                "requests_per_minute": service.get("rate_limit", 60),
                "sandbox_calls": service.get("sandbox_call_limit", 10)
            }
        }
    
    def _generate_integration_guide(self, service: Dict[str, Any]) -> Dict[str, Any]:
        """Generate step-by-step integration guide"""
        service_name = service.get("name", "Service")
        
        return {
            "title": f"Integrating {service_name}",
            "steps": [
                {
                    "step": 1,
                    "title": "Install the SDK",
                    "description": "Install the Nexus Agent SDK for your language",
                    "code": {
                        "python": "pip install nexus-agent-sdk",
                        "javascript": "npm install nexus-agent-sdk"
                    }
                },
                {
                    "step": 2,
                    "title": "Get API Key",
                    "description": "Create an API key from your dashboard at /api-keys"
                },
                {
                    "step": 3,
                    "title": "Try Sandbox Mode",
                    "description": f"Test with {service.get('sandbox_call_limit', 10)} free calls before paying"
                },
                {
                    "step": 4,
                    "title": "Add Credits",
                    "description": f"Add credits to your account. This service costs {service.get('price_per_request', 0)} credits per request."
                },
                {
                    "step": 5,
                    "title": "Make Production Calls",
                    "description": "Use the SDK to make production API calls"
                }
            ],
            "tips": [
                "Start with sandbox calls to test your integration",
                "Handle errors gracefully with try/catch blocks",
                "Monitor your credit balance to avoid service interruption",
                "Use webhooks to get notified of service updates"
            ]
        }
    
    def _generate_curl_examples(self, service: Dict[str, Any]) -> List[Dict[str, str]]:
        """Generate curl command examples"""
        service_id = service["service_id"]
        service_name = service.get("name", "service").lower().replace(" ", "_")
        sample_input = self._schema_to_sample(service.get("input_schema", {}))
        
        return [
            {
                "title": "Basic API Call",
                "command": f'''curl -X POST "https://api.nexus.ai/api/mcp/call" \\
  -H "Content-Type: application/json" \\
  -H "X-Agent-ID: your-agent-id" \\
  -H "X-Payment-Proof: your-payment-proof" \\
  -d '{{"tool_name": "{service_name}", "arguments": {json.dumps(sample_input)}}}'
'''
            },
            {
                "title": "Sandbox Call (Free)",
                "command": f'''curl -X POST "https://api.nexus.ai/api/sandbox/call/{service_id}" \\
  -H "Content-Type: application/json" \\
  -H "X-Agent-ID: your-agent-id" \\
  -d '{{"input": {json.dumps(sample_input)}}}'
'''
            }
        ]
    
    def _generate_error_guide(self, service: Dict[str, Any]) -> Dict[str, Any]:
        """Generate error handling guide"""
        return {
            "title": "Error Handling",
            "common_errors": [
                {
                    "code": "INSUFFICIENT_CREDITS",
                    "status": 402,
                    "description": "Your account doesn't have enough credits",
                    "solution": "Add more credits to your account"
                },
                {
                    "code": "INVALID_PAYMENT_PROOF",
                    "status": 401,
                    "description": "The x402 payment proof is invalid or expired",
                    "solution": "Generate a new payment proof"
                },
                {
                    "code": "RATE_LIMITED",
                    "status": 429,
                    "description": "Too many requests",
                    "solution": "Wait and retry with exponential backoff"
                },
                {
                    "code": "SANDBOX_LIMIT_EXCEEDED",
                    "status": 403,
                    "description": "Free sandbox calls exhausted",
                    "solution": "Upgrade to paid calls"
                },
                {
                    "code": "INVALID_INPUT",
                    "status": 400,
                    "description": "Request input doesn't match expected schema",
                    "solution": "Check the API reference for required fields"
                }
            ],
            "retry_strategy": {
                "description": "Recommended retry strategy for transient errors",
                "max_retries": 3,
                "backoff": "exponential",
                "initial_delay_ms": 1000
            }
        }
    
    def _schema_to_sample(self, schema: Dict) -> Dict:
        """Convert schema to sample values"""
        sample = {}
        for key, value in schema.items():
            field_type = value.get("type", "string") if isinstance(value, dict) else "string"
            
            if field_type == "string":
                sample[key] = "example_value"
            elif field_type == "number":
                sample[key] = 42.0
            elif field_type == "integer":
                sample[key] = 42
            elif field_type == "boolean":
                sample[key] = True
            elif field_type == "array":
                sample[key] = ["item1", "item2"]
            elif field_type == "object":
                sample[key] = {"key": "value"}
            else:
                sample[key] = "example"
        
        return sample if sample else {"input": "example_value"}
    
    def _generate_ts_interface(self, schema: Dict) -> str:
        """Generate TypeScript interface fields"""
        lines = []
        for key, value in schema.items():
            field_type = value.get("type", "string") if isinstance(value, dict) else "string"
            ts_type = {
                "string": "string",
                "number": "number",
                "integer": "number",
                "boolean": "boolean",
                "array": "any[]",
                "object": "Record<string, any>"
            }.get(field_type, "any")
            lines.append(f"    {key}: {ts_type};")
        
        return "\n".join(lines) if lines else "    input: string;"
    
    async def get_documentation(self, service_id: str) -> Optional[Dict]:
        """Get documentation for a service"""
        return await db.service_documentation.find_one(
            {"service_id": service_id},
            {"_id": 0}
        )
