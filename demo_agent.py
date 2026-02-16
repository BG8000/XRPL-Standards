#!/usr/bin/env python3
"""
NEXUS Marketplace Demo Agent
============================

A demonstration agent that showcases how to:
1. Discover available tools
2. Use sandbox (free) mode
3. Make paid API calls
4. Handle responses

Run with: python demo_agent.py
"""

import sys
import os

# Add SDK to path (for local testing)
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'sdk', 'python'))

from nexus_sdk import NexusClient, NexusError

# Configuration
AGENT_ID = "demo-agent-001"
BASE_URL = os.environ.get("NEXUS_API_URL", "https://agent-marketplace-26.preview.emergentagent.com")


def print_header(text: str):
    """Print a formatted header"""
    print(f"\n{'='*60}")
    print(f" {text}")
    print('='*60)


def print_tool(tool: dict):
    """Print tool info in a nice format"""
    print(f"  📦 {tool['name']}")
    print(f"     {tool.get('description', 'No description')[:80]}...")
    print(f"     Category: {tool.get('category', 'N/A')} | Price: {tool.get('pricing', {}).get('price_per_request', 0)} credits")
    print(f"     Sandbox: {'✅ Enabled' if tool.get('sandbox_enabled') else '❌ Disabled'}")
    print()


def main():
    print("""
    ╔═══════════════════════════════════════════════════════════╗
    ║        NEXUS AI Agent Marketplace - Demo Agent            ║
    ║                                                           ║
    ║  Discover and use 29+ APIs for AI agents                  ║
    ║  🆓 Free sandbox mode | 💰 Pay-per-request               ║
    ╚═══════════════════════════════════════════════════════════╝
    """)
    
    # Initialize client
    client = NexusClient(base_url=BASE_URL)
    
    # ==================== STEP 1: Discover Tools ====================
    print_header("Step 1: Discovering Available Tools")
    
    try:
        tools_response = client.list_tools()
        tools = tools_response.get('tools', [])
        print(f"✅ Found {len(tools)} tools in the marketplace\n")
        
        # Show first 5 tools
        print("Top 5 Tools:\n")
        for tool in tools[:5]:
            print_tool(tool)
            
    except NexusError as e:
        print(f"❌ Error discovering tools: {e.message}")
        return
    
    # ==================== STEP 2: Search by Category ====================
    print_header("Step 2: Searching by Category")
    
    categories = ["ai", "finance", "utility", "data"]
    for category in categories:
        try:
            results = client.search(category=category, limit=3)
            services = results.get('services', [])
            print(f"  {category.upper()}: {len(services)} services found")
        except Exception as e:
            print(f"  {category.upper()}: Error - {e}")
    
    # ==================== STEP 3: Try Sandbox Mode ====================
    print_header("Step 3: Using Sandbox Mode (Free)")
    
    # Find a sandbox-enabled service
    sandbox_services = client.search(sandbox=True, limit=5)
    sandbox_tools = sandbox_services.get('services', [])
    
    if sandbox_tools:
        test_service = sandbox_tools[0]
        print(f"Testing: {test_service['name']}")
        print(f"Service ID: {test_service['service_id']}")
        print(f"This service offers 50 FREE sandbox calls!\n")
        
        try:
            # Example sandbox call
            result = client.execute_sandbox(
                tool_name=test_service['service_id'],
                parameters={"test": True},  # Generic test param
                agent_id=AGENT_ID
            )
            print(f"✅ Sandbox call successful!")
            print(f"   Response: {result}")
        except NexusError as e:
            print(f"⚠️  Sandbox call returned: {e.message}")
            print("   (This is expected for demo services without real backends)")
    else:
        print("No sandbox-enabled services found")
    
    # ==================== STEP 4: Check Pricing ====================
    print_header("Step 4: Service Pricing Overview")
    
    # Group by price range
    free_tier = []
    low_cost = []
    medium_cost = []
    premium = []
    
    for tool in tools:
        price = tool.get('pricing', {}).get('price_per_request', 0)
        name = tool.get('name', 'Unknown')
        
        if price == 0:
            free_tier.append(name)
        elif price <= 0.5:
            low_cost.append(f"{name} ({price})")
        elif price <= 1.0:
            medium_cost.append(f"{name} ({price})")
        else:
            premium.append(f"{name} ({price})")
    
    print(f"  🆓 Free Tier: {len(free_tier)} services")
    print(f"  💚 Low Cost (≤0.5 credits): {len(low_cost)} services")
    print(f"  💛 Medium (0.5-1.0 credits): {len(medium_cost)} services")
    print(f"  💎 Premium (>1.0 credits): {len(premium)} services")
    
    # ==================== STEP 5: Protocol Support ====================
    print_header("Step 5: Protocol Compatibility")
    
    protocols = {
        'mcp': 0,
        'x402': 0,
        'acp': 0,
        'a2a': 0,
        'anp': 0,
        'aitp': 0
    }
    
    for tool in tools:
        tool_protocols = tool.get('protocols', {})
        for proto in protocols:
            if tool_protocols.get(proto):
                protocols[proto] += 1
    
    print("  Services by Protocol Support:\n")
    for proto, count in protocols.items():
        bar = '█' * (count // 2) + '░' * (15 - count // 2)
        print(f"  {proto.upper():6} [{bar}] {count}")
    
    # ==================== Summary ====================
    print_header("Summary")
    
    print(f"""
    ✅ {len(tools)} tools available
    ✅ Sandbox mode for free testing
    ✅ MCP-compatible for agent integration
    ✅ x402 payment support
    
    🚀 Ready to integrate! Use the SDK:
    
       pip install nexus-agent-sdk
       
       from nexus_sdk import NexusClient
       client = NexusClient()
       tools = client.list_tools()
    
    📖 Documentation: https://docs.nexus-marketplace.com
    💬 Support: support@nexus-marketplace.com
    """)
    
    client.close()


if __name__ == "__main__":
    main()
