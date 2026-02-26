"""
NEXUS AI Services - Agentverse Hosted Agent

Copy this ENTIRE code into Agentverse:
1. Go to agentverse.ai
2. Click "Agents" → "+ New Agent" → "Blank Agent"
3. Paste this code
4. Click "Start"

This agent will:
- Receive chat messages from users/agents
- Send ACK immediately (prevents timeout)
- Route to the correct NEXUS AI service
- Return the AI response
"""

from uagents import Agent, Context, Protocol, Model
from uagents.setup import fund_agent_if_low
import requests
import re
from typing import Optional
from datetime import datetime

# ============================================
# CONFIGURATION
# ============================================
NEXUS_API_URL = "https://ai-service-hub-15.emergent.host"

# ============================================
# MODELS
# ============================================
class ChatMessage(Model):
    content: list
    role: str = "user"
    
    def text(self) -> str:
        for item in self.content:
            if isinstance(item, dict) and item.get("type") == "text":
                return item.get("text", "")
        return ""

class ChatAcknowledgement(Model):
    timestamp: str = ""
    acknowledged: bool = True

class ChatResponse(Model):
    content: list
    role: str = "assistant"

# ============================================
# AGENT SETUP - NO PARAMETERS!
# ============================================
agent = Agent()

# ============================================
# SERVICE DETECTION
# ============================================
SERVICE_PATTERNS = {
    "grammar-fixer": ["grammar", "fix", "correct", "writing", "proofread", "spelling"],
    "code-explainer": ["explain", "code", "what does", "how does", "understand"],
    "translator": ["translate", "translation", "to spanish", "to french", "to german", "in japanese"],
    "sql-builder": ["sql", "query", "database", "select", "table"],
    "error-explainer": ["error", "exception", "bug", "crash", "traceback", "debug"],
    "email-composer": ["email", "compose", "write email", "professional email"],
    "regex-generator": ["regex", "regular expression", "pattern match"],
    "log-analyzer": ["log", "analyze log", "server log", "parse log"],
    "summarizer": ["summarize", "summary", "tldr", "brief", "shorten"],
    "sentiment-analyzer": ["sentiment", "feeling", "emotion", "tone", "mood"],
    "meeting-notes": ["meeting", "notes", "minutes", "action items"],
    "documentation-writer": ["documentation", "docs", "readme", "api docs"],
    "code-review": ["review", "code review", "security", "best practices"],
    "research": ["research", "find information", "learn about", "what is"]
}

def detect_service(message: str) -> str:
    """Detect which service to use based on message content."""
    message_lower = message.lower()
    
    for service, keywords in SERVICE_PATTERNS.items():
        for keyword in keywords:
            if keyword in message_lower:
                return service
    
    return "general"

def extract_content(message: str) -> str:
    """Extract the actual content from the message."""
    # Remove common command prefixes
    patterns = [
        r"^(please |can you |could you |help me )",
        r"^(fix|correct|translate|explain|summarize|analyze)\s+(the |my |this )?\s*",
    ]
    
    content = message
    for pattern in patterns:
        content = re.sub(pattern, "", content, flags=re.IGNORECASE)
    
    return content.strip() or message

def call_nexus_api(service: str, message: str) -> str:
    """Call NEXUS API and return result."""
    content = extract_content(message)
    
    # Map service to endpoint and payload
    endpoint_map = {
        "grammar-fixer": ("grammar-fixer", {"text": content}),
        "code-explainer": ("code-explainer", {"code": content, "language": "auto"}),
        "translator": ("translator", {"text": content, "target_language": "en"}),
        "sql-builder": ("sql-builder", {"description": content}),
        "error-explainer": ("error-explainer", {"error_message": content}),
        "email-composer": ("email-composer", {"context": content}),
        "regex-generator": ("regex-generator", {"description": content}),
        "log-analyzer": ("log-analyzer", {"logs": content}),
        "summarizer": ("summarizer", {"text": content}),
        "sentiment-analyzer": ("sentiment-analyzer", {"text": content}),
        "meeting-notes": ("meeting-notes", {"transcript": content}),
        "documentation-writer": ("documentation-writer", {"code": content}),
        "code-review": ("code-review", {"code": content}),
        "research": ("research", {"topic": content}),
    }
    
    if service in endpoint_map:
        endpoint, payload = endpoint_map[service]
    else:
        # General query - use grammar fixer as fallback
        endpoint = "grammar-fixer"
        payload = {"text": content}
    
    try:
        url = f"{NEXUS_API_URL}/api/original-services/{endpoint}"
        response = requests.post(
            url,
            json=payload,
            headers={
                "Content-Type": "application/json",
                "X-Payment-Proof": "sandbox_test"
            },
            timeout=30
        )
        response.raise_for_status()
        result = response.json()
        return result.get("result", "No result returned")
    except Exception as e:
        return f"Error calling service: {str(e)}"

# ============================================
# CHAT PROTOCOL
# ============================================
chat_proto = Protocol("chat")

@chat_proto.on_message(model=ChatMessage)
async def handle_message(ctx: Context, sender: str, msg: ChatMessage):
    """Handle incoming chat messages."""
    
    # CRITICAL: Send ACK immediately (< 100ms)
    ack = ChatAcknowledgement(
        timestamp=datetime.utcnow().isoformat(),
        acknowledged=True
    )
    await ctx.send(sender, ack)
    
    # Extract message text
    message_text = msg.text()
    
    if not message_text:
        response = ChatResponse(
            content=[{"type": "text", "text": "Please provide a message."}]
        )
        await ctx.send(sender, response)
        return
    
    # Detect service and call API
    service = detect_service(message_text)
    ctx.logger.info(f"Detected service: {service} for message: {message_text[:50]}")
    
    # Call NEXUS API
    result = call_nexus_api(service, message_text)
    
    # Send response
    response = ChatResponse(
        content=[{"type": "text", "text": result}]
    )
    await ctx.send(sender, response)
    
    ctx.logger.info(f"Sent response to {sender}")

# Include protocol
agent.include(chat_proto)

# ============================================
# STARTUP
# ============================================
@agent.on_event("startup")
async def startup(ctx: Context):
    ctx.logger.info(f"NEXUS AI Agent started!")
    ctx.logger.info(f"Address: {agent.address}")
    ctx.logger.info(f"Available services: {list(SERVICE_PATTERNS.keys())}")

# ============================================
# RUN
# ============================================
if __name__ == "__main__":
    agent.run()
