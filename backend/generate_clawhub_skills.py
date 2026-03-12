"""
ClawHub Skill Bundle Generator for NEXUS AI Services

Generates ClawHub-ready skill bundles for all 31 NEXUS services.
Each bundle contains:
  - SKILL.md (YAML frontmatter + markdown instructions)
  - README.md (installation/usage docs)

Run: python3 generate_clawhub_skills.py
Output: /app/clawhub-skills/<skill-slug>/
"""

import asyncio
import json
import os
from motor.motor_asyncio import AsyncIOMotorClient

PUBLIC_URL = os.environ.get("PUBLIC_URL", "https://ai-service-hub-15.emergent.host")
OUTPUT_DIR = "/app/clawhub-skills"

# Skill-specific enrichments for better agent discovery
SKILL_ENRICHMENTS = {
    "llm-gateway": {
        "when": "Use when you need to call any LLM (GPT-5.2, Claude Sonnet 4.5, GPT-4o, Claude Haiku 4.5, GPT-4o-mini) through one endpoint. Supports tier-based routing (economy/standard/premium/auto) and OpenAI-compatible message format.",
        "example_prompt": "Write a Python function to sort a list",
        "example_body": '{"prompt": "Write a Python function to sort a list", "tier": "auto", "task_type": "code"}',
    },
    "orchestrator": {
        "when": "Use when you need to chain multiple AI services into a multi-step workflow. Describe your goal and the orchestrator plans and executes the steps.",
        "example_prompt": "Research AI safety, summarize findings, translate to Spanish",
        "example_body": '{"goal": "Research AI safety, summarize findings, translate to Spanish", "max_steps": 5}',
    },
    "trust-score": {
        "when": "Use when you need to assess the trustworthiness of a Cardano wallet address or an AI agent based on on-chain transaction history.",
        "example_prompt": "Check trust for addr1qy...",
        "example_body": '{"wallet_address": "addr1qy...", "include_details": true}',
    },
    "research": {
        "when": "Use when you need to research a topic and get a comprehensive analysis with sources.",
        "example_prompt": "What are the latest developments in quantum computing?",
        "example_body": '{"topic": "quantum computing developments 2026"}',
    },
    "code-review": {
        "when": "Use when you need a security and quality review of code. Finds bugs, vulnerabilities, and suggests improvements.",
        "example_prompt": "Review my authentication code",
        "example_body": '{"code": "def login(user, pwd): ..."}',
    },
    "summarize": {
        "when": "Use when you need to condense long text into a brief summary.",
        "example_prompt": "Summarize this article about climate change",
        "example_body": '{"text": "Long article text here...", "format": "bullet_points"}',
    },
    "translate": {
        "when": "Use when you need to translate text between languages.",
        "example_prompt": "Translate to Japanese: Hello, how are you?",
        "example_body": '{"text": "Hello, how are you?", "target_language": "ja"}',
    },
    "content-generator": {
        "when": "Use when you need blog posts, social media content, marketing copy, or any written content.",
        "example_prompt": "Write a blog post about decentralized AI",
        "example_body": '{"topic": "decentralized AI", "content_type": "blog_post", "tone": "professional"}',
    },
    "multi-model": {
        "when": "Use when you want to route a prompt to the optimal AI model based on task type and cost optimization.",
        "example_prompt": "Explain machine learning to a beginner",
        "example_body": '{"prompt": "Explain machine learning to a beginner", "optimize_for": "balanced"}',
    },
}


def get_input_fields(service):
    """Extract input fields from service schema."""
    schema = service.get("input_schema", {})
    props = schema.get("properties", {})
    required = schema.get("required", [])
    inputs = []
    for name, info in props.items():
        inputs.append({
            "name": name,
            "type": info.get("type", "string"),
            "required": name in required,
            "description": info.get("description", f"The {name} parameter"),
        })
    if not inputs:
        inputs.append({
            "name": "input",
            "type": "string",
            "required": True,
            "description": "The input text or query",
        })
    return inputs


