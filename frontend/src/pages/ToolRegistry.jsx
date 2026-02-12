import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Card, CardContent } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Badge } from "../components/ui/badge";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "../components/ui/tabs";
import { 
  Layers, 
  Search,
  ArrowLeft,
  Code2,
  Copy,
  Check,
  Zap,
  FlaskConical,
  TrendingUp,
  Flame,
  Sparkles,
  ArrowUpRight,
  Bot,
  Heart,
  GitBranch,
  Activity,
  Target,
  Percent,
  Shield,
  Trophy,
  Globe
} from "lucide-react";
import { toast } from "sonner";
import { IntegrationBadges } from "../components/IntegrationBadges";
import { ProtocolBadges } from "../components/ProtocolBadges";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function ToolRegistry() {
  const navigate = useNavigate();
  const [tools, setTools] = useState([]);
  const [trendingTools, setTrendingTools] = useState([]);
  const [hotSandbox, setHotSandbox] = useState([]);
  const [risingTools, setRisingTools] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("all");
  const [copiedId, setCopiedId] = useState(null);
  const [activeTab, setActiveTab] = useState("all");

  const categories = ["all", "general", "ai", "data", "utility", "finance", "communication", "search"];

  useEffect(() => {
    fetchTools();
    fetchTrending();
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

  const fetchTrending = async () => {
    try {
      const [trendingRes, hotSandboxRes, risingRes] = await Promise.all([
        fetch(`${API}/trending/?limit=20`),
        fetch(`${API}/trending/hot-sandbox?limit=10`),
        fetch(`${API}/trending/rising?limit=10`)
      ]);

      if (trendingRes.ok) {
        const data = await trendingRes.json();
        setTrendingTools(data.trending || []);
      }
      if (hotSandboxRes.ok) {
        const data = await hotSandboxRes.json();
        setHotSandbox(data.hot_sandbox || []);
      }
      if (risingRes.ok) {
        const data = await risingRes.json();
        setRisingTools(data.rising || []);
      }
    } catch (error) {
      console.error("Error fetching trending:", error);
    }
  };

  const filteredTools = tools.filter(tool => {
    const matchesSearch = !search || 
      (tool.display_name || tool.name).toLowerCase().includes(search.toLowerCase()) ||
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

  const TrendingBadge = ({ rank }) => (
    <Badge className="bg-gradient-to-r from-amber-500/20 to-orange-500/20 text-amber-400 border-amber-500/30 text-[10px] px-1.5 py-0">
      <TrendingUp className="w-3 h-3 mr-1" />
      #{rank}
    </Badge>
  );

  const TrendingScoreBadge = ({ score }) => (
    <div className="flex items-center gap-1 text-xs text-muted-foreground">
      <Flame className="w-3 h-3 text-orange-400" />
      <span className="text-orange-400 font-mono">{score.toFixed(1)}</span>
    </div>
  );

  const AgentRegisteredBadge = ({ promotionStatus }) => (
    <Badge 
      className={`text-[10px] px-1.5 py-0 ${
        promotionStatus === 'approved' 
          ? 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30'
          : promotionStatus === 'pending_review'
          ? 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30'
          : 'bg-blue-500/20 text-blue-400 border-blue-500/30'
      }`}
      data-testid="agent-registered-badge"
    >
      <Bot className="w-3 h-3 mr-1" />
      {promotionStatus === 'approved' ? 'Agent (Verified)' : 
       promotionStatus === 'pending_review' ? 'Agent (Pending)' : 
       'Agent-Registered'}
    </Badge>
  );

  const renderToolCard = (tool, showTrendingRank = false, showConversion = false) => (
    <Card 
      key={tool.service_id} 
      className={`glass border-white/5 card-hover ${
        tool.registered_by_agent && tool.sandbox_only ? 'border-l-2 border-l-blue-500/50' : ''
      }`}
      data-testid={`tool-card-${tool.service_id}`}
    >
      <CardContent className="p-6">
        <div className="flex items-start justify-between mb-4">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 flex-wrap">
              <h3 className="font-chivo font-bold text-lg tracking-tight truncate">
                {tool.display_name || tool.name}
              </h3>
              {showTrendingRank && tool.trending_rank && (
                <TrendingBadge rank={tool.trending_rank} />
              )}
              {tool.registered_by_agent && (
                <AgentRegisteredBadge promotionStatus={tool.promotion_status} />
              )}
              {tool.sandbox_enabled && !tool.registered_by_agent && (
                <Badge 
                  className="bg-green-500/20 text-green-400 border-green-500/30 text-[10px] px-1.5 py-0"
                  data-testid={`sandbox-badge-${tool.service_id}`}
                >
                  <FlaskConical className="w-3 h-3 mr-1" />
                  Try Free
                </Badge>
              )}
              {tool.sandbox_only && (
                <Badge 
                  className="bg-orange-500/20 text-orange-400 border-orange-500/30 text-[10px] px-1.5 py-0"
                >
                  Sandbox Only
                </Badge>
              )}
            </div>
            <p className="text-xs text-muted-foreground">
              {tool.registered_by_agent 
                ? `by Agent ${(tool.registering_agent_id || '').slice(0, 12)}...`
                : `by ${tool.provider || tool.provider_name}`
              }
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
                {tool.pricing?.price_per_request || tool.price_per_request} credits
              </span>
            </div>
          </div>
          <div className="flex items-center justify-between text-sm">
            <span className="text-muted-foreground">Category</span>
            <Badge variant="outline" className="badge-tech">
              {tool.category}
            </Badge>
          </div>
          {showTrendingRank && tool.trending_score !== undefined && (
            <div className="flex items-center justify-between text-sm">
              <span className="text-muted-foreground">Trending Score</span>
              <TrendingScoreBadge score={tool.trending_score} />
            </div>
          )}
          {showConversion && tool.conversion_rate_percent !== undefined && (
            <div className="flex items-center justify-between text-sm">
              <span className="text-muted-foreground">Conversion Rate</span>
              <span className="text-xs font-mono text-emerald-400">
                {tool.conversion_rate_percent}%
              </span>
            </div>
          )}
        </div>

        {/* Trending Metrics Preview */}
        {showTrendingRank && tool.trending_metrics && (
          <div className="grid grid-cols-3 gap-2 p-2 bg-black/30 rounded-lg mb-4">
            <div className="text-center">
              <div className="text-xs text-muted-foreground">Requests</div>
              <div className="font-mono text-sm text-white">{tool.trending_metrics.recent_requests || 0}</div>
            </div>
            <div className="text-center">
              <div className="text-xs text-muted-foreground">A2A</div>
              <div className="font-mono text-sm text-white">{tool.trending_metrics.a2a_calls || 0}</div>
            </div>
            <div className="text-center">
              <div className="text-xs text-muted-foreground">Converts</div>
              <div className="font-mono text-sm text-emerald-400">{tool.trending_metrics.sandbox_conversions || 0}</div>
            </div>
          </div>
        )}

        {tool.tags?.length > 0 && (
          <div className="flex flex-wrap gap-1 mb-3">
            {tool.tags.slice(0, 3).map((tag) => (
              <Badge key={tag} variant="outline" className="badge-tech text-[10px]">
                {tag}
              </Badge>
            ))}
          </div>
        )}

        {/* Agent Activity Metrics */}
        {tool.agent_activity && (tool.agent_activity.acp_ping_count > 0 || tool.agent_activity.a2a_call_count > 0 || tool.agent_activity.workflow_uses > 0) && (
          <div className="grid grid-cols-3 gap-2 p-2 bg-black/30 rounded-lg mb-3">
            <div className="text-center">
              <div className="text-xs text-muted-foreground flex items-center justify-center gap-1">
                <Heart className="w-3 h-3 text-green-400" />
                Health
              </div>
              <div className={`font-mono text-sm ${
                tool.agent_activity.health_status === 'healthy' ? 'text-green-400' :
                tool.agent_activity.health_status === 'degraded' ? 'text-yellow-400' :
                'text-muted-foreground'
              }`}>
                {tool.agent_activity.health_status === 'healthy' ? '✓' : 
                 tool.agent_activity.health_status === 'degraded' ? '!' : '-'}
              </div>
            </div>
            <div className="text-center">
              <div className="text-xs text-muted-foreground flex items-center justify-center gap-1">
                <Activity className="w-3 h-3 text-blue-400" />
                A2A
              </div>
              <div className="font-mono text-sm text-white">{tool.agent_activity.a2a_call_count || 0}</div>
            </div>
            <div className="text-center">
              <div className="text-xs text-muted-foreground flex items-center justify-center gap-1">
                <GitBranch className="w-3 h-3 text-purple-400" />
                Flows
              </div>
              <div className="font-mono text-sm text-white">{tool.agent_activity.workflow_uses || 0}</div>
            </div>
          </div>
        )}

        {/* Protocol Badges */}
        <div className="pt-3 border-t border-white/5">
          <ProtocolBadges service={tool} compact />
        </div>

        {/* Integration Badges */}
        <div className="mt-2">
          <IntegrationBadges service={tool} compact />
        </div>
      </CardContent>
    </Card>
  );

  const renderHotSandboxCard = (tool) => (
    <Card 
      key={tool.service_id} 
      className="glass border-white/5 card-hover border-green-500/20"
      data-testid={`hot-sandbox-${tool.service_id}`}
    >
      <CardContent className="p-5">
        <div className="flex items-start justify-between mb-3">
          <div className="flex-1 min-w-0">
            <h3 className="font-chivo font-bold tracking-tight truncate">
              {tool.display_name || tool.name}
            </h3>
            <p className="text-xs text-muted-foreground">
              by {tool.provider_name}
            </p>
          </div>
          <Badge className="bg-green-500/20 text-green-400 border-green-500/30">
            <FlaskConical className="w-3 h-3 mr-1" />
            {tool.sandbox_call_limit} free
          </Badge>
        </div>

        <div className="grid grid-cols-2 gap-3 mt-4">
          <div className="bg-black/30 rounded-lg p-3 text-center">
            <div className="text-2xl font-bold text-white">{tool.sandbox_users}</div>
            <div className="text-xs text-muted-foreground">Sandbox Users</div>
          </div>
          <div className="bg-black/30 rounded-lg p-3 text-center">
            <div className="text-2xl font-bold text-emerald-400">{tool.conversion_rate_percent}%</div>
            <div className="text-xs text-muted-foreground">Conversion</div>
          </div>
        </div>

        <div className="flex items-center justify-between mt-4 pt-3 border-t border-white/5">
          <span className="text-xs text-muted-foreground">
            {tool.total_sandbox_calls} total sandbox calls
          </span>
          <span className="font-mono text-sm text-primary">
            {tool.price_per_request} credits
          </span>
        </div>
      </CardContent>
    </Card>
  );

  const renderRisingCard = (tool) => (
    <Card 
      key={tool.service_id} 
      className="glass border-white/5 card-hover border-amber-500/20"
      data-testid={`rising-${tool.service_id}`}
    >
      <CardContent className="p-5">
        <div className="flex items-start justify-between mb-3">
          <div className="flex-1 min-w-0">
            <h3 className="font-chivo font-bold tracking-tight truncate">
              {tool.display_name || tool.name}
            </h3>
            <p className="text-xs text-muted-foreground">
              by {tool.provider_name}
            </p>
          </div>
          <div className="flex items-center gap-1 text-emerald-400">
            <ArrowUpRight className="w-4 h-4" />
            <span className="font-mono font-bold">+{tool.growth_rate_percent}%</span>
          </div>
        </div>

        <div className="grid grid-cols-2 gap-3 mt-4">
          <div className="bg-black/30 rounded-lg p-3 text-center">
            <div className="text-lg font-bold text-white">{tool.current_24h_requests}</div>
            <div className="text-xs text-muted-foreground">Last 24h</div>
          </div>
          <div className="bg-black/30 rounded-lg p-3 text-center">
            <div className="text-lg font-bold text-muted-foreground">{tool.previous_24h_requests}</div>
            <div className="text-xs text-muted-foreground">Previous 24h</div>
          </div>
        </div>

        <div className="flex items-center justify-between mt-4 pt-3 border-t border-white/5">
          <Badge variant="outline" className="badge-tech text-xs">
            {tool.category}
          </Badge>
          <span className="font-mono text-sm text-primary">
            {tool.price_per_request} credits
          </span>
        </div>
      </CardContent>
    </Card>
  );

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
              <div className="grid md:grid-cols-2 gap-3">
                <div className="p-3 rounded-lg bg-black/50 font-mono text-sm flex items-center justify-between">
                  <span>
                    <span className="text-green-400">GET</span>{" "}
                    <span className="text-muted-foreground">/api/mcp/tools</span>
                  </span>
                  <Badge variant="outline" className="badge-tech">List Tools</Badge>
                </div>
                <div className="p-3 rounded-lg bg-black/50 font-mono text-sm flex items-center justify-between">
                  <span>
                    <span className="text-blue-400">POST</span>{" "}
                    <span className="text-muted-foreground">/api/mcp/execute</span>
                  </span>
                  <Badge variant="outline" className="badge-tech">Execute Tool</Badge>
                </div>
                <div className="p-3 rounded-lg bg-black/50 font-mono text-sm flex items-center justify-between">
                  <span>
                    <span className="text-amber-400">GET</span>{" "}
                    <span className="text-muted-foreground">/api/trending/services</span>
                  </span>
                  <Badge variant="outline" className="bg-amber-500/20 text-amber-400 border-amber-500/30">
                    <TrendingUp className="w-3 h-3 mr-1" />
                    Trending
                  </Badge>
                </div>
                <div className="p-3 rounded-lg bg-black/50 font-mono text-sm flex items-center justify-between">
                  <span>
                    <span className="text-green-400">POST</span>{" "}
                    <span className="text-muted-foreground">/api/sandbox/execute</span>
                  </span>
                  <Badge variant="outline" className="bg-green-500/20 text-green-400 border-green-500/30">
                    <FlaskConical className="w-3 h-3 mr-1" />
                    Try Free
                  </Badge>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Marketplace Features Navigation */}
          <div className="grid grid-cols-2 md:grid-cols-6 gap-3 mb-8">
            <Button 
              variant="outline" 
              onClick={() => navigate("/leaderboard")}
              className="border-white/10 hover:bg-amber-500/10 hover:border-amber-500/30 justify-start"
              data-testid="nav-leaderboard"
            >
              <Trophy className="w-4 h-4 mr-2 text-amber-400" />
              Leaderboard
            </Button>
            <Button 
              variant="outline" 
              onClick={() => navigate("/workflows")}
              className="border-white/10 hover:bg-blue-500/10 hover:border-blue-500/30 justify-start"
              data-testid="nav-workflows"
            >
              <GitBranch className="w-4 h-4 mr-2 text-blue-400" />
              Workflows
            </Button>
            <Button 
              variant="outline" 
              onClick={() => navigate("/bounties")}
              className="border-white/10 hover:bg-orange-500/10 hover:border-orange-500/30 justify-start"
              data-testid="nav-bounties"
            >
              <Target className="w-4 h-4 mr-2 text-orange-400" />
              Bounties
            </Button>
            <Button 
              variant="outline" 
              onClick={() => navigate("/promotions")}
              className="border-white/10 hover:bg-purple-500/10 hover:border-purple-500/30 justify-start"
              data-testid="nav-promotions"
            >
              <Percent className="w-4 h-4 mr-2 text-purple-400" />
              Promotions
            </Button>
            <Button 
              variant="outline" 
              onClick={() => navigate("/quality")}
              className="border-white/10 hover:bg-cyan-500/10 hover:border-cyan-500/30 justify-start"
              data-testid="nav-quality"
            >
              <Shield className="w-4 h-4 mr-2 text-cyan-400" />
              Quality
            </Button>
            <Button 
              variant="outline" 
              onClick={() => navigate("/network")}
              className="border-white/10 hover:bg-emerald-500/10 hover:border-emerald-500/30 justify-start"
              data-testid="nav-network"
            >
              <Globe className="w-4 h-4 mr-2 text-emerald-400" />
              Network
            </Button>
          </div>

          {/* Tabs for Different Views */}
          <Tabs value={activeTab} onValueChange={setActiveTab} className="mb-8">
            <TabsList className="glass border border-white/10 p-1">
              <TabsTrigger 
                value="all" 
                className="data-[state=active]:bg-white/10"
                data-testid="tab-all"
              >
                <Layers className="w-4 h-4 mr-2" />
                All Tools
              </TabsTrigger>
              <TabsTrigger 
                value="trending" 
                className="data-[state=active]:bg-amber-500/20 data-[state=active]:text-amber-400"
                data-testid="tab-trending"
              >
                <TrendingUp className="w-4 h-4 mr-2" />
                Trending
              </TabsTrigger>
              <TabsTrigger 
                value="sandbox" 
                className="data-[state=active]:bg-green-500/20 data-[state=active]:text-green-400"
                data-testid="tab-sandbox"
              >
                <FlaskConical className="w-4 h-4 mr-2" />
                Try Free
              </TabsTrigger>
              <TabsTrigger 
                value="rising" 
                className="data-[state=active]:bg-emerald-500/20 data-[state=active]:text-emerald-400"
                data-testid="tab-rising"
              >
                <Sparkles className="w-4 h-4 mr-2" />
                Rising
              </TabsTrigger>
            </TabsList>

            {/* All Tools Tab */}
            <TabsContent value="all" className="mt-6">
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
                  {filteredTools.map((tool) => renderToolCard(tool, false, false))}
                </div>
              )}

              {/* Stats */}
              <div className="mt-8 text-center text-sm text-muted-foreground">
                Showing {filteredTools.length} of {tools.length} tools
              </div>
            </TabsContent>

            {/* Trending Tab */}
            <TabsContent value="trending" className="mt-6">
              <div className="mb-6">
                <h2 className="font-chivo text-xl font-bold mb-2 flex items-center gap-2">
                  <TrendingUp className="w-5 h-5 text-amber-400" />
                  Top Trending Services
                </h2>
                <p className="text-sm text-muted-foreground">
                  Ranked by weighted activity: API requests, A2A calls, protocol engagement, and sandbox conversions
                </p>
              </div>

              {trendingTools.length === 0 ? (
                <Card className="glass border-white/5">
                  <CardContent className="py-16 text-center">
                    <TrendingUp className="w-16 h-16 text-muted-foreground/30 mx-auto mb-4" />
                    <h3 className="font-chivo text-lg font-bold mb-2">No Trending Data</h3>
                    <p className="text-muted-foreground text-sm">
                      Activity data is being collected. Check back soon!
                    </p>
                  </CardContent>
                </Card>
              ) : (
                <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {trendingTools.map((tool) => renderToolCard(tool, true, false))}
                </div>
              )}
            </TabsContent>

            {/* Hot Sandbox Tab */}
            <TabsContent value="sandbox" className="mt-6">
              <div className="mb-6">
                <h2 className="font-chivo text-xl font-bold mb-2 flex items-center gap-2">
                  <FlaskConical className="w-5 h-5 text-green-400" />
                  Hot Sandbox Services
                </h2>
                <p className="text-sm text-muted-foreground">
                  Popular "Try Before You Buy" services with highest engagement and conversion rates
                </p>
              </div>

              {hotSandbox.length === 0 ? (
                <Card className="glass border-white/5">
                  <CardContent className="py-16 text-center">
                    <FlaskConical className="w-16 h-16 text-muted-foreground/30 mx-auto mb-4" />
                    <h3 className="font-chivo text-lg font-bold mb-2">No Sandbox Services</h3>
                    <p className="text-muted-foreground text-sm">
                      No services have enabled sandbox mode yet.
                    </p>
                  </CardContent>
                </Card>
              ) : (
                <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {hotSandbox.map((tool) => renderHotSandboxCard(tool))}
                </div>
              )}
            </TabsContent>

            {/* Rising Tab */}
            <TabsContent value="rising" className="mt-6">
              <div className="mb-6">
                <h2 className="font-chivo text-xl font-bold mb-2 flex items-center gap-2">
                  <Sparkles className="w-5 h-5 text-emerald-400" />
                  Rising Services
                </h2>
                <p className="text-sm text-muted-foreground">
                  Services with fastest growth in activity (24h vs previous 24h)
                </p>
              </div>

              {risingTools.length === 0 ? (
                <Card className="glass border-white/5">
                  <CardContent className="py-16 text-center">
                    <Sparkles className="w-16 h-16 text-muted-foreground/30 mx-auto mb-4" />
                    <h3 className="font-chivo text-lg font-bold mb-2">No Rising Data</h3>
                    <p className="text-muted-foreground text-sm">
                      Not enough activity data yet. Services need recent transactions to appear here.
                    </p>
                  </CardContent>
                </Card>
              ) : (
                <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
                  {risingTools.map((tool) => renderRisingCard(tool))}
                </div>
              )}
            </TabsContent>
          </Tabs>
        </div>
      </main>
    </div>
  );
}
