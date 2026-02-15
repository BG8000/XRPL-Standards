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
                "price_breakdown": {
                    "provider": "0.45 USDC",
                    "platform": "0.05 USDC"
                },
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
                "price_breakdown": {
                    "provider": "0.225 USDC",
                    "platform": "0.025 USDC"
                },
                "input_schema": {
                    "code": "string (required)",
                    "language": "string (auto-detected if not provided)",
                    "checks": ["security", "performance", "style"]
                },
                "output_includes": ["overall_score", "security_issues", "performance_issues", "suggestions", "improved_code"],
                "sandbox_header": "X-Payment-Proof: sandbox_test"
            },
            {
                "id": "document_extract",
                "name": "Document Extractor",
                "description": "Extract structured data (dates, names, amounts, etc.) from text documents",
                "endpoint": "/api/original-services/document-extract",
                "method": "POST",
                "price": "0.30 USDC",
                "price_breakdown": {
                    "provider": "0.27 USDC",
                    "platform": "0.03 USDC"
                },
                "input_schema": {
                    "text": "string (required)",
                    "extract_fields": ["dates", "names", "amounts", "organizations"]
                },
                "output_includes": ["extracted_data", "confidence_scores", "raw_entities"],
                "sandbox_header": "X-Payment-Proof: sandbox_test"
            }
        ],
        "payment_info": {
            "protocol": "x402",
            "token": "USDC",
            "chain": "base",
            "sandbox_mode": "Use header 'X-Payment-Proof: sandbox_test' for free testing"
        }
    }


@router.get("/health")
async def original_services_health():
    """Health check for original services."""
    return {
        "status": "healthy",
        "services_available": 3,
        "llm_configured": bool(EMERGENT_LLM_KEY),
        "timestamp": datetime.now(timezone.utc).isoformat()
    }
