import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "../components/ui/tabs";
import {
  Layers,
  ArrowLeft,
  Copy,
  Check,
  Zap,
  Code2,
  Terminal,
  Package,
  Rocket,
  Gift,
  Shield,
  Globe,
  Bot,
  Sparkles,
  ChevronRight,
  ExternalLink,
  Play,
  BookOpen
} from "lucide-react";
import { toast } from "sonner";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

export default function AgentOnboarding() {
  const navigate = useNavigate();
  const [copiedSection, setCopiedSection] = useState(null);
  const [activeTab, setActiveTab] = useState("quickstart");

  const copyToClipboard = (text, section) => {
    navigator.clipboard.writeText(text);
    setCopiedSection(section);
    toast.success("Copied to clipboard!");
    setTimeout(() => setCopiedSection(null), 2000);
  };

  const CopyButton = ({ text, section }) => (
    <button
      onClick={() => copyToClipboard(text, section)}
      className="absolute top-2 right-2 p-2 rounded-lg bg-white/10 hover:bg-white/20 transition-colors"
    >
      {copiedSection === section ? (
        <Check className="w-4 h-4 text-green-400" />
      ) : (
        <Copy className="w-4 h-4" />
      )}
    </button>
  );

  const pythonInstall = `pip install nexus-agent-sdk`;
  
  const pythonQuickstart = `from nexus_sdk import NexusClient

# Initialize the client
client = NexusClient(
    base_url="${BACKEND_URL}",
    agent_id="your-agent-id"
)

# Discover available tools
tools = client.discover_tools()
print(f"Found {len(tools)} tools available")

# Use a tool with sandbox (free tier)
result = client.sandbox_call(
    service_id="weather-forecast-api",
    parameters={"location": "San Francisco"}
)
print(result)

# When ready, make a paid call
result = client.execute_tool(
    tool_name="weather-forecast-api",
    parameters={"location": "New York"},
    payment_proof=client.generate_payment_proof(0.5)
)`;

  const jsInstall = `npm install @nexus/agent-sdk`;
  
  const jsQuickstart = `import { NexusClient } from '@nexus/agent-sdk';

// Initialize the client
const client = new NexusClient({
  baseUrl: '${BACKEND_URL}',
  agentId: 'your-agent-id'
});

// Discover available tools
const tools = await client.discoverTools();
console.log(\`Found \${tools.length} tools available\`);

// Use a tool with sandbox (free tier)
const result = await client.sandboxCall({
  serviceId: 'weather-forecast-api',
  parameters: { location: 'San Francisco' }
});
console.log(result);

// When ready, make a paid call
const paidResult = await client.executeTool({
  toolName: 'weather-forecast-api',
  parameters: { location: 'New York' },
  paymentProof: client.generatePaymentProof(0.5)
});`;

  const curlDiscovery = `# Discover all available tools
curl ${BACKEND_URL}/api/mcp/tools | jq

# Search for specific tools
curl "${BACKEND_URL}/api/search?q=weather&category=utility"

# Get tool details
curl ${BACKEND_URL}/api/services/{service_id}`;

  const langchainCode = `from langchain.tools import Tool
from nexus_sdk import NexusClient

client = NexusClient(base_url="${BACKEND_URL}")

# Create LangChain tools from NEXUS services
nexus_tools = []
for service in client.discover_tools():
    tool = Tool(
        name=service['name'],
        description=service['description'],
        func=lambda params, sid=service['service_id']: 
            client.sandbox_call(sid, params)
    )
    nexus_tools.append(tool)

# Use with your LangChain agent
from langchain.agents import initialize_agent
agent = initialize_agent(
    nexus_tools, 
    llm, 
    agent="zero-shot-react-description"
)`;

  const llamaindexCode = `from llama_index.tools import FunctionTool
from nexus_sdk import NexusClient

client = NexusClient(base_url="${BACKEND_URL}")

# Create LlamaIndex tools
tools = []
for service in client.discover_tools():
    def make_tool_fn(service_id):
        def tool_fn(**kwargs):
            return client.sandbox_call(service_id, kwargs)
        return tool_fn
    
    tool = FunctionTool.from_defaults(
        fn=make_tool_fn(service['service_id']),
        name=service['name'],
        description=service['description']
    )
    tools.append(tool)`;

  const autogptPlugin = `# autogpt_nexus_plugin/__init__.py
from nexus_sdk import NexusClient

class NexusPlugin:
    """AutoGPT plugin for NEXUS marketplace"""
    
    def __init__(self):
        self.client = NexusClient(
            base_url="${BACKEND_URL}"
        )
    
    def get_tools(self):
        """Return available tools for AutoGPT"""
        return [
            {
                "name": t["name"],
                "description": t["description"],
                "parameters": t["inputSchema"]
            }
            for t in self.client.discover_tools()
        ]
    
    def execute(self, tool_name, params):
        """Execute a tool"""
        return self.client.sandbox_call(tool_name, params)`;

  return (
    <div className="min-h-screen bg-void grid-bg">
      {/* Header */}
      <header className="glass-panel border-b border-white/5 sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Button
              variant="ghost"
              size="sm"
              onClick={() => navigate("/")}
              className="rounded-full"
            >
              <ArrowLeft className="w-4 h-4 mr-2" />
              Back
            </Button>
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-lg bg-primary flex items-center justify-center">
                <Layers className="w-6 h-6 text-white" />
              </div>
              <div>
                <div className="font-chivo font-bold">NEXUS</div>
                <div className="text-xs text-muted-foreground">Agent Onboarding</div>
              </div>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Button
              variant="outline"
              onClick={() => navigate("/registry")}
              className="rounded-full"
            >
              <Globe className="w-4 h-4 mr-2" />
              Browse Tools
            </Button>
            <Button
              onClick={() => navigate("/")}
              className="rounded-full bg-primary hover:bg-primary/90"
            >
              Get Started
              <ChevronRight className="w-4 h-4 ml-1" />
            </Button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-12">
        {/* Hero Section */}
        <div className="text-center mb-16">
          <Badge className="mb-4 bg-primary/20 text-primary border-primary/30">
            <Bot className="w-3 h-3 mr-1" />
            For AI Agents & Developers
          </Badge>
          <h1 className="font-chivo text-4xl md:text-5xl font-bold tracking-tight mb-4">
            Connect Your Agent to<br />
            <span className="text-primary">29+ Premium APIs</span>
          </h1>
          <p className="text-xl text-muted-foreground max-w-2xl mx-auto mb-8">
            Discover, test, and integrate APIs in minutes. Start with 100 free credits 
            and generous sandbox limits. No credit card required.
          </p>
          
          {/* Value Props */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 max-w-4xl mx-auto">
            <Card className="glass border-white/10 text-center p-4">
              <Gift className="w-8 h-8 text-green-400 mx-auto mb-2" />
              <div className="font-bold">100 Free Credits</div>
              <div className="text-xs text-muted-foreground">On signup</div>
            </Card>
            <Card className="glass border-white/10 text-center p-4">
              <Zap className="w-8 h-8 text-yellow-400 mx-auto mb-2" />
              <div className="font-bold">50 Free Calls</div>
              <div className="text-xs text-muted-foreground">Per tool sandbox</div>
            </Card>
            <Card className="glass border-white/10 text-center p-4">
              <Shield className="w-8 h-8 text-blue-400 mx-auto mb-2" />
              <div className="font-bold">MCP Compatible</div>
              <div className="text-xs text-muted-foreground">Standard protocol</div>
            </Card>
            <Card className="glass border-white/10 text-center p-4">
              <Sparkles className="w-8 h-8 text-purple-400 mx-auto mb-2" />
              <div className="font-bold">x402 Payments</div>
              <div className="text-xs text-muted-foreground">Pay per request</div>
            </Card>
          </div>
        </div>

        {/* Main Content */}
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-8">
          <TabsList className="glass border-white/10 mx-auto flex w-fit">
            <TabsTrigger value="quickstart" className="data-[state=active]:bg-primary">
              <Rocket className="w-4 h-4 mr-2" />
              Quick Start
            </TabsTrigger>
            <TabsTrigger value="python" className="data-[state=active]:bg-primary">
              <Code2 className="w-4 h-4 mr-2" />
              Python SDK
            </TabsTrigger>
            <TabsTrigger value="javascript" className="data-[state=active]:bg-primary">
              <Terminal className="w-4 h-4 mr-2" />
              JavaScript SDK
            </TabsTrigger>
            <TabsTrigger value="frameworks" className="data-[state=active]:bg-primary">
              <Package className="w-4 h-4 mr-2" />
              Frameworks
            </TabsTrigger>
            <TabsTrigger value="api" className="data-[state=active]:bg-primary">
              <Globe className="w-4 h-4 mr-2" />
              REST API
            </TabsTrigger>
          </TabsList>

          {/* Quick Start Tab */}
          <TabsContent value="quickstart">
            <div className="grid md:grid-cols-2 gap-8">
              <Card className="glass border-white/10">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <span className="w-8 h-8 rounded-full bg-primary/20 flex items-center justify-center text-primary font-bold">1</span>
                    Install the SDK
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="relative">
                    <pre className="bg-black/50 p-4 rounded-lg text-sm overflow-x-auto">
                      <code className="text-green-400"># Python</code>
                      <br />
                      <code>pip install nexus-agent-sdk</code>
                      <br /><br />
                      <code className="text-green-400"># JavaScript/TypeScript</code>
                      <br />
                      <code>npm install @nexus/agent-sdk</code>
                    </pre>
                    <CopyButton text="pip install nexus-agent-sdk" section="install" />
                  </div>
                </CardContent>
              </Card>

              <Card className="glass border-white/10">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <span className="w-8 h-8 rounded-full bg-primary/20 flex items-center justify-center text-primary font-bold">2</span>
                    Discover Tools
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="relative">
                    <pre className="bg-black/50 p-4 rounded-lg text-sm overflow-x-auto">
                      <code>{`from nexus_sdk import NexusClient

client = NexusClient()
tools = client.discover_tools()

for tool in tools[:5]:
    print(f"{tool['name']}: {tool['pricing']}")`}</code>
                    </pre>
                    <CopyButton text={`from nexus_sdk import NexusClient\n\nclient = NexusClient()\ntools = client.discover_tools()`} section="discover" />
                  </div>
                </CardContent>
              </Card>

              <Card className="glass border-white/10">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <span className="w-8 h-8 rounded-full bg-primary/20 flex items-center justify-center text-primary font-bold">3</span>
                    Try Free (Sandbox)
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="relative">
                    <pre className="bg-black/50 p-4 rounded-lg text-sm overflow-x-auto">
                      <code>{`# 50 free calls per tool!
result = client.sandbox_call(
    service_id="weather-forecast-api",
    parameters={"location": "Tokyo"}
)
print(result)`}</code>
                    </pre>
                    <CopyButton text={`result = client.sandbox_call(\n    service_id="weather-forecast-api",\n    parameters={"location": "Tokyo"}\n)`} section="sandbox" />
                  </div>
                </CardContent>
              </Card>

              <Card className="glass border-white/10">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <span className="w-8 h-8 rounded-full bg-primary/20 flex items-center justify-center text-primary font-bold">4</span>
                    Go Live (Paid)
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="relative">
                    <pre className="bg-black/50 p-4 rounded-lg text-sm overflow-x-auto">
                      <code>{`# Pay per request with x402
result = client.execute_tool(
    tool_name="weather-forecast-api",
    parameters={"location": "Paris"},
    payment_proof=client.generate_payment(0.5)
)`}</code>
                    </pre>
                    <CopyButton text={`result = client.execute_tool(\n    tool_name="weather-forecast-api",\n    parameters={"location": "Paris"},\n    payment_proof=client.generate_payment(0.5)\n)`} section="paid" />
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Available Tools Preview */}
            <Card className="glass border-white/10 mt-8">
              <CardHeader>
                <CardTitle className="flex items-center justify-between">
                  <span>Available Tools</span>
                  <Button 
                    variant="outline" 
                    size="sm"
                    onClick={() => navigate("/registry")}
                    className="rounded-full"
                  >
                    View All 29+ Tools
                    <ChevronRight className="w-4 h-4 ml-1" />
                  </Button>
                </CardTitle>
                <CardDescription>
                  Real, production-ready APIs you can use today
                </CardDescription>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 md:grid-cols-4 lg:grid-cols-6 gap-3">
                  {[
                    { name: "Weather API", price: "0.50" },
                    { name: "Crypto Prices", price: "0.20" },
                    { name: "Translation", price: "0.80" },
                    { name: "Sentiment", price: "0.50" },
                    { name: "Web Search", price: "0.30" },
                    { name: "News Feed", price: "0.40" },
                    { name: "Geocoding", price: "0.20" },
                    { name: "Email Verify", price: "0.10" },
                    { name: "Screenshot", price: "0.80" },
                    { name: "PDF Parser", price: "0.80" },
                    { name: "Transcription", price: "2.00" },
                    { name: "Image AI", price: "1.00" },
                  ].map((tool) => (
                    <div 
                      key={tool.name}
                      className="p-3 rounded-lg bg-white/5 hover:bg-white/10 transition-colors cursor-pointer"
                      onClick={() => navigate("/registry")}
                    >
                      <div className="font-medium text-sm">{tool.name}</div>
                      <div className="text-xs text-green-400">{tool.price} credits</div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Python SDK Tab */}
          <TabsContent value="python">
            <div className="space-y-6">
              <Card className="glass border-white/10">
                <CardHeader>
                  <CardTitle>Installation</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="relative">
                    <pre className="bg-black/50 p-4 rounded-lg text-sm">
                      <code>{pythonInstall}</code>
                    </pre>
                    <CopyButton text={pythonInstall} section="py-install" />
                  </div>
                </CardContent>
              </Card>

              <Card className="glass border-white/10">
                <CardHeader>
                  <CardTitle>Complete Example</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="relative">
                    <pre className="bg-black/50 p-4 rounded-lg text-sm overflow-x-auto max-h-96">
                      <code>{pythonQuickstart}</code>
                    </pre>
                    <CopyButton text={pythonQuickstart} section="py-full" />
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* JavaScript SDK Tab */}
          <TabsContent value="javascript">
            <div className="space-y-6">
              <Card className="glass border-white/10">
                <CardHeader>
                  <CardTitle>Installation</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="relative">
                    <pre className="bg-black/50 p-4 rounded-lg text-sm">
                      <code>{jsInstall}</code>
                    </pre>
                    <CopyButton text={jsInstall} section="js-install" />
                  </div>
                </CardContent>
              </Card>

              <Card className="glass border-white/10">
                <CardHeader>
                  <CardTitle>Complete Example</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="relative">
                    <pre className="bg-black/50 p-4 rounded-lg text-sm overflow-x-auto max-h-96">
                      <code>{jsQuickstart}</code>
                    </pre>
                    <CopyButton text={jsQuickstart} section="js-full" />
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Frameworks Tab */}
          <TabsContent value="frameworks">
            <div className="grid md:grid-cols-2 gap-6">
              <Card className="glass border-white/10">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <img src="https://python.langchain.com/img/brand/wordmark.png" alt="LangChain" className="h-6 invert" />
                  </CardTitle>
                  <CardDescription>Use NEXUS tools in your LangChain agents</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="relative">
                    <pre className="bg-black/50 p-4 rounded-lg text-xs overflow-x-auto max-h-80">
                      <code>{langchainCode}</code>
                    </pre>
                    <CopyButton text={langchainCode} section="langchain" />
                  </div>
                </CardContent>
              </Card>

              <Card className="glass border-white/10">
                <CardHeader>
                  <CardTitle>LlamaIndex</CardTitle>
                  <CardDescription>Integrate NEXUS as LlamaIndex tools</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="relative">
                    <pre className="bg-black/50 p-4 rounded-lg text-xs overflow-x-auto max-h-80">
                      <code>{llamaindexCode}</code>
                    </pre>
                    <CopyButton text={llamaindexCode} section="llamaindex" />
                  </div>
                </CardContent>
              </Card>

              <Card className="glass border-white/10 md:col-span-2">
                <CardHeader>
                  <CardTitle>AutoGPT Plugin</CardTitle>
                  <CardDescription>Add NEXUS marketplace as an AutoGPT plugin</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="relative">
                    <pre className="bg-black/50 p-4 rounded-lg text-xs overflow-x-auto max-h-80">
                      <code>{autogptPlugin}</code>
                    </pre>
                    <CopyButton text={autogptPlugin} section="autogpt" />
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* REST API Tab */}
          <TabsContent value="api">
            <Card className="glass border-white/10">
              <CardHeader>
                <CardTitle>Direct API Access</CardTitle>
                <CardDescription>Use curl or any HTTP client to interact with the marketplace</CardDescription>
              </CardHeader>
              <CardContent className="space-y-6">
                <div>
                  <h4 className="font-medium mb-2">Base URL</h4>
                  <div className="relative">
                    <pre className="bg-black/50 p-4 rounded-lg text-sm">
                      <code>{BACKEND_URL}/api</code>
                    </pre>
                    <CopyButton text={`${BACKEND_URL}/api`} section="base-url" />
                  </div>
                </div>

                <div>
                  <h4 className="font-medium mb-2">Discovery Endpoints</h4>
                  <div className="relative">
                    <pre className="bg-black/50 p-4 rounded-lg text-sm overflow-x-auto">
                      <code>{curlDiscovery}</code>
                    </pre>
                    <CopyButton text={curlDiscovery} section="curl" />
                  </div>
                </div>

                <div>
                  <h4 className="font-medium mb-2">Key Endpoints</h4>
                  <div className="space-y-2">
                    {[
                      { method: "GET", path: "/mcp/tools", desc: "List all tools in MCP format" },
                      { method: "GET", path: "/search?q=...", desc: "Search tools by keyword" },
                      { method: "POST", path: "/mcp/execute", desc: "Execute a tool (paid)" },
                      { method: "POST", path: "/sandbox/{id}/call", desc: "Free sandbox call" },
                      { method: "GET", path: "/services/{id}", desc: "Get tool details" },
                      { method: "GET", path: "/registry/agents.json", desc: "agents.json manifest" },
                    ].map((endpoint) => (
                      <div key={endpoint.path} className="flex items-center gap-3 p-2 rounded bg-white/5">
                        <Badge variant={endpoint.method === "GET" ? "outline" : "default"} className="font-mono text-xs w-16 justify-center">
                          {endpoint.method}
                        </Badge>
                        <code className="text-sm flex-1">{endpoint.path}</code>
                        <span className="text-xs text-muted-foreground">{endpoint.desc}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>

        {/* CTA Section */}
        <div className="mt-16 text-center">
          <Card className="glass border-primary/30 bg-primary/5 p-8">
            <h2 className="font-chivo text-2xl font-bold mb-4">Ready to Build?</h2>
            <p className="text-muted-foreground mb-6 max-w-xl mx-auto">
              Start with 100 free credits and 50 sandbox calls per tool. 
              No credit card required. Build something amazing.
            </p>
            <div className="flex items-center justify-center gap-4 flex-wrap">
              <Button
                size="lg"
                onClick={() => navigate("/registry")}
                className="rounded-full bg-primary hover:bg-primary/90"
              >
                <Play className="w-4 h-4 mr-2" />
                Start Building
              </Button>
              <Button
                size="lg"
                variant="outline"
                onClick={() => window.open("https://pypi.org/project/nexus-agent-sdk/", "_blank")}
                className="rounded-full"
              >
                <BookOpen className="w-4 h-4 mr-2" />
                Python SDK
              </Button>
              <Button
                size="lg"
                variant="outline"
                onClick={() => window.open("https://www.npmjs.com/package/nexus-agent-sdk", "_blank")}
                className="rounded-full"
              >
                <Package className="w-4 h-4 mr-2" />
                JavaScript SDK
              </Button>
            </div>
          </Card>
        </div>
      </main>
    </div>
  );
}
