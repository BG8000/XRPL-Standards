"""
Skill Hosting as a Service — Third-party providers register their SKILL.md on NEXUS.

NEXUS becomes the "tracker" / "DNS" of the agent economy:
  - Providers register skills → stored in MongoDB
  - Skills are auto-verified (format check + URL ping)
  - Trust Agent can score provider wallets
  - Agents discover ALL skills (NEXUS + third-party) via unified search
  - NEXUS never touches third-party traffic — just metadata

Endpoints:
  POST /api/skills/register              — Register a new third-party skill
  GET  /api/skills/hosted                — List all hosted (third-party) skills
  GET  /api/skills/hosted/{skill_id}     — Get a specific hosted skill
  PUT  /api/skills/hosted/{skill_id}     — Update a skill (provider auth via api_key)
  DELETE /api/skills/hosted/{skill_id}   — Remove a skill
  POST /api/skills/hosted/{skill_id}/verify — Admin: verify/reject a skill

The existing /api/skills and /api/skills/search are updated to merge results.
"""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import uuid
import logging
import re

from database import db

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Skill Hosting"])


# ==================== Models ====================

class SkillProvider(BaseModel):
    name: str = Field(..., description="Provider organization name")
    url: Optional[str] = Field(default=None, description="Provider website URL")
    wallet_address: Optional[str] = Field(default=None, description="Cardano wallet address (for trust scoring)")
    contact: Optional[str] = Field(default=None, description="Contact email")


class RegisterSkillRequest(BaseModel):
    name: str = Field(..., description="Skill/service name", min_length=3, max_length=100)
    description: str = Field(..., description="What the skill does", min_length=10, max_length=500)
    tags: List[str] = Field(..., description="Capability tags for discovery", min_length=1)
    input_types: List[str] = Field(default=["text"], description="Input types: text, code, data, image, audio")
    input_schema: Dict[str, Any] = Field(..., description="Input parameters schema")
    invoke_url: str = Field(..., description="URL where agents invoke this skill")
    price: float = Field(..., ge=0, description="Price per request in USDC")
    price_currency: str = Field(default="USDC", description="Price currency")
    provider: SkillProvider
    skill_md_url: Optional[str] = Field(default=None, description="External URL hosting your SKILL.md (optional)")
    payment_info: Optional[Dict[str, Any]] = Field(default=None, description="Custom payment instructions (optional, defaults to Masumi)")
    api_key: Optional[str] = Field(default=None, description="API key for future updates/deletes of this skill")


class UpdateSkillRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=3, max_length=100)
    description: Optional[str] = Field(default=None, min_length=10, max_length=500)
    tags: Optional[List[str]] = None
    input_types: Optional[List[str]] = None
    input_schema: Optional[Dict[str, Any]] = None
    invoke_url: Optional[str] = None
    price: Optional[float] = Field(default=None, ge=0)
    payment_info: Optional[Dict[str, Any]] = None
    api_key: str = Field(..., description="API key provided during registration")


class VerifySkillRequest(BaseModel):
    action: str = Field(..., description="approve or reject")
    reason: Optional[str] = Field(default=None, description="Reason for rejection")


def _base_url(request: Request) -> str:
    """Resolve the public-facing base URL. Prefers PUBLIC_URL env var."""
    public = os.environ.get("PUBLIC_URL")
    if public:
        return public.rstrip("/")
    url = str(request.base_url).rstrip("/")
    if "localhost" not in url:
        url = url.replace("http://", "https://")
    return url


def _slugify(name: str) -> str:
    """Create a URL-safe slug from a name."""
    slug = re.sub(r'[^a-z0-9]+', '-', name.lower()).strip('-')
    return slug[:60]


def _format_hosted_skill(skill: dict, base_url: str) -> dict:
    """Format a hosted skill for API response."""
    return {
        "skill_id": skill["skill_id"],
        "slug": skill["slug"],
        "name": skill["name"],
        "description": skill["description"],
        "tags": skill["tags"],
        "input_types": skill["input_types"],
        "input_schema": skill["input_schema"],
        "price": skill["price"],
        "price_currency": skill.get("price_currency", "USDC"),
        "provider": skill["provider"],
        "invoke_url": skill["invoke_url"],
        "skill_url": skill.get("skill_md_url") or f"{base_url}/api/skills/hosted/{skill['skill_id']}/raw",
        "skill_json_url": f"{base_url}/api/skills/hosted/{skill['skill_id']}",
        "status": skill["status"],
        "tier": skill.get("tier", "free"),
        "trust_score": skill.get("trust_score"),
        "verification": skill.get("verification", {}),
        "stats": skill.get("stats", {"discovery_count": 0}),
        "source": "hosted",
        "registered_at": skill.get("registered_at"),
    }


