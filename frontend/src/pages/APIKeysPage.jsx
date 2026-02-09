import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Badge } from "../components/ui/badge";
import { 
  Layers, 
  LayoutDashboard,
  Box,
  Settings,
  LogOut,
  Webhook,
  Key,
  Plus,
  Copy,
  Check,
  Power,
  Trash2,
  Shield,
  BarChart3,
  Globe,
  Bell,
  Database,
  Eye,
  EyeOff,
  Loader2,
  AlertCircle,
  Activity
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

const SCOPE_DESCRIPTIONS = {
  "read": "Read access to tool registry and service information",
  "execute": "Execute tools and make API calls",
  "manage": "Manage agent settings, balance, and API keys"
};

export default function APIKeysPage() {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [apiKeys, setApiKeys] = useState([]);
  const [loading, setLoading] = useState(true);
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [deleteDialog, setDeleteDialog] = useState({ open: false, key: null });
  const [newKeyDialog, setNewKeyDialog] = useState({ open: false, key: null });
  const [newKey, setNewKey] = useState({
    name: "",
    scopes: ["read", "execute"]
  });
  const [creating, setCreating] = useState(false);
  const [copiedId, setCopiedId] = useState(null);
  const [user, setUser] = useState(null);

  const availableScopes = Object.keys(SCOPE_DESCRIPTIONS);

  useEffect(() => {
    fetchUser();
  }, []);

  useEffect(() => {
    if (user) {
      fetchAPIKeys();
    }
  }, [user]);

  const fetchUser = async () => {
    try {
      const res = await fetch(`${API}/auth/me`, { credentials: "include" });
      if (res.ok) {
        const userData = await res.json();
        setUser(userData);
      }
    } catch (error) {
      console.error("Failed to fetch user:", error);
    }
  };

  const fetchAPIKeys = async () => {
    try {
      const agentId = `agent_${user.user_id}`;
      const res = await fetch(`${API}/apikeys/?agent_id=${agentId}`, { credentials: "include" });
      if (res.ok) {
        const data = await res.json();
        setApiKeys(data);
      }
    } catch (error) {
      toast.error("Failed to load API keys");
    } finally {
      setLoading(false);
    }
  };

  const handleCreate = async () => {
    if (!newKey.name.trim()) {
      toast.error("Please enter a name for the API key");
      return;
    }
    if (newKey.scopes.length === 0) {
      toast.error("Please select at least one scope");
      return;
    }

    setCreating(true);
    try {
      const agentId = `agent_${user.user_id}`;
      const res = await fetch(`${API}/apikeys/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          ...newKey,
          agent_id: agentId
        })
      });

      if (res.ok) {
        const data = await res.json();
        setCreateDialogOpen(false);
        setNewKey({ name: "", scopes: ["read", "execute"] });
        
        // Show the new key in a dialog
        setNewKeyDialog({ open: true, key: data.key });
        
        fetchAPIKeys();
      } else {
        const error = await res.json();
        toast.error(error.detail || "Failed to create API key");
      }
    } catch (error) {
      toast.error("Failed to create API key");
    } finally {
      setCreating(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteDialog.key) return;

    try {
      const res = await fetch(`${API}/apikeys/${deleteDialog.key.key_id}`, {
        method: "DELETE",
        credentials: "include"
      });

      if (res.ok) {
        toast.success("API key revoked");
        fetchAPIKeys();
      } else {
        toast.error("Failed to revoke API key");
      }
    } catch (error) {
      toast.error("Failed to revoke API key");
    } finally {
      setDeleteDialog({ open: false, key: null });
    }
  };

  const handleToggleActive = async (key, activate) => {
    try {
      const endpoint = activate ? "activate" : "deactivate";
      const res = await fetch(`${API}/apikeys/${key.key_id}/${endpoint}`, {
        method: "PATCH",
        credentials: "include"
      });

      if (res.ok) {
        toast.success(activate ? t("apiKeys.keyActivated") : t("apiKeys.keyDeactivated"));
        fetchAPIKeys();
      }
    } catch (error) {
      toast.error(t("errors.networkError"));
    }
  };

  const copyToClipboard = async (text, id) => {
    await navigator.clipboard.writeText(text);
    setCopiedId(id);
    toast.success("Copied to clipboard");
    setTimeout(() => setCopiedId(null), 2000);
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
    { icon: Key, label: t("nav.apiKeys"), path: "/api-keys", active: true },
    { icon: Globe, label: t("nav.x402Ecosystem"), path: "/x402" },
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
      <aside className="sidebar" data-testid="apikeys-sidebar">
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
              {t("apiKeys.title")}
            </h1>
            <p className="text-muted-foreground text-sm">
              {t("apiKeys.subtitle")}
            </p>
          </div>
          <div className="flex items-center gap-4">
            <LanguageSwitcher />
            <Button 
              onClick={() => setCreateDialogOpen(true)}
              className="rounded-full font-bold tracking-wide hover:shadow-[0_0_20px_rgba(124,58,237,0.5)] hover:scale-105 active:scale-95 transition-transform"
              data-testid="create-apikey-btn"
            >
              <Plus className="w-4 h-4 mr-2" />
              {t("apiKeys.createKey")}
            </Button>
          </div>
        </div>

        {/* API Keys List */}
        {apiKeys.length === 0 ? (
          <Card className="glass border-white/5">
            <CardContent className="py-16 text-center">
              <Key className="w-16 h-16 text-muted-foreground/30 mx-auto mb-4" />
              <h3 className="font-chivo text-lg font-bold mb-2">{t("apiKeys.noKeys")}</h3>
              <p className="text-muted-foreground text-sm mb-6 max-w-md mx-auto">
                {t("apiKeys.noKeysDesc")}
              </p>
              <Button 
                onClick={() => setCreateDialogOpen(true)}
                className="rounded-full font-bold"
                data-testid="empty-create-apikey-btn"
              >
                <Plus className="w-4 h-4 mr-2" />
                {t("apiKeys.createFirstKey")}
              </Button>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-4">
            {apiKeys.map((key) => (
              <Card 
                key={key.key_id} 
                className="glass border-white/5"
                data-testid={`apikey-card-${key.key_id}`}
              >
                <CardContent className="p-6">
                  <div className="flex items-start justify-between mb-4">
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-3 mb-2">
                        <h3 className="font-chivo font-bold">{key.name}</h3>
                        <Badge 
                          variant={key.is_active ? "default" : "secondary"}
                          className={key.is_active 
                            ? "bg-green-500/20 text-green-400 border-green-500/30" 
                            : "bg-yellow-500/20 text-yellow-400 border-yellow-500/30"
                          }
                        >
                          {key.is_active ? "Active" : "Inactive"}
                        </Badge>
                      </div>
                      <div className="flex items-center gap-2 mb-3">
                        <code className="text-sm font-mono text-muted-foreground bg-black/30 px-2 py-1 rounded">
                          {key.key_prefix}••••••••••••
                        </code>
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-6 w-6"
                          onClick={() => copyToClipboard(key.key_prefix, key.key_id)}
                        >
                          {copiedId === key.key_id ? (
                            <Check className="w-3 h-3 text-green-400" />
                          ) : (
                            <Copy className="w-3 h-3" />
                          )}
                        </Button>
                      </div>
                      <div className="flex flex-wrap gap-1">
                        {key.scopes?.map((scope) => (
                          <Badge key={scope} variant="outline" className="badge-tech text-xs">
                            <Shield className="w-3 h-3 mr-1" />
                            {scope}
                          </Badge>
                        ))}
                      </div>
                    </div>
                    
                    <div className="flex items-center gap-2">
                      {key.is_active ? (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => handleToggleActive(key, false)}
                          className="text-yellow-400 border-yellow-500/30"
                        >
                          Deactivate
                        </Button>
                      ) : (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => handleToggleActive(key, true)}
                          className="text-green-400 border-green-500/30"
                        >
                          Activate
                        </Button>
                      )}
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => setDeleteDialog({ open: true, key })}
                        className="text-destructive hover:text-destructive"
                        data-testid={`delete-apikey-${key.key_id}`}
                      >
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    </div>
                  </div>

                  {/* Stats */}
                  <div className="grid grid-cols-3 gap-4 p-3 rounded-lg bg-black/30">
                    <div>
                      <div className="text-xs text-muted-foreground">Requests</div>
                      <div className="font-mono font-bold">{key.requests_count || 0}</div>
                    </div>
                    <div>
                      <div className="text-xs text-muted-foreground">Created</div>
                      <div className="text-sm">{new Date(key.created_at).toLocaleDateString()}</div>
                    </div>
                    <div>
                      <div className="text-xs text-muted-foreground">Last Used</div>
                      <div className="text-sm">
                        {key.last_used_at 
                          ? new Date(key.last_used_at).toLocaleDateString()
                          : "Never"
                        }
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}

        {/* Usage Info Card */}
        <Card className="glass border-white/5 mt-8" data-testid="apikey-info-card">
          <CardHeader>
            <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
              <AlertCircle className="w-5 h-5 text-secondary" />
              Using API Keys
            </CardTitle>
            <CardDescription>
              How to authenticate requests with your API key
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="code-block text-xs overflow-x-auto">
              <pre>{`# Using X-API-Key header
curl -X POST "${BACKEND_URL}/api/mcp/execute" \\
  -H "X-API-Key: nxs_your_api_key_here" \\
  -H "Content-Type: application/json" \\
  -d '{"tool_name": "weather_api", "parameters": {"city": "NYC"}, ...}'

# Or using Authorization header
curl -X GET "${BACKEND_URL}/api/agent/discover" \\
  -H "Authorization: Bearer nxs_your_api_key_here"

# Rate limits are applied per API key per service
# Default limits: 60/min, 1000/hour, 10000/day`}</pre>
            </div>
          </CardContent>
        </Card>
      </main>

      {/* Create API Key Dialog */}
      <Dialog open={createDialogOpen} onOpenChange={setCreateDialogOpen}>
        <DialogContent className="glass border-white/10">
          <DialogHeader>
            <DialogTitle className="font-chivo">Create API Key</DialogTitle>
            <DialogDescription>
              Create a new API key for programmatic access
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4 py-4">
            <div className="space-y-2">
              <Label htmlFor="key-name">Key Name</Label>
              <Input
                id="key-name"
                placeholder="e.g., Production Key, Testing Key"
                value={newKey.name}
                onChange={(e) => setNewKey({ ...newKey, name: e.target.value })}
                className="bg-black/30 border-white/10"
                data-testid="apikey-name-input"
              />
            </div>

            <div className="space-y-2">
              <Label>Scopes (Permissions)</Label>
              <div className="space-y-2">
                {availableScopes.map((scope) => (
                  <div key={scope} className="flex items-center space-x-3">
                    <Checkbox
                      id={`scope-${scope}`}
                      checked={newKey.scopes.includes(scope)}
                      onCheckedChange={(checked) => {
                        if (checked) {
                          setNewKey({
                            ...newKey,
                            scopes: [...newKey.scopes, scope]
                          });
                        } else {
                          setNewKey({
                            ...newKey,
                            scopes: newKey.scopes.filter(s => s !== scope)
                          });
                        }
                      }}
                      data-testid={`scope-checkbox-${scope}`}
                    />
                    <div className="flex-1">
                      <label htmlFor={`scope-${scope}`} className="text-sm font-medium cursor-pointer">
                        {scope}
                      </label>
                      <p className="text-xs text-muted-foreground">
                        {SCOPE_DESCRIPTIONS[scope]}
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
              data-testid="confirm-create-apikey-btn"
            >
              {creating ? <Loader2 className="w-4 h-4 mr-2 animate-spin" /> : null}
              Create Key
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* New Key Created Dialog */}
      <Dialog open={newKeyDialog.open} onOpenChange={(open) => setNewKeyDialog({ ...newKeyDialog, open })}>
        <DialogContent className="glass border-white/10">
          <DialogHeader>
            <DialogTitle className="font-chivo text-green-400">API Key Created!</DialogTitle>
            <DialogDescription>
              Save this key now - it won't be shown again.
            </DialogDescription>
          </DialogHeader>

          <div className="py-4">
            <div className="p-4 rounded-lg bg-black/50 border border-green-500/30">
              <div className="flex items-center justify-between">
                <code className="text-sm font-mono text-green-400 break-all">
                  {newKeyDialog.key}
                </code>
                <Button
                  variant="ghost"
                  size="icon"
                  onClick={() => copyToClipboard(newKeyDialog.key, "new-key")}
                >
                  {copiedId === "new-key" ? (
                    <Check className="w-4 h-4 text-green-400" />
                  ) : (
                    <Copy className="w-4 h-4" />
                  )}
                </Button>
              </div>
            </div>
            <p className="text-xs text-destructive mt-3">
              Warning: This is the only time you'll see this key. Store it securely!
            </p>
          </div>

          <DialogFooter>
            <Button 
              onClick={() => setNewKeyDialog({ open: false, key: null })}
              className="rounded-full"
            >
              I've Saved My Key
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>

      {/* Delete Confirmation Dialog */}
      <AlertDialog open={deleteDialog.open} onOpenChange={(open) => setDeleteDialog({ ...deleteDialog, open })}>
        <AlertDialogContent className="glass border-white/10">
          <AlertDialogHeader>
            <AlertDialogTitle className="font-chivo">Revoke API Key</AlertDialogTitle>
            <AlertDialogDescription>
              Are you sure you want to revoke "{deleteDialog.key?.name}"? This action cannot be undone and any applications using this key will stop working.
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel className="rounded-full">Cancel</AlertDialogCancel>
            <AlertDialogAction 
              onClick={handleDelete}
              className="rounded-full bg-destructive hover:bg-destructive/90"
              data-testid="confirm-delete-apikey-btn"
            >
              Revoke Key
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
