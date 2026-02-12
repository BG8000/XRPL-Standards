"""
AI Service Routes - Multi-Provider LLM Integration

Endpoints for AI-powered features:
- Service description enhancement
- Schema generation from natural language
- Documentation generation
- Intent classification
"""

from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
import logging

from services.ai_service import get_ai_service, AIProvider
from database import db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ai", tags=["AI Services"])


# ============================================================
# Models
# ============================================================

class EnhanceDescriptionRequest(BaseModel):
    """Request to enhance a service description"""
    name: str = Field(..., description="Service name")
    description: str = Field(..., description="Original description")
    category: str = Field(default="general", description="Service category")
    provider: Optional[str] = Field(None, description="Preferred AI provider: openai, anthropic, gemini")


class GenerateSchemaRequest(BaseModel):
    """Request to generate a JSON schema"""
    description: str = Field(..., description="Plain language description of inputs")
    example_input: Optional[str] = Field(None, description="Example input data")
    provider: Optional[str] = Field(None, description="Preferred AI provider")


class GenerateDocsRequest(BaseModel):
    """Request to generate documentation"""
    service_id: str = Field(..., description="Service ID to generate docs for")
    provider: Optional[str] = Field(None, description="Preferred AI provider")


class ClassifyIntentRequest(BaseModel):
    """Request to classify agent intent"""
    query: str = Field(..., description="Agent's natural language query")
    limit: int = Field(default=20, le=50, description="Max services to consider")
    provider: Optional[str] = Field(None, description="Preferred AI provider")


# ============================================================
# Helper Functions
# ============================================================

def _parse_provider(provider_str: Optional[str]) -> Optional[AIProvider]:
    """Parse provider string to enum"""
    if not provider_str:
        return None
    try:
        return AIProvider(provider_str.lower())
    except ValueError:
        return None


# ============================================================
# Endpoints
# ============================================================

@router.get("/providers")
async def get_available_providers():
    """
    Get list of available AI providers.
    """
    ai_service = get_ai_service()
    return {
        "providers": ai_service.get_available_providers(),
        "default": "openai",
        "fallback_order": ["openai", "anthropic", "gemini"]
    }


@router.get("/status")
async def get_ai_status():
    """
    Get AI service status and usage statistics.
    """
    ai_service = get_ai_service()
    stats = await ai_service.get_usage_stats()
    
    return {
        "available": ai_service.is_available,
        "stats": stats
    }


@router.post("/enhance-description")
async def enhance_service_description(request: EnhanceDescriptionRequest):
    """
    Enhance a service description using AI.
    
    Uses GPT-5.2, Claude Sonnet 4.5, or Gemini 3 Flash to improve
    the description for better AI agent discovery.
    """
    ai_service = get_ai_service()
    
    if not ai_service.is_available:
        # Return mock response when AI is not available
        return {
            "success": True,
            "mocked": True,
            "original": {"name": request.name, "description": request.description},
            "enhanced": {
                "enhanced_description": f"{request.description} This service provides reliable functionality for AI agents.",
                "use_cases": [
                    "When you need to perform this specific task",
                    "For automated workflows requiring this capability",
                    "Integration with other AI agent systems"
                ],
                "keywords": [request.category, "api", "service", "automation"],
                "summary": request.description[:100]
            },
            "provider": "mocked",
            "model": "none"
        }
    
    provider = _parse_provider(request.provider)
    
    result = await ai_service.enhance_service_description(
        name=request.name,
        description=request.description,
        category=request.category,
        provider=provider
    )
    
    return result


@router.post("/generate-schema")
async def generate_input_schema(request: GenerateSchemaRequest):
    """
    Generate a JSON Schema from a plain language description.
    
    Converts natural language input descriptions into valid JSON Schema
    that can be used for service registration.
    """
    ai_service = get_ai_service()
    
    if not ai_service.is_available:
        return {
            "success": True,
            "mocked": True,
            "schema": {
                "type": "object",
                "properties": {
                    "input": {
                        "type": "string",
                        "description": request.description
                    }
                },
                "required": ["input"]
            },
            "provider": "mocked"
        }
    
    provider = _parse_provider(request.provider)
    
    result = await ai_service.generate_input_schema(
        description=request.description,
        example_input=request.example_input,
        provider=provider
    )
    
    return result


