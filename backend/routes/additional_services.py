"""
Additional AI Services - Developer Tools & Utilities

12 new AI-powered services for developer productivity and data operations.
"""

from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
import uuid
import os
import logging
import re
import json

from database import db
from emergentintegrations.llm.chat import LlmChat, UserMessage
from routes.payment_verification import verify_payment, complete_masumi_payment

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/original-services", tags=["Original Services - Developer Tools"])

EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY")


# ============== Payment Verification ==============

async def verify_service_payment(tx_hash: Optional[str], service_name: str) -> bool:
    """Unified payment verification - supports Masumi (Cardano) and sandbox."""
    return await verify_payment(tx_hash, service_name)


# ============== 1. Email/Message Composer ==============

class EmailComposeRequest(BaseModel):
    purpose: str = Field(..., description="Purpose of the email (e.g., 'follow up on job interview', 'request meeting')")
    tone: str = Field(default="professional", description="Tone: professional, friendly, formal, casual")
    recipient_context: Optional[str] = Field(None, description="Who is the recipient (e.g., 'hiring manager', 'client')")
    key_points: Optional[List[str]] = Field(None, description="Key points to include")
    length: str = Field(default="medium", description="Length: short, medium, long")


class EmailComposeResponse(BaseModel):
    request_id: str
    subject: str
    body: str
    alternative_subjects: List[str]
    tone_used: str
    word_count: int
    generated_at: str


