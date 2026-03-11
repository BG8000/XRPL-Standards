"""
Agentverse Chat Protocol Adapter

This module provides a bridge between Agentverse/ASI:One and the NEXUS AI Services.
It implements the Chat Protocol standard to receive messages, route them to the
appropriate AI service, and return formatted responses.

Supported Services:
- Grammar Fixer, Code Explainer, Translator, SQL Builder, Error Explainer
- Email Composer, Regex Generator, Log Analyzer, Summarizer, Sentiment Analyzer
- Meeting Notes, Documentation Writer, and more...
"""

import os
import re
import logging
from typing import Optional, Dict, Any, List, cast
from datetime import datetime, timezone
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from database import db
from emergentintegrations.llm.chat import LlmChat, UserMessage

# Import uagents_core for proper Chat Protocol handling
try:
    from uagents_core.contrib.protocols.chat import (
        ChatMessage as UAgentsChatMessage, 
        TextContent as UAgentsTextContent,
        ChatAcknowledgement
    )
    from uagents_core.envelope import Envelope as UAgentsEnvelope
    from uagents_core.identity import Identity
    from uagents_core.utils.messages import parse_envelope, send_message_to_agent
    UAGENTS_AVAILABLE = True
except ImportError:
    UAGENTS_AVAILABLE = False

import uuid as uuid_module

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/agentverse", tags=["Agentverse Integration"])

EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY")
AGENT_SEED_PHRASE = os.environ.get("AGENT_SEED_PHRASE", "nexus-ai-services-marketplace-2024")

# Initialize agent identity for responses
if UAGENTS_AVAILABLE:
    agent_identity = Identity.from_seed(AGENT_SEED_PHRASE, 0)


# ============== Pydantic Models for Chat Protocol ==============

class TextContent(BaseModel):
    type: str = "text"
    text: str


class ChatMessage(BaseModel):
    """Agentverse Chat Protocol message format"""
    content: List[Dict[str, Any]] = Field(default_factory=list)
    role: str = "user"
    
    def text(self) -> str:
        """Extract text from content"""
        for item in self.content:
            if item.get("type") == "text":
                return item.get("text", "")
        return ""


class Envelope(BaseModel):
    """Agentverse message envelope"""
    version: Optional[int] = None
    sender: str
    target: Optional[str] = None
    session: Optional[str] = None
    schema_digest: Optional[str] = None
    protocol_digest: Optional[str] = None
    payload: Optional[Any] = None  # Can be string or dict
    expires: Optional[str] = None
    nonce: Optional[str] = None
    signature: Optional[str] = None


class ChatRequest(BaseModel):
    """Simplified chat request for direct API calls"""
    message: str = Field(..., description="The user's message")
    session_id: Optional[str] = Field(default=None, description="Session ID for conversation tracking")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context")


class ChatResponse(BaseModel):
    """Chat response format"""
    message: str
    service_used: str
    session_id: str
    timestamp: str
    success: bool = True


# ============== Service Router Logic ==============