@router.post("/generate-docs")
async def generate_documentation(request: GenerateDocsRequest):
    """
    Generate comprehensive documentation for a service.
    
    Creates Markdown documentation including usage examples,
    parameter descriptions, and error handling guidance.
    """
    ai_service = get_ai_service()
    
    # Fetch service
    service = await db.services.find_one(
        {"service_id": request.service_id},
        {"_id": 0}
    )
    
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    
    if not ai_service.is_available:
        return {
            "success": True,
            "mocked": True,
            "documentation": f"""# {service.get('name', 'Service')}

## Overview
{service.get('description', 'No description available.')}

## Category
{service.get('category', 'general')}

## Input Parameters
See inputSchema for details.

## Pricing
{service.get('price_per_request', 0)} credits per request
""",
            "provider": "mocked",
            "service_id": request.service_id
        }
    
    provider = _parse_provider(request.provider)
    
    result = await ai_service.generate_tool_documentation(
        service=service,
        provider=provider
    )
    
    return result


@router.post("/classify-intent")
async def classify_agent_intent(request: ClassifyIntentRequest):
    """
    Classify an agent's intent and recommend services.
    
    Analyzes a natural language query and matches it to
    the most suitable available services.
    """
    ai_service = get_ai_service()
    
    # Fetch available services
    services = await db.services.find(
        {"status": {"$in": ["production", "active"]}},
        {"_id": 0, "service_id": 1, "name": 1, "description": 1, "category": 1}
    ).limit(request.limit).to_list(request.limit)
    
    if not ai_service.is_available:
        # Simple keyword matching fallback
        query_lower = request.query.lower()
        matches = []
        for svc in services:
            name = svc.get("name", "").lower()
            desc = svc.get("description", "").lower()
            if any(word in name or word in desc for word in query_lower.split()):
                matches.append({
                    "service_id": svc["service_id"],
                    "relevance_score": 0.5,
                    "reason": "Keyword match"
                })
        
        return {
            "success": True,
            "mocked": True,
            "query": request.query,
            "classification": {
                "intent": f"Find service for: {request.query}",
                "confidence": 0.5,
                "recommended_services": matches[:5],
                "alternative_approach": "Try searching with different keywords"
            },
            "provider": "mocked"
        }
    
    provider = _parse_provider(request.provider)
    
    result = await ai_service.classify_agent_intent(
        query=request.query,
        available_services=services,
        provider=provider
    )
    
    return result


@router.post("/batch-enhance")
async def batch_enhance_descriptions(
    service_ids: List[str],
    provider: Optional[str] = None
):
    """
    Batch enhance multiple service descriptions.
    
    Useful for improving discovery of multiple services at once.
    """
    ai_service = get_ai_service()
    provider_enum = _parse_provider(provider)
    
    results = []
    for service_id in service_ids[:10]:  # Limit to 10
        service = await db.services.find_one(
            {"service_id": service_id},
            {"_id": 0}
        )
        
        if not service:
            results.append({
                "service_id": service_id,
                "success": False,
                "error": "Service not found"
            })
            continue
        
        if ai_service.is_available:
            result = await ai_service.enhance_service_description(
                name=service.get("name", ""),
                description=service.get("description", ""),
                category=service.get("category", "general"),
                provider=provider_enum
            )
            
            if result.get("success") and result.get("enhanced"):
                # Update service with enhanced description
                await db.services.update_one(
                    {"service_id": service_id},
                    {
                        "$set": {
                            "enhanced_description": result["enhanced"],
                            "ai_enhanced": True,
                            "ai_provider": result.get("provider"),
                            "ai_enhanced_at": result.get("timestamp")
                        }
                    }
                )
            
            result["service_id"] = service_id
            results.append(result)
        else:
            results.append({
                "service_id": service_id,
                "success": True,
                "mocked": True
            })
    
    return {
        "processed": len(results),
        "results": results
    }


@router.get("/models")
async def list_available_models():
    """
    List all available AI models and their capabilities.
    """
    return {
        "models": [
            {
                "provider": "openai",
                "model": "gpt-5.2",
                "capabilities": ["text_generation", "schema_generation", "documentation"],
                "speed": "fast",
                "quality": "excellent"
            },
            {
                "provider": "anthropic",
                "model": "claude-sonnet-4-5-20250929",
                "capabilities": ["text_generation", "schema_generation", "documentation", "reasoning"],
                "speed": "medium",
                "quality": "excellent"
            },
            {
                "provider": "gemini",
                "model": "gemini-3-flash-preview",
                "capabilities": ["text_generation", "schema_generation", "documentation"],
                "speed": "very_fast",
                "quality": "good"
            }
        ],
        "default": "openai/gpt-5.2",
        "fallback_enabled": True
    }
