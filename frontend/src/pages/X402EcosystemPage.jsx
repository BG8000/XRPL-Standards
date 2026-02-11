import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Input } from "../components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "../components/ui/select";
import { 
  Layers, 
  LayoutDashboard,
  Box,
  Settings,
  LogOut,
  ExternalLink,
  TrendingUp,
  RefreshCw,
  Webhook,
  Key,
  BarChart3,
  Wallet,
  Code,
  Server,
  Search,
  CheckCircle,
  Zap,
  Globe,
  Shield,
  ArrowUpRight,
  Database,
  Activity
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function X402EcosystemPage() {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [ecosystemTools, setEcosystemTools] = useState(null);
  const [networks, setNetworks] = useState(null);
  const [trending, setTrending] = useState([]);
  const [x402Services, setX402Services] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState("ecosystem");
  const [networkFilter, setNetworkFilter] = useState("all");

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [toolsRes, networksRes, trendingRes, servicesRes] = await Promise.all([
        fetch(`${API}/x402/ecosystem/tools`, { credentials: "include" }),
        fetch(`${API}/x402/ecosystem/networks`, { credentials: "include" }),
        fetch(`${API}/x402/scan/trending`, { credentials: "include" }),
        fetch(`${API}/x402/registry`, { credentials: "include" })
      ]);

      if (toolsRes.ok) setEcosystemTools(await toolsRes.json());
      if (networksRes.ok) setNetworks(await networksRes.json());
      if (trendingRes.ok) {
        const data = await trendingRes.json();
        setTrending(data.trending || []);
      }
      if (servicesRes.ok) {
        const data = await servicesRes.json();
        setX402Services(data.services || []);
      }
    } catch (error) {
      console.error("Error fetching x402 data:", error);
    } finally {
      setLoading(false);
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

  const navItems = [
    { icon: LayoutDashboard, label: t("nav.dashboard"), path: "/dashboard" },
    { icon: Box, label: t("nav.myServices"), path: "/services" },
    { icon: BarChart3, label: t("nav.analytics"), path: "/analytics" },
    { icon: Webhook, label: t("nav.webhooks"), path: "/webhooks" },
    { icon: Key, label: t("nav.apiKeys"), path: "/api-keys" },
    { icon: Globe, label: "x402 Ecosystem", path: "/x402", active: true },
  ];

  const getCategoryIcon = (category) => {
    switch (category) {
      case "clients": return Code;
      case "servers": return Server;
      case "wallets": return Wallet;
      case "analytics": return BarChart3;
      default: return Box;
    }
  };

  const getCategoryColor = (category) => {
    switch (category) {
      case "clients": return "text-blue-400";
      case "servers": return "text-green-400";
      case "wallets": return "text-yellow-400";
      case "analytics": return "text-purple-400";
      default: return "text-gray-400";
    }
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-void flex items-center justify-center">
        <div className="spinner" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-void grid-bg">
      {/* Sidebar */}
      <aside className="sidebar" data-testid="x402-sidebar">
        <div className="p-6 border-b border-white/5">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-primary flex items-center justify-center">
              <Layers className="w-6 h-6 text-white" />
            </div>
            <div>
              <div className="font-chivo font-bold text-sm">NEXUS</div>
              <div className="text-xs text-muted-foreground">x402 Protocol</div>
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
              <Shield className="w-8 h-8 text-primary" />
              x402 Ecosystem
            </h1>
            <p className="text-muted-foreground text-sm">
              Explore the x402 payment protocol ecosystem and verify services
            </p>
          </div>
          <div className="flex items-center gap-4">
            <Button 
              variant="outline"
              onClick={fetchData}
              className="rounded-full"
              data-testid="refresh-btn"
            >
              <RefreshCw className="w-4 h-4 mr-2" />
              {t("common.refresh")}
            </Button>
            <Button
              variant="default"
              onClick={() => window.open("https://x402scan.com", "_blank")}
              className="rounded-full"
            >
              <ExternalLink className="w-4 h-4 mr-2" />
              x402scan
            </Button>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="flex gap-2 mb-8">
          {["ecosystem", "trending", "services"].map((tab) => (
            <Button
              key={tab}
              variant={activeTab === tab ? "default" : "outline"}
              onClick={() => setActiveTab(tab)}
              className="rounded-full"
              data-testid={`tab-${tab}`}
            >
              {tab === "ecosystem" && <Globe className="w-4 h-4 mr-2" />}
              {tab === "trending" && <TrendingUp className="w-4 h-4 mr-2" />}
              {tab === "services" && <Database className="w-4 h-4 mr-2" />}
              {tab.charAt(0).toUpperCase() + tab.slice(1)}
            </Button>
          ))}
        </div>

        {/* Ecosystem Tab */}
        {activeTab === "ecosystem" && ecosystemTools && (
          <div className="space-y-8">
            {/* Networks */}
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                  <Activity className="w-5 h-5 text-primary" />
                  Supported Networks
                </CardTitle>
                <CardDescription>x402 compatible blockchain networks</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  {networks?.networks?.map((net, idx) => (
                    <div key={net.id || idx} className="p-4 rounded-lg bg-white/5 hover:bg-white/10 transition-colors">
                      <div className="flex items-center gap-2">
                        <span className={`w-2 h-2 rounded-full ${net.status === 'active' ? 'bg-green-400' : 'bg-yellow-400'}`} />
                        <div className="font-medium text-sm">{net.name}</div>
                      </div>
                      <div className="text-xs text-muted-foreground mt-1">Chain ID: {net.chain_id}</div>
                      <div className="text-xs text-muted-foreground">Currency: {net.currency}</div>
                      <Badge variant="outline" className="text-xs mt-2 capitalize">{net.status}</Badge>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* Tools by Category */}
            {ecosystemTools?.ecosystem && Object.entries(ecosystemTools.ecosystem).map(([category, tools]) => {
              const CategoryIcon = getCategoryIcon(category);
              const colorClass = getCategoryColor(category);
              
              return (
                <Card key={category} className="glass border-white/5">
                  <CardHeader>
                    <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                      <CategoryIcon className={`w-5 h-5 ${colorClass}`} />
                      {category.charAt(0).toUpperCase() + category.slice(1)}
                    </CardTitle>
                    <CardDescription>
                      {category === "clients" && "SDKs and libraries for x402 client integration"}
                      {category === "servers" && "Middleware and tools for x402 server implementation"}
                      {category === "wallets" && "Compatible wallets for x402 payments"}
                      {category === "analytics" && "Analytics and monitoring tools"}
                    </CardDescription>
                  </CardHeader>
                  <CardContent>
                    <div className="grid md:grid-cols-2 gap-4">
                      {tools.map((tool, idx) => (
                        <div
                          key={idx}
                          className="p-4 rounded-lg bg-white/5 hover:bg-white/10 transition-colors cursor-pointer"
                          onClick={() => window.open(tool.url, "_blank")}
                        >
                          <div className="flex items-start justify-between">
                            <div>
                              <h4 className="font-medium">{tool.name}</h4>
                              <p className="text-sm text-muted-foreground mt-1">{tool.description}</p>
                            </div>
                            <ArrowUpRight className="w-4 h-4 text-muted-foreground flex-shrink-0" />
                          </div>
                          <div className="flex flex-wrap gap-2 mt-3">
                            {tool.type && (
                              <Badge variant="outline" className="text-xs">{tool.type}</Badge>
                            )}
                            {tool.languages?.map((lang) => (
                              <Badge key={lang} variant="secondary" className="text-xs">{lang}</Badge>
                            ))}
                            {tool.frameworks?.map((fw) => (
                              <Badge key={fw} variant="secondary" className="text-xs">{fw}</Badge>
                            ))}
                            {tool.features?.map((feat) => (
                              <Badge key={feat} variant="secondary" className="text-xs">{feat}</Badge>
                            ))}
                          </div>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        )}

        {/* Trending Tab */}
        {activeTab === "trending" && (
          <div className="space-y-6">
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                  <TrendingUp className="w-5 h-5 text-green-500" />
                  Trending on x402scan
                </CardTitle>
                <CardDescription>Top services by transaction volume (last 24h)</CardDescription>
              </CardHeader>
              <CardContent>
                {trending.length === 0 ? (
                  <div className="text-center py-12 text-muted-foreground">
                    <TrendingUp className="w-12 h-12 mx-auto mb-3 opacity-30" />
                    <p>No trending data available</p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {trending.map((item, idx) => (
                      <div
                        key={item.resource_id}
                        className="p-4 rounded-lg bg-white/5 hover:bg-white/10 transition-colors"
                      >
                        <div className="flex items-start justify-between">
                          <div className="flex items-start gap-4">
                            <div className={`w-10 h-10 rounded-full flex items-center justify-center font-bold text-lg ${
                              idx === 0 ? 'bg-yellow-500/20 text-yellow-400' :
                              idx === 1 ? 'bg-gray-400/20 text-gray-400' :
                              idx === 2 ? 'bg-orange-500/20 text-orange-400' :
                              'bg-white/10 text-muted-foreground'
                            }`}>
                              {item.trending_rank}
                            </div>
                            <div>
                              <div className="flex items-center gap-2">
                                <h4 className="font-medium">{item.name}</h4>
                                {item.verified && (
                                  <CheckCircle className="w-4 h-4 text-green-400" />
                                )}
                              </div>
                              <p className="text-sm text-muted-foreground mt-1">{item.description}</p>
                              <div className="flex items-center gap-4 mt-2 text-xs text-muted-foreground">
                                <span>Network: {item.network}</span>
                                <span className="font-mono">{item.payment_address}</span>
                              </div>
                            </div>
                          </div>
                          <div className="text-right">
                            <div className="text-lg font-bold text-green-400">${item.price_usd}</div>
                            <div className="text-xs text-muted-foreground">per request</div>
                            <div className="mt-2 text-sm">
                              <span className="text-muted-foreground">{item["24h_transactions"].toLocaleString()} txns</span>
                              <span className="text-green-400 ml-2">${item["24h_volume_usd"].toFixed(2)}</span>
                            </div>
                          </div>
                        </div>
                        <div className="flex gap-2 mt-3">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => window.open(item.x402scan_url, "_blank")}
                          >
                            <ExternalLink className="w-3 h-3 mr-1" />
                            View on x402scan
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        )}

        {/* Services Tab */}
        {activeTab === "services" && (
          <div className="space-y-6">
            <div className="flex items-center gap-4 mb-6">
              <Select value={networkFilter} onValueChange={setNetworkFilter}>
                <SelectTrigger className="w-48 bg-black/30 border-white/10">
                  <SelectValue placeholder="Filter by network" />
                </SelectTrigger>
                <SelectContent className="glass border-white/10">
                  <SelectItem value="all">All Networks</SelectItem>
                  {networks && Object.entries(networks.networks).map(([key, net]) => (
                    <SelectItem key={key} value={key}>{net.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>

            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                  <Database className="w-5 h-5 text-primary" />
                  x402-Enabled Services
                </CardTitle>
                <CardDescription>Marketplace services with x402 payment verification</CardDescription>
              </CardHeader>
              <CardContent>
                {x402Services.length === 0 ? (
                  <div className="text-center py-12 text-muted-foreground">
                    <Shield className="w-12 h-12 mx-auto mb-3 opacity-30" />
                    <p>No x402-enabled services yet</p>
                    <p className="text-sm mt-2">Configure x402 on your services to appear here</p>
                  </div>
                ) : (
                  <div className="space-y-4">
                    {x402Services
                      .filter(s => networkFilter === "all" || s.x402_network === networkFilter)
                      .map((service) => (
                        <div
                          key={service.service_id}
                          className="p-4 rounded-lg bg-white/5 hover:bg-white/10 transition-colors"
                        >
                          <div className="flex items-start justify-between">
                            <div>
                              <div className="flex items-center gap-2">
                                <h4 className="font-medium">{service.name}</h4>
                                {service.x402scan_verified && (
                                  <Badge variant="outline" className="border-green-500/50 text-green-400 text-xs">
                                    <CheckCircle className="w-3 h-3 mr-1" />
                                    Verified
                                  </Badge>
                                )}
                              </div>
                              <p className="text-sm text-muted-foreground mt-1">{service.description}</p>
                              <div className="flex items-center gap-4 mt-2 text-xs">
                                <Badge variant="secondary">{service.x402_network}</Badge>
                                <Badge variant="secondary">{service.x402_asset}</Badge>
                                <span className="text-muted-foreground font-mono">
                                  {service.x402_payment_address?.slice(0, 10)}...
                                </span>
                              </div>
                            </div>
                            <div className="text-right">
                              <div className="text-lg font-bold text-primary">{service.price_per_request}</div>
                              <div className="text-xs text-muted-foreground">{service.x402_asset}/request</div>
                            </div>
                          </div>
                          <div className="flex gap-2 mt-3">
                            {service.x402scan_links?.resource && (
                              <Button
                                variant="outline"
                                size="sm"
                                onClick={() => window.open(service.x402scan_links.resource, "_blank")}
                              >
                                <ExternalLink className="w-3 h-3 mr-1" />
                                x402scan
                              </Button>
                            )}
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => navigate(`/services/${service.service_id}`)}
                            >
                              View Details
                            </Button>
                          </div>
                        </div>
                      ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        )}

        {/* Info Banner */}
        <div className="mt-8 p-6 rounded-xl glass border border-white/5">
          <div className="flex items-start gap-4">
            <div className="w-12 h-12 rounded-lg bg-primary/20 flex items-center justify-center flex-shrink-0">
              <Shield className="w-6 h-6 text-primary" />
            </div>
            <div>
              <h3 className="font-chivo font-bold uppercase text-sm">About x402 Protocol</h3>
              <p className="text-sm text-muted-foreground mt-2">
                x402 is an open payment standard that enables instant, automatic stablecoin payments over HTTP.
                Services using x402 can be verified on x402scan for transparency.
              </p>
              <div className="flex gap-3 mt-4">
                <Button variant="outline" size="sm" onClick={() => window.open("https://docs.x402.org", "_blank")}>
                  <ExternalLink className="w-3 h-3 mr-1" />
                  Documentation
                </Button>
                <Button variant="outline" size="sm" onClick={() => window.open("https://x402.org/ecosystem", "_blank")}>
                  <ExternalLink className="w-3 h-3 mr-1" />
                  x402.org
                </Button>
              </div>
            </div>
          </div>
        </div>
      </main>
    </div>
  );
}
