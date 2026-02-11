"""
AI Assistant routes
"""
from fastapi import APIRouter, HTTPException, Request
import uuid
import json
import logging
import os

from models import AIParseRequest, AIParseResponse, AIEnhanceRequest

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/ai", tags=["AI Assistant"])

# LLM key
EMERGENT_LLM_KEY = os.environ.get('EMERGENT_LLM_KEY', '')


@router.post("/parse-description", response_model=AIParseResponse)
async def parse_api_description(request: AIParseRequest):
    """Use GPT-5.2 to parse and enhance an API description"""
    if not EMERGENT_LLM_KEY:
        raise HTTPException(status_code=500, detail="AI service not configured")
    
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"parse_{uuid.uuid4().hex[:8]}",
            system_message="""You are an expert API documentation assistant. Your job is to analyze API descriptions and generate structured metadata for a marketplace where AI agents discover and use APIs.

Always respond with valid JSON in this exact format:
{
    "enhanced_description": "A clear, professional description optimized for AI agent discovery (2-3 sentences)",
    "suggested_tags": ["tag1", "tag2", "tag3", "tag4", "tag5"],
    "suggested_category": "one of: general, ai, data, utility, finance, communication, search",
    "input_schema": {"param1": "type description", "param2": "type description"},
    "output_schema": {"field1": "type description", "field2": "type description"},
    "suggested_price": 0.5
}

Guidelines:
- Enhanced description should be concise, technical, and highlight key capabilities
- Tags should be lowercase, relevant keywords for discoverability
- Input/output schemas should reflect common patterns for the API type
- Price suggestion based on complexity: simple utility (0.1-0.5), data APIs (0.5-2), AI/ML (1-5) credits"""
        ).with_model("openai", "gpt-5.2")
        
        prompt = f"""Analyze this API service and generate structured metadata:

Service Name: {request.name or 'Not provided'}
Description: {request.description}

Return only valid JSON, no markdown or explanation."""
        
        user_message = UserMessage(text=prompt)
        response = await chat.send_message(user_message)
        
        try:
            clean_response = response.strip()
            if clean_response.startswith("```"):
                clean_response = clean_response.split("```")[1]
                if clean_response.startswith("json"):
                    clean_response = clean_response[4:]
            clean_response = clean_response.strip()
            
            parsed = json.loads(clean_response)
            
            return AIParseResponse(
                enhanced_description=parsed.get("enhanced_description", request.description),
                suggested_tags=parsed.get("suggested_tags", [])[:5],
                suggested_category=parsed.get("suggested_category", "general"),
                input_schema=parsed.get("input_schema", {}),
                output_schema=parsed.get("output_schema", {}),
                suggested_price=float(parsed.get("suggested_price", 1.0))
            )
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse AI response: {response}")
            return AIParseResponse(
                enhanced_description=request.description,
                suggested_tags=["api"],
                suggested_category="general",
                input_schema={"query": "string"},
                output_schema={"result": "object"},
                suggested_price=1.0
            )
            
    except Exception as e:
        logger.error(f"AI parsing error: {e}")
        raise HTTPException(status_code=500, detail=f"AI service error: {str(e)}")


@router.post("/enhance-text")
async def enhance_text(request: AIEnhanceRequest):
    """Use GPT-5.2 to enhance specific text fields"""
    if not EMERGENT_LLM_KEY:
        raise HTTPException(status_code=500, detail="AI service not configured")
    
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        prompts = {
            "description": "Improve this API service description to be more professional, clear, and optimized for AI agent discovery. Keep it concise (2-3 sentences). Return only the improved text, no explanation.",
            "name": "Suggest a professional, concise API service name based on this text. Use 2-4 words, title case. Return only the name, no explanation.",
            "tags": "Generate 5 relevant lowercase tags for this API service, comma-separated. Return only the tags, no explanation."
        }
        
        system_msg = prompts.get(request.field_type, prompts["description"])
        
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"enhance_{uuid.uuid4().hex[:8]}",
            system_message=system_msg
        ).with_model("openai", "gpt-5.2")
        
        user_message = UserMessage(text=request.text)
        response = await chat.send_message(user_message)
        
        result = response.strip()
        
        if request.field_type == "tags":
            tags = [t.strip().lower() for t in result.split(",")][:5]
            return {"enhanced": ", ".join(tags), "tags_list": tags}
        
        return {"enhanced": result}
        
    except Exception as e:
        logger.error(f"AI enhance error: {e}")
        raise HTTPException(status_code=500, detail=f"AI service error: {str(e)}")


@router.post("/generate-schema")
async def generate_schema(request: Request):
    """Use GPT-5.2 to generate input/output schema from natural language"""
    if not EMERGENT_LLM_KEY:
        raise HTTPException(status_code=500, detail="AI service not configured")
    
    body = await request.json()
    description = body.get("description", "")
    schema_type = body.get("schema_type", "input")
    
    try:
        from emergentintegrations.llm.chat import LlmChat, UserMessage
        
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"schema_{uuid.uuid4().hex[:8]}",
            system_message=f"""You are an API schema expert. Generate a JSON schema for API {schema_type} based on the description.
Return only valid JSON object with parameter names as keys and type descriptions as values.
Example: {{"query": "string - search query", "limit": "number - max results (default 10)"}}
Keep it practical and relevant to the API's purpose."""
        ).with_model("openai", "gpt-5.2")
        
        user_message = UserMessage(text=f"Generate {schema_type} schema for: {description}")
        response = await chat.send_message(user_message)
        
        clean_response = response.strip()
        if clean_response.startswith("```"):
            clean_response = clean_response.split("```")[1]
            if clean_response.startswith("json"):
                clean_response = clean_response[4:]
        clean_response = clean_response.strip()
        
        try:
            schema = json.loads(clean_response)
            return {"schema": schema, "schema_type": schema_type}
        except json.JSONDecodeError:
            return {"schema": {"data": "object"}, "schema_type": schema_type}
            
    except Exception as e:
        logger.error(f"AI schema error: {e}")
        raise HTTPException(status_code=500, detail=f"AI service error: {str(e)}")
