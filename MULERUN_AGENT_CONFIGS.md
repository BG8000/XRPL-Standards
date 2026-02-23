# MuleRun Agent Configurations for NEXUS AI Services

## Base Configuration (Same for All Agents)

| Field | Value |
|-------|-------|
| **Base URL** | `https://agent-marketplace-26.preview.emergentagent.com` |
| **Method** | `POST` |
| **Content-Type** | `application/json` |
| **Authentication Header** | `X-API-Key` |
| **API Key** | `mck-a7dcfa2cf5258b3dc79ee3699cd90c42` |

---

## Agent 1: Pro Grammar & Tone Fixer

### Basic Info
| Field | Value |
|-------|-------|
| **Name** | Pro Grammar & Tone Fixer |
| **Tagline** | Fix grammar, spelling & adjust tone instantly |
| **Category** | Writing & Content |
| **Price** | $0.05 per run |
| **Endpoint** | `/api/mulerun/grammar-fix` |

### Description
```
Fix grammar, spelling, punctuation and adjust tone instantly. Perfect for emails, documents, and professional writing.

Features:
✓ Grammar & spelling correction
✓ Punctuation fixes
✓ Tone adjustment (professional, casual, friendly, formal)
✓ Detailed change list

Powered by GPT-5.2
```

### Input Schema
```json
{
  "type": "object",
  "properties": {
    "text": {
      "type": "string",
      "description": "Text to fix",
      "required": true
    },
    "tone": {
      "type": "string",
      "description": "Target tone for the text",
      "enum": ["professional", "casual", "friendly", "formal"],
      "default": "professional"
    }
  },
  "required": ["text"]
}
```

### Example Input
```json
{
  "text": "i cant beleive how good this is working, its amazing!",
  "tone": "professional"
}
```

---

## Agent 2: Code Tutor AI

### Basic Info
| Field | Value |
|-------|-------|
| **Name** | Code Tutor AI |
| **Tagline** | Explain any code in plain English |
| **Category** | Development |
| **Price** | $0.10 per run |
| **Endpoint** | `/api/mulerun/code-explain` |

### Description
```
Explain any code snippet in plain English. Perfect for learning new codebases or understanding complex logic.

Features:
✓ Line-by-line explanations
✓ Supports all major languages
✓ Adjustable detail level
✓ Identifies patterns and best practices

Powered by GPT-5.2
```

### Input Schema
```json
{
  "type": "object",
  "properties": {
    "code": {
      "type": "string",
      "description": "Code snippet to explain",
      "required": true
    },
    "language": {
      "type": "string",
      "description": "Programming language (auto-detected if not specified)",
      "default": "auto"
    },
    "detail_level": {
      "type": "string",
      "description": "Level of detail in explanation",
      "enum": ["brief", "medium", "detailed"],
      "default": "medium"
    }
  },
  "required": ["code"]
}
```

### Example Input
```json
{
  "code": "const debounce = (fn, ms) => { let t; return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); }; };",
  "language": "javascript",
  "detail_level": "medium"
}
```

---

## Agent 3: Instant Translator

### Basic Info
| Field | Value |
|-------|-------|
| **Name** | Instant Translator |
| **Tagline** | Fast, accurate translation for any text |
| **Category** | Writing & Content |
| **Price** | $0.05 per run |
| **Endpoint** | `/api/mulerun/quick-translate` |

### Description
```
Fast, accurate translation for any text. Supports 50+ languages with cultural awareness.

Features:
✓ 50+ language support
✓ Auto language detection
✓ Cultural nuance preservation
✓ Idiomatic translations

Powered by GPT-5.2
```

### Input Schema
```json
{
  "type": "object",
  "properties": {
    "text": {
      "type": "string",
      "description": "Text to translate",
      "required": true
    },
    "target_language": {
      "type": "string",
      "description": "Language to translate into",
      "required": true
    },
    "source_language": {
      "type": "string",
      "description": "Source language (auto-detected if not specified)",
      "default": "auto"
    }
  },
  "required": ["text", "target_language"]
}
```

