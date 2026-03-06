"""
SKILL.md Registry — Makes NEXUS both a skill publisher AND a skill tracker/registry.

Standard endpoints:
  GET  /.well-known/skill.md             — Master NEXUS skill (the "torrent file")
  GET  /api/skills                        — Registry: list all available skills
  GET  /api/skills/{slug}                 — Individual SKILL.md for a service (JSON)
  GET  /api/skills/{slug}/raw             — Raw markdown SKILL.md (agent-consumable)
  GET  /api/skills/search?q=...           — Semantic skill search (the "DHT lookup")

Architecture:
  - NEXUS publishes its own 30 service skills (seeder)
  - The /api/skills registry acts as a tracker for agent discovery
  - Progressive disclosure: metadata first, full schema on demand
  - Payment instructions baked into every skill
"""

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import PlainTextResponse
from typing import Optional
from datetime import datetime, timezone
import os

from database import db

router = APIRouter(tags=["Skills Registry"])

# Import the canonical service catalog
from routes.discover import SERVICES


def _base_url(request: Request) -> str:
    """Resolve the public-facing base URL. Prefers PUBLIC_URL env var."""
    public = os.environ.get("PUBLIC_URL")
    if public:
        return public.rstrip("/")
    url = str(request.base_url).rstrip("/")
    if "localhost" not in url:
        url = url.replace("http://", "https://")
    return url


def _generate_skill_md(svc: dict, base_url: str) -> str:
    """Generate a SKILL.md file for a single service following the AgentSkills standard."""
    tags_yaml = "\n".join(f"  - {t}" for t in svc["tags"])
    input_types_yaml = "\n".join(f"  - {t}" for t in svc["input_types"])

    # Build input params documentation
    params_lines = []
    for key, val in svc["input"].items():
        if isinstance(val, list):
            params_lines.append(f"  - `{key}`: one of {val}")
        else:
            params_lines.append(f"  - `{key}`: {val}")
    params_md = "\n".join(params_lines)

    return f"""---
skill: {svc["id"]}
version: "1.0.0"
name: "{svc["name"]}"
description: "{svc["desc"]}"
author: "NEXUS AaaS"
license: "commercial"
price: "{svc['price']} USDC equivalent in ADA"
tags:
{tags_yaml}
input_types:
{input_types_yaml}
protocols:
  - a2a
  - mcp
  - ucp
  - masumi
payment:
  protocol: masumi
  chain: cardano
  model: non-custodial-escrow
  create_endpoint: "{base_url}/api/masumi/create-payment"
  sandbox: "X-Payment-Proof: sandbox_test"
endpoints:
  invoke: "{base_url}/api/a2a/invoke/{svc['slug']}"
  agent_card: "{base_url}/api/a2a/agent-card/{svc['slug']}"
  direct: "{base_url}/api/original-services/{svc['slug']}"
discovery:
  skill_url: "{base_url}/api/skills/{svc['slug']}/raw"
  registry: "{base_url}/api/skills"
  well_known: "{base_url}/.well-known/skill.md"
---

# {svc["name"]}

{svc["desc"]}

## When to Use This Skill

Use this skill when you need to: {svc["desc"].lower()}.
This is a paid AI service on the Cardano blockchain with non-custodial escrow payments.

## Tools

### `{svc["id"]}`

**Endpoint:** `POST {base_url}/api/a2a/invoke/{svc["slug"]}`

**Input Parameters:**
{params_md}

**Headers Required:**
- `Content-Type: application/json`
- `X-Payment-Proof: <masumi_payment_id>` (or `sandbox_test` for free testing)

**Example Request:**
```json
{{
  "input": {{{_example_input(svc)}}}
}}
```

## Payment

This service costs **{svc["price"]} USDC** (paid in ADA via Masumi Protocol).

**Payment Flow:**
1. Create payment: `POST {base_url}/api/masumi/create-payment`
2. Lock funds in escrow via Masumi
3. Call this skill with the `X-Payment-Proof` header
4. Service executes → escrow auto-releases to provider

**Free Testing:** Use `X-Payment-Proof: sandbox_test` header for unlimited sandbox access.

## Discovery

- **A2A Agent Card:** `{base_url}/api/a2a/agent-card/{svc["slug"]}`
- **UCP Catalog:** `{base_url}/api/ucp/catalog/{svc["slug"]}`
- **Skills Registry:** `{base_url}/api/skills`
- **Well-Known:** `{base_url}/.well-known/skill.md`
"""