SERVICE_PATTERNS = {
    "grammar-fixer": {
        "keywords": ["grammar", "fix", "correct", "writing", "proofread", "spelling", "typo"],
        "endpoint": "/api/original-services/grammar-fixer",
        "extract_field": "text",
        "description": "Fix grammar and improve writing"
    },
    "code-explainer": {
        "keywords": ["explain", "code", "what does", "how does", "understand code", "code explanation"],
        "endpoint": "/api/original-services/code-explainer",
        "extract_field": "code",
        "description": "Explain code snippets in plain English"
    },
    "translator": {
        "keywords": ["translate", "translation", "convert to", "in spanish", "in french", "in german", "in japanese", "in chinese", "language"],
        "endpoint": "/api/original-services/translator",
        "extract_field": "text",
        "extra_fields": {"target_language": "auto"},
        "description": "Translate text between languages"
    },
    "sql-builder": {
        "keywords": ["sql", "query", "database", "select", "table", "join"],
        "endpoint": "/api/original-services/sql-builder",
        "extract_field": "description",
        "description": "Generate SQL queries from natural language"
    },
    "error-explainer": {
        "keywords": ["error", "exception", "bug", "crash", "traceback", "stack trace", "debug"],
        "endpoint": "/api/original-services/error-explainer",
        "extract_field": "error_message",
        "description": "Explain error messages and suggest fixes"
    },
    "email-composer": {
        "keywords": ["email", "write email", "compose", "professional email", "reply", "message"],
        "endpoint": "/api/original-services/email-composer",
        "extract_field": "context",
        "description": "Compose professional emails"
    },
    "regex-generator": {
        "keywords": ["regex", "regular expression", "pattern", "match", "regexp"],
        "endpoint": "/api/original-services/regex-generator",
        "extract_field": "description",
        "description": "Generate regex patterns from descriptions"
    },
    "log-analyzer": {
        "keywords": ["log", "logs", "analyze log", "parse log", "server log"],
        "endpoint": "/api/original-services/log-analyzer",
        "extract_field": "logs",
        "description": "Analyze and extract insights from logs"
    },
    "summarizer": {
        "keywords": ["summarize", "summary", "tldr", "brief", "shorten", "condense"],
        "endpoint": "/api/original-services/summarizer",
        "extract_field": "text",
        "description": "Summarize long text into key points"
    },
    "sentiment-analyzer": {
        "keywords": ["sentiment", "feeling", "emotion", "positive", "negative", "mood", "tone"],
        "endpoint": "/api/original-services/sentiment-analyzer",
        "extract_field": "text",
        "description": "Analyze sentiment and emotional tone"
    },
    "meeting-notes": {
        "keywords": ["meeting", "notes", "minutes", "action items", "meeting summary"],
        "endpoint": "/api/original-services/meeting-notes",
        "extract_field": "transcript",
        "description": "Generate structured meeting notes"
    },
    "documentation-writer": {
        "keywords": ["documentation", "docs", "readme", "document", "api docs"],
        "endpoint": "/api/original-services/documentation-writer",
        "extract_field": "code",
        "description": "Generate documentation for code"
    },
    "research-assistant": {
        "keywords": ["research", "find information", "learn about", "what is", "tell me about"],
        "endpoint": "/api/original-services/research",
        "extract_field": "topic",
        "description": "Deep research on any topic"
    },
    "code-review": {
        "keywords": ["review", "code review", "check code", "security", "best practices"],
        "endpoint": "/api/original-services/code-review",
        "extract_field": "code",
        "description": "Security and quality code review"
    },
    "content-generator": {
        "keywords": ["blog", "social media", "ad copy", "marketing", "content", "write post", "article", "copywriting", "product description"],
        "endpoint": "/api/original-services/content-generator",
        "extract_field": "topic",
        "extra_fields": {"content_type": "blog_post", "tone": "professional", "length": "medium"},
        "description": "Create blog posts, social media, emails, marketing copy"
    },
    "text-to-sql": {
        "keywords": ["text to sql", "natural language sql", "convert to query", "generate query from text"],
        "endpoint": "/api/original-services/text-to-sql",
        "extract_field": "question",
        "extra_fields": {"table_schema": "auto", "database_type": "postgresql"},
        "description": "Convert natural language to optimized SQL queries"
    },
    "image-analysis": {
        "keywords": ["image", "picture", "photo", "analyze image", "what is in", "describe image", "ocr", "visual"],
        "endpoint": "/api/original-services/image-analysis",
        "extract_field": "image_description",
        "extra_fields": {"analysis_type": "comprehensive"},
        "description": "Comprehensive image understanding - objects, text, colors"
    },
    "data-validation": {
        "keywords": ["validate", "validation", "check data", "data quality", "schema", "verify data"],
        "endpoint": "/api/original-services/data-validation",
        "extract_field": "data",
        "extra_fields": {"validation_type": "comprehensive"},
        "description": "Intelligent data quality checks and schema validation"
    },
    "teammate": {
        "keywords": ["teammate", "help me with", "work together", "assist me", "pair program", "collaborate", "partner"],
        "endpoint": "/api/original-services/teammate",
        "extract_field": "task",
        "extra_fields": {"task_type": "auto"},
        "description": "Context-aware AI partner for data processing, debugging, workflows"
    },
    "mcp-bridge": {
        "keywords": ["mcp", "ipfs", "github", "filesystem", "bridge", "upload file", "pin", "storage"],
        "endpoint": "/api/original-services/mcp-bridge",
        "extract_field": "operation",
        "extra_fields": {"mcp_server": "ipfs", "parameters": {}},
        "description": "Bridge to MCP servers - IPFS, GitHub, filesystem"
    },
    "multi-model": {
        "keywords": ["multi model", "best model", "route", "compare models", "which ai", "model router", "cheapest model", "fastest model"],
        "endpoint": "/api/original-services/multi-model",
        "extract_field": "prompt",
        "extra_fields": {"optimize_for": "balanced", "task_type": "general"},
        "description": "Routes prompts to the best AI model"
    },
    "document-extract": {
        "keywords": ["extract", "parse document", "pull data", "extract from", "structured data", "invoice", "receipt"],
        "endpoint": "/api/original-services/document-extract",
        "extract_field": "text",
        "extra_fields": {"extract_fields": ["names", "dates", "amounts", "key_terms"]},
        "description": "Extract structured data from text documents"
    },
    "data-transform": {
        "keywords": ["transform data", "convert csv", "convert json", "csv to json", "json to csv", "xml", "yaml", "data format"],
        "endpoint": "/api/original-services/data-transform",
        "extract_field": "data",
        "extra_fields": {"input_format": "auto", "output_format": "json"},
        "description": "Convert data between formats (JSON, CSV, XML, YAML)"
    },
    "data-profile": {
        "keywords": ["profile data", "data stats", "data profiling", "statistics", "dataset", "data overview", "anomaly"],
        "endpoint": "/api/original-services/data-profile",
        "extract_field": "data",
        "extra_fields": {"include_samples": True, "detect_anomalies": True},
        "description": "Statistical profiling and quality assessment of datasets"
    },
    "changelog": {
        "keywords": ["changelog", "release notes", "what changed", "version history", "changes"],
        "endpoint": "/api/original-services/changelog",
        "extract_field": "commits",
        "extra_fields": {"format": "keepachangelog"},
        "description": "Generate changelogs from git commits or descriptions"
    },
    "commit-message": {
        "keywords": ["commit message", "git commit", "commit", "diff", "git message"],
        "endpoint": "/api/original-services/commit-message",
        "extract_field": "diff",
        "extra_fields": {"style": "conventional"},
        "description": "Generate conventional commit messages from diffs"
    },
    "cron-builder": {
        "keywords": ["cron", "schedule", "crontab", "every hour", "every day", "every minute", "recurring", "scheduled job"],
        "endpoint": "/api/original-services/cron-builder",
        "extract_field": "description",
        "extra_fields": {"format": "standard"},
        "description": "Generate and explain cron expressions"
    },
    "quick-translate": {
        "keywords": ["quick translate", "fast translate", "short translation"],
        "endpoint": "/api/original-services/quick-translate",
        "extract_field": "text",
        "extra_fields": {"target_language": "en", "source_language": "auto"},
        "description": "Fast lightweight translation for short texts"
    },
    "orchestrator": {
        "keywords": ["orchestrate", "workflow", "chain", "pipeline", "multi-step", "automate", "sequence", "combine services"],
        "endpoint": "/api/original-services/orchestrator",
        "extract_field": "goal",
        "extra_fields": {"max_steps": 5},
        "description": "Chain multiple AI services into automated workflows"
    },
    "trust-score": {
        "keywords": ["trust", "reputation", "trust score", "wallet score", "agent reputation", "credibility", "on-chain trust"],
        "endpoint": "/api/original-services/trust-score",
        "extract_field": "wallet_address",
        "extra_fields": {"include_details": True},
        "description": "Generate on-chain trust scores for wallets and agents"
    },
    "llm-gateway": {
        "keywords": ["llm", "ai model", "gpt", "claude", "ask ai", "prompt", "generate text", "chat with ai", "language model"],
        "endpoint": "/api/original-services/llm-gateway",
        "extract_field": "prompt",
        "extra_fields": {"tier": "auto", "task_type": "general"},
        "description": "Smart multi-model AI gateway — routes to the best LLM (GPT-5.2, Claude, GPT-4o)"
    }
}


