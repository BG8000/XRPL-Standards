import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Input } from "../components/ui/input";
import { Textarea } from "../components/ui/textarea";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "../components/ui/tabs";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogFooter,
} from "../components/ui/dialog";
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
  Globe,
  Bell,
  Database,
  CheckCircle,
  XCircle,
  AlertCircle,
  Clock,
  User,
  Shield,
  FileJson,
  ExternalLink,
  RefreshCw,
  ThumbsUp,
  ThumbsDown,
  History,
  Network,
  Bot,
  Activity
} from "lucide-react";
import { toast } from "sonner";
import { LanguageSwitcher } from "../components/LanguageSwitcher";
import { format } from "date-fns";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function AdminApprovalsPage() {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [services, setServices] = useState([]);
  const [stats, setStats] = useState(null);
  const [auditLogs, setAuditLogs] = useState([]);
  const [loading, setLoading] = useState(true);
  const [statusFilter, setStatusFilter] = useState("pending_review");
  const [selectedService, setSelectedService] = useState(null);
  const [detailsOpen, setDetailsOpen] = useState(false);
  const [approveDialogOpen, setApproveDialogOpen] = useState(false);
  const [rejectDialogOpen, setRejectDialogOpen] = useState(false);
  const [approvalNotes, setApprovalNotes] = useState("");
  const [rejectionReason, setRejectionReason] = useState("");
  const [processing, setProcessing] = useState(false);
  const [activeTab, setActiveTab] = useState("pending");

  useEffect(() => {
    fetchData();
  }, [statusFilter]);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [servicesRes, statsRes, auditRes] = await Promise.all([
        fetch(`${API}/admin/approvals/pending?status=${statusFilter}`, { credentials: "include" }),
        fetch(`${API}/admin/approvals/stats`, { credentials: "include" }),
        fetch(`${API}/admin/approvals/audit-log?limit=20`, { credentials: "include" })
      ]);
      
      if (servicesRes.ok) setServices((await servicesRes.json()).services || []);
      if (statsRes.ok) setStats(await statsRes.json());
      if (auditRes.ok) setAuditLogs((await auditRes.json()).logs || []);
    } catch (error) {
      console.error("Error fetching data:", error);
    } finally {
      setLoading(false);
    }
  };

  const handleViewDetails = async (serviceId) => {
    try {
      const res = await fetch(`${API}/admin/approvals/service/${serviceId}`, {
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

  const handleApprove = async () => {
    if (!selectedService) return;
    setProcessing(true);
    try {
      const res = await fetch(`${API}/admin/approvals/service/${selectedService.service.service_id}/approve`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ notes: approvalNotes })
      });
      if (res.ok) {
        toast.success(t("adminApprovals.serviceApproved"));
        setApproveDialogOpen(false);
        setDetailsOpen(false);
        setApprovalNotes("");
        fetchData();
      } else {
        toast.error(t("errors.generic"));
      }
    } catch (error) {
      toast.error(t("errors.generic"));
    } finally {
      setProcessing(false);
    }
  };

  const handleReject = async () => {
    if (!selectedService) return;
    if (!rejectionReason.trim()) {
      toast.error(t("adminApprovals.reasonRequired"));
      return;
    }
    setProcessing(true);
    try {
      const res = await fetch(`${API}/admin/approvals/service/${selectedService.service.service_id}/reject`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reason: rejectionReason, notes: "" })
      });
      if (res.ok) {
        toast.success(t("adminApprovals.serviceRejected"));
        setRejectDialogOpen(false);
        setDetailsOpen(false);
        setRejectionReason("");
        fetchData();
      } else {
        toast.error(t("errors.generic"));
      }
    } catch (error) {
      toast.error(t("errors.generic"));
    } finally {
      setProcessing(false);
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
    { icon: Network, label: t("anpReadiness.title"), path: "/anp-readiness" },
    { icon: Settings, label: t("nav.admin"), path: "/admin" },
    { icon: Shield, label: t("adminApprovals.title"), path: "/admin/approvals", active: true },
  ];

  const getStatusBadge = (status) => {
    switch (status) {
      case "approved":
        return <Badge className="bg-green-500/20 text-green-400 border-green-500/30">Approved</Badge>;
      case "rejected":
        return <Badge className="bg-red-500/20 text-red-400 border-red-500/30">Rejected</Badge>;
      case "pending_review":
        return <Badge className="bg-yellow-500/20 text-yellow-400 border-yellow-500/30">Pending Review</Badge>;
      default:
        return <Badge className="bg-gray-500/20 text-gray-400 border-gray-500/30">Pending</Badge>;
    }
  };

  const formatDate = (dateStr) => {
    if (!dateStr) return "N/A";
    try {
      return format(new Date(dateStr), "MMM d, yyyy HH:mm");
    } catch {
      return dateStr;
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
      <aside className="sidebar" data-testid="admin-approvals-sidebar">
        <div className="p-6 border-b border-white/5">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-primary flex items-center justify-center">
              <Layers className="w-6 h-6 text-white" />
            </div>
            <div>
              <div className="font-chivo font-bold text-sm">NEXUS</div>
              <div className="text-xs text-muted-foreground">{t("adminApprovals.title")}</div>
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
              {t("adminApprovals.title")}
            </h1>
            <p className="text-muted-foreground text-sm">
              {t("adminApprovals.subtitle")}
            </p>
          </div>
          <div className="flex items-center gap-4">
            <LanguageSwitcher />
            <Button 
              variant="outline"
              onClick={fetchData}
              className="rounded-full"
              data-testid="refresh-btn"
            >
              <RefreshCw className="w-4 h-4 mr-2" />
              {t("common.refresh")}
            </Button>
          </div>
        </div>

        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <Card className="glass border-white/5 card-hover" data-testid="stat-pending">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {t("adminApprovals.pendingReview")}
              </CardTitle>
              <Clock className="w-4 h-4 text-yellow-400" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold text-yellow-400">
                {stats?.status_breakdown?.pending_review || 0}
              </div>
            </CardContent>
          </Card>

          <Card className="glass border-white/5 card-hover" data-testid="stat-approved">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {t("adminApprovals.approved")}
              </CardTitle>
              <CheckCircle className="w-4 h-4 text-green-400" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold text-green-400">
                {stats?.status_breakdown?.approved || 0}
              </div>
            </CardContent>
          </Card>

          <Card className="glass border-white/5 card-hover" data-testid="stat-rejected">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {t("adminApprovals.rejected")}
              </CardTitle>
              <XCircle className="w-4 h-4 text-red-400" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold text-red-400">
                {stats?.status_breakdown?.rejected || 0}
              </div>
            </CardContent>
          </Card>

          <Card className="glass border-white/5 card-hover" data-testid="stat-rate">
            <CardHeader className="flex flex-row items-center justify-between pb-2">
              <CardTitle className="text-sm font-medium text-muted-foreground">
                {t("adminApprovals.approvalRate")}
              </CardTitle>
              <Activity className="w-4 h-4 text-primary" />
            </CardHeader>
            <CardContent>
              <div className="font-chivo text-3xl font-bold text-primary">
                {stats?.approval_rate || 0}%
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
          <TabsList className="glass border-white/10">
            <TabsTrigger 
              value="pending" 
              onClick={() => setStatusFilter("pending_review")}
              data-testid="tab-pending"
            >
              <Clock className="w-4 h-4 mr-2" />
              {t("adminApprovals.pendingReview")}
              {stats?.status_breakdown?.pending_review > 0 && (
                <Badge className="ml-2 bg-yellow-500/20 text-yellow-400">
                  {stats.status_breakdown.pending_review}
                </Badge>
              )}
            </TabsTrigger>
            <TabsTrigger 
              value="approved"
              onClick={() => setStatusFilter("approved")}
              data-testid="tab-approved"
            >
              <CheckCircle className="w-4 h-4 mr-2" />
              {t("adminApprovals.approved")}
            </TabsTrigger>
            <TabsTrigger 
              value="rejected"
              onClick={() => setStatusFilter("rejected")}
              data-testid="tab-rejected"
            >
              <XCircle className="w-4 h-4 mr-2" />
              {t("adminApprovals.rejected")}
            </TabsTrigger>
            <TabsTrigger value="audit" data-testid="tab-audit">
              <History className="w-4 h-4 mr-2" />
              {t("adminApprovals.auditLog")}
            </TabsTrigger>
          </TabsList>

          {/* Pending/Approved/Rejected Content */}
          <TabsContent value="pending" className="space-y-4">
            {services.length === 0 ? (
              <Card className="glass border-white/5 text-center py-12">
                <CardContent>
                  <Shield className="w-12 h-12 text-muted-foreground mx-auto mb-4" />
                  <h3 className="font-medium mb-2">{t("adminApprovals.noServicesPending")}</h3>
                  <p className="text-sm text-muted-foreground">All agent-registered services have been reviewed</p>
                </CardContent>
              </Card>
            ) : (
              <div className="space-y-4">
                {services.map((service) => (
                  <ServiceCard 
                    key={service.service_id}
                    service={service}
                    onViewDetails={handleViewDetails}
                    getStatusBadge={getStatusBadge}
                    formatDate={formatDate}
                    t={t}
                  />
                ))}
              </div>
            )}
          </TabsContent>

          <TabsContent value="approved" className="space-y-4">
            {services.length === 0 ? (
              <Card className="glass border-white/5 text-center py-12">
                <CardContent>
                  <CheckCircle className="w-12 h-12 text-green-400 mx-auto mb-4 opacity-50" />
                  <h3 className="font-medium mb-2">{t("adminApprovals.noServicesFound")}</h3>
                </CardContent>
              </Card>
            ) : (
              <div className="space-y-4">
                {services.map((service) => (
                  <ServiceCard 
                    key={service.service_id}
                    service={service}
                    onViewDetails={handleViewDetails}
                    getStatusBadge={getStatusBadge}
                    formatDate={formatDate}
                    t={t}
                  />
                ))}
              </div>
            )}
          </TabsContent>

          <TabsContent value="rejected" className="space-y-4">
            {services.length === 0 ? (
              <Card className="glass border-white/5 text-center py-12">
                <CardContent>
                  <XCircle className="w-12 h-12 text-red-400 mx-auto mb-4 opacity-50" />
                  <h3 className="font-medium mb-2">{t("adminApprovals.noServicesFound")}</h3>
                </CardContent>
              </Card>
            ) : (
              <div className="space-y-4">
                {services.map((service) => (
                  <ServiceCard 
                    key={service.service_id}
                    service={service}
                    onViewDetails={handleViewDetails}
                    getStatusBadge={getStatusBadge}
                    formatDate={formatDate}
                    t={t}
                  />
                ))}
              </div>
            )}
          </TabsContent>

          {/* Audit Log Tab */}
          <TabsContent value="audit">
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="font-chivo uppercase text-sm">{t("adminApprovals.auditLog")}</CardTitle>
                <CardDescription>All admin approval actions are logged for accountability</CardDescription>
              </CardHeader>
              <CardContent>
                {auditLogs.length === 0 ? (
                  <div className="text-center py-8 text-muted-foreground">
                    No audit logs yet
                  </div>
                ) : (
                  <div className="space-y-3">
                    {auditLogs.map((log) => (
                      <div 
                        key={log.audit_id}
                        className="flex items-center justify-between p-3 rounded-lg bg-white/5 border border-white/10"
                        data-testid={`audit-log-${log.audit_id}`}
                      >
                        <div className="flex items-center gap-3">
                          {log.action === "approve_service" ? (
                            <ThumbsUp className="w-5 h-5 text-green-400" />
                          ) : (
                            <ThumbsDown className="w-5 h-5 text-red-400" />
                          )}
                          <div>
                            <div className="font-medium text-sm">
                              {log.action === "approve_service" ? "Approved" : "Rejected"}: {log.details?.service_name}
                            </div>
                            <div className="text-xs text-muted-foreground">
                              by {log.admin_id?.substring(0, 12)}... • {formatDate(log.timestamp)}
                            </div>
                          </div>
                        </div>
                        <Badge variant="outline" className="text-xs">
                          {log.outcome}
                        </Badge>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>

        {/* Service Details Dialog */}
        <Dialog open={detailsOpen} onOpenChange={setDetailsOpen}>
          <DialogContent className="glass border-white/10 max-w-3xl max-h-[85vh] overflow-y-auto">
            <DialogHeader>
              <DialogTitle className="font-chivo uppercase flex items-center gap-2">
                <Bot className="w-5 h-5 text-blue-400" />
                {selectedService?.service?.name}
              </DialogTitle>
              <DialogDescription>
                {selectedService?.service?.description}
              </DialogDescription>
            </DialogHeader>

            {selectedService && (
              <div className="space-y-6">
                {/* Status */}
                <div className="flex items-center gap-3">
                  {getStatusBadge(selectedService.registration?.promotion_status)}
                  <Badge variant="outline" className="bg-blue-500/10 text-blue-400 border-blue-500/30">
                    <Bot className="w-3 h-3 mr-1" />
                    Agent Registered
                  </Badge>
                  {selectedService.registration?.sandbox_only && (
                    <Badge variant="outline" className="bg-orange-500/10 text-orange-400 border-orange-500/30">
                      Sandbox Only
                    </Badge>
                  )}
                </div>

                {/* Registration Info */}
                <div className="grid grid-cols-2 gap-4">
                  <div className="p-3 rounded-lg bg-white/5 border border-white/10">
                    <div className="text-xs text-muted-foreground mb-1">{t("adminApprovals.registeredBy")}</div>
                    <div className="font-mono text-sm">{selectedService.registration?.registering_agent_id}</div>
                  </div>
                  <div className="p-3 rounded-lg bg-white/5 border border-white/10">
                    <div className="text-xs text-muted-foreground mb-1">{t("adminApprovals.registeredAt")}</div>
                    <div className="text-sm">{formatDate(selectedService.registration?.agent_registration_date)}</div>
                  </div>
                </div>

                {/* Justification */}
                {selectedService.registration?.promotion_justification && (
                  <div className="p-3 rounded-lg bg-white/5 border border-white/10">
                    <div className="text-xs text-muted-foreground mb-1">{t("adminApprovals.justification")}</div>
                    <div className="text-sm">{selectedService.registration.promotion_justification}</div>
                  </div>
                )}

                {/* Protocol Support */}
                <div>
                  <h4 className="font-medium mb-2">{t("adminApprovals.protocolSupport")}</h4>
                  <div className="grid grid-cols-4 gap-2">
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

                {/* Sandbox Metrics */}
                <div>
                  <h4 className="font-medium mb-2">{t("adminApprovals.sandboxMetrics")}</h4>
                  <div className="grid grid-cols-4 gap-4">
                    <div className="p-3 rounded-lg bg-white/5 text-center">
                      <div className="font-chivo text-xl font-bold">{selectedService.sandbox?.call_limit || 0}</div>
                      <div className="text-xs text-muted-foreground">Call Limit</div>
                    </div>
                    <div className="p-3 rounded-lg bg-white/5 text-center">
                      <div className="font-chivo text-xl font-bold">{selectedService.sandbox?.total_uses || 0}</div>
                      <div className="text-xs text-muted-foreground">Total Uses</div>
                    </div>
                    <div className="p-3 rounded-lg bg-white/5 text-center">
                      <div className="font-chivo text-xl font-bold">{selectedService.usage_metrics?.unique_agents || 0}</div>
                      <div className="text-xs text-muted-foreground">{t("adminApprovals.uniqueAgents")}</div>
                    </div>
                    <div className="p-3 rounded-lg bg-white/5 text-center">
                      <div className="font-chivo text-xl font-bold">{selectedService.usage_metrics?.total_requests || 0}</div>
                      <div className="text-xs text-muted-foreground">Total Requests</div>
                    </div>
                  </div>
                </div>

                {/* agents.json */}
                <div>
                  <h4 className="font-medium mb-2">{t("adminApprovals.agentsJsonConfig")}</h4>
                  {selectedService.agents_json ? (
                    <div className="p-3 rounded-lg bg-white/5 border border-white/10">
                      <div className="flex items-center gap-2 mb-2">
                        <FileJson className="w-4 h-4 text-cyan-400" />
                        <span className="text-sm">
                          {selectedService.agents_json.type === "auto_generated" 
                            ? t("adminApprovals.autoGenerated")
                            : t("adminApprovals.customUrl")}
                        </span>
                        {selectedService.agents_json.url && (
                          <a 
                            href={selectedService.agents_json.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-xs text-primary flex items-center gap-1 ml-auto"
                          >
                            View <ExternalLink className="w-3 h-3" />
                          </a>
                        )}
                      </div>
                      {selectedService.agents_json.preview && (
                        <pre className="text-xs bg-black/30 p-2 rounded overflow-x-auto">
                          {JSON.stringify(selectedService.agents_json.preview, null, 2)}
                        </pre>
                      )}
                    </div>
                  ) : (
                    <div className="p-3 rounded-lg bg-white/5 border border-white/10 text-muted-foreground text-sm">
                      {t("adminApprovals.noAgentsJson")}
                    </div>
                  )}
                </div>

                {/* Schema Preview */}
                <div className="grid grid-cols-2 gap-4">
                  <div>
                    <h4 className="font-medium mb-2">Input Schema</h4>
                    <pre className="text-xs bg-black/30 p-3 rounded overflow-x-auto max-h-32">
                      {JSON.stringify(selectedService.service?.input_schema || {}, null, 2)}
                    </pre>
                  </div>
                  <div>
                    <h4 className="font-medium mb-2">Output Schema</h4>
                    <pre className="text-xs bg-black/30 p-3 rounded overflow-x-auto max-h-32">
                      {JSON.stringify(selectedService.service?.output_schema || {}, null, 2)}
                    </pre>
                  </div>
                </div>

                {/* Action Buttons */}
                {selectedService.registration?.promotion_status === "pending_review" && (
                  <div className="flex justify-end gap-3 pt-4 border-t border-white/10">
                    <Button 
                      variant="outline" 
                      onClick={() => setDetailsOpen(false)}
                      className="rounded-full"
                    >
                      {t("common.cancel")}
                    </Button>
                    <Button 
                      variant="destructive"
                      onClick={() => setRejectDialogOpen(true)}
                      className="rounded-full"
                      data-testid="reject-btn"
                    >
                      <ThumbsDown className="w-4 h-4 mr-2" />
                      {t("adminApprovals.rejectService")}
                    </Button>
                    <Button 
                      onClick={() => setApproveDialogOpen(true)}
                      className="rounded-full bg-green-600 hover:bg-green-700"
                      data-testid="approve-btn"
                    >
                      <ThumbsUp className="w-4 h-4 mr-2" />
                      {t("adminApprovals.approveService")}
                    </Button>
                  </div>
                )}
              </div>
            )}
          </DialogContent>
        </Dialog>

        {/* Approve Dialog */}
        <Dialog open={approveDialogOpen} onOpenChange={setApproveDialogOpen}>
          <DialogContent className="glass border-white/10">
            <DialogHeader>
              <DialogTitle className="font-chivo uppercase flex items-center gap-2">
                <ThumbsUp className="w-5 h-5 text-green-400" />
                {t("adminApprovals.approveService")}
              </DialogTitle>
              <DialogDescription>
                This will promote the service from sandbox to production mode.
              </DialogDescription>
            </DialogHeader>
            <div className="space-y-4">
              <div>
                <label className="text-sm font-medium mb-2 block">{t("adminApprovals.approvalNotes")} (optional)</label>
                <Textarea
                  value={approvalNotes}
                  onChange={(e) => setApprovalNotes(e.target.value)}
                  placeholder="Add any notes about this approval..."
                  className="bg-black/30 border-white/10"
                />
              </div>
            </div>
            <DialogFooter>
              <Button variant="outline" onClick={() => setApproveDialogOpen(false)} className="rounded-full">
                {t("common.cancel")}
              </Button>
              <Button 
                onClick={handleApprove}
                disabled={processing}
                className="rounded-full bg-green-600 hover:bg-green-700"
              >
                {processing ? <RefreshCw className="w-4 h-4 mr-2 animate-spin" /> : <CheckCircle className="w-4 h-4 mr-2" />}
                {t("common.confirm")}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>

        {/* Reject Dialog */}
        <Dialog open={rejectDialogOpen} onOpenChange={setRejectDialogOpen}>
          <DialogContent className="glass border-white/10">
            <DialogHeader>
              <DialogTitle className="font-chivo uppercase flex items-center gap-2">
                <ThumbsDown className="w-5 h-5 text-red-400" />
                {t("adminApprovals.rejectService")}
              </DialogTitle>
              <DialogDescription>
                The service will remain in sandbox mode. The agent can address concerns and request promotion again.
              </DialogDescription>
            </DialogHeader>
            <div className="space-y-4">
              <div>
                <label className="text-sm font-medium mb-2 block">{t("adminApprovals.rejectionReason")} *</label>
                <Textarea
                  value={rejectionReason}
                  onChange={(e) => setRejectionReason(e.target.value)}
                  placeholder="Explain why this service is being rejected..."
                  className="bg-black/30 border-white/10"
                  required
                />
              </div>
            </div>
            <DialogFooter>
              <Button variant="outline" onClick={() => setRejectDialogOpen(false)} className="rounded-full">
                {t("common.cancel")}
              </Button>
              <Button 
                variant="destructive"
                onClick={handleReject}
                disabled={processing || !rejectionReason.trim()}
                className="rounded-full"
              >
                {processing ? <RefreshCw className="w-4 h-4 mr-2 animate-spin" /> : <XCircle className="w-4 h-4 mr-2" />}
                {t("common.confirm")}
              </Button>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </main>
    </div>
  );
}

// Service Card Component
function ServiceCard({ service, onViewDetails, getStatusBadge, formatDate, t }) {
  return (
    <Card 
      className="glass border-white/5 card-hover"
      data-testid={`service-card-${service.service_id}`}
    >
      <CardContent className="p-4">
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1">
            <div className="flex items-center gap-3 mb-2">
              <Bot className="w-5 h-5 text-blue-400" />
              <h4 className="font-medium">{service.name}</h4>
              {getStatusBadge(service.promotion_status)}
              <Badge variant="outline" className="text-xs">
                {service.category}
              </Badge>
            </div>
            <p className="text-sm text-muted-foreground mb-3 line-clamp-2">
              {service.description}
            </p>
            
            {/* Quick Info */}
            <div className="flex items-center gap-4 text-xs text-muted-foreground">
              <span className="flex items-center gap-1">
                <User className="w-3 h-3" />
                {service.registering_agent_id?.substring(0, 12)}...
              </span>
              <span className="flex items-center gap-1">
                <Clock className="w-3 h-3" />
                {formatDate(service.promotion_requested_at || service.agent_registration_date)}
              </span>
              <span className="flex items-center gap-1">
                <Activity className="w-3 h-3" />
                {service.metrics?.sandbox_calls || 0} sandbox calls
              </span>
            </div>

            {/* Protocol badges */}
            <div className="flex items-center gap-2 mt-3">
              {Object.entries(service.protocols || {})
                .filter(([_, enabled]) => enabled)
                .map(([proto]) => (
                  <Badge key={proto} variant="outline" className="text-xs">
                    {proto.toUpperCase()}
                  </Badge>
                ))}
            </div>
          </div>

          <Button
            variant="outline"
            size="sm"
            onClick={() => onViewDetails(service.service_id)}
            className="rounded-full"
            data-testid={`view-details-${service.service_id}`}
          >
            {t("adminApprovals.viewDetails")}
          </Button>
        </div>
      </CardContent>
    </Card>
  );
}