def _example_input(svc: dict) -> str:
    """Generate a minimal example input JSON snippet."""
    examples = {
        "research": '"topic": "quantum computing", "depth": "standard"',
        "code-review": '"code": "def hello(): print(\'world\')", "language": "python"',
        "document-extract": '"text": "Invoice #123, Date: 2026-01-15, Amount: $500", "extract_fields": ["dates", "amounts"]',
        "multi-model": '"prompt": "Explain blockchain in simple terms", "optimize_for": "quality"',
        "content-generator": '"content_type": "blog_post", "topic": "AI agents", "tone": "professional"',
        "text-to-sql": '"question": "Show top 10 customers by revenue", "table_schema": "CREATE TABLE customers (id INT, name TEXT, revenue DECIMAL)", "database_type": "postgresql"',
        "sentiment-analysis": '"text": "This product is amazing, best purchase ever!", "analysis_type": "comprehensive"',
        "summarize": '"content": "Long document text here...", "summary_type": "executive"',
        "translate": '"text": "Hello world", "target_language": "japanese", "formality": "formal"',
        "image-analysis": '"image_description": "A sunset over the ocean with a sailboat", "analysis_type": "comprehensive"',
        "data-validation": '"data": {"email": "test@example.com", "age": 25}, "validation_type": "comprehensive"',
        "teammate": '"task": "Help me debug this API error", "task_type": "debugging"',
        "mcp-bridge": '"mcp_server": "ipfs", "operation": "upload", "parameters": {"content": "Hello IPFS"}',
        "orchestrator": '"goal": "Research AI safety, then summarize the findings", "max_steps": 3',
        "trust-score": '"wallet_address": "addr1q...", "include_details": true',
    }
    return examples.get(svc["slug"], f'"input": "example for {svc["name"]}"')


