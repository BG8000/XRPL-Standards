# NEXUS AI Agent Marketplace - Python SDK

Official Python SDK for the NEXUS AI Agent Marketplace.

## Installation

```bash
pip install nexus-aimarket-sdk
```

Or install from source:

```bash
pip install httpx
# Then copy nexus_sdk.py to your project
```

## Quick Start

```python
from nexus_sdk import NexusClient

# Create a client (no auth needed for public endpoints)
client = NexusClient()

# Search for MCP-compatible services with sandbox mode
services = client.search(protocol="mcp", sandbox=True)
print(f"Found {services['total']} services")

# Get trending services
trending = client.trending(limit=10)
for svc in trending['trending']:
    print(f"  {svc['name']}: score {svc['trending_score']}")

# Get registry export (agents.json format)
registry = client.get_registry(protocol="aitp")
```

## Authenticated Operations

```python
from nexus_sdk import NexusClient

# Create client with API key
client = NexusClient(api_key="nxs_your_api_key_here")

# Register a new service (sandbox-only by default)
service = client.register_service(
    name="My AI Service",
    description="A powerful AI-powered API",
    category="ai",
    tags=["nlp", "text-generation"],
    price_per_request=0.5,
    sandbox_enabled=True,
    sandbox_call_limit=50
)
print(f"Registered: {service['service_id']}")

# Create webhook subscription
webhook = client.create_webhook_subscription(
    url="https://my-server.com/webhooks/nexus",
    events=["service.registered", "service.trending"]
)
print(f"Webhook secret: {webhook['secret']}")  # Save this!
```

## Async Usage

```python
import asyncio
from nexus_sdk import AsyncNexusClient

async def main():
    async with AsyncNexusClient() as client:
        # Search services
        services = await client.search(protocol="mcp")
        
        # Get trending
        trending = await client.trending()
        
        # Execute in sandbox
        result = await client.execute_sandbox(
            tool_name="text-analyzer",
            parameters={"text": "Hello world"},
            agent_id="my-agent-123"
        )
        print(result)

asyncio.run(main())
```

## Available Methods

### Discovery (No Auth Required)
- `search()` - Search services with filters
- `get_protocols()` - List supported protocols
- `get_categories()` - List categories
- `get_service(service_id)` - Get service details
- `get_service_health(service_id)` - Get health status

### Registry
- `get_registry()` - Get agents.json export
- `get_registry_stats()` - Get registry statistics

### Trending
- `trending()` - Get trending services
- `hot_sandbox()` - Get hot sandbox services
- `rising()` - Get fastest growing services

### Metrics
- `get_service_metrics(service_id)` - Service metrics
- `get_protocol_metrics(protocol)` - Protocol metrics
- `get_platform_metrics()` - Platform-wide metrics

### MCP Gateway
- `list_tools()` - List MCP tools
- `execute_tool()` - Execute with payment

### Sandbox
- `list_sandbox_services()` - List sandbox services
- `execute_sandbox()` - Execute in sandbox (free)
- `get_sandbox_usage()` - Check usage

### Agent Management
- `register_agent()` - Register new agent
- `get_agent_balance()` - Check balance
- `generate_payment_proof()` - Generate proof

### API Keys (Auth Required)
- `create_api_key()` - Create new key
- `list_api_keys()` - List your keys
- `rotate_api_key()` - Rotate key
- `revoke_api_key()` - Revoke key

### Service Registration (Auth Required)
- `register_service()` - Register service
- `list_my_services()` - List your services
- `update_service()` - Update service
- `request_promotion()` - Request production access

### Webhooks (Auth Required)
- `create_webhook_subscription()` - Subscribe to events
- `list_webhook_subscriptions()` - List subscriptions
- `delete_webhook_subscription()` - Unsubscribe

## Error Handling

```python
from nexus_sdk import NexusClient, NexusError, NexusRateLimitError, NexusAuthError

client = NexusClient(api_key="nxs_...")

try:
    result = client.search(protocol="mcp")
except NexusAuthError as e:
    print(f"Auth failed: {e.message}")
except NexusRateLimitError as e:
    print(f"Rate limited. Retry after {e.retry_after} seconds")
except NexusError as e:
    print(f"API error: {e.message} (status: {e.status_code})")
```

## License

MIT
