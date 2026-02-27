import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Badge } from "../components/ui/badge";
import { Switch } from "../components/ui/switch";
import { 
  Layers, 
  LayoutDashboard,
  Box,
  Settings,
  LogOut,
  Webhook,
  Plus,
  Trash2,
  RefreshCw,
  Send,
  Eye,
  EyeOff,
  Copy,
  Check,
  ChevronDown,
  ChevronUp,
  Loader2,
  AlertCircle,
  Key,
  BarChart3,
  Globe,
  Bell,
  Database,
  DollarSign
} from "lucide-react";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "../components/ui/dialog";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
} from "../components/ui/alert-dialog";
import { Checkbox } from "../components/ui/checkbox";
import { toast } from "sonner";
import { LanguageSwitcher } from "../components/LanguageSwitcher";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const EVENT_DESCRIPTIONS = {
  "service.called": "Triggered when an agent calls your service",
  "payment.received": "Triggered when payment is processed",
  "service.status_changed": "Triggered when service status changes",
  "daily.summary": "Daily summary of usage and revenue"
};

export default function WebhooksPage() {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [webhooks, setWebhooks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [deleteDialog, setDeleteDialog] = useState({ open: false, webhook: null });
  const [expandedWebhook, setExpandedWebhook] = useState(null);
  const [deliveries, setDeliveries] = useState({});
  const [newWebhook, setNewWebhook] = useState({
    url: "",
    events: ["service.called", "payment.received"],
    is_active: true
  });
  const [creating, setCreating] = useState(false);
  const [testingId, setTestingId] = useState(null);
  const [copiedSecret, setCopiedSecret] = useState(null);
  const [visibleSecrets, setVisibleSecrets] = useState({});

  const availableEvents = Object.keys(EVENT_DESCRIPTIONS);

  useEffect(() => {
    fetchWebhooks();
  }, []);

  const fetchWebhooks = async () => {
    try {
      const res = await fetch(`${API}/webhooks/`, { credentials: "include" });
      if (res.ok) {
        const data = await res.json();
        setWebhooks(data.webhooks || []);
      }
    } catch (error) {
      toast.error("Failed to load webhooks");
    } finally {
      setLoading(false);
    }
  };

  const fetchDeliveries = async (webhookId) => {
    try {
      const res = await fetch(`${API}/webhooks/${webhookId}/deliveries?limit=10`, {
        credentials: "include"
      });
      if (res.ok) {
        const data = await res.json();
        setDeliveries(prev => ({ ...prev, [webhookId]: data }));
      }
    } catch (error) {
      console.error("Failed to fetch deliveries:", error);
    }
  };

  const handleCreate = async () => {
    if (!newWebhook.url.trim()) {
      toast.error("Please enter a webhook URL");
      return;
    }
    if (newWebhook.events.length === 0) {
      toast.error("Please select at least one event");
      return;
    }

    setCreating(true);
    try {
      const res = await fetch(`${API}/webhooks/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify(newWebhook)
      });

      if (res.ok) {
        const data = await res.json();
        toast.success("Webhook created!");
        setCreateDialogOpen(false);
        setNewWebhook({ url: "", events: ["service.called", "payment.received"], is_active: true });
        fetchWebhooks();
        
        // Show the secret to the user
        toast.info(`Your webhook secret: ${data.secret}`, { duration: 10000 });
      } else {
        const error = await res.json();
        toast.error(error.detail || "Failed to create webhook");
      }
    } catch (error) {
      toast.error("Failed to create webhook");
    } finally {
      setCreating(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteDialog.webhook) return;

    try {
      const res = await fetch(`${API}/webhooks/${deleteDialog.webhook.webhook_id}`, {
        method: "DELETE",
        credentials: "include"
      });

      if (res.ok) {
        toast.success("Webhook deleted");
        fetchWebhooks();
      } else {
        toast.error("Failed to delete webhook");
      }
    } catch (error) {
      toast.error("Failed to delete webhook");
    } finally {
      setDeleteDialog({ open: false, webhook: null });
    }
  };

  const handleToggleActive = async (webhook) => {
    try {
      const res = await fetch(`${API}/webhooks/${webhook.webhook_id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ is_active: !webhook.is_active })
      });

      if (res.ok) {
        toast.success(webhook.is_active ? "Webhook disabled" : "Webhook enabled");
        fetchWebhooks();
      }
    } catch (error) {
      toast.error("Failed to update webhook");
    }
  };

  const handleTest = async (webhookId) => {
    setTestingId(webhookId);
    try {
      const res = await fetch(`${API}/webhooks/${webhookId}/test`, {
        method: "POST",
        credentials: "include"
      });

      const data = await res.json();
      if (data.success) {
        toast.success("Test webhook sent successfully!");
      } else {
        toast.error("Test webhook failed");
      }
      
      // Refresh deliveries
      fetchDeliveries(webhookId);
    } catch (error) {
      toast.error("Failed to send test webhook");
    } finally {
      setTestingId(null);
    }
  };

  const handleRegenerateSecret = async (webhookId) => {
    try {
      const res = await fetch(`${API}/webhooks/${webhookId}/regenerate-secret`, {
        method: "POST",
        credentials: "include"
      });

      if (res.ok) {
        const data = await res.json();
        toast.success("Secret regenerated!");
        toast.info(`New secret: ${data.secret}`, { duration: 10000 });
        fetchWebhooks();
      }
    } catch (error) {
      toast.error("Failed to regenerate secret");
    }
  };

  const copyToClipboard = async (text, id) => {
    await navigator.clipboard.writeText(text);
    setCopiedSecret(id);
    setTimeout(() => setCopiedSecret(null), 2000);
  };

  const toggleExpand = (webhookId) => {
    if (expandedWebhook === webhookId) {
      setExpandedWebhook(null);
    } else {
      setExpandedWebhook(webhookId);
      if (!deliveries[webhookId]) {
        fetchDeliveries(webhookId);
      }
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
    { icon: Webhook, label: t("nav.webhooks"), path: "/webhooks", active: true },
    { icon: Key, label: t("nav.apiKeys"), path: "/api-keys" },
    { icon: DollarSign, label: "Revenue", path: "/revenue" },
    { icon: Database, label: t("nav.mcpRegistry"), path: "/mcp-registry" },
    { icon: Bell, label: t("nav.alertSettings"), path: "/alerts" },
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
      <aside className="sidebar" data-testid="webhooks-sidebar">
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
            <h1 className="font-chivo text-2xl font-bold tracking-tight uppercase">
              {t("webhooks.title")}
            </h1>
            <p className="text-muted-foreground text-sm">
              {t("webhooks.subtitle")}
            </p>
          </div>
          <div className="flex items-center gap-4">
            <LanguageSwitcher />
            <Button 
              onClick={() => setCreateDialogOpen(true)}
            className="rounded-full font-bold tracking-wide hover:shadow-[0_0_20px_rgba(124,58,237,0.5)] hover:scale-105 active:scale-95 transition-transform"
            data-testid="create-webhook-btn"
          >
            <Plus className="w-4 h-4 mr-2" />
            {t("webhooks.addWebhook")}
          </Button>
          </div>
        </div>

        {/* Webhooks List */}
        {webhooks.length === 0 ? (
          <Card className="glass border-white/5">
            <CardContent className="py-16 text-center">
              <Webhook className="w-16 h-16 text-muted-foreground/30 mx-auto mb-4" />
              <h3 className="font-chivo text-lg font-bold mb-2">{t("webhooks.noWebhooks")}</h3>
              <p className="text-muted-foreground text-sm mb-6 max-w-md mx-auto">
                {t("webhooks.noWebhooksDesc")}
              </p>
              <Button 
                onClick={() => setCreateDialogOpen(true)}
                className="rounded-full font-bold"
                data-testid="empty-create-webhook-btn"
              >
                <Plus className="w-4 h-4 mr-2" />
                {t("webhooks.createFirstWebhook")}
              </Button>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-4">
            {webhooks.map((webhook) => (
              <Card 
                key={webhook.webhook_id} 
                className="glass border-white/5"
                data-testid={`webhook-card-${webhook.webhook_id}`}
              >
                <CardContent className="p-6">
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-3 mb-2">
                        <code className="text-sm font-mono text-secondary truncate max-w-md">
                          {webhook.url}
                        </code>
                        <Badge 
                          variant={webhook.is_active ? "default" : "secondary"}
                          className={webhook.is_active 
                            ? "bg-green-500/20 text-green-400 border-green-500/30" 
                            : "bg-yellow-500/20 text-yellow-400 border-yellow-500/30"
                          }
                        >
                          {webhook.is_active ? "Active" : "Inactive"}
                        </Badge>
                      </div>
                      <div className="flex flex-wrap gap-1">
                        {webhook.events?.map((event) => (
                          <Badge key={event} variant="outline" className="badge-tech text-xs">
                            {event}
                          </Badge>
                        ))}
                      </div>
                    </div>
                    
                    <div className="flex items-center gap-2">
                      <Switch
                        checked={webhook.is_active}
                        onCheckedChange={() => handleToggleActive(webhook)}
                        data-testid={`toggle-webhook-${webhook.webhook_id}`}
                      />
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => handleTest(webhook.webhook_id)}
                        disabled={testingId === webhook.webhook_id}
                        data-testid={`test-webhook-${webhook.webhook_id}`}
                      >
                        {testingId === webhook.webhook_id ? (
                          <Loader2 className="w-4 h-4 animate-spin" />
                        ) : (
                          <Send className="w-4 h-4" />
                        )}
                      </Button>
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => setDeleteDialog({ open: true, webhook })}
                        className="text-destructive hover:text-destructive"
                        data-testid={`delete-webhook-${webhook.webhook_id}`}
                      >
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    </div>
                  </div>

                  {/* Secret Section */}
                  <div className="flex items-center gap-2 mb-4 p-3 rounded-lg bg-black/30">
                    <span className="text-xs text-muted-foreground">Secret:</span>
                    <code className="text-xs font-mono flex-1">
                      {visibleSecrets[webhook.webhook_id] 
                        ? webhook.secret 
                        : "••••••••••••••••"
                      }
                    </code>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-6 w-6"
                      onClick={() => setVisibleSecrets(prev => ({
                        ...prev,
                        [webhook.webhook_id]: !prev[webhook.webhook_id]
                      }))}
                    >
                      {visibleSecrets[webhook.webhook_id] ? (
                        <EyeOff className="w-3 h-3" />
                      ) : (
                        <Eye className="w-3 h-3" />
                      )}
                    </Button>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="h-6 w-6"
                      onClick={() => copyToClipboard(webhook.secret, webhook.webhook_id)}
                    >
                      {copiedSecret === webhook.webhook_id ? (
                        <Check className="w-3 h-3 text-green-400" />
                      ) : (
                        <Copy className="w-3 h-3" />
                      )}
                    </Button>
                    <Button
                      variant="ghost"
                      size="sm"
                      className="h-6 text-xs"
                      onClick={() => handleRegenerateSecret(webhook.webhook_id)}
                    >
                      <RefreshCw className="w-3 h-3 mr-1" />
                      Regenerate
                    </Button>
                  </div>

                  {/* Expand/Collapse Deliveries */}
                  <Button
                    variant="ghost"
                    size="sm"
                    className="w-full justify-between"
                    onClick={() => toggleExpand(webhook.webhook_id)}
                  >
                    <span className="text-xs text-muted-foreground">Recent Deliveries</span>
                    {expandedWebhook === webhook.webhook_id ? (
                      <ChevronUp className="w-4 h-4" />
                    ) : (
                      <ChevronDown className="w-4 h-4" />
                    )}
                  </Button>

                  {/* Deliveries */}
                  {expandedWebhook === webhook.webhook_id && (
                    <div className="mt-4 space-y-2">
                      {deliveries[webhook.webhook_id]?.length === 0 ? (
                        <p className="text-center text-muted-foreground text-sm py-4">
                          No deliveries yet
                        </p>
                      ) : (
                        deliveries[webhook.webhook_id]?.map((delivery) => (
                          <div
                            key={delivery.delivery_id}
                            className="p-3 rounded-lg bg-black/20 flex items-center justify-between"
                          >
                            <div className="flex items-center gap-3">
                              <div className={`w-2 h-2 rounded-full ${
                                delivery.status === 'success' ? 'bg-green-400' :
                                delivery.status === 'pending' ? 'bg-yellow-400' : 'bg-red-400'
                              }`} />
                              <Badge variant="outline" className="badge-tech text-xs">
                                {delivery.event_type}
                              </Badge>
                              <span className="text-xs text-muted-foreground">
                                {delivery.response_code && `HTTP ${delivery.response_code}`}
                              </span>
                            </div>
                            <span className="text-xs text-muted-foreground">
                              {new Date(delivery.created_at).toLocaleString()}
                            </span>
                          </div>
                        ))
                      )}
                    </div>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        )}

        {/* Info Card */}
        <Card className="glass border-white/5 mt-8" data-testid="webhook-info-card">
          <CardHeader>
            <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
              <AlertCircle className="w-5 h-5 text-secondary" />
              Webhook Integration
            </CardTitle>
            <CardDescription>
              How to verify webhook signatures in your application
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="code-block text-xs overflow-x-auto">
              <pre>{`// Verify webhook signature
const crypto = require('crypto');

function verifyWebhook(payload, signature, secret) {
  const expectedSig = crypto
    .createHmac('sha256', secret)
    .update(payload)
    .digest('hex');
  return signature === expectedSig;
}

// In your webhook handler
app.post('/webhook', (req, res) => {
  const signature = req.headers['x-webhook-signature'];
  const event = req.headers['x-webhook-event'];
  
  if (!verifyWebhook(JSON.stringify(req.body), signature, SECRET)) {
    return res.status(401).send('Invalid signature');
  }
  
  // Process the webhook
  console.log('Event:', event, 'Data:', req.body.data);
  res.status(200).send('OK');
});`}</pre>
            </div>
          </CardContent>
        </Card>
      </main>

      {/* Create Webhook Dialog */}
      <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
        <DialogContent className="glass border-white/10">
          <DialogHeader>
            <DialogTitle className="font-chivo">Create Webhook</DialogTitle>
            <DialogDescription>
              Add a new webhook endpoint to receive notifications
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="webhook-url">Webhook URL</Label>
              <Input
                id="webhook-url"
                type="url"
                placeholder="https://your-server.com/webhook"
                value={newWebhook.url}
                onChange={(e) => setNewWebhook({ ...newWebhook, url: e.target.value })}
                className="font-mono text-sm bg-black/30 border-white/10"
                data-testid="webhook-url-input"
              />
            </div>

            <div className="space-y-2">
              <Label>Events to subscribe</Label>
              <div className="space-y-2">
                {availableEvents.map((event) => (
                  <div key={event} className="flex items-center space-x-3">
                    <Checkbox
                      id={`event-${event}`}
                      checked={newWebhook.events.includes(event)}
                      onCheckedChange={(checked) => {
                        if (checked) {
                          setNewWebhook({
                            ...newWebhook,
                            events: [...newWebhook.events, event]
                          });
                        } else {
                          setNewWebhook({
                            ...newWebhook,
                            events: newWebhook.events.filter(e => e !== event)
                          });
                        }
                      }}
                      data-testid={`event-checkbox-${event}`}
                    />
                    <div className="flex-1">
                      <label htmlFor={`event-${event}`} className="text-sm font-medium cursor-pointer">
                        {event}
                      </label>
                      <p className="text-xs text-muted-foreground">
                        {EVENT_DESCRIPTIONS[event]}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <DialogFooter>
            <Button variant="outline" onClick={() => setCreateDialogOpen(false)} className="rounded-full">
              Cancel
            </Button>
            <Button 
              onClick={handleCreate}
              disabled={creating}
              className="rounded-full"
              data-testid="confirm-create-webhook-btn"
            >
              {creating ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : null}
              Create Webhook
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete Confirmation Dialog */}
      <AlertDialog open={deleteDialog.open} onOpenChange={(open) => setDeleteDialog({ ...deleteDialog, open })}>
        <AlertDialogContent className="glass border-white/10">
          <AlertDialogHeader>
            <AlertDialogTitle className="font-chivo">Delete Webhook</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to delete this webhook? You will no longer receive notifications at this URL.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel className="rounded-full">Cancel</AlertDialogCancel>
            <AlertDialogAction 
              onClick={handleDelete}
              className="rounded-full bg-destructive hover:bg-destructive/90"
              data-testid="confirm-delete-webhook-btn"
            >
              Delete
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
