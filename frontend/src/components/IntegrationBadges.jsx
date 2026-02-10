import { Badge } from "./ui/badge";
import { Button } from "./ui/button";
import { 
  Github, 
  FileJson, 
  Box, 
  Star, 
  ExternalLink,
  Code,
  Cpu,
  Sparkles
} from "lucide-react";

export function IntegrationBadges({ service, compact = false }) {
  const badges = [];

  // GitHub badge
  if (service.github_repo_url) {
    const meta = service.github_metadata || {};
    badges.push({
      key: "github",
      icon: <Github className="w-3 h-3" />,
      label: compact ? "" : "GitHub",
      sublabel: meta.stars ? `${meta.stars.toLocaleString()} ★` : null,
      url: service.github_repo_url,
      className: "bg-gray-800/50 hover:bg-gray-700/50 border-gray-600/30",
      isManual: meta.is_manual
    });
  }

  // OpenAPI badge
  if (service.openapi_spec || service.openapi_spec_url) {
    badges.push({
      key: "openapi",
      icon: <FileJson className="w-3 h-3 text-green-400" />,
      label: compact ? "" : "OpenAPI",
      sublabel: service.openapi_spec ? "Interactive Docs" : "Spec",
      className: "bg-green-500/10 hover:bg-green-500/20 border-green-500/30 text-green-400"
    });
  }

  // Postman badge
  if (service.postman_collection_url) {
    badges.push({
      key: "postman",
      icon: <Box className="w-3 h-3 text-orange-400" />,
      label: compact ? "" : "Postman",
      url: service.postman_collection_url,
      className: "bg-orange-500/10 hover:bg-orange-500/20 border-orange-500/30 text-orange-400"
    });
  }

  // MCP badge
  if (service.mcp_compatible || service.mcp_server_name) {
    badges.push({
      key: "mcp",
      icon: <Cpu className="w-3 h-3 text-purple-400" />,
      label: compact ? "" : "MCP",
      sublabel: service.mcp_server_name || "Compatible",
      className: "bg-purple-500/10 hover:bg-purple-500/20 border-purple-500/30 text-purple-400"
    });
  }

  // LangChain badge
  if (service.langchain_compatible) {
    badges.push({
      key: "langchain",
      icon: <Code className="w-3 h-3 text-blue-400" />,
      label: compact ? "" : "LangChain",
      className: "bg-blue-500/10 hover:bg-blue-500/20 border-blue-500/30 text-blue-400"
    });
  }

  // LlamaIndex badge
  if (service.llamaindex_compatible) {
    badges.push({
      key: "llamaindex",
      icon: <Sparkles className="w-3 h-3 text-pink-400" />,
      label: compact ? "" : "LlamaIndex",
      className: "bg-pink-500/10 hover:bg-pink-500/20 border-pink-500/30 text-pink-400"
    });
  }

  // Hugging Face badge
  if (service.huggingface_model_id || service.huggingface_space_id) {
    badges.push({
      key: "huggingface",
      icon: <span className="text-xs">🤗</span>,
      label: compact ? "" : "Hugging Face",
      url: service.huggingface_model_id 
        ? `https://huggingface.co/${service.huggingface_model_id}`
        : `https://huggingface.co/spaces/${service.huggingface_space_id}`,
      className: "bg-yellow-500/10 hover:bg-yellow-500/20 border-yellow-500/30 text-yellow-400"
    });
  }

  // x402 badge
  if (service.x402_enabled) {
    badges.push({
      key: "x402",
      icon: <span className="text-xs font-bold">x402</span>,
      label: compact ? "" : service.x402_network,
      sublabel: service.x402scan_verified ? "Verified" : null,
      className: service.x402scan_verified 
        ? "bg-green-500/10 hover:bg-green-500/20 border-green-500/30 text-green-400"
        : "bg-cyan-500/10 hover:bg-cyan-500/20 border-cyan-500/30 text-cyan-400"
    });
  }

  if (badges.length === 0) return null;

  return (
    <div className="flex flex-wrap gap-1.5" data-testid="integration-badges">
      {badges.map((badge) => (
        badge.url ? (
          <a
            key={badge.key}
            href={badge.url}
            target="_blank"
            rel="noopener noreferrer"
            className={`inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs border transition-colors ${badge.className}`}
            data-testid={`badge-${badge.key}`}
          >
            {badge.icon}
            {badge.label && <span>{badge.label}</span>}
            {badge.sublabel && <span className="opacity-70">{badge.sublabel}</span>}
            <ExternalLink className="w-2.5 h-2.5 opacity-50" />
          </a>
        ) : (
          <Badge
            key={badge.key}
            variant="outline"
            className={`${badge.className} gap-1`}
            data-testid={`badge-${badge.key}`}
          >
            {badge.icon}
            {badge.label && <span>{badge.label}</span>}
            {badge.sublabel && <span className="opacity-70">{badge.sublabel}</span>}
            {badge.isManual && <span className="opacity-50 text-[10px]">(manual)</span>}
          </Badge>
        )
      ))}
    </div>
  );
}

