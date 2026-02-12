"""
Recommendation Engine API Routes

Provides endpoints for AI-powered service recommendations:
- Intent-based recommendations
- Similar service discovery
- Collaborative filtering
- Trending services
- Personalized recommendations
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List
import logging

from services.recommendation_engine import get_recommendation_engine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])


# ============================================================
# Models
# ============================================================

class IntentRecommendationRequest(BaseModel):
    """Request for intent-based recommendations"""
    query: str = Field(..., description="Natural language description of what you need")
    agent_id: Optional[str] = Field(None, description="Agent ID for personalization")
    limit: int = Field(default=10, ge=1, le=50)
    provider: Optional[str] = Field(None, description="AI provider: openai, anthropic, gemini")


class SimilarServicesRequest(BaseModel):
    """Request for similar services"""
    service_id: str = Field(..., description="Service ID to find similar services for")
    limit: int = Field(default=5, ge=1, le=20)


class PersonalizedRequest(BaseModel):
    """Request for personalized recommendations"""
    agent_id: str = Field(..., description="Agent ID")
    limit: int = Field(default=10, ge=1, le=50)


# ============================================================
# Endpoints
# ============================================================

@router.post("/intent")
async def get_intent_recommendations(request: IntentRecommendationRequest):
    """
    Get AI-powered recommendations based on natural language intent.
    
    Uses GPT-5.2, Claude Sonnet 4.5, or Gemini 3 Flash to understand
    the query and match to relevant services.
    """
    engine = get_recommendation_engine()
    
    result = await engine.recommend_by_intent(
        query=request.query,
        agent_id=request.agent_id,
        limit=request.limit,
        provider=request.provider
    )
    
    return result


@router.get("/intent")
async def get_intent_recommendations_get(
    query: str = Query(..., description="What are you looking for?"),
    agent_id: Optional[str] = None,
    limit: int = Query(default=10, ge=1, le=50),
    provider: Optional[str] = None
):
    """
    GET version of intent recommendations.
    """
    engine = get_recommendation_engine()
    
    result = await engine.recommend_by_intent(
        query=query,
        agent_id=agent_id,
        limit=limit,
        provider=provider
    )
    
    return result


@router.post("/similar")
async def get_similar_services(request: SimilarServicesRequest):
    """
    Find services similar to a given service.
    
    Uses category matching and description similarity.
    """
    engine = get_recommendation_engine()
    
    result = await engine.recommend_similar(
        service_id=request.service_id,
        limit=request.limit
    )
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result


@router.get("/similar/{service_id}")
async def get_similar_services_by_id(
    service_id: str,
    limit: int = Query(default=5, ge=1, le=20)
):
    """
    GET version of similar services.
    """
    engine = get_recommendation_engine()
    
    result = await engine.recommend_similar(
        service_id=service_id,
        limit=limit
    )
    
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    
    return result


@router.get("/trending")
async def get_trending_recommendations(
    period: str = Query(default="24h", regex="^(24h|7d)$"),
    limit: int = Query(default=10, ge=1, le=50)
):
    """
    Get trending services based on recent activity.
    
    Args:
        period: Time period (24h or 7d)
        limit: Maximum results
    """
    engine = get_recommendation_engine()
    
    result = await engine.recommend_trending(
        period=period,
        limit=limit
    )
    
    return result


@router.get("/collaborative/{agent_id}")
async def get_collaborative_recommendations(
    agent_id: str,
    limit: int = Query(default=10, ge=1, le=50)
):
    """
    Get recommendations based on what similar agents use.
    
    Finds agents with similar usage patterns and recommends
    services they use that this agent hasn't tried.
    """
    engine = get_recommendation_engine()
    
    result = await engine.recommend_collaborative(
        agent_id=agent_id,
        limit=limit
    )
    
    return result


@router.post("/personalized")
async def get_personalized_recommendations(request: PersonalizedRequest):
    """
    Get personalized recommendations based on agent's history.
    
    Considers:
    - Agent's preferred categories
    - Price range preferences
    - Usage patterns
    """
    engine = get_recommendation_engine()
    
    result = await engine.recommend_personalized(
        agent_id=request.agent_id,
        limit=request.limit
    )
    
    return result


@router.get("/personalized/{agent_id}")
async def get_personalized_recommendations_by_id(
    agent_id: str,
    limit: int = Query(default=10, ge=1, le=50)
):
    """
    GET version of personalized recommendations.
    """
    engine = get_recommendation_engine()
    
    result = await engine.recommend_personalized(
        agent_id=agent_id,
        limit=limit
    )
    
    return result


@router.get("/all")
async def get_all_recommendations(
    agent_id: Optional[str] = None,
    query: Optional[str] = None,
    limit: int = Query(default=5, ge=1, le=20)
):
    """
    Get recommendations from all strategies.
    
    Returns a combined view of:
    - Intent-based (if query provided)
    - Personalized (if agent_id provided)
    - Collaborative (if agent_id provided)
    - Trending (always included)
    """
    engine = get_recommendation_engine()
    
    result = await engine.get_all_recommendations(
        agent_id=agent_id,
        query=query,
        limit=limit
    )
    
    return result


@router.get("/strategies")
async def list_recommendation_strategies():
    """
    List available recommendation strategies.
    """
    return {
        "strategies": [
            {
                "name": "intent",
                "description": "AI-powered recommendations based on natural language query",
                "endpoint": "POST /api/recommendations/intent",
                "requires": ["query"],
                "ai_powered": True
            },
            {
                "name": "similar",
                "description": "Find services similar to a given service",
                "endpoint": "GET /api/recommendations/similar/{service_id}",
                "requires": ["service_id"],
                "ai_powered": False
            },
            {
                "name": "collaborative",
                "description": "Recommendations based on what similar agents use",
                "endpoint": "GET /api/recommendations/collaborative/{agent_id}",
                "requires": ["agent_id"],
                "ai_powered": False
            },
            {
                "name": "trending",
                "description": "Popular services based on recent activity",
                "endpoint": "GET /api/recommendations/trending",
                "requires": [],
                "ai_powered": False
            },
            {
                "name": "personalized",
                "description": "Personalized recommendations based on usage history",
                "endpoint": "GET /api/recommendations/personalized/{agent_id}",
                "requires": ["agent_id"],
                "ai_powered": False
            },
            {
                "name": "all",
                "description": "Combined recommendations from all strategies",
                "endpoint": "GET /api/recommendations/all",
                "requires": [],
                "ai_powered": True
            }
        ],
        "ai_providers": ["openai", "anthropic", "gemini"],
        "default_limit": 10
    }