def detect_service(message: str) -> tuple[str, Dict[str, Any]]:
    """
    Detect which service to use based on the message content.
    Returns (service_name, service_config) or ("general", None) if no match.
    """
    message_lower = message.lower()
    
    # Score each service based on keyword matches
    scores = {}
    for service_name, config in SERVICE_PATTERNS.items():
        score = 0
        for keyword in config["keywords"]:
            if keyword in message_lower:
                score += 1
                # Bonus for exact phrase match
                if f" {keyword} " in f" {message_lower} ":
                    score += 0.5
        if score > 0:
            scores[service_name] = score
    
    if scores:
        # Return the highest scoring service
        best_service = max(scores, key=scores.get)
        return best_service, SERVICE_PATTERNS[best_service]
    
    return "general", None


def extract_content_for_service(message: str, service_name: str) -> str:
    """
    Extract the relevant content from the message for the service.
    Tries to remove the command/intent part and keep the actual content.
    """
    # Common patterns to remove
    patterns_to_remove = [
        r"^(please |can you |could you |i need you to |help me )",
        r"^(fix|correct|translate|explain|summarize|analyze|review|generate|write|create|build)\s+(the |my |this )?(grammar|code|text|email|sql|regex|log|meeting|docs|documentation)?\s*(for |of |in )?\s*",
        r"^(what does|how does|what is|tell me about)\s+",
    ]
    
    content = message
    for pattern in patterns_to_remove:
        content = re.sub(pattern, "", content, flags=re.IGNORECASE)
    
    return content.strip() or message


