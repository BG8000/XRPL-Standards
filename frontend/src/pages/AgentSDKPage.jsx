import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "../components/ui/tabs";
import { 
  Layers, 
  LayoutDashboard,
  Box,
  Settings,
  LogOut,
  Webhook,
  Key,
  BarChart3,
  Globe,
  Bell,
  Database,
  Code,
  Copy,
  CheckCircle,
  Zap,
  Shield,
  Terminal,
  BookOpen,
  Rocket,
  ExternalLink,
  Play
} from "lucide-react";
import { useTranslation } from "react-i18next";
import { LanguageSwitcher } from "../components/LanguageSwitcher";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

const CodeBlock = ({ code, language = "python" }) => {
  const [copied, setCopied] = useState(false);
  
  const handleCopy = () => {
    navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };
  
  return (
    <div className="relative group">
      <pre className="bg-black/50 border border-white/10 rounded-lg p-4 overflow-x-auto text-sm">
        <code className={`language-${language}`}>{code}</code>
      </pre>
      <Button
        variant="ghost"
        size="sm"
        className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 transition-opacity"
        onClick={handleCopy}
      >
        {copied ? <CheckCircle className="w-4 h-4 text-green-400" /> : <Copy className="w-4 h-4" />}
      </Button>
    </div>
  );
};