def _generate_hosted_skill_md(skill: dict, base_url: str) -> str:
    """Generate a SKILL.md for a hosted third-party skill."""
    tags_yaml = "\n".join(f"  - {t}" for t in skill["tags"])
    input_types_yaml = "\n".join(f"  - {t}" for t in skill["input_types"])
    params_md = "\n".join(f"  - `{k}`: {v}" for k, v in skill["input_schema"].items())

    payment_section = ""
    if skill.get("payment_info"):
        pi = skill["payment_info"]
        payment_section = f"""payment:
  protocol: {pi.get('protocol', 'custom')}
  chain: {pi.get('chain', 'n/a')}
  details: "{pi.get('details', 'See provider documentation')}"
"""
    else:
        payment_section = f"""payment:
  protocol: masumi
  chain: cardano
  model: non-custodial-escrow
  create_endpoint: "{base_url}/api/masumi/create-payment"
  sandbox: "X-Payment-Proof: sandbox_test"
"""

    provider = skill["provider"]

    return f"""---
skill: {skill["slug"]}
version: "1.0.0"
name: "{skill["name"]}"
description: "{skill["description"]}"
author: "{provider.get('name', 'Unknown')}"
author_url: "{provider.get('url', '')}"
license: "commercial"
price: "{skill['price']} {skill.get('price_currency', 'USDC')}"
tags:
{tags_yaml}
input_types:
{input_types_yaml}
{payment_section}endpoints:
  invoke: "{skill["invoke_url"]}"
discovery:
  registry: "{base_url}/api/skills"
  skill_url: "{base_url}/api/skills/hosted/{skill['skill_id']}/raw"
  hosted_by: "NEXUS AaaS Skills Registry"
trust:
  wallet: "{provider.get('wallet_address', 'not provided')}"
  score: {skill.get('trust_score', 'pending')}
  check_url: "{base_url}/api/a2a/invoke/trust-score"
---

# {skill["name"]}

{skill["description"]}

**Provider:** [{provider.get("name", "Unknown")}]({provider.get("url", "#")})
**Hosted on:** [NEXUS AaaS Skills Registry]({base_url}/api/skills)

## When to Use This Skill

{skill["description"]}

## Tools

### `{skill["slug"]}`

**Endpoint:** `POST {skill["invoke_url"]}`

**Input Parameters:**
{params_md}

**Headers Required:**
- `Content-Type: application/json`

## Payment

Price: **{skill["price"]} {skill.get("price_currency", "USDC")}** per request.

## Discovery

This skill is hosted on the **NEXUS AaaS Skills Registry** on Cardano.
- **Registry:** `{base_url}/api/skills`
- **Search:** `{base_url}/api/skills/search`
"""


# ==================== Verification Helpers ====================

