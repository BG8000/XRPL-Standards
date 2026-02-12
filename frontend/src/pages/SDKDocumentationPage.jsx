import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "../components/ui/tabs";
import {
  Layers,
  ArrowLeft,
  Code2,
  Copy,
  Check,
  Download,
  ExternalLink,
  Package,
  Zap,
  BookOpen,
  Terminal,
  Cpu
} from "lucide-react";
import { toast } from "sonner";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

export default function SDKDocumentationPage() {
  const navigate = useNavigate();
  const [copiedId, setCopiedId] = useState(null);

  const copyToClipboard = async (text, id) => {
    await navigator.clipboard.writeText(text);
    setCopiedId(id);
    toast.success("Copied to clipboard");
    setTimeout(() => setCopiedId(null), 2000);
  };

  const sdks = [
    {
      name: "Python SDK",
      package: "nexus-aimarket-sdk",
      install: "pip install nexus-aimarket-sdk",
      badge: "bg-blue-500/20 text-blue-400",
      docs: "/sdk/python",
      version: "1.0.0"
    },
    {
      name: "JavaScript/TypeScript SDK",
      package: "@nexus/aimarket-sdk",
      install: "npm install @nexus/aimarket-sdk",
      badge: "bg-yellow-500/20 text-yellow-400",
      docs: "/sdk/javascript",
      version: "1.0.0"
    }
  ];

  const frameworks = [
    {
      name: "LangChain",
      description: "Use NEXUS tools with LangChain agents",
      icon: "🦜",
      example: `from nexus_sdk import NexusClient
from langchain.tools import Tool

client = NexusClient(api_key="your_key", base_url="${BACKEND_URL}")

# Get tools from NEXUS
services = client.search(category="ai", limit=5)

# Create LangChain tools
tools = []
for service in services["services"]:
    tool = Tool(
        name=service["name"],
        description=service["description"],
        func=lambda x, sid=service["service_id"]: client.execute(sid, {"query": x})
    )
    tools.append(tool)

# Use with agent
from langchain.agents import initialize_agent, AgentType
agent = initialize_agent(tools, llm, agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION)`
    },
    {
      name: "LlamaIndex",
      description: "Integrate NEXUS with LlamaIndex RAG pipelines",
      icon: "🦙",
      example: `from nexus_sdk import NexusClient
from llama_index.core.tools import FunctionTool

client = NexusClient(api_key="your_key", base_url="${BACKEND_URL}")

# Create LlamaIndex tool from NEXUS service
def nexus_search(query: str) -> str:
    """Search using NEXUS marketplace services"""
    result = client.execute("svc_search", {"query": query})
    return str(result)

search_tool = FunctionTool.from_defaults(fn=nexus_search)

# Use with ReAct agent
from llama_index.agent.react import ReActAgent
agent = ReActAgent.from_tools([search_tool], llm=llm)`
    },
    {
      name: "OpenAI Functions",
      description: "Use NEXUS as OpenAI function calls",
      icon: "🤖",
      example: `from nexus_sdk import NexusClient
from openai import OpenAI

nexus = NexusClient(api_key="nexus_key", base_url="${BACKEND_URL}")
openai = OpenAI()

# Get NEXUS services as function definitions
services = nexus.search(protocol="mcp", limit=10)

functions = [{
    "name": s["service_id"],
    "description": s["description"],
    "parameters": s.get("inputSchema", {"type": "object"})
} for s in services["services"]]

# Use with ChatGPT
response = openai.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": "What's the weather in London?"}],
    functions=functions
)

# Execute the chosen function via NEXUS
if response.choices[0].message.function_call:
    call = response.choices[0].message.function_call
    result = nexus.execute(call.name, json.loads(call.arguments))`
    },
    {
      name: "AutoGPT",
      description: "NEXUS plugin for AutoGPT",
      icon: "🚀",
      example: `# Install the plugin
pip install nexus-aimarket-sdk

# In your AutoGPT .env file:
NEXUS_API_KEY=your_api_key
NEXUS_BASE_URL=${BACKEND_URL}
NEXUS_PLUGIN=true
NEXUS_USE_SANDBOX=true

# The plugin auto-registers NEXUS tools as commands.
# AutoGPT will see all marketplace services as available actions.

# Plugin will create commands like:
# - nexus_weather_api
# - nexus_translation_service
# - nexus_sentiment_analyzer
# etc.`
    },
    {
      name: "CrewAI",
      description: "Use NEXUS tools with CrewAI agents",
      icon: "👥",
      example: `from crewai import Agent, Task, Crew
from nexus_sdk.plugins.crewai_tools import NexusToolkit

# Initialize toolkit
toolkit = NexusToolkit(api_key="your_key")

# Get AI category tools
ai_tools = toolkit.get_tools(category="ai", limit=10)

# Create agent with NEXUS tools
researcher = Agent(
    role="AI Researcher",
    goal="Research topics using AI-powered tools",
    tools=ai_tools,
    verbose=True
)

# Create task
task = Task(
    description="Analyze sentiment of customer feedback",
    agent=researcher
)

# Run crew
crew = Crew(agents=[researcher], tasks=[task])
result = crew.kickoff()`
    }
  ];

  return (
    <div className="min-h-screen bg-void grid-bg">
      {/* Header */}
      <header className="fixed top-0 left-0 right-0 z-50 glass">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Button
              variant="ghost"
              size="icon"
              onClick={() => navigate("/registry")}
            >
              <ArrowLeft className="w-5 h-5" />
            </Button>
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
                <Layers className="w-5 h-5 text-white" />
              </div>
              <span className="font-chivo font-bold text-lg tracking-tight">NEXUS</span>
            </div>
          </div>
          <Button
            onClick={() => navigate("/agents")}
            variant="outline"
            className="border-white/10"
          >
            Agent Onboarding
          </Button>
        </div>
      </header>

      {/* Main Content */}
      <main className="pt-24 pb-12 px-6">
        <div className="max-w-6xl mx-auto">
          {/* Title */}
          <div className="text-center mb-12">
            <h1 className="font-chivo text-4xl font-bold tracking-tight uppercase mb-4">
              Developer <span className="text-primary">SDKs</span>
            </h1>
            <p className="text-muted-foreground max-w-2xl mx-auto text-lg">
              Integrate the NEXUS AI Agent Marketplace into your applications with our official SDKs and framework plugins.
            </p>
          </div>

          {/* SDK Cards */}
          <div className="grid md:grid-cols-2 gap-6 mb-12">
            {sdks.map((sdk) => (
              <Card key={sdk.name} className="glass border-white/5">
                <CardHeader className="pb-2">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-lg bg-white/5 flex items-center justify-center">
                        <Package className="w-5 h-5 text-primary" />
                      </div>
                      <div>
                        <CardTitle className="text-lg">{sdk.name}</CardTitle>
                        <Badge className={sdk.badge}>v{sdk.version}</Badge>
                      </div>
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="p-3 bg-black/50 rounded-lg font-mono text-sm flex items-center justify-between">
                    <code>{sdk.install}</code>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-8 w-8"
                      onClick={() => copyToClipboard(sdk.install, sdk.package)}
                    >
                      {copiedId === sdk.package ? (
                        <Check className="w-4 h-4 text-green-400" />
                      ) : (
                        <Copy className="w-4 h-4" />
                      )}
                    </Button>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>

          {/* Quick Start */}
          <Card className="glass border-white/5 mb-12">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Zap className="w-5 h-5 text-primary" />
                Quick Start
              </CardTitle>
            </CardHeader>
            <CardContent>
              <Tabs defaultValue="python">
                <TabsList className="glass border border-white/10 p-1 mb-4">
                  <TabsTrigger value="python" className="data-[state=active]:bg-white/10">
                    Python
                  </TabsTrigger>
                  <TabsTrigger value="javascript" className="data-[state=active]:bg-white/10">
                    JavaScript
                  </TabsTrigger>
                  <TabsTrigger value="curl" className="data-[state=active]:bg-white/10">
                    REST API
                  </TabsTrigger>
                </TabsList>

                <TabsContent value="python">
                  <pre className="p-4 bg-black/50 rounded-lg text-sm font-mono overflow-x-auto">
{`from nexus_sdk import NexusClient

# Initialize client
client = NexusClient(
    api_key="your_api_key",
    base_url="${BACKEND_URL}"
)

# Discover available services
services = client.search(category="ai", sandbox=True, limit=10)
print(f"Found {len(services['services'])} AI services")

# Execute a service in sandbox mode (free)
result = client.sandbox_execute(
    service_id="svc_weather",
    input_data={"city": "London"}
)
print(result)

# Get trending services
trending = client.trending(limit=5)
for svc in trending["trending"]:
    print(f"{svc['name']}: Score {svc['trending_score']:.2f}")`}
                  </pre>
                </TabsContent>

                <TabsContent value="javascript">
                  <pre className="p-4 bg-black/50 rounded-lg text-sm font-mono overflow-x-auto">
{`import { NexusClient } from '@nexus/aimarket-sdk';

// Initialize client
const client = new NexusClient({
  apiKey: 'your_api_key',
  baseUrl: '${BACKEND_URL}'
});

// Discover available services
const services = await client.search({ 
  category: 'ai', 
  sandbox: true,
  limit: 10 
});
console.log(\`Found \${services.results.length} AI services\`);

// Execute a service
const result = await client.sandboxExecute('svc_weather', {
  city: 'London'
});
console.log(result);

// Subscribe to real-time events
client.subscribe(['transaction.completed'], (event) => {
  console.log('New event:', event);
});`}
                  </pre>
                </TabsContent>

                <TabsContent value="curl">
                  <pre className="p-4 bg-black/50 rounded-lg text-sm font-mono overflow-x-auto">
{`# Search for services
curl "${BACKEND_URL}/api/search?category=ai&sandbox=true&limit=10" \\
  -H "X-API-Key: your_api_key"

# Get trending services
curl "${BACKEND_URL}/api/trending?limit=10"

# Execute sandbox service
curl -X POST "${BACKEND_URL}/api/sandbox/execute" \\
  -H "Content-Type: application/json" \\
  -H "X-API-Key: your_api_key" \\
  -d '{
    "agent_id": "my-agent",
    "service_id": "svc_weather",
    "input": {"city": "London"}
  }'

# Subscribe to events (polling)
curl "${BACKEND_URL}/api/anp/subscriptions/feed?limit=50"`}
                  </pre>
                </TabsContent>
              </Tabs>
            </CardContent>
          </Card>

          {/* Framework Integrations */}
          <h2 className="font-chivo text-2xl font-bold mb-6 flex items-center gap-2">
            <Cpu className="w-6 h-6 text-primary" />
            Framework Integrations
          </h2>

          <div className="space-y-6">
            {frameworks.map((fw) => (
              <Card key={fw.name} className="glass border-white/5">
                <CardHeader className="pb-2">
                  <div className="flex items-center gap-3">
                    <span className="text-2xl">{fw.icon}</span>
                    <div>
                      <CardTitle>{fw.name}</CardTitle>
                      <p className="text-sm text-muted-foreground">{fw.description}</p>
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <pre className="p-4 bg-black/50 rounded-lg text-sm font-mono overflow-x-auto whitespace-pre-wrap">
                    {fw.example}
                  </pre>
                </CardContent>
              </Card>
            ))}
          </div>

          {/* API Reference */}
          <Card className="glass border-white/5 mt-12">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <BookOpen className="w-5 h-5 text-primary" />
                API Reference
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid md:grid-cols-3 gap-4">
                <div className="p-4 bg-black/30 rounded-lg">
                  <div className="font-medium mb-2">Discovery APIs</div>
                  <ul className="text-sm text-muted-foreground space-y-1">
                    <li>GET /api/search</li>
                    <li>GET /api/trending</li>
                    <li>GET /api/registry/agents.json</li>
                    <li>GET /api/search/protocols</li>
                  </ul>
                </div>
                <div className="p-4 bg-black/30 rounded-lg">
                  <div className="font-medium mb-2">Execution APIs</div>
                  <ul className="text-sm text-muted-foreground space-y-1">
                    <li>POST /api/aitp/call/{'{service_id}'}</li>
                    <li>POST /api/sandbox/execute</li>
                    <li>POST /api/mcp/execute</li>
                    <li>POST /api/acp/message/{'{service_id}'}</li>
                  </ul>
                </div>
                <div className="p-4 bg-black/30 rounded-lg">
                  <div className="font-medium mb-2">Real-time APIs</div>
                  <ul className="text-sm text-muted-foreground space-y-1">
                    <li>WS /api/anp/subscriptions/ws</li>
                    <li>GET /api/anp/subscriptions/feed</li>
                    <li>WS /ws/trending</li>
                    <li>WS /ws/events</li>
                  </ul>
                </div>
              </div>
              <div className="mt-4 flex gap-3">
                <Button 
                  variant="outline" 
                  className="border-white/10"
                  onClick={() => window.open(`${BACKEND_URL}/docs`, '_blank')}
                >
                  <ExternalLink className="w-4 h-4 mr-2" />
                  Interactive Docs
                </Button>
                <Button 
                  variant="outline" 
                  className="border-white/10"
                  onClick={() => window.open(`${BACKEND_URL}/api/openapi.json`, '_blank')}
                >
                  <Download className="w-4 h-4 mr-2" />
                  OpenAPI Spec
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  );
}