// Detailed view for service detail page
export function IntegrationDetails({ service }) {
  if (!service) return null;

  return (
    <div className="space-y-4">
      {/* GitHub Section */}
      {service.github_repo_url && (
        <div className="p-4 rounded-lg bg-white/5 border border-white/10">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2">
              <Github className="w-5 h-5" />
              <span className="font-medium">GitHub Repository</span>
              {service.github_metadata?.is_manual && (
                <Badge variant="outline" className="text-xs">Manual</Badge>
              )}
            </div>
            <a
              href={service.github_repo_url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-primary hover:underline flex items-center gap-1 text-sm"
            >
              View <ExternalLink className="w-3 h-3" />
            </a>
          </div>
          {service.github_metadata && (
            <div className="flex flex-wrap gap-4 text-sm text-muted-foreground">
              <div className="flex items-center gap-1">
                <Star className="w-4 h-4 text-yellow-400" />
                <span>{service.github_metadata.stars?.toLocaleString() || 0} stars</span>
              </div>
              {service.github_metadata.language && (
                <Badge variant="outline" className="badge-tech">
                  {service.github_metadata.language}
                </Badge>
              )}
              {service.github_metadata.license && (
                <Badge variant="outline">{service.github_metadata.license}</Badge>
              )}
              {service.github_metadata.last_updated && (
                <span className="text-xs">
                  Updated: {new Date(service.github_metadata.last_updated).toLocaleDateString()}
                </span>
              )}
            </div>
          )}
        </div>
      )}

      {/* Postman Section */}
      {service.postman_collection_url && (
        <div className="p-4 rounded-lg bg-orange-500/10 border border-orange-500/20">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Box className="w-5 h-5 text-orange-400" />
              <span className="font-medium">Postman Collection</span>
            </div>
            <Button
              variant="outline"
              size="sm"
              className="rounded-full border-orange-500/30 hover:bg-orange-500/20"
              onClick={() => window.open(service.postman_collection_url, '_blank')}
            >
              Run in Postman
              <ExternalLink className="w-3 h-3 ml-1" />
            </Button>
          </div>
        </div>
      )}

      {/* Framework Snippets */}
      {(service.langchain_snippet || service.llamaindex_snippet) && (
        <div className="space-y-3">
          <h4 className="font-medium flex items-center gap-2">
            <Code className="w-4 h-4" />
            Usage Snippets
          </h4>
          
          {service.langchain_snippet && (
            <div>
              <div className="flex items-center gap-2 mb-2">
                <Badge className="bg-blue-500/20 text-blue-400 border-blue-500/30">LangChain</Badge>
              </div>
              <pre className="p-3 rounded-lg bg-black/50 border border-white/10 overflow-x-auto text-xs font-mono">
                {service.langchain_snippet}
              </pre>
            </div>
          )}
          
          {service.llamaindex_snippet && (
            <div>
              <div className="flex items-center gap-2 mb-2">
                <Badge className="bg-pink-500/20 text-pink-400 border-pink-500/30">LlamaIndex</Badge>
              </div>
              <pre className="p-3 rounded-lg bg-black/50 border border-white/10 overflow-x-auto text-xs font-mono">
                {service.llamaindex_snippet}
              </pre>
            </div>
          )}
        </div>
      )}

      {/* Hugging Face */}
      {(service.huggingface_model_id || service.huggingface_space_id) && (
        <div className="p-4 rounded-lg bg-yellow-500/10 border border-yellow-500/20">
          <div className="flex items-center gap-2 mb-2">
            <span className="text-lg">🤗</span>
            <span className="font-medium">Hugging Face</span>
          </div>
          <div className="flex flex-wrap gap-2">
            {service.huggingface_model_id && (
              <a
                href={`https://huggingface.co/${service.huggingface_model_id}`}
                target="_blank"
                rel="noopener noreferrer"
                className="text-sm text-yellow-400 hover:underline flex items-center gap-1"
              >
                Model: {service.huggingface_model_id}
                <ExternalLink className="w-3 h-3" />
              </a>
            )}
            {service.huggingface_space_id && (
              <a
                href={`https://huggingface.co/spaces/${service.huggingface_space_id}`}
                target="_blank"
                rel="noopener noreferrer"
                className="text-sm text-yellow-400 hover:underline flex items-center gap-1"
              >
                Space: {service.huggingface_space_id}
                <ExternalLink className="w-3 h-3" />
              </a>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
