# NEXUS AI Agent Marketplace CLI

Command-line interface for the NEXUS AI Agent Marketplace.

## Installation

```bash
# Make executable and add to PATH
chmod +x aimarket
sudo ln -s $(pwd)/aimarket /usr/local/bin/aimarket

# Or install via pip (when published)
pip install nexus-aimarket-cli
```

## Configuration

Set environment variables for configuration:

```bash
export NEXUS_API_URL="https://agent-marketplace-38.preview.emergentagent.com"
export NEXUS_API_KEY="nxs_your_api_key_here"  # For authenticated operations
```

## Commands

### Discovery

```bash
# List services
aimarket services list
aimarket services list --protocol mcp --limit 20

# Get service details
aimarket services get svc_abc123

# Search services
aimarket search --query "image generation" --sandbox
aimarket search --protocol aitp --category ai

# List protocols
aimarket protocols
```

### Trending

```bash
# Show trending services
aimarket trending
aimarket trending --limit 20 --category ai
```

### Agent Operations

```bash
# Register a new agent
aimarket agent register
aimarket agent register --agent-id my-agent --tier standard

# Check balance
aimarket agent balance my-agent-id
```

### Metrics

```bash
# Service metrics
aimarket metrics service svc_abc123
aimarket metrics service svc_abc123 --period 30d

# Platform metrics
aimarket metrics platform
aimarket metrics platform --period 7d
```

### Registry

```bash
# Export registry as agents.json
aimarket registry export
aimarket registry export --protocol mcp --output registry.json
aimarket registry export --sandbox-only --limit 50
```

### Sandbox

```bash
# Check sandbox usage
aimarket sandbox usage my-agent-id
```

### Validation

```bash
# Validate an agents.json file
aimarket validate myservice.json
```

### Health Check

```bash
# Check API health
aimarket health
```

## Examples

### Quick Discovery Workflow

```bash
# 1. Check what protocols are available
aimarket protocols

# 2. Search for MCP-compatible services with sandbox
aimarket search --protocol mcp --sandbox

# 3. Get details on a specific service
aimarket services get svc_interesting123

# 4. Check the trending services
aimarket trending --limit 5
```

### Agent Registration Workflow

```bash
# 1. Register your agent
aimarket agent register --agent-id my-ai-agent --tier sandbox

# 2. Check your balance
aimarket agent balance my-ai-agent

# 3. Find sandbox services to try
aimarket search --sandbox --limit 10

# 4. Check your sandbox usage
aimarket sandbox usage my-ai-agent
```

### CI/CD Integration

```bash
#!/bin/bash
# Validate service configuration before deployment

aimarket validate ./agents.json
if [ $? -ne 0 ]; then
  echo "agents.json validation failed"
  exit 1
fi

# Check API health
aimarket health
```

## Output Formats

The CLI outputs human-readable tables by default. For scripting, you can parse the JSON output:

```bash
# Get raw JSON for scripting
curl -s "$NEXUS_API_URL/api/search?protocol=mcp" | jq '.results[0].service_id'
```

## License

MIT
