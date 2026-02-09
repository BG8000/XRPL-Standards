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
  Activity,
  DollarSign,
  Users,
  TrendingUp,
  RefreshCw,
  Webhook,
  Key,
  BarChart3,
  CheckCircle,
  XCircle,
  Zap,
  Clock,
  Server,
  Shield,
  AlertTriangle,
  Globe,
  Bell,
  Database
} from "lucide-react";
import {
  AreaChart,
  Area,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { format, parseISO } from "date-fns";
import { LanguageSwitcher } from "../components/LanguageSwitcher";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const CHART_COLORS = {
  primary: "#7C3AED",
  secondary: "#06B6D4",
  green: "#10B981",
  yellow: "#F59E0B",
  red: "#EF4444"
};

export default function AdminDashboard() {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [stats, setStats] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [activityData, setActivityData] = useState([]);
  const [topServices, setTopServices] = useState([]);
  const [topAgents, setTopAgents] = useState([]);
  const [systemHealth, setSystemHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [period, setPeriod] = useState("30");

  useEffect(() => {
    fetchAllData();
  }, [period]);

  const fetchAllData = async () => {
    setLoading(true);
    try {
      const [statsRes, txnRes, activityRes, servicesRes, agentsRes, healthRes] = await Promise.all([
        fetch(`${API}/admin/stats`, { credentials: "include" }),
        fetch(`${API}/admin/transactions?limit=10`, { credentials: "include" }),
        fetch(`${API}/admin/activity-timeline?days=${period}`, { credentials: "include" }),
        fetch(`${API}/admin/top-services?limit=5`, { credentials: "include" }),
        fetch(`${API}/admin/top-agents?limit=5`, { credentials: "include" }),
        fetch(`${API}/admin/system-health`, { credentials: "include" })
      ]);

      if (statsRes.ok) setStats(await statsRes.json());
      if (txnRes.ok) {
        const data = await txnRes.json();
        setTransactions(data.transactions || []);
      }
      if (activityRes.ok) {
        const data = await activityRes.json();
        setActivityData(data.data || []);
      }
      if (servicesRes.ok) {
        const data = await servicesRes.json();
        setTopServices(data.by_volume || []);
      }
      if (agentsRes.ok) {
        const data = await agentsRes.json();
        setTopAgents(data.top_agents || []);
      }
      if (healthRes.ok) setSystemHealth(await healthRes.json());
    } catch (error) {
      console.error("Error fetching data:", error);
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
    { icon: Globe, label: t("nav.x402Ecosystem"), path: "/x402" },
    { icon: Database, label: t("nav.mcpRegistry"), path: "/mcp-registry" },
    { icon: Bell, label: t("nav.alertSettings"), path: "/alerts" },
    { icon: Settings, label: t("nav.admin"), path: "/admin", active: true },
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
              {entry.name}: {typeof entry.value === 'number' ? entry.value.toLocaleString() : entry.value}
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
      <aside className="sidebar" data-testid="admin-sidebar">
        <div className="p-6 border-b border-white/5">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-primary flex items-center justify-center">
              <Layers className="w-6 h-6 text-white" />
            </div>
            <div>
              <div className="font-chivo font-bold text-sm">NEXUS</div>
              <div className="text-xs text-muted-foreground">{t("admin.title")}</div>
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
            <h1 className="font-chivo text-2xl font-bold tracking-tight uppercase">
              {t("admin.title")}
            </h1>
            <p className="text-muted-foreground text-sm">
              {t("admin.subtitle")}
            </p>
          </div>
          <div className="flex items-center gap-4">
            <LanguageSwitcher />
            <Select value={period} onValueChange={setPeriod}>
              <SelectTrigger className="w-40 bg-black/30 border-white/10" data-testid="period-select">
                <SelectValue />
              </SelectTrigger>
              <SelectContent className="glass border-white/10">
                <SelectItem value="7">{t("analytics.last7Days")}</SelectItem>
                <SelectItem value="14">{t("analytics.last14Days")}</SelectItem>
                <SelectItem value="30">{t("analytics.last30Days")}</SelectItem>
                <SelectItem value="90">{t("analytics.last90Days")}</SelectItem>
              </SelectContent>
            </Select>
            <Button 
              variant="outline"
              onClick={fetchAllData}
              className="rounded-full"
              data-testid="refresh-btn"
            >
              <RefreshCw className="w-4 h-4 mr-2" />
              {t("common.refresh")}
            </Button>
          </div>
        </div>

        {/* System Health Banner */}
        {systemHealth && (
          <div className="mb-8 p-4 rounded-xl glass border border-white/5 flex items-center justify-between" data-testid="health-banner">
            <div className="flex items-center gap-4">
              <div className={`w-12 h-12 rounded-full flex items-center justify-center ${
                systemHealth.status === 'healthy' ? 'bg-green-500/20' : 'bg-red-500/20'
              }`}>
                {systemHealth.status === 'healthy' ? (
                  <CheckCircle className="w-6 h-6 text-green-400" />
                ) : (
                  <XCircle className="w-6 h-6 text-red-400" />
                )}
              </div>
              <div>
                <div className="font-chivo font-bold uppercase text-sm">
                  {t("admin.systemStatus")}: {systemHealth.status === 'healthy' ? t("admin.healthy") : t("admin.unhealthy")}
                </div>
                <div className="text-xs text-muted-foreground">
                  {systemHealth.services?.health_percent}% {t("admin.servicesActive")} · {systemHealth.uptime} {t("admin.uptime")}
                </div>
              </div>
            </div>
            <div className="flex items-center gap-6 text-sm">
              <div className="text-center">
                <div className="font-bold text-lg">{systemHealth.last_24h?.transactions || 0}</div>
                <div className="text-xs text-muted-foreground">{t("admin.txns24h")}</div>
              </div>
              <div className="text-center">
                <div className="font-bold text-lg text-green-400">{systemHealth.last_24h?.webhooks_delivered || 0}</div>
                <div className="text-xs text-muted-foreground">{t("admin.webhooksDelivered")}</div>
              </div>
              <div className="text-center">
                <div className="font-bold text-lg text-red-400">{systemHealth.last_24h?.webhooks_failed || 0}</div>
                <div className="text-xs text-muted-foreground">{t("admin.webhooksFailed")}</div>
              </div>
            </div>
          </div>
        )}

        {/* Stats Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <Card className="glass border-white/5 card-hover" data-testid="stat-total-services">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {t("admin.totalServices")}
              </CardTitle>
              <Box className="w-4 h-4 text-primary" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold">
                {stats?.services?.total || 0}
              </div>
              <p className="text-xs text-muted-foreground mt-1">
                <span className="text-green-400">{stats?.services?.active || 0}</span> {t("common.active").toLowerCase()}
              </p>
            </CardContent>
          </Card>

          <Card className="glass border-white/5 card-hover" data-testid="stat-total-txns">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {t("admin.totalTransactions")}
              </CardTitle>
              <Activity className="w-4 h-4 text-secondary" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold">
                {(stats?.transactions?.count || 0).toLocaleString()}
              </div>
              <p className="text-xs text-muted-foreground mt-1">
                API calls processed
              </p>
            </CardContent>
          </Card>

          <Card className="glass border-white/5 card-hover" data-testid="stat-volume">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                Transaction Volume
              </CardTitle>
              <TrendingUp className="w-4 h-4 text-green-500" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold text-green-400">
                {(stats?.transactions?.volume || 0).toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}
              </div>
              <p className="text-xs text-muted-foreground mt-1">
                Total credits processed
              </p>
            </CardContent>
          </Card>

          <Card className="glass border-white/5 card-hover" data-testid="stat-fees">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                Platform Revenue
              </CardTitle>
              <DollarSign className="w-4 h-4 text-yellow-500" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold text-yellow-400">
                {(stats?.transactions?.marketplace_fees || 0).toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}
              </div>
              <p className="text-xs text-muted-foreground mt-1">
                {stats?.fee_percent || 10}% of volume
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Charts Row */}
        <div className="grid lg:grid-cols-2 gap-6 mb-8">
          {/* Transaction Volume Chart */}
          <Card className="glass border-white/5" data-testid="chart-volume">
            <CardHeader>
              <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                <TrendingUp className="w-5 h-5 text-green-500" />
                Transaction Volume
              </CardTitle>
              <CardDescription>Daily credits processed</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-64">
                {activityData.length > 0 ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={activityData}>
                      <defs>
                        <linearGradient id="volumeGradient" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor={CHART_COLORS.green} stopOpacity={0.3}/>
                          <stop offset="95%" stopColor={CHART_COLORS.green} stopOpacity={0}/>
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                      <XAxis dataKey="date" tickFormatter={formatDate} tick={{ fill: '#666', fontSize: 11 }} axisLine={false} />
                      <YAxis tick={{ fill: '#666', fontSize: 11 }} axisLine={false} />
                      <Tooltip content={<CustomTooltip />} />
                      <Area type="monotone" dataKey="volume" name="Volume" stroke={CHART_COLORS.green} fill="url(#volumeGradient)" strokeWidth={2} />
                    </AreaChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="h-full flex items-center justify-center text-muted-foreground">No data available</div>
                )}
              </div>
            </CardContent>
          </Card>

          {/* Platform Fees Chart */}
          <Card className="glass border-white/5" data-testid="chart-fees">
            <CardHeader>
              <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                <DollarSign className="w-5 h-5 text-yellow-500" />
                Platform Revenue
              </CardTitle>
              <CardDescription>Daily platform fees earned</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-64">
                {activityData.length > 0 ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={activityData}>
                      <defs>
                        <linearGradient id="feesGradient" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor={CHART_COLORS.yellow} stopOpacity={0.3}/>
                          <stop offset="95%" stopColor={CHART_COLORS.yellow} stopOpacity={0}/>
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                      <XAxis dataKey="date" tickFormatter={formatDate} tick={{ fill: '#666', fontSize: 11 }} axisLine={false} />
                      <YAxis tick={{ fill: '#666', fontSize: 11 }} axisLine={false} />
                      <Tooltip content={<CustomTooltip />} />
                      <Area type="monotone" dataKey="fees" name="Fees" stroke={CHART_COLORS.yellow} fill="url(#feesGradient)" strokeWidth={2} />
                    </AreaChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="h-full flex items-center justify-center text-muted-foreground">No data available</div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Users & Top Services Row */}
        <div className="grid lg:grid-cols-2 gap-6 mb-8">
          {/* Users Stats */}
          <Card className="glass border-white/5" data-testid="users-card">
            <CardHeader>
              <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                <Users className="w-5 h-5 text-primary" />
                Platform Users
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 gap-4 mb-6">
                <div className="p-4 rounded-lg bg-white/5">
                  <div className="text-3xl font-chivo font-bold">{stats?.users?.providers || 0}</div>
                  <div className="text-xs text-muted-foreground">Service Providers</div>
                </div>
                <div className="p-4 rounded-lg bg-white/5">
                  <div className="text-3xl font-chivo font-bold text-secondary">{stats?.users?.agents || 0}</div>
                  <div className="text-xs text-muted-foreground">Registered Agents</div>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div className="p-4 rounded-lg bg-green-500/10 border border-green-500/20">
                  <div className="text-2xl font-chivo font-bold text-green-400">
                    {(stats?.transactions?.provider_payouts || 0).toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}
                  </div>
                  <div className="text-xs text-muted-foreground">Provider Earnings</div>
                </div>
                <div className="p-4 rounded-lg bg-yellow-500/10 border border-yellow-500/20">
                  <div className="text-2xl font-chivo font-bold text-yellow-400">
                    {(stats?.transactions?.marketplace_fees || 0).toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}
                  </div>
                  <div className="text-xs text-muted-foreground">Platform Revenue</div>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Top Services */}
          <Card className="glass border-white/5" data-testid="top-services-card">
            <CardHeader>
              <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                <Zap className="w-5 h-5 text-primary" />
                Top Services by Volume
              </CardTitle>
            </CardHeader>
            <CardContent>
              {topServices.length > 0 ? (
                <div className="space-y-3">
                  {topServices.map((service, idx) => (
                    <div key={service.service_id} className="flex items-center justify-between p-3 rounded-lg bg-white/5">
                      <div className="flex items-center gap-3">
                        <span className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold ${
                          idx === 0 ? 'bg-yellow-500/20 text-yellow-400' :
                          idx === 1 ? 'bg-gray-400/20 text-gray-400' :
                          idx === 2 ? 'bg-orange-500/20 text-orange-400' :
                          'bg-white/5 text-muted-foreground'
                        }`}>
                          {idx + 1}
                        </span>
                        <div>
                          <div className="font-medium text-sm">{service.name}</div>
                          <div className="text-xs text-muted-foreground">{service.calls} calls</div>
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="font-mono text-sm text-green-400">{service.volume.toLocaleString()}</div>
                        <div className="text-xs text-muted-foreground">credits</div>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-8 text-muted-foreground">
                  <Box className="w-12 h-12 mx-auto mb-3 opacity-30" />
                  <p>No services yet</p>
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Top Agents Row */}
        <div className="grid lg:grid-cols-2 gap-6 mb-8">
          {/* Top Agents */}
          <Card className="glass border-white/5" data-testid="top-agents-card">
            <CardHeader>
              <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                <Server className="w-5 h-5 text-secondary" />
                Top Agents by Spending
              </CardTitle>
            </CardHeader>
            <CardContent>
              {topAgents.length > 0 ? (
                <div className="space-y-3">
                  {topAgents.map((agent, idx) => (
                    <div key={agent.agent_id} className="flex items-center justify-between p-3 rounded-lg bg-white/5">
                      <div className="flex items-center gap-3">
                        <span className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold ${
                          idx === 0 ? 'bg-yellow-500/20 text-yellow-400' :
                          idx === 1 ? 'bg-gray-400/20 text-gray-400' :
                          idx === 2 ? 'bg-orange-500/20 text-orange-400' :
                          'bg-white/5 text-muted-foreground'
                        }`}>
                          {idx + 1}
                        </span>
                        <div>
                          <div className="font-mono text-xs">{agent.agent_id.slice(0, 16)}...</div>
                          <div className="text-xs text-muted-foreground">{agent.total_calls} calls · {agent.services_count} services</div>
                        </div>
                      </div>
                      <div className="text-right flex items-center gap-2">
                        <Badge variant="outline" className={`text-xs ${
                          agent.tier === 'pro' ? 'border-yellow-500/50 text-yellow-400' :
                          agent.tier === 'standard' ? 'border-primary/50 text-primary' :
                          'border-white/20'
                        }`}>
                          {agent.tier}
                        </Badge>
                        <div>
                          <div className="font-mono text-sm text-green-400">{agent.total_spent.toLocaleString()}</div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              ) : (
                <div className="text-center py-8 text-muted-foreground">
                  <Server className="w-12 h-12 mx-auto mb-3 opacity-30" />
                  <p>No agents yet</p>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Transaction Activity */}
          <Card className="glass border-white/5" data-testid="chart-transactions">
            <CardHeader>
              <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                <Activity className="w-5 h-5 text-secondary" />
                Daily Transactions
              </CardTitle>
              <CardDescription>API calls per day</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-48">
                {activityData.length > 0 ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={activityData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
                      <XAxis dataKey="date" tickFormatter={formatDate} tick={{ fill: '#666', fontSize: 11 }} axisLine={false} />
                      <YAxis tick={{ fill: '#666', fontSize: 11 }} axisLine={false} />
                      <Tooltip content={<CustomTooltip />} />
                      <Bar dataKey="transactions" name="Transactions" fill={CHART_COLORS.primary} radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="h-full flex items-center justify-center text-muted-foreground">No data available</div>
                )}
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Recent Transactions */}
        <Card className="glass border-white/5" data-testid="transactions-table">
          <CardHeader>
            <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
              <Clock className="w-5 h-5 text-muted-foreground" />
              Recent Transactions
            </CardTitle>
          </CardHeader>
          <CardContent>
            {transactions.length === 0 ? (
              <div className="text-center py-12">
                <Activity className="w-12 h-12 text-muted-foreground/30 mx-auto mb-3" />
                <p className="text-muted-foreground">No transactions yet</p>
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="data-table">
                  <thead>
                    <tr>
                      <th>Transaction ID</th>
                      <th>Service</th>
                      <th>Agent</th>
                      <th>Amount</th>
                      <th>Fee</th>
                      <th>Provider</th>
                      <th>Status</th>
                      <th>Time</th>
                    </tr>
                  </thead>
                  <tbody>
                    {transactions.map((txn) => (
                      <tr key={txn.transaction_id}>
                        <td className="font-mono text-xs text-muted-foreground">
                          {txn.transaction_id.slice(0, 12)}...
                        </td>
                        <td className="font-medium">{txn.service_name || 'Unknown'}</td>
                        <td className="font-mono text-xs text-muted-foreground">
                          {txn.agent_id.slice(0, 12)}...
                        </td>
                        <td className="font-mono">{txn.amount?.toFixed(2) || '0.00'}</td>
                        <td className="font-mono text-yellow-400">{txn.marketplace_fee?.toFixed(2) || '0.00'}</td>
                        <td className="font-mono text-green-400">{txn.provider_amount?.toFixed(2) || '0.00'}</td>
                        <td>
                          <Badge variant="outline" className={`${
                            txn.status === 'completed' ? 'border-green-500/50 text-green-400' : 'border-yellow-500/50 text-yellow-400'
                          }`}>
                            {txn.status}
                          </Badge>
                        </td>
                        <td className="text-muted-foreground text-sm">
                          {new Date(txn.created_at).toLocaleString()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