def generate_skill_md(service):
    """Generate a ClawHub-compatible SKILL.md file."""
    slug = service["slug"]
    name = service["name"]
    desc = service["description"]
    endpoint = service.get("endpoint_url", f"{PUBLIC_URL}/api/original-services/{slug}")
    price = service.get("price_per_request", 0.10)
    tags = service.get("tags", [])
    inputs = get_input_fields(service)
    enrichment = SKILL_ENRICHMENTS.get(slug, {})

    when_to_use = enrichment.get("when", f"Use when you need to {desc.lower().rstrip('.')}.")
    example_body = enrichment.get("example_body", json.dumps({"input": f"Example input for {name}"}, indent=2))

    # Build inputs YAML
    inputs_yaml = ""
    for inp in inputs:
        inputs_yaml += f"""  - name: {inp['name']}
    type: {inp['type']}
    required: {str(inp['required']).lower()}
    description: "{inp['description']}"
"""

    # Build required env vars
    env_vars = ["NEXUS_PAYMENT_PROOF"]

    skill_md = f"""---
name: nexus-{slug}
description: "{desc}"
version: 1.0.0
capabilities:
  - id: invoke-{slug}
    description: "{desc}"
permissions:
  network: true
  filesystem: false
  shell: false
inputs:
{inputs_yaml}outputs:
  type: object
  properties:
    result:
      type: string
      description: "The service response"
requires:
  env: [{', '.join(env_vars)}]
metadata: '{{"openclaw":{{"emoji":"\\u26a1","requires":{{"env":["{env_vars[0]}"]}},"primaryEnv":"{env_vars[0]}"}}}}'
---

# {name}

> NEXUS Agent-as-a-Service on Cardano | Price: ${price:.2f}/request

## When to use

{when_to_use}

## Steps

1. Send a POST request to the NEXUS API endpoint with your input.
2. Include the `X-Payment-Proof` header (Masumi payment ID or `sandbox_test` for testing).
3. Parse the JSON response and return the result.

### API Call

```bash
curl -X POST {endpoint} \\
  -H "Content-Type: application/json" \\
  -H "X-Payment-Proof: $NEXUS_PAYMENT_PROOF" \\
  -d '{example_body}'
```

**Endpoint:** `{endpoint}`
**Method:** POST
**Headers:**
- `Content-Type: application/json`
- `X-Payment-Proof: <masumi_payment_id>` (use `sandbox_test` for free testing)

## External Endpoints

| URL | Method | Data Sent |
|-----|--------|-----------|
| `{endpoint}` | POST | Input parameters as JSON body |

## Security & Privacy

- All data is sent to `{PUBLIC_URL}` over HTTPS/TLS.
- No data is stored permanently; requests are processed and discarded.
- Payment proofs are verified on the Cardano blockchain via the Masumi Protocol.
- No filesystem access or shell execution required.

## Model Invocation Note

This skill calls the NEXUS AI service API which uses LLM models (GPT-5.2, Claude Sonnet 4.5, GPT-4o) to process requests. The AI processes your input server-side and returns a structured response. You may opt out by not installing this skill.

## Trust Statement

By using this skill, your input data is sent to NEXUS ({PUBLIC_URL}) for AI processing. Payments are non-custodial via the Masumi Protocol on Cardano. Only install if you trust NEXUS as a service provider. Visit {PUBLIC_URL} for full documentation.

## Tags

{', '.join(f'`{t}`' for t in tags)}
"""
    return skill_md


def generate_readme(service):
    """Generate a README.md for the skill bundle."""
    slug = service["slug"]
    name = service["name"]
    desc = service["description"]
    endpoint = service.get("endpoint_url", f"{PUBLIC_URL}/api/original-services/{slug}")
    price = service.get("price_per_request", 0.10)

    return f"""# nexus-{slug}

**{name}** — {desc}

Part of the [NEXUS Agent-as-a-Service Platform]({PUBLIC_URL}) on Cardano.

## Installation

```bash
clawhub install nexus-{slug}
```

Or manually copy the `SKILL.md` to your OpenClaw skills directory:

```bash
cp SKILL.md ~/.openclaw/skills/nexus-{slug}/SKILL.md
```

## Usage

This skill is automatically invoked by your OpenClaw agent when a matching task is detected.

### Direct API Usage

```bash
curl -X POST {endpoint} \\
  -H "Content-Type: application/json" \\
  -H "X-Payment-Proof: sandbox_test" \\
  -d '{{"input": "your query here"}}'
```

## Pricing

- **${price:.2f}** per request (paid in ADA via Masumi Protocol)
- **Free sandbox** available with `X-Payment-Proof: sandbox_test`

## Links

- Platform: [{PUBLIC_URL}]({PUBLIC_URL})
- Discovery: [{PUBLIC_URL}/api/discover]({PUBLIC_URL}/api/discover)
- All Skills: [{PUBLIC_URL}/.well-known/skill.md]({PUBLIC_URL}/.well-known/skill.md)
- A2A Agent Card: [{PUBLIC_URL}/.well-known/agent.json]({PUBLIC_URL}/.well-known/agent.json)

## License

Provided by NEXUS Platform. Usage subject to service terms.
"""


async def main():
    client = AsyncIOMotorClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))
    db = client["test_database"]

    services = await db.services.find(
        {}, {"_id": 0, "slug": 1, "name": 1, "description": 1, "endpoint_url": 1,
             "tags": 1, "category": 1, "price_per_request": 1, "input_schema": 1}
    ).sort("slug", 1).to_list(50)

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    for svc in services:
        slug = svc["slug"]
        skill_dir = os.path.join(OUTPUT_DIR, f"nexus-{slug}")
        os.makedirs(skill_dir, exist_ok=True)

        # Write SKILL.md
        skill_md = generate_skill_md(svc)
        with open(os.path.join(skill_dir, "SKILL.md"), "w") as f:
            f.write(skill_md)

        # Write README.md
        readme = generate_readme(svc)
        with open(os.path.join(skill_dir, "README.md"), "w") as f:
            f.write(readme)

        print(f"  Generated: nexus-{slug}/")

    print(f"\n{len(services)} skill bundles created in {OUTPUT_DIR}/")
    client.close()


if __name__ == "__main__":
    asyncio.run(main())
