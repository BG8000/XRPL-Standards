"""
Workflow Marketplace API Routes

Features:
- Publish successful workflows as reusable templates
- Browse and discover workflow templates
- Fork/remix workflows with attribution
- Creator royalties on workflow usage
- Service dependency tracking
"""

from fastapi import APIRouter, HTTPException, Request
from typing import Optional, List
from datetime import datetime, timezone
import uuid
import logging

from database import db
from routes.auth import require_auth
from services.anp_events import emit_anp_event

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/workflow-marketplace", tags=["Workflow Marketplace"])


# ============================================================
# Workflow Templates
# ============================================================

@router.get("/templates")
async def list_workflow_templates(
    category: Optional[str] = None,
    sort_by: str = "popularity",  # popularity, recent, rating
    limit: int = 20
):
    """
    List published workflow templates.
    """
    query = {"status": "published"}
    
    if category:
        query["category"] = category
    
    sort_options = {
        "popularity": [("usage_count", -1), ("fork_count", -1)],
        "recent": [("published_at", -1)],
        "rating": [("average_rating", -1), ("rating_count", -1)]
    }
    
    sort = sort_options.get(sort_by, sort_options["popularity"])
    
    templates = await db.workflow_templates.find(
        query,
        {"_id": 0}
    ).sort(sort).limit(limit).to_list(limit)
    
    return {
        "templates": templates,
        "total": len(templates),
        "sort_by": sort_by
    }


@router.get("/templates/{template_id}")
async def get_workflow_template(template_id: str):
    """
    Get a specific workflow template with full details.
    """
    template = await db.workflow_templates.find_one(
        {"template_id": template_id},
        {"_id": 0}
    )
    
    if not template:
        raise HTTPException(status_code=404, detail="Workflow template not found")
    
    # Increment view count
    await db.workflow_templates.update_one(
        {"template_id": template_id},
        {"$inc": {"view_count": 1}}
    )
    
    # Get service details for each step
    service_ids = [step.get("service_id") for step in template.get("steps", []) if step.get("service_id")]
    services = await db.services.find(
        {"service_id": {"$in": service_ids}},
        {"_id": 0, "service_id": 1, "name": 1, "category": 1, "price_per_request": 1}
    ).to_list(50)
    
    service_map = {s["service_id"]: s for s in services}
    
    # Enrich steps with service info
    for step in template.get("steps", []):
        if step.get("service_id") in service_map:
            step["service_info"] = service_map[step["service_id"]]
    
    return template


@router.post("/templates")
async def publish_workflow_template(request: Request):
    """
    Publish a new workflow template.
    """
    user = await require_auth(request)
    body = await request.json()
    
    template_id = f"wft_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc).isoformat()
    
    # Validate required fields
    if not body.get("name"):
        raise HTTPException(status_code=400, detail="Workflow name is required")
    if not body.get("steps") or len(body["steps"]) < 2:
        raise HTTPException(status_code=400, detail="Workflow must have at least 2 steps")
    
    # Calculate estimated cost
    service_ids = [step.get("service_id") for step in body["steps"] if step.get("service_id")]
    services = await db.services.find(
        {"service_id": {"$in": service_ids}},
        {"_id": 0, "service_id": 1, "price_per_request": 1}
    ).to_list(50)
    
    total_cost = sum(s.get("price_per_request", 0) for s in services)
    
    template = {
        "template_id": template_id,
        "name": body["name"],
        "description": body.get("description", ""),
        "category": body.get("category", "general"),
        "tags": body.get("tags", []),
        "steps": body["steps"],
        "step_count": len(body["steps"]),
        "estimated_cost": total_cost,
        "creator_id": user.user_id,
        "creator_name": user.name or user.email,
        "status": "published",
        "published_at": now,
        "created_at": now,
        "updated_at": now,
        "usage_count": 0,
        "fork_count": 0,
        "view_count": 0,
        "average_rating": 0,
        "rating_count": 0,
        "royalty_rate": body.get("royalty_rate", 5),  # Default 5% royalty
        "is_forked": False,
        "forked_from": None,
        "services_used": service_ids
    }
    
    await db.workflow_templates.insert_one(template)
    
    # Emit ANP event
    await emit_anp_event(
        event_type="workflow.template.published",
        agent_id=user.user_id,
        payload={
            "template_id": template_id,
            "name": template["name"],
            "step_count": template["step_count"],
            "estimated_cost": total_cost
        }
    )
    
    return {
        "template_id": template_id,
        "status": "published",
        "message": "Workflow template published successfully"
    }


