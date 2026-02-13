import { useState, useEffect, useCallback } from "react";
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
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "../components/ui/dialog";
import { Textarea } from "../components/ui/textarea";
import { 
  Layers, 
  LayoutDashboard,
  Box,
  Settings,
  LogOut,
  RefreshCw,
  Webhook,
  Key,
  BarChart3,
  CheckCircle,
  XCircle,
  AlertTriangle,
  Globe,
  Bell,
  Database,
  Shield,
  Wallet,
  ExternalLink,
  Ban,
  CheckCircle2,
  Clock,
  Zap,
  TrendingUp,
  Copy,
  Eye
} from "lucide-react";
import { format } from "date-fns";
import { LanguageSwitcher } from "../components/LanguageSwitcher";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function X402AdminPage() {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [overview, setOverview] = useState(null);
  const [services, setServices] = useState([]);
  const [livePayments, setLivePayments] = useState([]);
  const [complianceReport, setComplianceReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState("overview");
  
  // Filters
  const [statusFilter, setStatusFilter] = useState("all");
  const [suspendedFilter, setSuspendedFilter] = useState("all");
  
  // Dialogs
  const [suspendDialog, setSuspendDialog] = useState({ open: false, service: null });
  const [reinstateDialog, setReinstateDialog] = useState({ open: false, service: null });
  const [suspendReason, setSuspendReason] = useState("");
  const [reinstateNotes, setReinstateNotes] = useState("");
  const [detailsDialog, setDetailsDialog] = useState({ open: false, service: null, payments: [] });

  const fetchOverview = useCallback(async () => {
    try {
      const res = await fetch(`${API}/admin/x402/overview`, { credentials: "include" });
      if (res.ok) setOverview(await res.json());
    } catch (error) {
      console.error("Error fetching overview:", error);
    }
  }, []);

  const fetchServices = useCallback(async () => {
    try {
      const params = new URLSearchParams();
      if (statusFilter !== "all") params.append("status", statusFilter);
      if (suspendedFilter !== "all") params.append("suspended", suspendedFilter === "suspended");
      
      const res = await fetch(`${API}/admin/x402/services?${params}`, { credentials: "include" });
      if (res.ok) {
        const data = await res.json();
        setServices(data.services || []);
      }
    } catch (error) {
      console.error("Error fetching services:", error);
    }
  }, [statusFilter, suspendedFilter]);

  const fetchLivePayments = useCallback(async () => {
    try {
      const res = await fetch(`${API}/admin/x402/verified-payments/live`, { credentials: "include" });
      if (res.ok) {
        const data = await res.json();
        setLivePayments(data.payments || []);
      }
    } catch (error) {
      console.error("Error fetching live payments:", error);
    }
  }, []);

  const fetchComplianceReport = useCallback(async () => {
    try {
      const res = await fetch(`${API}/admin/x402/compliance-report`, { credentials: "include" });
      if (res.ok) setComplianceReport(await res.json());
    } catch (error) {
      console.error("Error fetching compliance report:", error);
    }
  }, []);

  const fetchServiceDetails = async (serviceId) => {
    try {
      const res = await fetch(`${API}/admin/x402/service/${serviceId}/payments`, { credentials: "include" });
      if (res.ok) {
        const data = await res.json();
        setDetailsDialog({
          open: true,
          service: services.find(s => s.service_id === serviceId),
          payments: data.payments || []
        });
      }
    } catch (error) {
      console.error("Error fetching service details:", error);
    }
  };

  useEffect(() => {
    const loadAll = async () => {
      setLoading(true);
      await Promise.all([
        fetchOverview(),
        fetchServices(),
        fetchLivePayments(),
        fetchComplianceReport()
      ]);
      setLoading(false);
    };
    loadAll();
  }, [fetchOverview, fetchServices, fetchLivePayments, fetchComplianceReport]);

  useEffect(() => {
    fetchServices();
  }, [statusFilter, suspendedFilter, fetchServices]);

  // Auto-refresh live payments every 30 seconds
  useEffect(() => {
    const interval = setInterval(fetchLivePayments, 30000);
    return () => clearInterval(interval);
  }, [fetchLivePayments]);

  const handleSuspend = async () => {
    if (!suspendDialog.service) return;
    
    try {
      const res = await fetch(`${API}/admin/x402/service/${suspendDialog.service.service_id}/suspend`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ reason: suspendReason })
      });
      
      if (res.ok) {
        setSuspendDialog({ open: false, service: null });
        setSuspendReason("");
        fetchServices();
      }
    } catch (error) {
      console.error("Error suspending service:", error);
    }
  };

  const handleReinstate = async () => {
    if (!reinstateDialog.service) return;
    
    try {
      const res = await fetch(`${API}/admin/x402/service/${reinstateDialog.service.service_id}/reinstate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ notes: reinstateNotes })
      });
      
      if (res.ok) {
        setReinstateDialog({ open: false, service: null });
        setReinstateNotes("");
        fetchServices();
      }
    } catch (error) {
      console.error("Error reinstating service:", error);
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

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
  };

  const getComplianceColor = (status) => {
    switch (status) {
      case "compliant": return "text-green-400 bg-green-500/20 border-green-500/30";
      case "warning": return "text-yellow-400 bg-yellow-500/20 border-yellow-500/30";
      case "non_compliant": return "text-red-400 bg-red-500/20 border-red-500/30";
      default: return "text-muted-foreground bg-white/5 border-white/10";
    }
  };

  const getStatusBadge = (status) => {
    switch (status) {
      case "production_ready":
        return <Badge className="bg-green-500/20 text-green-400 border-green-500/30">Production</Badge>;
      case "sandbox_only":
        return <Badge className="bg-yellow-500/20 text-yellow-400 border-yellow-500/30">Sandbox</Badge>;
      default:
        return <Badge className="bg-gray-500/20 text-gray-400 border-gray-500/30">Not Configured</Badge>;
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
    { icon: Settings, label: t("nav.admin"), path: "/admin" },
    { icon: Shield, label: "x402 Admin", path: "/admin/x402", active: true },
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
      <aside className="sidebar" data-testid="x402-admin-sidebar">
        <div className="p-6 border-b border-white/5">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-primary flex items-center justify-center">
              <Layers className="w-6 h-6 text-white" />
            </div>
            <div>
              <div className="font-chivo font-bold text-sm">NEXUS</div>
              <div className="text-xs text-muted-foreground">x402 Admin</div>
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
              <Shield className="w-7 h-7 text-primary" />
              x402 Payment Admin
            </h1>
            <p className="text-muted-foreground text-sm">
              Manage service payment configurations and monitor transaction proofs
            </p>
          </div>
          <div className="flex items-center gap-4">
            <LanguageSwitcher />
            <Button 
              variant="outline"
              onClick={() => {
                fetchOverview();
                fetchServices();
                fetchLivePayments();
                fetchComplianceReport();
              }}
              className="rounded-full"
              data-testid="refresh-btn"
            >
              <RefreshCw className="w-4 h-4 mr-2" />
              Refresh
            </Button>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="flex gap-2 mb-6">
          {["overview", "services", "payments", "compliance"].map((tab) => (
            <Button
              key={tab}
              variant={activeTab === tab ? "default" : "ghost"}
              onClick={() => setActiveTab(tab)}
              className="capitalize"
              data-testid={`tab-${tab}`}
            >
              {tab === "overview" && <TrendingUp className="w-4 h-4 mr-2" />}
              {tab === "services" && <Box className="w-4 h-4 mr-2" />}
              {tab === "payments" && <Wallet className="w-4 h-4 mr-2" />}
              {tab === "compliance" && <Shield className="w-4 h-4 mr-2" />}
              {tab}
            </Button>
          ))}
        </div>

        {/* Overview Tab */}
        {activeTab === "overview" && overview && (
          <div className="space-y-6">
            {/* System Info Banner */}
            <div className="p-4 rounded-xl glass border border-primary/20 flex items-center justify-between" data-testid="system-banner">
              <div className="flex items-center gap-4">
                <div className="w-12 h-12 rounded-full bg-primary/20 flex items-center justify-center">
                  <Shield className="w-6 h-6 text-primary" />
                </div>
                <div>
                  <div className="font-chivo font-bold uppercase text-sm">
                    {overview.system.protocol} v{overview.system.version} — {overview.system.model}
                  </div>
                  <div className="text-xs text-muted-foreground">
                    Platform Fee: {overview.system.platform_fee_percent}% · Chains: {overview.system.supported_chains.join(", ")}
                  </div>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className="text-xs text-muted-foreground">Fee Address:</span>
                <code className="text-xs font-mono bg-black/30 px-2 py-1 rounded">
                  {overview.system.platform_fee_address?.slice(0, 10)}...
                </code>
                <Button 
                  variant="ghost" 
                  size="sm"
                  onClick={() => copyToClipboard(overview.system.platform_fee_address)}
                >
                  <Copy className="w-3 h-3" />
                </Button>
              </div>
            </div>

            {/* Stats Grid */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <Card className="glass border-white/5" data-testid="stat-total">
                <CardContent className="pt-6">
                  <div className="text-3xl font-chivo font-bold">{overview.services.total}</div>
                  <div className="text-xs text-muted-foreground">Total Services</div>
                </CardContent>
              </Card>
              <Card className="glass border-green-500/20" data-testid="stat-production">
                <CardContent className="pt-6">
                  <div className="text-3xl font-chivo font-bold text-green-400">{overview.services.production_ready}</div>
                  <div className="text-xs text-muted-foreground">Production Ready</div>
                </CardContent>
              </Card>
              <Card className="glass border-yellow-500/20" data-testid="stat-sandbox">
                <CardContent className="pt-6">
                  <div className="text-3xl font-chivo font-bold text-yellow-400">{overview.services.sandbox_only}</div>
                  <div className="text-xs text-muted-foreground">Sandbox Only</div>
                </CardContent>
              </Card>
              <Card className="glass border-red-500/20" data-testid="stat-suspended">
                <CardContent className="pt-6">
                  <div className="text-3xl font-chivo font-bold text-red-400">{overview.services.suspended}</div>
                  <div className="text-xs text-muted-foreground">Suspended</div>
                </CardContent>
              </Card>
            </div>

            {/* Payment Stats */}
            <div className="grid lg:grid-cols-2 gap-6">
              <Card className="glass border-white/5" data-testid="payment-stats">
                <CardHeader>
                  <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                    <Wallet className="w-5 h-5 text-primary" />
                    Payment Verification Stats
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-2 gap-4">
                    <div className="p-4 rounded-lg bg-white/5">
                      <div className="text-2xl font-chivo font-bold">{overview.payments.total_verified}</div>
                      <div className="text-xs text-muted-foreground">Verified Payments</div>
                    </div>
                    <div className="p-4 rounded-lg bg-white/5">
                      <div className="text-2xl font-chivo font-bold">{overview.payments.unique_services_paid}</div>
                      <div className="text-xs text-muted-foreground">Services with Payments</div>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card className="glass border-white/5" data-testid="config-stats">
                <CardHeader>
                  <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                    <Settings className="w-5 h-5 text-secondary" />
                    Configuration Status
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    <div className="flex justify-between items-center">
                      <span className="text-sm">x402 Enabled</span>
                      <span className="font-mono">{overview.services.x402_enabled} / {overview.services.total}</span>
                    </div>
                    <div className="w-full h-2 bg-white/5 rounded-full overflow-hidden">
                      <div 
                        className="h-full bg-primary rounded-full transition-all"
                        style={{ width: `${(overview.services.x402_enabled / overview.services.total) * 100}%` }}
                      />
                    </div>
                    <div className="flex justify-between items-center text-xs text-muted-foreground">
                      <span>Not Configured: {overview.services.not_configured}</span>
                      <span>{Math.round((overview.services.x402_enabled / overview.services.total) * 100)}% adoption</span>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </div>
          </div>
        )}

        {/* Services Tab */}
        {activeTab === "services" && (
          <div className="space-y-6">
            {/* Filters */}
            <div className="flex gap-4 items-center">
              <Select value={statusFilter} onValueChange={setStatusFilter}>
                <SelectTrigger className="w-48 bg-black/30 border-white/10" data-testid="status-filter">
                  <SelectValue placeholder="Filter by status" />
                </SelectTrigger>
                <SelectContent className="glass border-white/10">
                  <SelectItem value="all">All Statuses</SelectItem>
                  <SelectItem value="production_ready">Production Ready</SelectItem>
                  <SelectItem value="sandbox_only">Sandbox Only</SelectItem>
                  <SelectItem value="not_configured">Not Configured</SelectItem>
                </SelectContent>
              </Select>
              
              <Select value={suspendedFilter} onValueChange={setSuspendedFilter}>
                <SelectTrigger className="w-48 bg-black/30 border-white/10" data-testid="suspended-filter">
                  <SelectValue placeholder="Filter by suspension" />
                </SelectTrigger>
                <SelectContent className="glass border-white/10">
                  <SelectItem value="all">All Services</SelectItem>
                  <SelectItem value="active">Active Only</SelectItem>
                  <SelectItem value="suspended">Suspended Only</SelectItem>
                </SelectContent>
              </Select>
              
              <span className="text-sm text-muted-foreground ml-auto">
                {services.length} services found
              </span>
            </div>

            {/* Services Table */}
            <Card className="glass border-white/5" data-testid="services-table">
              <CardContent className="p-0">
                <div className="overflow-x-auto">
                  <table className="data-table">
                    <thead>
                      <tr>
                        <th>Service</th>
                        <th>x402 Status</th>
                        <th>Wallet</th>
                        <th>Chain</th>
                        <th>Compliance</th>
                        <th>Payments</th>
                        <th>Actions</th>
                      </tr>
                    </thead>
                    <tbody>
                      {services.map((service) => (
                        <tr key={service.service_id} className={service.x402_suspended ? "opacity-60" : ""}>
                          <td>
                            <div>
                              <div className="font-medium flex items-center gap-2">
                                {service.name}
                                {service.x402_suspended && (
                                  <Badge variant="destructive" className="text-xs">Suspended</Badge>
                                )}
                              </div>
                              <div className="text-xs text-muted-foreground font-mono">
                                {service.service_id.slice(0, 16)}...
                              </div>
                            </div>
                          </td>
                          <td>{getStatusBadge(service.x402_status)}</td>
                          <td>
                            {service.provider_wallet_address ? (
                              <div className="flex items-center gap-1">
                                <code className="text-xs font-mono">
                                  {service.provider_wallet_address.slice(0, 8)}...
                                </code>
                                <Button 
                                  variant="ghost" 
                                  size="sm"
                                  className="h-6 w-6 p-0"
                                  onClick={() => copyToClipboard(service.provider_wallet_address)}
                                >
                                  <Copy className="w-3 h-3" />
                                </Button>
                              </div>
                            ) : (
                              <span className="text-xs text-muted-foreground">Not set</span>
                            )}
                          </td>
                          <td>
                            <Badge variant="outline" className="text-xs">
                              {service.preferred_chain || "base"}
                            </Badge>
                          </td>
                          <td>
                            <Badge className={`text-xs ${getComplianceColor(service.compliance?.status)}`}>
                              {service.compliance?.score}%
                            </Badge>
                          </td>
                          <td className="font-mono text-sm">
                            {service.verified_payment_count || 0}
                          </td>
                          <td>
                            <div className="flex items-center gap-2">
                              <Button
                                variant="ghost"
                                size="sm"
                                onClick={() => fetchServiceDetails(service.service_id)}
                                data-testid={`view-${service.service_id}`}
                              >
                                <Eye className="w-4 h-4" />
                              </Button>
                              {service.x402_suspended ? (
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  className="text-green-400 hover:text-green-300"
                                  onClick={() => setReinstateDialog({ open: true, service })}
                                  data-testid={`reinstate-${service.service_id}`}
                                >
                                  <CheckCircle2 className="w-4 h-4" />
                                </Button>
                              ) : (
                                <Button
                                  variant="ghost"
                                  size="sm"
                                  className="text-red-400 hover:text-red-300"
                                  onClick={() => setSuspendDialog({ open: true, service })}
                                  data-testid={`suspend-${service.service_id}`}
                                >
                                  <Ban className="w-4 h-4" />
                                </Button>
                              )}
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>
          </div>
        )}

        {/* Live Payments Tab */}
        {activeTab === "payments" && (
          <div className="space-y-6">
            <Card className="glass border-white/5" data-testid="live-payments">
              <CardHeader>
                <div className="flex items-center justify-between">
                  <div>
                    <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                      <Zap className="w-5 h-5 text-green-400" />
                      Live Transaction Proofs
                    </CardTitle>
                    <CardDescription>Most recent verified payments (auto-refreshes every 30s)</CardDescription>
                  </div>
                  <Button variant="outline" size="sm" onClick={fetchLivePayments}>
                    <RefreshCw className="w-4 h-4 mr-2" />
                    Refresh Now
                  </Button>
                </div>
              </CardHeader>
              <CardContent>
                {livePayments.length === 0 ? (
                  <div className="text-center py-12">
                    <Wallet className="w-12 h-12 text-muted-foreground/30 mx-auto mb-3" />
                    <p className="text-muted-foreground">No verified payments yet</p>
                  </div>
                ) : (
                  <div className="space-y-3">
                    {livePayments.map((payment, idx) => (
                      <div 
                        key={payment.tx_hash} 
                        className="p-4 rounded-lg bg-white/5 hover:bg-white/10 transition-colors"
                        data-testid={`payment-${idx}`}
                      >
                        <div className="flex items-start justify-between">
                          <div className="flex-1">
                            <div className="flex items-center gap-2 mb-2">
                              <CheckCircle className="w-4 h-4 text-green-400" />
                              <span className="font-medium">{payment.service_name}</span>
                              <Badge variant="outline" className="text-xs">
                                {payment.chain}
                              </Badge>
                            </div>
                            <div className="flex items-center gap-4 text-xs text-muted-foreground">
                              <div className="flex items-center gap-1">
                                <span>TX:</span>
                                <code className="font-mono">{payment.tx_hash?.slice(0, 16)}...</code>
                                <Button 
                                  variant="ghost" 
                                  size="sm" 
                                  className="h-5 w-5 p-0"
                                  onClick={() => copyToClipboard(payment.tx_hash)}
                                >
                                  <Copy className="w-3 h-3" />
                                </Button>
                                <a 
                                  href={`https://basescan.org/tx/${payment.tx_hash}`}
                                  target="_blank"
                                  rel="noopener noreferrer"
                                  className="hover:text-primary"
                                >
                                  <ExternalLink className="w-3 h-3" />
                                </a>
                              </div>
                              <div className="flex items-center gap-1">
                                <Clock className="w-3 h-3" />
                                <span>
                                  {payment.verified_at ? format(new Date(payment.verified_at), "MMM d, HH:mm:ss") : "N/A"}
                                </span>
                              </div>
                            </div>
                          </div>
                          <div className="text-right">
                            <div className="text-sm font-mono text-green-400">
                              {payment.access_granted ? "Access Granted" : "Pending"}
                            </div>
                          </div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        )}

        {/* Compliance Tab */}
        {activeTab === "compliance" && complianceReport && (
          <div className="space-y-6">
            {/* Summary Cards */}
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
              <Card className="glass border-white/5">
                <CardContent className="pt-6">
                  <div className="text-3xl font-chivo font-bold">{complianceReport.summary.total_services}</div>
                  <div className="text-xs text-muted-foreground">Total Services</div>
                </CardContent>
              </Card>
              <Card className="glass border-green-500/20">
                <CardContent className="pt-6">
                  <div className="text-3xl font-chivo font-bold text-green-400">{complianceReport.summary.compliant}</div>
                  <div className="text-xs text-muted-foreground">Compliant</div>
                </CardContent>
              </Card>
              <Card className="glass border-yellow-500/20">
                <CardContent className="pt-6">
                  <div className="text-3xl font-chivo font-bold text-yellow-400">{complianceReport.summary.warnings}</div>
                  <div className="text-xs text-muted-foreground">Warnings</div>
                </CardContent>
              </Card>
              <Card className="glass border-red-500/20">
                <CardContent className="pt-6">
                  <div className="text-3xl font-chivo font-bold text-red-400">{complianceReport.summary.non_compliant}</div>
                  <div className="text-xs text-muted-foreground">Non-Compliant</div>
                </CardContent>
              </Card>
            </div>

            {/* Compliance Rate */}
            <Card className="glass border-white/5">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between mb-4">
                  <span className="text-sm">Overall Compliance Rate</span>
                  <span className="font-chivo font-bold text-2xl">{complianceReport.summary.compliance_rate}%</span>
                </div>
                <div className="w-full h-3 bg-white/5 rounded-full overflow-hidden">
                  <div 
                    className={`h-full rounded-full transition-all ${
                      complianceReport.summary.compliance_rate >= 80 ? "bg-green-500" :
                      complianceReport.summary.compliance_rate >= 50 ? "bg-yellow-500" : "bg-red-500"
                    }`}
                    style={{ width: `${complianceReport.summary.compliance_rate}%` }}
                  />
                </div>
              </CardContent>
            </Card>

            {/* Non-Compliant Services */}
            {complianceReport.non_compliant_services.length > 0 && (
              <Card className="glass border-red-500/20" data-testid="non-compliant-list">
                <CardHeader>
                  <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2 text-red-400">
                    <AlertTriangle className="w-5 h-5" />
                    Non-Compliant Services ({complianceReport.non_compliant_services.length})
                  </CardTitle>
                  <CardDescription>These services require immediate attention</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-3">
                    {complianceReport.non_compliant_services.map((service) => (
                      <div key={service.service_id} className="p-4 rounded-lg bg-red-500/10 border border-red-500/20">
                        <div className="flex items-start justify-between">
                          <div>
                            <div className="font-medium">{service.name}</div>
                            <div className="text-xs text-muted-foreground font-mono mb-2">
                              {service.service_id}
                            </div>
                            <div className="flex flex-wrap gap-2">
                              {service.compliance?.issues.map((issue, idx) => (
                                <Badge key={idx} variant="outline" className="text-xs border-red-500/30 text-red-400">
                                  {issue}
                                </Badge>
                              ))}
                            </div>
                          </div>
                          <Button
                            variant="outline"
                            size="sm"
                            className="border-red-500/30 text-red-400 hover:bg-red-500/10"
                            onClick={() => setSuspendDialog({ open: true, service })}
                          >
                            <Ban className="w-4 h-4 mr-2" />
                            Suspend
                          </Button>
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            )}

            {/* Warning Services */}
            {complianceReport.warning_services.length > 0 && (
              <Card className="glass border-yellow-500/20" data-testid="warning-list">
                <CardHeader>
                  <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2 text-yellow-400">
                    <AlertTriangle className="w-5 h-5" />
                    Services with Warnings ({complianceReport.warning_services.length})
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2">
                    {complianceReport.warning_services.map((service) => (
                      <div key={service.service_id} className="p-3 rounded-lg bg-yellow-500/10 border border-yellow-500/20 flex items-center justify-between">
                        <div>
                          <span className="font-medium">{service.name}</span>
                          <span className="text-xs text-muted-foreground ml-2">
                            Score: {service.compliance?.score}%
                          </span>
                        </div>
                        <div className="flex gap-1">
                          {service.compliance?.issues.map((issue, idx) => (
                            <Badge key={idx} variant="outline" className="text-xs border-yellow-500/30 text-yellow-400">
                              {issue}
                            </Badge>
                          ))}
                        </div>
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        )}
      </main>

      {/* Suspend Dialog */}
      <Dialog open={suspendDialog.open} onOpenChange={(open) => setSuspendDialog({ open, service: open ? suspendDialog.service : null })}>
        <DialogContent className="glass border-white/10">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-red-400">
              <Ban className="w-5 h-5" />
              Suspend Service
            </DialogTitle>
            <DialogDescription>
              This will suspend {suspendDialog.service?.name} from x402 payment processing.
              The service will not be able to receive verified payments until reinstated.
            </DialogDescription>
          </DialogHeader>
          <div className="py-4">
            <label className="text-sm font-medium mb-2 block">Suspension Reason</label>
            <Textarea
              value={suspendReason}
              onChange={(e) => setSuspendReason(e.target.value)}
              placeholder="Enter reason for suspension..."
              className="bg-black/30 border-white/10"
              data-testid="suspend-reason-input"
            />
          </div>
          <DialogFooter>
            <Button variant="ghost" onClick={() => setSuspendDialog({ open: false, service: null })}>
              Cancel
            </Button>
            <Button 
              variant="destructive" 
              onClick={handleSuspend}
              disabled={!suspendReason.trim()}
              data-testid="confirm-suspend-btn"
            >
              Suspend Service
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Reinstate Dialog */}
      <Dialog open={reinstateDialog.open} onOpenChange={(open) => setReinstateDialog({ open, service: open ? reinstateDialog.service : null })}>
        <DialogContent className="glass border-white/10">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2 text-green-400">
              <CheckCircle2 className="w-5 h-5" />
              Reinstate Service
            </DialogTitle>
            <DialogDescription>
              This will reinstate {reinstateDialog.service?.name} for x402 payment processing.
            </DialogDescription>
          </DialogHeader>
          <div className="py-4">
            <label className="text-sm font-medium mb-2 block">Notes (optional)</label>
            <Textarea
              value={reinstateNotes}
              onChange={(e) => setReinstateNotes(e.target.value)}
              placeholder="Add any notes about this reinstatement..."
              className="bg-black/30 border-white/10"
              data-testid="reinstate-notes-input"
            />
          </div>
          <DialogFooter>
            <Button variant="ghost" onClick={() => setReinstateDialog({ open: false, service: null })}>
              Cancel
            </Button>
            <Button 
              className="bg-green-600 hover:bg-green-700"
              onClick={handleReinstate}
              data-testid="confirm-reinstate-btn"
            >
              Reinstate Service
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Service Details Dialog */}
      <Dialog open={detailsDialog.open} onOpenChange={(open) => setDetailsDialog({ open, service: null, payments: [] })}>
        <DialogContent className="glass border-white/10 max-w-2xl">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Eye className="w-5 h-5" />
              Service Payment Details
            </DialogTitle>
            <DialogDescription>
              {detailsDialog.service?.name} ({detailsDialog.service?.service_id})
            </DialogDescription>
          </DialogHeader>
          <div className="py-4 max-h-96 overflow-y-auto">
            {detailsDialog.payments.length === 0 ? (
              <div className="text-center py-8 text-muted-foreground">
                No verified payments for this service
              </div>
            ) : (
              <div className="space-y-2">
                {detailsDialog.payments.map((payment, idx) => (
                  <div key={idx} className="p-3 rounded-lg bg-white/5 flex items-center justify-between">
                    <div>
                      <code className="text-xs font-mono">{payment.tx_hash?.slice(0, 24)}...</code>
                      <div className="text-xs text-muted-foreground mt-1">
                        {payment.verified_at ? format(new Date(payment.verified_at), "MMM d, yyyy HH:mm") : "N/A"}
                      </div>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge variant="outline" className="text-xs">{payment.chain}</Badge>
                      <a 
                        href={`https://basescan.org/tx/${payment.tx_hash}`}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        <ExternalLink className="w-4 h-4 text-muted-foreground hover:text-primary" />
                      </a>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
}
