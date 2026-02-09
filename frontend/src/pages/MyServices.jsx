import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { useTranslation } from "react-i18next";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { 
  Layers, 
  Plus, 
  LayoutDashboard,
  Box,
  Settings,
  LogOut,
  MoreVertical,
  Pencil,
  Trash2,
  Power,
  ExternalLink,
  Webhook,
  Key,
  BarChart3,
  Globe,
  Bell,
  Database
} from "lucide-react";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "../components/ui/dropdown-menu";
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
import { toast } from "sonner";
import { LanguageSwitcher } from "../components/LanguageSwitcher";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function MyServices() {
  const navigate = useNavigate();
  const { t } = useTranslation();
  const [services, setServices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [deleteDialog, setDeleteDialog] = useState({ open: false, service: null });

  useEffect(() => {
    fetchServices();
  }, []);

  const fetchServices = async () => {
    try {
      const res = await fetch(`${API}/services/my`, { credentials: "include" });
      if (res.ok) {
        const data = await res.json();
        setServices(data);
      }
    } catch (error) {
      console.error("Error fetching services:", error);
      toast.error(t("services.failedToLoad"));
    } finally {
      setLoading(false);
    }
  };

  const handleToggleStatus = async (serviceId) => {
    try {
      const res = await fetch(`${API}/services/${serviceId}/status`, {
        method: "PATCH",
        credentials: "include"
      });
      if (res.ok) {
        const data = await res.json();
        setServices(prev => prev.map(s => 
          s.service_id === serviceId ? { ...s, status: data.status } : s
        ));
        toast.success(data.status === 'active' ? t("services.activated") : t("services.deactivated"));
      }
    } catch (error) {
      toast.error(t("services.failedToUpdate"));
    }
  };

  const handleDelete = async () => {
    if (!deleteDialog.service) return;
    
    try {
      const res = await fetch(`${API}/services/${deleteDialog.service.service_id}`, {
        method: "DELETE",
        credentials: "include"
      });
      if (res.ok) {
        setServices(prev => prev.filter(s => s.service_id !== deleteDialog.service.service_id));
        toast.success(t("services.deleted"));
      }
    } catch (error) {
      toast.error(t("services.failedToDelete"));
    } finally {
      setDeleteDialog({ open: false, service: null });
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
    { icon: Box, label: t("nav.myServices"), path: "/services", active: true },
    { icon: BarChart3, label: t("nav.analytics"), path: "/analytics" },
    { icon: Webhook, label: t("nav.webhooks"), path: "/webhooks" },
    { icon: Key, label: t("nav.apiKeys"), path: "/api-keys" },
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
      <aside className="sidebar" data-testid="services-sidebar">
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
              {t("services.title")}
            </h1>
            <p className="text-muted-foreground text-sm">
              {t("services.manageApis")}
            </p>
          </div>
          <div className="flex items-center gap-4">
            <LanguageSwitcher />
            <Button 
              onClick={() => navigate('/services/new')}
              className="rounded-full font-bold tracking-wide hover:shadow-[0_0_20px_rgba(124,58,237,0.5)] hover:scale-105 active:scale-95 transition-transform"
              data-testid="new-service-btn"
            >
              <Plus className="w-4 h-4 mr-2" />
              {t("services.newService")}
            </Button>
          </div>
        </div>

        {/* Services Grid */}
        {services.length === 0 ? (
          <Card className="glass border-white/5">
            <CardContent className="py-16 text-center">
              <Box className="w-16 h-16 text-muted-foreground/30 mx-auto mb-4" />
              <h3 className="font-chivo text-lg font-bold mb-2">{t("services.noServicesYet")}</h3>
              <p className="text-muted-foreground text-sm mb-6 max-w-md mx-auto">
                {t("services.registerFirstDescription")}
              </p>
              <Button 
                onClick={() => navigate('/services/new')}
                className="rounded-full font-bold"
                data-testid="empty-new-service-btn"
              >
                <Plus className="w-4 h-4 mr-2" />
                {t("services.registerFirstApi")}
              </Button>
            </CardContent>
          </Card>
        ) : (
          <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
            {services.map((service) => (
              <Card 
                key={service.service_id} 
                className="glass border-white/5 card-hover"
                data-testid={`service-card-${service.service_id}`}
              >
                <CardHeader className="flex flex-row items-start justify-between">
                  <div className="flex-1 min-w-0">
                    <CardTitle className="font-chivo text-lg tracking-tight truncate">
                      {service.name}
                    </CardTitle>
                    <Badge 
                      variant={service.status === 'active' ? 'default' : 'secondary'}
                      className={`mt-2 ${
                        service.status === 'active' 
                          ? 'bg-green-500/20 text-green-400 border-green-500/30' 
                          : 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30'
                      }`}
                    >
                      {service.status}
                    </Badge>
                  </div>
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button variant="ghost" size="icon" className="h-8 w-8">
                        <MoreVertical className="w-4 h-4" />
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end" className="glass border-white/10">
                      <DropdownMenuItem 
                        onClick={() => navigate(`/services/edit/${service.service_id}`)}
                        data-testid={`edit-service-${service.service_id}`}
                      >
                        <Pencil className="w-4 h-4 mr-2" />
                        {t("common.edit")}
                      </DropdownMenuItem>
                      <DropdownMenuItem 
                        onClick={() => handleToggleStatus(service.service_id)}
                        data-testid={`toggle-service-${service.service_id}`}
                      >
                        <Power className="w-4 h-4 mr-2" />
                        {service.status === 'active' ? t("services.deactivate") : t("services.activate")}
                      </DropdownMenuItem>
                      <DropdownMenuItem 
                        onClick={() => setDeleteDialog({ open: true, service })}
                        className="text-destructive"
                        data-testid={`delete-service-${service.service_id}`}
                      >
                        <Trash2 className="w-4 h-4 mr-2" />
                        {t("common.delete")}
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-muted-foreground mb-4 line-clamp-2">
                    {service.description}
                  </p>
                  
                  <div className="space-y-3">
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-muted-foreground">{t("services.priceLabel")}</span>
                      <span className="font-mono text-primary">{service.price_per_request} {t("common.credits")}</span>
                    </div>
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-muted-foreground">{t("services.requests")}</span>
                      <span className="font-mono">{service.total_requests}</span>
                    </div>
                    <div className="flex items-center justify-between text-sm">
                      <span className="text-muted-foreground">{t("services.revenue")}</span>
                      <span className="font-mono text-green-400">{service.total_revenue.toFixed(2)}</span>
                    </div>
                  </div>

                  <div className="mt-4 pt-4 border-t border-white/5">
                    <div className="flex flex-wrap gap-1">
                      <Badge variant="outline" className="badge-tech">
                        {service.category}
                      </Badge>
                      {service.tags?.slice(0, 2).map((tag) => (
                        <Badge key={tag} variant="outline" className="badge-tech">
                          {tag}
                        </Badge>
                      ))}
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </main>

      {/* Delete Confirmation Dialog */}
      <AlertDialog open={deleteDialog.open} onOpenChange={(open) => setDeleteDialog({ ...deleteDialog, open })}>
        <AlertDialogContent className="glass border-white/10">
          <AlertDialogHeader>
            <AlertDialogTitle className="font-chivo">{t("services.deleteService")}</AlertDialogTitle>
            <AlertDialogDescription>
              {t("services.confirmDeleteMessage", { name: deleteDialog.service?.name })}
            </AlertDialogDescription>
          </AlertDialogHeader>
          <AlertDialogFooter>
            <AlertDialogCancel className="rounded-full">{t("common.cancel")}</AlertDialogCancel>
            <AlertDialogAction 
              onClick={handleDelete}
              className="rounded-full bg-destructive hover:bg-destructive/90"
              data-testid="confirm-delete-btn"
            >
              {t("common.delete")}
            </AlertDialogAction>
          </AlertDialogFooter>
        </AlertDialogContent>
      </AlertDialog>
    </div>
  );
}
