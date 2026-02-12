"""
Multi-Provider AI Service - GPT-5.2, Claude Sonnet 4.5, Gemini 3 Flash

Provides AI-powered features using multiple LLM providers:
- Service description enhancement for better agent discovery
- Plain language to structured JSON schema parsing
- Automatic tool documentation generation
- Smart provider fallback and load balancing

Uses Emergent LLM Key (universal key) for all providers.
"""

import os
import json
import logging
import asyncio
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List, Literal
from enum import Enum
import uuid

from dotenv import load_dotenv
load_dotenv()

from emergentintegrations.llm.chat import LlmChat, UserMessage

from database import db

logger = logging.getLogger(__name__)


class AIProvider(str, Enum):
    """Supported AI providers"""
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"


class AIModel(str, Enum):
    """Available models per provider"""
    GPT_5_2 = "gpt-5.2"
    CLAUDE_SONNET_4_5 = "claude-sonnet-4-5-20250929"
    GEMINI_3_FLASH = "gemini-3-flash-preview"


# Provider to model mapping
PROVIDER_MODELS = {
    AIProvider.OPENAI: AIModel.GPT_5_2,
    AIProvider.ANTHROPIC: AIModel.CLAUDE_SONNET_4_5,
    AIProvider.GEMINI: AIModel.GEMINI_3_FLASH
}

# Fallback order for providers
FALLBACK_ORDER = [AIProvider.OPENAI, AIProvider.ANTHROPIC, AIProvider.GEMINI]


