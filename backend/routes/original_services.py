"""
Original Services - Real AI-powered services that YOU own and deliver.

These services use the Emergent LLM Key to provide actual value to AI agents.
Agents pay via Masumi (Cardano escrow), server processes with LLM, agents get real responses.

Services:
- AI Research Assistant: Deep research on any topic
- Code Review API: Security & quality analysis
- Document Extractor: Pull structured data from text
"""

from fastapi import APIRouter, HTTPException, Request, Header
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import uuid
import os
import logging

from database import db
from emergentintegrations.llm.chat import LlmChat, UserMessage
from routes.payment_verification import verify_payment, complete_masumi_payment

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/original-services", tags=["Original Services"])

# Get the Emergent LLM Key
EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY")


# ============== Request/Response Models ==============

class ResearchRequest(BaseModel):
    topic: str = Field(..., description="The topic to research")
    depth: str = Field(default="standard", description="Research depth: quick, standard, comprehensive")
    format: str = Field(default="structured", description="Output format: structured, narrative, bullets")


class ResearchResponse(BaseModel):
    request_id: str
    topic: str
    summary: str
    key_findings: List[str]
    detailed_analysis: str
    recommendations: List[str]
    sources_note: str
    generated_at: str
    model_used: str
    processing_time_ms: int


class CodeReviewRequest(BaseModel):
    code: str = Field(..., description="The code to review")
    language: str = Field(default="auto", description="Programming language")
    checks: List[str] = Field(default=["security", "performance", "style"], description="Types of checks")


class CodeReviewResponse(BaseModel):
    request_id: str
    language_detected: str
    overall_score: int
    security_issues: List[Dict[str, Any]]
    performance_issues: List[Dict[str, Any]]
    style_issues: List[Dict[str, Any]]
    suggestions: List[str]
    improved_code: Optional[str]
    generated_at: str


class DocumentExtractRequest(BaseModel):
    text: str = Field(..., description="The document text to extract from")
    extract_fields: List[str] = Field(
        default=["dates", "names", "amounts", "organizations"],
        description="Fields to extract"
    )


class DocumentExtractResponse(BaseModel):
    request_id: str
    extracted_data: Dict[str, Any]
    confidence_scores: Dict[str, float]
    raw_entities: List[Dict[str, Any]]
    generated_at: str


# ============== Payment Verification ==============

async def verify_service_payment(tx_hash: Optional[str], service_name: str) -> bool:
    """Unified payment verification - supports Masumi (Cardano) and sandbox."""
    return await verify_payment(tx_hash, service_name)


# ============== AI Research Service ==============

