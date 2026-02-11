import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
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
  Webhook,
  Key,
  BarChart3,
  TrendingUp,
  Users,
  DollarSign,
  Activity,
  RefreshCw,
  Globe,
  Bell,
  Database,
  MessageSquare,
  Radio,
  UserCheck,
  FlaskConical,
  Network,
  Zap
} from "lucide-react";
import {
  LineChart,
  Line,
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell
} from "recharts";
import { format, parseISO } from "date-fns";
import { LanguageSwitcher } from "../components/LanguageSwitcher";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const CHART_COLORS = ["#7C3AED", "#06B6D4", "#10B981", "#F59E0B", "#EF4444"];

export default function AnalyticsPage() {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [loading, setLoading] = useState(true);
  const [period, setPeriod] = useState("30");
  const [overview, setOverview] = useState(null);
  const [requestsData, setRequestsData] = useState([]);
  const [topServices, setTopServices] = useState({ by_requests: [], by_revenue: [] });
  const [agentStats, setAgentStats] = useState({ top_agents: [], total_unique_agents: 0 });
  const [protocolStats, setProtocolStats] = useState(null);

  useEffect(() => {
    fetchAllAnalytics();
  }, [period]);

  const fetchAllAnalytics = async () => {
    setLoading(true);
    try {
      const [overviewRes, requestsRes, topRes, agentsRes, protocolsRes] = await Promise.all([
        fetch(`${API}/analytics/provider/overview`, { credentials: "include" }),
        fetch(`${API}/analytics/provider/requests-over-time?days=${period}`, { credentials: "include" }),
        fetch(`${API}/analytics/provider/top-services?limit=5`, { credentials: "include" }),
        fetch(`${API}/analytics/provider/agents?limit=5`, { credentials: "include" }),
        fetch(`${API}/analytics/provider/protocols`, { credentials: "include" })
      ]);

      if (overviewRes.ok) setOverview(await overviewRes.json());
      if (requestsRes.ok) {
        const data = await requestsRes.json();
        setRequestsData(data.data || []);
      }
      if (topRes.ok) setTopServices(await topRes.json());
      if (agentsRes.ok) setAgentStats(await agentsRes.json());
      if (protocolsRes.ok) setProtocolStats(await protocolsRes.json());
    } catch (error) {
      console.error("Failed to fetch analytics:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = async () => {
    await fetch(`${API}/auth/logout`, { method: "POST", credentials: "include" });
    navigate("/", { replace: true });
  };

  const navItems = [
    { icon: LayoutDashboard, label: t("nav.dashboard"), path: "/dashboard" },
    { icon: Box, label: t("nav.myServices"), path: "/services" },
    { icon: BarChart3, label: t("nav.analytics"), path: "/analytics", active: true },
    { icon: Webhook, label: t("nav.webhooks"), path: "/webhooks" },
    { icon: Key, label: t("nav.apiKeys"), path: "/api-keys" },
    { icon: Globe, label: t("nav.x402Ecosystem"), path: "/x402" },
    { icon: Database, label: t("nav.mcpRegistry"), path: "/mcp-registry" },
    { icon: Bell, label: t("nav.alertSettings"), path: "/alerts" },
    { icon: Settings, label: t("nav.admin"), path: "/admin" },
  ];

  const formatDate = (dateStr) => {
    try {
      return format(parseISO(dateStr), "MMM d");
    } catch {
      return dateStr;
    }
  };

  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      return (
        <div className="glass p-3 rounded-lg border border-white/10">
          <p className="text-sm font-medium mb-2">{formatDate(label)}</p>
          {payload.map((entry, index) => (
            <p key={index} className="text-xs" style={{ color: entry.color }}>
              {entry.name}: {entry.name === "Revenue" ? `${entry.value} credits` : entry.value}
            </p>
          ))}
        </div>
      );
    }
    return null;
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
      <aside className="sidebar" data-testid="analytics-sidebar">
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
          <button onClick={handleLogout} className="sidebar-link w-full text-destructive hover:text-destructive">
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
            <h1 className="font-chivo text-2xl font-bold tracking-tight uppercase">{t("analytics.title")}</h1>
            <p className="text-muted-foreground text-sm">{t("analytics.subtitle")}</p>
          </div>
          <div className="flex items-center gap-4">
            <LanguageSwitcher />
            <Select value={period} onValueChange={setPeriod}>
              <SelectTrigger className="w-40 bg-black/30 border-white/10">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="glass border-white/10">
                <SelectItem value="7">{t("analytics.last7Days")}</SelectItem>
                <SelectItem value="14">{t("analytics.last14Days")}</SelectItem>
                <SelectItem value="30">{t("analytics.last30Days")}</SelectItem>
                <SelectItem value="90">{t("analytics.last90Days")}</SelectItem>
              </SelectContent>
            </Select>
            <Button variant="outline" onClick={fetchAllAnalytics} className="rounded-full" data-testid="refresh-analytics">
              <RefreshCw className="w-4 h-4 mr-2" />
              {t("common.refresh")}
            </Button>
          </div>
        </div>

        {/* Overview Stats */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <Card className="glass border-white/5 card-hover" data-testid="stat-services">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">{t("analytics.totalServices")}</CardTitle>
              <Box className="w-4 h-4 text-primary" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold">{overview?.total_services || 0}</div>
              <p className="text-xs text-muted-foreground mt-1">{overview?.active_services || 0} {t("common.active").toLowerCase()}</p>
            </CardContent>
          </Card>

          <Card className="glass border-white/5 card-hover" data-testid="stat-requests">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">{t("analytics.totalRequests")}</CardTitle>
              <Activity className="w-4 h-4 text-secondary" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold">{overview?.total_requests?.toLocaleString() || 0}</div>
              <p className="text-xs text-muted-foreground mt-1">{t("analytics.allTime")}</p>
            </CardContent>
          </Card>

          <Card className="glass border-white/5 card-hover" data-testid="stat-revenue">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">{t("analytics.totalRevenue")}</CardTitle>
              <DollarSign className="w-4 h-4 text-green-500" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold text-green-400">{overview?.total_revenue?.toLocaleString() || 0}</div>
              <p className="text-xs text-muted-foreground mt-1">{t("analytics.creditsEarned")}</p>
            </CardContent>
          </Card>

          <Card className="glass border-white/5 card-hover" data-testid="stat-agents">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">{t("analytics.uniqueAgents")}</CardTitle>
              <Users className="w-4 h-4 text-yellow-500" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold">{agentStats?.total_unique_agents || 0}</div>
              <p className="text-xs text-muted-foreground mt-1">{t("analytics.usingYourServices")}</p>
            </CardContent>
          </Card>
        </div>

        {/* Charts Row 1 */}
        <div className="grid lg:grid-cols-2 gap-6 mb-8">
          {/* Requests Over Time */}
          <Card className="glass border-white/5" data-testid="chart-requests">
            <CardHeader>
              <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                <TrendingUp className="w-5 h-5 text-primary" />
                {t("analytics.requestsOverTime")}
              </CardTitle>
              <CardDescription>{t("analytics.dailyApiCalls")}</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-64">
                {requestsData.length > 0 ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={requestsData}>
                      <defs>
                        <linearGradient id="requestsGradient" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#7C3AED" stopOpacity={0.3}/>
                          <stop offset="95%" stopColor="#7C3AED" stopOpacity={0}/>
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                      <XAxis dataKey="date" tickFormatter={formatDate} tick={{ fill: '#666', fontSize: 11 }} axisLine={false} />
                      <YAxis tick={{ fill: '#666', fontSize: 11 }} axisLine={false} />
                      <Tooltip content={<CustomTooltip />} />
                      <Area type="monotone" dataKey="requests" name="Requests" stroke="#7C3AED" fill="url(#requestsGradient)" strokeWidth={2} />
                    </AreaChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="h-full flex items-center justify-center text-muted-foreground">{t("common.noData")}</div>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Revenue Over Time */}
          <Card className="glass border-white/5" data-testid="chart-revenue">
            <CardHeader>
              <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                <DollarSign className="w-5 h-5 text-green-500" />
                {t("analytics.revenueOverTime")}
              </CardTitle>
              <CardDescription>{t("analytics.dailyEarnings")}</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-64">
                {requestsData.length > 0 ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={requestsData}>
                      <defs>
                        <linearGradient id="revenueGradient" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#10B981" stopOpacity={0.3}/>
                          <stop offset="95%" stopColor="#10B981" stopOpacity={0}/>
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                      <XAxis dataKey="date" tickFormatter={formatDate} tick={{ fill: '#666', fontSize: 11 }} axisLine={false} />
                      <YAxis tick={{ fill: '#666', fontSize: 11 }} axisLine={false} />
                      <Tooltip content={<CustomTooltip />} />
                      <Area type="monotone" dataKey="revenue" name="Revenue" stroke="#10B981" fill="url(#revenueGradient)" strokeWidth={2} />
                    </AreaChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="h-full flex items-center justify-center text-muted-foreground">{t("common.noData")}</div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Charts Row 2 */}
        <div className="grid lg:grid-cols-2 gap-6 mb-8">
          {/* Top Services by Requests */}
          <Card className="glass border-white/5" data-testid="chart-top-requests">
            <CardHeader>
              <CardTitle className="font-chivo text-lg uppercase tracking-tight">{t("analytics.topServicesByRequests")}</CardTitle>
              <CardDescription>{t("analytics.mostCalledServices")}</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-64">
                {topServices.by_requests?.length > 0 ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={topServices.by_requests} layout="vertical">
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" horizontal={false} />
                      <XAxis type="number" tick={{ fill: '#666', fontSize: 11 }} axisLine={false} />
                      <YAxis dataKey="name" type="category" width={120} tick={{ fill: '#999', fontSize: 11 }} axisLine={false} />
                      <Tooltip content={<CustomTooltip />} />
                      <Bar dataKey="value" name="Requests" fill="#7C3AED" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="h-full flex items-center justify-center text-muted-foreground">{t("analytics.noServicesYet")}</div>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Top Services by Revenue */}
          <Card className="glass border-white/5" data-testid="chart-top-revenue">
            <CardHeader>
              <CardTitle className="font-chivo text-lg uppercase tracking-tight">{t("analytics.topServicesByRevenue")}</CardTitle>
              <CardDescription>{t("analytics.highestEarningServices")}</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-64">
                {topServices.by_revenue?.length > 0 ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={topServices.by_revenue} layout="vertical">
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" horizontal={false} />
                      <XAxis type="number" tick={{ fill: '#666', fontSize: 11 }} axisLine={false} />
                      <YAxis dataKey="name" type="category" width={120} tick={{ fill: '#999', fontSize: 11 }} axisLine={false} />
                      <Tooltip content={<CustomTooltip />} />
                      <Bar dataKey="value" name="Revenue" fill="#10B981" radius={[0, 4, 4, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="h-full flex items-center justify-center text-muted-foreground">{t("analytics.noRevenueYet")}</div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Top Agents Table */}
        <Card className="glass border-white/5" data-testid="table-top-agents">
          <CardHeader>
            <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
              <Users className="w-5 h-5 text-secondary" />
              {t("analytics.topAgents")}
            </CardTitle>
            <CardDescription>{t("analytics.agentsWithMostActivity")}</CardDescription>
          </CardHeader>
          <CardContent>
            {agentStats.top_agents?.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>{t("analytics.agentId")}</th>
                      <th>{t("analytics.totalRequests")}</th>
                      <th>{t("analytics.totalSpent")}</th>
                      <th>{t("analytics.servicesUsed")}</th>
                    </tr>
                  </thead>
                  <tbody>
                    {agentStats.top_agents.map((agent, index) => (
                      <tr key={agent.agent_id}>
                        <td className="font-mono text-sm">
                          <div className="flex items-center gap-2">
                            <span className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold ${
                              index === 0 ? 'bg-yellow-500/20 text-yellow-400' :
                              index === 1 ? 'bg-gray-400/20 text-gray-400' :
                              index === 2 ? 'bg-orange-500/20 text-orange-400' :
                              'bg-white/5 text-muted-foreground'
                            }`}>
                              {index + 1}
                            </span>
                            {agent.agent_id.slice(0, 20)}...
                          </div>
                        </td>
                        <td className="font-mono">{agent.total_requests.toLocaleString()}</td>
                        <td className="font-mono text-green-400">{agent.total_spent.toFixed(2)}</td>
                        <td>
                          <Badge variant="outline" className="badge-tech">{agent.services_count}</Badge>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="text-center py-12 text-muted-foreground">
                <Users className="w-12 h-12 mx-auto mb-3 opacity-30" />
                <p>{t("analytics.noAgentsYet")}</p>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Protocol Analytics */}
        <Card className="glass border-white/5 mt-8" data-testid="protocol-analytics">
          <CardHeader>
            <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
              <Network className="w-5 h-5 text-cyan-400" />
              Protocol Analytics
            </CardTitle>
            <CardDescription>Performance metrics for ACP, A2A, ANP, AG-UI, and Sandbox protocols</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {/* ACP Stats */}
              <div className="p-4 rounded-lg bg-black/30 border border-white/5">
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-10 h-10 rounded-lg bg-blue-500/20 flex items-center justify-center">
                    <MessageSquare className="w-5 h-5 text-blue-400" />
                  </div>
                  <div>
                    <p className="font-medium">ACP</p>
                    <p className="text-xs text-muted-foreground">Agent Communication</p>
                  </div>
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Enabled Services</span>
                    <span className="font-mono">{protocolStats?.protocols?.acp?.enabled_services || 0}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Total Messages</span>
                    <span className="font-mono">{protocolStats?.protocols?.acp?.total_messages || 0}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Success Rate</span>
                    <span className="font-mono text-green-400">{protocolStats?.protocols?.acp?.success_rate || 0}%</span>
                  </div>
                </div>
              </div>

              {/* A2A Stats */}
              <div className="p-4 rounded-lg bg-black/30 border border-white/5">
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-10 h-10 rounded-lg bg-purple-500/20 flex items-center justify-center">
                    <Users className="w-5 h-5 text-purple-400" />
                  </div>
                  <div>
                    <p className="font-medium">A2A</p>
                    <p className="text-xs text-muted-foreground">Agent-to-Agent</p>
                  </div>
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Enabled Services</span>
                    <span className="font-mono">{protocolStats?.protocols?.a2a?.enabled_services || 0}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Total Calls</span>
                    <span className="font-mono">{protocolStats?.protocols?.a2a?.total_calls || 0}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Unique Callers</span>
                    <span className="font-mono text-purple-400">{protocolStats?.protocols?.a2a?.unique_callers || 0}</span>
                  </div>
                </div>
              </div>

              {/* ANP Stats */}
              <div className="p-4 rounded-lg bg-black/30 border border-white/5">
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-10 h-10 rounded-lg bg-orange-500/20 flex items-center justify-center">
                    <Radio className="w-5 h-5 text-orange-400" />
                  </div>
                  <div>
                    <p className="font-medium">ANP</p>
                    <p className="text-xs text-muted-foreground">Network Protocol</p>
                  </div>
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Network-Ready</span>
                    <span className="font-mono">{protocolStats?.protocols?.anp?.enabled_services || 0}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Discoveries</span>
                    <span className="font-mono">{protocolStats?.protocols?.anp?.total_discoveries || 0}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Broadcasts</span>
                    <span className="font-mono text-orange-400">{protocolStats?.protocols?.anp?.broadcasts || 0}</span>
                  </div>
                </div>
              </div>

              {/* AG-UI Stats */}
              <div className="p-4 rounded-lg bg-black/30 border border-white/5">
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-10 h-10 rounded-lg bg-green-500/20 flex items-center justify-center">
                    <UserCheck className="w-5 h-5 text-green-400" />
                  </div>
                  <div>
                    <p className="font-medium">AG-UI</p>
                    <p className="text-xs text-muted-foreground">Human Oversight</p>
                  </div>
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Enabled Services</span>
                    <span className="font-mono">{protocolStats?.protocols?.agui?.enabled_services || 0}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Interactions</span>
                    <span className="font-mono text-green-400">{protocolStats?.protocols?.agui?.interactions || 0}</span>
                  </div>
                </div>
              </div>

              {/* Sandbox Stats */}
              <div className="p-4 rounded-lg bg-black/30 border border-white/5">
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-10 h-10 rounded-lg bg-emerald-500/20 flex items-center justify-center">
                    <FlaskConical className="w-5 h-5 text-emerald-400" />
                  </div>
                  <div>
                    <p className="font-medium">Sandbox</p>
                    <p className="text-xs text-muted-foreground">Try Before You Buy</p>
                  </div>
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Enabled Services</span>
                    <span className="font-mono">{protocolStats?.sandbox?.enabled_services || 0}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Total Uses</span>
                    <span className="font-mono">{protocolStats?.sandbox?.total_uses || 0}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-muted-foreground">Conversion Potential</span>
                    <span className="font-mono text-yellow-400">{protocolStats?.sandbox?.conversion_potential || 0}</span>
                  </div>
                </div>
              </div>

              {/* Protocol Summary */}
              <div className="p-4 rounded-lg bg-black/30 border border-white/5">
                <div className="flex items-center gap-3 mb-3">
                  <div className="w-10 h-10 rounded-lg bg-primary/20 flex items-center justify-center">
                    <Zap className="w-5 h-5 text-primary" />
                  </div>
                  <div>
                    <p className="font-medium">Protocol Summary</p>
                    <p className="text-xs text-muted-foreground">Active Integrations</p>
                  </div>
                </div>
                <div className="flex flex-wrap gap-1.5 mt-2">
                  {protocolStats?.protocols?.acp?.enabled_services > 0 && (
                    <Badge className="bg-blue-500/20 text-blue-400 border-blue-500/30 text-xs">ACP</Badge>
                  )}
                  {protocolStats?.protocols?.a2a?.enabled_services > 0 && (
                    <Badge className="bg-purple-500/20 text-purple-400 border-purple-500/30 text-xs">A2A</Badge>
                  )}
                  {protocolStats?.protocols?.anp?.enabled_services > 0 && (
                    <Badge className="bg-orange-500/20 text-orange-400 border-orange-500/30 text-xs">ANP</Badge>
                  )}
                  {protocolStats?.protocols?.agui?.enabled_services > 0 && (
                    <Badge className="bg-green-500/20 text-green-400 border-green-500/30 text-xs">AG-UI</Badge>
                  )}
                  {protocolStats?.sandbox?.enabled_services > 0 && (
                    <Badge className="bg-emerald-500/20 text-emerald-400 border-emerald-500/30 text-xs">Sandbox</Badge>
                  )}
                  {!protocolStats?.protocols?.acp?.enabled_services && 
                   !protocolStats?.protocols?.a2a?.enabled_services && 
                   !protocolStats?.protocols?.anp?.enabled_services && 
                   !protocolStats?.protocols?.agui?.enabled_services &&
                   !protocolStats?.sandbox?.enabled_services && (
                    <span className="text-xs text-muted-foreground">No protocols enabled</span>
                  )}
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