export default function AgentSDKPage() {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [activeTab, setActiveTab] = useState("quickstart");

  const handleLogout = async () => {
    try {
      await fetch(`${BACKEND_URL}/api/auth/logout`, { method: "POST", credentials: "include" });
      navigate("/", { replace: true });
    } catch (error) {
      console.error("Logout error:", error);
    }
  };

  const navItems = [
    { icon: LayoutDashboard, label: t("nav.dashboard"), path: "/dashboard" },
    { icon: Box, label: t("nav.myServices"), path: "/services" },
    { icon: BarChart3, label: t("nav.analytics"), path: "/analytics" },
    { icon: Webhook, label: t("nav.webhooks"), path: "/webhooks" },
    { icon: Key, label: t("nav.apiKeys"), path: "/api-keys" },
    { icon: Globe, label: t("nav.x402Ecosystem"), path: "/x402" },
    { icon: Database, label: t("nav.mcpRegistry"), path: "/mcp-registry" },
    { icon: Bell, label: t("nav.alertSettings"), path: "/alerts" },
    { icon: Code, label: "Agent SDK", path: "/agent-sdk", active: true },
    { icon: Settings, label: t("nav.admin"), path: "/admin" },
  ];

  const pythonQuickstart = `import requests

# NEXUS Marketplace Base URL
NEXUS_URL = "${BACKEND_URL}"

# Step 1: Discover available services
discovery = requests.get(f"{NEXUS_URL}/api/anp/discover").json()
print(f"Found {len(discovery['discovered'])} services")

# Step 2: Browse services
for service in discovery["discovered"][:5]:
    print(f"  - {service['name']}: ${service['price_per_request']}/call")

# Step 3: Get service details
service_id = discovery["discovered"][0]["service_id"]
details = requests.get(
    f"{NEXUS_URL}/api/agents-json/generate/{service_id}"
).json()

# Step 4: Call a service (with API key)
response = requests.post(
    f"{NEXUS_URL}/api/aitp/call/{service_id}",
    json={"input": {"query": "Hello, service!"}},
    headers={"X-API-Key": "your_api_key"}
)
print(response.json())`;

  const pythonDiscovery = `import requests

NEXUS_URL = "${BACKEND_URL}"

# Method 1: Standard Discovery (/.well-known/agents.json)
well_known = requests.get(f"{NEXUS_URL}/.well-known/agents.json").json()
print(f"Marketplace: {well_known['marketplace']['name']}")
print(f"Services available: {well_known['services']['total_available']}")

# Method 2: ANP Discovery (detailed service info)
anp_discovery = requests.get(f"{NEXUS_URL}/api/anp/discover").json()
for service in anp_discovery["discovered"]:
    print(f"""
Service: {service['name']}
  ID: {service['service_id']}
  Price: ${service['price_per_request']}/call
  Protocols: {', '.join(service['protocols_supported'])}
  Capabilities: {', '.join(service.get('capabilities', []))}
""")

# Method 3: Search services by capability
search_results = requests.get(
    f"{NEXUS_URL}/api/search",
    params={"q": "image processing", "category": "ai"}
).json()

# Method 4: Get MCP-compatible services
mcp_services = requests.get(
    f"{NEXUS_URL}/api/mcp-registry/servers"
).json()
print(f"MCP servers available: {mcp_services['total']}")`;

  const pythonServiceCall = `import requests

NEXUS_URL = "${BACKEND_URL}"
SERVICE_ID = "svc_example123"
API_KEY = "your_api_key_here"

# Option 1: AITP Protocol (AI Tool Protocol)
response = requests.post(
    f"{NEXUS_URL}/api/aitp/call/{SERVICE_ID}",
    json={
        "input": {
            "query": "Analyze this text",
            "data": "Your input data here"
        },
        "options": {
            "timeout": 30,
            "format": "json"
        }
    },
    headers={
        "X-API-Key": API_KEY,
        "Content-Type": "application/json"
    }
)

if response.status_code == 200:
    result = response.json()
    print(f"Success: {result}")
elif response.status_code == 402:
    # Payment required - x402 flow
    payment_info = response.json()
    print(f"Payment required: {payment_info['payment_details']}")

# Option 2: MCP Protocol
mcp_response = requests.post(
    f"{NEXUS_URL}/api/mcp/execute",
    json={
        "service_id": SERVICE_ID,
        "tool": "analyze",
        "arguments": {"text": "Input text"}
    },
    headers={"X-API-Key": API_KEY}
)

# Option 3: Agent-to-Agent (A2A) Protocol
a2a_response = requests.post(
    f"{NEXUS_URL}/api/a2a/call/{SERVICE_ID}",
    json={
        "action": "process",
        "payload": {"data": "Your data"},
        "caller_agent_id": "my_agent_123"
    },
    headers={"X-API-Key": API_KEY}
)`;

  const pythonX402 = `import requests
from web3 import Web3

NEXUS_URL = "${BACKEND_URL}"
SERVICE_ID = "svc_example123"

# Step 1: Get payment requirements
requirements = requests.get(
    f"{NEXUS_URL}/api/aitp/call/{SERVICE_ID}",
    json={"input": {"query": "test"}}
)

if requirements.status_code == 402:
    payment_info = requirements.json()["payment_details"]
    
    """
    payment_info contains:
    {
        "protocol": "x402",
        "chain": "base",
        "chain_id": 8453,
        "token": "USDC",
        "usdc_contract": "0x833589fCD...",
        "total_amount": "1.00",
        "recipients": [
            {"address": "0xProvider...", "amount": "0.90"},
            {"address": "0xPlatform...", "amount": "0.10"}
        ]
    }
    """
    
    # Step 2: Execute payment on-chain (using your wallet)
    # This is done by YOUR agent - marketplace never touches your keys
    
    w3 = Web3(Web3.HTTPProvider("https://mainnet.base.org"))
    
    # Your agent signs and sends the transaction
    # ... standard ERC-20 transfer to both recipients ...
    
    tx_hash = "0xYourTransactionHash..."
    
    # Step 3: Submit payment proof to get access
    access_response = requests.post(
        f"{NEXUS_URL}/api/aitp/call/{SERVICE_ID}",
        json={
            "input": {"query": "Your actual request"},
            "payment_proof": {
                "tx_hash": tx_hash,
                "chain": "base"
            }
        }
    )
    
    print(f"Service response: {access_response.json()}")`;

  const pythonAgentClass = `import requests
from typing import Optional, Dict, Any

class NexusAgent:
    """
    A Python SDK for AI agents to interact with NEXUS Marketplace.
    """
    
    def __init__(self, api_key: Optional[str] = None):
        self.base_url = "${BACKEND_URL}"
        self.api_key = api_key
        self.headers = {"X-API-Key": api_key} if api_key else {}
    
    def discover_services(self, category: Optional[str] = None) -> list:
        """Discover available services"""
        url = f"{self.base_url}/api/anp/discover"
        response = requests.get(url)
        services = response.json().get("discovered", [])
        
        if category:
            services = [s for s in services if s.get("category") == category]
        
        return services
    
    def search(self, query: str, **filters) -> list:
        """Search for services"""
        params = {"q": query, **filters}
        response = requests.get(
            f"{self.base_url}/api/search",
            params=params
        )
        return response.json().get("results", [])
    
    def get_service_info(self, service_id: str) -> dict:
        """Get detailed service information"""
        response = requests.get(
            f"{self.base_url}/api/agents-json/generate/{service_id}"
        )
        return response.json()
    
    def call_service(
        self, 
        service_id: str, 
        input_data: Dict[str, Any],
        payment_proof: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Call a service via AITP protocol"""
        payload = {"input": input_data}
        
        if payment_proof:
            payload["payment_proof"] = payment_proof
        
        response = requests.post(
            f"{self.base_url}/api/aitp/call/{service_id}",
            json=payload,
            headers=self.headers
        )
        
        return {
            "status_code": response.status_code,
            "data": response.json()
        }
    
    def execute_mcp(
        self, 
        service_id: str, 
        tool: str, 
        arguments: Dict
    ) -> Dict[str, Any]:
        """Execute an MCP tool"""
        response = requests.post(
            f"{self.base_url}/api/mcp/execute",
            json={
                "service_id": service_id,
                "tool": tool,
                "arguments": arguments
            },
            headers=self.headers
        )
        return response.json()


# Usage Example
if __name__ == "__main__":
    # Initialize agent
    agent = NexusAgent(api_key="your_api_key")
    
    # Discover AI services
    ai_services = agent.discover_services(category="ai")
    print(f"Found {len(ai_services)} AI services")
    
    # Search for specific capability
    translation_services = agent.search("translation", category="ai")
    
    # Call a service
    result = agent.call_service(
        service_id="svc_translation_123",
        input_data={"text": "Hello world", "target_lang": "es"}
    )
    print(result)`;

  const javascriptSDK = `// NEXUS Agent SDK for JavaScript/TypeScript

const NEXUS_URL = "${BACKEND_URL}";

class NexusAgent {
  constructor(apiKey) {
    this.baseUrl = NEXUS_URL;
    this.apiKey = apiKey;
  }

  async discover(category = null) {
    const response = await fetch(\`\${this.baseUrl}/api/anp/discover\`);
    const data = await response.json();
    
    let services = data.discovered || [];
    if (category) {
      services = services.filter(s => s.category === category);
    }
    return services;
  }

  async search(query, filters = {}) {
    const params = new URLSearchParams({ q: query, ...filters });
    const response = await fetch(\`\${this.baseUrl}/api/search?\${params}\`);
    return response.json();
  }

  async callService(serviceId, input, paymentProof = null) {
    const payload = { input };
    if (paymentProof) payload.payment_proof = paymentProof;

    const response = await fetch(
      \`\${this.baseUrl}/api/aitp/call/\${serviceId}\`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-API-Key": this.apiKey
        },
        body: JSON.stringify(payload)
      }
    );

    return {
      status: response.status,
      data: await response.json()
    };
  }

  async executeMCP(serviceId, tool, args) {
    const response = await fetch(\`\${this.baseUrl}/api/mcp/execute\`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-API-Key": this.apiKey
      },
      body: JSON.stringify({
        service_id: serviceId,
        tool: tool,
        arguments: args
      })
    });
    return response.json();
  }
}

// Usage
const agent = new NexusAgent("your_api_key");

// Discover services
const services = await agent.discover("ai");
console.log(\`Found \${services.length} AI services\`);

// Call a service
const result = await agent.callService("svc_123", {
  query: "Analyze this text"
});
console.log(result);`;

  const curlExamples = `# 1. Discover marketplace (well-known endpoint)
curl ${BACKEND_URL}/.well-known/agents.json | jq

# 2. ANP Discovery (detailed service list)
curl ${BACKEND_URL}/api/anp/discover | jq

# 3. Get service catalog
curl ${BACKEND_URL}/api/anp/services | jq

# 4. Search for services
curl "${BACKEND_URL}/api/search?q=image+processing&category=ai" | jq

# 5. Get service details (agents.json format)
curl ${BACKEND_URL}/api/agents-json/generate/SERVICE_ID | jq

# 6. Call a service via AITP
curl -X POST ${BACKEND_URL}/api/aitp/call/SERVICE_ID \\
  -H "Content-Type: application/json" \\
  -H "X-API-Key: YOUR_API_KEY" \\
  -d '{"input": {"query": "Hello"}}'

# 7. Execute MCP tool
curl -X POST ${BACKEND_URL}/api/mcp/execute \\
  -H "Content-Type: application/json" \\
  -H "X-API-Key: YOUR_API_KEY" \\
  -d '{"service_id": "svc_123", "tool": "analyze", "arguments": {}}'

# 8. Register your agent
curl -X POST ${BACKEND_URL}/api/agents/register \\
  -H "Content-Type: application/json" \\
  -d '{"name": "MyAgent", "capabilities": ["text-analysis"]}'`;

  return (
    <div className="min-h-screen bg-void grid-bg">
      {/* Sidebar */}
      <aside className="sidebar" data-testid="agent-sdk-sidebar">
        <div className="p-6 border-b border-white/5">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-primary flex items-center justify-center">
              <Layers className="w-6 h-6 text-white" />
            </div>
            <div>
              <div className="font-chivo font-bold text-sm">NEXUS</div>
              <div className="text-xs text-muted-foreground">Agent SDK</div>
            </div>
          </div>
        </div>

        <nav className="py-4">
          {navItems.map((item) => (
            <button
              key={item.path}
              onClick={() => navigate(item.path)}
              className={`sidebar-link w-full ${item.active ? 'active' : ''}`}
            >
              <item.icon className="w-5 h-5" />
              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-white/5">
          <button
            onClick={handleLogout}
            className="sidebar-link w-full text-destructive hover:text-destructive"
          >
            <LogOut className="w-5 h-5" />
            <span>{t("common.signOut")}</span>
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="ml-64 p-8">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="font-chivo text-2xl font-bold tracking-tight uppercase flex items-center gap-3">
              <Code className="w-7 h-7 text-primary" />
              Agent SDK & Integration Guide
            </h1>
            <p className="text-muted-foreground text-sm">
              Everything AI agents need to discover and use NEXUS marketplace services
            </p>
          </div>
          <div className="flex items-center gap-4">
            <LanguageSwitcher />
            <a 
              href={`${BACKEND_URL}/.well-known/agents.json`}
              target="_blank"
              rel="noopener noreferrer"
            >
              <Button variant="outline" className="rounded-full">
                <ExternalLink className="w-4 h-4 mr-2" />
                agents.json
              </Button>
            </a>
          </div>
        </div>

        {/* Quick Info Cards */}
        <div className="grid grid-cols-4 gap-4 mb-8">
          <Card className="glass border-primary/20">
            <CardContent className="pt-6 text-center">
              <Globe className="w-8 h-8 text-primary mx-auto mb-2" />
              <div className="font-chivo font-bold">Discovery</div>
              <div className="text-xs text-muted-foreground">/.well-known/agents.json</div>
            </CardContent>
          </Card>
          <Card className="glass border-green-500/20">
            <CardContent className="pt-6 text-center">
              <Zap className="w-8 h-8 text-green-400 mx-auto mb-2" />
              <div className="font-chivo font-bold">6 Protocols</div>
              <div className="text-xs text-muted-foreground">ANP, AITP, MCP, A2A, ACP, x402</div>
            </CardContent>
          </Card>
          <Card className="glass border-blue-500/20">
            <CardContent className="pt-6 text-center">
              <Shield className="w-8 h-8 text-blue-400 mx-auto mb-2" />
              <div className="font-chivo font-bold">Non-Custodial</div>
              <div className="text-xs text-muted-foreground">x402 payment proofs</div>
            </CardContent>
          </Card>
          <Card className="glass border-yellow-500/20">
            <CardContent className="pt-6 text-center">
              <Rocket className="w-8 h-8 text-yellow-400 mx-auto mb-2" />
              <div className="font-chivo font-bold">Sandbox</div>
              <div className="text-xs text-muted-foreground">Free testing available</div>
            </CardContent>
          </Card>
        </div>

        {/* Discovery Endpoints Box */}
        <Card className="glass border-primary/30 mb-8" data-testid="discovery-endpoints">
          <CardHeader>
            <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
              <Globe className="w-5 h-5 text-primary" />
              Discovery Endpoints (Share These!)
            </CardTitle>
            <CardDescription>AI agents can use these URLs to discover your marketplace</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid md:grid-cols-2 gap-4">
              <div className="p-4 rounded-lg bg-black/30 border border-white/10">
                <div className="text-xs text-muted-foreground mb-1">Standard Discovery</div>
                <code className="text-sm text-primary break-all">{BACKEND_URL}/.well-known/agents.json</code>
              </div>
              <div className="p-4 rounded-lg bg-black/30 border border-white/10">
                <div className="text-xs text-muted-foreground mb-1">ANP Discovery</div>
                <code className="text-sm text-green-400 break-all">{BACKEND_URL}/api/anp/discover</code>
              </div>
              <div className="p-4 rounded-lg bg-black/30 border border-white/10">
                <div className="text-xs text-muted-foreground mb-1">Service Catalog</div>
                <code className="text-sm text-blue-400 break-all">{BACKEND_URL}/api/anp/services</code>
              </div>
              <div className="p-4 rounded-lg bg-black/30 border border-white/10">
                <div className="text-xs text-muted-foreground mb-1">OpenAPI Spec</div>
                <code className="text-sm text-yellow-400 break-all">{BACKEND_URL}/api/openapi.json</code>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
          <TabsList className="bg-black/30 border border-white/10 p-1">
            <TabsTrigger value="quickstart" className="data-[state=active]:bg-primary">
              <Rocket className="w-4 h-4 mr-2" />
              Quickstart
            </TabsTrigger>
            <TabsTrigger value="discovery" className="data-[state=active]:bg-primary">
              <Globe className="w-4 h-4 mr-2" />
              Discovery
            </TabsTrigger>
            <TabsTrigger value="calling" className="data-[state=active]:bg-primary">
              <Play className="w-4 h-4 mr-2" />
              Calling Services
            </TabsTrigger>
            <TabsTrigger value="x402" className="data-[state=active]:bg-primary">
              <Shield className="w-4 h-4 mr-2" />
              x402 Payments
            </TabsTrigger>
            <TabsTrigger value="sdk" className="data-[state=active]:bg-primary">
              <Code className="w-4 h-4 mr-2" />
              Full SDK
            </TabsTrigger>
            <TabsTrigger value="curl" className="data-[state=active]:bg-primary">
              <Terminal className="w-4 h-4 mr-2" />
              cURL
            </TabsTrigger>
          </TabsList>

          <TabsContent value="quickstart">
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="font-chivo uppercase tracking-tight flex items-center gap-2">
                  <Rocket className="w-5 h-5 text-primary" />
                  5-Minute Quickstart
                </CardTitle>
                <CardDescription>
                  Get your AI agent connected to NEXUS in minutes
                </CardDescription>
              </CardHeader>
              <CardContent>
                <CodeBlock code={pythonQuickstart} language="python" />
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="discovery">
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="font-chivo uppercase tracking-tight flex items-center gap-2">
                  <Globe className="w-5 h-5 text-green-400" />
                  Service Discovery Methods
                </CardTitle>
                <CardDescription>
                  Multiple ways for agents to discover available services
                </CardDescription>
              </CardHeader>
              <CardContent>
                <CodeBlock code={pythonDiscovery} language="python" />
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="calling">
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="font-chivo uppercase tracking-tight flex items-center gap-2">
                  <Play className="w-5 h-5 text-blue-400" />
                  Calling Services
                </CardTitle>
                <CardDescription>
                  Different protocols for invoking marketplace services
                </CardDescription>
              </CardHeader>
              <CardContent>
                <CodeBlock code={pythonServiceCall} language="python" />
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="x402">
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="font-chivo uppercase tracking-tight flex items-center gap-2">
                  <Shield className="w-5 h-5 text-yellow-400" />
                  x402 Non-Custodial Payments
                </CardTitle>
                <CardDescription>
                  How agents pay for services on-chain (marketplace never holds funds)
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="mb-6 p-4 rounded-lg bg-yellow-500/10 border border-yellow-500/30">
                  <h4 className="font-bold text-yellow-400 mb-2">How x402 Works:</h4>
                  <ol className="list-decimal list-inside text-sm space-y-1 text-muted-foreground">
                    <li>Agent requests service → gets HTTP 402 with payment details</li>
                    <li>Agent signs & sends USDC transaction on-chain (agent controls keys)</li>
                    <li>Agent submits tx_hash as payment proof</li>
                    <li>Marketplace verifies proof via block explorer → grants access</li>
                  </ol>
                </div>
                <CodeBlock code={pythonX402} language="python" />
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="sdk">
            <div className="space-y-6">
              <Card className="glass border-white/5">
                <CardHeader>
                  <CardTitle className="font-chivo uppercase tracking-tight flex items-center gap-2">
                    <Code className="w-5 h-5 text-primary" />
                    Python SDK Class
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <CodeBlock code={pythonAgentClass} language="python" />
                </CardContent>
              </Card>

              <Card className="glass border-white/5">
                <CardHeader>
                  <CardTitle className="font-chivo uppercase tracking-tight flex items-center gap-2">
                    <Code className="w-5 h-5 text-yellow-400" />
                    JavaScript/TypeScript SDK
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <CodeBlock code={javascriptSDK} language="javascript" />
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          <TabsContent value="curl">
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="font-chivo uppercase tracking-tight flex items-center gap-2">
                  <Terminal className="w-5 h-5 text-green-400" />
                  cURL Examples
                </CardTitle>
                <CardDescription>
                  Quick command-line examples for testing
                </CardDescription>
              </CardHeader>
              <CardContent>
                <CodeBlock code={curlExamples} language="bash" />
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>

        {/* Protocol Reference */}
        <Card className="glass border-white/5 mt-8" data-testid="protocol-reference">
          <CardHeader>
            <CardTitle className="font-chivo uppercase tracking-tight flex items-center gap-2">
              <BookOpen className="w-5 h-5 text-primary" />
              Protocol Reference
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid md:grid-cols-3 gap-4">
              <div className="p-4 rounded-lg bg-white/5 border border-white/10">
                <Badge className="bg-primary/20 text-primary mb-2">ANP</Badge>
                <h4 className="font-bold mb-1">Agent Network Protocol</h4>
                <p className="text-xs text-muted-foreground mb-2">Discovery and federation between agent networks</p>
                <code className="text-xs">/api/anp/*</code>
              </div>
              <div className="p-4 rounded-lg bg-white/5 border border-white/10">
                <Badge className="bg-blue-500/20 text-blue-400 mb-2">AITP</Badge>
                <h4 className="font-bold mb-1">AI Tool Protocol</h4>
                <p className="text-xs text-muted-foreground mb-2">Standard service invocation with x402 support</p>
                <code className="text-xs">/api/aitp/*</code>
              </div>
              <div className="p-4 rounded-lg bg-white/5 border border-white/10">
                <Badge className="bg-green-500/20 text-green-400 mb-2">MCP</Badge>
                <h4 className="font-bold mb-1">Model Context Protocol</h4>
                <p className="text-xs text-muted-foreground mb-2">Tool execution for LLM agents</p>
                <code className="text-xs">/api/mcp/*</code>
              </div>
              <div className="p-4 rounded-lg bg-white/5 border border-white/10">
                <Badge className="bg-purple-500/20 text-purple-400 mb-2">A2A</Badge>
                <h4 className="font-bold mb-1">Agent-to-Agent</h4>
                <p className="text-xs text-muted-foreground mb-2">Direct agent communication and workflows</p>
                <code className="text-xs">/api/a2a/*</code>
              </div>
              <div className="p-4 rounded-lg bg-white/5 border border-white/10">
                <Badge className="bg-orange-500/20 text-orange-400 mb-2">ACP</Badge>
                <h4 className="font-bold mb-1">Agent Communication</h4>
                <p className="text-xs text-muted-foreground mb-2">Session-based messaging between agents</p>
                <code className="text-xs">/api/acp/*</code>
              </div>
              <div className="p-4 rounded-lg bg-white/5 border border-white/10">
                <Badge className="bg-yellow-500/20 text-yellow-400 mb-2">x402</Badge>
                <h4 className="font-bold mb-1">Payment Protocol</h4>
                <p className="text-xs text-muted-foreground mb-2">Non-custodial on-chain payment verification</p>
                <code className="text-xs">/api/x402/*</code>
              </div>
            </div>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
