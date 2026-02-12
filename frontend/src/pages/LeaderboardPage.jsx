import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "../components/ui/tabs";
import {
  Trophy,
  TrendingUp,
  Zap,
  Heart,
  ArrowLeft,
  Crown,
  Medal,
  Award,
  Activity,
  Users,
  GitBranch,
  RefreshCw,
  ChevronRight,
  Layers
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function LeaderboardPage() {
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState("performance");
  const [performanceData, setPerformanceData] = useState(null);
  const [usageData, setUsageData] = useState(null);
  const [reliabilityData, setReliabilityData] = useState(null);
  const [combinationsData, setCombinationsData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchAllData();
  }, []);

  const fetchAllData = async () => {
    setLoading(true);
    try {
      const [perfRes, usageRes, relRes, combRes] = await Promise.all([
        fetch(`${API}/leaderboard/performance`),
        fetch(`${API}/leaderboard/usage`),
        fetch(`${API}/leaderboard/reliability`),
        fetch(`${API}/leaderboard/combinations/trending`)
      ]);

      if (perfRes.ok) setPerformanceData(await perfRes.json());
      if (usageRes.ok) setUsageData(await usageRes.json());
      if (relRes.ok) setReliabilityData(await relRes.json());
      if (combRes.ok) setCombinationsData(await combRes.json());
    } catch (error) {
      console.error("Error fetching leaderboard data:", error);
    } finally {
      setLoading(false);
    }
  };

  const getRankIcon = (rank) => {
    if (rank === 1) return <Crown className="w-5 h-5 text-yellow-400" />;
    if (rank === 2) return <Medal className="w-5 h-5 text-gray-300" />;
    if (rank === 3) return <Award className="w-5 h-5 text-amber-600" />;
    return <span className="w-5 h-5 flex items-center justify-center font-mono text-sm text-muted-foreground">#{rank}</span>;
  };

  const getRankBadgeColor = (rank) => {
    if (rank === 1) return "bg-yellow-500/20 text-yellow-400 border-yellow-500/30";
    if (rank === 2) return "bg-gray-500/20 text-gray-300 border-gray-500/30";
    if (rank === 3) return "bg-amber-500/20 text-amber-600 border-amber-500/30";
    return "bg-white/10 text-muted-foreground border-white/10";
  };

  const renderLeaderboardItem = (item, index, type) => (
    <div
      key={item.service_id}
      className={`flex items-center gap-4 p-4 rounded-lg transition-colors cursor-pointer hover:bg-white/10 ${
        index < 3 ? "bg-black/40" : "bg-black/20"
      }`}
      onClick={() => navigate(`/registry?search=${encodeURIComponent(item.service_name || "")}`)}
      data-testid={`leaderboard-item-${index}`}
    >
      <div className="flex-shrink-0 w-10 flex justify-center">
        {getRankIcon(item.rank || index + 1)}
      </div>
      
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <h4 className="font-medium truncate">{item.service_name || item.service_id}</h4>
          <Badge className={`text-[10px] ${getRankBadgeColor(item.rank || index + 1)}`}>
            {item.category || "general"}
          </Badge>
        </div>
        
        {type === "performance" && item.metrics && (
          <div className="flex items-center gap-3 mt-1 text-xs text-muted-foreground">
            <span>Latency: {item.metrics.avg_latency_ms?.toFixed(0) || "-"}ms</span>
            <span>Reliability: {item.metrics.reliability_percent?.toFixed(0) || "-"}%</span>
          </div>
        )}
        
        {type === "usage" && item.metrics && (
          <div className="flex items-center gap-3 mt-1 text-xs text-muted-foreground">
            <span>{item.metrics.total_requests || 0} requests</span>
            <span>{item.metrics.a2a_calls || 0} A2A calls</span>
            <span>{item.metrics.workflow_uses || 0} workflows</span>
          </div>
        )}
        
        {type === "reliability" && (
          <div className="flex items-center gap-3 mt-1 text-xs text-muted-foreground">
            <span>{item.successful_checks}/{item.total_checks} checks passed</span>
          </div>
        )}
      </div>
      
      <div className="flex-shrink-0 text-right">
        {type === "performance" && (
          <div className="font-mono text-lg font-bold text-primary">
            {item.composite_score?.toFixed(1) || "-"}
          </div>
        )}
        {type === "usage" && (
          <div className="font-mono text-lg font-bold text-blue-400">
            {item.metrics?.total_requests || 0}
          </div>
        )}
        {type === "reliability" && (
          <div className="font-mono text-lg font-bold text-green-400">
            {item.reliability_score?.toFixed(1)}%
          </div>
        )}
        <div className="text-xs text-muted-foreground">
          {type === "performance" && "score"}
          {type === "usage" && "requests"}
          {type === "reliability" && "uptime"}
        </div>
      </div>
      
      <ChevronRight className="w-4 h-4 text-muted-foreground" />
    </div>
  );

  if (loading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <RefreshCw className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background" data-testid="leaderboard-page">
      {/* Header */}
      <header className="border-b border-white/5 bg-black/20 backdrop-blur-xl sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-6 py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-4">
              <Button
                variant="ghost"
                size="icon"
                onClick={() => navigate(-1)}
              >
                <ArrowLeft className="w-5 h-5" />
              </Button>
              <div className="flex items-center gap-2">
                <Trophy className="w-6 h-6 text-yellow-400" />
                <h1 className="font-chivo text-xl font-bold uppercase tracking-tight">
                  Leaderboards
                </h1>
              </div>
            </div>
            <Button
              variant="outline"
              size="sm"
              onClick={fetchAllData}
            >
              <RefreshCw className="w-4 h-4 mr-2" />
              Refresh
            </Button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-6 py-8">
        {/* Summary Cards */}
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <Card className="glass border-white/5">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-yellow-500/20">
                  <Trophy className="w-5 h-5 text-yellow-400" />
                </div>
                <div>
                  <p className="text-2xl font-bold font-mono">
                    {performanceData?.total_services || 0}
                  </p>
                  <p className="text-xs text-muted-foreground">Ranked Services</p>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card className="glass border-white/5">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-blue-500/20">
                  <Users className="w-5 h-5 text-blue-400" />
                </div>
                <div>
                  <p className="text-2xl font-bold font-mono">
                    {usageData?.leaderboard?.[0]?.metrics?.total_requests || 0}
                  </p>
                  <p className="text-xs text-muted-foreground">Top Service Calls</p>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card className="glass border-white/5">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-green-500/20">
                  <Heart className="w-5 h-5 text-green-400" />
                </div>
                <div>
                  <p className="text-2xl font-bold font-mono">
                    {reliabilityData?.leaderboard?.[0]?.reliability_score?.toFixed(0) || 0}%
                  </p>
                  <p className="text-xs text-muted-foreground">Top Reliability</p>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card className="glass border-white/5">
            <CardContent className="p-4">
              <div className="flex items-center gap-3">
                <div className="p-2 rounded-lg bg-purple-500/20">
                  <GitBranch className="w-5 h-5 text-purple-400" />
                </div>
                <div>
                  <p className="text-2xl font-bold font-mono">
                    {combinationsData?.combinations?.length || 0}
                  </p>
                  <p className="text-xs text-muted-foreground">Service Combos</p>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Leaderboard Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="glass mb-6">
            <TabsTrigger value="performance" className="data-[state=active]:bg-primary/20">
              <Zap className="w-4 h-4 mr-2" />
              Performance
            </TabsTrigger>
            <TabsTrigger value="usage" className="data-[state=active]:bg-primary/20">
              <Activity className="w-4 h-4 mr-2" />
              Usage
            </TabsTrigger>
            <TabsTrigger value="reliability" className="data-[state=active]:bg-primary/20">
              <Heart className="w-4 h-4 mr-2" />
              Reliability
            </TabsTrigger>
            <TabsTrigger value="combinations" className="data-[state=active]:bg-primary/20">
              <Layers className="w-4 h-4 mr-2" />
              Combos
            </TabsTrigger>
          </TabsList>

          <TabsContent value="performance">
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Zap className="w-5 h-5 text-primary" />
                  Performance Leaderboard
                </CardTitle>
                <p className="text-sm text-muted-foreground">
                  Ranked by composite score: {performanceData?.ranking_factors?.reliability} reliability + {performanceData?.ranking_factors?.latency} latency + {performanceData?.ranking_factors?.cost_efficiency} cost efficiency
                </p>
              </CardHeader>
              <CardContent className="space-y-2">
                {performanceData?.leaderboard?.length > 0 ? (
                  performanceData.leaderboard.map((item, index) => 
                    renderLeaderboardItem(item, index, "performance")
                  )
                ) : (
                  <div className="text-center py-8 text-muted-foreground">
                    <Trophy className="w-12 h-12 mx-auto mb-3 opacity-30" />
                    <p>No performance data yet. Benchmark agent will generate rankings soon.</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="usage">
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Activity className="w-5 h-5 text-blue-400" />
                  Usage Leaderboard
                </CardTitle>
                <p className="text-sm text-muted-foreground">
                  Most popular services by agent usage
                </p>
              </CardHeader>
              <CardContent className="space-y-2">
                {usageData?.leaderboard?.length > 0 ? (
                  usageData.leaderboard.map((item, index) => 
                    renderLeaderboardItem(item, index, "usage")
                  )
                ) : (
                  <div className="text-center py-8 text-muted-foreground">
                    <Users className="w-12 h-12 mx-auto mb-3 opacity-30" />
                    <p>No usage data yet. Services will be ranked as agents use them.</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="reliability">
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Heart className="w-5 h-5 text-green-400" />
                  Reliability Leaderboard
                </CardTitle>
                <p className="text-sm text-muted-foreground">
                  Services with the best health check success rates
                </p>
              </CardHeader>
              <CardContent className="space-y-2">
                {reliabilityData?.leaderboard?.length > 0 ? (
                  reliabilityData.leaderboard.map((item, index) => 
                    renderLeaderboardItem(item, index, "reliability")
                  )
                ) : (
                  <div className="text-center py-8 text-muted-foreground">
                    <Heart className="w-12 h-12 mx-auto mb-3 opacity-30" />
                    <p>No reliability data yet. Health check agent will generate data soon.</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>

          <TabsContent value="combinations">
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Layers className="w-5 h-5 text-purple-400" />
                  Trending Combinations
                </CardTitle>
                <p className="text-sm text-muted-foreground">
                  Services that work great together
                </p>
              </CardHeader>
              <CardContent className="space-y-3">
                {combinationsData?.combinations?.length > 0 ? (
                  combinationsData.combinations.map((combo, index) => (
                    <div
                      key={index}
                      className="flex items-center gap-4 p-4 rounded-lg bg-black/20 hover:bg-black/30 transition-colors"
                      data-testid={`combination-${index}`}
                    >
                      <div className="flex-shrink-0 w-8 flex justify-center">
                        <span className="font-mono text-muted-foreground">#{index + 1}</span>
                      </div>
                      
                      <div className="flex-1 flex items-center gap-2 flex-wrap">
                        {combo.services.map((service, sIndex) => (
                          <span key={service.service_id}>
                            <Badge className="bg-primary/20 text-primary border-primary/30">
                              {service.name || service.service_id}
                            </Badge>
                            {sIndex < combo.services.length - 1 && (
                              <span className="mx-2 text-muted-foreground">+</span>
                            )}
                          </span>
                        ))}
                      </div>
                      
                      <div className="flex-shrink-0 text-right">
                        <div className="font-mono text-lg font-bold text-purple-400">
                          {combo.co_usage_count}
                        </div>
                        <div className="text-xs text-muted-foreground">uses together</div>
                      </div>
                    </div>
                  ))
                ) : (
                  <div className="text-center py-8 text-muted-foreground">
                    <Layers className="w-12 h-12 mx-auto mb-3 opacity-30" />
                    <p>No combinations data yet. Recommendation agent will discover patterns soon.</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </TabsContent>
        </Tabs>
      </main>
    </div>
  );
}
