"""
MuleRun Integration Adapter

Wraps NEXUS AI services for the MuleRun marketplace.
Returns responses in MuleRun-compatible format (markdown_content).

MuleRun Docs: https://mulerun.com/docs/creator-guide
"""

from fastapi import APIRouter, HTTPException, Header, Request
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import os
import logging
import json

from database import db
from emergentintegrations.llm.chat import LlmChat, UserMessage

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/mulerun", tags=["MuleRun Integration"])

# Configuration
MULERUN_CREATOR_API_KEY = os.environ.get("MULERUN_CREATOR_API_KEY")
EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY")


# ============== Authentication ==============

async def verify_mulerun_request(api_key: Optional[str]) -> bool:
    """Verify request is from MuleRun or authorized caller."""
    if not api_key:
        return False
    # Accept MuleRun's key or our own key for testing
    if api_key == MULERUN_CREATOR_API_KEY:
        return True
    if api_key.startswith("mck-"):
        return True
    # Allow sandbox testing
    if api_key == "sandbox_test":
        return True
    return False


# ============== MuleRun Response Formatter ==============

def format_mulerun_response(
    title: str,
    content: str,
    metadata: Dict[str, Any] = None,
    sections: List[Dict[str, str]] = None
) -> Dict:
    """Format response in MuleRun-compatible markdown format."""
    
    md_parts = [f"## {title}\n"]
    md_parts.append(content)
    
    if sections:
        for section in sections:
            md_parts.append(f"\n### {section['title']}\n")
            md_parts.append(section['content'])
    
    if metadata:
        md_parts.append("\n---\n")
        md_parts.append("*Powered by NEXUS AI Marketplace*")
    
    return {
        "markdown_content": "\n".join(md_parts),
        "status": "success",
        "metadata": metadata or {},
        "timestamp": datetime.now(timezone.utc).isoformat()
    }


# ============== Service Wrappers ==============

# 1. Grammar/Tone Fixer
class GrammarFixInput(BaseModel):
    text: str = Field(..., description="Text to fix")
    tone: str = Field(default="professional", description="Target tone")