### Example Input
```json
{
  "text": "Hello, how are you today?",
  "target_language": "Japanese"
}
```

---

## Agent 4: Natural Language to SQL

### Basic Info
| Field | Value |
|-------|-------|
| **Name** | Natural Language to SQL |
| **Tagline** | Convert plain English to optimized SQL queries |
| **Category** | Development |
| **Price** | $0.15 per run |
| **Endpoint** | `/api/mulerun/sql-builder` |

### Description
```
Convert plain English questions to optimized SQL queries. Supports PostgreSQL, MySQL, SQLite, and more.

Features:
✓ Natural language understanding
✓ Multi-database support
✓ Query optimization
✓ Explanation included

Powered by GPT-5.2
```

### Input Schema
```json
{
  "type": "object",
  "properties": {
    "natural_language": {
      "type": "string",
      "description": "What you want to query in plain English",
      "required": true
    },
    "database_type": {
      "type": "string",
      "description": "Target database type",
      "enum": ["postgresql", "mysql", "sqlite", "sqlserver", "oracle"],
      "default": "postgresql"
    }
  },
  "required": ["natural_language"]
}
```

### Example Input
```json
{
  "natural_language": "Find all users who signed up in the last 30 days and have made at least 3 purchases",
  "database_type": "postgresql"
}
```

---

## Agent 5: Debug Assistant

### Basic Info
| Field | Value |
|-------|-------|
| **Name** | Debug Assistant |
| **Tagline** | Turn error messages into plain English with fixes |
| **Category** | Development |
| **Price** | $0.15 per run |
| **Endpoint** | `/api/mulerun/error-explain` |

### Description
```
Turn confusing error messages into plain English explanations with fixes. Works with any programming language.

Features:
✓ Error translation to plain English
✓ Root cause identification
✓ Step-by-step fix suggestions
✓ All languages supported

Powered by GPT-5.2
```

### Input Schema
```json
{
  "type": "object",
  "properties": {
    "error": {
      "type": "string",
      "description": "Error message or stack trace",
      "required": true
    },
    "language": {
      "type": "string",
      "description": "Programming language (auto-detected if not specified)",
      "default": "auto"
    }
  },
  "required": ["error"]
}
```

### Example Input
```json
{
  "error": "TypeError: Cannot read properties of undefined (reading 'map')",
  "language": "javascript"
}
```

---

## Agent 6: Professional Email Writer

### Basic Info
| Field | Value |
|-------|-------|
| **Name** | Professional Email Writer |
| **Tagline** | Draft perfect emails for any situation |
| **Category** | Writing & Content |
| **Price** | $0.10 per run |
| **Endpoint** | `/api/mulerun/email-compose` |

### Description
```
Draft perfect emails for any situation. Job applications, follow-ups, client outreach, and more.

Features:
✓ Subject line generation
✓ Multiple tone options
✓ Professional formatting
✓ Context-aware content

Powered by GPT-5.2
```

### Input Schema
```json
{
  "type": "object",
  "properties": {
    "purpose": {
      "type": "string",
      "description": "Purpose of the email",
      "required": true
    },
    "tone": {
      "type": "string",
      "description": "Tone of the email",
      "enum": ["professional", "friendly", "formal", "casual"],
      "default": "professional"
    },
    "recipient_context": {
      "type": "string",
      "description": "Context about the recipient (optional)",
      "default": ""
    }
  },
  "required": ["purpose"]
}
```

### Example Input
```json
{
  "purpose": "Follow up on job interview I had last week for Senior Developer position",
  "tone": "professional",
  "recipient_context": "HR Manager at a tech startup"
}
```

---

## Agent 7: Auto Documentation Writer

### Basic Info
| Field | Value |
|-------|-------|
| **Name** | Auto Documentation Writer |
| **Tagline** | Generate professional docs from code |
| **Category** | Development |
| **Price** | $0.25 per run |
| **Endpoint** | `/api/mulerun/doc-writer` |

### Description
```
Generate professional documentation from code. Docstrings, README files, and API docs.

Features:
✓ Multiple doc formats (docstring, README, API)
✓ Comprehensive coverage
✓ Standard formatting
✓ All languages supported

Powered by GPT-5.2
```

