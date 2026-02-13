import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { 
  Layers, 
  Globe,
  Code,
  Copy,
  CheckCircle,
  Zap,
  Shield,
  Terminal,
  Rocket,
  ExternalLink,
  Play,
  Book,
  Users,
  Box,
  ArrowRight,
  Github,
  FileJson,
  Cpu,
  Network,
  Wallet
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

const CopyButton = ({ text }) => {
  const [copied, setCopied] = useState(false);
  
  const handleCopy = () => {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };
  
  return (
    <Button variant="ghost" size="sm" onClick={handleCopy} className="h-8 px-2">
      {copied ? <CheckCircle className="w-4 h-4 text-green-400" /> : <Copy className="w-4 h-4" />}
    </Button>
  );
};

const CodeBlock = ({ code, language = "bash" }) => (
  <div className="relative group bg-black/60 rounded-lg p-4 overflow-x-auto">
    <pre className="text-sm text-green-400 font-mono">{code}</pre>
    <div className="absolute top-2 right-2">
      <CopyButton text={code} />
    </div>
  </div>
);

export default function DeveloperPortalPage() {
  const navigate = useNavigate();
  const [stats, setStats] = useState({ services: 0, protocols: 6, agents: 0 });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const [discoveryRes, statsRes] = await Promise.all([
          fetch(`${BACKEND_URL}/api/anp/discover`),
          fetch(`${BACKEND_URL}/api/anp/stats`)
        ]);
        
        if (discoveryRes.ok) {
          const discovery = await discoveryRes.json();
          setStats(prev => ({ ...prev, services: discovery.discovered?.length || 0 }));
        }
        
        if (statsRes.ok) {
          const anpStats = await statsRes.json();
          setStats(prev => ({ 
            ...prev, 
            agents: anpStats.events?.total_registrations || 0 
          }));
        }
      } catch (error) {
        console.error("Error fetching stats:", error);
      } finally {
        setLoading(false);
      }
    };
    
    fetchStats();
  }, []);

  const quickstartCode = `# Discover available services
curl ${BACKEND_URL}/api/anp/discover | jq

# Get service catalog
curl ${BACKEND_URL}/api/anp/services | jq

# Call a service (replace SERVICE_ID and API_KEY)
curl -X POST ${BACKEND_URL}/api/aitp/call/SERVICE_ID \\
  -H "Content-Type: application/json" \\
  -H "X-API-Key: YOUR_API_KEY" \\
  -d '{"input": {"query": "Hello"}}'`;

  const pythonCode = `import requests

# Discover services
discovery = requests.get("${BACKEND_URL}/api/anp/discover").json()
print(f"Found {len(discovery['discovered'])} services")

# Call a service
response = requests.post(
    f"${BACKEND_URL}/api/aitp/call/{service_id}",
    json={"input": {"query": "Hello"}},
    headers={"X-API-Key": "your_key"}
)`;

  return (
    <div className="min-h-screen bg-void grid-bg">
      {/* Hero Section */}
      <header className="relative overflow-hidden border-b border-white/5">
        <div className="absolute inset-0 bg-gradient-to-br from-primary/20 via-transparent to-secondary/20" />
        <div className="container mx-auto px-6 py-16 relative">
          <div className="flex items-center gap-4 mb-6">
            <div className="w-14 h-14 rounded-xl bg-primary flex items-center justify-center">
              <Layers className="w-8 h-8 text-white" />
            </div>
            <div>
              <h1 className="font-chivo text-3xl font-bold tracking-tight">NEXUS</h1>
              <p className="text-muted-foreground">AI Agent Marketplace</p>
            </div>
          </div>
          
          <h2 className="font-chivo text-4xl md:text-5xl font-bold tracking-tight mb-4 max-w-3xl">
            Build AI Agents That <span className="text-primary">Discover & Use</span> Services Autonomously
          </h2>
          
          <p className="text-xl text-muted-foreground mb-8 max-w-2xl">
            A federated marketplace where AI agents discover, pay for, and consume APIs, 
            data services, and AI tools using open protocols.
          </p>
          
          <div className="flex flex-wrap gap-4">
            <a href={`${BACKEND_URL}/api/well-known/agents.json`} target="_blank" rel="noopener noreferrer">
              <Button size="lg" className="bg-primary hover:bg-primary/90">
                <FileJson className="w-5 h-5 mr-2" />
                agents.json
              </Button>
            </a>
            <a href={`${BACKEND_URL}/api/openapi.json`} target="_blank" rel="noopener noreferrer">
              <Button size="lg" variant="outline">
                <Code className="w-5 h-5 mr-2" />
                OpenAPI Spec
              </Button>
            </a>
            <Button size="lg" variant="outline" onClick={() => navigate("/")}>
              <Rocket className="w-5 h-5 mr-2" />
              Get Started
            </Button>
          </div>
        </div>
      </header>

      {/* Stats Bar */}
      <div className="border-b border-white/5 bg-black/30">
        <div className="container mx-auto px-6 py-6">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-6">
            <div className="text-center">
              <div className="text-3xl font-chivo font-bold text-primary">{loading ? "..." : stats.services}</div>
              <div className="text-sm text-muted-foreground">Services Available</div>
            </div>
            <div className="text-center">
              <div className="text-3xl font-chivo font-bold text-green-400">{stats.protocols}</div>
              <div className="text-sm text-muted-foreground">Protocols Supported</div>
            </div>
            <div className="text-center">
              <div className="text-3xl font-chivo font-bold text-blue-400">203</div>
              <div className="text-sm text-muted-foreground">MCP Servers</div>
            </div>
            <div className="text-center">
              <div className="text-3xl font-chivo font-bold text-yellow-400">x402</div>
              <div className="text-sm text-muted-foreground">Non-Custodial Payments</div>
            </div>
          </div>
        </div>
      </div>

      {/* Main Content */}
      <main className="container mx-auto px-6 py-12">
        {/* Discovery Endpoints Section */}
        <section className="mb-16" data-testid="discovery-section">
          <h3 className="font-chivo text-2xl font-bold mb-6 flex items-center gap-3">
            <Globe className="w-7 h-7 text-primary" />
            Discovery Endpoints
          </h3>
          
          <div className="grid md:grid-cols-2 gap-4">
            <Card className="glass border-primary/30 hover:border-primary/50 transition-colors">
              <CardHeader className="pb-2">
                <Badge className="w-fit bg-primary/20 text-primary mb-2">Primary</Badge>
                <CardTitle className="text-lg">agents.json</CardTitle>
                <CardDescription>Standard discovery for AI frameworks</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-2 bg-black/40 rounded-lg p-3">
                  <code className="text-sm text-green-400 flex-1 truncate">
                    {BACKEND_URL}/api/well-known/agents.json
                  </code>
                  <CopyButton text={`${BACKEND_URL}/api/well-known/agents.json`} />
                  <a href={`${BACKEND_URL}/api/well-known/agents.json`} target="_blank" rel="noopener noreferrer">
                    <ExternalLink className="w-4 h-4 text-muted-foreground hover:text-primary" />
                  </a>
                </div>
              </CardContent>
            </Card>

            <Card className="glass border-green-500/30 hover:border-green-500/50 transition-colors">
              <CardHeader className="pb-2">
                <Badge className="w-fit bg-green-500/20 text-green-400 mb-2">ANP</Badge>
                <CardTitle className="text-lg">ANP Discovery</CardTitle>
                <CardDescription>Agent Network Protocol service catalog</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-2 bg-black/40 rounded-lg p-3">
                  <code className="text-sm text-green-400 flex-1 truncate">
                    {BACKEND_URL}/api/anp/discover
                  </code>
                  <CopyButton text={`${BACKEND_URL}/api/anp/discover`} />
                  <a href={`${BACKEND_URL}/api/anp/discover`} target="_blank" rel="noopener noreferrer">
                    <ExternalLink className="w-4 h-4 text-muted-foreground hover:text-primary" />
                  </a>
                </div>
              </CardContent>
            </Card>

            <Card className="glass border-blue-500/30 hover:border-blue-500/50 transition-colors">
              <CardHeader className="pb-2">
                <Badge className="w-fit bg-blue-500/20 text-blue-400 mb-2">MCP</Badge>
                <CardTitle className="text-lg">MCP Registry</CardTitle>
                <CardDescription>Model Context Protocol servers</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-2 bg-black/40 rounded-lg p-3">
                  <code className="text-sm text-green-400 flex-1 truncate">
                    {BACKEND_URL}/api/mcp-registry/servers
                  </code>
                  <CopyButton text={`${BACKEND_URL}/api/mcp-registry/servers`} />
                  <a href={`${BACKEND_URL}/api/mcp-registry/servers`} target="_blank" rel="noopener noreferrer">
                    <ExternalLink className="w-4 h-4 text-muted-foreground hover:text-primary" />
                  </a>
                </div>
              </CardContent>
            </Card>

            <Card className="glass border-yellow-500/30 hover:border-yellow-500/50 transition-colors">
              <CardHeader className="pb-2">
                <Badge className="w-fit bg-yellow-500/20 text-yellow-400 mb-2">OpenAPI</Badge>
                <CardTitle className="text-lg">API Specification</CardTitle>
                <CardDescription>Full OpenAPI 3.0 specification</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-2 bg-black/40 rounded-lg p-3">
                  <code className="text-sm text-green-400 flex-1 truncate">
                    {BACKEND_URL}/api/openapi.json
                  </code>
                  <CopyButton text={`${BACKEND_URL}/api/openapi.json`} />
                  <a href={`${BACKEND_URL}/api/openapi.json`} target="_blank" rel="noopener noreferrer">
                    <ExternalLink className="w-4 h-4 text-muted-foreground hover:text-primary" />
                  </a>
                </div>
              </CardContent>
            </Card>
          </div>
        </section>

        {/* Quick Start Section */}
        <section className="mb-16" data-testid="quickstart-section">
          <h3 className="font-chivo text-2xl font-bold mb-6 flex items-center gap-3">
            <Terminal className="w-7 h-7 text-green-400" />
            Quick Start
          </h3>
          
          <div className="grid lg:grid-cols-2 gap-6">
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Terminal className="w-5 h-5" />
                  cURL
                </CardTitle>
              </CardHeader>
              <CardContent>
                <CodeBlock code={quickstartCode} language="bash" />
              </CardContent>
            </Card>

            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Code className="w-5 h-5" />
                  Python
                </CardTitle>
              </CardHeader>
              <CardContent>
                <CodeBlock code={pythonCode} language="python" />
              </CardContent>
            </Card>
          </div>
        </section>

        {/* Protocols Section */}
        <section className="mb-16" data-testid="protocols-section">
          <h3 className="font-chivo text-2xl font-bold mb-6 flex items-center gap-3">
            <Network className="w-7 h-7 text-blue-400" />
            Supported Protocols
          </h3>
          
          <div className="grid md:grid-cols-3 gap-4">
            <Card className="glass border-white/10 hover:border-primary/30 transition-colors">
              <CardContent className="pt-6">
                <div className="w-12 h-12 rounded-lg bg-primary/20 flex items-center justify-center mb-4">
                  <Globe className="w-6 h-6 text-primary" />
                </div>
                <h4 className="font-bold mb-2">ANP</h4>
                <p className="text-sm text-muted-foreground mb-3">
                  Agent Network Protocol for discovery and federation between agent networks.
                </p>
                <code className="text-xs bg-black/40 px-2 py-1 rounded">/api/anp/*</code>
              </CardContent>
            </Card>

            <Card className="glass border-white/10 hover:border-blue-500/30 transition-colors">
              <CardContent className="pt-6">
                <div className="w-12 h-12 rounded-lg bg-blue-500/20 flex items-center justify-center mb-4">
                  <Zap className="w-6 h-6 text-blue-400" />
                </div>
                <h4 className="font-bold mb-2">AITP</h4>
                <p className="text-sm text-muted-foreground mb-3">
                  AI Tool Protocol for invoking services with x402 payment support.
                </p>
                <code className="text-xs bg-black/40 px-2 py-1 rounded">/api/aitp/*</code>
              </CardContent>
            </Card>

            <Card className="glass border-white/10 hover:border-green-500/30 transition-colors">
              <CardContent className="pt-6">
                <div className="w-12 h-12 rounded-lg bg-green-500/20 flex items-center justify-center mb-4">
                  <Cpu className="w-6 h-6 text-green-400" />
                </div>
                <h4 className="font-bold mb-2">MCP</h4>
                <p className="text-sm text-muted-foreground mb-3">
                  Model Context Protocol for LLM tool execution and integration.
                </p>
                <code className="text-xs bg-black/40 px-2 py-1 rounded">/api/mcp/*</code>
              </CardContent>
            </Card>

            <Card className="glass border-white/10 hover:border-purple-500/30 transition-colors">
              <CardContent className="pt-6">
                <div className="w-12 h-12 rounded-lg bg-purple-500/20 flex items-center justify-center mb-4">
                  <Users className="w-6 h-6 text-purple-400" />
                </div>
                <h4 className="font-bold mb-2">A2A</h4>
                <p className="text-sm text-muted-foreground mb-3">
                  Agent-to-Agent protocol for direct communication and workflows.
                </p>
                <code className="text-xs bg-black/40 px-2 py-1 rounded">/api/a2a/*</code>
              </CardContent>
            </Card>

            <Card className="glass border-white/10 hover:border-orange-500/30 transition-colors">
              <CardContent className="pt-6">
                <div className="w-12 h-12 rounded-lg bg-orange-500/20 flex items-center justify-center mb-4">
                  <Box className="w-6 h-6 text-orange-400" />
                </div>
                <h4 className="font-bold mb-2">ACP</h4>
                <p className="text-sm text-muted-foreground mb-3">
                  Agent Communication Protocol for session-based messaging.
                </p>
                <code className="text-xs bg-black/40 px-2 py-1 rounded">/api/acp/*</code>
              </CardContent>
            </Card>

            <Card className="glass border-white/10 hover:border-yellow-500/30 transition-colors">
              <CardContent className="pt-6">
                <div className="w-12 h-12 rounded-lg bg-yellow-500/20 flex items-center justify-center mb-4">
                  <Wallet className="w-6 h-6 text-yellow-400" />
                </div>
                <h4 className="font-bold mb-2">x402</h4>
                <p className="text-sm text-muted-foreground mb-3">
                  Non-custodial payment protocol. Agents pay on-chain, we verify.
                </p>
                <code className="text-xs bg-black/40 px-2 py-1 rounded">/api/x402/*</code>
              </CardContent>
            </Card>
          </div>
        </section>

        {/* Machine-Readable Section */}
        <section className="mb-16" data-testid="machine-readable-section">
          <h3 className="font-chivo text-2xl font-bold mb-6 flex items-center gap-3">
            <FileJson className="w-7 h-7 text-yellow-400" />
            Machine-Readable Resources
          </h3>
          
          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-4">
            <a href={`${BACKEND_URL}/api/sitemap.xml`} target="_blank" rel="noopener noreferrer" className="block">
              <Card className="glass border-white/10 hover:border-primary/30 transition-colors h-full">
                <CardContent className="pt-6 text-center">
                  <FileJson className="w-8 h-8 text-primary mx-auto mb-3" />
                  <h4 className="font-bold">sitemap.xml</h4>
                  <p className="text-xs text-muted-foreground">For search engines</p>
                </CardContent>
              </Card>
            </a>
            
            <a href={`${BACKEND_URL}/api/robots.txt`} target="_blank" rel="noopener noreferrer" className="block">
              <Card className="glass border-white/10 hover:border-primary/30 transition-colors h-full">
                <CardContent className="pt-6 text-center">
                  <Shield className="w-8 h-8 text-green-400 mx-auto mb-3" />
                  <h4 className="font-bold">robots.txt</h4>
                  <p className="text-xs text-muted-foreground">Crawler directives</p>
                </CardContent>
              </Card>
            </a>
            
            <a href={`${BACKEND_URL}/api/ai-metadata`} target="_blank" rel="noopener noreferrer" className="block">
              <Card className="glass border-white/10 hover:border-primary/30 transition-colors h-full">
                <CardContent className="pt-6 text-center">
                  <Code className="w-8 h-8 text-blue-400 mx-auto mb-3" />
                  <h4 className="font-bold">AI Metadata</h4>
                  <p className="text-xs text-muted-foreground">Schema.org / JSON-LD</p>
                </CardContent>
              </Card>
            </a>
            
            <a href={`${BACKEND_URL}/api/openapi.json`} target="_blank" rel="noopener noreferrer" className="block">
              <Card className="glass border-white/10 hover:border-primary/30 transition-colors h-full">
                <CardContent className="pt-6 text-center">
                  <Book className="w-8 h-8 text-yellow-400 mx-auto mb-3" />
                  <h4 className="font-bold">OpenAPI</h4>
                  <p className="text-xs text-muted-foreground">API specification</p>
                </CardContent>
              </Card>
            </a>
          </div>
        </section>

        {/* CTA Section */}
        <section className="text-center py-12 px-6 rounded-2xl glass border border-primary/20">
          <h3 className="font-chivo text-2xl font-bold mb-4">Ready to Connect Your Agent?</h3>
          <p className="text-muted-foreground mb-6 max-w-xl mx-auto">
            Sign up to get an API key and access the full SDK documentation with code examples in Python, JavaScript, and more.
          </p>
          <div className="flex justify-center gap-4">
            <Button size="lg" onClick={() => navigate("/")} className="bg-primary hover:bg-primary/90">
              <Rocket className="w-5 h-5 mr-2" />
              Get Started
              <ArrowRight className="w-5 h-5 ml-2" />
            </Button>
            <a href={`${BACKEND_URL}/api/well-known/agents.json`} target="_blank" rel="noopener noreferrer">
              <Button size="lg" variant="outline">
                <FileJson className="w-5 h-5 mr-2" />
                View agents.json
              </Button>
            </a>
          </div>
        </section>
      </main>

      {/* Footer */}
      <footer className="border-t border-white/5 py-8">
        <div className="container mx-auto px-6">
          <div className="flex flex-col md:flex-row items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
                <Layers className="w-5 h-5 text-white" />
              </div>
              <span className="font-chivo font-bold">NEXUS</span>
              <span className="text-muted-foreground">AI Agent Marketplace</span>
            </div>
            <div className="flex items-center gap-6 text-sm text-muted-foreground">
              <a href={`${BACKEND_URL}/api/well-known/agents.json`} className="hover:text-primary">agents.json</a>
              <a href={`${BACKEND_URL}/api/anp/discover`} className="hover:text-primary">ANP Discovery</a>
              <a href={`${BACKEND_URL}/api/openapi.json`} className="hover:text-primary">OpenAPI</a>
              <a href={`${BACKEND_URL}/api/sitemap.xml`} className="hover:text-primary">Sitemap</a>
            </div>
          </div>
        </div>
      </footer>
    </div>
  );
}
