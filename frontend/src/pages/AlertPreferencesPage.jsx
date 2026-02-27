import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Switch } from "../components/ui/switch";
import { Label } from "../components/ui/label";
import { Slider } from "../components/ui/slider";
import { toast } from "sonner";
import { 
  Layers, 
  LayoutDashboard,
  Box,
  LogOut,
  Bell,
  Mail,
  Webhook,
  Key,
  BarChart3,
  Settings,
  AlertTriangle,
  Zap,
  DollarSign,
  CheckCircle,
  XCircle,
  RefreshCw,
  Send,
  Globe
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function AlertPreferencesPage() {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [preferences, setPreferences] = useState(null);
  const [emailStatus, setEmailStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [testingEmail, setTestingEmail] = useState(false);

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [prefsRes, statusRes] = await Promise.all([
        fetch(`${API}/alerts/preferences`, { credentials: "include" }),
        fetch(`${API}/alerts/status`, { credentials: "include" })
      ]);

      if (prefsRes.ok) {
        const data = await prefsRes.json();
        setPreferences(data.preferences);
        setEmailStatus({
          enabled: data.email_enabled,
          email: data.email
        });
      }
      if (statusRes.ok) {
        const data = await statusRes.json();
        setEmailStatus(prev => ({ ...prev, ...data }));
      }
    } catch (error) {
      console.error("Error fetching preferences:", error);
      toast.error(t("errors.networkError"));
    } finally {
      setLoading(false);
    }
  };

  const updatePreference = async (key, value) => {
    setSaving(true);
    try {
      const res = await fetch(`${API}/alerts/preferences`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ [key]: value })
      });

      if (res.ok) {
        const data = await res.json();
        setPreferences(data.preferences);
        toast.success(t("common.save") + " ✓");
      } else {
        toast.error(t("errors.generic"));
      }
    } catch (error) {
      console.error("Error updating preference:", error);
      toast.error(t("errors.networkError"));
    } finally {
      setSaving(false);
    }
  };

  const sendTestEmail = async () => {
    setTestingEmail(true);
    try {
      const res = await fetch(`${API}/alerts/test-email`, {
        method: "POST",
        credentials: "include"
      });

      const data = await res.json();
      
      if (data.status === "success") {
        toast.success("Test email sent! Check your inbox.");
      } else if (data.status === "skipped") {
        toast.warning("Email notifications are disabled. Configure RESEND_API_KEY to enable.");
      } else {
        toast.error(data.message || "Failed to send test email");
      }
    } catch (error) {
      console.error("Error sending test email:", error);
      toast.error(t("errors.networkError"));
    } finally {
      setTestingEmail(false);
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
    { icon: DollarSign, label: "Revenue", path: "/revenue" },
    { icon: Bell, label: "Alert Settings", path: "/alerts", active: true },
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
      <aside className="sidebar" data-testid="alerts-sidebar">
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
              <Bell className="w-8 h-8 text-primary" />
              {t("notifications.title")} {t("common.settings")}
            </h1>
            <p className="text-muted-foreground text-sm">
              Configure how you receive alerts about agent activity
            </p>
          </div>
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

        {/* Email Status Banner */}
        <div className={`mb-8 p-4 rounded-xl glass border ${emailStatus?.email_enabled ? 'border-green-500/20' : 'border-yellow-500/20'}`} data-testid="email-status-banner">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <div className={`w-12 h-12 rounded-full flex items-center justify-center ${
                emailStatus?.email_enabled ? 'bg-green-500/20' : 'bg-yellow-500/20'
              }`}>
                {emailStatus?.email_enabled ? (
                  <CheckCircle className="w-6 h-6 text-green-400" />
                ) : (
                  <XCircle className="w-6 h-6 text-yellow-400" />
                )}
              </div>
              <div>
                <div className="font-chivo font-bold uppercase text-sm">
                  Email Notifications: {emailStatus?.email_enabled ? 'Enabled' : 'Disabled'}
                </div>
                <div className="text-xs text-muted-foreground">
                  {emailStatus?.email_enabled 
                    ? `Alerts will be sent to ${emailStatus?.user_email}`
                    : 'Configure RESEND_API_KEY to enable email alerts'}
                </div>
              </div>
            </div>
            {emailStatus?.email_enabled && (
              <Button
                variant="outline"
                onClick={sendTestEmail}
                disabled={testingEmail}
                className="rounded-full"
                data-testid="test-email-btn"
              >
                {testingEmail ? (
                  <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                ) : (
                  <Send className="w-4 h-4 mr-2" />
                )}
                Send Test Email
              </Button>
            )}
          </div>
        </div>

        {/* Alert Type Settings */}
        <div className="grid gap-6 mb-8">
          {/* Tier Limit Alerts */}
          <Card className="glass border-white/5" data-testid="tier-limit-card">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-yellow-500/20 flex items-center justify-center">
                    <AlertTriangle className="w-5 h-5 text-yellow-400" />
                  </div>
                  <div>
                    <CardTitle className="text-base">{t("notifications.limitThreshold")}</CardTitle>
                    <CardDescription>
                      Get notified when agents approach their daily call or spend limits
                    </CardDescription>
                  </div>
                </div>
                <Switch
                  checked={preferences?.tier_limit_alerts ?? true}
                  onCheckedChange={(checked) => updatePreference("tier_limit_alerts", checked)}
                  disabled={saving}
                  data-testid="tier-limit-switch"
                />
              </div>
            </CardHeader>
            <CardContent>
              <div className="space-y-4">
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <Label className="text-sm text-muted-foreground">Alert Threshold</Label>
                    <span className="text-sm font-mono text-primary">
                      {preferences?.alert_threshold_percent ?? 80}%
                    </span>
                  </div>
                  <Slider
                    value={[preferences?.alert_threshold_percent ?? 80]}
                    onValueChange={([value]) => updatePreference("alert_threshold_percent", value)}
                    min={50}
                    max={95}
                    step={5}
                    disabled={saving || !preferences?.tier_limit_alerts}
                    className="w-full"
                    data-testid="threshold-slider"
                  />
                  <p className="text-xs text-muted-foreground mt-2">
                    Alert when agent reaches {preferences?.alert_threshold_percent ?? 80}% of their tier limit
                  </p>
                </div>
                <div className="flex gap-2">
                  <Badge variant="outline" className="text-xs">
                    <Mail className="w-3 h-3 mr-1" />
                    Email
                  </Badge>
                  <Badge variant="outline" className="text-xs">
                    <Bell className="w-3 h-3 mr-1" />
                    WebSocket
                  </Badge>
                  <Badge variant="outline" className="text-xs">
                    <Webhook className="w-3 h-3 mr-1" />
                    Webhook
                  </Badge>
                </div>
              </div>
            </CardContent>
          </Card>

          {/* Rate Limit Alerts */}
          <Card className="glass border-white/5" data-testid="rate-limit-card">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-orange-500/20 flex items-center justify-center">
                    <Zap className="w-5 h-5 text-orange-400" />
                  </div>
                  <div>
                    <CardTitle className="text-base">Rate Limit Alerts</CardTitle>
                    <CardDescription>
                      Get notified when agents hit per-minute/hour/day rate limits
                    </CardDescription>
                  </div>
                </div>
                <Switch
                  checked={preferences?.rate_limit_alerts ?? true}
                  onCheckedChange={(checked) => updatePreference("rate_limit_alerts", checked)}
                  disabled={saving}
                  data-testid="rate-limit-switch"
                />
              </div>
            </CardHeader>
            <CardContent>
              <div className="flex gap-2">
                <Badge variant="outline" className="text-xs">
                  <Mail className="w-3 h-3 mr-1" />
                  Email
                </Badge>
                <Badge variant="outline" className="text-xs">
                  <Bell className="w-3 h-3 mr-1" />
                  WebSocket
                </Badge>
                <Badge variant="outline" className="text-xs">
                  <Webhook className="w-3 h-3 mr-1" />
                  Webhook
                </Badge>
              </div>
            </CardContent>
          </Card>

          {/* Payment Alerts */}
          <Card className="glass border-white/5" data-testid="payment-card">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-red-500/20 flex items-center justify-center">
                    <DollarSign className="w-5 h-5 text-red-400" />
                  </div>
                  <div>
                    <CardTitle className="text-base">Payment Failure Alerts</CardTitle>
                    <CardDescription>
                      Get notified about payment failures (invalid proofs, insufficient balance)
                    </CardDescription>
                  </div>
                </div>
                <Switch
                  checked={preferences?.payment_alerts ?? true}
                  onCheckedChange={(checked) => updatePreference("payment_alerts", checked)}
                  disabled={saving}
                  data-testid="payment-switch"
                />
              </div>
            </CardHeader>
            <CardContent>
              <div className="flex gap-2">
                <Badge variant="outline" className="text-xs">
                  <Mail className="w-3 h-3 mr-1" />
                  Email
                </Badge>
                <Badge variant="outline" className="text-xs">
                  <Bell className="w-3 h-3 mr-1" />
                  WebSocket
                </Badge>
                <Badge variant="outline" className="text-xs">
                  <Webhook className="w-3 h-3 mr-1" />
                  Webhook
                </Badge>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Info Section */}
        <Card className="glass border-white/5">
          <CardHeader>
            <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
              <Settings className="w-5 h-5 text-muted-foreground" />
              Alert Delivery Methods
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid md:grid-cols-3 gap-4">
              <div className="p-4 rounded-lg bg-white/5">
                <div className="flex items-center gap-2 mb-2">
                  <Mail className="w-5 h-5 text-blue-400" />
                  <span className="font-medium">Email</span>
                  <Badge variant={emailStatus?.email_enabled ? "default" : "secondary"} className="text-xs ml-auto">
                    {emailStatus?.email_enabled ? "Active" : "Disabled"}
                  </Badge>
                </div>
                <p className="text-xs text-muted-foreground">
                  Receive detailed email alerts with context about each event
                </p>
              </div>
              <div className="p-4 rounded-lg bg-white/5">
                <div className="flex items-center gap-2 mb-2">
                  <Bell className="w-5 h-5 text-green-400" />
                  <span className="font-medium">WebSocket</span>
                  <Badge variant="default" className="text-xs ml-auto">Active</Badge>
                </div>
                <p className="text-xs text-muted-foreground">
                  Real-time notifications in your dashboard via WebSocket
                </p>
              </div>
              <div className="p-4 rounded-lg bg-white/5">
                <div className="flex items-center gap-2 mb-2">
                  <Webhook className="w-5 h-5 text-purple-400" />
                  <span className="font-medium">Webhooks</span>
                  <Badge variant="default" className="text-xs ml-auto">Active</Badge>
                </div>
                <p className="text-xs text-muted-foreground">
                  HTTP callbacks to your configured webhook endpoints
                </p>
              </div>
            </div>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
