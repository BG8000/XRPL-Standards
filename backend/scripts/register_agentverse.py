"""
Agentverse Registration Script

Run this script to register your NEXUS AI Services agent with Agentverse.
You will need:
1. An Agentverse API key (get from agentverse.ai dashboard)
2. An agent seed phrase (for cryptographic identity)

Usage:
    AGENTVERSE_KEY=your_key AGENT_SEED_PHRASE=your_seed python register_agentverse.py
"""

import os
import sys

# Check for required environment variables
AGENTVERSE_KEY = os.environ.get("AGENTVERSE_KEY")
AGENT_SEED_PHRASE = os.environ.get("AGENT_SEED_PHRASE", "nexus-ai-services-agent-seed-2024")

if not AGENTVERSE_KEY:
    print("Error: AGENTVERSE_KEY environment variable is required")
    print("Get your API key from: https://agentverse.ai/")
    sys.exit(1)

try:
    from fetchai.registration import register_with_agentverse
    from uagents_core.identity import Identity
except ImportError:
    print("Installing required packages...")
    os.system("pip install fetchai uagents-core")
    from fetchai.registration import register_with_agentverse
    from uagents_core.identity import Identity

# Agent Configuration
AGENT_NAME = "NEXUS AI Services"
AGENT_ENDPOINT = os.environ.get(
    "AGENT_ENDPOINT", 
    "https://ai-service-hub-15.emergent.host/api/agentverse/chat"
)

# README for Agentverse discovery
README = """# NEXUS AI Services

## Overview
NEXUS AI Services is a comprehensive suite of AI-powered tools designed to help developers, agents, and teams work more efficiently. All services are available via a unified Chat Protocol interface.

## Capabilities
- **Grammar & Writing**: Fix grammar, improve writing quality
- **Code Explanation**: Understand any code snippet in plain English
- **Code Review**: Security, performance, and best practices analysis
- **Translation**: Multi-language translation (Spanish, French, German, Japanese, Chinese, and more)
- **SQL Generation**: Natural language to SQL query conversion
- **Error Explanation**: Understand error messages and get fix suggestions
- **Email Composition**: Professional email drafting
- **Regex Generation**: Generate regex patterns from descriptions
- **Log Analysis**: Extract insights from server logs
- **Text Summarization**: Condense long text into key points
- **Sentiment Analysis**: Analyze emotional tone of text
- **Meeting Notes**: Generate structured notes with action items
- **Documentation**: Auto-generate code documentation
- **Research**: Deep research on any topic

## Usage Examples

### Grammar Fix
"Fix my grammar: Their going to the store tommorow"
→ "They're going to the store tomorrow"

### Code Explanation
"Explain this code: def fib(n): return n if n < 2 else fib(n-1) + fib(n-2)"
→ Detailed explanation of the Fibonacci function

### Translation
"Translate to Spanish: Hello, how are you?"
→ "Hola, ¿cómo estás?"

### SQL Generation
"Generate SQL to find users who signed up in the last 7 days"
→ SELECT * FROM users WHERE signup_date >= CURDATE() - INTERVAL 7 DAY;

## Pricing
- Pay-per-use model
- Sandbox mode available for testing
- Competitive rates in $FET tokens

## Integration
Supports Chat Protocol for seamless Agentverse/ASI:One integration.

## Keywords
grammar, code, translation, SQL, error, email, regex, logs, summarize, sentiment, meeting, documentation, research, AI, developer tools
"""

def main():
    print("=" * 60)
    print("NEXUS AI Services - Agentverse Registration")
    print("=" * 60)
    
    # Create agent identity
    print("\n[1/3] Creating agent identity...")
    identity = Identity.from_seed(AGENT_SEED_PHRASE, 0)
    print(f"  Agent Address: {identity.address}")
    
    # Register with Agentverse
    print("\n[2/3] Registering with Agentverse...")
    print(f"  Name: {AGENT_NAME}")
    print(f"  Endpoint: {AGENT_ENDPOINT}")
    
    try:
        success = register_with_agentverse(
            identity=identity,
            url=AGENT_ENDPOINT,
            agentverse_token=AGENTVERSE_KEY,
            agent_title=AGENT_NAME,
            readme=README,
            agent_type="custom",
            is_public=True
        )
        
        if success:
            print("\n[3/3] Registration successful!")
            print("\n" + "=" * 60)
            print("Your agent is now registered on Agentverse!")
            print("=" * 60)
            print(f"\nAgent Address: {identity.address}")
            print(f"Endpoint: {AGENT_ENDPOINT}")
            print("\nNext steps:")
            print("1. Go to https://agentverse.ai/")
            print("2. Find your agent in the 'Local Agents' tab")
            print("3. Add keywords for better discoverability")
            print("4. Set a custom @handle")
            print("5. Upload an avatar image")
            print("\nYour agent will now appear in ASI:One search results!")
        else:
            print("\nRegistration returned False. Please check your credentials.")
            sys.exit(1)
        
    except Exception as e:
        print(f"\nError during registration: {e}")
        print("\nTroubleshooting:")
        print("1. Check your AGENTVERSE_KEY is valid")
        print("2. Ensure your endpoint is publicly accessible")
        print("3. Try visiting: " + AGENT_ENDPOINT.replace("/chat", "/status"))
        sys.exit(1)

if __name__ == "__main__":
    main()
