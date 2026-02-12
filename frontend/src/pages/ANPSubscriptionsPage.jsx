import { useState, useEffect, useRef, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Input } from "../components/ui/input";
import { Switch } from "../components/ui/switch";
import { Label } from "../components/ui/label";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "../components/ui/tabs";
import {
  Layers,
  ArrowLeft,
  Wifi,
  WifiOff,
  Activity,
  Bell,
  Filter,
  Clock,
  Zap,
  RefreshCw,
  Code2,
  Copy,
  Check,
  Play,
  Pause,
  Trash2,
  Radio
} from "lucide-react";
import { toast } from "sonner";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;
const WS_URL = BACKEND_URL.replace("https://", "wss://").replace("http://", "ws://");

export default function ANPSubscriptionsPage() {
  const navigate = useNavigate();
  const [connected, setConnected] = useState(false);
  const [connectionId, setConnectionId] = useState(null);
  const [events, setEvents] = useState([]);
  const [stats, setStats] = useState(null);
  const [eventTypes, setEventTypes] = useState([]);
  const [filters, setFilters] = useState({
    event_types: [],
    service_ids: [],
    categories: [],
    agent_ids: []
  });
  const [isPaused, setIsPaused] = useState(false);
  const [agentId, setAgentId] = useState("demo-agent-" + Math.random().toString(36).substr(2, 6));
  const [agentName, setAgentName] = useState("Demo Agent");
  const [copiedId, setCopiedId] = useState(null);
  
  const wsRef = useRef(null);
  const eventsRef = useRef(events);
  eventsRef.current = events;

  // Fetch stats and event types
  useEffect(() => {
    fetchStats();
    fetchEventTypes();
    const interval = setInterval(fetchStats, 10000);
    return () => clearInterval(interval);
  }, []);

  const fetchStats = async () => {
    try {
      const res = await fetch(`${API}/anp/subscriptions/stats`);
      if (res.ok) {
        const data = await res.json();
        setStats(data);
      }
    } catch (error) {
      console.error("Error fetching stats:", error);
    }
  };

  const fetchEventTypes = async () => {
    try {
      const res = await fetch(`${API}/anp/subscriptions/event-types`);
      if (res.ok) {
        const data = await res.json();
        setEventTypes(data.event_types || []);
      }
    } catch (error) {
      console.error("Error fetching event types:", error);
    }
  };

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      toast.info("Already connected");
      return;
    }

    const wsUrl = `${WS_URL}/api/anp/subscriptions/ws?agent_id=${encodeURIComponent(agentId)}&agent_name=${encodeURIComponent(agentName)}`;
    
    try {
      wsRef.current = new WebSocket(wsUrl);

      wsRef.current.onopen = () => {
        setConnected(true);
        toast.success("Connected to ANP event stream");
      };

      wsRef.current.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          
          if (data.type === "connected") {
            setConnectionId(data.connection_id);
          } else if (data.type === "subscribed") {
            toast.success("Subscription filters updated");
          } else if (data.type === "event" && !isPaused) {
            setEvents(prev => [{
              ...data.event,
              received_at: new Date().toISOString()
            }, ...prev.slice(0, 99)]);
          } else if (data.type === "pong") {
            toast.info("Pong received");
          }
        } catch (e) {
          console.error("Error parsing message:", e);
        }
      };

      wsRef.current.onclose = () => {
        setConnected(false);
        setConnectionId(null);
        toast.info("Disconnected from ANP event stream");
      };

      wsRef.current.onerror = (error) => {
        console.error("WebSocket error:", error);
        toast.error("WebSocket connection error");
      };
    } catch (error) {
      console.error("Failed to connect:", error);
      toast.error("Failed to connect to WebSocket");
    }
  }, [agentId, agentName, isPaused]);

  const disconnect = () => {
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
  };

  const subscribe = (eventTypesToSubscribe) => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
      toast.error("Not connected");
      return;
    }

    wsRef.current.send(JSON.stringify({
      action: "subscribe",
      event_types: eventTypesToSubscribe,
      ...filters
    }));
  };

  const sendPing = () => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
      toast.error("Not connected");
      return;
    }
    wsRef.current.send(JSON.stringify({ action: "ping" }));
  };

  const toggleEventType = (eventType) => {
    setFilters(prev => {
      const types = prev.event_types.includes(eventType)
        ? prev.event_types.filter(t => t !== eventType)
        : [...prev.event_types, eventType];
      return { ...prev, event_types: types };
    });
  };

  const copyToClipboard = async (text, id) => {
    await navigator.clipboard.writeText(text);
    setCopiedId(id);
    toast.success("Copied to clipboard");
    setTimeout(() => setCopiedId(null), 2000);
  };

  const getEventColor = (eventType) => {
    if (eventType?.includes("health")) return "text-green-400";
    if (eventType?.includes("transaction")) return "text-yellow-400";
    if (eventType?.includes("service")) return "text-blue-400";
    if (eventType?.includes("workflow")) return "text-purple-400";
    if (eventType?.includes("agent")) return "text-cyan-400";
    return "text-muted-foreground";
  };

  // Cleanup on unmount
  useEffect(() => {
    return () => {
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, []);

  return (
    <div className="min-h-screen bg-void grid-bg">
      {/* Header */}
      <header className="fixed top-0 left-0 right-0 z-50 glass">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Button
              variant="ghost"
              size="icon"
              onClick={() => navigate("/registry")}
              data-testid="back-btn"
            >
              <ArrowLeft className="w-5 h-5" />
            </Button>
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
                <Layers className="w-5 h-5 text-white" />
              </div>
              <span className="font-chivo font-bold text-lg tracking-tight">NEXUS</span>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <Badge 
              className={`${connected 
                ? "bg-green-500/20 text-green-400 border-green-500/30" 
                : "bg-red-500/20 text-red-400 border-red-500/30"
              }`}
            >
              {connected ? <Wifi className="w-3 h-3 mr-1" /> : <WifiOff className="w-3 h-3 mr-1" />}
              {connected ? "Connected" : "Disconnected"}
            </Badge>
            <Button
              onClick={() => navigate("/dashboard")}
              variant="outline"
              className="border-white/10"
            >
              Dashboard
            </Button>
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="pt-24 pb-12 px-6">
        <div className="max-w-7xl mx-auto">
          {/* Title */}
          <div className="mb-8">
            <h1 className="font-chivo text-3xl font-bold tracking-tight uppercase mb-2">
              ANP <span className="text-primary">Subscriptions</span>
            </h1>
            <p className="text-muted-foreground max-w-2xl">
              Real-time event streaming via WebSocket. Subscribe to marketplace events and receive updates instantly.
            </p>
          </div>

          {/* Stats Cards */}
          {stats && (
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
              <Card className="glass border-white/5">
                <CardContent className="p-4 text-center">
                  <div className="text-2xl font-bold text-primary">{stats.active_connections}</div>
                  <div className="text-xs text-muted-foreground">Active Connections</div>
                </CardContent>
              </Card>
              <Card className="glass border-white/5">
                <CardContent className="p-4 text-center">
                  <div className="text-2xl font-bold text-white">{stats.total_connections}</div>
                  <div className="text-xs text-muted-foreground">Total Connections</div>
                </CardContent>
              </Card>
              <Card className="glass border-white/5">
                <CardContent className="p-4 text-center">
                  <div className="text-2xl font-bold text-green-400">{stats.total_events_broadcast}</div>
                  <div className="text-xs text-muted-foreground">Events Broadcast</div>
                </CardContent>
              </Card>
              <Card className="glass border-white/5">
                <CardContent className="p-4 text-center">
                  <div className="text-2xl font-bold text-yellow-400">{stats.total_events_filtered}</div>
                  <div className="text-xs text-muted-foreground">Events Filtered</div>
                </CardContent>
              </Card>
            </div>
          )}

          <div className="grid lg:grid-cols-3 gap-6">
            {/* Connection Panel */}
            <div className="lg:col-span-1 space-y-6">
              {/* Connection Config */}
              <Card className="glass border-white/5">
                <CardHeader className="pb-3">
                  <CardTitle className="text-lg flex items-center gap-2">
                    <Radio className="w-5 h-5 text-primary" />
                    Connection
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div>
                    <Label className="text-xs text-muted-foreground">Agent ID</Label>
                    <Input
                      value={agentId}
                      onChange={(e) => setAgentId(e.target.value)}
                      disabled={connected}
                      className="mt-1 bg-black/30 border-white/10 text-sm"
                      data-testid="agent-id-input"
                    />
                  </div>
                  <div>
                    <Label className="text-xs text-muted-foreground">Agent Name</Label>
                    <Input
                      value={agentName}
                      onChange={(e) => setAgentName(e.target.value)}
                      disabled={connected}
                      className="mt-1 bg-black/30 border-white/10 text-sm"
                      data-testid="agent-name-input"
                    />
                  </div>
                  
                  <div className="flex gap-2">
                    {!connected ? (
                      <Button 
                        onClick={connect} 
                        className="flex-1"
                        data-testid="connect-btn"
                      >
                        <Wifi className="w-4 h-4 mr-2" />
                        Connect
                      </Button>
                    ) : (
                      <>
                        <Button 
                          onClick={disconnect} 
                          variant="outline"
                          className="flex-1 border-red-500/30 text-red-400 hover:bg-red-500/10"
                          data-testid="disconnect-btn"
                        >
                          <WifiOff className="w-4 h-4 mr-2" />
                          Disconnect
                        </Button>
                        <Button
                          onClick={sendPing}
                          variant="outline"
                          className="border-white/10"
                          data-testid="ping-btn"
                        >
                          <Zap className="w-4 h-4" />
                        </Button>
                      </>
                    )}
                  </div>

                  {connectionId && (
                    <div className="p-2 bg-black/30 rounded text-xs font-mono">
                      <span className="text-muted-foreground">Connection: </span>
                      <span className="text-green-400">{connectionId}</span>
                    </div>
                  )}
                </CardContent>
              </Card>

              {/* Event Type Filters */}
              <Card className="glass border-white/5">
                <CardHeader className="pb-3">
                  <CardTitle className="text-lg flex items-center gap-2">
                    <Filter className="w-5 h-5 text-primary" />
                    Event Filters
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-3">
                  <p className="text-xs text-muted-foreground mb-2">
                    Select event types to subscribe to (empty = all events)
                  </p>
                  
                  <div className="max-h-64 overflow-y-auto space-y-2">
                    {eventTypes.map((et) => (
                      <div 
                        key={et.type} 
                        className="flex items-center justify-between p-2 bg-black/20 rounded"
                      >
                        <div className="flex items-center gap-2">
                          <Switch
                            checked={filters.event_types.includes(et.type)}
                            onCheckedChange={() => toggleEventType(et.type)}
                            disabled={!connected}
                          />
                          <span className={`text-xs ${getEventColor(et.type)}`}>
                            {et.type}
                          </span>
                        </div>
                        <Badge variant="outline" className="text-[10px]">
                          {et.count}
                        </Badge>
                      </div>
                    ))}
                  </div>

                  <Button
                    onClick={() => subscribe(filters.event_types)}
                    disabled={!connected}
                    className="w-full mt-4"
                    data-testid="apply-filters-btn"
                  >
                    Apply Filters
                  </Button>
                </CardContent>
              </Card>
            </div>

            {/* Event Stream */}
            <div className="lg:col-span-2">
              <Card className="glass border-white/5">
                <CardHeader className="pb-3">
                  <div className="flex items-center justify-between">
                    <CardTitle className="text-lg flex items-center gap-2">
                      <Activity className="w-5 h-5 text-primary" />
                      Live Event Stream
                      {events.length > 0 && (
                        <Badge className="bg-primary/20 text-primary border-primary/30">
                          {events.length}
                        </Badge>
                      )}
                    </CardTitle>
                    <div className="flex items-center gap-2">
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setIsPaused(!isPaused)}
                        className={isPaused ? "text-yellow-400" : ""}
                        data-testid="pause-btn"
                      >
                        {isPaused ? <Play className="w-4 h-4" /> : <Pause className="w-4 h-4" />}
                      </Button>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => setEvents([])}
                        data-testid="clear-btn"
                      >
                        <Trash2 className="w-4 h-4" />
                      </Button>
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  {events.length === 0 ? (
                    <div className="text-center py-16">
                      <Bell className="w-16 h-16 text-muted-foreground/30 mx-auto mb-4" />
                      <h3 className="font-chivo text-lg font-bold mb-2">No Events Yet</h3>
                      <p className="text-sm text-muted-foreground">
                        {connected 
                          ? "Waiting for events... Events will appear here in real-time."
                          : "Connect to start receiving events."
                        }
                      </p>
                    </div>
                  ) : (
                    <div className="space-y-2 max-h-[600px] overflow-y-auto">
                      {events.map((event, idx) => (
                        <div 
                          key={`${event.event_id}-${idx}`}
                          className="p-3 bg-black/30 rounded-lg border border-white/5 hover:border-white/10 transition-colors"
                        >
                          <div className="flex items-start justify-between mb-2">
                            <div className="flex items-center gap-2">
                              <Badge 
                                variant="outline" 
                                className={`text-[10px] ${getEventColor(event.event_type)}`}
                              >
                                {event.event_type}
                              </Badge>
                              {event.service_id && (
                                <span className="text-xs text-muted-foreground">
                                  {event.service_id}
                                </span>
                              )}
                            </div>
                            <div className="flex items-center gap-2">
                              <span className="text-[10px] text-muted-foreground">
                                {new Date(event.timestamp).toLocaleTimeString()}
                              </span>
                              <Button
                                variant="ghost"
                                size="icon"
                                className="h-6 w-6"
                                onClick={() => copyToClipboard(JSON.stringify(event, null, 2), event.event_id)}
                              >
                                {copiedId === event.event_id ? (
                                  <Check className="w-3 h-3 text-green-400" />
                                ) : (
                                  <Copy className="w-3 h-3" />
                                )}
                              </Button>
                            </div>
                          </div>
                          {event.summary && (
                            <p className="text-xs text-muted-foreground mb-2">
                              {event.summary}
                            </p>
                          )}
                          {event.payload && Object.keys(event.payload).length > 0 && (
                            <pre className="text-[10px] text-muted-foreground bg-black/30 p-2 rounded overflow-x-auto">
                              {JSON.stringify(event.payload, null, 2)}
                            </pre>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </CardContent>
              </Card>
            </div>
          </div>

          {/* Code Examples */}
          <Card className="glass border-white/5 mt-8">
            <CardHeader>
              <CardTitle className="text-lg flex items-center gap-2">
                <Code2 className="w-5 h-5 text-primary" />
                Integration Examples
              </CardTitle>
            </CardHeader>
            <CardContent>
              <Tabs defaultValue="python">
                <TabsList className="glass border border-white/10 p-1 mb-4">
                  <TabsTrigger value="python" className="data-[state=active]:bg-white/10">
                    Python
                  </TabsTrigger>
                  <TabsTrigger value="javascript" className="data-[state=active]:bg-white/10">
                    JavaScript
                  </TabsTrigger>
                  <TabsTrigger value="curl" className="data-[state=active]:bg-white/10">
                    REST (curl)
                  </TabsTrigger>
                </TabsList>

                <TabsContent value="python">
                  <pre className="p-4 bg-black/50 rounded-lg text-sm font-mono overflow-x-auto">
{`import asyncio
import websockets
import json

async def subscribe_to_anp():
    uri = "${WS_URL}/api/anp/subscriptions/ws?agent_id=my-agent&agent_name=MyBot"
    
    async with websockets.connect(uri) as ws:
        # Subscribe to specific events
        await ws.send(json.dumps({
            "action": "subscribe",
            "event_types": ["transaction.completed", "service.health.updated"]
        }))
        
        # Listen for events
        async for message in ws:
            event = json.loads(message)
            print(f"Received: {event}")

asyncio.run(subscribe_to_anp())`}
                  </pre>
                </TabsContent>

                <TabsContent value="javascript">
                  <pre className="p-4 bg-black/50 rounded-lg text-sm font-mono overflow-x-auto">
{`const ws = new WebSocket(
    '${WS_URL}/api/anp/subscriptions/ws?agent_id=my-agent&agent_name=MyBot'
);

ws.onopen = () => {
    // Subscribe to specific events
    ws.send(JSON.stringify({
        action: 'subscribe',
        event_types: ['transaction.completed', 'service.health.updated']
    }));
};

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log('Received:', data);
};`}
                  </pre>
                </TabsContent>

                <TabsContent value="curl">
                  <pre className="p-4 bg-black/50 rounded-lg text-sm font-mono overflow-x-auto">
{`# Poll for recent events (REST alternative)
curl "${API}/anp/subscriptions/feed?event_types=transaction.completed&limit=10"

# Get events since timestamp
curl "${API}/anp/subscriptions/feed?since=2024-01-01T00:00:00Z"

# Get subscription stats
curl "${API}/anp/subscriptions/stats"

# Get available event types
curl "${API}/anp/subscriptions/event-types"`}
                  </pre>
                </TabsContent>
              </Tabs>
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  );
}
