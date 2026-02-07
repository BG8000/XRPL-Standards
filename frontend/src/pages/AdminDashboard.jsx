import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { 
  Layers, 
  LayoutDashboard,
  Box,
  Settings,
  LogOut,
  Activity,
  DollarSign,
  Users,
  Cpu,
  TrendingUp,
  RefreshCw,
  Webhook,
  Key,
  BarChart3
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function AdminDashboard() {
  const navigate = useNavigate();
  const [stats, setStats] = useState(null);
  const [transactions, setTransactions] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [statsRes, txnRes] = await Promise.all([
        fetch(`${API}/admin/stats`, { credentials: "include" }),
        fetch(`${API}/admin/transactions?limit=20`, { credentials: "include" })
      ]);

      if (statsRes.ok) {
        setStats(await statsRes.json());
      }
      if (txnRes.ok) {
        const data = await txnRes.json();
        setTransactions(data.transactions || []);
      }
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
    { icon: LayoutDashboard, label: "Dashboard", path: "/dashboard" },
    { icon: Box, label: "My Services", path: "/services" },
    { icon: BarChart3, label: "Analytics", path: "/analytics" },
    { icon: Webhook, label: "Webhooks", path: "/webhooks" },
    { icon: Key, label: "API Keys", path: "/api-keys" },
    { icon: Settings, label: "Admin", path: "/admin", active: true },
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
      <aside className="sidebar" data-testid="admin-sidebar">
        <div className="p-6 border-b border-white/5">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-primary flex items-center justify-center">
              <Layers className="w-6 h-6 text-white" />
            </div>
            <div>
              <div className="font-chivo font-bold text-sm">NEXUS</div>
              <div className="text-xs text-muted-foreground">Admin Panel</div>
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
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="ml-64 p-8">
        {/* Header */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="font-chivo text-2xl font-bold tracking-tight uppercase">
              Platform Admin
            </h1>
            <p className="text-muted-foreground text-sm">
              Monitor marketplace activity
            </p>
          </div>
          <Button 
            variant="outline"
            onClick={fetchData}
            className="rounded-full"
            data-testid="refresh-btn"
          >
            <RefreshCw className="w-4 h-4 mr-2" />
            Refresh
          </Button>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
          <Card className="glass border-white/5 card-hover" data-testid="stat-total-services">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                Total Services
              </CardTitle>
              <Box className="w-4 h-4 text-primary" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold">
                {stats?.services?.total || 0}
              </div>
              <p className="text-xs text-muted-foreground mt-1">
                {stats?.services?.active || 0} active
              </p>
            </CardContent>
          </Card>

          <Card className="glass border-white/5 card-hover" data-testid="stat-total-txns">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                Transactions
              </CardTitle>
              <Activity className="w-4 h-4 text-secondary" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold">
                {stats?.transactions?.count || 0}
              </div>
              <p className="text-xs text-muted-foreground mt-1">
                Total API calls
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
              <div className="font-chivo text-3xl font-bold">
                {(stats?.transactions?.volume || 0).toFixed(2)}
              </div>
              <p className="text-xs text-muted-foreground mt-1">
                Total credits processed
              </p>
            </CardContent>
          </Card>

          <Card className="glass border-white/5 card-hover" data-testid="stat-fees">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                Platform Fees
              </CardTitle>
              <DollarSign className="w-4 h-4 text-yellow-500" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold">
                {(stats?.transactions?.marketplace_fees || 0).toFixed(2)}
              </div>
              <p className="text-xs text-muted-foreground mt-1">
                {stats?.fee_percent || 10}% of volume
              </p>
            </CardContent>
          </Card>
        </div>

        {/* Users Stats */}
        <div className="grid md:grid-cols-2 gap-6 mb-8">
          <Card className="glass border-white/5" data-testid="users-card">
            <CardHeader>
              <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                <Users className="w-5 h-5 text-primary" />
                Users
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 gap-4">
                <div className="p-4 rounded-lg bg-white/5">
                  <div className="text-2xl font-chivo font-bold">{stats?.users?.providers || 0}</div>
                  <div className="text-xs text-muted-foreground">Service Providers</div>
                </div>
                <div className="p-4 rounded-lg bg-white/5">
                  <div className="text-2xl font-chivo font-bold text-secondary">{stats?.users?.agents || 0}</div>
                  <div className="text-xs text-muted-foreground">Registered Agents</div>
                </div>
              </div>
            </CardContent>
          </Card>

          <Card className="glass border-white/5" data-testid="payouts-card">
            <CardHeader>
              <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                <DollarSign className="w-5 h-5 text-green-500" />
                Payouts
              </CardTitle>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 gap-4">
                <div className="p-4 rounded-lg bg-white/5">
                  <div className="text-2xl font-chivo font-bold text-green-400">
                    {(stats?.transactions?.provider_payouts || 0).toFixed(2)}
                  </div>
                  <div className="text-xs text-muted-foreground">Provider Earnings</div>
                </div>
                <div className="p-4 rounded-lg bg-white/5">
                  <div className="text-2xl font-chivo font-bold text-yellow-400">
                    {(stats?.transactions?.marketplace_fees || 0).toFixed(2)}
                  </div>
                  <div className="text-xs text-muted-foreground">Platform Revenue</div>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Recent Transactions */}
        <Card className="glass border-white/5" data-testid="transactions-table">
          <CardHeader>
            <CardTitle className="font-chivo text-lg uppercase tracking-tight">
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
                        <td className="font-medium">{txn.service_name}</td>
                        <td className="font-mono text-xs text-muted-foreground">
                          {txn.agent_id.slice(0, 12)}...
                        </td>
                        <td className="font-mono">{txn.amount.toFixed(2)}</td>
                        <td className="font-mono text-yellow-400">{txn.marketplace_fee.toFixed(2)}</td>
                        <td className="font-mono text-green-400">{txn.provider_amount.toFixed(2)}</td>
                        <td>
                          <span className={`badge-tech ${
                            txn.status === 'completed' ? 'text-green-400' : 'text-yellow-400'
                          }`}>
                            {txn.status}
                          </span>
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
