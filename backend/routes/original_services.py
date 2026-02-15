"""
Original Services - Real AI-powered services that YOU own and deliver.

These services use the Emergent LLM Key to provide actual value to AI agents.
Agents pay via x402, your server processes with LLM, agents get real responses.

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

async def verify_x402_payment(tx_hash: Optional[str], service_name: str) -> bool:
    """
    Verify x402 payment proof.
    In production, this checks the blockchain for the actual transaction.
    """
    if not tx_hash:
        return False
    
    # Check if this tx_hash was already used
    existing = await db.verified_payments.find_one({"tx_hash": tx_hash})
    if existing:
        logger.warning(f"Replay attack attempt: {tx_hash}")
        return False
    
    # For demo/sandbox: Accept any valid-looking tx hash
    # In production: Verify on-chain via block explorer API
    if tx_hash.startswith("0x") and len(tx_hash) == 66:
        # Record the payment
        await db.verified_payments.insert_one({
            "tx_hash": tx_hash,
            "service_name": service_name,
            "verified_at": datetime.now(timezone.utc),
            "status": "verified"
        })
        return True
    
    # For testing: Accept "sandbox_" prefixed tokens
    if tx_hash.startswith("sandbox_"):
        return True
    
    return False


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
        X-Payment-Proof: Transaction hash proving x402 payment
        
    For sandbox testing, use: X-Payment-Proof: sandbox_test
    """
    start_time = datetime.now(timezone.utc)
    request_id = f"research_{uuid.uuid4().hex[:12]}"
    
    # Verify payment (skip for sandbox)
    if not await verify_x402_payment(x_payment_proof, "ai_research"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "AI Research Assistant",
                "price": "0.50 USDC",
                "instructions": [
                    "1. Send 0.45 USDC to provider wallet",
                    "2. Send 0.05 USDC to platform wallet", 
                    "3. Include tx hash in X-Payment-Proof header",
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
        X-Payment-Proof: Transaction hash proving x402 payment
        
    For sandbox testing, use: X-Payment-Proof: sandbox_test
    """
    request_id = f"codereview_{uuid.uuid4().hex[:12]}"
    
    # Verify payment
    if not await verify_x402_payment(x_payment_proof, "code_review"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Code Review API",
                "price": "0.25 USDC",
                "instructions": [
                    "1. Send payment via x402",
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
        X-Payment-Proof: Transaction hash proving x402 payment
        
    For sandbox testing, use: X-Payment-Proof: sandbox_test
    """
    request_id = f"docextract_{uuid.uuid4().hex[:12]}"
    
    # Verify payment
    if not await verify_x402_payment(x_payment_proof, "document_extract"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Document Extractor",
                "price": "0.30 USDC",
                "instructions": [
                    "1. Send payment via x402",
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
        X-Payment-Proof: Transaction hash proving x402 payment
        
    For sandbox testing, use: X-Payment-Proof: sandbox_test
    """
    start_time = datetime.now(timezone.utc)
    request_id = f"multimodel_{uuid.uuid4().hex[:12]}"
    
    # Verify payment
    if not await verify_x402_payment(x_payment_proof, "multi_model"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Multi-Model AI Router",
                "price": "0.15 USDC",
                "instructions": [
                    "1. Send payment via x402",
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
    
    # Model capabilities matrix - using correct model identifiers
    models = {
        "gpt-5.2": {
            "provider": "openai",
            "model": "gpt-5.2",
            "strengths": ["code", "analysis", "general"],
            "cost": "high",
            "speed": "medium",
            "quality": "excellent"
        },
        "claude-sonnet": {
            "provider": "anthropic",
            "model": "claude-sonnet-4-20250514",
            "strengths": ["creative", "conversation", "analysis"],
            "cost": "medium",
            "speed": "fast",
            "quality": "excellent"
        },
        "gemini-flash": {
            "provider": "google",
            "model": "gemini-2.0-flash",
            "strengths": ["general", "speed", "conversation"],
            "cost": "low",
            "speed": "fastest",
            "quality": "good"
        }
    }
    
    # Selection logic
    if optimize_for == "cost":
        selected = "gemini-flash"
        reason = "Selected Gemini Flash for lowest cost while maintaining good quality"
    elif optimize_for == "speed":
        selected = "gemini-flash"
        reason = "Selected Gemini Flash for fastest response time"
    elif optimize_for == "quality":
        if task_type == "code":
            selected = "gpt-5.2"
            reason = "Selected GPT-5.2 for superior code generation and analysis"
        elif task_type == "creative":
            selected = "claude-sonnet"
            reason = "Selected Claude Sonnet for creative writing excellence"
        else:
            selected = "gpt-5.2"
            reason = "Selected GPT-5.2 for highest quality general output"
    else:  # balanced
        if task_type == "code":
            selected = "gpt-5.2"
            reason = "Selected GPT-5.2 - best for code tasks with balanced cost"
        elif task_type == "creative":
            selected = "claude-sonnet"
            reason = "Selected Claude Sonnet - excels at creative tasks"
        elif task_type == "conversation":
            selected = "claude-sonnet"
            reason = "Selected Claude Sonnet - natural conversational style"
        else:
            selected = "gemini-flash"
            reason = "Selected Gemini Flash - good balance of speed, cost, and quality"
    
    model_info = models[selected]
    cost_estimates = {"gpt-5.2": "$0.008", "claude-sonnet": "$0.005", "gemini-flash": "$0.002"}
    
    return {
        "provider": model_info["provider"],
        "model": model_info["model"],
        "reason": reason,
        "cost_estimate": cost_estimates.get(selected, "$0.005")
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
        X-Payment-Proof: Transaction hash proving x402 payment
        
    For sandbox testing, use: X-Payment-Proof: sandbox_test
    """
    request_id = f"content_{uuid.uuid4().hex[:12]}"
    
    # Verify payment
    if not await verify_x402_payment(x_payment_proof, "content_generator"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "AI Content Generator",
                "price": "0.40 USDC",
                "instructions": [
                    "1. Send payment via x402",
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
        ).with_model("anthropic", "claude-sonnet-4-20250514")  # Claude excels at creative content
        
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
        X-Payment-Proof: Transaction hash proving x402 payment
        
    For sandbox testing, use: X-Payment-Proof: sandbox_test
    """
    request_id = f"sql_{uuid.uuid4().hex[:12]}"
    
    # Verify payment
    if not await verify_x402_payment(x_payment_proof, "text_to_sql"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Text-to-SQL Converter",
                "price": "0.20 USDC",
                "instructions": [
                    "1. Send payment via x402",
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
        X-Payment-Proof: Transaction hash proving x402 payment
        
    For sandbox testing, use: X-Payment-Proof: sandbox_test
    """
    request_id = f"sentiment_{uuid.uuid4().hex[:12]}"
    
    # Verify payment
    if not await verify_x402_payment(x_payment_proof, "sentiment_analysis"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Sentiment Analysis API",
                "price": "0.10 USDC",
                "instructions": [
                    "1. Send payment via x402",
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
        ).with_model("google", "gemini-2.0-flash")  # Fast and cost-effective for analysis
        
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
        X-Payment-Proof: Transaction hash proving x402 payment
        
    For sandbox testing, use: X-Payment-Proof: sandbox_test
    """
    request_id = f"summary_{uuid.uuid4().hex[:12]}"
    
    # Verify payment
    if not await verify_x402_payment(x_payment_proof, "summarizer"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "AI Data Summarizer",
                "price": "0.15 USDC",
                "instructions": [
                    "1. Send payment via x402",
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
        ).with_model("google", "gemini-2.0-flash")
        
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
        X-Payment-Proof: Transaction hash proving x402 payment
        
    For sandbox testing, use: X-Payment-Proof: sandbox_test
    """
    request_id = f"translate_{uuid.uuid4().hex[:12]}"
    
    # Verify payment
    if not await verify_x402_payment(x_payment_proof, "translation"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "AI Translation Service",
                "price": "0.12 USDC",
                "instructions": [
                    "1. Send payment via x402",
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
            }
        ],
        "total_services": 9,
        "payment_info": {
            "protocol": "x402",
            "token": "USDC",
            "chain": "base",
            "sandbox_mode": "Use header 'X-Payment-Proof: sandbox_test' for free testing"
        },
        "pricing_summary": {
            "lowest": "$0.10 (Sentiment Analysis)",
            "highest": "$0.50 (AI Research)",
            "average": "$0.24"
        }
    }


@router.get("/health")
async def original_services_health():
    """Health check for original services."""
    return {
        "status": "healthy",
        "services_available": 9,
        "llm_configured": bool(EMERGENT_LLM_KEY),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
