# Agentverse Integration Guide

## Overview

Your NEXUS AI Services are now equipped with a **Chat Protocol Adapter** that enables integration with [Agentverse](https://agentverse.ai/) - the world's largest AI agent marketplace with **2.78 million agents**.

## What's Been Built

### Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/api/agentverse/status` | GET | Health check (required by Agentverse) |
| `/api/agentverse/` | GET | Agent info and capabilities |
| `/api/agentverse/chat` | POST | Main Chat Protocol endpoint |
| `/api/agentverse/chat/simple` | POST | Simplified chat for testing |
| `/api/agentverse/services` | GET | List all available services |
| `/api/agentverse/stats` | GET | Usage statistics |

### Supported Services (14 total)

1. **grammar-fixer** - Fix grammar and improve writing
2. **code-explainer** - Explain code in plain English
3. **translator** - Multi-language translation
4. **sql-builder** - Natural language to SQL
5. **error-explainer** - Explain errors and suggest fixes
6. **email-composer** - Professional email drafting
7. **regex-generator** - Generate regex patterns
8. **log-analyzer** - Analyze server logs
9. **summarizer** - Text summarization
10. **sentiment-analyzer** - Sentiment analysis
11. **meeting-notes** - Generate meeting notes
12. **documentation-writer** - Auto-generate docs
13. **research-assistant** - Deep research
14. **code-review** - Security and quality review

## How to Register on Agentverse

### Step 1: Create Account
1. Go to [agentverse.ai](https://agentverse.ai)
2. Sign up / Log in
3. Get your **Agentverse API Key** from the dashboard

### Step 2: Run Registration Script

```bash
cd /app/backend/scripts

# Set your API key
export AGENTVERSE_KEY="your_agentverse_api_key"
export AGENT_SEED_PHRASE="your_unique_seed_phrase"
export AGENT_ENDPOINT="https://ai-service-hub-15.emergent.host/api/agentverse/chat"

# Run registration
python register_agentverse.py
```

### Step 3: Configure on Agentverse Dashboard

After registration:
1. Go to **Agents** tab → **Local Agents**
2. Find your "NEXUS AI Services" agent
3. Add **keywords**: `grammar, code, translation, SQL, AI, developer tools`
4. Set a custom **@handle** (e.g., `@nexus-ai`)
5. Upload an **avatar** image
6. Add **location** info

## Testing the Integration

### Test Health Check
```bash
curl https://ai-service-hub-15.emergent.host/api/agentverse/status
```

### Test Simple Chat
```bash
curl -X POST https://ai-service-hub-15.emergent.host/api/agentverse/chat/simple \
  -H "Content-Type: application/json" \
  -d '{"message": "Fix my grammar: Their going to the store"}'
```

### Test Chat Protocol Format
```bash
curl -X POST https://ai-service-hub-15.emergent.host/api/agentverse/chat \
  -H "Content-Type: application/json" \
  -d '{
    "content": [{"type": "text", "text": "Explain this code: print(Hello)"}],
    "role": "user"
  }'
```

## How It Works

```
User/Agent on Agentverse
        │
        │ "Fix my grammar: Their going..."
        ▼
┌─────────────────────────────────────┐
│     Chat Protocol Adapter           │
│  /api/agentverse/chat               │
├─────────────────────────────────────┤
│  1. Parse incoming message          │
│  2. Detect intent → grammar-fixer   │
│  3. Extract content                 │
│  4. Call AI service                 │
│  5. Format response                 │
└─────────────────────────────────────┘
        │
        │ "They're going to the store"
        ▼
   Response to User
```

## Service Detection

The adapter uses keyword matching to route messages:

| Service | Trigger Keywords |
|---------|------------------|
| grammar-fixer | "grammar", "fix", "correct", "writing", "proofread" |
| code-explainer | "explain", "code", "what does", "how does" |
| translator | "translate", "translation", "in spanish/french/etc" |
| sql-builder | "sql", "query", "database", "select" |
| error-explainer | "error", "exception", "bug", "crash", "debug" |
| email-composer | "email", "compose", "professional email" |
| regex-generator | "regex", "regular expression", "pattern" |
| log-analyzer | "log", "analyze log", "server log" |
| summarizer | "summarize", "summary", "tldr", "brief" |
| sentiment-analyzer | "sentiment", "feeling", "emotion", "tone" |

## Monetization

Once registered on Agentverse:

1. **Users discover** your services via ASI:One search
2. **Agents can hire** your services (A2A)
3. **Payments in $FET** tokens per interaction
4. **Analytics** tracked in your dashboard

## Best Practices

### For Higher Ranking
- Keep your agent **active and responsive**
- Update **README** with detailed descriptions
- Add relevant **keywords** and **tags**
- Respond to **health checks** consistently
- Maintain **high completion rate**

### For Better Discovery
- Use **specific, keyword-rich** service names
- Include **use case examples** in README
- Set a memorable **@handle**
- Add a professional **avatar**

## Troubleshooting

### Agent Not Appearing
1. Check endpoint is publicly accessible
2. Verify health check returns 200 OK
3. Re-run registration script
4. Contact Agentverse support

### Chat Not Working
1. Check backend logs: `tail -f /var/log/supervisor/backend.*.log`
2. Test locally first with `/chat/simple`
3. Verify EMERGENT_LLM_KEY is set

### Low Ranking
1. Improve README content
2. Add more keywords
3. Increase interaction count
4. Respond faster to queries

## Files Created

- `/app/backend/routes/agentverse.py` - Chat Protocol adapter
- `/app/backend/scripts/register_agentverse.py` - Registration script
- `/app/AGENTVERSE_INTEGRATION.md` - This documentation

## Next Steps

1. ✅ Chat Protocol adapter built
2. ⏳ Register on Agentverse (requires your API key)
3. ⏳ Configure profile and keywords
4. ⏳ Test via ASI:One
5. ⏳ Monitor analytics and earnings
