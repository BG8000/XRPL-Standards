import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Input } from "../components/ui/input";
import { toast } from "sonner";
import { 
  Layers, 
  LayoutDashboard,
  Box,
  LogOut,
  Database,
  Search,
  RefreshCw,
  Download,
  ExternalLink,
  CheckCircle,
  Package,
  Tag,
  DollarSign,
  Globe,
  Webhook,
  Key,
  BarChart3,
  Settings,
  Bell,
  Server,
  Info,
  TrendingUp,
  Star,
  Flame
} from "lucide-react";
import { LanguageSwitcher } from "../components/LanguageSwitcher";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "../components/ui/select";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "../components/ui/dialog";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function MCPRegistryPage() {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [servers, setServers] = useState([]);
  const [categories, setCategories] = useState([]);
  const [popularImports, setPopularImports] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");
  const [selectedCategory, setSelectedCategory] = useState("all");
  const [cacheInfo, setCacheInfo] = useState({ cached: false, age: 0 });
  const [importDialog, setImportDialog] = useState({ open: false, server: null });
  const [importing, setImporting] = useState(false);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [serversRes, categoriesRes, popularRes] = await Promise.all([
        fetch(`${API}/mcp-registry/servers?limit=100`, { credentials: "include" }),
        fetch(`${API}/mcp-registry/categories`, { credentials: "include" }),
        fetch(`${API}/mcp-registry/popular-imports?limit=6`, { credentials: "include" })
      ]);

      if (serversRes.ok) {
        const data = await serversRes.json();
        setServers(data.servers || []);
        setCacheInfo({
          cached: data.cached,
          age: data.cache_age_seconds || 0
        });
      }
      
      if (categoriesRes.ok) {
        const data = await categoriesRes.json();
        setCategories(data.categories || []);
      }

      if (popularRes.ok) {
        const data = await popularRes.json();
        setPopularImports(data.popular_imports || []);
      }
    } catch (error) {
      console.error("Error fetching MCP registry:", error);
      toast.error(t("errors.networkError"));
    } finally {
      setLoading(false);
    }
  };

  const handleRefresh = async () => {
    setRefreshing(true);
    try {
      const res = await fetch(`${API}/mcp-registry/refresh-cache`, {
        method: "POST",
        credentials: "include"
      });
      
      if (res.ok) {
        await fetchData();
        toast.success(t("mcpRegistry.refreshCache") + " ✓");
      }
    } catch (error) {
      toast.error(t("errors.networkError"));
    } finally {
      setRefreshing(false);
    }
  };

  const handleImport = async () => {
    if (!importDialog.server) return;
    
    setImporting(true);
    try {
      const res = await fetch(`${API}/mcp-registry/import/${importDialog.server.name}`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" }
      });

      const data = await res.json();

      if (data.status === "imported") {
        toast.success(t("mcpRegistry.importSuccess"));
        // Navigate to edit the new service
        navigate(`/services/edit/${data.service_id}`);
      } else if (data.status === "already_exists") {
        toast.info(t("mcpRegistry.alreadyImported"));
        navigate(`/services/edit/${data.service_id}`);
      } else {
        toast.error(data.message || t("mcpRegistry.importFailed"));
      }
    } catch (error) {
      toast.error(t("mcpRegistry.importFailed"));
    } finally {
      setImporting(false);
      setImportDialog({ open: false, server: null });
    }
  };

  const handleLogout = async () => {
    try {
      await fetch(`${API}/auth/logout`, { method: "POST", credentials: "include" });
      navigate("/", { replace: true });
    } catch (error) {
      console.error("Logout error:", error);
    }
  };

  // Get tier badge styling
  const getTierBadge = (tier) => {
    switch (tier) {
      case "frequently_imported":
        return {
          icon: Star,
          label: t("mcpRegistry.frequentlyImported"),
          className: "bg-yellow-500/20 text-yellow-400 border-yellow-500/30"
        };
      case "popular":
        return {
          icon: TrendingUp,
          label: t("mcpRegistry.popular"),
          className: "bg-blue-500/20 text-blue-400 border-blue-500/30"
        };
      case "trending":
      default:
        return {
          icon: Flame,
          label: t("mcpRegistry.trending"),
          className: "bg-orange-500/20 text-orange-400 border-orange-500/30"
        };
    }
  };

  // Filter servers based on search and category
  const filteredServers = servers.filter(server => {
    const matchesSearch = !searchQuery || 
      server.name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
      server.description?.toLowerCase().includes(searchQuery.toLowerCase());
    
    const matchesCategory = selectedCategory === "all" || 
      server.category === selectedCategory;
    
    return matchesSearch && matchesCategory;
  });

  const navItems = [
    { icon: LayoutDashboard, label: t("nav.dashboard"), path: "/dashboard" },
    { icon: Box, label: t("nav.myServices"), path: "/services" },
    { icon: BarChart3, label: t("nav.analytics"), path: "/analytics" },
    { icon: Webhook, label: t("nav.webhooks"), path: "/webhooks" },
    { icon: Key, label: t("nav.apiKeys"), path: "/api-keys" },
    { icon: Globe, label: t("nav.x402Ecosystem"), path: "/x402" },
    { icon: Database, label: t("nav.mcpRegistry"), path: "/mcp-registry", active: true },
    { icon: Bell, label: t("nav.alertSettings"), path: "/alerts" },
    { icon: Settings, label: t("nav.admin"), path: "/admin" },
  ];

  if (loading) {
    return (
      <div className="min-h-screen bg-void flex items-center justify-center">
        <div className="text-center">
          <div className="spinner mb-4" />
          <p className="text-muted-foreground">{t("mcpRegistry.loadingServers")}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-void grid-bg">
      {/* Sidebar */}
      <aside className="sidebar" data-testid="mcp-registry-sidebar">
        <div className="p-6 border-b border-white/5">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-primary flex items-center justify-center">
              <Layers className="w-6 h-6 text-white" />
            </div>
            <div>
              <div className="font-chivo font-bold text-sm">NEXUS</div>
              <div className="text-xs text-muted-foreground">{t("nav.providerPortal")}</div>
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
              <Database className="w-8 h-8 text-primary" />
              {t("mcpRegistry.title")}
            </h1>
            <p className="text-muted-foreground text-sm">
              {t("mcpRegistry.subtitle")}
            </p>
          </div>
          <div className="flex items-center gap-4">
            <LanguageSwitcher />
            <Button 
              variant="outline"
              onClick={handleRefresh}
              disabled={refreshing}
              className="rounded-full"
              data-testid="refresh-cache-btn"
            >
              <RefreshCw className={`w-4 h-4 mr-2 ${refreshing ? 'animate-spin' : ''}`} />
              {t("mcpRegistry.refreshCache")}
            </Button>
          </div>
        </div>

        {/* Cache Status Banner */}
        <div className={`mb-6 p-4 rounded-xl glass border ${cacheInfo.cached ? 'border-blue-500/20' : 'border-green-500/20'}`}>
          <div className="flex items-center gap-3">
            <div className={`w-10 h-10 rounded-full flex items-center justify-center ${
              cacheInfo.cached ? 'bg-blue-500/20' : 'bg-green-500/20'
            }`}>
              <Server className={`w-5 h-5 ${cacheInfo.cached ? 'text-blue-400' : 'text-green-400'}`} />
            </div>
            <div>
              <div className="font-chivo font-bold uppercase text-sm">
                {t("mcpRegistry.officialRegistry")}
              </div>
              <div className="text-xs text-muted-foreground flex items-center gap-2">
                {cacheInfo.cached ? (
                  <>
                    <Badge variant="outline" className="text-xs">{t("mcpRegistry.cachedData")}</Badge>
                    <span>{Math.floor(cacheInfo.age / 60)} min ago</span>
                  </>
                ) : (
                  <Badge variant="outline" className="text-xs text-green-400 border-green-500/30">{t("mcpRegistry.liveData")}</Badge>
                )}
                <span>•</span>
                <span>{servers.length} {t("mcpRegistry.serversFound")}</span>
              </div>
            </div>
          </div>
        </div>

        {/* Popular Imports Section */}
        {popularImports.length > 0 && (
          <div className="mb-8" data-testid="popular-imports-section">
            <div className="flex items-center gap-2 mb-4">
              <Star className="w-5 h-5 text-yellow-400" />
              <h2 className="font-chivo text-lg font-bold uppercase tracking-tight">
                {t("mcpRegistry.popularImports")}
              </h2>
            </div>
            <p className="text-muted-foreground text-sm mb-4">
              {t("mcpRegistry.popularImportsSubtitle")}
            </p>
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
              {popularImports.map((item) => {
                const tierInfo = getTierBadge(item.tier);
                const TierIcon = tierInfo.icon;
                const serverName = item.server_name || item.mcp_server_name;
                return (
                  <div
                    key={serverName}
                    className="p-3 rounded-lg glass border border-white/5 hover:border-primary/30 transition-colors cursor-pointer"
                    onClick={() => {
                      const server = servers.find(s => s.name === serverName);
                      if (server) {
                        setImportDialog({ open: true, server });
                      }
                    }}
                    data-testid={`popular-import-${serverName}`}
                  >
                    <div className="flex items-center gap-2 mb-2">
                      <TierIcon className="w-4 h-4" style={{ color: tierInfo.className.includes('yellow') ? '#facc15' : tierInfo.className.includes('blue') ? '#60a5fa' : '#fb923c' }} />
                      <Badge variant="outline" className={`text-xs ${tierInfo.className}`}>
                        {tierInfo.label}
                      </Badge>
                    </div>
                    <div className="font-medium text-sm truncate" title={serverName}>
                      {serverName}
                    </div>
                    <div className="text-xs text-muted-foreground truncate mt-1">
                      {item.category}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Search and Filters */}
        <div className="flex gap-4 mb-8">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 w-4 h-4 text-muted-foreground" />
            <Input
              placeholder={t("mcpRegistry.searchPlaceholder")}
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="pl-10 glass border-white/10"
              data-testid="search-input"
            />
          </div>
          <Select value={selectedCategory} onValueChange={setSelectedCategory}>
            <SelectTrigger className="w-[200px] glass border-white/10" data-testid="category-filter">
              <SelectValue placeholder={t("mcpRegistry.allCategories")} />
            </SelectTrigger>
            <SelectContent className="glass border-white/10">
              <SelectItem value="all">{t("mcpRegistry.allCategories")}</SelectItem>
              {categories.map((cat) => (
                <SelectItem key={cat.name} value={cat.name}>{cat.name} ({cat.count})</SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>

        {/* Servers Grid */}
        {filteredServers.length === 0 ? (
          <Card className="glass border-white/5">
            <CardContent className="py-16 text-center">
              <Database className="w-16 h-16 text-muted-foreground/30 mx-auto mb-4" />
              <p className="text-muted-foreground">{t("mcpRegistry.noServersFound")}</p>
            </CardContent>
          </Card>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredServers.map((server) => (
              <Card 
                key={server.name} 
                className="glass border-white/5 card-hover"
                data-testid={`server-card-${server.name}`}
              >
                <CardHeader>
                  <div className="flex items-start justify-between">
                    <div className="flex-1 min-w-0">
                      <CardTitle className="font-chivo text-lg tracking-tight truncate flex items-center gap-2">
                        <Package className="w-5 h-5 text-primary" />
                        {server.name}
                      </CardTitle>
                      {server.already_imported && (
                        <Badge className="mt-2 bg-green-500/20 text-green-400 border-green-500/30">
                          <CheckCircle className="w-3 h-3 mr-1" />
                          {t("mcpRegistry.alreadyImported")}
                        </Badge>
                      )}
                    </div>
                  </div>
                  <CardDescription className="line-clamp-2 mt-2">
                    {server.description || "No description available"}
                  </CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    {server.category && (
                      <div className="flex items-center gap-2 text-sm">
                        <Tag className="w-4 h-4 text-muted-foreground" />
                        <Badge variant="outline" className="badge-tech">
                          {server.category}
                        </Badge>
                      </div>
                    )}
                    
                    {server.suggested_price && (
                      <div className="flex items-center gap-2 text-sm">
                        <DollarSign className="w-4 h-4 text-muted-foreground" />
                        <span className="text-muted-foreground">{t("mcpRegistry.suggestedPrice")}:</span>
                        <span className="font-mono text-primary">{server.suggested_price} {t("common.credits")}</span>
                      </div>
                    )}

                    {server.tags && server.tags.length > 0 && (
                      <div className="flex flex-wrap gap-1">
                        {server.tags.slice(0, 3).map((tag) => (
                          <Badge key={tag} variant="outline" className="text-xs badge-tech">
                            {tag}
                          </Badge>
                        ))}
                        {server.tags.length > 3 && (
                          <Badge variant="outline" className="text-xs badge-tech">
                            +{server.tags.length - 3}
                          </Badge>
                        )}
                      </div>
                    )}
                  </div>

                  <div className="mt-4 pt-4 border-t border-white/5 flex gap-2">
                    <Button
                      variant="outline"
                      size="sm"
                      className="flex-1 rounded-full"
                      onClick={() => setImportDialog({ open: true, server })}
                      disabled={server.already_imported}
                      data-testid={`import-btn-${server.name}`}
                    >
                      <Download className="w-4 h-4 mr-1" />
                      {server.already_imported ? t("mcpRegistry.alreadyImported") : t("mcpRegistry.import")}
                    </Button>
                    {server.mcp_registry_url && (
                      <Button
                        variant="ghost"
                        size="sm"
                        className="rounded-full"
                        onClick={() => window.open(server.mcp_registry_url, '_blank')}
                        data-testid={`details-btn-${server.name}`}
                      >
                        <ExternalLink className="w-4 h-4" />
                      </Button>
                    )}
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </main>

      {/* Import Confirmation Dialog */}
      <Dialog open={importDialog.open} onOpenChange={(open) => setImportDialog({ ...importDialog, open })}>
        <DialogContent className="glass border-white/10">
          <DialogHeader>
            <DialogTitle className="font-chivo flex items-center gap-2">
              <Download className="w-5 h-5 text-primary" />
              {t("mcpRegistry.importToMarketplace")}
            </DialogTitle>
            <DialogDescription>
              {t("mcpRegistry.configureAfterImport")}
            </DialogDescription>
          </DialogHeader>
          
          {importDialog.server && (
            <div className="space-y-4 py-4">
              <div className="p-4 rounded-lg bg-white/5">
                <div className="font-medium flex items-center gap-2">
                  <Package className="w-4 h-4 text-primary" />
                  {importDialog.server.name}
                </div>
                <p className="text-sm text-muted-foreground mt-2 line-clamp-3">
                  {importDialog.server.description}
                </p>
              </div>
              
              <div className="flex items-center gap-4 text-sm">
                {importDialog.server.category && (
                  <div className="flex items-center gap-1">
                    <Tag className="w-4 h-4 text-muted-foreground" />
                    <span>{importDialog.server.category}</span>
                  </div>
                )}
                {importDialog.server.suggested_price && (
                  <div className="flex items-center gap-1">
                    <DollarSign className="w-4 h-4 text-muted-foreground" />
                    <span>{importDialog.server.suggested_price} {t("common.credits")}</span>
                  </div>
                )}
              </div>

              <div className="p-3 rounded-lg bg-blue-500/10 border border-blue-500/20 flex items-start gap-2">
                <Info className="w-4 h-4 text-blue-400 mt-0.5" />
                <p className="text-xs text-blue-300">
                  {t("mcpRegistry.configureAfterImport")}
                </p>
              </div>
            </div>
          )}

          <DialogFooter>
            <Button 
              variant="outline" 
              onClick={() => setImportDialog({ open: false, server: null })}
              className="rounded-full"
            >
              {t("common.cancel")}
            </Button>
            <Button 
              onClick={handleImport}
              disabled={importing}
              className="rounded-full"
              data-testid="confirm-import-btn"
            >
              {importing ? (
                <>
                  <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                  {t("mcpRegistry.importing")}
                </>
              ) : (
                <>
                  <Download className="w-4 h-4 mr-2" />
                  {t("mcpRegistry.import")}
                </>
              )}
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