class MultiProviderAIService:
    """
    Multi-provider AI service with automatic fallback.
    
    Features:
    - Uses GPT-5.2, Claude Sonnet 4.5, or Gemini 3 Flash
    - Automatic provider failover
    - Response caching
    - Usage tracking
    """
    
    def __init__(self):
        self.api_key = os.environ.get("EMERGENT_LLM_KEY")
        self.default_provider = AIProvider.OPENAI
        self._chat_instances: Dict[str, LlmChat] = {}
        self._initialized = self.api_key is not None
        
        if not self._initialized:
            logger.warning("EMERGENT_LLM_KEY not set - AI features will be mocked")
    
    @property
    def is_available(self) -> bool:
        return self._initialized
    
    def _get_chat(
        self, 
        provider: AIProvider, 
        session_id: str,
        system_message: str
    ) -> LlmChat:
        """Get or create a chat instance for a provider"""
        cache_key = f"{provider}_{session_id}"
        
        if cache_key not in self._chat_instances:
            chat = LlmChat(
                api_key=self.api_key,
                session_id=session_id,
                system_message=system_message
            )
            
            model = PROVIDER_MODELS[provider]
            chat.with_model(provider.value, model.value)
            
            self._chat_instances[cache_key] = chat
        
        return self._chat_instances[cache_key]
    
    async def _send_with_fallback(
        self,
        prompt: str,
        system_message: str,
        preferred_provider: Optional[AIProvider] = None,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Send a message with automatic provider fallback"""
        if not self._initialized:
            return {
                "success": False,
                "error": "AI service not initialized",
                "mocked": True
            }
        
        session_id = session_id or f"ai_{uuid.uuid4().hex[:12]}"
        providers = [preferred_provider] + [p for p in FALLBACK_ORDER if p != preferred_provider] if preferred_provider else FALLBACK_ORDER
        
        last_error = None
        
        for provider in providers:
            try:
                chat = self._get_chat(provider, session_id, system_message)
                user_message = UserMessage(text=prompt)
                
                response = await chat.send_message(user_message)
                
                # Log usage
                await self._log_usage(provider, session_id, prompt, response)
                
                return {
                    "success": True,
                    "response": response,
                    "provider": provider.value,
                    "model": PROVIDER_MODELS[provider].value,
                    "session_id": session_id
                }
                
            except Exception as e:
                last_error = str(e)
                logger.warning(f"Provider {provider.value} failed: {e}")
                continue
        
        return {
            "success": False,
            "error": f"All providers failed. Last error: {last_error}",
            "providers_tried": [p.value for p in providers]
        }
    
    async def _log_usage(
        self,
        provider: AIProvider,
        session_id: str,
        prompt: str,
        response: str
    ):
        """Log AI usage for analytics"""
        try:
            await db.ai_usage_logs.insert_one({
                "log_id": f"ai_log_{uuid.uuid4().hex[:12]}",
                "provider": provider.value,
                "model": PROVIDER_MODELS[provider].value,
                "session_id": session_id,
                "prompt_length": len(prompt),
                "response_length": len(response),
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
        except Exception as e:
            logger.debug(f"Failed to log AI usage: {e}")
    
    # ==================== Service Description Enhancement ====================
    
    async def enhance_service_description(
        self,
        name: str,
        description: str,
        category: str,
        provider: Optional[AIProvider] = None
    ) -> Dict[str, Any]:
        """
        Enhance a service description for better AI agent discovery.
        
        Args:
            name: Service name
            description: Original description
            category: Service category
            provider: Preferred AI provider
            
        Returns:
            Enhanced description with keywords and summary
        """
        system_message = """You are an expert at writing clear, concise API descriptions for AI agents.
Your goal is to enhance service descriptions so AI agents can easily understand what the service does,
when to use it, and what inputs/outputs to expect. Be specific and technical but accessible."""
        
        prompt = f"""Enhance this API service description for AI agent discovery:

**Service Name:** {name}
**Category:** {category}
**Original Description:** {description}

Please provide:
1. **Enhanced Description** (2-3 sentences, clear and specific)
2. **Use Cases** (3 bullet points of when an AI agent should use this)
3. **Keywords** (5-7 relevant search keywords)
4. **One-Line Summary** (under 100 characters)

Format your response as JSON:
{{
    "enhanced_description": "...",
    "use_cases": ["...", "...", "..."],
    "keywords": ["...", "..."],
    "summary": "..."
}}"""
        
        result = await self._send_with_fallback(
            prompt=prompt,
            system_message=system_message,
            preferred_provider=provider,
            session_id=f"enhance_{uuid.uuid4().hex[:8]}"
        )
        
        if result["success"]:
            try:
                # Parse JSON from response
                response_text = result["response"]
                # Extract JSON from response (handle markdown code blocks)
                if "```json" in response_text:
                    response_text = response_text.split("```json")[1].split("```")[0]
                elif "```" in response_text:
                    response_text = response_text.split("```")[1].split("```")[0]
                
                parsed = json.loads(response_text.strip())
                return {
                    "success": True,
                    "original": {"name": name, "description": description},
                    "enhanced": parsed,
                    "provider": result["provider"],
                    "model": result["model"]
                }
            except json.JSONDecodeError as e:
                return {
                    "success": True,
                    "original": {"name": name, "description": description},
                    "enhanced": {"enhanced_description": result["response"]},
                    "provider": result["provider"],
                    "model": result["model"],
                    "parse_warning": "Could not parse structured response"
                }
        
        return result
    
    # ==================== Schema Generation ====================
    
    async def generate_input_schema(
        self,
        description: str,
        example_input: Optional[str] = None,
        provider: Optional[AIProvider] = None
    ) -> Dict[str, Any]:
        """
        Generate a JSON schema from a plain language description.
        
        Args:
            description: Plain language description of expected inputs
            example_input: Optional example of input data
            provider: Preferred AI provider
            
        Returns:
            JSON Schema object
        """
        system_message = """You are an expert at generating JSON Schemas from natural language descriptions.
Generate valid JSON Schema (draft-07) that accurately captures the described inputs.
Include appropriate types, descriptions, and required fields."""
        
        prompt = f"""Generate a JSON Schema for this API input:

**Description:** {description}
{f'**Example Input:** {example_input}' if example_input else ''}

Return ONLY a valid JSON Schema object like:
{{
    "type": "object",
    "properties": {{
        "field_name": {{
            "type": "string",
            "description": "Field description"
        }}
    }},
    "required": ["field_name"]
}}"""
        
        result = await self._send_with_fallback(
            prompt=prompt,
            system_message=system_message,
            preferred_provider=provider,
            session_id=f"schema_{uuid.uuid4().hex[:8]}"
        )
        
        if result["success"]:
            try:
                response_text = result["response"]
                if "```json" in response_text:
                    response_text = response_text.split("```json")[1].split("```")[0]
                elif "```" in response_text:
                    response_text = response_text.split("```")[1].split("```")[0]
                
                schema = json.loads(response_text.strip())
                return {
                    "success": True,
                    "schema": schema,
                    "provider": result["provider"],
                    "model": result["model"]
                }
            except json.JSONDecodeError:
                return {
                    "success": False,
                    "error": "Failed to parse schema",
                    "raw_response": result["response"]
                }
        
        return result
    
    # ==================== Documentation Generation ====================
    
    async def generate_tool_documentation(
        self,
        service: Dict[str, Any],
        provider: Optional[AIProvider] = None
    ) -> Dict[str, Any]:
        """
        Generate comprehensive documentation for a service/tool.
        
        Args:
            service: Service object with name, description, inputSchema, outputSchema
            provider: Preferred AI provider
            
        Returns:
            Generated documentation in Markdown format
        """
        system_message = """You are a technical writer specializing in API documentation for AI agents.
Write clear, concise documentation that helps AI agents understand how to use the API correctly."""
        
        prompt = f"""Generate documentation for this API service:

**Service:** {service.get('name', 'Unknown')}
**Description:** {service.get('description', 'No description')}
**Category:** {service.get('category', 'general')}
**Input Schema:** {json.dumps(service.get('inputSchema', {}), indent=2)}
**Output Schema:** {json.dumps(service.get('outputSchema', {}), indent=2)}
**Price:** {service.get('price_per_request', 0)} credits per request

Generate Markdown documentation with:
1. **Overview** - What the service does
2. **When to Use** - Scenarios where this service is useful
3. **Input Parameters** - Table of parameters with types and descriptions
4. **Output Format** - Expected response structure
5. **Example Request** - Sample JSON input
6. **Example Response** - Sample JSON output
7. **Error Handling** - Common errors and how to handle them"""
        
        result = await self._send_with_fallback(
            prompt=prompt,
            system_message=system_message,
            preferred_provider=provider,
            session_id=f"docs_{uuid.uuid4().hex[:8]}"
        )
        
        if result["success"]:
            return {
                "success": True,
                "documentation": result["response"],
                "provider": result["provider"],
                "model": result["model"],
                "service_id": service.get("service_id")
            }
        
        return result
    
    # ==================== Intent Classification ====================
    
    async def classify_agent_intent(
        self,
        query: str,
        available_services: List[Dict[str, Any]],
        provider: Optional[AIProvider] = None
    ) -> Dict[str, Any]:
        """
        Classify an agent's intent and recommend services.
        
        Args:
            query: Agent's natural language query
            available_services: List of available services
            provider: Preferred AI provider
            
        Returns:
            Intent classification and service recommendations
        """
        # Create service summary for context
        service_summary = "\n".join([
            f"- {s.get('service_id')}: {s.get('name')} - {s.get('description', '')[:100]}"
            for s in available_services[:20]
        ])
        
        system_message = """You are an AI agent router that helps match agent requests to available services.
Analyze the query intent and recommend the most suitable services."""
        
        prompt = f"""Analyze this agent query and recommend services:

**Agent Query:** {query}

**Available Services:**
{service_summary}

Return JSON with:
{{
    "intent": "Brief description of what the agent wants",
    "confidence": 0.0-1.0,
    "recommended_services": [
        {{
            "service_id": "...",
            "relevance_score": 0.0-1.0,
            "reason": "Why this service fits"
        }}
    ],
    "alternative_approach": "If no service fits, suggest an alternative"
}}"""
        
        result = await self._send_with_fallback(
            prompt=prompt,
            system_message=system_message,
            preferred_provider=provider,
            session_id=f"intent_{uuid.uuid4().hex[:8]}"
        )
        
        if result["success"]:
            try:
                response_text = result["response"]
                if "```json" in response_text:
                    response_text = response_text.split("```json")[1].split("```")[0]
                elif "```" in response_text:
                    response_text = response_text.split("```")[1].split("```")[0]
                
                classification = json.loads(response_text.strip())
                return {
                    "success": True,
                    "query": query,
                    "classification": classification,
                    "provider": result["provider"],
                    "model": result["model"]
                }
            except json.JSONDecodeError:
                return {
                    "success": True,
                    "query": query,
                    "raw_response": result["response"],
                    "provider": result["provider"]
                }
        
        return result
    
    # ==================== Provider Info ====================
    
    def get_available_providers(self) -> List[Dict[str, Any]]:
        """Get list of available AI providers"""
        return [
            {
                "provider": AIProvider.OPENAI.value,
                "model": AIModel.GPT_5_2.value,
                "description": "OpenAI GPT-5.2 - Latest and most capable",
                "status": "available" if self._initialized else "unavailable"
            },
            {
                "provider": AIProvider.ANTHROPIC.value,
                "model": AIModel.CLAUDE_SONNET_4_5.value,
                "description": "Claude Sonnet 4.5 - Excellent reasoning",
                "status": "available" if self._initialized else "unavailable"
            },
            {
                "provider": AIProvider.GEMINI.value,
                "model": AIModel.GEMINI_3_FLASH.value,
                "description": "Gemini 3 Flash - Fast and efficient",
                "status": "available" if self._initialized else "unavailable"
            }
        ]
    
    async def get_usage_stats(self) -> Dict[str, Any]:
        """Get AI usage statistics"""
        try:
            pipeline = [
                {
                    "$group": {
                        "_id": "$provider",
                        "count": {"$sum": 1},
                        "total_prompt_chars": {"$sum": "$prompt_length"},
                        "total_response_chars": {"$sum": "$response_length"}
                    }
                }
            ]
            
            stats = await db.ai_usage_logs.aggregate(pipeline).to_list(10)
            total = await db.ai_usage_logs.count_documents({})
            
            return {
                "total_requests": total,
                "by_provider": {s["_id"]: {
                    "requests": s["count"],
                    "prompt_chars": s["total_prompt_chars"],
                    "response_chars": s["total_response_chars"]
                } for s in stats},
                "available_providers": self.get_available_providers()
            }
        except Exception as e:
            return {"error": str(e)}


# Global service instance
ai_service = MultiProviderAIService()


def get_ai_service() -> MultiProviderAIService:
    """Get the AI service instance"""
    return ai_service
