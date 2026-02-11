import { Badge } from "./ui/badge";
import { 
  MessageSquare, 
  Users, 
  Radio, 
  UserCheck,
  Zap,
  FlaskConical,
  FileJson
} from "lucide-react";

const PROTOCOL_CONFIG = {
  mcp: {
    label: "MCP",
    color: "bg-primary/20 text-primary border-primary/30",
    icon: Zap,
    tooltip: "Model Context Protocol"
  },
  x402: {
    label: "x402",
    color: "bg-yellow-500/20 text-yellow-400 border-yellow-500/30",
    icon: Zap,
    tooltip: "x402 Payment Protocol"
  },
  acp: {
    label: "ACP",
    color: "bg-blue-500/20 text-blue-400 border-blue-500/30",
    icon: MessageSquare,
    tooltip: "Agent Communication Protocol"
  },
  a2a: {
    label: "A2A",
    color: "bg-purple-500/20 text-purple-400 border-purple-500/30",
    icon: Users,
    tooltip: "Agent-to-Agent Protocol"
  },
  anp: {
    label: "ANP",
    color: "bg-orange-500/20 text-orange-400 border-orange-500/30",
    icon: Radio,
    tooltip: "Agent Network Protocol"
  },
  aitp: {
    label: "AITP",
    color: "bg-cyan-500/20 text-cyan-400 border-cyan-500/30",
    icon: Zap,
    tooltip: "AI Transaction Protocol"
  },
  agents_json: {
    label: "agents.json",
    color: "bg-amber-500/20 text-amber-400 border-amber-500/30",
    icon: FileJson,
    tooltip: "Agent Discovery Manifest"
  },
  agui: {
    label: "AG-UI",
    color: "bg-green-500/20 text-green-400 border-green-500/30",
    icon: UserCheck,
    tooltip: "Agent-User Interaction"
  }
};

export function ProtocolBadges({ service, compact = false }) {
  // Get protocols from either the protocols object or individual fields
  const protocols = service.protocols || {
    mcp: service.mcp_compatible,
    x402: service.x402_enabled,
    acp: service.acp_enabled,
    a2a: service.a2a_enabled,
    anp: service.anp_enabled,
    aitp: service.aitp_enabled,
    agents_json: service.agents_json_enabled,
    agui: service.agui_enabled
  };

  const activeProtocols = Object.entries(protocols)
    .filter(([_, enabled]) => enabled)
    .map(([key]) => key);

  if (activeProtocols.length === 0) {
    return null;
  }

  if (compact) {
    return (
      <div className="flex flex-wrap gap-1">
        {activeProtocols.map((protocol) => {
          const config = PROTOCOL_CONFIG[protocol];
          if (!config) return null;
          const Icon = config.icon;
          return (
            <Badge 
              key={protocol}
              className={`${config.color} text-[10px] px-1.5 py-0 font-mono`}
              title={config.tooltip}
            >
              <Icon className="w-2.5 h-2.5 mr-0.5" />
              {config.label}
            </Badge>
          );
        })}
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <p className="text-xs text-muted-foreground uppercase tracking-wider">Protocols</p>
      <div className="flex flex-wrap gap-1.5">
        {activeProtocols.map((protocol) => {
          const config = PROTOCOL_CONFIG[protocol];
          if (!config) return null;
          const Icon = config.icon;
          return (
            <Badge 
              key={protocol}
              className={`${config.color} text-xs px-2 py-0.5`}
              title={config.tooltip}
            >
              <Icon className="w-3 h-3 mr-1" />
              {config.label}
            </Badge>
          );
        })}
      </div>
    </div>
  );
}

export function ProtocolIndicator({ protocol, enabled, showLabel = true }) {
  const config = PROTOCOL_CONFIG[protocol];
  if (!config || !enabled) return null;
  
  const Icon = config.icon;
  
  return (
    <span 
      className={`inline-flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] ${config.color}`}
      title={config.tooltip}
    >
      <Icon className="w-3 h-3" />
      {showLabel && config.label}
    </span>
  );
}