async def detect_target_language(message: str) -> str:
    """Detect target language from message for translation service"""
    language_map = {
        "spanish": "es", "español": "es",
        "french": "fr", "français": "fr",
        "german": "de", "deutsch": "de",
        "italian": "it", "italiano": "it",
        "portuguese": "pt", "português": "pt",
        "japanese": "ja", "日本語": "ja",
        "chinese": "zh", "中文": "zh",
        "korean": "ko", "한국어": "ko",
        "russian": "ru", "русский": "ru",
        "arabic": "ar", "العربية": "ar",
        "hindi": "hi", "हिन्दी": "hi",
        "english": "en"
    }
    
    message_lower = message.lower()
    for lang_name, lang_code in language_map.items():
        if lang_name in message_lower or f"to {lang_name}" in message_lower or f"in {lang_name}" in message_lower:
            return lang_code
    
    return "en"  # Default to English


async def call_ai_service(service_name: str, content: str, config: Dict[str, Any], original_message: str) -> str:
    """
    Call the appropriate AI service with the extracted content.
    """
    if not EMERGENT_LLM_KEY:
        return "Error: AI service not configured. Please contact the administrator."
    
    try:
        import uuid
        session_id = str(uuid.uuid4())[:8]
        
        # Build service-specific prompts
        if service_name == "grammar-fixer":
            system_prompt = "You are an expert grammar and writing assistant. Fix grammar errors and improve writing quality. Return only the corrected text without explanations."
            user_prompt = content
        
        elif service_name == "code-explainer":
            system_prompt = "You are an expert code explainer. Explain code in simple, clear terms that anyone can understand."
            user_prompt = f"Explain this code:\n\n```\n{content}\n```"
        
        elif service_name == "translator":
            target_lang = await detect_target_language(original_message)
            system_prompt = f"You are a professional translator. Translate text accurately to the target language. Return only the translation."
            user_prompt = f"Translate to {target_lang}:\n\n{content}"
        
        elif service_name == "sql-builder":
            system_prompt = "You are an SQL expert. Generate clean, efficient SQL queries from natural language descriptions. Return only the SQL code."
            user_prompt = f"Generate SQL for: {content}"
        
        elif service_name == "error-explainer":
            system_prompt = "You are a debugging expert. Explain error messages in simple terms and suggest fixes."
            user_prompt = f"Explain this error and how to fix it:\n\n{content}"
        
        elif service_name == "email-composer":
            system_prompt = "You are a professional email writer. Compose clear, professional emails."
            user_prompt = f"Write an email for: {content}"
        
        elif service_name == "regex-generator":
            system_prompt = "You are a regex expert. Generate accurate regex patterns and explain them briefly."
            user_prompt = f"Generate a regex pattern for: {content}"
        
        elif service_name == "log-analyzer":
            system_prompt = "You are a log analysis expert. Analyze logs and provide key insights, errors, and recommendations."
            user_prompt = f"Analyze these logs:\n\n{content}"
        
        elif service_name == "summarizer":
            system_prompt = "You are a summarization expert. Create concise, accurate summaries."
            user_prompt = f"Summarize this:\n\n{content}"
        
        elif service_name == "sentiment-analyzer":
            system_prompt = "You are a sentiment analysis expert. Analyze emotional tone and sentiment."
            user_prompt = f"Analyze the sentiment of:\n\n{content}"
        
        elif service_name == "meeting-notes":
            system_prompt = "You are a meeting notes expert. Generate structured notes with action items."
            user_prompt = f"Generate meeting notes from:\n\n{content}"
        
        elif service_name == "documentation-writer":
            system_prompt = "You are a technical documentation expert. Generate clear, comprehensive documentation."
            user_prompt = f"Generate documentation for:\n\n{content}"
        
        elif service_name == "research-assistant":
            system_prompt = "You are a research expert. Provide comprehensive, well-organized research summaries."
            user_prompt = f"Research this topic:\n\n{content}"
        
        elif service_name == "code-review":
            system_prompt = "You are a code review expert. Review code for security, bugs, and best practices."
            user_prompt = f"Review this code:\n\n```\n{content}\n```"
        
        elif service_name == "content-generator":
            system_prompt = "You are an expert content writer. Create engaging, well-structured content for blogs, social media, marketing, and more."
            user_prompt = f"Create content about: {content}"
        
        elif service_name == "text-to-sql":
            system_prompt = "You are an SQL expert. Convert natural language questions into optimized SQL queries. Return the SQL and a brief explanation."
            user_prompt = f"Convert to SQL: {content}"
        
        elif service_name == "image-analysis":
            system_prompt = "You are a computer vision expert. Analyze images and provide comprehensive descriptions of objects, text, colors, and composition."
            user_prompt = f"Analyze this image: {content}"
        
        elif service_name == "data-validation":
            system_prompt = "You are a data quality expert. Validate data for correctness, completeness, and consistency. Report issues and suggest fixes."
            user_prompt = f"Validate this data:\n\n{content}"
        
        elif service_name == "teammate":
            system_prompt = "You are a versatile AI teammate. Help with data processing, debugging, content generation, analysis, and any task the user needs assistance with. Be thorough and proactive."
            user_prompt = f"Help me with: {content}"
        
        elif service_name == "mcp-bridge":
            system_prompt = "You are an MCP bridge expert. Help users interact with MCP-compatible servers like IPFS, GitHub, and filesystem tools."
            user_prompt = f"MCP operation: {content}"
        
        elif service_name == "multi-model":
            system_prompt = "You are an AI model routing expert. Process the request using the best available model for the task."
            user_prompt = content
        
        elif service_name == "document-extract":
            system_prompt = "You are a document extraction expert. Extract structured data including names, dates, amounts, and key terms from documents."
            user_prompt = f"Extract structured data from:\n\n{content}"
        
        elif service_name == "data-transform":
            system_prompt = "You are a data transformation expert. Convert data between formats (JSON, CSV, XML, YAML) and apply transformations."
            user_prompt = f"Transform this data:\n\n{content}"
        
        elif service_name == "data-profile":
            system_prompt = "You are a data profiling expert. Analyze datasets to provide statistical summaries, detect anomalies, and assess data quality."
            user_prompt = f"Profile this data:\n\n{content}"
        
        elif service_name == "changelog":
            system_prompt = "You are a changelog expert. Generate well-structured changelogs from commit messages or descriptions using the Keep a Changelog format."
            user_prompt = f"Generate a changelog from:\n\n{content}"
        
        elif service_name == "commit-message":
            system_prompt = "You are a git commit message expert. Generate clear, conventional commit messages from diffs or change descriptions."
            user_prompt = f"Generate a commit message for:\n\n{content}"
        
        elif service_name == "cron-builder":
            system_prompt = "You are a cron expression expert. Generate correct cron expressions from plain English descriptions. Include the expression and a human-readable explanation."
            user_prompt = f"Create a cron expression for: {content}"
        
        elif service_name == "quick-translate":
            target_lang = await detect_target_language(original_message)
            system_prompt = "You are a fast translator. Provide quick, accurate translations. Return only the translated text."
            user_prompt = f"Translate to {target_lang}: {content}"
        
        elif service_name == "orchestrator":
            system_prompt = "You are a workflow orchestrator. Help plan and describe multi-step AI workflows that chain multiple services together. Describe the steps, services used, and expected outputs."
            user_prompt = f"Plan a workflow for: {content}"
        
        elif service_name == "trust-score":
            system_prompt = "You are a blockchain trust and reputation analyst. Analyze wallet addresses or agent IDs to assess trustworthiness based on transaction history, age, and activity patterns."
            user_prompt = f"Assess trust for: {content}"
        
        elif service_name == "llm-gateway":
            system_prompt = "You are a helpful AI assistant. Provide clear, accurate, and well-structured responses."
            user_prompt = content
        
        else:
            system_prompt = "You are a helpful AI assistant."
            user_prompt = content
        
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=session_id,
            system_message=system_prompt
        )
        
        response = await chat.send_message(UserMessage(user_prompt))
        return response.text if hasattr(response, 'text') else str(response)
    
    except Exception as e:
        logger.error(f"Error calling AI service {service_name}: {e}")
        return f"Error processing request: {str(e)}"