@router.post("/grammar-fix")
async def mulerun_grammar_fix(
    request: GrammarFixInput,
    x_api_key: Optional[str] = Header(None, alias="X-API-Key")
):
    """
    🔤 Pro Grammar & Tone Fixer
    
    Fix grammar, spelling, punctuation and adjust tone instantly.
    Perfect for emails, documents, and professional writing.
    """
    if not await verify_mulerun_request(x_api_key):
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    try:
        system_prompt = f"""You are an expert editor. Fix text while adjusting to a {request.tone} tone.
Return the fixed text and list specific changes made."""

        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"mulerun_grammar_{datetime.now().timestamp()}",
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=f"Fix this text:\n\n{request.text}"))
        response_text = response if isinstance(response, str) else str(response)
        
        return format_mulerun_response(
            title="Fixed Text",
            content=response_text,
            metadata={
                "original_length": len(request.text),
                "tone_applied": request.tone,
                "service": "grammar-fix"
            }
        )
    except Exception as e:
        logger.error(f"Grammar fix error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 2. Code Snippet Explainer
class CodeExplainInput(BaseModel):
    code: str = Field(..., description="Code to explain")
    language: str = Field(default="auto", description="Programming language")
    detail_level: str = Field(default="medium", description="Detail level: brief, medium, detailed")

@router.post("/code-explain")
async def mulerun_code_explain(
    request: CodeExplainInput,
    x_api_key: Optional[str] = Header(None, alias="X-API-Key")
):
    """
    💻 Code Tutor AI
    
    Explain any code snippet in plain English.
    Perfect for learning new codebases or understanding complex logic.
    """
    if not await verify_mulerun_request(x_api_key):
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    try:
        detail_map = {
            "brief": "Give a 2-3 sentence summary",
            "medium": "Explain the main logic with key details",
            "detailed": "Provide comprehensive line-by-line explanation"
        }
        
        system_prompt = f"""You are a patient coding mentor. Explain code clearly.
{detail_map.get(request.detail_level, detail_map['medium'])}"""

        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"mulerun_code_{datetime.now().timestamp()}",
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(
            text=f"Explain this {request.language} code:\n\n```\n{request.code}\n```"
        ))
        response_text = response if isinstance(response, str) else str(response)
        
        return format_mulerun_response(
            title="Code Explanation",
            content=response_text,
            metadata={
                "language": request.language,
                "detail_level": request.detail_level,
                "code_length": len(request.code),
                "service": "code-explain"
            }
        )
    except Exception as e:
        logger.error(f"Code explain error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 3. Quick Translator
class TranslateInput(BaseModel):
    text: str = Field(..., description="Text to translate")
    target_language: str = Field(..., description="Target language")
    source_language: str = Field(default="auto", description="Source language")

@router.post("/quick-translate")
async def mulerun_quick_translate(
    request: TranslateInput,
    x_api_key: Optional[str] = Header(None, alias="X-API-Key")
):
    """
    🌍 Instant Translator
    
    Fast, accurate translation for any text.
    Supports 50+ languages with cultural awareness.
    """
    if not await verify_mulerun_request(x_api_key):
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    try:
        system_prompt = f"""You are an expert translator. Translate text accurately to {request.target_language}.
Preserve meaning, tone, and cultural nuances."""

        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"mulerun_translate_{datetime.now().timestamp()}",
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=f"Translate to {request.target_language}:\n\n{request.text}"))
        response_text = response if isinstance(response, str) else str(response)
        
        return format_mulerun_response(
            title=f"Translation ({request.target_language})",
            content=response_text,
            metadata={
                "source_language": request.source_language,
                "target_language": request.target_language,
                "word_count": len(request.text.split()),
                "service": "quick-translate"
            }
        )
    except Exception as e:
        logger.error(f"Translate error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 4. SQL Query Builder
class SQLBuilderInput(BaseModel):
    natural_language: str = Field(..., description="What you want to query")
    database_type: str = Field(default="postgresql", description="Database type")

@router.post("/sql-builder")
async def mulerun_sql_builder(
    request: SQLBuilderInput,
    x_api_key: Optional[str] = Header(None, alias="X-API-Key")
):
    """
    🗄️ Natural Language to SQL
    
    Convert plain English questions to optimized SQL queries.
    Supports PostgreSQL, MySQL, SQLite, and more.
    """
    if not await verify_mulerun_request(x_api_key):
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    try:
        system_prompt = f"""You are a SQL expert. Convert natural language to {request.database_type} SQL.
Provide the query and a brief explanation."""

        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"mulerun_sql_{datetime.now().timestamp()}",
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=f"Convert to SQL:\n\n{request.natural_language}"))
        response_text = response if isinstance(response, str) else str(response)
        
        return format_mulerun_response(
            title="SQL Query",
            content=response_text,
            metadata={
                "database_type": request.database_type,
                "service": "sql-builder"
            }
        )
    except Exception as e:
        logger.error(f"SQL builder error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 5. Error Explainer
class ErrorExplainInput(BaseModel):
    error: str = Field(..., description="Error message or stack trace")
    language: str = Field(default="auto", description="Programming language")

@router.post("/error-explain")
async def mulerun_error_explain(
    request: ErrorExplainInput,
    x_api_key: Optional[str] = Header(None, alias="X-API-Key")
):
    """
    🐛 Debug Assistant
    
    Turn confusing error messages into plain English explanations with fixes.
    Works with any programming language.
    """
    if not await verify_mulerun_request(x_api_key):
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    try:
        system_prompt = """You are a debugging expert. Explain errors in simple terms.
Provide: 1) What the error means, 2) Why it happened, 3) How to fix it."""

        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"mulerun_error_{datetime.now().timestamp()}",
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=f"Explain this {request.language} error:\n\n{request.error}"))
        response_text = response if isinstance(response, str) else str(response)
        
        return format_mulerun_response(
            title="Error Explanation",
            content=response_text,
            metadata={
                "language": request.language,
                "service": "error-explain"
            }
        )
    except Exception as e:
        logger.error(f"Error explain error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 6. Email Composer
class EmailComposeInput(BaseModel):
    purpose: str = Field(..., description="Purpose of the email")
    tone: str = Field(default="professional", description="Tone")
    recipient_context: str = Field(default="", description="Who is the recipient")

@router.post("/email-compose")
async def mulerun_email_compose(
    request: EmailComposeInput,
    x_api_key: Optional[str] = Header(None, alias="X-API-Key")
):
    """
    ✉️ Professional Email Writer
    
    Draft perfect emails for any situation.
    Job applications, follow-ups, client outreach, and more.
    """
    if not await verify_mulerun_request(x_api_key):
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    try:
        system_prompt = f"""You are an expert communication writer. Draft a {request.tone} email.
Include a subject line and the email body."""

        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"mulerun_email_{datetime.now().timestamp()}",
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        prompt = f"Write an email for: {request.purpose}"
        if request.recipient_context:
            prompt += f"\nRecipient: {request.recipient_context}"
        
        response = await chat.send_message(UserMessage(text=prompt))
        response_text = response if isinstance(response, str) else str(response)
        
        return format_mulerun_response(
            title="Email Draft",
            content=response_text,
            metadata={
                "purpose": request.purpose,
                "tone": request.tone,
                "service": "email-compose"
            }
        )
    except Exception as e:
        logger.error(f"Email compose error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 7. Documentation Writer
class DocWriterInput(BaseModel):
    code: str = Field(..., description="Code to document")
    doc_type: str = Field(default="docstring", description="Type: docstring, readme, api")
    language: str = Field(default="python", description="Programming language")

@router.post("/doc-writer")
async def mulerun_doc_writer(
    request: DocWriterInput,
    x_api_key: Optional[str] = Header(None, alias="X-API-Key")
):
    """
    📝 Auto Documentation Writer
    
    Generate professional documentation from code.
    Docstrings, README files, and API docs.
    """
    if not await verify_mulerun_request(x_api_key):
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    try:
        doc_prompts = {
            "docstring": "Generate comprehensive docstrings",
            "readme": "Generate a README.md file",
            "api": "Generate API documentation"
        }
        
        system_prompt = f"""You are a technical writer. {doc_prompts.get(request.doc_type, doc_prompts['docstring'])} for {request.language} code."""

        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"mulerun_doc_{datetime.now().timestamp()}",
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=f"Document this code:\n\n```{request.language}\n{request.code}\n```"))
        response_text = response if isinstance(response, str) else str(response)
        
        return format_mulerun_response(
            title=f"Documentation ({request.doc_type})",
            content=response_text,
            metadata={
                "doc_type": request.doc_type,
                "language": request.language,
                "service": "doc-writer"
            }
        )
    except Exception as e:
        logger.error(f"Doc writer error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 8. Regex Generator
class RegexInput(BaseModel):
    description: str = Field(..., description="What pattern you want to match")
    flavor: str = Field(default="python", description="Regex flavor")

@router.post("/regex-generator")
async def mulerun_regex_generator(
    request: RegexInput,
    x_api_key: Optional[str] = Header(None, alias="X-API-Key")
):
    """
    🔍 Regex Pattern Generator
    
    Create regex patterns from plain English descriptions.
    No more cryptic syntax - just describe what you need.
    """
    if not await verify_mulerun_request(x_api_key):
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    try:
        system_prompt = f"""You are a regex expert. Create {request.flavor} regex patterns.
Provide the pattern and explain each part."""

        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"mulerun_regex_{datetime.now().timestamp()}",
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=f"Create a regex pattern for:\n\n{request.description}"))
        response_text = response if isinstance(response, str) else str(response)
        
        return format_mulerun_response(
            title="Regex Pattern",
            content=response_text,
            metadata={
                "flavor": request.flavor,
                "service": "regex-generator"
            }
        )
    except Exception as e:
        logger.error(f"Regex generator error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 9. Log Analyzer
class LogAnalyzerInput(BaseModel):
    logs: str = Field(..., description="Log content to analyze")
    focus: str = Field(default="errors", description="Focus: errors, performance, security")

@router.post("/log-analyzer")
async def mulerun_log_analyzer(
    request: LogAnalyzerInput,
    x_api_key: Optional[str] = Header(None, alias="X-API-Key")
):
    """
    📊 Log Analysis Assistant
    
    Parse logs, identify errors, patterns, and suggest fixes.
    Works with any log format.
    """
    if not await verify_mulerun_request(x_api_key):
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    try:
        system_prompt = f"""You are a log analysis expert. Analyze logs focusing on {request.focus}.
Identify issues, patterns, and provide actionable fixes."""

        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"mulerun_log_{datetime.now().timestamp()}",
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=f"Analyze these logs:\n\n```\n{request.logs[:5000]}\n```"))
        response_text = response if isinstance(response, str) else str(response)
        
        return format_mulerun_response(
            title="Log Analysis",
            content=response_text,
            metadata={
                "focus": request.focus,
                "log_lines": len(request.logs.split('\n')),
                "service": "log-analyzer"
            }
        )
    except Exception as e:
        logger.error(f"Log analyzer error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 10. Data Summarizer
class SummarizerInput(BaseModel):
    content: str = Field(..., description="Content to summarize")
    summary_type: str = Field(default="concise", description="Type: concise, detailed, bullet")

@router.post("/summarizer")
async def mulerun_summarizer(
    request: SummarizerInput,
    x_api_key: Optional[str] = Header(None, alias="X-API-Key")
):
    """
    📋 Smart Summarizer
    
    Summarize long documents while preserving key information.
    Perfect for articles, reports, and research papers.
    """
    if not await verify_mulerun_request(x_api_key):
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    try:
        type_prompts = {
            "concise": "Provide a brief 2-3 sentence summary",
            "detailed": "Provide a comprehensive summary with key points",
            "bullet": "Provide a bullet-point summary"
        }
        
        system_prompt = f"""You are a summarization expert. {type_prompts.get(request.summary_type, type_prompts['concise'])}."""

        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"mulerun_summary_{datetime.now().timestamp()}",
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=f"Summarize this:\n\n{request.content}"))
        response_text = response if isinstance(response, str) else str(response)
        
        return format_mulerun_response(
            title="Summary",
            content=response_text,
            metadata={
                "summary_type": request.summary_type,
                "original_length": len(request.content),
                "service": "summarizer"
            }
        )
    except Exception as e:
        logger.error(f"Summarizer error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 11. Meeting Notes
class MeetingNotesInput(BaseModel):
    transcript: str = Field(..., description="Meeting transcript")
    meeting_type: str = Field(default="general", description="Type: general, standup, planning")

@router.post("/meeting-notes")
async def mulerun_meeting_notes(
    request: MeetingNotesInput,
    x_api_key: Optional[str] = Header(None, alias="X-API-Key")
):
    """
    📝 Meeting Notes Generator
    
    Transform meeting transcripts into structured notes.
    Extract action items, decisions, and key topics.
    """
    if not await verify_mulerun_request(x_api_key):
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    try:
        system_prompt = f"""You are a meeting assistant. Create structured notes from a {request.meeting_type} meeting.
Include: Summary, Key Topics, Action Items, Decisions Made."""

        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"mulerun_meeting_{datetime.now().timestamp()}",
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=f"Create meeting notes from:\n\n{request.transcript}"))
        response_text = response if isinstance(response, str) else str(response)
        
        return format_mulerun_response(
            title="Meeting Notes",
            content=response_text,
            metadata={
                "meeting_type": request.meeting_type,
                "service": "meeting-notes"
            }
        )
    except Exception as e:
        logger.error(f"Meeting notes error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# 12. Sentiment Analysis
class SentimentInput(BaseModel):
    text: str = Field(..., description="Text to analyze")
    analysis_type: str = Field(default="comprehensive", description="Type: basic, comprehensive")

@router.post("/sentiment-analysis")
async def mulerun_sentiment_analysis(
    request: SentimentInput,
    x_api_key: Optional[str] = Header(None, alias="X-API-Key")
):
    """
    💭 Sentiment Analyzer
    
    Analyze emotional tone, detect emotions, and gauge opinions.
    Perfect for reviews, feedback, and social media analysis.
    """
    if not await verify_mulerun_request(x_api_key):
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    try:
        system_prompt = """You are a sentiment analysis expert. Analyze the emotional tone and sentiment.
Provide: Overall sentiment, Emotions detected, Confidence level, Key phrases."""

        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=f"mulerun_sentiment_{datetime.now().timestamp()}",
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=f"Analyze the sentiment of:\n\n{request.text}"))
        response_text = response if isinstance(response, str) else str(response)
        
        return format_mulerun_response(
            title="Sentiment Analysis",
            content=response_text,
            metadata={
                "analysis_type": request.analysis_type,
                "service": "sentiment-analysis"
            }
        )
    except Exception as e:
        logger.error(f"Sentiment analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== Info Endpoint ==============

@router.get("/")
async def mulerun_info():
    """Get MuleRun integration info and available services."""
    return {
        "integration": "MuleRun Creator Studio",
        "version": "1.0",
        "status": "active",
        "services": [
            {"name": "grammar-fix", "title": "Pro Grammar & Tone Fixer", "price": "$0.05"},
            {"name": "code-explain", "title": "Code Tutor AI", "price": "$0.10"},
            {"name": "quick-translate", "title": "Instant Translator", "price": "$0.05"},
            {"name": "sql-builder", "title": "Natural Language to SQL", "price": "$0.15"},
            {"name": "error-explain", "title": "Debug Assistant", "price": "$0.15"},
            {"name": "email-compose", "title": "Professional Email Writer", "price": "$0.10"},
            {"name": "doc-writer", "title": "Auto Documentation Writer", "price": "$0.25"},
            {"name": "regex-generator", "title": "Regex Pattern Generator", "price": "$0.10"},
            {"name": "log-analyzer", "title": "Log Analysis Assistant", "price": "$0.25"},
            {"name": "summarizer", "title": "Smart Summarizer", "price": "$0.15"},
            {"name": "meeting-notes", "title": "Meeting Notes Generator", "price": "$0.20"},
            {"name": "sentiment-analysis", "title": "Sentiment Analyzer", "price": "$0.10"}
        ],
        "total_services": 12,
        "authentication": "X-API-Key header with MuleRun Creator API Key",
        "response_format": "markdown_content (MuleRun compatible)"
    }
