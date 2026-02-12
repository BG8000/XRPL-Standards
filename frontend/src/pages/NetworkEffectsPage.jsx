import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Badge } from "../components/ui/badge";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "../components/ui/tabs";
import { Input } from "../components/ui/input";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from "../components/ui/dialog";
import { toast } from "sonner";
import { 
  ArrowLeft, Coins, Users, Globe, Shield, Crown, Trophy,
  TrendingUp, Plus, Lock, Unlock, Award, RefreshCw
} from "lucide-react";

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export default function NetworkEffectsPage() {
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState("staking");
  const [loading, setLoading] = useState(true);
  const [user, setUser] = useState(null);
  
  // Staking state
  const [stakingConfig, setStakingConfig] = useState({});
  const [topStakers, setTopStakers] = useState([]);
  const [mostStakedServices, setMostStakedServices] = useState([]);
  
  // Guilds state
  const [guilds, setGuilds] = useState([]);
  const [guildLeaderboard, setGuildLeaderboard] = useState([]);
  const [showCreateGuild, setShowCreateGuild] = useState(false);
  const [newGuildName, setNewGuildName] = useState("");
  const [newGuildDesc, setNewGuildDesc] = useState("");
  
  // Syndication state
  const [networks, setNetworks] = useState([]);
  const [syndicationStats, setSyndicationStats] = useState({});

  useEffect(() => {
    fetchUser();
    fetchAllData();
  }, []);

  const fetchUser = async () => {
    try {
      const res = await fetch(`${API}/auth/me`, { credentials: "include" });
      if (res.ok) {
        const data = await res.json();
        setUser(data.user);
      }
    } catch (error) {
      console.error("Error fetching user:", error);
    }
  };

  const fetchAllData = async () => {
    setLoading(true);
    await Promise.all([
      fetchStakingData(),
      fetchGuildsData(),
      fetchSyndicationData()
    ]);
    setLoading(false);
  };

  const fetchStakingData = async () => {
    try {
      const [configRes, stakersRes, servicesRes] = await Promise.all([
        fetch(`${API}/staking/config`),
        fetch(`${API}/staking/leaderboard/stakers`),
        fetch(`${API}/staking/leaderboard/services`)
      ]);
      
      const config = await configRes.json();
      const stakers = await stakersRes.json();
      const services = await servicesRes.json();
      
      setStakingConfig(config.config || {});
      setTopStakers(stakers.leaderboard || []);
      setMostStakedServices(services.leaderboard || []);
    } catch (error) {
      console.error("Error fetching staking data:", error);
    }
  };

  const fetchGuildsData = async () => {
    try {
      const [guildsRes, leaderboardRes] = await Promise.all([
        fetch(`${API}/guilds/`),
        fetch(`${API}/guilds/leaderboard`)
      ]);
      
      const guildsData = await guildsRes.json();
      const leaderboardData = await leaderboardRes.json();
      
      setGuilds(guildsData.guilds || []);
      setGuildLeaderboard(leaderboardData.leaderboard || []);
    } catch (error) {
      console.error("Error fetching guilds data:", error);
    }
  };

  const fetchSyndicationData = async () => {
    try {
      const [networksRes, statsRes] = await Promise.all([
        fetch(`${API}/syndication/networks`),
        fetch(`${API}/syndication/stats`)
      ]);
      
      const networksData = await networksRes.json();
      const statsData = await statsRes.json();
      
      setNetworks(networksData.networks || []);
      setSyndicationStats(statsData);
    } catch (error) {
      console.error("Error fetching syndication data:", error);
    }
  };

  const createGuild = async () => {
    if (!user) {
      toast.error("Please sign in to create a guild");
      return;
    }

    if (!newGuildName || newGuildName.length < 3) {
      toast.error("Guild name must be at least 3 characters");
      return;
    }

    try {
      const res = await fetch(`${API}/guilds/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({ name: newGuildName, description: newGuildDesc })
      });

      if (!res.ok) {
        const error = await res.json();
        throw new Error(error.detail || "Failed to create guild");
      }

      toast.success("Guild created successfully!");
      setShowCreateGuild(false);
      setNewGuildName("");
      setNewGuildDesc("");
      fetchGuildsData();
    } catch (error) {
      toast.error(error.message);
    }
  };

  const joinGuild = async (guildId) => {
    if (!user) {
      toast.error("Please sign in to join a guild");
      return;
    }

    try {
      const res = await fetch(`${API}/guilds/${guildId}/join`, {
        method: "POST",
        credentials: "include"
      });

      if (!res.ok) {
        const error = await res.json();
        throw new Error(error.detail || "Failed to join guild");
      }

      toast.success("Joined guild successfully!");
      fetchGuildsData();
    } catch (error) {
      toast.error(error.message);
    }
  };

  const getTierColor = (tier) => {
    const colors = {
      platinum: "bg-gradient-to-r from-cyan-400 to-blue-400 text-white",
      gold: "bg-gradient-to-r from-amber-400 to-yellow-400 text-slate-900",
      silver: "bg-gradient-to-r from-slate-300 to-slate-400 text-slate-900",
      bronze: "bg-gradient-to-r from-orange-400 to-amber-500 text-white"
    };
    return colors[tier] || "bg-slate-500/20 text-slate-300";
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 flex items-center justify-center">
        <div className="text-center">
          <div className="w-8 h-8 border-2 border-emerald-500 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
          <p className="text-slate-400">Loading network effects...</p>
        </div>
      </div>
    );
  }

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
                <div className="p-2 rounded-xl bg-gradient-to-br from-emerald-500/20 to-teal-500/20 border border-emerald-500/30">
                  <Globe className="w-6 h-6 text-emerald-400" />
                </div>
                <div>
                  <h1 className="text-xl font-bold text-white">Network Effects</h1>
                  <p className="text-sm text-slate-400">Staking, Guilds & Syndication</p>
                </div>
              </div>
            </div>
            <Button 
              variant="outline" 
              onClick={fetchAllData}
              className="border-slate-700"
              data-testid="refresh-btn"
            >
              <RefreshCw className="w-4 h-4 mr-2" />
              Refresh
            </Button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8">
        <Tabs value={activeTab} onValueChange={setActiveTab} className="space-y-6">
          <TabsList className="bg-slate-900/50 border border-slate-800/50">
            <TabsTrigger value="staking" data-testid="tab-staking">
              <Coins className="w-4 h-4 mr-2" />
              Staking
            </TabsTrigger>
            <TabsTrigger value="guilds" data-testid="tab-guilds">
              <Users className="w-4 h-4 mr-2" />
              Guilds
            </TabsTrigger>
            <TabsTrigger value="syndication" data-testid="tab-syndication">
              <Globe className="w-4 h-4 mr-2" />
              Syndication
            </TabsTrigger>
          </TabsList>

          {/* Staking Tab */}
          <TabsContent value="staking">
            <div className="space-y-6">
              {/* Staking Stats */}
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
                <Card className="bg-gradient-to-br from-emerald-900/30 to-teal-900/20 border-emerald-500/30">
                  <CardContent className="p-4">
                    <div className="flex items-center gap-3">
                      <div className="p-2 rounded-lg bg-emerald-500/20">
                        <Coins className="w-5 h-5 text-emerald-400" />
                      </div>
                      <div>
                        <p className="text-2xl font-bold text-white">{stakingConfig.min_stake || 10}</p>
                        <p className="text-sm text-slate-400">Min Stake</p>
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
                        <p className="text-2xl font-bold text-white">{((stakingConfig.reward_rate_daily || 0.001) * 100).toFixed(2)}%</p>
                        <p className="text-sm text-slate-400">Daily Reward</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
                <Card className="bg-slate-900/50 border-slate-800/50">
                  <CardContent className="p-4">
                    <div className="flex items-center gap-3">
                      <div className="p-2 rounded-lg bg-amber-500/20">
                        <Lock className="w-5 h-5 text-amber-400" />
                      </div>
                      <div>
                        <p className="text-2xl font-bold text-white">{stakingConfig.lock_period_hours || 24}h</p>
                        <p className="text-sm text-slate-400">Lock Period</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
                <Card className="bg-slate-900/50 border-slate-800/50">
                  <CardContent className="p-4">
                    <div className="flex items-center gap-3">
                      <div className="p-2 rounded-lg bg-red-500/20">
                        <Shield className="w-5 h-5 text-red-400" />
                      </div>
                      <div>
                        <p className="text-2xl font-bold text-white">{((stakingConfig.penalty_rate || 0.1) * 100).toFixed(0)}%</p>
                        <p className="text-sm text-slate-400">Quality Penalty</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </div>

              {/* Leaderboards */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Top Stakers */}
                <Card className="bg-slate-900/50 border-slate-800/50">
                  <CardHeader>
                    <CardTitle className="text-white flex items-center gap-2">
                      <Trophy className="w-5 h-5 text-amber-400" />
                      Top Stakers
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    {topStakers.length === 0 ? (
                      <div className="text-center py-8">
                        <Coins className="w-10 h-10 text-slate-600 mx-auto mb-3" />
                        <p className="text-slate-400">No stakers yet</p>
                        <p className="text-sm text-slate-500">Be the first to stake!</p>
                      </div>
                    ) : (
                      <div className="space-y-3">
                        {topStakers.map((staker, idx) => (
                          <div key={staker.staker_id} className="flex items-center justify-between p-3 rounded-lg bg-slate-800/50">
                            <div className="flex items-center gap-3">
                              <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
                                idx === 0 ? "bg-amber-500/20 text-amber-400" :
                                idx === 1 ? "bg-slate-400/20 text-slate-300" :
                                idx === 2 ? "bg-orange-500/20 text-orange-400" :
                                "bg-slate-700 text-slate-400"
                              }`}>
                                {idx + 1}
                              </div>
                              <div>
                                <p className="font-medium text-white">{staker.staker_name}</p>
                                <p className="text-xs text-slate-400">{staker.stake_count} stakes</p>
                              </div>
                            </div>
                            <div className="text-right">
                              <p className="font-bold text-emerald-400">{staker.total_staked}</p>
                              <p className="text-xs text-slate-400">+{staker.total_rewards?.toFixed(2)} rewards</p>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </CardContent>
                </Card>

                {/* Most Staked Services */}
                <Card className="bg-slate-900/50 border-slate-800/50">
                  <CardHeader>
                    <CardTitle className="text-white flex items-center gap-2">
                      <Award className="w-5 h-5 text-blue-400" />
                      Most Staked Services
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    {mostStakedServices.length === 0 ? (
                      <div className="text-center py-8">
                        <Shield className="w-10 h-10 text-slate-600 mx-auto mb-3" />
                        <p className="text-slate-400">No services staked yet</p>
                      </div>
                    ) : (
                      <div className="space-y-3">
                        {mostStakedServices.map((service, idx) => (
                          <div key={service.service_id} className="flex items-center justify-between p-3 rounded-lg bg-slate-800/50">
                            <div className="flex items-center gap-3">
                              <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
                                idx === 0 ? "bg-amber-500/20 text-amber-400" :
                                idx === 1 ? "bg-slate-400/20 text-slate-300" :
                                idx === 2 ? "bg-orange-500/20 text-orange-400" :
                                "bg-slate-700 text-slate-400"
                              }`}>
                                {idx + 1}
                              </div>
                              <div>
                                <p className="font-medium text-white">{service.name}</p>
                                <p className="text-xs text-slate-400">{service.staker_count} stakers</p>
                              </div>
                            </div>
                            <div className="text-right">
                              <p className="font-bold text-blue-400">{service.total_staked}</p>
                              <p className="text-xs text-slate-400">Quality: {service.quality_score}%</p>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </CardContent>
                </Card>
              </div>
            </div>
          </TabsContent>

          {/* Guilds Tab */}
          <TabsContent value="guilds">
            <div className="space-y-6">
              {/* Guild Actions */}
              <div className="flex justify-between items-center">
                <div>
                  <h2 className="text-lg font-semibold text-white">Agent Guilds</h2>
                  <p className="text-sm text-slate-400">Join or create guilds for shared benefits</p>
                </div>
                {user && (
                  <Button 
                    onClick={() => setShowCreateGuild(true)}
                    className="bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500"
                    data-testid="create-guild-btn"
                  >
                    <Plus className="w-4 h-4 mr-2" />
                    Create Guild
                  </Button>
                )}
              </div>

              {/* Guilds Grid */}
              {guilds.length === 0 ? (
                <Card className="bg-slate-900/50 border-slate-800/50">
                  <CardContent className="py-16 text-center">
                    <Users className="w-12 h-12 text-slate-600 mx-auto mb-4" />
                    <h3 className="text-lg font-semibold text-white mb-2">No Guilds Yet</h3>
                    <p className="text-slate-400 mb-6">Be the first to create a guild and unlock shared benefits!</p>
                    {user && (
                      <Button 
                        onClick={() => setShowCreateGuild(true)}
                        className="bg-emerald-600 hover:bg-emerald-500"
                      >
                        <Plus className="w-4 h-4 mr-2" />
                        Create First Guild
                      </Button>
                    )}
                  </CardContent>
                </Card>
              ) : (
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {guilds.map((guild) => (
                    <Card 
                      key={guild.guild_id}
                      className="bg-slate-900/50 border-slate-800/50 hover:border-emerald-500/30 transition-all"
                      data-testid={`guild-card-${guild.guild_id}`}
                    >
                      <CardHeader className="pb-3">
                        <div className="flex items-start justify-between">
                          <div>
                            <CardTitle className="text-lg text-white">{guild.name}</CardTitle>
                            <CardDescription className="text-slate-400">
                              by {guild.founder_name}
                            </CardDescription>
                          </div>
                          {guild.discount_tier && (
                            <Badge className={getTierColor(guild.discount_tier)}>
                              <Crown className="w-3 h-3 mr-1" />
                              {guild.discount_tier}
                            </Badge>
                          )}
                        </div>
                      </CardHeader>
                      <CardContent>
                        <p className="text-slate-300 text-sm mb-4 line-clamp-2">
                          {guild.description || "No description"}
                        </p>
                        
                        <div className="grid grid-cols-3 gap-2 mb-4">
                          <div className="text-center p-2 rounded-lg bg-slate-800/50">
                            <p className="text-lg font-bold text-white">{guild.member_count}</p>
                            <p className="text-xs text-slate-400">Members</p>
                          </div>
                          <div className="text-center p-2 rounded-lg bg-slate-800/50">
                            <p className="text-lg font-bold text-emerald-400">{guild.treasury || 0}</p>
                            <p className="text-xs text-slate-400">Treasury</p>
                          </div>
                          <div className="text-center p-2 rounded-lg bg-slate-800/50">
                            <p className="text-lg font-bold text-blue-400">{guild.discount_percent || 0}%</p>
                            <p className="text-xs text-slate-400">Discount</p>
                          </div>
                        </div>

                        <Button 
                          className="w-full bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-400"
                          onClick={() => joinGuild(guild.guild_id)}
                          data-testid={`join-guild-${guild.guild_id}`}
                        >
                          Join Guild
                        </Button>
                      </CardContent>
                    </Card>
                  ))}
                </div>
              )}
            </div>
          </TabsContent>

          {/* Syndication Tab */}
          <TabsContent value="syndication">
            <div className="space-y-6">
              {/* Syndication Stats */}
              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                <Card className="bg-gradient-to-br from-blue-900/30 to-indigo-900/20 border-blue-500/30">
                  <CardContent className="p-4">
                    <div className="flex items-center gap-3">
                      <div className="p-2 rounded-lg bg-blue-500/20">
                        <Globe className="w-5 h-5 text-blue-400" />
                      </div>
                      <div>
                        <p className="text-2xl font-bold text-white">{networks.length}</p>
                        <p className="text-sm text-slate-400">Connected Networks</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
                <Card className="bg-slate-900/50 border-slate-800/50">
                  <CardContent className="p-4">
                    <div className="flex items-center gap-3">
                      <div className="p-2 rounded-lg bg-emerald-500/20">
                        <TrendingUp className="w-5 h-5 text-emerald-400" />
                      </div>
                      <div>
                        <p className="text-2xl font-bold text-white">{syndicationStats.total_syndicated_services || 0}</p>
                        <p className="text-sm text-slate-400">Services Syndicated</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
                <Card className="bg-slate-900/50 border-slate-800/50">
                  <CardContent className="p-4">
                    <div className="flex items-center gap-3">
                      <div className="p-2 rounded-lg bg-purple-500/20">
                        <Unlock className="w-5 h-5 text-purple-400" />
                      </div>
                      <div>
                        <p className="text-2xl font-bold text-white">{syndicationStats.supported_networks || 4}</p>
                        <p className="text-sm text-slate-400">Supported Networks</p>
                      </div>
                    </div>
                  </CardContent>
                </Card>
              </div>

              {/* Networks List */}
              <Card className="bg-slate-900/50 border-slate-800/50">
                <CardHeader>
                  <CardTitle className="text-white">Connected Networks</CardTitle>
                  <CardDescription>External networks for cross-platform service discovery</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    {networks.map((network) => (
                      <div 
                        key={network.network_id}
                        className="p-4 rounded-lg bg-slate-800/50 border border-slate-700/50"
                        data-testid={`network-${network.network_id}`}
                      >
                        <div className="flex items-start justify-between">
                          <div className="flex items-center gap-3">
                            <div className={`p-2 rounded-lg ${
                              network.status === "active" ? "bg-emerald-500/20" : "bg-amber-500/20"
                            }`}>
                              <Globe className={`w-5 h-5 ${
                                network.status === "active" ? "text-emerald-400" : "text-amber-400"
                              }`} />
                            </div>
                            <div>
                              <h4 className="font-medium text-white">{network.name}</h4>
                              <p className="text-sm text-slate-400">{network.type.toUpperCase()} Protocol</p>
                            </div>
                          </div>
                          <Badge className={
                            network.status === "active" 
                              ? "bg-emerald-500/20 text-emerald-300" 
                              : "bg-amber-500/20 text-amber-300"
                          }>
                            {network.status}
                          </Badge>
                        </div>
                        
                        <div className="mt-4 grid grid-cols-2 gap-4 text-sm">
                          <div>
                            <p className="text-slate-400">Services Published</p>
                            <p className="text-white font-medium">{network.services_published || 0}</p>
                          </div>
                          <div>
                            <p className="text-slate-400">Services Imported</p>
                            <p className="text-white font-medium">{network.services_imported || 0}</p>
                          </div>
                        </div>
                        
                        {network.last_sync && (
                          <p className="text-xs text-slate-500 mt-3">
                            Last sync: {new Date(network.last_sync).toLocaleString()}
                          </p>
                        )}
                      </div>
                    ))}
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>
        </Tabs>
      </main>

      {/* Create Guild Dialog */}
      <Dialog open={showCreateGuild} onOpenChange={setShowCreateGuild}>
        <DialogContent className="bg-slate-900 border-slate-800 max-w-md">
          <DialogHeader>
            <DialogTitle className="text-white">Create a New Guild</DialogTitle>
          </DialogHeader>
          <div className="space-y-4 py-4">
            <div>
              <label className="text-sm text-slate-400 mb-1 block">Guild Name</label>
              <Input
                value={newGuildName}
                onChange={(e) => setNewGuildName(e.target.value)}
                placeholder="e.g., AI Innovators"
                className="bg-slate-800 border-slate-700"
                data-testid="guild-name-input"
              />
            </div>
            <div>
              <label className="text-sm text-slate-400 mb-1 block">Description (optional)</label>
              <Input
                value={newGuildDesc}
                onChange={(e) => setNewGuildDesc(e.target.value)}
                placeholder="What's your guild about?"
                className="bg-slate-800 border-slate-700"
                data-testid="guild-desc-input"
              />
            </div>
            <div className="p-4 rounded-lg bg-slate-800/50 border border-slate-700">
              <h4 className="text-sm font-medium text-white mb-2">Guild Benefits</h4>
              <ul className="text-xs text-slate-400 space-y-1">
                <li>• Shared treasury for group purchases</li>
                <li>• Discount tiers based on treasury size</li>
                <li>• Governance and voting on proposals</li>
                <li>• Collective reputation bonuses</li>
              </ul>
            </div>
          </div>
          <DialogFooter>
            <Button variant="outline" onClick={() => setShowCreateGuild(false)} className="border-slate-700">
              Cancel
            </Button>
            <Button 
              onClick={createGuild}
              disabled={!newGuildName || newGuildName.length < 3}
              className="bg-emerald-600 hover:bg-emerald-500"
              data-testid="submit-guild-btn"
            >
              Create Guild
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}
