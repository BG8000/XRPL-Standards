import { useState, useEffect } from "react";
import { useNavigate, useLocation } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { ActivityFeed } from "../components/ActivityFeed";
import { 
  Layers, 
  Plus, 
  TrendingUp, 
  DollarSign, 
  Activity,
  ArrowUpRight,
  LayoutDashboard,
  Box,
  Settings,
  LogOut,
  ChevronRight,
  Webhook,
  Key,
  BarChart3,
  Globe,
  Bell,
  Database,
  Network
} from "lucide-react";
import { LanguageSwitcher } from "../components/LanguageSwitcher";
import { NotificationCenter } from "../components/NotificationCenter";
import { useWebSocket } from "../hooks/useWebSocket";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function Dashboard() {
  const navigate = useNavigate();
  const location = useLocation();
  const { t } = useTranslation();
  const [user, setUser] = useState(location.state?.user || null);
  const [stats, setStats] = useState(null);
  const [recentServices, setRecentServices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [sessionToken, setSessionToken] = useState(null);
  
  // WebSocket for real-time notifications
  const { isConnected, events, clearEvents } = useWebSocket(sessionToken, false);

  useEffect(() => {
    const fetchData = async () => {
      try {
        // Fetch user if not in state
        if (!user) {
          const userRes = await fetch(`${API}/auth/me`, { credentials: "include" });
          if (userRes.ok) {
            const userData = await userRes.json();
            setUser(userData);
          }
        }
        
        // Get session token from cookie for WebSocket
        const cookies = document.cookie.split(';');
        const sessionCookie = cookies.find(c => c.trim().startsWith('session_token='));
        if (sessionCookie) {
          setSessionToken(sessionCookie.split('=')[1]);
        }

        // Fetch provider stats
        const statsRes = await fetch(`${API}/admin/provider-stats`, { credentials: "include" });
        if (statsRes.ok) {
          const statsData = await statsRes.json();
          setStats(statsData);
        }

        // Fetch user's services
        const servicesRes = await fetch(`${API}/services/my`, { credentials: "include" });
        if (servicesRes.ok) {
          const servicesData = await servicesRes.json();
          setRecentServices(servicesData.slice(0, 5));
        }
      } catch (error) {
        console.error("Error fetching data:", error);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [user]);

  const handleLogout = async () => {
    try {
      await fetch(`${API}/auth/logout`, { 
        method: "POST", 
        credentials: "include" 
      });
      navigate("/", { replace: true });
    } catch (error) {
      console.error("Logout error:", error);
    }
  };

  const navItems = [
    { icon: LayoutDashboard, label: t("nav.dashboard"), path: "/dashboard", active: true },
    { icon: Box, label: t("nav.myServices"), path: "/services" },
    { icon: BarChart3, label: t("nav.analytics"), path: "/analytics" },
    { icon: Webhook, label: t("nav.webhooks"), path: "/webhooks" },
    { icon: Key, label: t("nav.apiKeys"), path: "/api-keys" },
    { icon: Globe, label: t("nav.x402Ecosystem"), path: "/x402" },
    { icon: Database, label: t("nav.mcpRegistry"), path: "/mcp-registry" },
    { icon: Bell, label: t("nav.alertSettings"), path: "/alerts" },
    { icon: Network, label: t("anpReadiness.title") || "ANP Readiness", path: "/anp-readiness" },
    { icon: Settings, label: t("nav.admin"), path: "/admin" },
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
      <aside className="sidebar" data-testid="dashboard-sidebar">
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
              data-testid={`nav-${item.label.toLowerCase().replace(' ', '-')}`}
            >
              <item.icon className="w-5 h-5" />
              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="absolute bottom-0 left-0 right-0 p-4 border-t border-white/5">
          {user && (
            <div className="flex items-center gap-3 mb-4 px-2">
              <img 
                src={user.picture || `https://ui-avatars.com/api/?name=${user.name}&background=7C3AED&color=fff`}
                alt={user.name}
                className="w-8 h-8 rounded-full"
              />
              <div className="flex-1 min-w-0">
                <div className="text-sm font-medium truncate">{user.name}</div>
                <div className="text-xs text-muted-foreground truncate">{user.email}</div>
              </div>
            </div>
          )}
          <button
            onClick={handleLogout}
            className="sidebar-link w-full text-destructive hover:text-destructive"
            data-testid="logout-btn"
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
              {t("dashboard.title")}
            </h1>
            <p className="text-muted-foreground text-sm">
              {t("dashboard.welcomeBack")}, {user?.name?.split(' ')[0] || 'Provider'}
            </p>
          </div>
          <div className="flex items-center gap-4">
            <LanguageSwitcher />
            <NotificationCenter 
              isConnected={isConnected} 
              events={events} 
              onClear={clearEvents} 
            />
            <Button 
              onClick={() => navigate('/services/new')}
              className="rounded-full font-bold tracking-wide hover:shadow-[0_0_20px_rgba(124,58,237,0.5)] hover:scale-105 active:scale-95 transition-transform"
              data-testid="new-service-btn"
            >
              <Plus className="w-4 h-4 mr-2" />
              {t("dashboard.registerService")}
            </Button>
          </div>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
          <Card className="glass border-white/5 card-hover" data-testid="stat-services">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {t("dashboard.activeServices")}
              </CardTitle>
              <Box className="w-4 h-4 text-primary" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold">
                {stats?.services_count || 0}
              </div>
              <p className="text-xs text-muted-foreground mt-1">
                {t("services.title")}
              </p>
            </CardContent>
          </Card>

          <Card className="glass border-white/5 card-hover" data-testid="stat-requests">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {t("dashboard.totalRequests")}
              </CardTitle>
              <Activity className="w-4 h-4 text-secondary" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold">
                {stats?.total_requests || 0}
              </div>
              <p className="text-xs text-muted-foreground mt-1">
                {t("common.calls")}
              </p>
            </CardContent>
          </Card>

          <Card className="glass border-white/5 card-hover" data-testid="stat-revenue">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {t("dashboard.totalRevenue")}
              </CardTitle>
              <DollarSign className="w-4 h-4 text-green-500" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold">
                {(stats?.total_revenue || 0).toFixed(2)}
              </div>
              <p className="text-xs text-muted-foreground mt-1">
                {t("common.credits")} (90%)
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Quick Actions & Recent Services */}
        <div className="grid lg:grid-cols-2 gap-6">
          {/* Quick Actions */}
          <Card className="glass border-white/5" data-testid="quick-actions">
            <CardHeader>
              <CardTitle className="font-chivo text-lg uppercase tracking-tight">
                {t("dashboard.quickActions")}
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <button 
                onClick={() => navigate('/services/new')}
                className="w-full flex items-center justify-between p-4 rounded-lg bg-white/5 hover:bg-white/10 transition-colors group"
                data-testid="action-register"
              >
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-primary/20 flex items-center justify-center">
                    <Plus className="w-5 h-5 text-primary" />
                  </div>
                  <div className="text-left">
                    <div className="font-medium">{t("dashboard.registerNewApi")}</div>
                    <div className="text-xs text-muted-foreground">{t("dashboard.addServiceToMarketplace")}</div>
                  </div>
                </div>
                <ChevronRight className="w-5 h-5 text-muted-foreground group-hover:text-primary transition-colors" />
              </button>

              <button 
                onClick={() => navigate('/services')}
                className="w-full flex items-center justify-between p-4 rounded-lg bg-white/5 hover:bg-white/10 transition-colors group"
                data-testid="action-manage"
              >
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-secondary/20 flex items-center justify-center">
                    <Settings className="w-5 h-5 text-secondary" />
                  </div>
                  <div className="text-left">
                    <div className="font-medium">{t("dashboard.manageServices")}</div>
                    <div className="text-xs text-muted-foreground">{t("dashboard.editOrDeactivate")}</div>
                  </div>
                </div>
                <ChevronRight className="w-5 h-5 text-muted-foreground group-hover:text-secondary transition-colors" />
              </button>

              <button 
                onClick={() => navigate('/registry')}
                className="w-full flex items-center justify-between p-4 rounded-lg bg-white/5 hover:bg-white/10 transition-colors group"
                data-testid="action-registry"
              >
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-green-500/20 flex items-center justify-center">
                    <TrendingUp className="w-5 h-5 text-green-500" />
                  </div>
                  <div className="text-left">
                    <div className="font-medium">{t("dashboard.viewToolRegistry")}</div>
                    <div className="text-xs text-muted-foreground">{t("dashboard.browseAllTools")}</div>
                  </div>
                </div>
                <ChevronRight className="w-5 h-5 text-muted-foreground group-hover:text-green-500 transition-colors" />
              </button>
            </CardContent>
          </Card>

          {/* Recent Services */}
          <Card className="glass border-white/5" data-testid="recent-services">
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle className="font-chivo text-lg uppercase tracking-tight">
                {t("dashboard.yourServices")}
              </CardTitle>
              <Button 
                variant="ghost" 
                size="sm"
                onClick={() => navigate('/services')}
                className="text-xs"
              >
                {t("common.viewAll")} <ArrowUpRight className="w-3 h-3 ml-1" />
              </Button>
            </CardHeader>
            <CardContent>
              {recentServices.length === 0 ? (
                <div className="text-center py-8">
                  <Box className="w-12 h-12 text-muted-foreground/30 mx-auto mb-3" />
                  <p className="text-muted-foreground text-sm">{t("dashboard.noServicesYet")}</p>
                  <Button 
                    variant="link" 
                    className="text-primary mt-2"
                    onClick={() => navigate('/services/new')}
                  >
                    {t("dashboard.registerFirstApi")}
                  </Button>
                </div>
              ) : (
                <div className="space-y-3">
                  {recentServices.map((service) => (
                    <div 
                      key={service.service_id}
                      className="flex items-center justify-between p-3 rounded-lg bg-white/5"
                    >
                      <div className="flex-1 min-w-0">
                        <div className="font-medium truncate">{service.name}</div>
                        <div className="text-xs text-muted-foreground">
                          {service.total_requests} requests · {service.price_per_request} credits
                        </div>
                      </div>
                      <span className={`badge-tech ${
                        service.status === 'active' ? 'text-green-400' : 'text-yellow-400'
                      }`}>
                        {service.status}
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Recent Transactions */}
        {stats?.recent_transactions?.length > 0 && (
          <Card className="glass border-white/5 mt-6" data-testid="recent-transactions">
            <CardHeader>
              <CardTitle className="font-chivo text-lg uppercase tracking-tight">
                {t("dashboard.recentTransactions")}
              </CardTitle>
            </CardHeader>
            <CardContent>
              <table className="data-table">
                <thead>
                  <tr>
                    <th>{t("dashboard.service")}</th>
                    <th>{t("dashboard.agent")}</th>
                    <th>{t("dashboard.amount")}</th>
                    <th>{t("dashboard.yourShare")}</th>
                    <th>{t("dashboard.time")}</th>
                  </tr>
                </thead>
                <tbody>
                  {stats.recent_transactions.slice(0, 5).map((txn) => (
                    <tr key={txn.transaction_id}>
                      <td className="font-medium">{txn.service_name}</td>
                      <td className="font-mono text-xs text-muted-foreground">
                        {txn.agent_id.slice(0, 16)}...
                      </td>
                      <td>{txn.amount.toFixed(2)}</td>
                      <td className="text-green-400">{txn.provider_amount.toFixed(2)}</td>
                      <td className="text-muted-foreground text-sm">
                        {new Date(txn.created_at).toLocaleDateString()}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        )}

        {/* Agent Activity Feed */}
        <div className="mt-6">
          <ActivityFeed limit={10} showRefresh={true} />
        </div>
      </main>
    </div>
  );
}
