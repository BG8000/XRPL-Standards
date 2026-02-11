import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Progress } from "../components/ui/progress";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "../components/ui/dialog";
import { 
  Layers, 
  LayoutDashboard,
  Box,
  Settings,
  LogOut,
  Webhook,
  Key,
  BarChart3,
  Globe,
  Bell,
  Database,
  CheckCircle,
  XCircle,
  AlertCircle,
  Radio,
  TrendingUp,
  Search,
  RefreshCw,
  ChevronRight,
  Shield,
  Zap,
  Network
} from "lucide-react";
import { toast } from "sonner";
import { LanguageSwitcher } from "../components/LanguageSwitcher";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function ANPReadinessPage() {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [dashboard, setDashboard] = useState(null);
  const [loading, setLoading] = useState(true);
  const [selectedService, setSelectedService] = useState(null);
  const [detailsOpen, setDetailsOpen] = useState(false);
  const [checkingHealth, setCheckingHealth] = useState(null);

  useEffect(() => {
    fetchDashboard();
  }, []);

  const fetchDashboard = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API}/anp/readiness/dashboard`, {
        credentials: "include"
      });
      if (res.ok) {
        setDashboard(await res.json());
      }
    } catch (error) {
      console.error("Error fetching dashboard:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleCheckHealth = async (serviceId) => {
    setCheckingHealth(serviceId);
    try {
      const res = await fetch(`${API}/anp/readiness/service/${serviceId}/check-health`, {
        method: "POST",
        credentials: "include"
      });
      if (res.ok) {
        toast.success(t("anpReadiness.healthCheckSuccess"));
        fetchDashboard();
      } else {
        toast.error(t("anpReadiness.healthCheckFailed"));
      }
    } catch (error) {
      toast.error(t("anpReadiness.healthCheckFailed"));
    } finally {
      setCheckingHealth(null);
    }
  };

  const handleViewDetails = async (serviceId) => {
    try {
      const res = await fetch(`${API}/anp/readiness/service/${serviceId}`, {
        credentials: "include"
      });
      if (res.ok) {
        setSelectedService(await res.json());
        setDetailsOpen(true);
      }
    } catch (error) {
      console.error("Error fetching service details:", error);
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
    { icon: Network, label: t("anpReadiness.title"), path: "/anp-readiness", active: true },
    { icon: Settings, label: t("nav.admin"), path: "/admin" },
  ];

  const getStatusIcon = (status) => {
    switch (status) {
      case "network_ready":
        return <CheckCircle className="w-5 h-5 text-green-400" />;
      case "partial":
        return <AlertCircle className="w-5 h-5 text-yellow-400" />;
      default:
        return <XCircle className="w-5 h-5 text-red-400" />;
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case "network_ready":
        return "bg-green-500/20 text-green-400 border-green-500/30";
      case "partial":
        return "bg-yellow-500/20 text-yellow-400 border-yellow-500/30";
      default:
        return "bg-red-500/20 text-red-400 border-red-500/30";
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
      <aside className="sidebar" data-testid="anp-readiness-sidebar">
        <div className="p-6 border-b border-white/5">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-primary flex items-center justify-center">
              <Layers className="w-6 h-6 text-white" />
            </div>
            <div>
              <div className="font-chivo font-bold text-sm">NEXUS</div>
              <div className="text-xs text-muted-foreground">{t("anpReadiness.title")}</div>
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
            <h1 className="font-chivo text-2xl font-bold tracking-tight uppercase" data-testid="page-title">
              {t("anpReadiness.title")}
            </h1>
            <p className="text-muted-foreground text-sm">
              {t("anpReadiness.subtitle")}
            </p>
          </div>
          <div className="flex items-center gap-4">
            <LanguageSwitcher />
            <Button 
              variant="outline"
              onClick={fetchDashboard}
              className="rounded-full"
              data-testid="refresh-btn"
            >
              <RefreshCw className="w-4 h-4 mr-2" />
              {t("common.refresh")}
            </Button>
          </div>
        </div>

        {dashboard?.services?.length === 0 ? (
          /* Empty State */
          <Card className="glass border-white/5 text-center py-16">
            <CardContent>
              <div className="w-16 h-16 rounded-full bg-primary/20 flex items-center justify-center mx-auto mb-4">
                <Network className="w-8 h-8 text-primary" />
              </div>
              <h3 className="font-chivo text-xl font-bold mb-2">{t("anpReadiness.noServices")}</h3>
              <p className="text-muted-foreground mb-6">{t("anpReadiness.noServicesDesc")}</p>
              <Button onClick={() => navigate("/services/new")} className="rounded-full">
                {t("services.registerNew")}
              </Button>
            </CardContent>
          </Card>
        ) : (
          <>
            {/* Summary Stats */}
            <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
              <Card className="glass border-white/5 card-hover" data-testid="stat-total">
                <CardHeader className="flex flex-row items-center justify-between pb-2">
                  <CardTitle className="text-sm font-medium text-muted-foreground">
                    Total Services
                  </CardTitle>
                  <Box className="w-4 h-4 text-primary" />
                </CardHeader>
                <CardContent>
                  <div className="font-chivo text-3xl font-bold">
                    {dashboard?.summary?.total_services || 0}
                  </div>
                </CardContent>
              </Card>

              <Card className="glass border-white/5 card-hover" data-testid="stat-ready">
                <CardHeader className="flex flex-row items-center justify-between pb-2">
                  <CardTitle className="text-sm font-medium text-muted-foreground">
                    {t("anpReadiness.networkReady")}
                  </CardTitle>
                  <CheckCircle className="w-4 h-4 text-green-400" />
                </CardHeader>
                <CardContent>
                  <div className="font-chivo text-3xl font-bold text-green-400">
                    {dashboard?.summary?.network_ready || 0}
                  </div>
                </CardContent>
              </Card>

              <Card className="glass border-white/5 card-hover" data-testid="stat-partial">
                <CardHeader className="flex flex-row items-center justify-between pb-2">
                  <CardTitle className="text-sm font-medium text-muted-foreground">
                    {t("anpReadiness.partiallyReady")}
                  </CardTitle>
                  <AlertCircle className="w-4 h-4 text-yellow-400" />
                </CardHeader>
                <CardContent>
                  <div className="font-chivo text-3xl font-bold text-yellow-400">
                    {dashboard?.summary?.partial || 0}
                  </div>
                </CardContent>
              </Card>

              <Card className="glass border-white/5 card-hover" data-testid="stat-not-ready">
                <CardHeader className="flex flex-row items-center justify-between pb-2">
                  <CardTitle className="text-sm font-medium text-muted-foreground">
                    {t("anpReadiness.notReady")}
                  </CardTitle>
                  <XCircle className="w-4 h-4 text-red-400" />
                </CardHeader>
                <CardContent>
                  <div className="font-chivo text-3xl font-bold text-red-400">
                    {dashboard?.summary?.not_ready || 0}
                  </div>
                </CardContent>
              </Card>
            </div>

            {/* Overall Progress */}
            <Card className="glass border-white/5 mb-8" data-testid="overall-progress">
              <CardHeader>
                <CardTitle className="font-chivo uppercase text-sm">
                  {t("anpReadiness.overallReadiness")}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex items-center gap-4">
                  <Progress 
                    value={dashboard?.summary?.overall_readiness_percent || 0} 
                    className="flex-1 h-3"
                  />
                  <span className="font-chivo text-xl font-bold text-primary">
                    {dashboard?.summary?.overall_readiness_percent || 0}%
                  </span>
                </div>
                <p className="text-sm text-muted-foreground mt-2">
                  {dashboard?.summary?.network_ready || 0} of {dashboard?.summary?.total_services || 0} {t("anpReadiness.servicesReady")}
                </p>
              </CardContent>
            </Card>

            {/* Benefits Section */}
            <Card className="glass border-white/5 mb-8" data-testid="benefits-section">
              <CardHeader>
                <CardTitle className="font-chivo uppercase text-sm">
                  {t("anpReadiness.benefits.title")}
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                  <div className="p-4 rounded-lg bg-white/5 border border-white/10">
                    <Search className="w-8 h-8 text-cyan-400 mb-3" />
                    <h4 className="font-medium mb-1">{t("anpReadiness.benefits.discovery")}</h4>
                    <p className="text-xs text-muted-foreground">{t("anpReadiness.benefits.discoveryDesc")}</p>
                  </div>
                  <div className="p-4 rounded-lg bg-white/5 border border-white/10">
                    <TrendingUp className="w-8 h-8 text-green-400 mb-3" />
                    <h4 className="font-medium mb-1">{t("anpReadiness.benefits.trending")}</h4>
                    <p className="text-xs text-muted-foreground">{t("anpReadiness.benefits.trendingDesc")}</p>
                  </div>
                  <div className="p-4 rounded-lg bg-white/5 border border-white/10">
                    <Radio className="w-8 h-8 text-purple-400 mb-3" />
                    <h4 className="font-medium mb-1">{t("anpReadiness.benefits.broadcasts")}</h4>
                    <p className="text-xs text-muted-foreground">{t("anpReadiness.benefits.broadcastsDesc")}</p>
                  </div>
                  <div className="p-4 rounded-lg bg-white/5 border border-white/10">
                    <Globe className="w-8 h-8 text-blue-400 mb-3" />
                    <h4 className="font-medium mb-1">{t("anpReadiness.benefits.federation")}</h4>
                    <p className="text-xs text-muted-foreground">{t("anpReadiness.benefits.federationDesc")}</p>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Services List */}
            <Card className="glass border-white/5" data-testid="services-list">
              <CardHeader>
                <CardTitle className="font-chivo uppercase text-sm">
                  Your Services
                </CardTitle>
                <CardDescription>
                  {t("anpReadiness.readinessChecklist")}
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {dashboard?.services?.map((service) => (
                  <div 
                    key={service.service_id}
                    className="p-4 rounded-lg bg-white/5 border border-white/10 hover:border-white/20 transition-colors"
                    data-testid={`service-card-${service.service_id}`}
                  >
                    <div className="flex items-start justify-between gap-4">
                      <div className="flex-1">
                        <div className="flex items-center gap-3 mb-2">
                          {getStatusIcon(service.readiness.status)}
                          <h4 className="font-medium">{service.name}</h4>
                          <Badge className={`text-xs ${getStatusColor(service.readiness.status)}`}>
                            {service.readiness.status_label}
                          </Badge>
                          {service.anp_global_id && (
                            <Badge variant="outline" className="text-xs">
                              {service.anp_global_id}
                            </Badge>
                          )}
                        </div>
                        <p className="text-sm text-muted-foreground mb-4">
                          {service.description}
                        </p>

                        {/* Checklist */}
                        <div className="grid grid-cols-2 md:grid-cols-5 gap-2">
                          {Object.entries(service.readiness.checks).map(([key, check]) => (
                            <div 
                              key={key}
                              className={`flex items-center gap-2 px-2 py-1 rounded text-xs ${
                                check.passed 
                                  ? 'bg-green-500/10 text-green-400' 
                                  : 'bg-red-500/10 text-red-400'
                              }`}
                            >
                              {check.passed ? (
                                <CheckCircle className="w-3 h-3" />
                              ) : (
                                <XCircle className="w-3 h-3" />
                              )}
                              <span className="truncate">{check.name}</span>
                            </div>
                          ))}
                        </div>

                        {/* Progress Bar */}
                        <div className="mt-4">
                          <div className="flex items-center justify-between text-xs mb-1">
                            <span className="text-muted-foreground">Progress</span>
                            <span>{service.readiness.progress.passed}/{service.readiness.progress.total} checks passed</span>
                          </div>
                          <Progress value={service.readiness.progress.percent} className="h-2" />
                        </div>
                      </div>

                      {/* Actions */}
                      <div className="flex flex-col gap-2">
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => handleViewDetails(service.service_id)}
                          className="rounded-full"
                          data-testid={`view-details-${service.service_id}`}
                        >
                          {t("anpReadiness.viewDetails")}
                          <ChevronRight className="w-4 h-4 ml-1" />
                        </Button>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => handleCheckHealth(service.service_id)}
                          disabled={checkingHealth === service.service_id}
                          className="rounded-full"
                          data-testid={`check-health-${service.service_id}`}
                        >
                          {checkingHealth === service.service_id ? (
                            <RefreshCw className="w-4 h-4 mr-1 animate-spin" />
                          ) : (
                            <Zap className="w-4 h-4 mr-1" />
                          )}
                          {t("anpReadiness.checkHealth")}
                        </Button>
                      </div>
                    </div>
                  </div>
                ))}
              </CardContent>
            </Card>
          </>
        )}

        {/* Service Details Dialog */}
        <Dialog open={detailsOpen} onOpenChange={setDetailsOpen}>
          <DialogContent className="glass border-white/10 max-w-2xl max-h-[80vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle className="font-chivo uppercase">
                {selectedService?.name}
              </DialogTitle>
              <DialogDescription>
                {selectedService?.description}
              </DialogDescription>
            </DialogHeader>

            {selectedService && (
              <div className="space-y-6">
                {/* Status */}
                <div className="flex items-center gap-3">
                  {getStatusIcon(selectedService.readiness.status)}
                  <Badge className={getStatusColor(selectedService.readiness.status)}>
                    {selectedService.readiness.status_label}
                  </Badge>
                  <span className="text-sm text-muted-foreground">
                    {selectedService.readiness.progress.percent}% complete
                  </span>
                </div>

                {/* Action Items */}
                {selectedService.action_items?.length > 0 && (
                  <div>
                    <h4 className="font-medium mb-2">{t("anpReadiness.requiredSteps")}</h4>
                    <div className="space-y-2">
                      {selectedService.action_items.map((item, idx) => (
                        <div 
                          key={idx}
                          className="p-3 rounded-lg bg-red-500/10 border border-red-500/20"
                        >
                          <div className="flex items-center gap-2 mb-1">
                            <XCircle className="w-4 h-4 text-red-400" />
                            <span className="font-medium text-sm">{item.name}</span>
                          </div>
                          <p className="text-xs text-muted-foreground ml-6">{item.action}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Protocol Status */}
                <div>
                  <h4 className="font-medium mb-2">{t("adminApprovals.protocolSupport")}</h4>
                  <div className="grid grid-cols-3 gap-2">
                    {Object.entries(selectedService.protocols || {}).map(([proto, enabled]) => (
                      <div 
                        key={proto}
                        className={`flex items-center gap-2 px-3 py-2 rounded text-sm ${
                          enabled 
                            ? 'bg-green-500/10 text-green-400 border border-green-500/20' 
                            : 'bg-white/5 text-muted-foreground border border-white/10'
                        }`}
                      >
                        {enabled ? <CheckCircle className="w-4 h-4" /> : <XCircle className="w-4 h-4" />}
                        <span className="uppercase text-xs">{proto.replace(/_/g, ' ')}</span>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Metrics */}
                <div>
                  <h4 className="font-medium mb-2">Metrics</h4>
                  <div className="grid grid-cols-3 gap-4">
                    <div className="p-3 rounded-lg bg-white/5 text-center">
                      <div className="font-chivo text-2xl font-bold">{selectedService.metrics?.total_requests || 0}</div>
                      <div className="text-xs text-muted-foreground">Total Requests</div>
                    </div>
                    <div className="p-3 rounded-lg bg-white/5 text-center">
                      <div className="font-chivo text-2xl font-bold">{selectedService.metrics?.discovery_count || 0}</div>
                      <div className="text-xs text-muted-foreground">ANP Discoveries</div>
                    </div>
                    <div className="p-3 rounded-lg bg-white/5 text-center">
                      <div className="font-chivo text-2xl font-bold">{selectedService.metrics?.total_broadcasts || 0}</div>
                      <div className="text-xs text-muted-foreground">Broadcasts</div>
                    </div>
                  </div>
                </div>

                {/* ACP Health */}
                <div>
                  <h4 className="font-medium mb-2">ACP Health Status</h4>
                  <div className="p-3 rounded-lg bg-white/5 border border-white/10">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        {selectedService.acp_health?.status === "healthy" ? (
                          <CheckCircle className="w-5 h-5 text-green-400" />
                        ) : (
                          <XCircle className="w-5 h-5 text-red-400" />
                        )}
                        <span className="capitalize">{selectedService.acp_health?.status || "unknown"}</span>
                      </div>
                      {selectedService.acp_health?.response_time_ms && (
                        <span className="text-sm text-muted-foreground">
                          {selectedService.acp_health.response_time_ms}ms
                        </span>
                      )}
                    </div>
                    {selectedService.acp_health?.last_check && (
                      <p className="text-xs text-muted-foreground mt-2">
                        Last check: {new Date(selectedService.acp_health.last_check).toLocaleString()}
                      </p>
                    )}
                  </div>
                </div>

                <div className="flex justify-end gap-3 pt-4 border-t border-white/10">
                  <Button 
                    variant="outline" 
                    onClick={() => setDetailsOpen(false)}
                    className="rounded-full"
                  >
                    {t("common.close")}
                  </Button>
                  <Button 
                    onClick={() => {
                      navigate(`/services/edit/${selectedService.service_id}`);
                    }}
                    className="rounded-full"
                  >
                    {t("common.configure")}
                  </Button>
                </div>
              </div>
            )}
          </DialogContent>
        </Dialog>
      </main>
    </div>
  );
}