async def _verify_skill_url(invoke_url: str) -> dict:
    """Ping the invoke URL to check if it's reachable."""
    try:
        import aiohttp
        async with aiohttp.ClientSession() as session:
            async with session.options(invoke_url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                return {"url_reachable": resp.status < 500, "status_code": resp.status}
    except Exception:
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.head(invoke_url, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    return {"url_reachable": resp.status < 500, "status_code": resp.status}
        except Exception as e:
            return {"url_reachable": False, "error": str(e)}


def _validate_skill_format(req: RegisterSkillRequest) -> List[str]:
    """Validate the skill registration data."""
    errors = []
    if not req.invoke_url.startswith(("http://", "https://")):
        errors.append("invoke_url must be a valid HTTP/HTTPS URL")
    if len(req.tags) == 0:
        errors.append("At least one tag is required")
    if len(req.input_schema) == 0:
        errors.append("input_schema must have at least one parameter")
    valid_input_types = {"text", "code", "data", "image", "audio", "video"}
    for it in req.input_types:
        if it not in valid_input_types:
            errors.append(f"Invalid input_type: {it}. Valid: {valid_input_types}")
    return errors


# ==================== Routes ====================

@router.post("/skills/register")
async def register_skill(req: RegisterSkillRequest, request: Request):
    """
    Register a third-party skill on the NEXUS registry.

    Your skill's SKILL.md will be hosted and discoverable by autonomous agents.
    The invoke_url stays yours — NEXUS never touches your traffic.

    Flow:
    1. Submit skill metadata → stored as "pending"
    2. Auto-verification: format check + URL ping
    3. If URL is reachable and format is valid → status becomes "active"
    4. Agents can now discover your skill via /api/skills/search
    """
    base_url = _base_url(request)

    # Validate format
    errors = _validate_skill_format(req)
    if errors:
        raise HTTPException(status_code=400, detail={"errors": errors})

    # Check for duplicate slug
    slug = _slugify(req.name)
    existing = await db.registered_skills.find_one({"slug": slug}, {"_id": 0})
    if existing:
        slug = f"{slug}-{uuid.uuid4().hex[:6]}"

    # Generate management key if not provided
    api_key = req.api_key or f"sk_{uuid.uuid4().hex}"

    skill_id = f"ext_{uuid.uuid4().hex[:16]}"

    # Auto-verify URL
    url_check = await _verify_skill_url(req.invoke_url)

    # Determine initial status
    status = "active" if url_check.get("url_reachable") else "pending"

    skill_doc = {
        "skill_id": skill_id,
        "slug": slug,
        "name": req.name,
        "description": req.description,
        "tags": [t.lower().strip() for t in req.tags],
        "input_types": req.input_types,
        "input_schema": req.input_schema,
        "invoke_url": req.invoke_url,
        "price": req.price,
        "price_currency": req.price_currency,
        "provider": req.provider.model_dump(),
        "skill_md_url": req.skill_md_url,
        "payment_info": req.payment_info,
        "api_key_hash": api_key,
        "status": status,
        "tier": "free",
        "trust_score": None,
        "verification": {
            "url_reachable": url_check.get("url_reachable", False),
            "skill_format_valid": len(errors) == 0,
            "verified_at": datetime.now(timezone.utc).isoformat(),
            "url_check_details": url_check,
        },
        "stats": {
            "discovery_count": 0,
            "invocation_count": 0,
        },
        "registered_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }

    await db.registered_skills.insert_one(skill_doc)

    return {
        "success": True,
        "skill_id": skill_id,
        "slug": slug,
        "status": status,
        "api_key": api_key,
        "skill_url": f"{base_url}/api/skills/hosted/{skill_id}/raw",
        "skill_json": f"{base_url}/api/skills/hosted/{skill_id}",
        "registry_url": f"{base_url}/api/skills",
        "message": f"Skill registered as '{status}'. {'Agents can now discover it.' if status == 'active' else 'URL verification pending — skill will be active once invoke_url is reachable.'}",
        "management": {
            "update": f"PUT {base_url}/api/skills/hosted/{skill_id}",
            "delete": f"DELETE {base_url}/api/skills/hosted/{skill_id}",
            "note": "Include your api_key in the request body for updates/deletes.",
        },
    }


@router.get("/skills/hosted")
async def list_hosted_skills(
    request: Request,
    status: Optional[str] = "active",
    tag: Optional[str] = None,
    max_price: Optional[float] = None,
    limit: int = 50,
    offset: int = 0,
):
    """
    List all hosted (third-party) skills on the registry.
    Default: only active skills. Use status=all to see pending too.
    """
    base_url = _base_url(request)

    query: Dict[str, Any] = {}
    if status and status != "all":
        query["status"] = status
    if tag:
        query["tags"] = {"$in": [tag.lower()]}
    if max_price is not None:
        query["price"] = {"$lte": max_price}

    total = await db.registered_skills.count_documents(query)
    skills = await db.registered_skills.find(
        query, {"_id": 0, "api_key_hash": 0}
    ).sort("registered_at", -1).skip(offset).limit(limit).to_list(limit)

    return {
        "total": total,
        "offset": offset,
        "limit": limit,
        "skills": [_format_hosted_skill(s, base_url) for s in skills],
    }


@router.get("/skills/hosted/{skill_id}")
async def get_hosted_skill(skill_id: str, request: Request):
    """Get a specific hosted skill's metadata (JSON)."""
    base_url = _base_url(request)
    skill = await db.registered_skills.find_one(
        {"skill_id": skill_id}, {"_id": 0, "api_key_hash": 0}
    )
    if not skill:
        raise HTTPException(status_code=404, detail="Hosted skill not found")

    # Increment discovery count
    await db.registered_skills.update_one(
        {"skill_id": skill_id},
        {"$inc": {"stats.discovery_count": 1}}
    )

    return _format_hosted_skill(skill, base_url)


@router.get("/skills/hosted/{skill_id}/raw")
async def get_hosted_skill_raw(skill_id: str, request: Request):
    """Get the generated SKILL.md for a hosted skill (markdown)."""
    from fastapi.responses import PlainTextResponse
    base_url = _base_url(request)
    skill = await db.registered_skills.find_one(
        {"skill_id": skill_id}, {"_id": 0, "api_key_hash": 0}
    )
    if not skill:
        raise HTTPException(status_code=404, detail="Hosted skill not found")

    md = _generate_hosted_skill_md(skill, base_url)
    return PlainTextResponse(content=md, media_type="text/markdown")


@router.put("/skills/hosted/{skill_id}")
async def update_hosted_skill(skill_id: str, req: UpdateSkillRequest, request: Request):
    """Update a hosted skill. Requires the api_key from registration."""
    base_url = _base_url(request)
    skill = await db.registered_skills.find_one({"skill_id": skill_id}, {"_id": 0})
    if not skill:
        raise HTTPException(status_code=404, detail="Hosted skill not found")

    if skill.get("api_key_hash") != req.api_key:
        raise HTTPException(status_code=403, detail="Invalid api_key")

    update_fields: Dict[str, Any] = {"updated_at": datetime.now(timezone.utc).isoformat()}
    if req.name is not None:
        update_fields["name"] = req.name
    if req.description is not None:
        update_fields["description"] = req.description
    if req.tags is not None:
        update_fields["tags"] = [t.lower().strip() for t in req.tags]
    if req.input_types is not None:
        update_fields["input_types"] = req.input_types
    if req.input_schema is not None:
        update_fields["input_schema"] = req.input_schema
    if req.invoke_url is not None:
        update_fields["invoke_url"] = req.invoke_url
        url_check = await _verify_skill_url(req.invoke_url)
        update_fields["verification.url_reachable"] = url_check.get("url_reachable", False)
        update_fields["verification.verified_at"] = datetime.now(timezone.utc).isoformat()
    if req.price is not None:
        update_fields["price"] = req.price
    if req.payment_info is not None:
        update_fields["payment_info"] = req.payment_info

    await db.registered_skills.update_one(
        {"skill_id": skill_id}, {"$set": update_fields}
    )

    return {
        "success": True,
        "skill_id": skill_id,
        "updated_fields": list(update_fields.keys()),
        "skill_url": f"{base_url}/api/skills/hosted/{skill_id}/raw",
    }


@router.delete("/skills/hosted/{skill_id}")
async def delete_hosted_skill(skill_id: str, request: Request):
    """Remove a hosted skill from the registry."""
    body = await request.json()
    api_key = body.get("api_key", "")

    skill = await db.registered_skills.find_one({"skill_id": skill_id}, {"_id": 0})
    if not skill:
        raise HTTPException(status_code=404, detail="Hosted skill not found")

    if skill.get("api_key_hash") != api_key:
        raise HTTPException(status_code=403, detail="Invalid api_key")

    await db.registered_skills.delete_one({"skill_id": skill_id})

    return {"success": True, "skill_id": skill_id, "message": "Skill removed from registry"}


@router.post("/skills/hosted/{skill_id}/verify")
async def verify_hosted_skill(skill_id: str, req: VerifySkillRequest):
    """Admin: approve or reject a pending hosted skill."""
    skill = await db.registered_skills.find_one({"skill_id": skill_id}, {"_id": 0})
    if not skill:
        raise HTTPException(status_code=404, detail="Hosted skill not found")

    if req.action == "approve":
        new_status = "active"
    elif req.action == "reject":
        new_status = "rejected"
    else:
        raise HTTPException(status_code=400, detail="action must be 'approve' or 'reject'")

    await db.registered_skills.update_one(
        {"skill_id": skill_id},
        {"$set": {
            "status": new_status,
            "verification.admin_action": req.action,
            "verification.admin_reason": req.reason,
            "verification.admin_verified_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }}
    )

    return {
        "success": True,
        "skill_id": skill_id,
        "status": new_status,
        "action": req.action,
        "reason": req.reason,
    }


# ==================== Registry Stats ====================

@router.get("/skills/stats")
async def skills_registry_stats(request: Request):
    """
    Registry statistics — how many skills, providers, discoveries.
    The health indicator of the registry network.
    """
    base_url = _base_url(request)

    from routes.discover import SERVICES

    hosted_total = await db.registered_skills.count_documents({})
    hosted_active = await db.registered_skills.count_documents({"status": "active"})
    hosted_pending = await db.registered_skills.count_documents({"status": "pending"})

    # Aggregate discovery stats
    pipeline = [
        {"$match": {"status": "active"}},
        {"$group": {
            "_id": None,
            "total_discoveries": {"$sum": "$stats.discovery_count"},
            "total_invocations": {"$sum": "$stats.invocation_count"},
            "avg_price": {"$avg": "$price"},
        }}
    ]
    agg = await db.registered_skills.aggregate(pipeline).to_list(1)
    hosted_stats = agg[0] if agg else {"total_discoveries": 0, "total_invocations": 0, "avg_price": 0}

    return {
        "registry": "NEXUS AaaS Skills Registry",
        "nexus_skills": len(SERVICES),
        "hosted_skills": {
            "total": hosted_total,
            "active": hosted_active,
            "pending": hosted_pending,
        },
        "total_skills": len(SERVICES) + hosted_active,
        "hosted_discoveries": hosted_stats.get("total_discoveries", 0),
        "hosted_invocations": hosted_stats.get("total_invocations", 0),
        "avg_hosted_price": round(hosted_stats.get("avg_price", 0) or 0, 2),
        "register_url": f"{base_url}/api/skills/register",
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }
