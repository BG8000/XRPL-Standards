import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Input } from "../components/ui/input";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "../components/ui/tabs";
import {
  GitBranch,
  ArrowLeft,
  Plus,
  Star,
  GitFork,
  Play,
  TrendingUp,
  Search,
  Users,
  DollarSign,
  Sparkles,
  ChevronRight,
  RefreshCw,
  Copy,
  Check,
  Award
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function WorkflowMarketplacePage() {
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState("discover");
  const [templates, setTemplates] = useState([]);
  const [trendingTemplates, setTrendingTemplates] = useState([]);
  const [featuredTemplates, setFeaturedTemplates] = useState([]);
  const [categories, setCategories] = useState([]);
  const [myTemplates, setMyTemplates] = useState(null);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [selectedCategory, setSelectedCategory] = useState(null);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [templatesRes, trendingRes, featuredRes, categoriesRes] = await Promise.all([
        fetch(`${API}/workflow-marketplace/templates?limit=20`),
        fetch(`${API}/workflow-marketplace/trending`),
        fetch(`${API}/workflow-marketplace/featured`),
        fetch(`${API}/workflow-marketplace/categories`)
      ]);

      if (templatesRes.ok) setTemplates((await templatesRes.json()).templates || []);
      if (trendingRes.ok) setTrendingTemplates((await trendingRes.json()).trending || []);
      if (featuredRes.ok) setFeaturedTemplates((await featuredRes.json()).featured || []);
      if (categoriesRes.ok) setCategories((await categoriesRes.json()).categories || []);
    } catch (error) {
      console.error("Error fetching workflow data:", error);
    } finally {
      setLoading(false);
    }
  };

  const fetchMyTemplates = async () => {
    try {
      const token = document.cookie.split('; ').find(c => c.startsWith('session_token='))?.split('=')[1];
      if (!token) return;

      const res = await fetch(`${API}/workflow-marketplace/my-templates`, {
        headers: { "Authorization": `Bearer ${token}` }
      });
      
      if (res.ok) {
        setMyTemplates(await res.json());
      }
    } catch (error) {
      console.error("Error fetching my templates:", error);
    }
  };

  useEffect(() => {
    if (activeTab === "my-workflows") {
      fetchMyTemplates();
    }
  }, [activeTab]);

  const filteredTemplates = templates.filter(t => {
    const matchesSearch = !search || 
      t.name?.toLowerCase().includes(search.toLowerCase()) ||
      t.description?.toLowerCase().includes(search.toLowerCase());
    const matchesCategory = !selectedCategory || t.category === selectedCategory;
    return matchesSearch && matchesCategory;
  });

  const renderTemplateCard = (template, featured = false) => (
    <Card 
      key={template.template_id}
      className={`glass border-white/5 hover:border-primary/30 transition-all cursor-pointer ${featured ? 'ring-1 ring-primary/30' : ''}`}
      onClick={() => navigate(`/workflows/${template.template_id}`)}
      data-testid={`workflow-card-${template.template_id}`}
    >
      <CardContent className="p-5">
        <div className="flex items-start justify-between mb-3">
          <div className="flex-1 min-w-0">
            <div className="flex items-center gap-2 mb-1">
              {featured && <Sparkles className="w-4 h-4 text-yellow-400" />}
              <h3 className="font-chivo font-bold truncate">{template.name}</h3>
            </div>
            <p className="text-xs text-muted-foreground">by {template.creator_name || "Anonymous"}</p>
          </div>
          <Badge className="bg-primary/20 text-primary border-primary/30 text-xs">
            {template.step_count} steps
          </Badge>
        </div>

        <p className="text-sm text-muted-foreground mb-4 line-clamp-2">
          {template.description || "No description provided"}
        </p>

        {/* Stats Row */}
        <div className="flex items-center gap-4 text-xs text-muted-foreground mb-3">
          <div className="flex items-center gap-1">
            <Play className="w-3 h-3" />
            <span>{template.usage_count || 0} uses</span>
          </div>
          <div className="flex items-center gap-1">
            <GitFork className="w-3 h-3" />
            <span>{template.fork_count || 0} forks</span>
          </div>
          {template.average_rating > 0 && (
            <div className="flex items-center gap-1">
              <Star className="w-3 h-3 text-yellow-400" />
              <span>{template.average_rating.toFixed(1)}</span>
            </div>
          )}
        </div>

        {/* Tags */}
        <div className="flex items-center gap-2 flex-wrap">
          <Badge variant="outline" className="text-[10px]">
            {template.category || "general"}
          </Badge>
          {template.tags?.slice(0, 2).map(tag => (
            <Badge key={tag} variant="outline" className="text-[10px] bg-white/5">
              {tag}
            </Badge>
          ))}
        </div>

        {/* Cost */}
        {template.estimated_cost > 0 && (
          <div className="mt-3 pt-3 border-t border-white/5 flex items-center justify-between">
            <span className="text-xs text-muted-foreground">Est. cost per run:</span>
            <span className="font-mono text-sm text-primary">{template.estimated_cost} credits</span>
          </div>
        )}
      </CardContent>
    </Card>
  );

  if (loading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <RefreshCw className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background" data-testid="workflow-marketplace-page">
      {/* Header */}
      <header className="border-b border-white/5 bg-black/20 backdrop-blur-xl sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <Button variant="ghost" size="icon" onClick={() => navigate(-1)}>
                <ArrowLeft className="w-5 h-5" />
              </Button>
              <div className="flex items-center gap-2">
                <GitBranch className="w-6 h-6 text-primary" />
                <h1 className="font-chivo text-xl font-bold uppercase tracking-tight">
                  Workflow Marketplace
                </h1>
              </div>
            </div>
            <Button onClick={() => navigate("/workflows/create")} className="rounded-full">
              <Plus className="w-4 h-4 mr-2" />
              Publish Workflow
            </Button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8">
        {/* Hero Stats */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <Card className="glass border-white/5">
            <CardContent className="p-4 flex items-center gap-3">
              <div className="p-2 rounded-lg bg-primary/20">
                <GitBranch className="w-5 h-5 text-primary" />
              </div>
              <div>
                <p className="text-2xl font-bold font-mono">{templates.length}</p>
                <p className="text-xs text-muted-foreground">Workflows</p>
              </div>
            </CardContent>
          </Card>
          <Card className="glass border-white/5">
            <CardContent className="p-4 flex items-center gap-3">
              <div className="p-2 rounded-lg bg-blue-500/20">
                <Users className="w-5 h-5 text-blue-400" />
              </div>
              <div>
                <p className="text-2xl font-bold font-mono">
                  {templates.reduce((sum, t) => sum + (t.usage_count || 0), 0)}
                </p>
                <p className="text-xs text-muted-foreground">Total Uses</p>
              </div>
            </CardContent>
          </Card>
          <Card className="glass border-white/5">
            <CardContent className="p-4 flex items-center gap-3">
              <div className="p-2 rounded-lg bg-purple-500/20">
                <GitFork className="w-5 h-5 text-purple-400" />
              </div>
              <div>
                <p className="text-2xl font-bold font-mono">
                  {templates.reduce((sum, t) => sum + (t.fork_count || 0), 0)}
                </p>
                <p className="text-xs text-muted-foreground">Total Forks</p>
              </div>
            </CardContent>
          </Card>
          <Card className="glass border-white/5">
            <CardContent className="p-4 flex items-center gap-3">
              <div className="p-2 rounded-lg bg-green-500/20">
                <DollarSign className="w-5 h-5 text-green-400" />
              </div>
              <div>
                <p className="text-2xl font-bold font-mono">5%</p>
                <p className="text-xs text-muted-foreground">Creator Royalty</p>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="glass mb-6">
            <TabsTrigger value="discover" className="data-[state=active]:bg-primary/20">
              <Search className="w-4 h-4 mr-2" />
              Discover
            </TabsTrigger>
            <TabsTrigger value="trending" className="data-[state=active]:bg-primary/20">
              <TrendingUp className="w-4 h-4 mr-2" />
              Trending
            </TabsTrigger>
            <TabsTrigger value="featured" className="data-[state=active]:bg-primary/20">
              <Award className="w-4 h-4 mr-2" />
              Featured
            </TabsTrigger>
            <TabsTrigger value="my-workflows" className="data-[state=active]:bg-primary/20">
              <GitBranch className="w-4 h-4 mr-2" />
              My Workflows
            </TabsTrigger>
          </TabsList>

          {/* Discover Tab */}
          <TabsContent value="discover">
            {/* Search & Filters */}
            <div className="flex items-center gap-4 mb-6">
              <div className="relative flex-1 max-w-md">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                <Input
                  placeholder="Search workflows..."
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  className="pl-10 bg-black/20"
                />
              </div>
              <div className="flex items-center gap-2 flex-wrap">
                <Button
                  variant={!selectedCategory ? "default" : "outline"}
                  size="sm"
                  onClick={() => setSelectedCategory(null)}
                >
                  All
                </Button>
                {categories.slice(0, 5).map(cat => (
                  <Button
                    key={cat.name}
                    variant={selectedCategory === cat.name ? "default" : "outline"}
                    size="sm"
                    onClick={() => setSelectedCategory(cat.name)}
                  >
                    {cat.name} ({cat.template_count})
                  </Button>
                ))}
              </div>
            </div>

            {/* Template Grid */}
            {filteredTemplates.length > 0 ? (
              <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
                {filteredTemplates.map(t => renderTemplateCard(t))}
              </div>
            ) : (
              <div className="text-center py-16">
                <GitBranch className="w-16 h-16 mx-auto mb-4 opacity-20" />
                <h3 className="text-xl font-bold mb-2">No Workflows Found</h3>
                <p className="text-muted-foreground mb-4">
                  {search ? "Try adjusting your search" : "Be the first to publish a workflow!"}
                </p>
                <Button onClick={() => navigate("/workflows/create")}>
                  <Plus className="w-4 h-4 mr-2" />
                  Create Workflow
                </Button>
              </div>
            )}
          </TabsContent>

          {/* Trending Tab */}
          <TabsContent value="trending">
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
              {trendingTemplates.length > 0 ? (
                trendingTemplates.map(t => renderTemplateCard(t))
              ) : (
                <div className="col-span-full text-center py-16">
                  <TrendingUp className="w-16 h-16 mx-auto mb-4 opacity-20" />
                  <h3 className="text-xl font-bold mb-2">No Trending Workflows Yet</h3>
                  <p className="text-muted-foreground">
                    Publish a workflow to start trending!
                  </p>
                </div>
              )}
            </div>
          </TabsContent>

          {/* Featured Tab */}
          <TabsContent value="featured">
            <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
              {featuredTemplates.length > 0 ? (
                featuredTemplates.map(t => renderTemplateCard(t, true))
              ) : (
                <div className="col-span-full text-center py-16">
                  <Award className="w-16 h-16 mx-auto mb-4 opacity-20" />
                  <h3 className="text-xl font-bold mb-2">No Featured Workflows Yet</h3>
                  <p className="text-muted-foreground">
                    Top-rated workflows will appear here.
                  </p>
                </div>
              )}
            </div>
          </TabsContent>

          {/* My Workflows Tab */}
          <TabsContent value="my-workflows">
            {myTemplates ? (
              <>
                {/* Stats */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
                  <Card className="glass border-white/5">
                    <CardContent className="p-4">
                      <p className="text-2xl font-bold font-mono">{myTemplates.total_templates}</p>
                      <p className="text-xs text-muted-foreground">My Workflows</p>
                    </CardContent>
                  </Card>
                  <Card className="glass border-white/5">
                    <CardContent className="p-4">
                      <p className="text-2xl font-bold font-mono">{myTemplates.stats?.total_usage || 0}</p>
                      <p className="text-xs text-muted-foreground">Total Uses</p>
                    </CardContent>
                  </Card>
                  <Card className="glass border-white/5">
                    <CardContent className="p-4">
                      <p className="text-2xl font-bold font-mono">{myTemplates.stats?.total_forks || 0}</p>
                      <p className="text-xs text-muted-foreground">Total Forks</p>
                    </CardContent>
                  </Card>
                  <Card className="glass border-white/5">
                    <CardContent className="p-4">
                      <p className="text-2xl font-bold font-mono text-green-400">
                        {myTemplates.stats?.total_earnings || 0}
                      </p>
                      <p className="text-xs text-muted-foreground">Royalties Earned</p>
                    </CardContent>
                  </Card>
                </div>

                {/* My Templates */}
                {myTemplates.templates?.length > 0 ? (
                  <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
                    {myTemplates.templates.map(t => renderTemplateCard(t))}
                  </div>
                ) : (
                  <div className="text-center py-16">
                    <GitBranch className="w-16 h-16 mx-auto mb-4 opacity-20" />
                    <h3 className="text-xl font-bold mb-2">No Workflows Yet</h3>
                    <p className="text-muted-foreground mb-4">
                      Create your first workflow and start earning royalties!
                    </p>
                    <Button onClick={() => navigate("/workflows/create")}>
                      <Plus className="w-4 h-4 mr-2" />
                      Create Workflow
                    </Button>
                  </div>
                )}
              </>
            ) : (
              <div className="text-center py-16">
                <p className="text-muted-foreground">Please sign in to view your workflows</p>
                <Button className="mt-4" onClick={() => navigate("/")}>
                  Sign In
                </Button>
              </div>
            )}
          </TabsContent>
        </Tabs>
      </main>
    </div>
  );
}
