import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Badge } from "../components/ui/badge";
import { Input } from "../components/ui/input";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from "../components/ui/dialog";
import { toast } from "sonner";
import { 
  ArrowLeft, Percent, Clock, Zap, Tag, Sparkles, 
  Timer, TrendingUp, DollarSign, Plus, Search
} from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function PromotionsPage() {
  const navigate = useNavigate();
  const [promotions, setPromotions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [user, setUser] = useState(null);
  const [userServices, setUserServices] = useState([]);
  const [showCreateDialog, setShowCreateDialog] = useState(false);
  const [activeOnly, setActiveOnly] = useState(true);
  const [searchTerm, setSearchTerm] = useState("");
  
  const [newPromo, setNewPromo] = useState({
    service_id: "",
    title: "Limited Time Offer",
    description: "",
    discount_percent: 20,
    duration_hours: 2,
    promo_type: "happy_hour"
  });

  useEffect(() => {
    fetchUser();
    fetchPromotions();
  }, [activeOnly]);

  const fetchUser = async () => {
    try {
      const res = await fetch(`${API}/auth/me`, { credentials: "include" });
      if (res.ok) {
        const data = await res.json();
        setUser(data.user);
        fetchUserServices(data.user.user_id);
      }
    } catch (error) {
      console.error("Error fetching user:", error);
    }
  };

  const fetchUserServices = async (userId) => {
    try {
      const res = await fetch(`${API}/services/provider/${userId}`, { credentials: "include" });
      if (res.ok) {
        const data = await res.json();
        setUserServices(data.services || []);
      }
    } catch (error) {
      console.error("Error fetching user services:", error);
    }
  };

  const fetchPromotions = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API}/advanced/promotions?active_only=${activeOnly}`);
      const data = await res.json();
      setPromotions(data.promotions || []);
    } catch (error) {
      console.error("Error fetching promotions:", error);
      toast.error("Failed to load promotions");
    }
    setLoading(false);
  };

  const createPromotion = async () => {
    if (!user) {
      toast.error("Please sign in to create a promotion");
      return;
    }

    if (!newPromo.service_id) {
      toast.error("Please select a service");
      return;
    }

    try {
      const res = await fetch(`${API}/advanced/promotions`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify(newPromo)
      });

      if (!res.ok) {
        const error = await res.json();
        throw new Error(error.detail || "Failed to create promotion");
      }

      const data = await res.json();
      toast.success(`Promotion created! ${data.discount_percent}% off until ${new Date(data.end_time).toLocaleTimeString()}`);
      setShowCreateDialog(false);
      setNewPromo({
        service_id: "",
        title: "Limited Time Offer",
        description: "",
        discount_percent: 20,
        duration_hours: 2,
        promo_type: "happy_hour"
      });
      fetchPromotions();
    } catch (error) {
      toast.error(error.message);
    }
  };

  const applyPromotion = async (promoId) => {
    if (!user) {
      toast.error("Please sign in to use a promotion");
      return;
    }

    try {
      const res = await fetch(`${API}/advanced/promotions/${promoId}/use`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include"
      });

      if (!res.ok) {
        const error = await res.json();
        throw new Error(error.detail || "Failed to apply promotion");
      }

      const data = await res.json();
      toast.success(`Promotion applied! You saved ${data.savings} credits`);
    } catch (error) {
      toast.error(error.message);
    }
  };

  const cancelPromotion = async (promoId) => {
    if (!window.confirm("Are you sure you want to cancel this promotion?")) return;

    try {
      const res = await fetch(`${API}/advanced/promotions/${promoId}`, {
        method: "DELETE",
        credentials: "include"
      });

      if (!res.ok) {
        const error = await res.json();
        throw new Error(error.detail || "Failed to cancel promotion");
      }

      toast.success("Promotion cancelled");
      fetchPromotions();
    } catch (error) {
      toast.error(error.message);
    }
  };

  const getTimeRemaining = (endTime) => {
    const end = new Date(endTime);
    const now = new Date();
    const diff = end - now;
    
    if (diff <= 0) return "Expired";
    
    const hours = Math.floor(diff / (1000 * 60 * 60));
    const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
    
    if (hours > 0) return `${hours}h ${minutes}m left`;
    return `${minutes}m left`;
  };

  const isActiveNow = (promo) => {
    const now = new Date().toISOString();
    return promo.status === "active" && promo.start_time <= now && promo.end_time >= now;
  };

  const getPromoTypeIcon = (type) => {
    const icons = {
      happy_hour: <Clock className="w-4 h-4" />,
      flash_sale: <Zap className="w-4 h-4" />,
      weekend_special: <Sparkles className="w-4 h-4" />
    };
    return icons[type] || <Tag className="w-4 h-4" />;
  };

  const getPromoTypeColor = (type) => {
    const colors = {
      happy_hour: "bg-blue-500/20 text-blue-300 border-blue-500/30",
      flash_sale: "bg-amber-500/20 text-amber-300 border-amber-500/30",
      weekend_special: "bg-purple-500/20 text-purple-300 border-purple-500/30"
    };
    return colors[type] || "bg-slate-500/20 text-slate-300 border-slate-500/30";
  };

  const filteredPromotions = promotions.filter(p => 
    p.service_name?.toLowerCase().includes(searchTerm.toLowerCase()) ||
    p.title?.toLowerCase().includes(searchTerm.toLowerCase())
  );

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950">
      {/* Header */}
      <header className="border-b border-slate-800/50 bg-slate-950/80 backdrop-blur-xl sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <Button variant="ghost" size="icon" onClick={() => navigate("/registry")} data-testid="back-btn">
                <ArrowLeft className="w-5 h-5" />
              </Button>
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-xl bg-gradient-to-br from-purple-500/20 to-pink-500/20 border border-purple-500/30">
                  <Percent className="w-6 h-6 text-purple-400" />
                </div>
                <div>
                  <h1 className="text-xl font-bold text-white">Promotions</h1>
                  <p className="text-sm text-slate-400">Time-limited deals and happy hours</p>
                </div>
              </div>
            </div>
            {user && userServices.length > 0 && (
              <Button 
                onClick={() => setShowCreateDialog(true)}
                className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-500 hover:to-pink-500"
                data-testid="create-promo-btn"
              >
                <Plus className="w-4 h-4 mr-2" />
                Create Promotion
              </Button>
            )}
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8">
        {/* Stats */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
          <Card className="bg-gradient-to-br from-purple-900/30 to-purple-800/20 border-purple-500/30">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-purple-500/20">
                  <Zap className="w-5 h-5 text-purple-400" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-white">{promotions.filter(isActiveNow).length}</p>
                  <p className="text-sm text-slate-400">Active Now</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="bg-slate-900/50 border-slate-800/50">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-green-500/20">
                  <Percent className="w-5 h-5 text-green-400" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-white">
                    {Math.max(...promotions.map(p => p.discount_percent || 0), 0)}%
                  </p>
                  <p className="text-sm text-slate-400">Best Discount</p>
                </div>
              </div>
            </CardContent>
          </Card>
          <Card className="bg-slate-900/50 border-slate-800/50">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-blue-500/20">
                  <TrendingUp className="w-5 h-5 text-blue-400" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-white">
                    {promotions.reduce((sum, p) => sum + (p.current_uses || 0), 0)}
                  </p>
                  <p className="text-sm text-slate-400">Total Uses</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Filters */}
        <div className="flex flex-col md:flex-row gap-4 mb-6">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
            <Input
              placeholder="Search promotions..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="pl-10 bg-slate-900/50 border-slate-700"
              data-testid="promo-search"
            />
          </div>
          <div className="flex gap-2">
            <Button
              variant={activeOnly ? "default" : "outline"}
              size="sm"
              onClick={() => setActiveOnly(true)}
              className={activeOnly ? "bg-purple-600 hover:bg-purple-500" : "border-slate-700"}
              data-testid="filter-active"
            >
              Active Only
            </Button>
            <Button
              variant={!activeOnly ? "default" : "outline"}
              size="sm"
              onClick={() => setActiveOnly(false)}
              className={!activeOnly ? "bg-purple-600 hover:bg-purple-500" : "border-slate-700"}
              data-testid="filter-all"
            >
              All Promotions
            </Button>
          </div>
        </div>

        {/* Promotions Grid */}
        {loading ? (
          <div className="flex items-center justify-center py-20">
            <div className="w-8 h-8 border-2 border-purple-500 border-t-transparent rounded-full animate-spin" />
          </div>
        ) : filteredPromotions.length === 0 ? (
          <Card className="bg-slate-900/50 border-slate-800/50">
            <CardContent className="py-16 text-center">
              <Percent className="w-12 h-12 text-slate-600 mx-auto mb-4" />
              <h3 className="text-lg font-semibold text-white mb-2">No Promotions Found</h3>
              <p className="text-slate-400 mb-6">
                {activeOnly 
                  ? "There are no active promotions at the moment." 
                  : "No promotions match your search."}
              </p>
              {user && userServices.length > 0 && (
                <Button 
                  onClick={() => setShowCreateDialog(true)}
                  className="bg-purple-600 hover:bg-purple-500"
                >
                  <Plus className="w-4 h-4 mr-2" />
                  Create First Promotion
                </Button>
              )}
            </CardContent>
          </Card>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {filteredPromotions.map((promo) => {
              const active = isActiveNow(promo);
              return (
                <Card 
                  key={promo.promo_id} 
                  className={`border transition-all group ${
                    active 
                      ? "bg-gradient-to-br from-purple-900/30 to-pink-900/20 border-purple-500/40 shadow-lg shadow-purple-500/10" 
                      : "bg-slate-900/50 border-slate-800/50"
                  }`}
                  data-testid={`promo-card-${promo.promo_id}`}
                >
                  <CardHeader className="pb-3">
                    <div className="flex items-start justify-between gap-2">
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          <Badge className={getPromoTypeColor(promo.promo_type)}>
                            {getPromoTypeIcon(promo.promo_type)}
                            <span className="ml-1">{promo.promo_type?.replace("_", " ")}</span>
                          </Badge>
                        </div>
                        <CardTitle className="text-lg text-white line-clamp-1">
                          {promo.service_name}
                        </CardTitle>
                        <CardDescription className="text-slate-400 text-sm">
                          {promo.title}
                        </CardDescription>
                      </div>
                      <div className="text-right">
                        <div className="text-3xl font-bold text-purple-400">
                          {promo.discount_percent}%
                        </div>
                        <div className="text-xs text-slate-400">OFF</div>
                      </div>
                    </div>
                  </CardHeader>
                  <CardContent>
                    {promo.description && (
                      <p className="text-slate-300 text-sm mb-4 line-clamp-2">{promo.description}</p>
                    )}

                    <div className="flex items-center justify-between mb-4">
                      <div className="flex items-center gap-2">
                        <DollarSign className="w-4 h-4 text-slate-400" />
                        <span className="text-slate-400 line-through">{promo.original_price}</span>
                        <span className="text-green-400 font-semibold">{promo.promo_price}</span>
                      </div>
                      <div className="flex items-center gap-1 text-sm">
                        <Timer className={`w-4 h-4 ${active ? "text-purple-400" : "text-slate-500"}`} />
                        <span className={active ? "text-purple-300" : "text-slate-500"}>
                          {getTimeRemaining(promo.end_time)}
                        </span>
                      </div>
                    </div>

                    {promo.max_uses && (
                      <div className="mb-4">
                        <div className="flex justify-between text-xs text-slate-400 mb-1">
                          <span>Uses</span>
                          <span>{promo.current_uses || 0} / {promo.max_uses}</span>
                        </div>
                        <div className="h-1.5 bg-slate-800 rounded-full overflow-hidden">
                          <div 
                            className="h-full bg-gradient-to-r from-purple-500 to-pink-500 rounded-full transition-all"
                            style={{ width: `${((promo.current_uses || 0) / promo.max_uses) * 100}%` }}
                          />
                        </div>
                      </div>
                    )}

                    <div className="flex gap-2">
                      {active && (
                        <Button 
                          className="flex-1 bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-500 hover:to-pink-500"
                          onClick={() => applyPromotion(promo.promo_id)}
                          data-testid={`use-promo-${promo.promo_id}`}
                        >
                          <Zap className="w-4 h-4 mr-1" />
                          Use Now
                        </Button>
                      )}
                      {user && promo.provider_id === user.user_id && promo.status === "active" && (
                        <Button 
                          variant="outline"
                          size="sm"
                          className="border-red-500/30 text-red-400 hover:bg-red-500/10"
                          onClick={() => cancelPromotion(promo.promo_id)}
                          data-testid={`cancel-promo-${promo.promo_id}`}
                        >
                          Cancel
                        </Button>
                      )}
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        )}
      </main>

      {/* Create Promotion Dialog */}
      <Dialog open={showCreateDialog} onOpenChange={setShowCreateDialog}>
        <DialogContent className="bg-slate-900 border-slate-800 max-w-lg">
          <DialogHeader>
            <DialogTitle className="text-white">Create Promotion</DialogTitle>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div>
              <label className="text-sm text-slate-400 mb-1 block">Service</label>
              <select
                value={newPromo.service_id}
                onChange={(e) => setNewPromo({...newPromo, service_id: e.target.value})}
                className="w-full h-10 px-3 rounded-md bg-slate-800 border border-slate-700 text-white"
                data-testid="promo-service-select"
              >
                <option value="">Select a service</option>
                {userServices.map((service) => (
                  <option key={service.service_id} value={service.service_id}>
                    {service.name} ({service.price_per_request} credits/req)
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-sm text-slate-400 mb-1 block">Promotion Type</label>
              <select
                value={newPromo.promo_type}
                onChange={(e) => setNewPromo({...newPromo, promo_type: e.target.value})}
                className="w-full h-10 px-3 rounded-md bg-slate-800 border border-slate-700 text-white"
                data-testid="promo-type-select"
              >
                <option value="happy_hour">Happy Hour</option>
                <option value="flash_sale">Flash Sale</option>
                <option value="weekend_special">Weekend Special</option>
              </select>
            </div>
            <div>
              <label className="text-sm text-slate-400 mb-1 block">Title</label>
              <Input
                value={newPromo.title}
                onChange={(e) => setNewPromo({...newPromo, title: e.target.value})}
                placeholder="e.g., Happy Hour Special"
                className="bg-slate-800 border-slate-700"
                data-testid="promo-title-input"
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-sm text-slate-400 mb-1 block">Discount (%)</label>
                <Input
                  type="number"
                  min={5}
                  max={75}
                  value={newPromo.discount_percent}
                  onChange={(e) => setNewPromo({...newPromo, discount_percent: parseInt(e.target.value)})}
                  className="bg-slate-800 border-slate-700"
                  data-testid="promo-discount-input"
                />
              </div>
              <div>
                <label className="text-sm text-slate-400 mb-1 block">Duration (hours)</label>
                <Input
                  type="number"
                  min={1}
                  max={24}
                  value={newPromo.duration_hours}
                  onChange={(e) => setNewPromo({...newPromo, duration_hours: parseInt(e.target.value)})}
                  className="bg-slate-800 border-slate-700"
                  data-testid="promo-duration-input"
                />
              </div>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowCreateDialog(false)} className="border-slate-700">
              Cancel
            </Button>
            <Button 
              onClick={createPromotion}
              disabled={!newPromo.service_id}
              className="bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-500 hover:to-pink-500"
              data-testid="submit-promo-btn"
            >
              Launch Promotion
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
