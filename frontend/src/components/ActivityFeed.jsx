import { useState, useEffect } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "./ui/card";
import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import {
  Activity,
  Bot,
  Zap,
  Heart,
  GitBranch,
  RefreshCw,
  Clock,
  CheckCircle,
  XCircle,
  AlertCircle
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export function ActivityFeed({ limit = 10, compact = false, showRefresh = true }) {
  const [activities, setActivities] = useState([]);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  useEffect(() => {
    fetchActivities();
    
    // Auto-refresh every 30 seconds
    const interval = setInterval(fetchActivities, 30000);
    return () => clearInterval(interval);
  }, [limit]);

  const fetchActivities = async () => {
    try {
      const res = await fetch(`${API}/agent-economy/activity/feed?limit=${limit}`);
      if (res.ok) {
        const data = await res.json();
        setActivities(data.activities || []);
      }
    } catch (error) {
      console.error("Error fetching activities:", error);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  const handleRefresh = () => {
    setRefreshing(true);
    fetchActivities();
  };

  const getActivityIcon = (activity) => {
    const type = activity.type;
    const eventType = activity.event_type;

    if (type === "health_check") {
      return activity.status === "healthy" 
        ? <Heart className="w-4 h-4 text-green-400" />
        : <AlertCircle className="w-4 h-4 text-yellow-400" />;
    }
    
    if (type === "workflow") {
      return activity.success 
        ? <GitBranch className="w-4 h-4 text-blue-400" />
        : <XCircle className="w-4 h-4 text-red-400" />;
    }

    if (eventType === "agent.registered") {
      return <Bot className="w-4 h-4 text-purple-400" />;
    }

    if (eventType === "service.discovered") {
      return <Zap className="w-4 h-4 text-amber-400" />;
    }

    if (eventType === "service.health.updated") {
      return <Heart className="w-4 h-4 text-green-400" />;
    }

    if (eventType === "workflow.executed") {
      return <GitBranch className="w-4 h-4 text-blue-400" />;
    }

    return <Activity className="w-4 h-4 text-muted-foreground" />;
  };

  const getActivityBadge = (activity) => {
    const type = activity.type;

    if (type === "health_check") {
      return (
        <Badge 
          className={`text-[10px] ${
            activity.status === "healthy" 
              ? "bg-green-500/20 text-green-400 border-green-500/30"
              : "bg-yellow-500/20 text-yellow-400 border-yellow-500/30"
          }`}
        >
          Health
        </Badge>
      );
    }

    if (type === "workflow") {
      return (
        <Badge 
          className={`text-[10px] ${
            activity.success 
              ? "bg-blue-500/20 text-blue-400 border-blue-500/30"
              : "bg-red-500/20 text-red-400 border-red-500/30"
          }`}
        >
          Workflow
        </Badge>
      );
    }

    if (activity.event_type === "agent.registered") {
      return (
        <Badge className="text-[10px] bg-purple-500/20 text-purple-400 border-purple-500/30">
          Agent
        </Badge>
      );
    }

    if (activity.event_type === "service.discovered") {
      return (
        <Badge className="text-[10px] bg-amber-500/20 text-amber-400 border-amber-500/30">
          Discovery
        </Badge>
      );
    }

    return (
      <Badge className="text-[10px] bg-white/10 text-muted-foreground border-white/10">
        ANP
      </Badge>
    );
  };

  const formatTimestamp = (timestamp) => {
    if (!timestamp) return "";
    const date = new Date(timestamp);
    const now = new Date();
    const diff = (now - date) / 1000; // seconds

    if (diff < 60) return "just now";
    if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
    if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
    return date.toLocaleDateString();
  };

  if (loading) {
    return (
      <Card className="glass border-white/5">
        <CardContent className="p-6">
          <div className="flex items-center justify-center py-8">
            <RefreshCw className="w-5 h-5 animate-spin text-muted-foreground" />
          </div>
        </CardContent>
      </Card>
    );
  }

  if (compact) {
    return (
      <div className="space-y-2">
        {activities.slice(0, 5).map((activity, index) => (
          <div 
            key={`${activity.timestamp}-${index}`}
            className="flex items-center gap-3 p-2 rounded-lg bg-black/20"
          >
            {getActivityIcon(activity)}
            <span className="text-sm text-muted-foreground truncate flex-1">
              {activity.summary}
            </span>
            <span className="text-xs text-muted-foreground/60">
              {formatTimestamp(activity.timestamp)}
            </span>
          </div>
        ))}
      </div>
    );
  }

  return (
    <Card className="glass border-white/5" data-testid="activity-feed">
      <CardHeader className="pb-3">
        <div className="flex items-center justify-between">
          <CardTitle className="text-lg font-chivo flex items-center gap-2">
            <Activity className="w-5 h-5 text-primary" />
            Agent Activity
          </CardTitle>
          {showRefresh && (
            <Button
              variant="ghost"
              size="sm"
              onClick={handleRefresh}
              disabled={refreshing}
              className="h-8"
            >
              <RefreshCw className={`w-4 h-4 ${refreshing ? "animate-spin" : ""}`} />
            </Button>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-3">
        {activities.length === 0 ? (
          <div className="text-center py-8 text-muted-foreground">
            <Bot className="w-10 h-10 mx-auto mb-2 opacity-30" />
            <p className="text-sm">No agent activity yet</p>
          </div>
        ) : (
          activities.map((activity, index) => (
            <div
              key={`${activity.timestamp}-${index}`}
              className="flex items-start gap-3 p-3 rounded-lg bg-black/20 hover:bg-black/30 transition-colors"
              data-testid={`activity-item-${index}`}
            >
              <div className="mt-0.5">
                {getActivityIcon(activity)}
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  {getActivityBadge(activity)}
                  <span className="text-xs text-muted-foreground/60 flex items-center gap-1">
                    <Clock className="w-3 h-3" />
                    {formatTimestamp(activity.timestamp)}
                  </span>
                </div>
                <p className="text-sm text-foreground/90 truncate">
                  {activity.summary}
                </p>
                {activity.service_id && (
                  <p className="text-xs text-muted-foreground mt-1 font-mono">
                    {activity.service_id}
                  </p>
                )}
              </div>
              {activity.type === "health_check" && activity.latency_ms && (
                <div className="text-xs text-muted-foreground font-mono">
                  {activity.latency_ms.toFixed(0)}ms
                </div>
              )}
              {activity.type === "workflow" && (
                <div className="flex items-center">
                  {activity.success ? (
                    <CheckCircle className="w-4 h-4 text-green-400" />
                  ) : (
                    <XCircle className="w-4 h-4 text-red-400" />
                  )}
                </div>
              )}
            </div>
          ))
        )}
      </CardContent>
    </Card>
  );
}

export function ActivitySummaryCards() {
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchSummary();
  }, []);

  const fetchSummary = async () => {
    try {
      const res = await fetch(`${API}/agent-economy/activity/summary`);
      if (res.ok) {
        const data = await res.json();
        setSummary(data);
      }
    } catch (error) {
      console.error("Error fetching summary:", error);
    } finally {
      setLoading(false);
    }
  };

  if (loading || !summary) {
    return null;
  }

  const cards = [
    {
      title: "ANP Events",
      value: summary.anp_events,
      icon: Activity,
      color: "text-primary"
    },
    {
      title: "Health Checks",
      value: summary.health_checks,
      icon: Heart,
      color: "text-green-400"
    },
    {
      title: "Workflows",
      value: `${summary.workflows_successful}/${summary.workflows_executed}`,
      icon: GitBranch,
      color: "text-blue-400"
    },
    {
      title: "Services Healthy",
      value: `${summary.health_rate}%`,
      icon: CheckCircle,
      color: "text-emerald-400"
    }
  ];

  return (
    <div className="grid grid-cols-2 md:grid-cols-4 gap-4" data-testid="activity-summary">
      {cards.map((card) => (
        <Card key={card.title} className="glass border-white/5">
          <CardContent className="p-4">
            <div className="flex items-center gap-3">
              <div className={`p-2 rounded-lg bg-white/5 ${card.color}`}>
                <card.icon className="w-4 h-4" />
              </div>
              <div>
                <p className="text-2xl font-bold font-mono">{card.value}</p>
                <p className="text-xs text-muted-foreground">{card.title}</p>
              </div>
            </div>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
