import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { Badge } from "../components/ui/badge";
import { Button } from "../components/ui/button";
import {
  Layers,
  DollarSign,
  TrendingUp,
  Activity,
  Wallet,
  ArrowLeft,
  RefreshCw,
  ExternalLink,
  CheckCircle,
  Clock,
  Lock,
  AlertCircle,
  Zap,
  BarChart3,
  Globe,
} from "lucide-react";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const StatCard = ({ icon: Icon, label, value, sub, color = "primary" }) => (
  <Card data-testid={`stat-${label.toLowerCase().replace(/\s/g, '-')}`}>
    <CardContent className="p-5">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-xs text-muted-foreground uppercase tracking-wider">{label}</p>
          <p className="text-2xl font-bold mt-1" style={{ color: `var(--${color})` }}>{value}</p>
          {sub && <p className="text-xs text-muted-foreground mt-1">{sub}</p>}
        </div>
        <div className="w-10 h-10 rounded-lg flex items-center justify-center" style={{ background: `var(--${color})20` }}>
          <Icon className="w-5 h-5" style={{ color: `var(--${color})` }} />
        </div>
      </div>
    </CardContent>
  </Card>
);

const stateConfig = {
  FundsLocked: { icon: Lock, color: "#f59e0b", label: "Locked" },
  ResultSubmitted: { icon: CheckCircle, color: "#10b981", label: "Completed" },
  Complete: { icon: CheckCircle, color: "#10b981", label: "Complete" },
  Pending: { icon: Clock, color: "#6b7280", label: "Pending" },
  WaitingForManualAction: { icon: AlertCircle, color: "#ef4444", label: "Needs Action" },
};

const PaymentRow = ({ payment }) => {
  const cfg = stateConfig[payment.state] || stateConfig.Pending;
  const Icon = cfg.icon;
  const amount = payment.funds?.[0]?.amount || "0";
  const ada = (parseInt(amount) / 1_000_000).toFixed(2);

  return (
    <div className="flex items-center justify-between py-3 border-b border-white/5 last:border-0" data-testid={`payment-row-${payment.id}`}>
      <div className="flex items-center gap-3">
        <div className="w-8 h-8 rounded-full flex items-center justify-center" style={{ background: `${cfg.color}20` }}>
          <Icon className="w-4 h-4" style={{ color: cfg.color }} />
        </div>
        <div>
          <div className="text-sm font-medium">{ada} ADA</div>
          <div className="text-xs text-muted-foreground">
            {payment.created ? new Date(payment.created).toLocaleString() : "—"}
          </div>
        </div>
      </div>
      <div className="flex items-center gap-2">
        <Badge variant="outline" style={{ borderColor: cfg.color, color: cfg.color }}>
          {cfg.label}
        </Badge>
        {payment.tx_hash && (
          <a
            href={`https://cardanoscan.io/transaction/${payment.tx_hash}`}
            target="_blank"
            rel="noopener noreferrer"
            className="text-muted-foreground hover:text-primary transition-colors"
            data-testid={`tx-link-${payment.id}`}
          >
            <ExternalLink className="w-3.5 h-3.5" />
          </a>
        )}
      </div>
    </div>
  );
};

const ServiceRow = ({ service, rank }) => {
  const executions = service.total_executions || 0;
  const paid = service.paid_executions || 0;
  const latency = service.avg_latency_ms || 0;
  const name = (service.service || "").replace(/_/g, " ").replace(/^svc /, "");

  return (
    <div className="flex items-center gap-4 py-3 border-b border-white/5 last:border-0" data-testid={`service-row-${rank}`}>
      <div className="w-7 h-7 rounded-full bg-white/5 flex items-center justify-center text-xs font-bold text-muted-foreground">
        {rank}
      </div>
      <div className="flex-1 min-w-0">
        <div className="text-sm font-medium truncate capitalize">{name}</div>
        <div className="text-xs text-muted-foreground">
          {latency > 0 ? `${latency}ms avg` : "—"}
        </div>
      </div>
      <div className="text-right">
        <div className="text-sm font-mono">{executions.toLocaleString()}</div>
        <div className="text-xs text-muted-foreground">executions</div>
      </div>
      {paid > 0 && (
        <Badge variant="default" className="ml-2 bg-emerald-500/20 text-emerald-400 border-emerald-500/30">
          {paid} paid
        </Badge>
      )}
    </div>
  );
};