def _generate_master_skill_md(base_url: str) -> str:
    """Generate the master SKILL.md for the entire NEXUS platform."""
    service_list = "\n".join(
        f"| [{s['name']}]({base_url}/api/skills/{s['slug']}/raw) | {s['desc'][:60]}... | ${s['price']:.2f} |"
        for s in SERVICES
    )

    service_yaml = "\n".join(
        f'  - slug: "{s["slug"]}"\n    name: "{s["name"]}"\n    price: "{s["price"]}"\n    skill_url: "{base_url}/api/skills/{s["slug"]}/raw"'
        for s in SERVICES
    )

    return f"""---
skill: nexus-aaas
version: "2.0.0"
name: "NEXUS — Agent-as-a-Service on Cardano"
description: "A non-custodial marketplace of 30 AI services for autonomous agents. Discover, pay, and invoke AI tools on-chain via Cardano."
author: "NEXUS Protocol"
license: "commercial"
tags:
  - marketplace
  - ai-services
  - cardano
  - non-custodial
  - agent-to-agent
  - orchestration
  - trust
  - blockchain
protocols:
  - a2a
  - mcp
  - ucp
  - anp
  - masumi
  - agentskills
payment:
  protocol: masumi
  chain: cardano
  model: non-custodial-escrow
  token: ADA
  create_endpoint: "{base_url}/api/masumi/create-payment"
  sandbox: "X-Payment-Proof: sandbox_test"
discovery:
  well_known_agent: "{base_url}/.well-known/agent.json"
  well_known_skill: "{base_url}/.well-known/skill.md"
  well_known_ucp: "{base_url}/.well-known/ucp.json"
  skills_registry: "{base_url}/api/skills"
  skills_search: "{base_url}/api/skills/search"
  a2a_cards: "{base_url}/api/a2a/agent-cards"
  ucp_catalog: "{base_url}/api/ucp/catalog"
  discover_api: "{base_url}/api/discover"
  openapi: "{base_url}/api/openapi.json"
services:
{service_yaml}
---

# NEXUS — Agent-as-a-Service on Cardano

The first non-custodial Agent-as-a-Service platform on Cardano. 30 AI services that autonomous agents can discover, pay for, and use without any human intervention.

## When to Use This Skill

Use NEXUS when your agent needs to:
- **Research** a topic, **analyze** code, **translate** text, **summarize** documents
- **Chain multiple AI tasks** into a single workflow (Orchestrator Agent)
- **Assess trust** of a Cardano wallet or agent before transacting (Trust Agent)
- **Generate content**, validate data, extract entities, convert formats
- Access any of 30 AI capabilities via a single payment protocol

## How Discovery Works

```
1. Agent reads this SKILL.md → sees 30 available services
2. Agent picks a service → reads its individual SKILL.md for full schema
3. Agent creates payment → POST /api/masumi/create-payment (or sandbox_test)
4. Agent invokes → POST /api/a2a/invoke/{{slug}} with X-Payment-Proof header
5. Service executes → escrow auto-releases → agent gets result
```

## Available Services

| Service | Description | Price |
|---------|------------|-------|
{service_list}

## Tools

### `discover_services`

Search for services by capability, price, or input type.

**Endpoint:** `GET {base_url}/api/discover`

**Parameters:**
- `q`: Free-text search
- `capability`: Filter by tag (e.g., "translation", "code", "trust")
- `max_price`: Maximum price in USDC
- `input_type`: Filter by input type (text, code, data, image)

### `invoke_service`

Execute any service via the A2A protocol.

**Endpoint:** `POST {base_url}/api/a2a/invoke/{{service_slug}}`

**Headers:**
- `Content-Type: application/json`
- `X-Payment-Proof: <masumi_payment_id>` or `sandbox_test`

**Body:**
```json
{{"input": {{...service-specific parameters...}}}}
```

### `get_skill`

Retrieve the full SKILL.md for any individual service.

**Endpoint:** `GET {base_url}/api/skills/{{slug}}/raw`

### `check_trust`

Assess the trust score of a wallet or agent before transacting.

**Endpoint:** `POST {base_url}/api/a2a/invoke/trust-score`

### `orchestrate_workflow`

Chain multiple services into a single automated workflow.

**Endpoint:** `POST {base_url}/api/a2a/invoke/orchestrator`

## Payment

All services use **Masumi Protocol** on **Cardano mainnet** for non-custodial escrow payments.

- **Token:** ADA
- **Model:** Non-custodial escrow (NEXUS never holds funds)
- **Sandbox:** Use `X-Payment-Proof: sandbox_test` for free testing
- **Create Payment:** `POST {base_url}/api/masumi/create-payment`

## Registry

NEXUS also serves as a **skills registry**. Agents can:
- List all skills: `GET {base_url}/api/skills`
- Search skills: `GET {base_url}/api/skills/search?q=translate`
- Get individual skill: `GET {base_url}/api/skills/{{slug}}/raw`

This makes NEXUS both a **service provider** and a **discovery hub** — like being both a website and a search engine.
"""


# ==================== Routes ====================

