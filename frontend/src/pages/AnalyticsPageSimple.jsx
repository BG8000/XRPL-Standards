import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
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
  RefreshCw
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function AnalyticsPageSimple() {
  const navigate = useNavigate();
  const [loading, setLoading] = useState(true);
  const [overview, setOverview] = useState(null);

  useEffect(() => {
    fetchAnalytics();
  }, []);

  const fetchAnalytics = async () => {
    setLoading(true);
    try {
      const response = await fetch(`${API}/analytics/provider/overview`, { credentials: "include" });
      if (response.ok) {
        const data = await response.json();
        setOverview(data);
      }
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
    { icon: LayoutDashboard, label: "Dashboard", path: "/dashboard" },
    { icon: Box, label: "My Services", path: "/services" },
    { icon: BarChart3, label: "Analytics", path: "/analytics", active: true },
    { icon: Webhook, label: "Webhooks", path: "/webhooks" },
    { icon: Key, label: "API Keys", path: "/api-keys" },
    { icon: Settings, label: "Admin", path: "/admin" },
  ];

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
              <div className="text-xs text-muted-foreground">Provider Portal</div>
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
          <Button variant="outline" onClick={fetchAnalytics} className="rounded-full" data-testid="refresh-analytics">
            <RefreshCw className="w-4 h-4 mr-2" />
            Refresh
          </Button>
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
              <div className="font-chivo text-3xl font-bold">0</div>
              <p className="text-xs text-muted-foreground mt-1">using your services</p>
            </CardContent>
          </Card>
        </div>

        {/* Placeholder for Charts */}
        <div className="grid lg:grid-cols-2 gap-6 mb-8">
          <Card className="glass border-white/5" data-testid="chart-requests">
            <CardHeader>
              <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                <TrendingUp className="w-5 h-5 text-primary" />
                Requests Over Time
              </CardTitle>
              <CardDescription>Daily API calls to your services</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-64 flex items-center justify-center text-muted-foreground">
                Charts will be loaded here
              </div>
            </CardContent>
          </Card>

          <Card className="glass border-white/5" data-testid="chart-revenue">
            <CardHeader>
              <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                <DollarSign className="w-5 h-5 text-green-500" />
                Revenue Over Time
              </CardTitle>
              <CardDescription>Daily earnings from your services</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-64 flex items-center justify-center text-muted-foreground">
                Charts will be loaded here
              </div>
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  );
}