import { useState, useEffect } from "react";
import { useTranslation } from "react-i18next";
import { Button } from "./ui/button";
import { Input } from "./ui/input";
import { Label } from "./ui/label";
import { Badge } from "./ui/badge";
import { Switch } from "./ui/switch";
import { Textarea } from "./ui/textarea";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "./ui/card";
import { 
  Github, 
  FileJson, 
  Box, 
  Loader2, 
  CheckCircle, 
  AlertCircle,
  ExternalLink,
  Star,
  GitFork,
  Code,
  Sparkles,
  RefreshCw,
  Download
} from "lucide-react";
import { toast } from "sonner";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export function IntegrationsSection({ formData, setFormData, isEditing = false }) {
  const { t } = useTranslation();
  const [githubLoading, setGithubLoading] = useState(false);
  const [openapiLoading, setOpenapiLoading] = useState(false);
  const [huggingfaceLoading, setHuggingfaceLoading] = useState(false);
  const [snippetsLoading, setSnippetsLoading] = useState(false);
  const [githubStatus, setGithubStatus] = useState(null); // 'success', 'error', 'manual'
  const [openapiStatus, setOpenapiStatus] = useState(null);

  // Fetch GitHub metadata when URL changes
  const fetchGithubMetadata = async () => {
    if (!formData.github_repo_url) return;
    
    setGithubLoading(true);
    setGithubStatus(null);
    
    try {
      const res = await fetch(`${API}/integrations/github/metadata?repo_url=${encodeURIComponent(formData.github_repo_url)}`);
      const data = await res.json();
      
      if (data.success) {
        setFormData(prev => ({
          ...prev,
          github_metadata: {
            ...data.metadata,
            is_manual: false
          }
        }));
        setGithubStatus('success');
        toast.success("GitHub metadata fetched");
      } else {
        setGithubStatus('manual');
        toast.info(data.error || "Manual entry required");
      }
    } catch (error) {
      setGithubStatus('manual');
      toast.error("Failed to fetch GitHub metadata");
    } finally {
      setGithubLoading(false);
    }
  };

  // Import from GitHub README
  const importFromReadme = async () => {
    if (!formData.github_repo_url) return;
    
    setGithubLoading(true);
    try {
      const res = await fetch(`${API}/integrations/github/readme?repo_url=${encodeURIComponent(formData.github_repo_url)}`);
      const data = await res.json();
      
      if (data.success && data.title) {
        setFormData(prev => ({
          ...prev,
          name: prev.name || data.title,
          description: prev.description || data.description
        }));
        toast.success("Imported from README");
      } else {
        toast.error("Could not extract info from README");
      }
    } catch (error) {
      toast.error("Failed to fetch README");
    } finally {
      setGithubLoading(false);
    }
  };

  // Validate OpenAPI spec
  const validateOpenApiSpec = async () => {
    if (!formData.openapi_spec_url) return;
    
    setOpenapiLoading(true);
    setOpenapiStatus(null);
    
    try {
      const res = await fetch(`${API}/integrations/openapi/validate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ spec_url: formData.openapi_spec_url })
      });
      const data = await res.json();
      
      if (data.success && data.validation.is_valid) {
        setFormData(prev => ({
          ...prev,
          openapi_spec: data.spec
        }));
        setOpenapiStatus('success');
        toast.success(`OpenAPI validated: ${data.validation.endpoints_count} endpoints found`);
      } else {
        setOpenapiStatus('error');
        toast.error(data.error || "Invalid OpenAPI spec");
      }
    } catch (error) {
      setOpenapiStatus('error');
      toast.error("Failed to validate OpenAPI spec");
    } finally {
      setOpenapiLoading(false);
    }
  };

  // Fetch Hugging Face metadata
  const fetchHuggingFaceMetadata = async () => {
    const modelId = formData.huggingface_model_id;
    const spaceId = formData.huggingface_space_id;
    
    if (!modelId && !spaceId) return;
    
    setHuggingfaceLoading(true);
    try {
      if (modelId) {
        const res = await fetch(`${API}/integrations/huggingface/model?model_id=${encodeURIComponent(modelId)}`);
        const data = await res.json();
        if (data.success) {
          setFormData(prev => ({
            ...prev,
            huggingface_metadata: { ...prev.huggingface_metadata, model: data.metadata }
          }));
          toast.success("Model metadata fetched");
        }
      }
      if (spaceId) {
        const res = await fetch(`${API}/integrations/huggingface/space?space_id=${encodeURIComponent(spaceId)}`);
        const data = await res.json();
        if (data.success) {
          setFormData(prev => ({
            ...prev,
            huggingface_metadata: { ...prev.huggingface_metadata, space: data.metadata }
          }));
          toast.success("Space metadata fetched");
        }
      }
    } catch (error) {
      toast.error("Failed to fetch Hugging Face metadata");
    } finally {
      setHuggingfaceLoading(false);
    }
  };

  // Generate framework snippets
  const generateSnippets = async () => {
    if (!formData.name || !formData.endpoint_url) {
      toast.error("Service name and endpoint required");
      return;
    }
    
    setSnippetsLoading(true);
    try {
      const res = await fetch(`${API}/integrations/generate-snippets`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          service_name: formData.name,
          endpoint_url: formData.endpoint_url,
          description: formData.description || "API service"
        })
      });
      const data = await res.json();
      
      setFormData(prev => ({
        ...prev,
        langchain_snippet: data.langchain_snippet,
        llamaindex_snippet: data.llamaindex_snippet
      }));
      toast.success("Code snippets generated");
    } catch (error) {
      toast.error("Failed to generate snippets");
    } finally {
      setSnippetsLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Tier 1: Developer Integrations */}
      <div className="space-y-4">
        <h3 className="font-chivo text-lg font-bold uppercase tracking-tight flex items-center gap-2">
          <Code className="w-5 h-5 text-primary" />
          Developer Integrations
        </h3>
        <p className="text-sm text-muted-foreground">
          Connect your service to developer ecosystems for increased visibility and credibility.
        </p>

        {/* GitHub Integration */}
        <Card className="glass border-white/5">
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              <Github className="w-5 h-5" />
              GitHub Repository
            </CardTitle>
            <CardDescription>
              Link your repository to display metadata and establish credibility
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex gap-2">
              <div className="flex-1">
                <Input
                  placeholder="https://github.com/owner/repo"
                  value={formData.github_repo_url || ""}
                  onChange={(e) => setFormData(prev => ({ ...prev, github_repo_url: e.target.value }))}
                  className="bg-black/30 border-white/10"
                  data-testid="github-url-input"
                />
              </div>
              <Button
                type="button"
                variant="outline"
                onClick={fetchGithubMetadata}
                disabled={!formData.github_repo_url || githubLoading}
                className="rounded-full"
                data-testid="fetch-github-btn"
              >
                {githubLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
              </Button>
              <Button
                type="button"
                variant="outline"
                onClick={importFromReadme}
                disabled={!formData.github_repo_url || githubLoading}
                className="rounded-full"
                title="Import name/description from README"
                data-testid="import-readme-btn"
              >
                <Download className="w-4 h-4" />
              </Button>
            </div>

            {/* GitHub Status */}
            {githubStatus === 'success' && formData.github_metadata && (
              <div className="p-3 rounded-lg bg-green-500/10 border border-green-500/20">
                <div className="flex items-center gap-2 mb-2">
                  <CheckCircle className="w-4 h-4 text-green-400" />
                  <span className="text-sm font-medium text-green-400">Live metadata fetched</span>
                </div>
                <div className="flex flex-wrap gap-3 text-sm">
                  <div className="flex items-center gap-1">
                    <Star className="w-4 h-4 text-yellow-400" />
                    <span>{formData.github_metadata.stars?.toLocaleString()}</span>
                  </div>
                  <div className="flex items-center gap-1">
                    <GitFork className="w-4 h-4 text-muted-foreground" />
                    <span>{formData.github_metadata.forks?.toLocaleString()}</span>
                  </div>
                  {formData.github_metadata.language && (
                    <Badge variant="outline" className="badge-tech">{formData.github_metadata.language}</Badge>
                  )}
                  {formData.github_metadata.license && (
                    <Badge variant="outline">{formData.github_metadata.license}</Badge>
                  )}
                </div>
              </div>
            )}

            {githubStatus === 'manual' && (
              <div className="p-3 rounded-lg bg-yellow-500/10 border border-yellow-500/20">
                <div className="flex items-center gap-2 mb-3">
                  <AlertCircle className="w-4 h-4 text-yellow-400" />
                  <span className="text-sm text-yellow-400">Manual entry required</span>
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <Label className="text-xs">Stars</Label>
                    <Input
                      type="number"
                      placeholder="0"
                      value={formData.github_metadata?.stars || ""}
                      onChange={(e) => setFormData(prev => ({
                        ...prev,
                        github_metadata: { ...prev.github_metadata, stars: parseInt(e.target.value) || 0, is_manual: true }
                      }))}
                      className="bg-black/30 border-white/10"
                    />
                  </div>
                  <div>
                    <Label className="text-xs">Language</Label>
                    <Input
                      placeholder="TypeScript"
                      value={formData.github_metadata?.language || ""}
                      onChange={(e) => setFormData(prev => ({
                        ...prev,
                        github_metadata: { ...prev.github_metadata, language: e.target.value, is_manual: true }
                      }))}
                      className="bg-black/30 border-white/10"
                    />
                  </div>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* OpenAPI Integration */}
        <Card className="glass border-white/5">
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              <FileJson className="w-5 h-5 text-green-400" />
              OpenAPI / Swagger Specification
            </CardTitle>
            <CardDescription>
              Provide interactive API documentation for developers
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex gap-2">
              <div className="flex-1">
                <Input
                  placeholder="https://api.example.com/openapi.json"
                  value={formData.openapi_spec_url || ""}
                  onChange={(e) => setFormData(prev => ({ ...prev, openapi_spec_url: e.target.value }))}
                  className="bg-black/30 border-white/10"
                  data-testid="openapi-url-input"
                />
              </div>
              <Button
                type="button"
                variant="outline"
                onClick={validateOpenApiSpec}
                disabled={!formData.openapi_spec_url || openapiLoading}
                className="rounded-full"
                data-testid="validate-openapi-btn"
              >
                {openapiLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : "Validate"}
              </Button>
            </div>

            {openapiStatus === 'success' && (
              <div className="p-3 rounded-lg bg-green-500/10 border border-green-500/20">
                <div className="flex items-center gap-2">
                  <CheckCircle className="w-4 h-4 text-green-400" />
                  <span className="text-sm text-green-400">
                    OpenAPI spec validated - Interactive docs will be available
                  </span>
                </div>
              </div>
            )}

            {openapiStatus === 'error' && (
              <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/20">
                <div className="flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 text-red-400" />
                  <span className="text-sm text-red-400">Invalid OpenAPI specification</span>
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        {/* Postman Integration */}
        <Card className="glass border-white/5">
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              <Box className="w-5 h-5 text-orange-400" />
              Postman Collection
            </CardTitle>
            <CardDescription>
              Enable "Run in Postman" for easy API testing
            </CardDescription>
          </CardHeader>
          <CardContent>
            <Input
              placeholder="https://www.postman.com/collections/..."
              value={formData.postman_collection_url || ""}
              onChange={(e) => setFormData(prev => ({ ...prev, postman_collection_url: e.target.value }))}
              className="bg-black/30 border-white/10"
              data-testid="postman-url-input"
            />
          </CardContent>
        </Card>
      </div>

      {/* Tier 2: AI Agent Ecosystem */}
      <div className="space-y-4 pt-4 border-t border-white/10">
        <h3 className="font-chivo text-lg font-bold uppercase tracking-tight flex items-center gap-2">
          <Sparkles className="w-5 h-5 text-secondary" />
          AI Agent Ecosystem
        </h3>
        <p className="text-sm text-muted-foreground">
          Target AI agent builders with framework compatibility and tooling integrations.
        </p>

        {/* MCP Compatibility */}
        <Card className="glass border-white/5">
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              <Box className="w-5 h-5 text-purple-400" />
              Model Context Protocol (MCP)
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3">
            <div className="flex items-center justify-between">
              <Label>MCP Compatible</Label>
              <Switch
                checked={formData.mcp_compatible || false}
                onCheckedChange={(checked) => setFormData(prev => ({ ...prev, mcp_compatible: checked }))}
                data-testid="mcp-compatible-switch"
              />
            </div>
            {formData.mcp_compatible && (
              <Input
                placeholder="MCP Server Name (optional)"
                value={formData.mcp_server_name || ""}
                onChange={(e) => setFormData(prev => ({ ...prev, mcp_server_name: e.target.value }))}
                className="bg-black/30 border-white/10"
              />
            )}
          </CardContent>
        </Card>

        {/* Framework Compatibility */}
        <Card className="glass border-white/5">
          <CardHeader className="pb-3">
            <CardTitle className="text-base">Framework Compatibility</CardTitle>
            <CardDescription>
              Generate usage snippets for popular agent frameworks
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <img src="https://python.langchain.com/img/brand/wordmark.png" alt="LangChain" className="h-5 opacity-80" onError={(e) => e.target.style.display='none'} />
                <span className="font-medium">LangChain</span>
              </div>
              <Switch
                checked={formData.langchain_compatible || false}
                onCheckedChange={(checked) => setFormData(prev => ({ ...prev, langchain_compatible: checked }))}
                data-testid="langchain-switch"
              />
            </div>

            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="font-medium">LlamaIndex</span>
              </div>
              <Switch
                checked={formData.llamaindex_compatible || false}
                onCheckedChange={(checked) => setFormData(prev => ({ ...prev, llamaindex_compatible: checked }))}
                data-testid="llamaindex-switch"
              />
            </div>

            {(formData.langchain_compatible || formData.llamaindex_compatible) && (
              <Button
                type="button"
                variant="outline"
                onClick={generateSnippets}
                disabled={snippetsLoading}
                className="w-full rounded-full"
                data-testid="generate-snippets-btn"
              >
                {snippetsLoading ? (
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                ) : (
                  <Code className="w-4 h-4 mr-2" />
                )}
                Generate Code Snippets
              </Button>
            )}

            {formData.langchain_snippet && (
              <div>
                <Label className="text-xs text-muted-foreground">LangChain Snippet</Label>
                <Textarea
                  value={formData.langchain_snippet}
                  onChange={(e) => setFormData(prev => ({ ...prev, langchain_snippet: e.target.value }))}
                  className="font-mono text-xs bg-black/30 border-white/10 h-32"
                />
              </div>
            )}

            {formData.llamaindex_snippet && (
              <div>
                <Label className="text-xs text-muted-foreground">LlamaIndex Snippet</Label>
                <Textarea
                  value={formData.llamaindex_snippet}
                  onChange={(e) => setFormData(prev => ({ ...prev, llamaindex_snippet: e.target.value }))}
                  className="font-mono text-xs bg-black/30 border-white/10 h-32"
                />
              </div>
            )}
          </CardContent>
        </Card>

        {/* Hugging Face Integration */}
        <Card className="glass border-white/5">
          <CardHeader className="pb-3">
            <CardTitle className="text-base flex items-center gap-2">
              <span className="text-lg">🤗</span>
              Hugging Face
            </CardTitle>
            <CardDescription>
              Link to related models or Spaces
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-3">
            <div>
              <Label className="text-xs">Model ID</Label>
              <div className="flex gap-2">
                <Input
                  placeholder="organization/model-name"
                  value={formData.huggingface_model_id || ""}
                  onChange={(e) => setFormData(prev => ({ ...prev, huggingface_model_id: e.target.value }))}
                  className="bg-black/30 border-white/10"
                  data-testid="huggingface-model-input"
                />
              </div>
            </div>
            <div>
              <Label className="text-xs">Space ID</Label>
              <div className="flex gap-2">
                <Input
                  placeholder="organization/space-name"
                  value={formData.huggingface_space_id || ""}
                  onChange={(e) => setFormData(prev => ({ ...prev, huggingface_space_id: e.target.value }))}
                  className="bg-black/30 border-white/10"
                  data-testid="huggingface-space-input"
                />
                <Button
                  type="button"
                  variant="outline"
                  onClick={fetchHuggingFaceMetadata}
                  disabled={(!formData.huggingface_model_id && !formData.huggingface_space_id) || huggingfaceLoading}
                  className="rounded-full"
                  data-testid="fetch-huggingface-btn"
                >
                  {huggingfaceLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : <RefreshCw className="w-4 h-4" />}
                </Button>
              </div>
            </div>

            {formData.huggingface_metadata?.model && (
              <div className="p-3 rounded-lg bg-yellow-500/10 border border-yellow-500/20">
                <div className="flex items-center gap-2 text-sm">
                  <span>Downloads: {formData.huggingface_metadata.model.downloads?.toLocaleString()}</span>
                  <span>•</span>
                  <span>Pipeline: {formData.huggingface_metadata.model.pipeline_tag}</span>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