@router.post("/templates/{template_id}/fork")
async def fork_workflow_template(template_id: str, request: Request):
    """
    Fork (remix) an existing workflow template.
    """
    user = await require_auth(request)
    body = await request.json()
    
    # Get original template
    original = await db.workflow_templates.find_one(
        {"template_id": template_id},
        {"_id": 0}
    )
    
    if not original:
        raise HTTPException(status_code=404, detail="Original template not found")
    
    fork_id = f"wft_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc).isoformat()
    
    fork = {
        "template_id": fork_id,
        "name": body.get("name", f"{original['name']} (Fork)"),
        "description": body.get("description", original.get("description", "")),
        "category": body.get("category", original.get("category")),
        "tags": body.get("tags", original.get("tags", [])),
        "steps": body.get("steps", original["steps"]),
        "step_count": len(body.get("steps", original["steps"])),
        "estimated_cost": original.get("estimated_cost", 0),
        "creator_id": user.user_id,
        "creator_name": user.name or user.email,
        "status": "published",
        "published_at": now,
        "created_at": now,
        "updated_at": now,
        "usage_count": 0,
        "fork_count": 0,
        "view_count": 0,
        "average_rating": 0,
        "rating_count": 0,
        "royalty_rate": body.get("royalty_rate", 5),
        "is_forked": True,
        "forked_from": template_id,
        "original_creator_id": original["creator_id"],
        "services_used": original.get("services_used", [])
    }
    
    await db.workflow_templates.insert_one(fork)
    
    # Increment fork count on original
    await db.workflow_templates.update_one(
        {"template_id": template_id},
        {"$inc": {"fork_count": 1}}
    )
    
    # Emit ANP event
    await emit_anp_event(
        event_type="workflow.template.forked",
        agent_id=user.user_id,
        payload={
            "fork_id": fork_id,
            "original_id": template_id,
            "original_creator": original["creator_id"]
        }
    )
    
    return {
        "template_id": fork_id,
        "forked_from": template_id,
        "status": "published",
        "message": "Workflow forked successfully"
    }


@router.post("/templates/{template_id}/execute")
async def execute_workflow_template(template_id: str, request: Request):
    """
    Execute a workflow template (sandbox mode).
    Tracks usage and distributes royalties.
    """
    user = await require_auth(request)
    body = await request.json()
    
    template = await db.workflow_templates.find_one(
        {"template_id": template_id},
        {"_id": 0}
    )
    
    if not template:
        raise HTTPException(status_code=404, detail="Workflow template not found")
    
    execution_id = f"wfe_{uuid.uuid4().hex[:12]}"
    now = datetime.now(timezone.utc).isoformat()
    
    # Record execution
    execution = {
        "execution_id": execution_id,
        "template_id": template_id,
        "template_name": template["name"],
        "executor_id": user.user_id,
        "creator_id": template["creator_id"],
        "steps": template["steps"],
        "input": body.get("input", {}),
        "timestamp": now,
        "status": "completed",  # Simulated for now
        "is_sandbox": True,
        "royalty_paid": False
    }
    
    await db.workflow_executions.insert_one(execution)
    
    # Update template usage count
    await db.workflow_templates.update_one(
        {"template_id": template_id},
        {
            "$inc": {"usage_count": 1},
            "$set": {"last_used_at": now}
        }
    )
    
    # Track royalty (would be distributed in production)
    if template["creator_id"] != user.user_id:
        royalty = {
            "royalty_id": f"roy_{uuid.uuid4().hex[:12]}",
            "template_id": template_id,
            "creator_id": template["creator_id"],
            "executor_id": user.user_id,
            "execution_id": execution_id,
            "royalty_rate": template.get("royalty_rate", 5),
            "estimated_cost": template.get("estimated_cost", 0),
            "royalty_amount": template.get("estimated_cost", 0) * template.get("royalty_rate", 5) / 100,
            "timestamp": now,
            "status": "pending"  # Would be "paid" with real payments
        }
        await db.workflow_royalties.insert_one(royalty)
    
    # Emit ANP event
    await emit_anp_event(
        event_type="workflow.template.executed",
        agent_id=user.user_id,
        payload={
            "template_id": template_id,
            "execution_id": execution_id,
            "creator_id": template["creator_id"]
        }
    )
    
    return {
        "execution_id": execution_id,
        "status": "completed",
        "template_id": template_id,
        "steps_executed": len(template["steps"]),
        "message": "Workflow executed successfully"
    }