@router.get("/skills")
async def skills_registry(request: Request):
    """
    Skills Registry — List all available SKILL.md files (NEXUS + hosted third-party).
    This is the "tracker" endpoint. Agents query this to discover what skills exist.
    Like a BitTorrent tracker listing available torrents.
    """
    base_url = _base_url(request)

    # NEXUS native skills
    nexus_skills = [
        {
            "slug": svc["slug"],
            "id": svc["id"],
            "name": svc["name"],
            "description": svc["desc"],
            "price": svc["price"],
            "tags": svc["tags"],
            "input_types": svc["input_types"],
            "skill_url": f"{base_url}/api/skills/{svc['slug']}/raw",
            "skill_json": f"{base_url}/api/skills/{svc['slug']}",
            "invoke_url": f"{base_url}/api/a2a/invoke/{svc['slug']}",
            "agent_card_url": f"{base_url}/api/a2a/agent-card/{svc['slug']}",
            "source": "nexus",
        }
        for svc in SERVICES
    ]

    # Hosted third-party skills
    hosted_docs = await db.registered_skills.find(
        {"status": "active"}, {"_id": 0, "api_key_hash": 0}
    ).to_list(200)

    hosted_skills = [
        {
            "slug": s["slug"],
            "id": s["skill_id"],
            "name": s["name"],
            "description": s["description"],
            "price": s["price"],
            "tags": s["tags"],
            "input_types": s["input_types"],
            "skill_url": s.get("skill_md_url") or f"{base_url}/api/skills/hosted/{s['skill_id']}/raw",
            "skill_json": f"{base_url}/api/skills/hosted/{s['skill_id']}",
            "invoke_url": s["invoke_url"],
            "provider": s.get("provider", {}),
            "trust_score": s.get("trust_score"),
            "source": "hosted",
        }
        for s in hosted_docs
    ]

    all_skills = nexus_skills + hosted_skills

    return {
        "schema_version": "1.1",
        "registry": "NEXUS AaaS Skills Registry",
        "description": f"{len(SERVICES)} native NEXUS skills + {len(hosted_skills)} hosted third-party skills on Cardano",
        "master_skill": f"{base_url}/api/well-known/skill.md",
        "total_skills": len(all_skills),
        "nexus_skills": len(nexus_skills),
        "hosted_skills": len(hosted_skills),
        "skills": all_skills,
        "register_your_skill": f"{base_url}/api/skills/register",
        "payment": {
            "protocol": "masumi",
            "chain": "cardano",
            "model": "non-custodial-escrow",
            "create_endpoint": f"{base_url}/api/masumi/create-payment",
            "sandbox": "X-Payment-Proof: sandbox_test",
        },
        "discovery": {
            "well_known_skill": f"{base_url}/api/well-known/skill.md",
            "well_known_agent": f"{base_url}/.well-known/agent.json",
            "skills_search": f"{base_url}/api/skills/search",
            "hosted_skills": f"{base_url}/api/skills/hosted",
            "registry_stats": f"{base_url}/api/skills/stats",
            "a2a_cards": f"{base_url}/api/a2a/agent-cards",
            "ucp_catalog": f"{base_url}/api/ucp/catalog",
            "discover_api": f"{base_url}/api/discover",
        },
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/skills/search")
async def skills_search(
    request: Request,
    q: Optional[str] = None,
    tag: Optional[str] = None,
    max_price: Optional[float] = None,
    input_type: Optional[str] = None,
    source: Optional[str] = None,
):
    """
    Semantic skill search — the "DHT lookup" for agents.
    Searches across NEXUS native skills AND hosted third-party skills.
    Use source=nexus or source=hosted to filter by origin.
    """
    base_url = _base_url(request)

    # NEXUS skills (convert to unified format)
    nexus_results = []
    if source != "hosted":
        for svc in SERVICES:
            nexus_results.append({
                "slug": svc["slug"],
                "name": svc["name"],
                "description": svc["desc"],
                "price": svc["price"],
                "tags": svc["tags"],
                "input_types": svc["input_types"],
                "skill_url": f"{base_url}/api/skills/{svc['slug']}/raw",
                "invoke_url": f"{base_url}/api/a2a/invoke/{svc['slug']}",
                "source": "nexus",
            })

    # Hosted skills
    hosted_results = []
    if source != "nexus":
        hosted_docs = await db.registered_skills.find(
            {"status": "active"}, {"_id": 0, "api_key_hash": 0}
        ).to_list(200)
        for s in hosted_docs:
            hosted_results.append({
                "slug": s["slug"],
                "name": s["name"],
                "description": s["description"],
                "price": s["price"],
                "tags": s["tags"],
                "input_types": s["input_types"],
                "skill_url": s.get("skill_md_url") or f"{base_url}/api/skills/hosted/{s['skill_id']}/raw",
                "invoke_url": s["invoke_url"],
                "provider": s.get("provider", {}).get("name", ""),
                "trust_score": s.get("trust_score"),
                "source": "hosted",
            })

    all_results = nexus_results + hosted_results

    # Apply filters
    if q:
        q_lower = q.lower()
        scored = []
        for svc in all_results:
            score = 0
            if q_lower in svc["name"].lower():
                score += 10
            if q_lower in svc["description"].lower():
                score += 5
            if any(q_lower in t for t in svc["tags"]):
                score += 8
            if score > 0:
                scored.append((score, svc))
        scored.sort(key=lambda x: -x[0])
        all_results = [s[1] for s in scored]

    if tag:
        t = tag.lower()
        all_results = [s for s in all_results if any(t in st for st in s["tags"])]

    if max_price is not None:
        all_results = [s for s in all_results if s["price"] <= max_price]

    if input_type:
        it = input_type.lower()
        all_results = [s for s in all_results if it in s["input_types"]]

    return {
        "query": {"q": q, "tag": tag, "max_price": max_price, "input_type": input_type, "source": source},
        "total": len(all_results),
        "skills": all_results,
    }


@router.get("/skills/{slug}")
async def get_skill_json(slug: str, request: Request):
    """
    Get structured skill metadata for a specific service (JSON).
    This is the "handshake" — the agent learns the full schema before invoking.
    """
    base_url = _base_url(request)
    svc = next((s for s in SERVICES if s["slug"] == slug), None)
    if not svc:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Skill '{slug}' not found")

    return {
        "skill": svc["id"],
        "version": "1.0.0",
        "name": svc["name"],
        "description": svc["desc"],
        "price": svc["price"],
        "price_display": f"{svc['price']} USDC equivalent in ADA",
        "tags": svc["tags"],
        "input_types": svc["input_types"],
        "input_schema": svc["input"],
        "protocols": ["a2a", "mcp", "ucp", "masumi"],
        "endpoints": {
            "invoke": f"{base_url}/api/a2a/invoke/{svc['slug']}",
            "direct": f"{base_url}/api/original-services/{svc['slug']}",
            "agent_card": f"{base_url}/api/a2a/agent-card/{svc['slug']}",
            "skill_raw": f"{base_url}/api/skills/{svc['slug']}/raw",
        },
        "payment": {
            "protocol": "masumi",
            "chain": "cardano",
            "model": "non-custodial-escrow",
            "create_endpoint": f"{base_url}/api/masumi/create-payment",
            "sandbox": "X-Payment-Proof: sandbox_test",
        },
        "example_request": {
            "method": "POST",
            "url": f"{base_url}/api/a2a/invoke/{svc['slug']}",
            "headers": {
                "Content-Type": "application/json",
                "X-Payment-Proof": "sandbox_test",
            },
            "body": {"input": {k: v for k, v in svc["input"].items()}},
        },
    }


@router.get("/skills/{slug}/raw")
async def get_skill_raw(slug: str, request: Request):
    """
    Raw SKILL.md for a specific service — the actual agent-consumable markdown.
    This is what an agent downloads and parses to learn how to use the service.
    Like downloading the .torrent file.
    """
    base_url = _base_url(request)
    svc = next((s for s in SERVICES if s["slug"] == slug), None)
    if not svc:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"Skill '{slug}' not found")

    md = _generate_skill_md(svc, base_url)
    return PlainTextResponse(content=md, media_type="text/markdown")
