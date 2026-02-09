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
  Database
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

  useEffect(() => {
    fetchAllAnalytics();
  }, [period]);

  const fetchAllAnalytics = async () => {
    setLoading(true);
    try {
      const [overviewRes, requestsRes, topRes, agentsRes] = await Promise.all([
        fetch(`${API}/analytics/provider/overview`, { credentials: "include" }),
        fetch(`${API}/analytics/provider/requests-over-time?days=${period}`, { credentials: "include" }),
        fetch(`${API}/analytics/provider/top-services?limit=5`, { credentials: "include" }),
        fetch(`${API}/analytics/provider/agents?limit=5`, { credentials: "include" })
      ]);

      if (overviewRes.ok) setOverview(await overviewRes.json());
      if (requestsRes.ok) {
        const data = await requestsRes.json();
        setRequestsData(data.data || []);
      }
      if (topRes.ok) setTopServices(await topRes.json());
      if (agentsRes.ok) setAgentStats(await agentsRes.json());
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
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="ml-64 p-8">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="font-chivo text-2xl font-bold tracking-tight uppercase">Analytics</h1>
            <p className="text-muted-foreground text-sm">Track your service performance and revenue</p>
          </div>
          <div className="flex items-center gap-4">
            <Select value={period} onValueChange={setPeriod}>
              <SelectTrigger className="w-40 bg-black/30 border-white/10">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="glass border-white/10">
                <SelectItem value="7">Last 7 days</SelectItem>
                <SelectItem value="14">Last 14 days</SelectItem>
                <SelectItem value="30">Last 30 days</SelectItem>
                <SelectItem value="90">Last 90 days</SelectItem>
              </SelectContent>
            </Select>
            <Button variant="outline" onClick={fetchAllAnalytics} className="rounded-full" data-testid="refresh-analytics">
              <RefreshCw className="w-4 h-4 mr-2" />
              Refresh
            </Button>
          </div>
        </div>

        {/* Overview Stats */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <Card className="glass border-white/5 card-hover" data-testid="stat-services">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">Total Services</CardTitle>
              <Box className="w-4 h-4 text-primary" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold">{overview?.total_services || 0}</div>
              <p className="text-xs text-muted-foreground mt-1">{overview?.active_services || 0} active</p>
            </CardContent>
          </Card>

          <Card className="glass border-white/5 card-hover" data-testid="stat-requests">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">Total Requests</CardTitle>
              <Activity className="w-4 h-4 text-secondary" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold">{overview?.total_requests?.toLocaleString() || 0}</div>
              <p className="text-xs text-muted-foreground mt-1">All time</p>
            </CardContent>
          </Card>

          <Card className="glass border-white/5 card-hover" data-testid="stat-revenue">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">Total Revenue</CardTitle>
              <DollarSign className="w-4 h-4 text-green-500" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold text-green-400">{overview?.total_revenue?.toLocaleString() || 0}</div>
              <p className="text-xs text-muted-foreground mt-1">credits earned</p>
            </CardContent>
          </Card>

          <Card className="glass border-white/5 card-hover" data-testid="stat-agents">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">Unique Agents</CardTitle>
              <Users className="w-4 h-4 text-yellow-500" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold">{agentStats?.total_unique_agents || 0}</div>
              <p className="text-xs text-muted-foreground mt-1">using your services</p>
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
                Requests Over Time
              </CardTitle>
              <CardDescription>Daily API calls to your services</CardDescription>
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
                  <div className="h-full flex items-center justify-center text-muted-foreground">No data available</div>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Revenue Over Time */}
          <Card className="glass border-white/5" data-testid="chart-revenue">
            <CardHeader>
              <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                <DollarSign className="w-5 h-5 text-green-500" />
                Revenue Over Time
              </CardTitle>
              <CardDescription>Daily earnings from your services</CardDescription>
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
                  <div className="h-full flex items-center justify-center text-muted-foreground">No data available</div>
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
              <CardTitle className="font-chivo text-lg uppercase tracking-tight">Top Services by Requests</CardTitle>
              <CardDescription>Most called services</CardDescription>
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
                  <div className="h-full flex items-center justify-center text-muted-foreground">No services yet</div>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Top Services by Revenue */}
          <Card className="glass border-white/5" data-testid="chart-top-revenue">
            <CardHeader>
              <CardTitle className="font-chivo text-lg uppercase tracking-tight">Top Services by Revenue</CardTitle>
              <CardDescription>Highest earning services</CardDescription>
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
                  <div className="h-full flex items-center justify-center text-muted-foreground">No revenue data yet</div>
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
              Top Agents
            </CardTitle>
            <CardDescription>Agents with most activity on your services</CardDescription>
          </CardHeader>
          <CardContent>
            {agentStats.top_agents?.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Agent ID</th>
                      <th>Total Requests</th>
                      <th>Total Spent</th>
                      <th>Services Used</th>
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
                <p>No agent activity yet</p>
              </div>
            )}
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
