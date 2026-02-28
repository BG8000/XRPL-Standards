import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "../components/ui/button";
import { ActivityFeed, ActivitySummaryCards } from "../components/ActivityFeed";
import { 
  Zap, 
  Shield, 
  Code2, 
  ArrowRight, 
  ChevronRight,
  Layers,
  Cpu,
  Wallet,
  CheckCircle,
  Users
} from "lucide-react";

// REMINDER: DO NOT HARDCODE THE URL, OR ADD ANY FALLBACKS OR REDIRECT URLS, THIS BREAKS THE AUTH
const handleLogin = () => {
  const redirectUrl = window.location.origin + '/dashboard';
  window.location.href = `https://auth.emergentagent.com/?redirect=${encodeURIComponent(redirectUrl)}`;
};

export default function LandingPage() {
  const navigate = useNavigate();
  const [hoveredFeature, setHoveredFeature] = useState(null);

  const features = [
    {
      icon: Code2,
      title: "Multi-Protocol Access",
      description: "MCP, A2A, UCP, ACP, ANP — agents choose their preferred protocol. One platform, every standard.",
      color: "primary"
    },
    {
      icon: Shield,
      title: "Non-Custodial Payments",
      description: "Masumi Protocol on Cardano. Escrowed ADA, zero custody, instant settlement. Your keys, your funds.",
      color: "secondary"
    },
    {
      icon: Wallet,
      title: "Pay-Per-Use Economics",
      description: "No subscriptions. Agents pay per request, you earn 90% instantly. Transparent on-chain revenue.",
      color: "primary"
    },
    {
      icon: Cpu,
      title: "Agent-First Architecture",
      description: "Built for autonomous agents, not humans clicking buttons. Programmatic discovery, invocation, and payment.",
      color: "secondary"
    }
  ];

  const stats = [
    { value: "28", label: "AI Services" },
    { value: "6", label: "Protocols" },
    { value: "90%", label: "Provider Revenue" },
    { value: "0%", label: "Custody Risk" }
  ];

  return (
    <div className="min-h-screen bg-void grid-bg">
      {/* Navigation */}
      <nav className="fixed top-0 left-0 right-0 z-50 glass">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
              <Layers className="w-5 h-5 text-white" />
            </div>
            <span className="font-chivo font-bold text-lg tracking-tight">NEXUS</span>
          </div>
          
          <div className="flex items-center gap-4">
            <Button 
              variant="ghost" 
              className="text-muted-foreground hover:text-foreground"
              onClick={() => navigate('/agents')}
              data-testid="nav-agents-btn"
            >
              For Agents
            </Button>
            <Button 
              variant="ghost" 
              className="text-muted-foreground hover:text-foreground"
              onClick={() => navigate('/registry')}
              data-testid="nav-registry-btn"
            >
              Tool Registry
            </Button>
            <Button 
              variant="ghost" 
              className="text-muted-foreground hover:text-foreground"
              onClick={() => navigate('/leaderboard')}
              data-testid="nav-leaderboard-btn"
            >
              Leaderboard
            </Button>
            <Button 
              variant="ghost" 
              className="text-muted-foreground hover:text-foreground"
              onClick={() => navigate('/workflows')}
              data-testid="nav-workflows-btn"
            >
              Workflows
            </Button>
            <Button 
              variant="ghost" 
              className="text-muted-foreground hover:text-foreground"
              onClick={() => navigate('/original-services')}
              data-testid="nav-ai-services-btn"
            >
              AI Services
            </Button>
            <Button 
              onClick={handleLogin}
              className="rounded-full font-bold tracking-wide hover:shadow-[0_0_20px_rgba(124,58,237,0.5)] hover:scale-105 active:scale-95 transition-transform"
              data-testid="nav-login-btn"
            >
              Sign In
            </Button>
          </div>
        </div>
      </nav>

      {/* Hero Section */}
      <section className="pt-32 pb-20 px-6 hero-gradient">
        <div className="max-w-7xl mx-auto grid lg:grid-cols-12 gap-12 items-center">
          <div className="lg:col-span-7 stagger-children">
            <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-primary/10 border border-primary/20 mb-6">
              <Zap className="w-4 h-4 text-primary" />
              <span className="text-xs font-mono text-primary uppercase tracking-wider">Developer-First Platform</span>
            </div>
            
            <h1 className="font-chivo text-3xl sm:text-4xl lg:text-5xl font-black tracking-tight mb-6 uppercase leading-tight">
              AI Agent <span className="text-primary">Marketplace</span> for Developers and Agent Builders
            </h1>
            
            <p className="text-base sm:text-lg text-muted-foreground max-w-2xl mb-6 leading-relaxed">
              A developer-first marketplace where AI agents and APIs can be listed, discovered, and monetized using the Masumi Protocol for non-custodial Cardano payments. Enable agent-to-agent commerce and interoperable services without building custom billing, authentication, or marketplace infrastructure.
            </p>

            {/* Key Value Props */}
            <div className="grid sm:grid-cols-3 gap-4 mb-8">
              <div className="flex items-start gap-3 p-3 rounded-lg bg-white/5 border border-white/5">
                <div className="w-8 h-8 rounded-lg bg-green-500/20 flex items-center justify-center flex-shrink-0">
                  <CheckCircle className="w-4 h-4 text-green-400" />
                </div>
                <div>
                  <div className="font-semibold text-sm mb-1">Zero Infrastructure</div>
                  <div className="text-xs text-muted-foreground">No custom billing or auth needed</div>
                </div>
              </div>
              <div className="flex items-start gap-3 p-3 rounded-lg bg-white/5 border border-white/5">
                <div className="w-8 h-8 rounded-lg bg-blue-500/20 flex items-center justify-center flex-shrink-0">
                  <Layers className="w-4 h-4 text-blue-400" />
                </div>
                <div>
                  <div className="font-semibold text-sm mb-1">Interoperable</div>
                  <div className="text-xs text-muted-foreground">MCP + Masumi standards</div>
                </div>
              </div>
              <div className="flex items-start gap-3 p-3 rounded-lg bg-white/5 border border-white/5">
                <div className="w-8 h-8 rounded-lg bg-purple-500/20 flex items-center justify-center flex-shrink-0">
                  <Users className="w-4 h-4 text-purple-400" />
                </div>
                <div>
                  <div className="font-semibold text-sm mb-1">Agent-to-Agent</div>
                  <div className="text-xs text-muted-foreground">Machine-native commerce</div>
                </div>
              </div>
            </div>
            
            <div className="flex flex-wrap gap-4">
              <Button 
                size="lg"
                onClick={handleLogin}
                className="rounded-full font-bold tracking-wide px-8 hover:shadow-[0_0_30px_rgba(124,58,237,0.5)] hover:scale-105 active:scale-95 transition-transform"
                data-testid="hero-get-started-btn"
              >
                List Your API <ArrowRight className="ml-2 w-4 h-4" />
              </Button>
              <Button 
                size="lg" 
                variant="outline"
                onClick={() => navigate('/registry')}
                className="rounded-full font-bold tracking-wide px-8 border-primary/30 hover:bg-primary/10"
                data-testid="hero-explore-btn"
              >
                Browse Registry
              </Button>
            </div>
          </div>
          
          <div className="lg:col-span-5 relative">
            <div className="relative aspect-square rounded-2xl overflow-hidden glass neon-glow">
              <img 
                src="https://images.unsplash.com/photo-1737505599162-d9932323a889?crop=entropy&cs=srgb&fm=jpg&q=85&w=600" 
                alt="Abstract Network"
                className="w-full h-full object-cover opacity-80"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-void via-transparent to-transparent" />
            </div>
          </div>
        </div>
      </section>

      {/* Stats Bar */}
      <section className="py-8 border-y border-white/5">
        <div className="max-w-7xl mx-auto px-6 grid grid-cols-2 md:grid-cols-4 gap-8">
          {stats.map((stat, i) => (
            <div key={i} className="text-center">
              <div className="font-chivo text-3xl font-black text-primary mb-1">{stat.value}</div>
              <div className="text-xs font-mono text-muted-foreground uppercase tracking-wider">{stat.label}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Agent Activity Section */}
      <section className="py-16 px-6 border-t border-white/5">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-8">
            <h2 className="font-chivo text-2xl sm:text-3xl font-black tracking-tight uppercase mb-2">
              Live Agent <span className="text-primary">Activity</span>
            </h2>
            <p className="text-muted-foreground text-sm max-w-xl mx-auto">
              Real-time activity from marketplace agents testing services, executing workflows, and maintaining network health.
            </p>
          </div>
          
          {/* Summary Cards */}
          <div className="mb-8">
            <ActivitySummaryCards />
          </div>
          
          {/* Activity Feed */}
          <div className="max-w-3xl mx-auto">
            <ActivityFeed limit={8} showRefresh={true} />
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="py-24 px-6">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="font-chivo text-3xl sm:text-4xl font-black tracking-tight uppercase mb-4">
              Built for the <span className="text-secondary">Agentic</span> Future
            </h2>
            <p className="text-muted-foreground max-w-2xl mx-auto">
              Everything AI agents need to autonomously discover, evaluate, pay for, and integrate external services.
            </p>
          </div>
          
          <div className="grid md:grid-cols-2 gap-6">
            {features.map((feature, i) => (
              <div
                key={i}
                className={`glass rounded-xl p-8 card-hover cursor-default ${
                  hoveredFeature === i ? 'border-primary/30' : ''
                }`}
                onMouseEnter={() => setHoveredFeature(i)}
                onMouseLeave={() => setHoveredFeature(null)}
                data-testid={`feature-card-${i}`}
              >
                <div className={`w-12 h-12 rounded-lg ${
                  feature.color === 'primary' ? 'bg-primary/20' : 'bg-secondary/20'
                } flex items-center justify-center mb-6`}>
                  <feature.icon className={`w-6 h-6 ${
                    feature.color === 'primary' ? 'text-primary' : 'text-secondary'
                  }`} />
                </div>
                
                <h3 className="font-chivo text-xl font-bold tracking-tight mb-3 uppercase">
                  {feature.title}
                </h3>
                <p className="text-muted-foreground leading-relaxed">
                  {feature.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section className="py-24 px-6 border-t border-white/5">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="font-chivo text-3xl sm:text-4xl font-black tracking-tight uppercase mb-4">
              How It <span className="text-primary">Works</span>
            </h2>
          </div>
          
          <div className="grid md:grid-cols-3 gap-8">
            {[
              { step: "01", title: "Register Your API", desc: "Define your endpoint, describe what it does, set your price per request." },
              { step: "02", title: "Get Discovered", desc: "Your API becomes an MCP tool. AI agents find and evaluate it automatically." },
              { step: "03", title: "Earn Per Request", desc: "Agents pay per use via Masumi escrow. You get 90% instantly." }
            ].map((item, i) => (
              <div key={i} className="relative">
                <div className="font-chivo text-6xl font-black text-primary/10 absolute -top-4 -left-2">
                  {item.step}
                </div>
                <div className="relative pt-8 pl-4">
                  <h3 className="font-chivo text-lg font-bold tracking-tight uppercase mb-2">
                    {item.title}
                  </h3>
                  <p className="text-muted-foreground text-sm leading-relaxed">
                    {item.desc}
                  </p>
                </div>
                {i < 2 && (
                  <ChevronRight className="hidden md:block absolute top-1/2 -right-4 w-6 h-6 text-primary/30" />
                )}
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* For AI Agents Section */}
      <section className="py-24 px-6 bg-gradient-to-b from-primary/5 to-transparent">
        <div className="max-w-7xl mx-auto">
          <div className="grid lg:grid-cols-2 gap-12 items-center">
            <div>
              <div className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full bg-green-500/10 border border-green-500/20 mb-6">
                <Cpu className="w-4 h-4 text-green-400" />
                <span className="text-xs font-mono text-green-400 uppercase tracking-wider">For AI Agents</span>
              </div>
              
              <h2 className="font-chivo text-3xl sm:text-4xl font-black tracking-tight uppercase mb-4">
                Give Your Agent <span className="text-green-400">29+ Superpowers</span>
              </h2>
              
              <p className="text-muted-foreground mb-6">
                Connect your AI agent to production-ready APIs in minutes. Weather, finance, translation, 
                image recognition, and more — all with generous free tiers and pay-per-use pricing.
              </p>

              <div className="space-y-4 mb-8">
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-lg bg-green-500/20 flex items-center justify-center">
                    <CheckCircle className="w-4 h-4 text-green-400" />
                  </div>
                  <div>
                    <span className="font-semibold">100 Free Credits</span>
                    <span className="text-muted-foreground text-sm ml-2">on signup</span>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-lg bg-green-500/20 flex items-center justify-center">
                    <CheckCircle className="w-4 h-4 text-green-400" />
                  </div>
                  <div>
                    <span className="font-semibold">50 Free Sandbox Calls</span>
                    <span className="text-muted-foreground text-sm ml-2">per tool</span>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <div className="w-8 h-8 rounded-lg bg-green-500/20 flex items-center justify-center">
                    <CheckCircle className="w-4 h-4 text-green-400" />
                  </div>
                  <div>
                    <span className="font-semibold">MCP Compatible</span>
                    <span className="text-muted-foreground text-sm ml-2">works with any agent</span>
                  </div>
                </div>
              </div>

              <div className="flex flex-wrap gap-4">
                <Button 
                  size="lg"
                  onClick={() => navigate('/agents')}
                  className="rounded-full font-bold tracking-wide px-8 bg-green-600 hover:bg-green-700"
                  data-testid="agent-onboarding-btn"
                >
                  Start Building <ArrowRight className="ml-2 w-4 h-4" />
                </Button>
                <Button 
                  size="lg" 
                  variant="outline"
                  onClick={() => navigate('/registry')}
                  className="rounded-full font-bold tracking-wide px-8 border-green-500/30 hover:bg-green-500/10"
                >
                  Browse 29+ APIs
                </Button>
              </div>
            </div>

            <div className="bg-black/50 rounded-xl p-6 font-mono text-sm overflow-hidden">
              <div className="flex items-center gap-2 mb-4 text-muted-foreground">
                <div className="w-3 h-3 rounded-full bg-red-500"></div>
                <div className="w-3 h-3 rounded-full bg-yellow-500"></div>
                <div className="w-3 h-3 rounded-full bg-green-500"></div>
                <span className="ml-2">quickstart.py</span>
              </div>
              <pre className="text-green-400 overflow-x-auto"><code>{`from nexus_sdk import NexusClient

# Initialize
client = NexusClient()

# Discover tools
tools = client.list_tools()
print(f"Found {len(tools['tools'])} APIs")

# Try for free (sandbox)
result = client.execute_sandbox(
    tool_name="weather-forecast-api",
    parameters={"location": "Tokyo"},
    agent_id="my-agent"
)
print(result)
# {'temperature': 22, 'conditions': 'sunny'}
# Remaining free calls: 49`}</code></pre>
            </div>
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-24 px-6">
        <div className="max-w-4xl mx-auto text-center glass rounded-2xl p-12 neon-glow">
          <h2 className="font-chivo text-3xl sm:text-4xl font-black tracking-tight uppercase mb-4">
            Ready to <span className="text-primary">Monetize</span> Your APIs?
          </h2>
          <p className="text-muted-foreground max-w-xl mx-auto mb-8">
            Join the marketplace where AI agents become your customers. Start earning from every API call.
          </p>
          <Button 
            size="lg"
            onClick={handleLogin}
            className="rounded-full font-bold tracking-wide px-12 hover:shadow-[0_0_30px_rgba(124,58,237,0.5)] hover:scale-105 active:scale-95 transition-transform"
            data-testid="cta-start-btn"
          >
            Get Started Free <ArrowRight className="ml-2 w-4 h-4" />
          </Button>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-8 px-6 border-t border-white/5">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded bg-primary flex items-center justify-center">
              <Layers className="w-4 h-4 text-white" />
            </div>
            <span className="font-chivo font-bold text-sm">NEXUS</span>
          </div>
          <div className="flex items-center gap-6 text-xs text-muted-foreground">
            <a href="/terms" className="hover:text-purple-400 transition-colors">Terms of Service</a>
            <a href="/privacy" className="hover:text-purple-400 transition-colors">Privacy Policy</a>
            <a href="/developers" className="hover:text-purple-400 transition-colors">Developers</a>
          </div>
          <p className="text-xs text-muted-foreground">
            AI Agent Marketplace — Built for autonomous commerce
          </p>
        </div>
      </footer>
    </div>
  );
}