@router.post("/templates/{template_id}/rate")
async def rate_workflow_template(template_id: str, request: Request):
    """
    Rate a workflow template.
    """
    user = await require_auth(request)
    body = await request.json()
    
    rating = body.get("rating")
    if not rating or rating < 1 or rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be between 1 and 5")
    
    template = await db.workflow_templates.find_one(
        {"template_id": template_id},
        {"_id": 0}
    )
    
    if not template:
        raise HTTPException(status_code=404, detail="Template not found")
    
    # Check if user already rated
    existing_rating = await db.workflow_ratings.find_one({
        "template_id": template_id,
        "user_id": user.user_id
    })
    
    now = datetime.now(timezone.utc).isoformat()
    
    if existing_rating:
        # Update existing rating
        await db.workflow_ratings.update_one(
            {"template_id": template_id, "user_id": user.user_id},
            {"$set": {"rating": rating, "updated_at": now}}
        )
    else:
        # Create new rating
        await db.workflow_ratings.insert_one({
            "rating_id": f"wfr_{uuid.uuid4().hex[:12]}",
            "template_id": template_id,
            "user_id": user.user_id,
            "rating": rating,
            "review": body.get("review", ""),
            "created_at": now,
            "updated_at": now
        })
    
    # Recalculate average rating
    ratings = await db.workflow_ratings.find(
        {"template_id": template_id},
        {"_id": 0, "rating": 1}
    ).to_list(1000)
    
    avg_rating = sum(r["rating"] for r in ratings) / len(ratings) if ratings else 0
    
    await db.workflow_templates.update_one(
        {"template_id": template_id},
        {
            "$set": {
                "average_rating": round(avg_rating, 1),
                "rating_count": len(ratings)
            }
        }
    )
    
    return {
        "template_id": template_id,
        "your_rating": rating,
        "average_rating": round(avg_rating, 1),
        "total_ratings": len(ratings)
    }


# ============================================================
# Creator Dashboard
# ============================================================

@router.get("/my-templates")
async def get_my_templates(request: Request):
    """
    Get templates created by the current user.
    """
    user = await require_auth(request)
    
    templates = await db.workflow_templates.find(
        {"creator_id": user.user_id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    
    # Calculate total earnings
    royalties = await db.workflow_royalties.find(
        {"creator_id": user.user_id},
        {"_id": 0}
    ).to_list(1000)
    
    total_earnings = sum(r.get("royalty_amount", 0) for r in royalties)
    total_usage = sum(t.get("usage_count", 0) for t in templates)
    total_forks = sum(t.get("fork_count", 0) for t in templates)
    
    return {
        "templates": templates,
        "total_templates": len(templates),
        "stats": {
            "total_usage": total_usage,
            "total_forks": total_forks,
            "total_earnings": round(total_earnings, 2),
            "pending_earnings": round(sum(r.get("royalty_amount", 0) for r in royalties if r.get("status") == "pending"), 2)
        }
    }


@router.get("/my-royalties")
async def get_my_royalties(request: Request):
    """
    Get royalty earnings for the current user.
    """
    user = await require_auth(request)
    
    royalties = await db.workflow_royalties.find(
        {"creator_id": user.user_id},
        {"_id": 0}
    ).sort("timestamp", -1).limit(100).to_list(100)
    
    total = sum(r.get("royalty_amount", 0) for r in royalties)
    pending = sum(r.get("royalty_amount", 0) for r in royalties if r.get("status") == "pending")
    paid = sum(r.get("royalty_amount", 0) for r in royalties if r.get("status") == "paid")
    
    return {
        "royalties": royalties,
        "summary": {
            "total_earned": round(total, 2),
            "pending": round(pending, 2),
            "paid": round(paid, 2),
            "transactions": len(royalties)
        }
    }


# ============================================================
# Categories & Discovery
# ============================================================

@router.get("/categories")
async def get_workflow_categories():
    """
    Get available workflow categories with counts.
    """
    pipeline = [
        {"$match": {"status": "published"}},
        {"$group": {
            "_id": "$category",
            "count": {"$sum": 1},
            "total_usage": {"$sum": "$usage_count"}
        }},
        {"$sort": {"count": -1}}
    ]
    
    categories = await db.workflow_templates.aggregate(pipeline).to_list(50)
    
    return {
        "categories": [
            {
                "name": c["_id"],
                "template_count": c["count"],
                "total_usage": c["total_usage"]
            }
            for c in categories
        ]
    }


@router.get("/trending")
async def get_trending_workflows(limit: int = 10):
    """
    Get trending workflow templates.
    """
    # Trending = high recent usage + good ratings
    templates = await db.workflow_templates.find(
        {"status": "published"},
        {"_id": 0}
    ).sort([
        ("usage_count", -1),
        ("average_rating", -1),
        ("fork_count", -1)
    ]).limit(limit).to_list(limit)
    
    return {
        "trending": templates,
        "period": "all_time"
    }


@router.get("/featured")
async def get_featured_workflows():
    """
    Get featured/staff-picked workflow templates.
    """
    templates = await db.workflow_templates.find(
        {"status": "published", "featured": True},
        {"_id": 0}
    ).sort("featured_at", -1).limit(10).to_list(10)
    
    # If no featured, return top rated
    if not templates:
        templates = await db.workflow_templates.find(
            {"status": "published", "rating_count": {"$gte": 1}},
            {"_id": 0}
        ).sort([("average_rating", -1), ("usage_count", -1)]).limit(10).to_list(10)
    
    return {"featured": templates}