# ============== Endpoints ==============

@router.get("/status")
async def health_check():
    """
    Health check endpoint required by Agentverse.
    Returns OK if the agent is running and ready.
    """
    return {
        "status": "OK",
        "agent": "NEXUS AI Services",
        "version": "2.0.0",
        "services_available": len(SERVICE_PATTERNS),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@router.post("/debug")
async def debug_endpoint(request: Request):
    """Debug endpoint to see what Agentverse is sending"""
    body = await request.json()
    headers = dict(request.headers)
    logger.info(f"DEBUG - Headers: {headers}")
    logger.info(f"DEBUG - Body: {body}")
    return {
        "received_headers": headers,
        "received_body": body,
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


@router.get("/")
async def agent_info():
    """
    Agent information endpoint for discovery.
    """
    return {
        "name": "NEXUS AI Services",
        "description": "Suite of 30 AI-powered services on Cardano: content generation, code tools, data processing, translation, orchestration, trust scoring, and more.",
        "version": "2.0.0",
        "protocols": ["chat"],
        "services": list(SERVICE_PATTERNS.keys()),
        "capabilities": [
            "Grammar and writing improvement",
            "Code explanation and review",
            "Multi-language translation",
            "SQL query generation",
            "Error message explanation",
            "Email composition",
            "Regex pattern generation",
            "Log analysis",
            "Text summarization",
            "Sentiment analysis",
            "Meeting notes generation",
            "Documentation writing",
            "Research assistance",
            "Blog/social media content creation",
            "Image analysis and understanding",
            "Data validation and quality checks",
            "AI teammate for any task",
            "MCP server bridging (IPFS, GitHub)",
            "Multi-model AI routing",
            "Document data extraction",
            "Data format transformation",
            "Data profiling and anomaly detection",
            "Changelog generation",
            "Commit message generation",
            "Cron expression building",
            "Quick translation",
            "Multi-service workflow orchestration",
            "On-chain trust and reputation scoring"
        ],
        "pricing": {
            "model": "pay-per-use",
            "currency": "ADA",
            "payment_protocol": "Masumi (Cardano non-custodial escrow)",
            "sandbox_available": True
        }
    }


@router.post("/chat")
async def handle_chat(request: Request):
    """
    Main Chat Protocol endpoint for Agentverse.
    
    Receives messages in Agentverse envelope format or simplified JSON,
    routes to the appropriate AI service, and returns formatted response.
    """
    try:
        body = await request.json()
        sender = None
        
        # Handle uagents Envelope format (what Agentverse actually sends)
        if UAGENTS_AVAILABLE and "version" in body and "sender" in body:
            try:
                env = UAgentsEnvelope(**body)
                msg = cast(UAgentsChatMessage, parse_envelope(env, UAgentsChatMessage))
                message_text = msg.text()
                sender = env.sender
                session_id = env.session or f"session_{datetime.now().strftime('%Y%m%d%H%M%S')}"
                logger.info(f"Received uagents envelope from {sender}: {message_text[:100]}")
            except Exception as e:
                logger.warning(f"Failed to parse as uagents envelope: {e}")
                # Fall through to other formats
                message_text = None
        else:
            message_text = None
        
        # Handle other message formats if uagents parsing failed
        if not message_text:
            if "payload" in body and "sender" in body:
                # Envelope format - payload might be string or dict
                envelope = Envelope(**body)
                payload = envelope.payload
                
                # Parse payload if it's a JSON string
                if isinstance(payload, str):
                    import json
                    try:
                        payload = json.loads(payload)
                    except json.JSONDecodeError:
                        logger.warning(f"Failed to parse payload as JSON: {payload[:100]}")
                        payload = None
                
                if payload and isinstance(payload, dict) and "content" in payload:
                    msg = ChatMessage(**payload)
                    message_text = msg.text()
                    sender = envelope.sender
                    session_id = envelope.session or f"session_{datetime.now().strftime('%Y%m%d%H%M%S')}"
                    logger.info(f"Parsed envelope from {sender}: {message_text[:100] if message_text else 'empty'}")
                elif payload and isinstance(payload, dict) and "text" in payload:
                    message_text = payload.get("text", "")
                    sender = envelope.sender
                    session_id = envelope.session or f"session_{datetime.now().strftime('%Y%m%d%H%M%S')}"
                else:
                    logger.warning(f"Invalid payload format: {payload}")
                    return {"error": "Invalid payload format", "received": str(payload)[:200]}
            elif "message" in body:
                # Simplified format
                message_text = body["message"]
                sender = body.get("sender", "anonymous")
                session_id = body.get("session_id", f"session_{datetime.now().strftime('%Y%m%d%H%M%S')}")
            elif "content" in body:
                # Direct ChatMessage format
                msg = ChatMessage(**body)
                message_text = msg.text()
                sender = body.get("sender", "anonymous")
                session_id = body.get("session_id", f"session_{datetime.now().strftime('%Y%m%d%H%M%S')}")
            else:
                # Try to extract text directly
                message_text = body.get("text", str(body))
                sender = body.get("sender", "anonymous")
                session_id = f"session_{datetime.now().strftime('%Y%m%d%H%M%S')}"
        
        if not message_text:
            return {
                "content": [{"type": "text", "text": "Please provide a message."}],
                "role": "assistant"
            }
        
        # Detect service and process
        service_name, service_config = detect_service(message_text)
        
        if service_config:
            # Extract content for the specific service
            content = extract_content_for_service(message_text, service_name)
            
            # Call the AI service
            result = await call_ai_service(service_name, content, service_config, message_text)
            
            response_text = result
        else:
            # General AI assistant for unmatched queries
            if EMERGENT_LLM_KEY:
                import uuid
                session_id_gen = str(uuid.uuid4())[:8]
                chat = LlmChat(
                    api_key=EMERGENT_LLM_KEY,
                    session_id=session_id_gen,
                    system_message="You are a helpful AI assistant."
                )
                response = await chat.send_message(UserMessage(message_text))
                response_text = response.text if hasattr(response, 'text') else str(response)
                service_name = "general-assistant"
            else:
                response_text = "I can help with: grammar fixing, code explanation, translation, SQL generation, error explanation, email composition, regex generation, log analysis, summarization, sentiment analysis, meeting notes, documentation, and research. Please try a more specific request."
                service_name = "help"
        
        # Log the interaction
        await db.agentverse_interactions.insert_one({
            "sender": sender,
            "session_id": session_id,
            "message": message_text,
            "service_used": service_name,
            "response_preview": response_text[:200],
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        # If we received a uagents envelope with a sender, send response back using uagents protocol
        if UAGENTS_AVAILABLE and sender and sender.startswith("agent"):
            try:
                # First send acknowledgement
                ack = ChatAcknowledgement(
                    timestamp=datetime.now(timezone.utc),
                    acknowledged_msg_id=uuid_module.uuid4()
                )
                send_message_to_agent(
                    destination=sender,
                    msg=ack,
                    sender=agent_identity,
                )
                logger.info(f"Sent ACK to {sender}")
                
                # Then send the actual response
                response_msg = UAgentsChatMessage(
                    timestamp=datetime.now(timezone.utc),
                    msg_id=uuid_module.uuid4(),
                    content=[UAgentsTextContent(type="text", text=response_text)]
                )
                send_message_to_agent(
                    destination=sender,
                    msg=response_msg,
                    sender=agent_identity,
                )
                logger.info(f"Sent uagents response to {sender}")
            except Exception as e:
                logger.warning(f"Failed to send uagents response: {e}")
        
        # Return in Chat Protocol format with msg_id for proper tracking
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "msg_id": str(uuid_module.uuid4()),
            "content": [{"type": "text", "text": response_text}],
            "role": "assistant",
            "metadata": {
                "service_used": service_name,
                "session_id": session_id
            }
        }
    
    except Exception as e:
        logger.error(f"Error in chat handler: {e}")
        return {
            "content": [{"type": "text", "text": f"Error processing request: {str(e)}"}],
            "role": "assistant",
            "error": True
        }


@router.post("/chat/simple")
async def simple_chat(request: ChatRequest):
    """
    Simplified chat endpoint for direct API testing.
    
    Use this for easy testing without the full envelope format.
    """
    # Detect service
    service_name, service_config = detect_service(request.message)
    
    if service_config:
        content = extract_content_for_service(request.message, service_name)
        result = await call_ai_service(service_name, content, service_config, request.message)
    else:
        if EMERGENT_LLM_KEY:
            import uuid
            session_id_gen = str(uuid.uuid4())[:8]
            chat = LlmChat(
                api_key=EMERGENT_LLM_KEY,
                session_id=session_id_gen,
                system_message="You are a helpful AI assistant."
            )
            response = await chat.send_message(UserMessage(request.message))
            result = response.text if hasattr(response, 'text') else str(response)
            service_name = "general-assistant"
        else:
            result = "Service not available"
            service_name = "error"
    
    session_id = request.session_id or f"session_{datetime.now().strftime('%Y%m%d%H%M%S')}"
    
    return ChatResponse(
        message=result,
        service_used=service_name,
        session_id=session_id,
        timestamp=datetime.now(timezone.utc).isoformat()
    )


@router.get("/services")
async def list_services():
    """
    List all available AI services with their descriptions and keywords.
    """
    services = []
    for name, config in SERVICE_PATTERNS.items():
        services.append({
            "name": name,
            "description": config["description"],
            "keywords": config["keywords"],
            "endpoint": config["endpoint"]
        })
    
    return {
        "total": len(services),
        "services": services
    }


@router.get("/stats")
async def get_stats():
    """
    Get usage statistics for the Agentverse integration.
    """
    total_interactions = await db.agentverse_interactions.count_documents({})
    
    # Get service usage breakdown
    pipeline = [
        {"$group": {"_id": "$service_used", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}}
    ]
    service_usage = await db.agentverse_interactions.aggregate(pipeline).to_list(100)
    
    return {
        "total_interactions": total_interactions,
        "service_usage": {item["_id"]: item["count"] for item in service_usage},
        "available_services": len(SERVICE_PATTERNS),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