export default function RevenueDashboard() {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [payments, setPayments] = useState(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);

  const fetchData = useCallback(async (showRefresh = false) => {
    if (showRefresh) setRefreshing(true);
    try {
      const opts = { credentials: "include" };
      const [dashRes, payRes] = await Promise.all([
        fetch(`${API}/revenue/dashboard`, opts),
        fetch(`${API}/revenue/payments`, opts),
      ]);
      if (dashRes.status === 401 || dashRes.status === 403) {
        setData({ unauthorized: true });
        return;
      }
      if (dashRes.ok) setData(await dashRes.json());
      if (payRes.ok) setPayments(await payRes.json());
    } catch (err) {
      console.error("Revenue fetch error:", err);
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  // Auto-refresh every 30s
  useEffect(() => {
    const interval = setInterval(() => fetchData(), 30000);
    return () => clearInterval(interval);
  }, [fetchData]);

  if (loading) {
    return (
      <div className="min-h-screen bg-void flex items-center justify-center">
        <div className="w-8 h-8 border-2 border-primary border-t-transparent rounded-full animate-spin" />
      </div>
    );
  }

  const overview = data?.overview || {};

  if (data?.unauthorized) {
    return (
      <div className="min-h-screen bg-void flex items-center justify-center" data-testid="revenue-unauthorized">
        <Card className="max-w-md w-full">
          <CardContent className="p-8 text-center space-y-4">
            <div className="w-16 h-16 rounded-full bg-red-500/10 flex items-center justify-center mx-auto">
              <Lock className="w-8 h-8 text-red-400" />
            </div>
            <h2 className="text-xl font-bold">Admin Access Required</h2>
            <p className="text-sm text-muted-foreground">
              Revenue dashboard and wallet information are restricted to the marketplace admin.
            </p>
            <Button variant="outline" onClick={() => navigate("/dashboard")} data-testid="back-to-dashboard-btn">
              <ArrowLeft className="w-4 h-4 mr-2" /> Back to Dashboard
            </Button>
          </CardContent>
        </Card>
      </div>
    );
  }

  const wallet = data?.wallet || {};
  const registration = data?.registration || {};
  const agentActivity = data?.agent_activity || {};
  const serviceEarnings = data?.service_earnings?.services || [];
  const paymentList = payments?.payments || [];

  return (
    <div className="min-h-screen bg-void grid-bg" data-testid="revenue-dashboard">
      {/* Header */}
      <div className="border-b border-white/5 bg-void/80 backdrop-blur-md sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Button variant="ghost" size="icon" onClick={() => navigate("/dashboard")} data-testid="back-btn">
              <ArrowLeft className="w-5 h-5" />
            </Button>
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-lg bg-emerald-500/20 flex items-center justify-center">
                <DollarSign className="w-5 h-5 text-emerald-400" />
              </div>
              <div>
                <h1 className="text-lg font-bold">Revenue Dashboard</h1>
                <div className="flex items-center gap-2">
                  <Badge variant="outline" className="text-[10px] border-emerald-500/40 text-emerald-400">
                    {data?.network || "Mainnet"}
                  </Badge>
                  {registration.state === "RegistrationConfirmed" && (
                    <Badge variant="outline" className="text-[10px] border-primary/40 text-primary">
                      On-Chain Registered
                    </Badge>
                  )}
                </div>
              </div>
            </div>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={() => fetchData(true)}
            disabled={refreshing}
            data-testid="refresh-btn"
          >
            <RefreshCw className={`w-4 h-4 mr-2 ${refreshing ? "animate-spin" : ""}`} />
            Refresh
          </Button>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-6 py-8 space-y-8">
        {/* Overview Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4" data-testid="stats-grid">
          <StatCard
            icon={DollarSign}
            label="Total Revenue"
            value={`${(overview.total_revenue_ada || 0).toFixed(2)} ADA`}
            sub={`${overview.completed_payments || 0} completed payments`}
            color="primary"
          />
          <StatCard
            icon={Lock}
            label="In Escrow"
            value={`${overview.funds_locked || 0}`}
            sub="Payments with locked funds"
            color="primary"
          />
          <StatCard
            icon={Wallet}
            label="Wallet Balance"
            value={`${(wallet.selling?.balance_ada || 0).toFixed(2)} ADA`}
            sub="Selling wallet"
            color="primary"
          />
          <StatCard
            icon={Activity}
            label="Total Services"
            value={overview.total_services || 0}
            sub={`${overview.total_payments || 0} total payments`}
            color="primary"
          />
        </div>

        {/* Wallet Addresses */}
        <Card data-testid="wallet-card">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm flex items-center gap-2">
              <Wallet className="w-4 h-4" /> Cardano Wallets
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            {wallet.selling?.address && (
              <div className="flex items-center justify-between p-3 rounded-lg bg-white/[0.02] border border-white/5">
                <div>
                  <div className="text-xs text-muted-foreground">Selling Wallet</div>
                  <div className="text-xs font-mono mt-1 text-foreground/80 break-all">
                    {wallet.selling.address}
                  </div>
                </div>
                <div className="text-right ml-4 shrink-0">
                  <div className="text-lg font-bold text-emerald-400">{wallet.selling.balance_ada.toFixed(2)}</div>
                  <div className="text-xs text-muted-foreground">ADA</div>
                </div>
              </div>
            )}
            {wallet.purchasing?.address && (
              <div className="flex items-center justify-between p-3 rounded-lg bg-white/[0.02] border border-white/5">
                <div>
                  <div className="text-xs text-muted-foreground">Purchasing Wallet</div>
                  <div className="text-xs font-mono mt-1 text-foreground/80 break-all">
                    {wallet.purchasing.address}
                  </div>
                </div>
                <div className="text-right ml-4 shrink-0">
                  <div className="text-lg font-bold">{(wallet.purchasing?.balance_ada || 0).toFixed(2)}</div>
                  <div className="text-xs text-muted-foreground">ADA</div>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        <div className="grid lg:grid-cols-2 gap-6">
          {/* Payment History */}
          <Card data-testid="payments-card">
            <CardHeader className="pb-3">
              <CardTitle className="text-sm flex items-center gap-2">
                <TrendingUp className="w-4 h-4" /> Payment History
                <Badge variant="secondary" className="ml-auto text-[10px]">{paymentList.length}</Badge>
              </CardTitle>
            </CardHeader>
            <CardContent>
              {paymentList.length > 0 ? (
                <div className="max-h-[400px] overflow-y-auto pr-1">
                  {paymentList.map((p) => (
                    <PaymentRow key={p.id} payment={p} />
                  ))}
                </div>
              ) : (
                <div className="text-center py-10 text-muted-foreground">
                  <DollarSign className="w-8 h-8 mx-auto mb-2 opacity-30" />
                  <p className="text-sm">No payments yet</p>
                  <p className="text-xs mt-1">Payments will appear here when agents use your services</p>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Service Leaderboard */}
          <Card data-testid="services-card">
            <CardHeader className="pb-3">
              <CardTitle className="text-sm flex items-center gap-2">
                <BarChart3 className="w-4 h-4" /> Service Leaderboard
                <Badge variant="secondary" className="ml-auto text-[10px]">{serviceEarnings.length}</Badge>
              </CardTitle>
            </CardHeader>
            <CardContent>
              {serviceEarnings.length > 0 ? (
                <div className="max-h-[400px] overflow-y-auto pr-1">
                  {serviceEarnings.slice(0, 15).map((s, i) => (
                    <ServiceRow key={s.service} service={s} rank={i + 1} />
                  ))}
                </div>
              ) : (
                <div className="text-center py-10 text-muted-foreground">
                  <Zap className="w-8 h-8 mx-auto mb-2 opacity-30" />
                  <p className="text-sm">No service data yet</p>
                </div>
              )}
            </CardContent>
          </Card>
        </div>

        {/* Agent Activity */}
        <Card data-testid="agent-activity-card">
          <CardHeader className="pb-3">
            <CardTitle className="text-sm flex items-center gap-2">
              <Globe className="w-4 h-4" /> Platform Activity
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4">
              {[
                { label: "Agent Actions", value: agentActivity.total_actions || 0 },
                { label: "A2A Calls", value: agentActivity.a2a_calls || 0 },
                { label: "ACP Messages", value: agentActivity.acp_messages || 0 },
                { label: "ANP Events", value: agentActivity.anp_events || 0 },
                { label: "Transactions", value: agentActivity.transactions || 0 },
                { label: "Workflows", value: agentActivity.workflow_executions || 0 },
              ].map((item) => (
                <div key={item.label} className="text-center p-3 rounded-lg bg-white/[0.02] border border-white/5">
                  <div className="text-lg font-bold font-mono">{item.value.toLocaleString()}</div>
                  <div className="text-[10px] text-muted-foreground mt-1">{item.label}</div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