@router.post("/email-compose", response_model=EmailComposeResponse)
async def email_compose_service(
    request: EmailComposeRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Email/Message Composer - Draft professional communications.
    
    Pricing: $0.10 per request
    """
    request_id = f"email_{uuid.uuid4().hex[:12]}"
    
    if not await verify_service_payment(x_payment_proof, "email_compose"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Email/Message Composer",
                "price": "0.10 USDC",
                "sandbox": "X-Payment-Proof: sandbox_test",
                    "masumi": "Use payment_id from POST /api/masumi/create-payment as X-Payment-Proof"
            }
        )
    
    system_prompt = """You are an expert communication writer. Draft clear, effective emails and messages.

Output format:
SUBJECT: [email subject line]
---
BODY:
[email body]
---
ALT_SUBJECTS:
- [alternative subject 1]
- [alternative subject 2]
- [alternative subject 3]"""

    user_prompt = f"""Write an email with these requirements:
- Purpose: {request.purpose}
- Tone: {request.tone}
- Recipient: {request.recipient_context or 'Not specified'}
- Key points to include: {', '.join(request.key_points) if request.key_points else 'None specified'}
- Length: {request.length}

Provide a professional email with subject line and 3 alternative subject options."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=user_prompt))
        response_text = response if isinstance(response, str) else str(response)
        
        # Parse response
        subject = ""
        body = ""
        alt_subjects = []
        
        if "SUBJECT:" in response_text:
            parts = response_text.split("---")
            for part in parts:
                if "SUBJECT:" in part:
                    subject = part.replace("SUBJECT:", "").strip().split("\n")[0]
                elif "BODY:" in part:
                    body = part.replace("BODY:", "").strip()
                elif "ALT_SUBJECTS:" in part:
                    lines = part.replace("ALT_SUBJECTS:", "").strip().split("\n")
                    alt_subjects = [l.strip().lstrip("- ") for l in lines if l.strip()]
        else:
            body = response_text
            subject = request.purpose[:50]
        
        return EmailComposeResponse(
            request_id=request_id,
            subject=subject,
            body=body,
            alternative_subjects=alt_subjects[:3],
            tone_used=request.tone,
            word_count=len(body.split()),
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Email compose error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== 2. SQL Query Builder ==============

class SQLQueryRequest(BaseModel):
    natural_language: str = Field(..., description="What you want to query in plain English")
    table_schema: Optional[Dict[str, Any]] = Field(None, description="Table schema: {'table_name': ['col1', 'col2']}")
    database_type: str = Field(default="postgresql", description="Database: postgresql, mysql, sqlite, mssql")
    include_explanation: bool = Field(default=True)


class SQLQueryResponse(BaseModel):
    request_id: str
    sql_query: str
    explanation: str
    table_references: List[str]
    query_type: str
    warnings: List[str]
    generated_at: str


@router.post("/sql-builder", response_model=SQLQueryResponse)
async def sql_builder_service(
    request: SQLQueryRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    SQL Query Builder - Natural language to SQL.
    
    Pricing: $0.15 per request
    """
    request_id = f"sql_{uuid.uuid4().hex[:12]}"
    
    if not await verify_service_payment(x_payment_proof, "sql_builder"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "SQL Query Builder",
                "price": "0.15 USDC",
                "sandbox": "X-Payment-Proof: sandbox_test",
                    "masumi": "Use payment_id from POST /api/masumi/create-payment as X-Payment-Proof"
            }
        )
    
    system_prompt = f"""You are a SQL expert. Convert natural language to {request.database_type} SQL queries.

Output format:
SQL:
```sql
[your query here]
```

EXPLANATION:
[brief explanation]

QUERY_TYPE: [SELECT/INSERT/UPDATE/DELETE/CREATE/ALTER]

TABLES: [comma-separated list]

WARNINGS:
- [any warnings or considerations]"""

    schema_info = ""
    if request.table_schema:
        schema_info = f"\n\nAvailable schema:\n{json.dumps(request.table_schema, indent=2)}"

    user_prompt = f"""Convert this to {request.database_type} SQL:

"{request.natural_language}"
{schema_info}

Generate a safe, optimized query."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=user_prompt))
        response_text = response if isinstance(response, str) else str(response)
        
        # Parse response
        sql_query = ""
        explanation = ""
        query_type = "SELECT"
        tables = []
        warnings = []
        
        # Extract SQL
        sql_match = re.search(r'```sql\s*(.*?)\s*```', response_text, re.DOTALL)
        if sql_match:
            sql_query = sql_match.group(1).strip()
        
        # Extract other parts
        if "EXPLANATION:" in response_text:
            exp_match = re.search(r'EXPLANATION:\s*(.*?)(?=QUERY_TYPE:|TABLES:|WARNINGS:|$)', response_text, re.DOTALL)
            if exp_match:
                explanation = exp_match.group(1).strip()
        
        if "QUERY_TYPE:" in response_text:
            type_match = re.search(r'QUERY_TYPE:\s*(\w+)', response_text)
            if type_match:
                query_type = type_match.group(1).upper()
        
        if "TABLES:" in response_text:
            tables_match = re.search(r'TABLES:\s*(.*?)(?=WARNINGS:|$)', response_text, re.DOTALL)
            if tables_match:
                tables = [t.strip() for t in tables_match.group(1).split(",") if t.strip()]
        
        if "WARNINGS:" in response_text:
            warn_section = response_text.split("WARNINGS:")[-1]
            warnings = [w.strip().lstrip("- ") for w in warn_section.split("\n") if w.strip() and w.strip() != "-"]
        
        return SQLQueryResponse(
            request_id=request_id,
            sql_query=sql_query or response_text,
            explanation=explanation,
            table_references=tables,
            query_type=query_type,
            warnings=warnings[:5],
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"SQL builder error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== 3. Regex Generator ==============

class RegexRequest(BaseModel):
    description: str = Field(..., description="What pattern you want to match in plain English")
    test_strings: Optional[List[str]] = Field(None, description="Strings to test against")
    flavor: str = Field(default="python", description="Regex flavor: python, javascript, pcre")


class RegexResponse(BaseModel):
    request_id: str
    pattern: str
    explanation: str
    components: List[Dict[str, str]]
    test_results: List[Dict[str, Any]]
    common_variations: List[str]
    generated_at: str


@router.post("/regex-generator", response_model=RegexResponse)
async def regex_generator_service(
    request: RegexRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Regex Generator - Natural language to regex patterns.
    
    Pricing: $0.10 per request
    """
    request_id = f"regex_{uuid.uuid4().hex[:12]}"
    
    if not await verify_service_payment(x_payment_proof, "regex_generator"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Regex Generator",
                "price": "0.10 USDC",
                "sandbox": "X-Payment-Proof: sandbox_test",
                    "masumi": "Use payment_id from POST /api/masumi/create-payment as X-Payment-Proof"
            }
        )
    
    system_prompt = f"""You are a regex expert. Create {request.flavor} regular expressions from descriptions.

Output format:
PATTERN: [regex pattern]

EXPLANATION: [what the pattern does]

COMPONENTS:
- [part1]: [explanation]
- [part2]: [explanation]

VARIATIONS:
- [alternative pattern 1]
- [alternative pattern 2]"""

    test_info = ""
    if request.test_strings:
        test_info = f"\n\nTest these strings:\n" + "\n".join(f"- {s}" for s in request.test_strings)

    user_prompt = f"""Create a {request.flavor} regex pattern for:

"{request.description}"
{test_info}

Provide the pattern with explanation."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=user_prompt))
        response_text = response if isinstance(response, str) else str(response)
        
        # Parse response
        pattern = ""
        explanation = ""
        components = []
        variations = []
        
        if "PATTERN:" in response_text:
            pattern_match = re.search(r'PATTERN:\s*`?([^`\n]+)`?', response_text)
            if pattern_match:
                pattern = pattern_match.group(1).strip()
        
        if "EXPLANATION:" in response_text:
            exp_match = re.search(r'EXPLANATION:\s*(.*?)(?=COMPONENTS:|VARIATIONS:|$)', response_text, re.DOTALL)
            if exp_match:
                explanation = exp_match.group(1).strip()
        
        if "COMPONENTS:" in response_text:
            comp_section = re.search(r'COMPONENTS:\s*(.*?)(?=VARIATIONS:|$)', response_text, re.DOTALL)
            if comp_section:
                for line in comp_section.group(1).split("\n"):
                    if ":" in line and line.strip().startswith("-"):
                        parts = line.strip().lstrip("- ").split(":", 1)
                        if len(parts) == 2:
                            components.append({"part": parts[0].strip(), "meaning": parts[1].strip()})
        
        if "VARIATIONS:" in response_text:
            var_section = response_text.split("VARIATIONS:")[-1]
            variations = [v.strip().lstrip("- ").strip("`") for v in var_section.split("\n") if v.strip() and v.strip() != "-"]
        
        # Test the pattern
        test_results = []
        if pattern and request.test_strings:
            try:
                compiled = re.compile(pattern)
                for test_str in request.test_strings[:5]:
                    match = compiled.search(test_str)
                    test_results.append({
                        "input": test_str,
                        "matches": bool(match),
                        "match_value": match.group() if match else None
                    })
            except:
                pass
        
        return RegexResponse(
            request_id=request_id,
            pattern=pattern or "Pattern generation failed",
            explanation=explanation,
            components=components,
            test_results=test_results,
            common_variations=variations[:3],
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Regex generator error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== 4. Log Analyzer ==============

class LogAnalyzerRequest(BaseModel):
    logs: str = Field(..., description="Log content to analyze")
    log_format: str = Field(default="auto", description="Format: auto, json, apache, nginx, syslog, custom")
    focus: str = Field(default="errors", description="Focus: errors, performance, security, all")


class LogAnalyzerResponse(BaseModel):
    request_id: str
    summary: str
    errors_found: List[Dict[str, Any]]
    warnings: List[Dict[str, Any]]
    patterns_detected: List[str]
    suggested_fixes: List[Dict[str, str]]
    severity_breakdown: Dict[str, int]
    generated_at: str


@router.post("/log-analyzer", response_model=LogAnalyzerResponse)
async def log_analyzer_service(
    request: LogAnalyzerRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Log Analyzer - Parse logs, identify issues, suggest fixes.
    
    Pricing: $0.25 per request
    """
    request_id = f"log_{uuid.uuid4().hex[:12]}"
    
    if not await verify_service_payment(x_payment_proof, "log_analyzer"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Log Analyzer",
                "price": "0.25 USDC",
                "sandbox": "X-Payment-Proof: sandbox_test",
                    "masumi": "Use payment_id from POST /api/masumi/create-payment as X-Payment-Proof"
            }
        )
    
    system_prompt = """You are an expert log analyst. Analyze logs to find errors, patterns, and issues.

Output as JSON:
{
    "summary": "brief overview",
    "errors": [{"line": "...", "type": "...", "severity": "high/medium/low"}],
    "warnings": [{"line": "...", "type": "..."}],
    "patterns": ["pattern1", "pattern2"],
    "fixes": [{"issue": "...", "fix": "..."}],
    "severity_counts": {"high": 0, "medium": 0, "low": 0}
}"""

    user_prompt = f"""Analyze these logs (focus: {request.focus}, format: {request.log_format}):

```
{request.logs[:8000]}
```

Identify errors, patterns, and suggest fixes."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=user_prompt))
        response_text = response if isinstance(response, str) else str(response)
        
        # Try to parse JSON response
        try:
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = {}
        except:
            data = {}
        
        return LogAnalyzerResponse(
            request_id=request_id,
            summary=data.get("summary", "Log analysis complete"),
            errors_found=data.get("errors", [])[:10],
            warnings=data.get("warnings", [])[:10],
            patterns_detected=data.get("patterns", []),
            suggested_fixes=[{"issue": f.get("issue", ""), "fix": f.get("fix", "")} for f in data.get("fixes", [])][:5],
            severity_breakdown=data.get("severity_counts", {"high": 0, "medium": 0, "low": 0}),
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Log analyzer error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== 5. CSV/JSON Transformer ==============

class DataTransformRequest(BaseModel):
    data: str = Field(..., description="Input data (CSV or JSON string)")
    input_format: str = Field(default="auto", description="Input format: auto, csv, json")
    output_format: str = Field(default="json", description="Output format: csv, json, markdown_table")
    transformations: Optional[List[str]] = Field(None, description="Transformations: rename columns, filter, aggregate")


class DataTransformResponse(BaseModel):
    request_id: str
    output: str
    input_format_detected: str
    output_format: str
    rows_processed: int
    columns: List[str]
    transformations_applied: List[str]
    generated_at: str


@router.post("/data-transform", response_model=DataTransformResponse)
async def data_transform_service(
    request: DataTransformRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    CSV/JSON Transformer - Convert and reshape data.
    
    Pricing: $0.10 per request
    """
    request_id = f"transform_{uuid.uuid4().hex[:12]}"
    
    if not await verify_service_payment(x_payment_proof, "data_transform"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Data Transformer",
                "price": "0.10 USDC",
                "sandbox": "X-Payment-Proof: sandbox_test",
                    "masumi": "Use payment_id from POST /api/masumi/create-payment as X-Payment-Proof"
            }
        )
    
    system_prompt = """You are a data transformation expert. Convert data between formats accurately.

Output the transformed data directly, followed by:
---METADATA---
FORMAT_DETECTED: [csv/json]
ROWS: [number]
COLUMNS: [comma-separated list]
TRANSFORMS: [list of applied transformations]"""

    transform_info = ""
    if request.transformations:
        transform_info = f"\n\nApply these transformations:\n" + "\n".join(f"- {t}" for t in request.transformations)

    user_prompt = f"""Transform this data from {request.input_format} to {request.output_format}:

```
{request.data[:5000]}
```
{transform_info}

Output the transformed data."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=user_prompt))
        response_text = response if isinstance(response, str) else str(response)
        
        # Parse response
        output = response_text
        format_detected = request.input_format
        rows = 0
        columns = []
        transforms = request.transformations or []
        
        if "---METADATA---" in response_text:
            parts = response_text.split("---METADATA---")
            output = parts[0].strip()
            metadata = parts[1] if len(parts) > 1 else ""
            
            fmt_match = re.search(r'FORMAT_DETECTED:\s*(\w+)', metadata)
            if fmt_match:
                format_detected = fmt_match.group(1)
            
            rows_match = re.search(r'ROWS:\s*(\d+)', metadata)
            if rows_match:
                rows = int(rows_match.group(1))
            
            cols_match = re.search(r'COLUMNS:\s*(.+)', metadata)
            if cols_match:
                columns = [c.strip() for c in cols_match.group(1).split(",")]
        
        return DataTransformResponse(
            request_id=request_id,
            output=output,
            input_format_detected=format_detected,
            output_format=request.output_format,
            rows_processed=rows,
            columns=columns,
            transformations_applied=transforms,
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Data transform error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== 6. Data Profiler ==============

class DataProfileRequest(BaseModel):
    data: str = Field(..., description="Data to profile (CSV or JSON)")
    include_samples: bool = Field(default=True, description="Include sample values")
    detect_anomalies: bool = Field(default=True, description="Detect anomalies")


class DataProfileResponse(BaseModel):
    request_id: str
    row_count: int
    column_count: int
    columns: List[Dict[str, Any]]
    data_quality_score: float
    anomalies: List[Dict[str, Any]]
    recommendations: List[str]
    generated_at: str


@router.post("/data-profile", response_model=DataProfileResponse)
async def data_profile_service(
    request: DataProfileRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Data Profiler - Analyze dataset structure and quality.
    
    Pricing: $0.20 per request
    """
    request_id = f"profile_{uuid.uuid4().hex[:12]}"
    
    if not await verify_service_payment(x_payment_proof, "data_profile"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Data Profiler",
                "price": "0.20 USDC",
                "sandbox": "X-Payment-Proof: sandbox_test",
                    "masumi": "Use payment_id from POST /api/masumi/create-payment as X-Payment-Proof"
            }
        )
    
    system_prompt = """You are a data quality analyst. Profile datasets and identify issues.

Output as JSON:
{
    "row_count": 0,
    "column_count": 0,
    "columns": [{"name": "", "type": "", "null_percent": 0, "unique_count": 0, "sample_values": []}],
    "quality_score": 0.0,
    "anomalies": [{"column": "", "issue": "", "severity": ""}],
    "recommendations": [""]
}"""

    user_prompt = f"""Profile this dataset:

```
{request.data[:6000]}
```

Include: column types, null percentages, unique counts{', sample values' if request.include_samples else ''}{', anomaly detection' if request.detect_anomalies else ''}.

Output detailed profiling results as JSON."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=user_prompt))
        response_text = response if isinstance(response, str) else str(response)
        
        # Parse JSON
        try:
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = {}
        except:
            data = {}
        
        return DataProfileResponse(
            request_id=request_id,
            row_count=data.get("row_count", 0),
            column_count=data.get("column_count", 0),
            columns=data.get("columns", []),
            data_quality_score=data.get("quality_score", 0.0),
            anomalies=data.get("anomalies", []) if request.detect_anomalies else [],
            recommendations=data.get("recommendations", []),
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Data profile error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== 7. Meeting Notes Summarizer ==============

class MeetingNotesRequest(BaseModel):
    transcript: str = Field(..., description="Meeting transcript or notes")
    meeting_type: str = Field(default="general", description="Type: general, standup, planning, retrospective, client")
    extract_action_items: bool = Field(default=True)
    extract_decisions: bool = Field(default=True)


class MeetingNotesResponse(BaseModel):
    request_id: str
    summary: str
    key_topics: List[str]
    action_items: List[Dict[str, str]]
    decisions: List[str]
    attendees_mentioned: List[str]
    follow_ups: List[str]
    generated_at: str


@router.post("/meeting-notes", response_model=MeetingNotesResponse)
async def meeting_notes_service(
    request: MeetingNotesRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Meeting Notes Summarizer - Transcript to structured notes.
    
    Pricing: $0.20 per request
    """
    request_id = f"meeting_{uuid.uuid4().hex[:12]}"
    
    if not await verify_service_payment(x_payment_proof, "meeting_notes"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Meeting Notes Summarizer",
                "price": "0.20 USDC",
                "sandbox": "X-Payment-Proof: sandbox_test",
                    "masumi": "Use payment_id from POST /api/masumi/create-payment as X-Payment-Proof"
            }
        )
    
    system_prompt = """You are an expert at summarizing meetings. Extract key information clearly.

Output as JSON:
{
    "summary": "2-3 sentence overview",
    "key_topics": ["topic1", "topic2"],
    "action_items": [{"task": "", "owner": "", "deadline": ""}],
    "decisions": ["decision1"],
    "attendees": ["person1"],
    "follow_ups": ["item1"]
}"""

    user_prompt = f"""Summarize this {request.meeting_type} meeting:

```
{request.transcript[:8000]}
```

Extract: summary, key topics{', action items with owners' if request.extract_action_items else ''}{', decisions made' if request.extract_decisions else ''}, attendees mentioned, and follow-ups needed."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=user_prompt))
        response_text = response if isinstance(response, str) else str(response)
        
        # Parse JSON
        try:
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = {}
        except:
            data = {}
        
        return MeetingNotesResponse(
            request_id=request_id,
            summary=data.get("summary", "Meeting summary generated"),
            key_topics=data.get("key_topics", []),
            action_items=data.get("action_items", []),
            decisions=data.get("decisions", []),
            attendees_mentioned=data.get("attendees", []),
            follow_ups=data.get("follow_ups", []),
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Meeting notes error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== 8. Documentation Writer ==============

class DocWriterRequest(BaseModel):
    code: str = Field(..., description="Code to document")
    doc_type: str = Field(default="api", description="Type: api, readme, inline, jsdoc, docstring")
    language: str = Field(default="auto", description="Programming language")
    include_examples: bool = Field(default=True)


class DocWriterResponse(BaseModel):
    request_id: str
    documentation: str
    doc_type: str
    language_detected: str
    sections_generated: List[str]
    example_count: int
    generated_at: str


@router.post("/doc-writer", response_model=DocWriterResponse)
async def doc_writer_service(
    request: DocWriterRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Documentation Writer - Generate docs from code.
    
    Pricing: $0.25 per request
    """
    request_id = f"doc_{uuid.uuid4().hex[:12]}"
    
    if not await verify_service_payment(x_payment_proof, "doc_writer"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Documentation Writer",
                "price": "0.25 USDC",
                "sandbox": "X-Payment-Proof: sandbox_test",
                    "masumi": "Use payment_id from POST /api/masumi/create-payment as X-Payment-Proof"
            }
        )
    
    doc_formats = {
        "api": "Generate API reference documentation with endpoints, parameters, and responses",
        "readme": "Generate a README.md with overview, installation, usage, and examples",
        "inline": "Add inline comments explaining the code logic",
        "jsdoc": "Generate JSDoc comments for JavaScript/TypeScript",
        "docstring": "Generate Python docstrings (Google style)"
    }
    
    system_prompt = f"""You are a technical writer. {doc_formats.get(request.doc_type, doc_formats['api'])}

Create clear, comprehensive documentation."""

    user_prompt = f"""Write {request.doc_type} documentation for this {request.language} code:

```
{request.code[:6000]}
```

{'Include usage examples.' if request.include_examples else 'Skip examples.'}"""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=user_prompt))
        response_text = response if isinstance(response, str) else str(response)
        
        # Count examples
        example_count = response_text.lower().count("example") + response_text.count("```")
        
        # Detect sections
        sections = []
        section_markers = ["#", "##", "###", "Parameters", "Returns", "Example", "Usage", "Installation"]
        for marker in section_markers:
            if marker in response_text:
                sections.append(marker.strip("#").strip())
        
        return DocWriterResponse(
            request_id=request_id,
            documentation=response_text,
            doc_type=request.doc_type,
            language_detected=request.language,
            sections_generated=list(set(sections))[:10],
            example_count=example_count,
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Doc writer error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== 9. Changelog Generator ==============

class ChangelogRequest(BaseModel):
    commits: str = Field(..., description="Git commit messages or diff summary")
    version: Optional[str] = Field(None, description="Version number for this release")
    format: str = Field(default="keepachangelog", description="Format: keepachangelog, conventional, simple")
    include_categories: bool = Field(default=True)


class ChangelogResponse(BaseModel):
    request_id: str
    changelog: str
    version: str
    categories: Dict[str, List[str]]
    commit_count: int
    breaking_changes: List[str]
    generated_at: str


@router.post("/changelog", response_model=ChangelogResponse)
async def changelog_service(
    request: ChangelogRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Changelog Generator - Commits to readable changelog.
    
    Pricing: $0.15 per request
    """
    request_id = f"changelog_{uuid.uuid4().hex[:12]}"
    
    if not await verify_service_payment(x_payment_proof, "changelog"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Changelog Generator",
                "price": "0.15 USDC",
                "sandbox": "X-Payment-Proof: sandbox_test",
                    "masumi": "Use payment_id from POST /api/masumi/create-payment as X-Payment-Proof"
            }
        )
    
    system_prompt = """You are a release manager. Convert commits into user-friendly changelogs.

Output as JSON:
{
    "changelog_text": "formatted changelog",
    "categories": {
        "Added": [],
        "Changed": [],
        "Fixed": [],
        "Removed": [],
        "Security": []
    },
    "breaking_changes": []
}"""

    user_prompt = f"""Generate a {request.format} changelog from these commits:

```
{request.commits[:5000]}
```

Version: {request.version or 'Unreleased'}
{'Categorize changes.' if request.include_categories else 'Simple list format.'}"""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=user_prompt))
        response_text = response if isinstance(response, str) else str(response)
        
        # Parse JSON
        try:
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = {"changelog_text": response_text}
        except:
            data = {"changelog_text": response_text}
        
        # Count commits
        commit_count = len([l for l in request.commits.split("\n") if l.strip()])
        
        return ChangelogResponse(
            request_id=request_id,
            changelog=data.get("changelog_text", response_text),
            version=request.version or "Unreleased",
            categories=data.get("categories", {}),
            commit_count=commit_count,
            breaking_changes=data.get("breaking_changes", []),
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Changelog error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== 10. Error Explainer ==============

class ErrorExplainRequest(BaseModel):
    error: str = Field(..., description="Error message or stack trace")
    language: str = Field(default="auto", description="Programming language")
    context: Optional[str] = Field(None, description="Code context around the error")


class ErrorExplainResponse(BaseModel):
    request_id: str
    error_type: str
    plain_english: str
    root_cause: str
    suggested_fixes: List[Dict[str, str]]
    prevention_tips: List[str]
    related_docs: List[str]
    generated_at: str


@router.post("/error-explain", response_model=ErrorExplainResponse)
async def error_explain_service(
    request: ErrorExplainRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Error Explainer - Stack trace to human explanation.
    
    Pricing: $0.15 per request
    """
    request_id = f"error_{uuid.uuid4().hex[:12]}"
    
    if not await verify_service_payment(x_payment_proof, "error_explain"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Error Explainer",
                "price": "0.15 USDC",
                "sandbox": "X-Payment-Proof: sandbox_test",
                    "masumi": "Use payment_id from POST /api/masumi/create-payment as X-Payment-Proof"
            }
        )
    
    system_prompt = """You are a debugging expert. Explain errors in simple terms and provide fixes.

Output as JSON:
{
    "error_type": "type of error",
    "plain_english": "simple explanation anyone can understand",
    "root_cause": "technical root cause",
    "fixes": [{"approach": "", "code": ""}],
    "prevention": ["tip1"],
    "docs": ["relevant documentation links or topics"]
}"""

    context_info = f"\n\nCode context:\n```\n{request.context[:2000]}\n```" if request.context else ""
    
    user_prompt = f"""Explain this {request.language} error:

```
{request.error[:4000]}
```
{context_info}

Provide a simple explanation and practical fixes."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=user_prompt))
        response_text = response if isinstance(response, str) else str(response)
        
        # Parse JSON
        try:
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = {}
        except:
            data = {}
        
        return ErrorExplainResponse(
            request_id=request_id,
            error_type=data.get("error_type", "Unknown Error"),
            plain_english=data.get("plain_english", "Error analysis complete"),
            root_cause=data.get("root_cause", "See detailed explanation"),
            suggested_fixes=[{"approach": f.get("approach", ""), "code": f.get("code", "")} for f in data.get("fixes", [])],
            prevention_tips=data.get("prevention", []),
            related_docs=data.get("docs", []),
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Error explain error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== 11. Git Commit Message Writer ==============

class CommitMessageRequest(BaseModel):
    diff: str = Field(..., description="Git diff or description of changes")
    style: str = Field(default="conventional", description="Style: conventional, simple, detailed")
    include_scope: bool = Field(default=True)
    include_body: bool = Field(default=True)


class CommitMessageResponse(BaseModel):
    request_id: str
    message: str
    type: str
    scope: Optional[str]
    subject: str
    body: Optional[str]
    alternatives: List[str]
    generated_at: str


@router.post("/commit-message", response_model=CommitMessageResponse)
async def commit_message_service(
    request: CommitMessageRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Git Commit Message Writer - Generate conventional commits.
    
    Pricing: $0.05 per request
    """
    request_id = f"commit_{uuid.uuid4().hex[:12]}"
    
    if not await verify_service_payment(x_payment_proof, "commit_message"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Commit Message Writer",
                "price": "0.05 USDC",
                "sandbox": "X-Payment-Proof: sandbox_test",
                    "masumi": "Use payment_id from POST /api/masumi/create-payment as X-Payment-Proof"
            }
        )
    
    system_prompt = """You are a Git expert. Write clear, conventional commit messages.

Output as JSON:
{
    "full_message": "complete commit message",
    "type": "feat/fix/docs/style/refactor/test/chore",
    "scope": "component or null",
    "subject": "short description",
    "body": "detailed explanation or null",
    "alternatives": ["alt message 1", "alt message 2"]
}"""

    user_prompt = f"""Write a {request.style} commit message for this change:

```
{request.diff[:4000]}
```

{'Include scope.' if request.include_scope else 'No scope needed.'}
{'Include body with details.' if request.include_body else 'Subject line only.'}"""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=user_prompt))
        response_text = response if isinstance(response, str) else str(response)
        
        # Parse JSON
        try:
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = {}
        except:
            data = {}
        
        return CommitMessageResponse(
            request_id=request_id,
            message=data.get("full_message", response_text.split("\n")[0]),
            type=data.get("type", "chore"),
            scope=data.get("scope"),
            subject=data.get("subject", "Update code"),
            body=data.get("body") if request.include_body else None,
            alternatives=data.get("alternatives", [])[:3],
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Commit message error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== 12. Cron Expression Builder ==============

class CronRequest(BaseModel):
    description: str = Field(..., description="When you want the job to run, in plain English")
    format: str = Field(default="standard", description="Format: standard (5-field), extended (6-field with seconds)")
    include_examples: bool = Field(default=True)


class CronResponse(BaseModel):
    request_id: str
    expression: str
    explanation: str
    components: Dict[str, str]
    next_runs: List[str]
    alternatives: List[Dict[str, str]]
    generated_at: str


@router.post("/cron-builder", response_model=CronResponse)
async def cron_builder_service(
    request: CronRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Cron Expression Builder - Natural language to cron.
    
    Pricing: $0.05 per request
    """
    request_id = f"cron_{uuid.uuid4().hex[:12]}"
    
    if not await verify_service_payment(x_payment_proof, "cron_builder"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Cron Expression Builder",
                "price": "0.05 USDC",
                "sandbox": "X-Payment-Proof: sandbox_test",
                    "masumi": "Use payment_id from POST /api/masumi/create-payment as X-Payment-Proof"
            }
        )
    
    system_prompt = """You are a cron expert. Convert natural language to cron expressions.

Output as JSON:
{
    "expression": "* * * * *",
    "explanation": "human readable explanation",
    "components": {
        "minute": "value and meaning",
        "hour": "value and meaning",
        "day_of_month": "value and meaning",
        "month": "value and meaning",
        "day_of_week": "value and meaning"
    },
    "next_runs": ["2024-01-01 00:00", "..."],
    "alternatives": [{"expression": "", "description": ""}]
}"""

    user_prompt = f"""Create a {request.format} cron expression for:

"{request.description}"

{'Provide the next 5 run times and alternative expressions.' if request.include_examples else 'Just the expression and explanation.'}"""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=user_prompt))
        response_text = response if isinstance(response, str) else str(response)
        
        # Parse JSON
        try:
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = {}
        except:
            data = {}
        
        return CronResponse(
            request_id=request_id,
            expression=data.get("expression", "* * * * *"),
            explanation=data.get("explanation", "Cron expression generated"),
            components=data.get("components", {}),
            next_runs=data.get("next_runs", [])[:5],
            alternatives=data.get("alternatives", [])[:3],
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Cron builder error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== HIGH-VOLUME AGENTS ==============

# ============== 13. Grammar/Tone Fixer ==============

class GrammarFixRequest(BaseModel):
    text: str = Field(..., description="Text to fix")
    tone: str = Field(default="professional", description="Target tone: professional, casual, friendly, formal, academic")
    fix_grammar: bool = Field(default=True, description="Fix grammar errors")
    fix_spelling: bool = Field(default=True, description="Fix spelling errors")
    fix_punctuation: bool = Field(default=True, description="Fix punctuation")
    preserve_meaning: bool = Field(default=True, description="Preserve original meaning")


class GrammarFixResponse(BaseModel):
    request_id: str
    original_text: str
    fixed_text: str
    tone_applied: str
    changes_made: List[Dict[str, str]]
    change_count: int
    confidence_score: float
    generated_at: str


@router.post("/grammar-fix", response_model=GrammarFixResponse)
async def grammar_fix_service(
    request: GrammarFixRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Grammar/Tone Fixer - Fix grammar, spelling, and adjust tone.
    
    High-volume service for everyday writing improvement.
    Pricing: $0.02 per request
    """
    request_id = f"grammar_{uuid.uuid4().hex[:12]}"
    
    if not await verify_service_payment(x_payment_proof, "grammar_fix"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Grammar/Tone Fixer",
                "price": "0.02 USDC",
                "sandbox": "X-Payment-Proof: sandbox_test",
                    "masumi": "Use payment_id from POST /api/masumi/create-payment as X-Payment-Proof"
            }
        )
    
    fixes = []
    if request.fix_grammar:
        fixes.append("grammar errors")
    if request.fix_spelling:
        fixes.append("spelling mistakes")
    if request.fix_punctuation:
        fixes.append("punctuation issues")
    
    system_prompt = f"""You are an expert editor and writing coach. Fix text while adjusting to a {request.tone} tone.

Output as JSON:
{{
    "fixed_text": "the corrected text",
    "changes": [
        {{"original": "...", "fixed": "...", "reason": "..."}}
    ],
    "confidence": 0.95
}}

Rules:
- {'Preserve the original meaning exactly' if request.preserve_meaning else 'You may rephrase for clarity'}
- Fix: {', '.join(fixes) if fixes else 'nothing specific'}
- Apply {request.tone} tone consistently
- Be concise with changes list (max 10 items)"""

    user_prompt = f"""Fix this text and adjust to {request.tone} tone:

"{request.text}"

Return the fixed version with a list of changes made."""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=user_prompt))
        response_text = response if isinstance(response, str) else str(response)
        
        # Parse JSON
        try:
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = {"fixed_text": response_text}
        except:
            data = {"fixed_text": response_text}
        
        changes = data.get("changes", [])
        
        return GrammarFixResponse(
            request_id=request_id,
            original_text=request.text[:500],
            fixed_text=data.get("fixed_text", request.text),
            tone_applied=request.tone,
            changes_made=changes[:10],
            change_count=len(changes),
            confidence_score=data.get("confidence", 0.9),
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Grammar fix error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== 14. Code Snippet Explainer ==============

class CodeExplainRequest(BaseModel):
    code: str = Field(..., description="Code snippet to explain")
    language: str = Field(default="auto", description="Programming language")
    detail_level: str = Field(default="medium", description="Detail level: brief, medium, detailed")
    audience: str = Field(default="intermediate", description="Audience: beginner, intermediate, expert")
    include_examples: bool = Field(default=True, description="Include usage examples")


class CodeExplainResponse(BaseModel):
    request_id: str
    language_detected: str
    summary: str
    line_by_line: List[Dict[str, str]]
    key_concepts: List[str]
    potential_issues: List[str]
    usage_example: Optional[str]
    complexity: str
    generated_at: str


@router.post("/code-explain", response_model=CodeExplainResponse)
async def code_explain_service(
    request: CodeExplainRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Code Snippet Explainer - Explain any code in plain English.
    
    High-volume service for developers learning new codebases.
    Pricing: $0.05 per request
    """
    request_id = f"explain_{uuid.uuid4().hex[:12]}"
    
    if not await verify_service_payment(x_payment_proof, "code_explain"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Code Snippet Explainer",
                "price": "0.05 USDC",
                "sandbox": "X-Payment-Proof: sandbox_test",
                    "masumi": "Use payment_id from POST /api/masumi/create-payment as X-Payment-Proof"
            }
        )
    
    detail_instructions = {
        "brief": "Give a 2-3 sentence summary only",
        "medium": "Explain the main logic with key details",
        "detailed": "Provide comprehensive line-by-line explanation"
    }
    
    audience_style = {
        "beginner": "Use simple terms, explain basic concepts, avoid jargon",
        "intermediate": "Assume familiarity with programming basics",
        "expert": "Be concise, focus on non-obvious aspects and edge cases"
    }
    
    system_prompt = f"""You are a patient coding mentor. Explain code clearly for {request.audience} developers.

Output as JSON:
{{
    "language": "detected language",
    "summary": "what this code does overall",
    "line_by_line": [
        {{"line": "code line", "explanation": "what it does"}}
    ],
    "key_concepts": ["concept1", "concept2"],
    "potential_issues": ["issue1"],
    "usage_example": "example code if applicable",
    "complexity": "simple/moderate/complex"
}}

Style: {audience_style.get(request.audience, audience_style['intermediate'])}
Detail: {detail_instructions.get(request.detail_level, detail_instructions['medium'])}"""

    user_prompt = f"""Explain this {request.language} code:

```
{request.code[:4000]}
```

{'Include a usage example.' if request.include_examples else 'Skip usage examples.'}"""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=user_prompt))
        response_text = response if isinstance(response, str) else str(response)
        
        # Parse JSON
        try:
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = {"summary": response_text}
        except:
            data = {"summary": response_text}
        
        return CodeExplainResponse(
            request_id=request_id,
            language_detected=data.get("language", request.language),
            summary=data.get("summary", "Code explanation generated"),
            line_by_line=data.get("line_by_line", [])[:20],
            key_concepts=data.get("key_concepts", [])[:10],
            potential_issues=data.get("potential_issues", [])[:5],
            usage_example=data.get("usage_example") if request.include_examples else None,
            complexity=data.get("complexity", "moderate"),
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Code explain error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============== 15. Quick Translator ==============

class QuickTranslateRequest(BaseModel):
    text: str = Field(..., description="Text to translate")
    target_language: str = Field(..., description="Target language (e.g., 'Spanish', 'French', 'Japanese')")
    source_language: str = Field(default="auto", description="Source language (auto-detect if not specified)")
    preserve_formatting: bool = Field(default=True, description="Preserve line breaks and formatting")
    include_pronunciation: bool = Field(default=False, description="Include pronunciation guide for non-Latin scripts")


class QuickTranslateResponse(BaseModel):
    request_id: str
    original_text: str
    translated_text: str
    source_language: str
    target_language: str
    pronunciation: Optional[str]
    word_count: int
    confidence: float
    alternative_translations: List[str]
    generated_at: str


@router.post("/quick-translate", response_model=QuickTranslateResponse)
async def quick_translate_service(
    request: QuickTranslateRequest,
    x_payment_proof: Optional[str] = Header(None, alias="X-Payment-Proof")
):
    """
    Quick Translator - Fast, accurate translation for short text.
    
    High-volume service for international teams and multilingual content.
    Pricing: $0.03 per request
    """
    request_id = f"translate_{uuid.uuid4().hex[:12]}"
    
    if not await verify_service_payment(x_payment_proof, "quick_translate"):
        raise HTTPException(
            status_code=402,
            detail={
                "error": "Payment Required",
                "service": "Quick Translator",
                "price": "0.03 USDC",
                "sandbox": "X-Payment-Proof: sandbox_test",
                    "masumi": "Use payment_id from POST /api/masumi/create-payment as X-Payment-Proof"
            }
        )
    
    system_prompt = f"""You are an expert translator. Translate text accurately while preserving meaning and tone.

Output as JSON:
{{
    "translated_text": "the translation",
    "source_language": "detected source language",
    "pronunciation": "romanization for non-Latin scripts (if requested)",
    "confidence": 0.95,
    "alternatives": ["alternative translation 1", "alternative translation 2"]
}}

Rules:
- Translate to {request.target_language}
- {'Preserve line breaks and formatting' if request.preserve_formatting else 'Can reformat for clarity'}
- {'Include pronunciation/romanization' if request.include_pronunciation else 'Skip pronunciation'}
- Provide 2-3 alternative translations for key phrases if applicable
- Be culturally appropriate"""

    user_prompt = f"""Translate this text to {request.target_language}:

"{request.text}"

Source language: {request.source_language}"""

    try:
        chat = LlmChat(
            api_key=EMERGENT_LLM_KEY,
            session_id=request_id,
            system_message=system_prompt
        ).with_model("openai", "gpt-5.2")
        
        response = await chat.send_message(UserMessage(text=user_prompt))
        response_text = response if isinstance(response, str) else str(response)
        
        # Parse JSON
        try:
            json_match = re.search(r'\{[\s\S]*\}', response_text)
            if json_match:
                data = json.loads(json_match.group())
            else:
                data = {"translated_text": response_text}
        except:
            data = {"translated_text": response_text}
        
        return QuickTranslateResponse(
            request_id=request_id,
            original_text=request.text[:500],
            translated_text=data.get("translated_text", "Translation failed"),
            source_language=data.get("source_language", request.source_language),
            target_language=request.target_language,
            pronunciation=data.get("pronunciation") if request.include_pronunciation else None,
            word_count=len(request.text.split()),
            confidence=data.get("confidence", 0.9),
            alternative_translations=data.get("alternatives", [])[:3],
            generated_at=datetime.now(timezone.utc).isoformat()
        )
        
    except Exception as e:
        logger.error(f"Quick translate error: {e}")
        raise HTTPException(status_code=500, detail=str(e))