### Input Schema
```json
{
  "type": "object",
  "properties": {
    "code": {
      "type": "string",
      "description": "Code to document",
      "required": true
    },
    "doc_type": {
      "type": "string",
      "description": "Type of documentation to generate",
      "enum": ["docstring", "readme", "api"],
      "default": "docstring"
    },
    "language": {
      "type": "string",
      "description": "Programming language",
      "default": "python"
    }
  },
  "required": ["code"]
}
```

### Example Input
```json
{
  "code": "def calculate_compound_interest(principal, rate, time, n=12):\n    return principal * (1 + rate/n) ** (n*time)",
  "doc_type": "docstring",
  "language": "python"
}
```

---

## Agent 8: Regex Pattern Generator

### Basic Info
| Field | Value |
|-------|-------|
| **Name** | Regex Pattern Generator |
| **Tagline** | Create regex from plain English |
| **Category** | Development |
| **Price** | $0.10 per run |
| **Endpoint** | `/api/mulerun/regex-generator` |

### Description
```
Create regex patterns from plain English descriptions. No more cryptic syntax - just describe what you need.

Features:
✓ Natural language input
✓ Multiple regex flavors
✓ Pattern explanation
✓ Test examples included

Powered by GPT-5.2
```

### Input Schema
```json
{
  "type": "object",
  "properties": {
    "description": {
      "type": "string",
      "description": "What pattern you want to match in plain English",
      "required": true
    },
    "flavor": {
      "type": "string",
      "description": "Regex flavor/dialect",
      "enum": ["python", "javascript", "java", "perl", "pcre"],
      "default": "python"
    }
  },
  "required": ["description"]
}
```

### Example Input
```json
{
  "description": "Match email addresses that end with .com or .org",
  "flavor": "javascript"
}
```

---

## Agent 9: Log Analysis Assistant

### Basic Info
| Field | Value |
|-------|-------|
| **Name** | Log Analysis Assistant |
| **Tagline** | Parse logs, identify errors & suggest fixes |
| **Category** | Development |
| **Price** | $0.25 per run |
| **Endpoint** | `/api/mulerun/log-analyzer` |

### Description
```
Parse logs, identify errors, patterns, and suggest fixes. Works with any log format.

Features:
✓ Error identification
✓ Pattern detection
✓ Performance insights
✓ Security scanning
✓ Actionable recommendations

Powered by GPT-5.2
```

### Input Schema
```json
{
  "type": "object",
  "properties": {
    "logs": {
      "type": "string",
      "description": "Log content to analyze",
      "required": true
    },
    "focus": {
      "type": "string",
      "description": "Analysis focus area",
      "enum": ["errors", "performance", "security", "all"],
      "default": "errors"
    }
  },
  "required": ["logs"]
}
```

### Example Input
```json
{
  "logs": "2024-01-15 10:23:45 ERROR Database connection failed: timeout after 30s\n2024-01-15 10:23:46 WARN Retrying connection (attempt 2/3)\n2024-01-15 10:23:47 ERROR Connection refused",
  "focus": "errors"
}
```

---

## Agent 10: Smart Summarizer

### Basic Info
| Field | Value |
|-------|-------|
| **Name** | Smart Summarizer |
| **Tagline** | Summarize long documents instantly |
| **Category** | Writing & Content |
| **Price** | $0.15 per run |
| **Endpoint** | `/api/mulerun/summarizer` |

### Description
```
Summarize long documents while preserving key information. Perfect for articles, reports, and research papers.

Features:
✓ Multiple summary styles
✓ Key point extraction
✓ Length customization
✓ Original meaning preserved

Powered by GPT-5.2
```

### Input Schema
```json
{
  "type": "object",
  "properties": {
    "content": {
      "type": "string",
      "description": "Content to summarize",
      "required": true
    },
    "summary_type": {
      "type": "string",
      "description": "Style of summary",
      "enum": ["concise", "detailed", "bullet"],
      "default": "concise"
    }
  },
  "required": ["content"]
}
```

