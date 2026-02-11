import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Card, CardContent } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Badge } from "../components/ui/badge";
import { 
  Layers, 
  Search,
  ArrowLeft,
  Code2,
  Copy,
  Check,
  ExternalLink,
  Zap,
  FlaskConical
} from "lucide-react";
import { toast } from "sonner";
import { IntegrationBadges } from "../components/IntegrationBadges";
import { ProtocolBadges } from "../components/ProtocolBadges";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function ToolRegistry() {
  const navigate = useNavigate();
  const [tools, setTools] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("all");
  const [copiedId, setCopiedId] = useState(null);

  const categories = ["all", "general", "ai", "data", "utility", "finance", "communication", "search"];

  useEffect(() => {
    fetchTools();
  }, []);

  const fetchTools = async () => {
    try {
      const res = await fetch(`${API}/mcp/tools`);
      if (res.ok) {
        const data = await res.json();
        setTools(data.tools || []);
      }
    } catch (error) {
      console.error("Error fetching tools:", error);
    } finally {
      setLoading(false);
    }
  };

  const filteredTools = tools.filter(tool => {
    const matchesSearch = !search || 
      tool.name.toLowerCase().includes(search.toLowerCase()) ||
      tool.description.toLowerCase().includes(search.toLowerCase());
    const matchesCategory = selectedCategory === "all" || tool.category === selectedCategory;
    return matchesSearch && matchesCategory;
  });

  const handleCopySchema = async (tool) => {
    const schema = {
      name: tool.name,
      service_id: tool.service_id,
      description: tool.description,
      inputSchema: tool.inputSchema,
      pricing: tool.pricing
    };
    await navigator.clipboard.writeText(JSON.stringify(schema, null, 2));
    setCopiedId(tool.service_id);
    toast.success("Schema copied to clipboard");
    setTimeout(() => setCopiedId(null), 2000);
  };

  return (
    <div className="min-h-screen bg-void grid-bg">
      {/* Header */}
      <header className="fixed top-0 left-0 right-0 z-50 glass">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Button 
              variant="ghost" 
              size="icon"
              onClick={() => navigate("/")}
              data-testid="back-btn"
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
            onClick={() => {
              const redirectUrl = window.location.origin + '/dashboard';
              window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirectUrl)}`;
            }}
            className="rounded-full font-bold tracking-wide hover:shadow-[0_0_20px_rgba(124,58,237,0.5)]"
            data-testid="provider-login-btn"
          >
            Provider Login
          </Button>
        </div>
      </header>

      {/* Main Content */}
      <main className="pt-24 pb-12 px-6">
        <div className="max-w-7xl mx-auto">
          {/* Title */}
          <div className="mb-8 text-center">
            <h1 className="font-chivo text-3xl font-bold tracking-tight uppercase mb-2">
              MCP Tool <span className="text-primary">Registry</span>
            </h1>
            <p className="text-muted-foreground max-w-2xl mx-auto">
              Machine-readable catalog of available AI tools. Discover, evaluate, and integrate services programmatically.
            </p>
          </div>

          {/* API Endpoint Info */}
          <Card className="glass border-white/5 mb-8" data-testid="api-info-card">
            <CardContent className="py-6">
              <div className="flex items-center gap-3 mb-4">
                <div className="w-10 h-10 rounded-lg bg-secondary/20 flex items-center justify-center">
                  <Code2 className="w-5 h-5 text-secondary" />
                </div>
                <div>
                  <h3 className="font-chivo font-bold">Programmatic Access</h3>
                  <p className="text-sm text-muted-foreground">Use these endpoints for agent integration</p>
                </div>
              </div>
              <div className="space-y-3">
                <div className="p-3 rounded-lg bg-black/50 font-mono text-sm flex items-center justify-between">
                  <span>
                    <span className="text-green-400">GET</span>{" "}
                    <span className="text-muted-foreground">{BACKEND_URL}/api/mcp/tools</span>
                  </span>
                  <Badge variant="outline" className="badge-tech">List Tools</Badge>
                </div>
                <div className="p-3 rounded-lg bg-black/50 font-mono text-sm flex items-center justify-between">
                  <span>
                    <span className="text-blue-400">POST</span>{" "}
                    <span className="text-muted-foreground">{BACKEND_URL}/api/mcp/execute</span>
                  </span>
                  <Badge variant="outline" className="badge-tech">Execute Tool</Badge>
                </div>
                <div className="p-3 rounded-lg bg-black/50 font-mono text-sm flex items-center justify-between">
                  <span>
                    <span className="text-green-400">POST</span>{" "}
                    <span className="text-muted-foreground">{BACKEND_URL}/api/sandbox/execute</span>
                  </span>
                  <Badge variant="outline" className="bg-green-500/20 text-green-400 border-green-500/30">
                    <FlaskConical className="w-3 h-3 mr-1" />
                    Try Free
                  </Badge>
                </div>
                <div className="p-3 rounded-lg bg-black/50 font-mono text-sm flex items-center justify-between">
                  <span>
                    <span className="text-green-400">GET</span>{" "}
                    <span className="text-muted-foreground">{BACKEND_URL}/api/agent/discover</span>
                  </span>
                  <Badge variant="outline" className="badge-tech">Agent Discovery</Badge>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Search & Filters */}
          <div className="flex flex-col md:flex-row gap-4 mb-8">
            <div className="relative flex-1">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
              <Input
                type="text"
                placeholder="Search tools..."
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                className="pl-10 bg-black/30 border-white/10 focus:border-primary"
                data-testid="search-input"
              />
            </div>
            <div className="flex flex-wrap gap-2">
              {categories.map((cat) => (
                <Button
                  key={cat}
                  variant={selectedCategory === cat ? "default" : "outline"}
                  size="sm"
                  onClick={() => setSelectedCategory(cat)}
                  className={`rounded-full text-xs ${
                    selectedCategory === cat 
                      ? "" 
                      : "border-white/10 hover:bg-white/5"
                  }`}
                  data-testid={`filter-${cat}`}
                >
                  {cat.charAt(0).toUpperCase() + cat.slice(1)}
                </Button>
              ))}
            </div>
          </div>

          {/* Tools Grid */}
          {loading ? (
            <div className="text-center py-12">
              <div className="spinner mx-auto" />
            </div>
          ) : filteredTools.length === 0 ? (
            <Card className="glass border-white/5">
              <CardContent className="py-16 text-center">
                <Zap className="w-16 h-16 text-muted-foreground/30 mx-auto mb-4" />
                <h3 className="font-chivo text-lg font-bold mb-2">No Tools Found</h3>
                <p className="text-muted-foreground text-sm">
                  {search || selectedCategory !== "all" 
                    ? "Try adjusting your search or filters" 
                    : "No services registered yet"
                  }
                </p>
              </CardContent>
            </Card>
          ) : (
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
              {filteredTools.map((tool) => (
                <Card 
                  key={tool.service_id} 
                  className="glass border-white/5 card-hover"
                  data-testid={`tool-card-${tool.service_id}`}
                >
                  <CardContent className="p-6">
                    <div className="flex items-start justify-between mb-4">
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-2">
                          <h3 className="font-chivo font-bold text-lg tracking-tight truncate">
                            {tool.name}
                          </h3>
                          {tool.sandbox_enabled && (
                            <Badge 
                              className="bg-green-500/20 text-green-400 border-green-500/30 text-[10px] px-1.5 py-0"
                              data-testid={`sandbox-badge-${tool.service_id}`}
                            >
                              <FlaskConical className="w-3 h-3 mr-1" />
                              Try Free
                            </Badge>
                          )}
                        </div>
                        <p className="text-xs text-muted-foreground">
                          by {tool.provider}
                        </p>
                      </div>
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => handleCopySchema(tool)}
                        className="h-8 w-8"
                        data-testid={`copy-schema-${tool.service_id}`}
                      >
                        {copiedId === tool.service_id ? (
                          <Check className="w-4 h-4 text-green-400" />
                        ) : (
                          <Copy className="w-4 h-4" />
                        )}
                      </Button>
                    </div>

                    <p className="text-sm text-muted-foreground mb-4 line-clamp-2">
                      {tool.description}
                    </p>

                    <div className="space-y-3 mb-4">
                      <div className="flex items-center justify-between text-sm">
                        <span className="text-muted-foreground">Price</span>
                        <div className="flex items-center gap-2">
                          {tool.sandbox_enabled && (
                            <span className="text-xs text-green-400">
                              {tool.sandbox_call_limit} free
                            </span>
                          )}
                          <span className="font-mono text-primary font-bold">
                            {tool.pricing.price_per_request} {tool.pricing.currency}
                          </span>
                        </div>
                      </div>
                      <div className="flex items-center justify-between text-sm">
                        <span className="text-muted-foreground">Category</span>
                        <Badge variant="outline" className="badge-tech">
                          {tool.category}
                        </Badge>
                      </div>
                    </div>

                    {/* Input Schema Preview */}
                    <div className="p-3 rounded-lg bg-black/50 overflow-hidden">
                      <div className="text-[10px] uppercase tracking-wider text-muted-foreground mb-2">
                        Input Schema
                      </div>
                      <pre className="font-mono text-xs text-secondary overflow-x-auto">
                        {JSON.stringify(tool.inputSchema.properties, null, 2).slice(0, 100)}
                        {JSON.stringify(tool.inputSchema.properties).length > 100 && "..."}
                      </pre>
                    </div>

                    {tool.tags?.length > 0 && (
                      <div className="mt-4 flex flex-wrap gap-1">
                        {tool.tags.slice(0, 3).map((tag) => (
                          <Badge key={tag} variant="outline" className="badge-tech text-[10px]">
                            {tag}
                          </Badge>
                        ))}
                      </div>
                    )}

                    {/* Protocol Badges */}
                    <div className="mt-3 pt-3 border-t border-white/5">
                      <ProtocolBadges service={tool} compact />
                    </div>

                    {/* Integration Badges */}
                    <div className="mt-2">
                      <IntegrationBadges service={tool} compact />
                    </div>
                  </CardContent>
                </Card>
              ))}
            </div>
          )}

          {/* Stats */}
          <div className="mt-8 text-center text-sm text-muted-foreground">
            Showing {filteredTools.length} of {tools.length} tools
          </div>
        </div>
      </main>
    </div>
  );
}