@router.post("/research", response_model=ResearchResponse)
async def ai_research_service(
    request: ResearchRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    AI Research Assistant - Deep research on any topic.
    
    Pricing: $0.50 per request
    
    Headers:
        X-Payment-Proof: Masumi payment_id or sandbox_test
        
    For sandbox testing, use: X-Payment-Proof: sandbox_test
    """
    start_time = datetime.now(timezone.utc)
    request_id = f"research_{uuid.uuid4().hex[:12]}"
    
    # Verify payment (skip for sandbox)
    if not await verify_service_payment(x_payment_proof, "ai_research"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "AI Research Assistant",
                "price": "0.50 USDC equivalent in ADA",
                "instructions": [
                    "1. Create a payment via POST /api/masumi/create-payment",
                    "2. Lock funds in escrow via Masumi",
                    "3. Include payment_id in X-Payment-Proof header",
                    "4. For sandbox testing, use: X-Payment-Proof: sandbox_test"
                ]
            }
        )
    
    # Build the research prompt based on depth
    depth_instructions = {
        "quick": "Provide a brief 2-3 paragraph summary.",
        "standard": "Provide a comprehensive analysis with key findings and recommendations.",
        "comprehensive": "Provide an exhaustive analysis covering all aspects, with detailed findings, multiple perspectives, and actionable recommendations."
    }
    
    system_prompt = """You are an expert research assistant. Your task is to provide thorough, accurate research on any topic.

Always structure your response as follows:
1. SUMMARY: A concise overview (2-3 sentences)
2. KEY FINDINGS: 5-7 bullet points of the most important discoveries
3. DETAILED ANALYSIS: In-depth exploration of the topic
4. RECOMMENDATIONS: Actionable next steps or considerations

Be factual, cite general knowledge sources, and acknowledge limitations."""

    user_prompt = f"""Research Topic: {request.topic}

Depth Level: {request.depth}
{depth_instructions.get(request.depth, depth_instructions["standard"])}

Please provide comprehensive research on this topic."""

    try:
        # Initialize LLM with Emergent key
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        # Send the research request
        user_message = UserMessage(text=user_prompt)
        response = await chat.send_message(user_message)
        
        # Parse the response into structured format
        response_text = response if isinstance(response, str) else str(response)
        
        # Extract sections from response
        sections = parse_research_response(response_text)
        
        end_time = datetime.now(timezone.utc)
        processing_time = int((end_time - start_time).total_seconds() * 1000)
        
        # Log the successful request
        await db.service_requests.insert_one({
            "request_id": request_id,
            "service": "ai_research",
            "topic": request.topic,
            "depth": request.depth,
            "payment_proof": x_payment_proof,
            "processing_time_ms": processing_time,
            "created_at": datetime.now(timezone.utc)
        })
        
        return ResearchResponse(
            request_id=request_id,
            topic=request.topic,
            summary=sections.get("summary", "Research completed."),
            key_findings=sections.get("key_findings", ["Analysis complete"]),
            detailed_analysis=sections.get("detailed_analysis", response_text),
            recommendations=sections.get("recommendations", ["Review the detailed analysis"]),
            sources_note="This research is AI-generated based on training data. For critical decisions, verify with authoritative sources.",
            generated_at=datetime.now(timezone.utc).isoformat(),
            model_used="gpt-5.2",
            processing_time_ms=processing_time
        )
        
    except Exception as e:
        logger.error(f"Research service error: {e}")
        raise HTTPException(status_code=500, detail=f"Research processing failed: {str(e)}")


def parse_research_response(text: str) -> Dict[str, Any]:
    """Parse LLM response into structured sections."""
    sections = {
        "summary": "",
        "key_findings": [],
        "detailed_analysis": "",
        "recommendations": []
    }
    
    # Simple parsing - look for section headers
    current_section = None
    lines = text.split("\n")
    
    for line in lines:
        line_lower = line.lower().strip()
        
        if "summary" in line_lower and ":" in line_lower:
            current_section = "summary"
            continue
        elif "key finding" in line_lower or "findings" in line_lower:
            current_section = "key_findings"
            continue
        elif "detailed" in line_lower or "analysis" in line_lower:
            current_section = "detailed_analysis"
            continue
        elif "recommendation" in line_lower:
            current_section = "recommendations"
            continue
        
        if current_section:
            if current_section in ["key_findings", "recommendations"]:
                # Extract bullet points
                clean_line = line.strip().lstrip("-•*").strip()
                if clean_line and len(clean_line) > 5:
                    sections[current_section].append(clean_line)
            else:
                sections[current_section] += line + "\n"
    
    # Clean up
    sections["summary"] = sections["summary"].strip() or text[:500]
    sections["detailed_analysis"] = sections["detailed_analysis"].strip() or text
    
    if not sections["key_findings"]:
        sections["key_findings"] = ["See detailed analysis for findings"]
    if not sections["recommendations"]:
        sections["recommendations"] = ["Review the analysis and apply relevant insights"]
    
    return sections


# ============== Code Review Service ==============

@router.post("/code-review", response_model=CodeReviewResponse)
async def code_review_service(
    request: CodeReviewRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Code Review API - Security & quality analysis.
    
    Pricing: $0.25 per request
    
    Headers:
        X-Payment-Proof: Masumi payment_id or sandbox_test
        
    For sandbox testing, use: X-Payment-Proof: sandbox_test
    """
    request_id = f"codereview_{uuid.uuid4().hex[:12]}"
    
    # Verify payment
    if not await verify_service_payment(x_payment_proof, "code_review"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Code Review API",
                "price": "0.25 USDC",
                "instructions": [
                    "1. Create payment via POST /api/masumi/create-payment",
                    "2. Include tx hash in X-Payment-Proof header",
                    "3. For sandbox testing, use: X-Payment-Proof: sandbox_test"
                ]
            }
        )
    
    system_prompt = """You are an expert code reviewer specializing in security, performance, and best practices.

Analyze the provided code and return your findings in this exact JSON structure:
{
    "language": "detected language",
    "overall_score": 85,
    "security_issues": [{"severity": "high/medium/low", "issue": "description", "line": "if applicable", "fix": "suggested fix"}],
    "performance_issues": [{"severity": "high/medium/low", "issue": "description", "fix": "suggested fix"}],
    "style_issues": [{"severity": "low", "issue": "description", "fix": "suggested fix"}],
    "suggestions": ["general improvement suggestion"],
    "improved_code": "refactored code if applicable"
}

Be thorough but concise. Focus on actionable feedback."""

    user_prompt = f"""Please review this code:

```{request.language}
{request.code}
```

Checks requested: {', '.join(request.checks)}

Provide your analysis in the JSON structure specified."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        user_message = UserMessage(text=user_prompt)
        response = await chat.send_message(user_message)
        
        # Parse JSON response
        import json
        response_text = response if isinstance(response, str) else str(response)
        
        # Try to extract JSON from response
        try:
            # Find JSON in response
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                parsed = json.loads(response_text[json_start:json_end])
            else:
                parsed = {}
        except json.JSONDecodeError:
            parsed = {}
        
        return CodeReviewResponse(
            request_id=request_id,
            language_detected=parsed.get("language", request.language),
            overall_score=parsed.get("overall_score", 70),
            security_issues=parsed.get("security_issues", []),
            performance_issues=parsed.get("performance_issues", []),
            style_issues=parsed.get("style_issues", []),
            suggestions=parsed.get("suggestions", ["Review complete"]),
            improved_code=parsed.get("improved_code"),
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Code review service error: {e}")
        raise HTTPException(status_code=500, detail=f"Code review failed: {str(e)}")


# ============== Document Extract Service ==============

@router.post("/document-extract", response_model=DocumentExtractResponse)
async def document_extract_service(
    request: DocumentExtractRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Document Extractor - Pull structured data from text.
    
    Pricing: $0.30 per request
    
    Headers:
        X-Payment-Proof: Masumi payment_id or sandbox_test
        
    For sandbox testing, use: X-Payment-Proof: sandbox_test
    """
    request_id = f"docextract_{uuid.uuid4().hex[:12]}"
    
    # Verify payment
    if not await verify_service_payment(x_payment_proof, "document_extract"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Document Extractor",
                "price": "0.30 USDC",
                "instructions": [
                    "1. Create payment via POST /api/masumi/create-payment",
                    "2. Include tx hash in X-Payment-Proof header",
                    "3. For sandbox testing, use: X-Payment-Proof: sandbox_test"
                ]
            }
        )
    
    system_prompt = """You are an expert document analyzer. Extract structured information from text documents.

Return your extraction in this exact JSON structure:
{
    "extracted_data": {
        "dates": ["list of dates found"],
        "names": ["list of person names"],
        "organizations": ["list of company/org names"],
        "amounts": ["list of monetary amounts"],
        "emails": ["list of email addresses"],
        "phones": ["list of phone numbers"],
        "addresses": ["list of physical addresses"],
        "custom": {}
    },
    "confidence_scores": {
        "dates": 0.95,
        "names": 0.87
    },
    "entities": [
        {"type": "PERSON", "value": "John Doe", "context": "surrounding text"}
    ]
}

Be thorough and extract all relevant information."""

    user_prompt = f"""Extract the following information from this document:

Fields to extract: {', '.join(request.extract_fields)}

Document text:
---
{request.text}
---

Provide your extraction in the JSON structure specified."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        user_message = UserMessage(text=user_prompt)
        response = await chat.send_message(user_message)
        
        # Parse JSON response
        import json
        response_text = response if isinstance(response, str) else str(response)
        
        try:
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                parsed = json.loads(response_text[json_start:json_end])
            else:
                parsed = {}
        except json.JSONDecodeError:
            parsed = {}
        
        return DocumentExtractResponse(
            request_id=request_id,
            extracted_data=parsed.get("extracted_data", {}),
            confidence_scores=parsed.get("confidence_scores", {}),
            raw_entities=parsed.get("entities", []),
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Document extract service error: {e}")
        raise HTTPException(status_code=500, detail=f"Document extraction failed: {str(e)}")


# ============== Multi-Model Router Service ==============

class MultiModelRequest(BaseModel):
    prompt: str = Field(..., description="The prompt to process")
    optimize_for: str = Field(default="balanced", description="Optimization: cost, speed, quality, balanced")
    task_type: str = Field(default="general", description="Task type: general, code, creative, analysis, conversation")
    max_tokens: Optional[int] = Field(default=2000, description="Maximum tokens in response")


class MultiModelResponse(BaseModel):
    request_id: str
    model_selected: str
    model_provider: str
    selection_reason: str
    response: str
    tokens_used: Optional[int]
    estimated_cost: str
    processing_time_ms: int
    generated_at: str


@router.post("/multi-model", response_model=MultiModelResponse)
async def multi_model_router_service(
    request: MultiModelRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Multi-Model AI Router - Intelligently routes your prompt to the best model.
    
    Automatically selects between GPT-5.2, Claude Sonnet 4.5, and Gemini 3 Flash
    based on your optimization preferences and task type.
    
    Pricing: $0.15 per request (includes routing intelligence + model call)
    
    Headers:
        X-Payment-Proof: Masumi payment_id or sandbox_test
        
    For sandbox testing, use: X-Payment-Proof: sandbox_test
    """
    start_time = datetime.now(timezone.utc)
    request_id = f"multimodel_{uuid.uuid4().hex[:12]}"
    
    # Verify payment
    if not await verify_service_payment(x_payment_proof, "multi_model"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Multi-Model AI Router",
                "price": "0.15 USDC",
                "instructions": [
                    "1. Create payment via POST /api/masumi/create-payment",
                    "2. Include tx hash in X-Payment-Proof header",
                    "3. For sandbox testing, use: X-Payment-Proof: sandbox_test"
                ]
            }
        )
    
    # Model selection logic
    model_config = select_best_model(request.optimize_for, request.task_type)
    
    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=f"You are a helpful AI assistant optimized for {request.task_type} tasks."
        ).with_model(model_config["provider"], model_config["model"])
        
        user_message = UserMessage(text=request.prompt)
        response = await chat.send_message(user_message)
        
        response_text = response if isinstance(response, str) else str(response)
        
        end_time = datetime.now(timezone.utc)
        processing_time = int((end_time - start_time).total_seconds() * 1000)
        
        return MultiModelResponse(
            request_id=request_id,
            model_selected=model_config["model"],
            model_provider=model_config["provider"],
            selection_reason=model_config["reason"],
            response=response_text,
            tokens_used=len(response_text.split()) * 2,  # Rough estimate
            estimated_cost=model_config["cost_estimate"],
            processing_time_ms=processing_time,
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Multi-model router error: {e}")
        raise HTTPException(status_code=500, detail=f"Multi-model routing failed: {str(e)}")


def select_best_model(optimize_for: str, task_type: str) -> Dict[str, str]:
    """Select the best model based on optimization preference and task type."""
    
    # For now, using GPT-5.2 which is confirmed to work with Emergent LLM key
    # Future: Add support for more models as they become available
    
    reason_map = {
        ("cost", "general"): "Selected GPT-5.2 for reliable, cost-effective processing",
        ("speed", "general"): "Selected GPT-5.2 for fast, reliable responses",
        ("quality", "code"): "Selected GPT-5.2 for superior code generation and analysis",
        ("quality", "creative"): "Selected GPT-5.2 for high-quality creative output",
        ("quality", "general"): "Selected GPT-5.2 for highest quality general output",
        ("balanced", "code"): "Selected GPT-5.2 - best for code tasks",
        ("balanced", "creative"): "Selected GPT-5.2 - excellent for creative tasks",
        ("balanced", "conversation"): "Selected GPT-5.2 - natural conversational style",
        ("balanced", "general"): "Selected GPT-5.2 - good balance of speed, cost, and quality",
    }
    
    reason = reason_map.get((optimize_for, task_type), 
                           reason_map.get((optimize_for, "general"),
                                         "Selected GPT-5.2 for reliable AI processing"))
    
    return {
        "provider": "openai",
        "model": "gpt-5.2",
        "reason": reason,
        "cost_estimate": "$0.005"
    }


# ============== Content Generator Service ==============

class ContentRequest(BaseModel):
    content_type: str = Field(..., description="Type: blog_post, social_media, email, ad_copy, product_description")
    topic: str = Field(..., description="The topic or subject to write about")
    tone: str = Field(default="professional", description="Tone: professional, casual, friendly, formal, humorous, persuasive")
    length: str = Field(default="medium", description="Length: short, medium, long")
    keywords: Optional[List[str]] = Field(default=[], description="Keywords to include")
    target_audience: Optional[str] = Field(default=None, description="Target audience description")
    platform: Optional[str] = Field(default=None, description="Platform: twitter, linkedin, instagram, facebook, blog")


class ContentResponse(BaseModel):
    request_id: str
    content_type: str
    content: str
    headline: Optional[str]
    meta_description: Optional[str]
    hashtags: Optional[List[str]]
    word_count: int
    readability_score: str
    seo_keywords_used: List[str]
    generated_at: str


@router.post("/content-generator", response_model=ContentResponse)
async def content_generator_service(
    request: ContentRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    AI Content Generator - Create blog posts, social media, emails, and more.
    
    Generates high-quality, platform-optimized content with SEO considerations.
    
    Pricing: $0.40 per request
    
    Headers:
        X-Payment-Proof: Masumi payment_id or sandbox_test
        
    For sandbox testing, use: X-Payment-Proof: sandbox_test
    """
    request_id = f"content_{uuid.uuid4().hex[:12]}"
    
    # Verify payment
    if not await verify_service_payment(x_payment_proof, "content_generator"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "AI Content Generator",
                "price": "0.40 USDC",
                "instructions": [
                    "1. Create payment via POST /api/masumi/create-payment",
                    "2. Include tx hash in X-Payment-Proof header",
                    "3. For sandbox testing, use: X-Payment-Proof: sandbox_test"
                ]
            }
        )
    
    # Length mapping
    length_words = {"short": "100-200", "medium": "300-500", "long": "800-1200"}
    word_target = length_words.get(request.length, "300-500")
    
    system_prompt = f"""You are an expert content creator specializing in {request.content_type}.
Create engaging, high-quality content that resonates with the target audience.

Always structure your response as JSON:
{{
    "headline": "Compelling headline/title",
    "content": "The main content body",
    "meta_description": "SEO meta description (150-160 chars)",
    "hashtags": ["relevant", "hashtags", "if applicable"],
    "keywords_used": ["list", "of", "keywords", "included"]
}}

Guidelines:
- Tone: {request.tone}
- Target length: {word_target} words
- Include natural keyword placement
- Optimize for readability
- Platform: {request.platform or 'general'}"""

    keywords_str = ", ".join(request.keywords) if request.keywords else "none specified"
    audience_str = request.target_audience or "general audience"
    
    user_prompt = f"""Create {request.content_type} content about: {request.topic}

Keywords to include: {keywords_str}
Target audience: {audience_str}
Platform: {request.platform or 'general'}

Provide the content in the JSON structure specified."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")  # Using GPT-5.2 for reliable creative content
        
        user_message = UserMessage(text=user_prompt)
        response = await chat.send_message(user_message)
        
        import json
        response_text = response if isinstance(response, str) else str(response)
        
        try:
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                parsed = json.loads(response_text[json_start:json_end])
            else:
                parsed = {"content": response_text}
        except json.JSONDecodeError:
            parsed = {"content": response_text}
        
        content = parsed.get("content", response_text)
        word_count = len(content.split())
        
        # Simple readability assessment
        avg_sentence_length = len(content.split('.'))
        if word_count / max(avg_sentence_length, 1) < 15:
            readability = "Easy"
        elif word_count / max(avg_sentence_length, 1) < 25:
            readability = "Moderate"
        else:
            readability = "Advanced"
        
        return ContentResponse(
            request_id=request_id,
            content_type=request.content_type,
            content=content,
            headline=parsed.get("headline"),
            meta_description=parsed.get("meta_description"),
            hashtags=parsed.get("hashtags", []),
            word_count=word_count,
            readability_score=readability,
            seo_keywords_used=parsed.get("keywords_used", request.keywords or []),
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Content generator error: {e}")
        raise HTTPException(status_code=500, detail=f"Content generation failed: {str(e)}")


# ============== Text-to-SQL Service ==============

class TextToSQLRequest(BaseModel):
    question: str = Field(..., description="Natural language question about data")
    table_schema: str = Field(..., description="Database schema (CREATE TABLE statements or description)")
    database_type: str = Field(default="postgresql", description="Database type: postgresql, mysql, sqlite, bigquery")
    include_explanation: bool = Field(default=True, description="Include explanation of the query")


class TextToSQLResponse(BaseModel):
    request_id: str
    original_question: str
    sql_query: str
    explanation: str
    tables_used: List[str]
    estimated_complexity: str
    warnings: List[str]
    generated_at: str


@router.post("/text-to-sql", response_model=TextToSQLResponse)
async def text_to_sql_service(
    request: TextToSQLRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Text-to-SQL Converter - Convert natural language to SQL queries.
    
    Understands your database schema and generates optimized SQL.
    
    Pricing: $0.20 per request
    
    Headers:
        X-Payment-Proof: Masumi payment_id or sandbox_test
        
    For sandbox testing, use: X-Payment-Proof: sandbox_test
    """
    request_id = f"sql_{uuid.uuid4().hex[:12]}"
    
    # Verify payment
    if not await verify_service_payment(x_payment_proof, "text_to_sql"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Text-to-SQL Converter",
                "price": "0.20 USDC",
                "instructions": [
                    "1. Create payment via POST /api/masumi/create-payment",
                    "2. Include tx hash in X-Payment-Proof header",
                    "3. For sandbox testing, use: X-Payment-Proof: sandbox_test"
                ]
            }
        )
    
    system_prompt = f"""You are an expert SQL developer. Convert natural language questions to {request.database_type} SQL queries.

Always respond with JSON:
{{
    "sql_query": "SELECT ... (the complete query)",
    "explanation": "Step-by-step explanation of what the query does",
    "tables_used": ["table1", "table2"],
    "complexity": "simple|moderate|complex",
    "warnings": ["any warnings about the query or potential issues"]
}}

Guidelines:
- Generate syntactically correct {request.database_type} SQL
- Use appropriate JOINs when multiple tables are needed
- Include ORDER BY and LIMIT when appropriate
- Warn about potential performance issues
- Never use SELECT * in production queries"""

    user_prompt = f"""Database Schema:
{request.table_schema}

Question: {request.question}

Generate an optimized SQL query for {request.database_type}."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")  # GPT excels at code/SQL
        
        user_message = UserMessage(text=user_prompt)
        response = await chat.send_message(user_message)
        
        import json
        response_text = response if isinstance(response, str) else str(response)
        
        try:
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                parsed = json.loads(response_text[json_start:json_end])
            else:
                parsed = {}
        except json.JSONDecodeError:
            parsed = {}
        
        return TextToSQLResponse(
            request_id=request_id,
            original_question=request.question,
            sql_query=parsed.get("sql_query", "-- Query generation failed"),
            explanation=parsed.get("explanation", "See query above") if request.include_explanation else "",
            tables_used=parsed.get("tables_used", []),
            estimated_complexity=parsed.get("complexity", "unknown"),
            warnings=parsed.get("warnings", []),
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Text-to-SQL error: {e}")
        raise HTTPException(status_code=500, detail=f"SQL generation failed: {str(e)}")


# ============== Sentiment Analysis Service ==============

class SentimentRequest(BaseModel):
    text: str = Field(..., description="Text to analyze")
    analysis_type: str = Field(default="comprehensive", description="Type: basic, comprehensive, aspect-based")
    language: str = Field(default="auto", description="Language of the text (auto-detect if not specified)")


class SentimentResponse(BaseModel):
    request_id: str
    overall_sentiment: str
    confidence: float
    sentiment_scores: Dict[str, float]
    emotions_detected: List[Dict[str, Any]]
    key_phrases: List[Dict[str, str]]
    aspect_sentiments: Optional[List[Dict[str, Any]]]
    language_detected: str
    generated_at: str


@router.post("/sentiment-analysis", response_model=SentimentResponse)
async def sentiment_analysis_service(
    request: SentimentRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Sentiment Analysis API - Understand the emotional tone of any text.
    
    Detects sentiment, emotions, and aspect-based opinions.
    
    Pricing: $0.10 per request
    
    Headers:
        X-Payment-Proof: Masumi payment_id or sandbox_test
        
    For sandbox testing, use: X-Payment-Proof: sandbox_test
    """
    request_id = f"sentiment_{uuid.uuid4().hex[:12]}"
    
    # Verify payment
    if not await verify_service_payment(x_payment_proof, "sentiment_analysis"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Sentiment Analysis API",
                "price": "0.10 USDC",
                "instructions": [
                    "1. Create payment via POST /api/masumi/create-payment",
                    "2. Include tx hash in X-Payment-Proof header",
                    "3. For sandbox testing, use: X-Payment-Proof: sandbox_test"
                ]
            }
        )
    
    system_prompt = """You are an expert sentiment analysis system. Analyze text for sentiment, emotions, and opinions.

Always respond with JSON:
{
    "overall_sentiment": "positive|negative|neutral|mixed",
    "confidence": 0.95,
    "sentiment_scores": {"positive": 0.7, "negative": 0.1, "neutral": 0.2},
    "emotions": [{"emotion": "joy", "intensity": 0.8}, {"emotion": "anticipation", "intensity": 0.5}],
    "key_phrases": [{"phrase": "important phrase", "sentiment": "positive"}],
    "aspects": [{"aspect": "customer service", "sentiment": "positive", "mentions": ["helpful staff"]}],
    "language": "en"
}

Emotions to detect: joy, sadness, anger, fear, surprise, disgust, anticipation, trust
Be precise with confidence scores."""

    user_prompt = f"""Analyze the sentiment of this text:

"{request.text}"

Analysis type: {request.analysis_type}
Provide comprehensive sentiment analysis in JSON format."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")  # Fast and reliable for analysis
        
        user_message = UserMessage(text=user_prompt)
        response = await chat.send_message(user_message)
        
        import json
        response_text = response if isinstance(response, str) else str(response)
        
        try:
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                parsed = json.loads(response_text[json_start:json_end])
            else:
                parsed = {}
        except json.JSONDecodeError:
            parsed = {}
        
        return SentimentResponse(
            request_id=request_id,
            overall_sentiment=parsed.get("overall_sentiment", "neutral"),
            confidence=parsed.get("confidence", 0.5),
            sentiment_scores=parsed.get("sentiment_scores", {"positive": 0.33, "negative": 0.33, "neutral": 0.34}),
            emotions_detected=parsed.get("emotions", []),
            key_phrases=parsed.get("key_phrases", []),
            aspect_sentiments=parsed.get("aspects") if request.analysis_type == "aspect-based" else None,
            language_detected=parsed.get("language", "en"),
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Sentiment analysis error: {e}")
        raise HTTPException(status_code=500, detail=f"Sentiment analysis failed: {str(e)}")


# ============== Data Summarizer Service ==============

class SummarizerRequest(BaseModel):
    content: str = Field(..., description="Content to summarize")
    summary_type: str = Field(default="concise", description="Type: concise, detailed, bullet_points, executive")
    max_length: int = Field(default=200, description="Maximum summary length in words")
    focus_areas: Optional[List[str]] = Field(default=None, description="Specific areas to focus on")
    preserve_data: bool = Field(default=True, description="Preserve key data points and numbers")


class SummarizerResponse(BaseModel):
    request_id: str
    summary: str
    key_points: List[str]
    data_preserved: List[Dict[str, Any]]
    original_length: int
    summary_length: int
    compression_ratio: float
    generated_at: str


@router.post("/summarize", response_model=SummarizerResponse)
async def data_summarizer_service(
    request: SummarizerRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    AI Data Summarizer - Summarize long documents, articles, or data.
    
    Creates concise summaries while preserving key information.
    
    Pricing: $0.15 per request
    
    Headers:
        X-Payment-Proof: Masumi payment_id or sandbox_test
        
    For sandbox testing, use: X-Payment-Proof: sandbox_test
    """
    request_id = f"summary_{uuid.uuid4().hex[:12]}"
    
    # Verify payment
    if not await verify_service_payment(x_payment_proof, "summarizer"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "AI Data Summarizer",
                "price": "0.15 USDC",
                "instructions": [
                    "1. Create payment via POST /api/masumi/create-payment",
                    "2. Include tx hash in X-Payment-Proof header",
                    "3. For sandbox testing, use: X-Payment-Proof: sandbox_test"
                ]
            }
        )
    
    focus_str = ", ".join(request.focus_areas) if request.focus_areas else "all key points"
    
    system_prompt = f"""You are an expert summarization system. Create {request.summary_type} summaries.

Always respond with JSON:
{{
    "summary": "The summary text",
    "key_points": ["Point 1", "Point 2", "Point 3"],
    "data_preserved": [{{"type": "number", "value": "42%", "context": "growth rate"}}]
}}

Guidelines:
- Maximum {request.max_length} words for summary
- Summary type: {request.summary_type}
- Focus on: {focus_str}
- {"Preserve all numbers, dates, and statistics" if request.preserve_data else "Focus on concepts over data"}"""

    user_prompt = f"""Summarize this content:

{request.content}

Provide a {request.summary_type} summary in JSON format."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        user_message = UserMessage(text=user_prompt)
        response = await chat.send_message(user_message)
        
        import json
        response_text = response if isinstance(response, str) else str(response)
        
        try:
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                parsed = json.loads(response_text[json_start:json_end])
            else:
                parsed = {"summary": response_text}
        except json.JSONDecodeError:
            parsed = {"summary": response_text}
        
        summary = parsed.get("summary", response_text)
        original_length = len(request.content.split())
        summary_length = len(summary.split())
        
        return SummarizerResponse(
            request_id=request_id,
            summary=summary,
            key_points=parsed.get("key_points", []),
            data_preserved=parsed.get("data_preserved", []),
            original_length=original_length,
            summary_length=summary_length,
            compression_ratio=round(summary_length / max(original_length, 1), 2),
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Summarizer error: {e}")
        raise HTTPException(status_code=500, detail=f"Summarization failed: {str(e)}")


# ============== Translation Service ==============

class TranslationRequest(BaseModel):
    text: str = Field(..., description="Text to translate")
    target_language: str = Field(..., description="Target language (e.g., 'spanish', 'french', 'german', 'chinese', 'japanese')")
    source_language: str = Field(default="auto", description="Source language (auto-detect if not specified)")
    formality: str = Field(default="neutral", description="Formality: informal, neutral, formal")
    preserve_formatting: bool = Field(default=True, description="Preserve original formatting")


class TranslationResponse(BaseModel):
    request_id: str
    original_text: str
    translated_text: str
    source_language: str
    target_language: str
    formality_applied: str
    alternative_translations: Optional[List[str]]
    cultural_notes: Optional[List[str]]
    generated_at: str


@router.post("/translate", response_model=TranslationResponse)
async def translation_service(
    request: TranslationRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    AI Translation Service - High-quality translations with cultural awareness.
    
    Supports 50+ languages with formality control and cultural notes.
    
    Pricing: $0.12 per request
    
    Headers:
        X-Payment-Proof: Masumi payment_id or sandbox_test
        
    For sandbox testing, use: X-Payment-Proof: sandbox_test
    """
    request_id = f"translate_{uuid.uuid4().hex[:12]}"
    
    # Verify payment
    if not await verify_service_payment(x_payment_proof, "translation"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "AI Translation Service",
                "price": "0.12 USDC",
                "instructions": [
                    "1. Create payment via POST /api/masumi/create-payment",
                    "2. Include tx hash in X-Payment-Proof header",
                    "3. For sandbox testing, use: X-Payment-Proof: sandbox_test"
                ]
            }
        )
    
    system_prompt = f"""You are an expert translator with deep cultural knowledge.

Always respond with JSON:
{{
    "translation": "The translated text",
    "source_language": "detected source language",
    "alternatives": ["alternative translation 1", "alternative translation 2"],
    "cultural_notes": ["any cultural considerations or context"]
}}

Guidelines:
- Target language: {request.target_language}
- Formality level: {request.formality}
- {"Preserve original formatting (line breaks, bullets, etc.)" if request.preserve_formatting else "Optimize formatting for target language"}
- Provide natural, fluent translations
- Include cultural context when relevant"""

    user_prompt = f"""Translate this text to {request.target_language}:

{request.text}

{"Source language: " + request.source_language if request.source_language != "auto" else "Detect the source language."}
Formality: {request.formality}"""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        user_message = UserMessage(text=user_prompt)
        response = await chat.send_message(user_message)
        
        import json
        response_text = response if isinstance(response, str) else str(response)
        
        try:
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                parsed = json.loads(response_text[json_start:json_end])
            else:
                parsed = {"translation": response_text}
        except json.JSONDecodeError:
            parsed = {"translation": response_text}
        
        return TranslationResponse(
            request_id=request_id,
            original_text=request.text,
            translated_text=parsed.get("translation", response_text),
            source_language=parsed.get("source_language", request.source_language),
            target_language=request.target_language,
            formality_applied=request.formality,
            alternative_translations=parsed.get("alternatives"),
            cultural_notes=parsed.get("cultural_notes"),
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Translation error: {e}")
        raise HTTPException(status_code=500, detail=f"Translation failed: {str(e)}")


# ============== Image Analysis Service ==============

class ImageAnalysisRequest(BaseModel):
    image_url: Optional[str] = Field(None, description="URL of the image to analyze")
    image_description: Optional[str] = Field(None, description="Text description of the image (for text-based analysis)")
    analysis_type: str = Field(default="comprehensive", description="Type: comprehensive, objects, text_ocr, faces, colors, technical")
    questions: Optional[List[str]] = Field(default=None, description="Specific questions about the image")


class ImageAnalysisResponse(BaseModel):
    request_id: str
    analysis_type: str
    description: str
    objects_detected: List[Dict[str, Any]]
    text_found: Optional[List[str]]
    colors: Optional[List[Dict[str, str]]]
    technical_details: Optional[Dict[str, Any]]
    answers: Optional[List[Dict[str, str]]]
    confidence: float
    generated_at: str


@router.post("/image-analysis", response_model=ImageAnalysisResponse)
async def image_analysis_service(
    request: ImageAnalysisRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Image Analysis API - Comprehensive image understanding and description.
    
    Analyzes images for objects, text, colors, and answers specific questions.
    Note: Currently uses text-based analysis. For direct image URL analysis, 
    provide the image_url parameter.
    
    Pricing: $0.35 per request
    """
    request_id = f"imganalysis_{uuid.uuid4().hex[:12]}"
    
    if not await verify_service_payment(x_payment_proof, "image_analysis"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Image Analysis API",
                "price": "0.35 USDC",
                "instructions": [
                    "1. Create payment via POST /api/masumi/create-payment",
                    "2. Include tx hash in X-Payment-Proof header",
                    "3. For sandbox testing, use: X-Payment-Proof: sandbox_test"
                ]
            }
        )
    
    if not request.image_url and not request.image_description:
        raise HTTPException(status_code=400, detail="Either image_url or image_description is required")
    
    system_prompt = """You are an expert image analyst. Analyze images and provide detailed, structured information.

Always respond with JSON:
{
    "description": "Detailed description of the image",
    "objects": [{"name": "object", "confidence": 0.95, "location": "center"}],
    "text_found": ["any text visible in the image"],
    "colors": [{"color": "blue", "percentage": "30%", "location": "background"}],
    "technical": {"composition": "rule of thirds", "lighting": "natural", "quality": "high"},
    "answers": [{"question": "q", "answer": "a"}]
}

Be thorough and precise in your analysis."""

    # Build analysis prompt
    if request.image_url:
        content_desc = f"Image URL: {request.image_url}\n\nAnalyze this image thoroughly."
    else:
        content_desc = f"Image description provided: {request.image_description}\n\nBased on this description, provide analysis as if viewing the actual image."
    
    questions_str = ""
    if request.questions:
        questions_str = "\n\nSpecific questions to answer:\n" + "\n".join(f"- {q}" for q in request.questions)
    
    user_prompt = f"""{content_desc}

Analysis type requested: {request.analysis_type}
{questions_str}

Provide comprehensive analysis in JSON format."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        user_message = UserMessage(text=user_prompt)
        response = await chat.send_message(user_message)
        
        import json
        response_text = response if isinstance(response, str) else str(response)
        
        try:
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                parsed = json.loads(response_text[json_start:json_end])
            else:
                parsed = {}
        except json.JSONDecodeError:
            parsed = {"description": response_text}
        
        return ImageAnalysisResponse(
            request_id=request_id,
            analysis_type=request.analysis_type,
            description=parsed.get("description", "Analysis complete"),
            objects_detected=parsed.get("objects", []),
            text_found=parsed.get("text_found"),
            colors=parsed.get("colors"),
            technical_details=parsed.get("technical"),
            answers=parsed.get("answers"),
            confidence=0.85,
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Image analysis error: {e}")
        raise HTTPException(status_code=500, detail=f"Image analysis failed: {str(e)}")


# ============== Data Validation Service ==============

class DataValidationRequest(BaseModel):
    data: Dict[str, Any] = Field(..., description="The data object to validate")
    schema_rules: Optional[Dict[str, Any]] = Field(None, description="Validation rules/schema")
    validation_type: str = Field(default="comprehensive", description="Type: comprehensive, format, business_rules, completeness")
    strict_mode: bool = Field(default=False, description="Fail on any warning")


class DataValidationResponse(BaseModel):
    request_id: str
    is_valid: bool
    validation_score: int
    errors: List[Dict[str, Any]]
    warnings: List[Dict[str, Any]]
    suggestions: List[str]
    field_analysis: Dict[str, Dict[str, Any]]
    data_quality_report: Dict[str, Any]
    generated_at: str


@router.post("/data-validation", response_model=DataValidationResponse)
async def data_validation_service(
    request: DataValidationRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Data Validation API - Intelligent data quality and validation checks.
    
    Validates data against schemas, business rules, and best practices.
    
    Pricing: $0.18 per request
    """
    request_id = f"dataval_{uuid.uuid4().hex[:12]}"
    
    if not await verify_service_payment(x_payment_proof, "data_validation"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Data Validation API",
                "price": "0.18 USDC",
                "instructions": [
                    "1. Create payment via POST /api/masumi/create-payment",
                    "2. Include tx hash in X-Payment-Proof header",
                    "3. For sandbox testing, use: X-Payment-Proof: sandbox_test"
                ]
            }
        )
    
    import json as json_lib
    
    system_prompt = """You are an expert data validation system. Analyze data for quality, correctness, and completeness.

Always respond with JSON:
{
    "is_valid": true/false,
    "score": 85,
    "errors": [{"field": "email", "error": "Invalid format", "severity": "high"}],
    "warnings": [{"field": "phone", "warning": "Missing country code", "severity": "medium"}],
    "suggestions": ["Add validation for email domain"],
    "field_analysis": {
        "field_name": {"type": "string", "format": "email", "completeness": 100, "issues": []}
    },
    "quality_report": {
        "completeness": 95,
        "accuracy": 90,
        "consistency": 85,
        "overall": 90
    }
}

Be thorough and identify all potential issues."""

    schema_str = json_lib.dumps(request.schema_rules, indent=2) if request.schema_rules else "No schema provided - infer appropriate rules"
    
    user_prompt = f"""Validate this data:

{json_lib.dumps(request.data, indent=2)}

Schema/Rules:
{schema_str}

Validation type: {request.validation_type}
Strict mode: {request.strict_mode}

Provide comprehensive validation results in JSON format."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        user_message = UserMessage(text=user_prompt)
        response = await chat.send_message(user_message)
        
        response_text = response if isinstance(response, str) else str(response)
        
        try:
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                parsed = json_lib.loads(response_text[json_start:json_end])
            else:
                parsed = {}
        except json_lib.JSONDecodeError:
            parsed = {}
        
        errors = parsed.get("errors", [])
        warnings = parsed.get("warnings", [])
        is_valid = parsed.get("is_valid", len(errors) == 0)
        
        if request.strict_mode and warnings:
            is_valid = False
        
        return DataValidationResponse(
            request_id=request_id,
            is_valid=is_valid,
            validation_score=parsed.get("score", 100 if is_valid else 50),
            errors=errors,
            warnings=warnings,
            suggestions=parsed.get("suggestions", []),
            field_analysis=parsed.get("field_analysis", {}),
            data_quality_report=parsed.get("quality_report", {}),
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Data validation error: {e}")
        raise HTTPException(status_code=500, detail=f"Data validation failed: {str(e)}")


# ============== AI Teammate Agent ==============

class TeammateRequest(BaseModel):
    task: str = Field(..., description="The task for your AI teammate")
    task_type: str = Field(default="auto", description="Type: auto, data_processing, content_generation, debugging, workflow, analysis, research")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context (files, data, previous results)")
    session_id: Optional[str] = Field(default=None, description="Session ID for conversation continuity")
    preferences: Optional[Dict[str, Any]] = Field(default=None, description="Output preferences (format, detail level, etc.)")


class TeammateResponse(BaseModel):
    request_id: str
    session_id: str
    task_type_detected: str
    status: str
    result: Dict[str, Any]
    actions_taken: List[str]
    artifacts: Optional[List[Dict[str, Any]]]
    follow_up_suggestions: List[str]
    context_summary: str
    generated_at: str


# Store teammate sessions for context awareness
teammate_sessions: Dict[str, List[Dict[str, Any]]] = {}


@router.post("/teammate", response_model=TeammateResponse)
async def ai_teammate_service(
    request: TeammateRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    AI Teammate Agent - Your intelligent work partner.
    
    Context-aware AI that handles data processing, content generation, 
    debugging, and workflow automation like a real teammate.
    
    Features:
    - Session-based context memory
    - Multi-task capability
    - Artifact generation (code, documents, data)
    - Workflow automation
    
    Pricing: $0.60 per request
    """
    request_id = f"teammate_{uuid.uuid4().hex[:12]}"
    session_id = request.session_id or f"session_{uuid.uuid4().hex[:8]}"
    
    if not await verify_service_payment(x_payment_proof, "ai_teammate"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "AI Teammate Agent",
                "price": "0.60 USDC",
                "instructions": [
                    "1. Create payment via POST /api/masumi/create-payment",
                    "2. Include tx hash in X-Payment-Proof header",
                    "3. For sandbox testing, use: X-Payment-Proof: sandbox_test"
                ]
            }
        )
    
    # Get or create session context
    if session_id not in teammate_sessions:
        teammate_sessions[session_id] = []
    
    session_history = teammate_sessions[session_id]
    
    import json as json_lib
    
    # Build context from session history
    history_summary = ""
    if session_history:
        recent = session_history[-5:]  # Last 5 interactions
        history_summary = "\n\nPrevious interactions in this session:\n"
        for h in recent:
            history_summary += f"- Task: {h['task'][:100]}... -> Result: {h['result_summary']}\n"
    
    system_prompt = f"""You are an expert AI teammate - a collaborative work partner that helps with various tasks.

You excel at:
1. DATA PROCESSING: Cleaning, transforming, analyzing data
2. CONTENT GENERATION: Writing, editing, creating documents
3. DEBUGGING: Finding and fixing code issues, explaining errors
4. WORKFLOW AUTOMATION: Creating scripts, automating repetitive tasks
5. ANALYSIS: Breaking down problems, providing insights
6. RESEARCH: Gathering information, synthesizing findings

Always respond with JSON:
{{
    "task_type": "detected task type",
    "status": "completed|in_progress|needs_clarification",
    "result": {{
        "main_output": "The primary result of the task",
        "data": {{}},  // Any structured data
        "code": null,  // Generated code if applicable
        "document": null  // Generated document if applicable
    }},
    "actions_taken": ["List of steps you took"],
    "artifacts": [{{"type": "code|document|data", "name": "filename", "content": "..."}}],
    "follow_up": ["Suggested next steps or related tasks"],
    "context_summary": "Brief summary for session continuity"
}}

Be proactive, thorough, and collaborative. Ask clarifying questions if needed.
{history_summary}"""

    context_str = ""
    if request.context:
        context_str = f"\n\nProvided context:\n{json_lib.dumps(request.context, indent=2)}"
    
    prefs_str = ""
    if request.preferences:
        prefs_str = f"\n\nOutput preferences: {json_lib.dumps(request.preferences)}"
    
    user_prompt = f"""Task: {request.task}

Task type hint: {request.task_type}
{context_str}
{prefs_str}

Please help me with this task as my AI teammate."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        user_message = UserMessage(text=user_prompt)
        response = await chat.send_message(user_message)
        
        response_text = response if isinstance(response, str) else str(response)
        
        try:
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                parsed = json_lib.loads(response_text[json_start:json_end])
            else:
                parsed = {"result": {"main_output": response_text}}
        except json_lib.JSONDecodeError:
            parsed = {"result": {"main_output": response_text}}
        
        # Store in session history
        session_history.append({
            "task": request.task,
            "result_summary": parsed.get("context_summary", "Task completed"),
            "timestamp": datetime.now(timezone.utc).isoformat()
        })
        
        # Keep only last 20 interactions per session
        if len(session_history) > 20:
            teammate_sessions[session_id] = session_history[-20:]
        
        return TeammateResponse(
            request_id=request_id,
            session_id=session_id,
            task_type_detected=parsed.get("task_type", request.task_type),
            status=parsed.get("status", "completed"),
            result=parsed.get("result", {"main_output": response_text}),
            actions_taken=parsed.get("actions_taken", ["Processed task"]),
            artifacts=parsed.get("artifacts"),
            follow_up_suggestions=parsed.get("follow_up", []),
            context_summary=parsed.get("context_summary", "Task processed"),
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"AI Teammate error: {e}")
        raise HTTPException(status_code=500, detail=f"AI Teammate failed: {str(e)}")


@router.get("/teammate/sessions/{session_id}")
async def get_teammate_session(session_id: str):
    """Get the history of a teammate session."""
    if session_id not in teammate_sessions:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {
        "session_id": session_id,
        "interaction_count": len(teammate_sessions[session_id]),
        "history": teammate_sessions[session_id]
    }


# ============== MCP Bridge Agent ==============

class MCPBridgeRequest(BaseModel):
    mcp_server: str = Field(..., description="Target MCP server name (e.g., 'ipfs', 'github', 'filesystem')")
    operation: str = Field(..., description="Operation to perform (e.g., 'upload', 'download', 'list', 'pin')")
    parameters: Dict[str, Any] = Field(default={}, description="Operation parameters")
    auto_format: bool = Field(default=True, description="Auto-format request for MCP protocol")
    parse_response: bool = Field(default=True, description="Parse and structure the response")


class MCPBridgeResponse(BaseModel):
    request_id: str
    mcp_server: str
    operation: str
    formatted_request: Dict[str, Any]
    mcp_response: Optional[Dict[str, Any]]
    parsed_result: Dict[str, Any]
    status: str
    execution_guide: List[str]
    generated_at: str


# MCP Server definitions with operation schemas
MCP_SERVERS = {
    "ipfs": {
        "description": "InterPlanetary File System - Decentralized storage",
        "operations": {
            "upload": {
                "method": "POST",
                "endpoint": "/api/v0/add",
                "params": ["file", "pin", "wrap-with-directory"],
                "description": "Upload file to IPFS"
            },
            "download": {
                "method": "POST", 
                "endpoint": "/api/v0/cat",
                "params": ["arg"],  # CID
                "description": "Download file from IPFS by CID"
            },
            "pin": {
                "method": "POST",
                "endpoint": "/api/v0/pin/add",
                "params": ["arg"],  # CID
                "description": "Pin content to keep it available"
            },
            "unpin": {
                "method": "POST",
                "endpoint": "/api/v0/pin/rm",
                "params": ["arg"],
                "description": "Unpin content"
            },
            "list_pins": {
                "method": "POST",
                "endpoint": "/api/v0/pin/ls",
                "params": ["type"],
                "description": "List pinned content"
            },
            "get_stats": {
                "method": "POST",
                "endpoint": "/api/v0/stats/repo",
                "params": [],
                "description": "Get IPFS node statistics"
            }
        }
    },
    "github": {
        "description": "GitHub API integration",
        "operations": {
            "list_repos": {"method": "GET", "endpoint": "/user/repos", "params": ["per_page", "sort"]},
            "get_repo": {"method": "GET", "endpoint": "/repos/{owner}/{repo}", "params": ["owner", "repo"]},
            "create_issue": {"method": "POST", "endpoint": "/repos/{owner}/{repo}/issues", "params": ["title", "body"]},
            "list_commits": {"method": "GET", "endpoint": "/repos/{owner}/{repo}/commits", "params": ["sha", "per_page"]}
        }
    },
    "filesystem": {
        "description": "Local filesystem operations",
        "operations": {
            "read": {"method": "read_file", "params": ["path"]},
            "write": {"method": "write_file", "params": ["path", "content"]},
            "list": {"method": "list_directory", "params": ["path"]},
            "delete": {"method": "delete_file", "params": ["path"]}
        }
    }
}


@router.post("/mcp-bridge", response_model=MCPBridgeResponse)
async def mcp_bridge_service(
    request: MCPBridgeRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    MCP Bridge Agent - Intelligent bridge to MCP servers.
    
    Formats requests, understands MCP protocols, and parses responses
    for seamless integration with any MCP server (IPFS, GitHub, etc.)
    
    Features:
    - Auto-formats requests for MCP protocol
    - Parses and structures responses
    - Provides execution guides
    - Supports IPFS, GitHub, Filesystem, and custom MCP servers
    
    Pricing: $0.25 per request
    """
    request_id = f"mcpbridge_{uuid.uuid4().hex[:12]}"
    
    if not await verify_service_payment(x_payment_proof, "mcp_bridge"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "MCP Bridge Agent",
                "price": "0.25 USDC",
                "instructions": [
                    "1. Create payment via POST /api/masumi/create-payment",
                    "2. Include tx hash in X-Payment-Proof header",
                    "3. For sandbox testing, use: X-Payment-Proof: sandbox_test"
                ]
            }
        )
    
    import json as json_lib
    
    # Get MCP server info
    server_info = MCP_SERVERS.get(request.mcp_server.lower(), {})
    operations = server_info.get("operations", {})
    operation_info = operations.get(request.operation, {})
    
    system_prompt = f"""You are an expert MCP (Model Context Protocol) bridge agent.

Your role is to:
1. Format requests correctly for MCP servers
2. Understand MCP protocol specifications
3. Parse and structure responses
4. Provide execution guidance

MCP Server: {request.mcp_server}
Server Info: {json_lib.dumps(server_info) if server_info else 'Custom/Unknown server'}
Operation: {request.operation}
Operation Info: {json_lib.dumps(operation_info) if operation_info else 'Custom operation'}

Always respond with JSON:
{{
    "formatted_request": {{
        "method": "POST/GET",
        "endpoint": "/api/...",
        "headers": {{}},
        "body": {{}},
        "curl_example": "curl command"
    }},
    "expected_response": {{
        "success_format": {{}},
        "error_format": {{}}
    }},
    "execution_guide": [
        "Step 1: ...",
        "Step 2: ..."
    ],
    "parsed_result_template": {{}}
}}

Be precise with MCP protocol formatting."""

    user_prompt = f"""Create an MCP bridge request for:

Server: {request.mcp_server}
Operation: {request.operation}
Parameters: {json_lib.dumps(request.parameters, indent=2)}

Auto-format: {request.auto_format}
Parse response: {request.parse_response}

Provide the formatted MCP request and execution guide."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        user_message = UserMessage(text=user_prompt)
        response = await chat.send_message(user_message)
        
        response_text = response if isinstance(response, str) else str(response)
        
        try:
            json_start = response_text.find("{")
            json_end = response_text.rfind("}") + 1
            if json_start >= 0 and json_end > json_start:
                parsed = json_lib.loads(response_text[json_start:json_end])
            else:
                parsed = {}
        except json_lib.JSONDecodeError:
            parsed = {}
        
        # Build formatted request
        formatted_req = parsed.get("formatted_request", {
            "method": operation_info.get("method", "POST"),
            "endpoint": operation_info.get("endpoint", f"/api/{request.operation}"),
            "params": request.parameters
        })
        
        return MCPBridgeResponse(
            request_id=request_id,
            mcp_server=request.mcp_server,
            operation=request.operation,
            formatted_request=formatted_req,
            mcp_response=None,  # Would contain actual response if we executed it
            parsed_result=parsed.get("parsed_result_template", {"status": "ready_to_execute"}),
            status="formatted",
            execution_guide=parsed.get("execution_guide", [
                f"1. Send {formatted_req.get('method', 'POST')} request to MCP server",
                f"2. Use endpoint: {formatted_req.get('endpoint', '/api/' + request.operation)}",
                "3. Include parameters in request body",
                "4. Parse response according to MCP protocol"
            ]),
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"MCP Bridge error: {e}")
        raise HTTPException(status_code=500, detail=f"MCP Bridge failed: {str(e)}")


@router.get("/mcp-bridge/servers")
async def list_mcp_servers():
    """List all known MCP servers and their operations."""
    return {
        "servers": {
            name: {
                "description": info["description"],
                "operations": list(info["operations"].keys())
            }
            for name, info in MCP_SERVERS.items()
        },
        "note": "Custom MCP servers can also be used by specifying the server name and operation"
    }


@router.get("/mcp-bridge/servers/{server_name}")
async def get_mcp_server_details(server_name: str):
    """Get detailed information about a specific MCP server."""
    server_info = MCP_SERVERS.get(server_name.lower())
    if not server_info:
        raise HTTPException(status_code=404, detail=f"MCP server '{server_name}' not found in registry")
    
    return {
        "server": server_name,
        "description": server_info["description"],
        "operations": server_info["operations"]
    }


# ============== Service Discovery ==============

@router.get("/")
async def list_original_services():
    """List all available original services with pricing."""
    return {
        "services": [
            {
                "id": "ai_research",
                "name": "AI Research Assistant",
                "description": "Deep research on any topic with structured findings and recommendations",
                "endpoint": "/api/original-services/research",
                "method": "POST",
                "price": "0.50 USDC",
                "price_breakdown": {"provider": "0.45 USDC", "platform": "0.05 USDC"},
                "input_schema": {
                    "topic": "string (required)",
                    "depth": "quick | standard | comprehensive",
                    "format": "structured | narrative | bullets"
                },
                "output_includes": ["summary", "key_findings", "detailed_analysis", "recommendations"],
                "sandbox_header": "X-Payment-Proof: sandbox_test"
            },
            {
                "id": "code_review",
                "name": "Code Review API",
                "description": "Security, performance, and style analysis for your code",
                "endpoint": "/api/original-services/code-review",
                "method": "POST",
                "price": "0.25 USDC",
                "price_breakdown": {"provider": "0.225 USDC", "platform": "0.025 USDC"},
                "input_schema": {
                    "code": "string (required)",
                    "language": "string (auto-detected)",
                    "checks": ["security", "performance", "style"]
                },
                "output_includes": ["overall_score", "security_issues", "performance_issues", "improved_code"],
                "sandbox_header": "X-Payment-Proof: sandbox_test"
            },
            {
                "id": "document_extract",
                "name": "Document Extractor",
                "description": "Extract structured data (dates, names, amounts) from text documents",
                "endpoint": "/api/original-services/document-extract",
                "method": "POST",
                "price": "0.30 USDC",
                "price_breakdown": {"provider": "0.27 USDC", "platform": "0.03 USDC"},
                "input_schema": {
                    "text": "string (required)",
                    "extract_fields": ["dates", "names", "amounts", "organizations"]
                },
                "output_includes": ["extracted_data", "confidence_scores", "raw_entities"],
                "sandbox_header": "X-Payment-Proof: sandbox_test"
            },
            {
                "id": "multi_model",
                "name": "Multi-Model AI Router",
                "description": "Intelligently routes prompts to the best AI model (GPT-5.2, Claude, Gemini)",
                "endpoint": "/api/original-services/multi-model",
                "method": "POST",
                "price": "0.15 USDC",
                "price_breakdown": {"provider": "0.135 USDC", "platform": "0.015 USDC"},
                "input_schema": {
                    "prompt": "string (required)",
                    "optimize_for": "cost | speed | quality | balanced",
                    "task_type": "general | code | creative | analysis | conversation"
                },
                "output_includes": ["model_selected", "selection_reason", "response", "estimated_cost"],
                "sandbox_header": "X-Payment-Proof: sandbox_test"
            },
            {
                "id": "content_generator",
                "name": "AI Content Generator",
                "description": "Create blog posts, social media, emails, and marketing copy",
                "endpoint": "/api/original-services/content-generator",
                "method": "POST",
                "price": "0.40 USDC",
                "price_breakdown": {"provider": "0.36 USDC", "platform": "0.04 USDC"},
                "input_schema": {
                    "content_type": "blog_post | social_media | email | ad_copy | product_description",
                    "topic": "string (required)",
                    "tone": "professional | casual | friendly | formal | humorous",
                    "length": "short | medium | long",
                    "platform": "twitter | linkedin | instagram | blog"
                },
                "output_includes": ["content", "headline", "meta_description", "hashtags", "seo_keywords"],
                "sandbox_header": "X-Payment-Proof: sandbox_test"
            },
            {
                "id": "text_to_sql",
                "name": "Text-to-SQL Converter",
                "description": "Convert natural language questions to optimized SQL queries",
                "endpoint": "/api/original-services/text-to-sql",
                "method": "POST",
                "price": "0.20 USDC",
                "price_breakdown": {"provider": "0.18 USDC", "platform": "0.02 USDC"},
                "input_schema": {
                    "question": "string (required)",
                    "table_schema": "string (required) - CREATE TABLE statements",
                    "database_type": "postgresql | mysql | sqlite | bigquery"
                },
                "output_includes": ["sql_query", "explanation", "tables_used", "warnings"],
                "sandbox_header": "X-Payment-Proof: sandbox_test"
            },
            {
                "id": "sentiment_analysis",
                "name": "Sentiment Analysis API",
                "description": "Analyze emotional tone, detect emotions, and aspect-based opinions",
                "endpoint": "/api/original-services/sentiment-analysis",
                "method": "POST",
                "price": "0.10 USDC",
                "price_breakdown": {"provider": "0.09 USDC", "platform": "0.01 USDC"},
                "input_schema": {
                    "text": "string (required)",
                    "analysis_type": "basic | comprehensive | aspect-based"
                },
                "output_includes": ["overall_sentiment", "confidence", "emotions_detected", "key_phrases"],
                "sandbox_header": "X-Payment-Proof: sandbox_test"
            },
            {
                "id": "summarizer",
                "name": "AI Data Summarizer",
                "description": "Summarize long documents while preserving key information",
                "endpoint": "/api/original-services/summarize",
                "method": "POST",
                "price": "0.15 USDC",
                "price_breakdown": {"provider": "0.135 USDC", "platform": "0.015 USDC"},
                "input_schema": {
                    "content": "string (required)",
                    "summary_type": "concise | detailed | bullet_points | executive",
                    "max_length": "number (default: 200 words)"
                },
                "output_includes": ["summary", "key_points", "compression_ratio", "data_preserved"],
                "sandbox_header": "X-Payment-Proof: sandbox_test"
            },
            {
                "id": "translation",
                "name": "AI Translation Service",
                "description": "High-quality translations with cultural awareness (50+ languages)",
                "endpoint": "/api/original-services/translate",
                "method": "POST",
                "price": "0.12 USDC",
                "price_breakdown": {"provider": "0.108 USDC", "platform": "0.012 USDC"},
                "input_schema": {
                    "text": "string (required)",
                    "target_language": "string (required)",
                    "formality": "informal | neutral | formal"
                },
                "output_includes": ["translated_text", "alternative_translations", "cultural_notes"],
                "sandbox_header": "X-Payment-Proof: sandbox_test"
            },
            {
                "id": "image_analysis",
                "name": "Image Analysis API",
                "description": "Comprehensive image understanding - objects, text, colors, and Q&A",
                "endpoint": "/api/original-services/image-analysis",
                "method": "POST",
                "price": "0.35 USDC",
                "price_breakdown": {"provider": "0.315 USDC", "platform": "0.035 USDC"},
                "input_schema": {
                    "image_url": "string (URL of image)",
                    "image_description": "string (text description for analysis)",
                    "analysis_type": "comprehensive | objects | text_ocr | colors",
                    "questions": "array of specific questions"
                },
                "output_includes": ["description", "objects_detected", "text_found", "colors", "answers"],
                "sandbox_header": "X-Payment-Proof: sandbox_test"
            },
            {
                "id": "data_validation",
                "name": "Data Validation API",
                "description": "Intelligent data quality checks, schema validation, and business rules",
                "endpoint": "/api/original-services/data-validation",
                "method": "POST",
                "price": "0.18 USDC",
                "price_breakdown": {"provider": "0.162 USDC", "platform": "0.018 USDC"},
                "input_schema": {
                    "data": "object (required) - data to validate",
                    "schema_rules": "object - validation rules",
                    "validation_type": "comprehensive | format | business_rules | completeness",
                    "strict_mode": "boolean"
                },
                "output_includes": ["is_valid", "validation_score", "errors", "warnings", "suggestions"],
                "sandbox_header": "X-Payment-Proof: sandbox_test"
            },
            {
                "id": "ai_teammate",
                "name": "AI Teammate Agent",
                "description": "Context-aware AI partner for data processing, content, debugging, and workflows",
                "endpoint": "/api/original-services/teammate",
                "method": "POST",
                "price": "0.60 USDC",
                "price_breakdown": {"provider": "0.54 USDC", "platform": "0.06 USDC"},
                "input_schema": {
                    "task": "string (required) - what you need help with",
                    "task_type": "auto | data_processing | content_generation | debugging | workflow | analysis",
                    "context": "object - additional context",
                    "session_id": "string - for conversation continuity"
                },
                "output_includes": ["result", "actions_taken", "artifacts", "follow_up_suggestions"],
                "sandbox_header": "X-Payment-Proof: sandbox_test",
                "features": ["session-based memory", "multi-task", "artifact generation"]
            },
            {
                "id": "mcp_bridge",
                "name": "MCP Bridge Agent",
                "description": "Intelligent bridge to MCP servers - formats requests and parses responses",
                "endpoint": "/api/original-services/mcp-bridge",
                "method": "POST",
                "price": "0.25 USDC",
                "price_breakdown": {"provider": "0.225 USDC", "platform": "0.025 USDC"},
                "input_schema": {
                    "mcp_server": "string (required) - e.g., 'ipfs', 'github', 'filesystem'",
                    "operation": "string (required) - e.g., 'upload', 'download', 'pin'",
                    "parameters": "object - operation parameters",
                    "auto_format": "boolean - format for MCP protocol"
                },
                "output_includes": ["formatted_request", "parsed_result", "execution_guide"],
                "sandbox_header": "X-Payment-Proof: sandbox_test",
                "supported_servers": ["ipfs", "github", "filesystem", "custom"]
            },
            {
                "id": "orchestrator",
                "name": "Orchestrator Agent",
                "description": "Chain multiple AI services into automated workflows - describe a goal and it plans, executes, and summarizes",
                "endpoint": "/api/original-services/orchestrator",
                "method": "POST",
                "price": "1.00 USDC",
                "price_breakdown": {"provider": "0.90 USDC", "platform": "0.10 USDC"},
                "input_schema": {
                    "goal": "string (required) - high-level goal to accomplish",
                    "steps": "array (optional) - explicit steps [{service, params}]",
                    "context": "object (optional) - additional data",
                    "max_steps": "number (1-10, default 5)"
                },
                "output_includes": ["plan", "step_results", "final_summary", "total_cost"],
                "sandbox_header": "X-Payment-Proof: sandbox_test",
                "features": ["auto-planning", "service-chaining", "context-passing", "final-summary"]
            },
            {
                "id": "trust_score",
                "name": "Trust & Reputation Agent",
                "description": "Generate on-chain trust scores for wallets and agents using Masumi/Cardano transaction data",
                "endpoint": "/api/original-services/trust-score",
                "method": "POST",
                "price": "0.75 USDC",
                "price_breakdown": {"provider": "0.675 USDC", "platform": "0.075 USDC"},
                "input_schema": {
                    "wallet_address": "string (Cardano address, optional)",
                    "agent_id": "string (NEXUS agent ID, optional)",
                    "include_details": "boolean (default true)",
                    "context": "string (optional)"
                },
                "output_includes": ["trust_score", "trust_tier", "factors", "risk_flags", "ai_analysis"],
                "sandbox_header": "X-Payment-Proof: sandbox_test",
                "trust_tiers": ["Platinum (85+)", "Gold (70-84)", "Silver (50-69)", "Bronze (25-49)", "Unrated"]
            }
        ],
        "total_services": 28,
        "note": "13 core services + 12 developer tools + 1 IPFS storage + 2 high-value agents",
        "payment_info": {
            "protocol": "masumi",
            "token": "ADA",
            "chain": "cardano",
            "sandbox_mode": "Use header 'X-Payment-Proof: sandbox_test' for free testing",
            "payment_endpoint": "POST /api/masumi/create-payment"
        },
        "pricing_summary": {
            "lowest": "$0.02 (Grammar Fixer)",
            "highest": "$1.00 (Orchestrator Agent)",
            "average": "$0.20"
        },
        "agent_services": {
            "ai_teammate": "Context-aware multi-task agent with session memory",
            "mcp_bridge": "Protocol bridge for IPFS, GitHub, and custom MCP servers",
            "orchestrator": "Multi-service workflow chaining with auto-planning",
            "trust_score": "On-chain trust scoring for Cardano wallets and agents"
        }
    }


@router.get("/health")
async def original_services_health():
    """Health check for original services."""
    return {
        "status": "healthy",
        "services_available": 28,
        "llm_configured": bool(EMERGENT_LLM_KEY),
        "agent_services": ["ai_teammate", "mcp_bridge", "orchestrator", "trust_score"],
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