### Example Input
```json
{
  "content": "Artificial intelligence has transformed the technology landscape dramatically over the past decade. From simple automation tasks to complex decision-making processes, AI systems now play crucial roles in healthcare, finance, transportation, and entertainment industries...",
  "summary_type": "bullet"
}
```

---

## Agent 11: Meeting Notes Generator

### Basic Info
| Field | Value |
|-------|-------|
| **Name** | Meeting Notes Generator |
| **Tagline** | Transform transcripts into structured notes |
| **Category** | Productivity |
| **Price** | $0.20 per run |
| **Endpoint** | `/api/mulerun/meeting-notes` |

### Description
```
Transform meeting transcripts into structured notes. Extract action items, decisions, and key topics.

Features:
✓ Structured formatting
✓ Action item extraction
✓ Decision tracking
✓ Key topic identification

Powered by GPT-5.2
```

### Input Schema
```json
{
  "type": "object",
  "properties": {
    "transcript": {
      "type": "string",
      "description": "Meeting transcript or notes",
      "required": true
    },
    "meeting_type": {
      "type": "string",
      "description": "Type of meeting",
      "enum": ["general", "standup", "planning", "review", "brainstorm"],
      "default": "general"
    }
  },
  "required": ["transcript"]
}
```

### Example Input
```json
{
  "transcript": "John: Let's discuss the Q2 roadmap. Sarah: We need to prioritize the mobile app launch. John: Agreed. Can we target end of April? Mike: I'll need 2 more developers. Sarah: Let's check the budget and get back tomorrow.",
  "meeting_type": "planning"
}
```

---

## Agent 12: Sentiment Analyzer

### Basic Info
| Field | Value |
|-------|-------|
| **Name** | Sentiment Analyzer |
| **Tagline** | Analyze emotional tone & detect sentiment |
| **Category** | Analysis |
| **Price** | $0.10 per run |
| **Endpoint** | `/api/mulerun/sentiment-analysis` |

### Description
```
Analyze emotional tone, detect emotions, and gauge opinions. Perfect for reviews, feedback, and social media analysis.

Features:
✓ Sentiment scoring
✓ Emotion detection
✓ Key phrase extraction
✓ Confidence levels

Powered by GPT-5.2
```

### Input Schema
```json
{
  "type": "object",
  "properties": {
    "text": {
      "type": "string",
      "description": "Text to analyze",
      "required": true
    },
    "analysis_type": {
      "type": "string",
      "description": "Depth of analysis",
      "enum": ["basic", "comprehensive"],
      "default": "comprehensive"
    }
  },
  "required": ["text"]
}
```

### Example Input
```json
{
  "text": "I absolutely love this product! It exceeded all my expectations. The customer service was fantastic too. Only minor issue was shipping took a bit longer than expected.",
  "analysis_type": "comprehensive"
}
```

---

## Quick Setup Checklist

For each agent in MuleRun Creator Studio:

- [ ] **1. Create New Agent** → Select "API Integration"
- [ ] **2. Basic Info** → Copy Name, Tagline, Category, Price from above
- [ ] **3. Description** → Copy the Description block
- [ ] **4. API Configuration**:
  - Method: `POST`
  - URL: `https://agent-marketplace-26.preview.emergentagent.com` + Endpoint
  - Headers: `X-API-Key: mck-a7dcfa2cf5258b3dc79ee3699cd90c42`
  - Content-Type: `application/json`
- [ ] **5. Input Schema** → Copy the JSON schema
- [ ] **6. Test** → Use the Example Input
- [ ] **7. Submit for Review**

---

## Revenue Summary (If All 12 Agents Active)

| Scenario | Runs/Month (each) | Total Runs | Gross Revenue | Your Take (80%) |
|----------|-------------------|------------|---------------|-----------------|
| Low | 500 | 6,000 | $900 | $720 |
| Medium | 2,000 | 24,000 | $3,600 | $2,880 |
| High | 10,000 | 120,000 | $18,000 | $14,400 |

---

## Support

API Status: `https://agent-marketplace-26.preview.emergentagent.com/api/mulerun/`

Questions? Contact NEXUS AI Marketplace support.
