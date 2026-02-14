import { useState, useEffect } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Textarea } from "../components/ui/textarea";
import { 
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "../components/ui/select";
import { 
  Layers, 
  ArrowLeft,
  Save,
  Code2,
  DollarSign,
  FileJson,
  Tag,
  Sparkles,
  Wand2,
  Loader2,
  Gauge,
  Link2,
  FlaskConical,
  Zap,
  Info,
  MessageSquare,
  Users,
  Radio,
  UserCheck,
  Network,
  Shield,
  Wallet,
  AlertCircle
} from "lucide-react";
import { toast } from "sonner";
import { IntegrationsSection } from "../components/IntegrationsSection";
import { Switch } from "../components/ui/switch";
import { Checkbox } from "../components/ui/checkbox";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

const SANDBOX_CALL_LIMITS = [5, 10, 25, 50];
const SANDBOX_RATE_LIMITS = [1, 3, 5, 10];

const CATEGORIES = [
  { value: "general", label: "General" },
  { value: "ai", label: "AI & ML" },
  { value: "data", label: "Data Processing" },
  { value: "utility", label: "Utility" },
  { value: "finance", label: "Finance" },
  { value: "communication", label: "Communication" },
  { value: "search", label: "Search & Discovery" },
];

export default function RegisterService() {
  const navigate = useNavigate();
  const { serviceId } = useParams();
  const isEditing = Boolean(serviceId);

  const [loading, setLoading] = useState(false);
  const [aiLoading, setAiLoading] = useState(false);
  const [formData, setFormData] = useState({
    name: "",
    description: "",
    endpoint_url: "",
    input_schema: "{}",
    output_schema: "{}",
    price_per_request: 1,
    category: "general",
    tags: "",
    rate_limits: {
      requests_per_minute: 60,
      requests_per_hour: 1000,
      requests_per_day: 10000
    },
    // Sandbox Mode (Try Before You Buy)
    sandbox_enabled: false,
    sandbox_call_limit: 10,
    sandbox_rate_limit: 5,
    sandbox_endpoints: [],
    // ACP - Agent Communication Protocol
    acp_enabled: false,
    acp_endpoint: "",
    acp_capabilities: [],
    // A2A - Agent-to-Agent Protocol
    a2a_enabled: false,
    a2a_endpoint: "",
    a2a_callable_by: ["any"],
    a2a_can_call: [],
    // ANP - Agent Network Protocol
    anp_enabled: false,
    anp_broadcast_events: [],
    // AITP - AI Transaction Protocol
    aitp_enabled: false,
    aitp_endpoint: "",
    // agents.json Configuration
    agents_json_enabled: false,
    agents_json_mode: "auto", // auto, custom_url, custom_content
    agents_json_url: "",
    // AG-UI - Agent-User Interaction Protocol
    agui_enabled: false,
    agui_endpoint: "",
    agui_requires_approval: false,
    agui_preview_url: "",
    // Tier 1: Developer Integrations
    github_repo_url: "",
    github_metadata: null,
    openapi_spec_url: "",
    openapi_spec: null,
    postman_collection_url: "",
    // Tier 2: AI Agent Ecosystem
    mcp_compatible: false,
    mcp_server_name: "",
    langchain_compatible: false,
    langchain_snippet: "",
    llamaindex_compatible: false,
    llamaindex_snippet: "",
    huggingface_model_id: "",
    huggingface_space_id: "",
    huggingface_metadata: null,
    // x402 Non-Custodial Payments
    x402_enabled: false,
    provider_wallet_address: "",
    preferred_chain: "base"
  });

  useEffect(() => {
    if (isEditing) {
      fetchService();
    }
  }, [serviceId]);

  const fetchService = async () => {
    try {
      const res = await fetch(`${API}/services/${serviceId}`, { credentials: "include" });
      if (res.ok) {
        const data = await res.json();
        setFormData({
          name: data.name,
          description: data.description,
          endpoint_url: data.endpoint_url,
          input_schema: JSON.stringify(data.input_schema, null, 2),
          output_schema: JSON.stringify(data.output_schema, null, 2),
          price_per_request: data.price_per_request,
          category: data.category,
          tags: data.tags?.join(", ") || "",
          rate_limits: data.rate_limits || {
            requests_per_minute: 60,
            requests_per_hour: 1000,
            requests_per_day: 10000
          },
          // Sandbox Mode
          sandbox_enabled: data.sandbox_enabled || false,
          sandbox_call_limit: data.sandbox_call_limit || 10,
          sandbox_rate_limit: data.sandbox_rate_limit || 5,
          sandbox_endpoints: data.sandbox_endpoints || [],
          // ACP - Agent Communication Protocol
          acp_enabled: data.acp_enabled || false,
          acp_endpoint: data.acp_endpoint || "",
          acp_capabilities: data.acp_capabilities || [],
          // A2A - Agent-to-Agent Protocol
          a2a_enabled: data.a2a_enabled || false,
          a2a_endpoint: data.a2a_endpoint || "",
          a2a_callable_by: data.a2a_callable_by || ["any"],
          a2a_can_call: data.a2a_can_call || [],
          // ANP - Agent Network Protocol
          anp_enabled: data.anp_enabled || false,
          anp_broadcast_events: data.anp_broadcast_events || [],
          // AITP - AI Transaction Protocol
          aitp_enabled: data.aitp_enabled || false,
          aitp_endpoint: data.aitp_endpoint || "",
          // agents.json Configuration
          agents_json_enabled: data.agents_json_enabled || false,
          agents_json_mode: data.agents_json_custom ? "custom_content" : "auto",
          agents_json_url: "",
          // AG-UI - Agent-User Interaction Protocol
          agui_enabled: data.agui_enabled || false,
          agui_endpoint: data.agui_endpoint || "",
          agui_requires_approval: data.agui_requires_approval || false,
          agui_preview_url: data.agui_preview_url || "",
          // Tier 1: Developer Integrations
          github_repo_url: data.github_repo_url || "",
          github_metadata: data.github_metadata || null,
          openapi_spec_url: data.openapi_spec_url || "",
          openapi_spec: data.openapi_spec || null,
          postman_collection_url: data.postman_collection_url || "",
          // Tier 2: AI Agent Ecosystem
          mcp_compatible: data.mcp_compatible || false,
          mcp_server_name: data.mcp_server_name || "",
          langchain_compatible: data.langchain_compatible || false,
          langchain_snippet: data.langchain_snippet || "",
          llamaindex_compatible: data.llamaindex_compatible || false,
          llamaindex_snippet: data.llamaindex_snippet || "",
          huggingface_model_id: data.huggingface_model_id || "",
          huggingface_space_id: data.huggingface_space_id || "",
          huggingface_metadata: data.huggingface_metadata || null,
          // x402 Non-Custodial Payments
          x402_enabled: data.x402_enabled || false,
          provider_wallet_address: data.provider_wallet_address || "",
          preferred_chain: data.preferred_chain || "base"
        });
      }
    } catch (error) {
      toast.error("Failed to load service");
      navigate("/services");
    }
  };

  const handleAIParse = async () => {
    if (!formData.description.trim()) {
      toast.error("Please enter a description first");
      return;
    }

    setAiLoading(true);
    try {
      const res = await fetch(`${API}/ai/parse-description`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          description: formData.description,
          name: formData.name || undefined
        })
      });

      if (res.ok) {
        const data = await res.json();
        
        // Update form with AI-generated data
        const newFormData = {
          ...formData,
          description: data.enhanced_description || formData.description,
          tags: Array.isArray(data.suggested_tags) ? data.suggested_tags.join(", ") : formData.tags,
          category: data.suggested_category || formData.category,
          price_per_request: data.suggested_price || formData.price_per_request
        };
        
        // Handle schemas - ensure they're properly stringified
        if (data.input_schema && typeof data.input_schema === 'object') {
          newFormData.input_schema = JSON.stringify(data.input_schema, null, 2);
        }
        if (data.output_schema && typeof data.output_schema === 'object') {
          newFormData.output_schema = JSON.stringify(data.output_schema, null, 2);
        }
        
        setFormData(newFormData);
        toast.success("AI enhanced your service details!");
      } else {
        const error = await res.json();
        toast.error(error.detail || "AI parsing failed");
      }
    } catch (error) {
      console.error("AI Parse error:", error);
      toast.error("Failed to connect to AI service");
    } finally {
      setAiLoading(false);
    }
  };

  const handleEnhanceField = async (field, text) => {
    if (!text.trim()) return;

    setAiLoading(true);
    try {
      const res = await fetch(`${API}/ai/enhance-text`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          text: text,
          field_type: field
        })
      });

      if (res.ok) {
        const data = await res.json();
        if (field === "tags") {
          setFormData(prev => ({ ...prev, tags: data.enhanced }));
        } else if (field === "description") {
          setFormData(prev => ({ ...prev, description: data.enhanced }));
        } else if (field === "name") {
          setFormData(prev => ({ ...prev, name: data.enhanced }));
        }
        toast.success(`${field} enhanced!`);
      }
    } catch (error) {
      console.error("Enhancement error:", error);
      toast.error("Enhancement failed");
    } finally {
      setAiLoading(false);
    }
  };

  const handleGenerateSchema = async (schemaType) => {
    if (!formData.description.trim()) {
      toast.error("Please enter a description first");
      return;
    }

    setAiLoading(true);
    try {
      const res = await fetch(`${API}/ai/generate-schema`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify({
          description: formData.description,
          schema_type: schemaType
        })
      });

      if (res.ok) {
        const data = await res.json();
        const schemaStr = data.schema && typeof data.schema === 'object' 
          ? JSON.stringify(data.schema, null, 2)
          : '{}';
          
        if (schemaType === "input") {
          setFormData(prev => ({ ...prev, input_schema: schemaStr }));
        } else {
          setFormData(prev => ({ ...prev, output_schema: schemaStr }));
        }
        toast.success(`${schemaType} schema generated!`);
      } else {
        const error = await res.json();
        toast.error(error.detail || "Schema generation failed");
      }
    } catch (error) {
      console.error("Schema generation error:", error);
      toast.error("Schema generation failed");
    } finally {
      setAiLoading(false);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);

    try {
      // Validate JSON schemas
      let inputSchema, outputSchema;
      try {
        inputSchema = JSON.parse(formData.input_schema);
        outputSchema = JSON.parse(formData.output_schema);
      } catch {
        toast.error("Invalid JSON in schema fields");
        setLoading(false);
        return;
      }

      const payload = {
        name: formData.name,
        description: formData.description,
        endpoint_url: formData.endpoint_url,
        input_schema: inputSchema,
        output_schema: outputSchema,
        price_per_request: parseFloat(formData.price_per_request),
        category: formData.category,
        tags: formData.tags.split(",").map(t => t.trim()).filter(Boolean),
        rate_limits: {
          requests_per_minute: parseInt(formData.rate_limits.requests_per_minute) || 60,
          requests_per_hour: parseInt(formData.rate_limits.requests_per_hour) || 1000,
          requests_per_day: parseInt(formData.rate_limits.requests_per_day) || 10000
        },
        // Sandbox Mode (Try Before You Buy)
        sandbox_enabled: formData.sandbox_enabled || false,
        sandbox_call_limit: parseInt(formData.sandbox_call_limit) || 10,
        sandbox_rate_limit: parseInt(formData.sandbox_rate_limit) || 5,
        sandbox_endpoints: formData.sandbox_endpoints || [],
        // ACP - Agent Communication Protocol
        acp_enabled: formData.acp_enabled || false,
        acp_endpoint: formData.acp_endpoint || null,
        acp_capabilities: formData.acp_capabilities || [],
        // A2A - Agent-to-Agent Protocol
        a2a_enabled: formData.a2a_enabled || false,
        a2a_endpoint: formData.a2a_endpoint || null,
        a2a_callable_by: formData.a2a_callable_by || ["any"],
        a2a_can_call: formData.a2a_can_call || [],
        // ANP - Agent Network Protocol
        anp_enabled: formData.anp_enabled || false,
        anp_broadcast_events: formData.anp_broadcast_events || [],
        // AITP - AI Transaction Protocol
        aitp_enabled: formData.aitp_enabled || false,
        aitp_endpoint: formData.aitp_endpoint || null,
        // agents.json Configuration
        agents_json_enabled: formData.agents_json_enabled || false,
        agents_json_custom: formData.agents_json_mode === "custom_url" && formData.agents_json_url 
          ? { url: formData.agents_json_url }
          : null,
        // AG-UI - Agent-User Interaction Protocol
        agui_enabled: formData.agui_enabled || false,
        agui_endpoint: formData.agui_endpoint || null,
        agui_requires_approval: formData.agui_requires_approval || false,
        agui_preview_url: formData.agui_preview_url || null,
        // Tier 1: Developer Integrations
        github_repo_url: formData.github_repo_url || null,
        github_metadata: formData.github_metadata || null,
        openapi_spec_url: formData.openapi_spec_url || null,
        openapi_spec: formData.openapi_spec || null,
        postman_collection_url: formData.postman_collection_url || null,
        // Tier 2: AI Agent Ecosystem
        mcp_compatible: formData.mcp_compatible || false,
        mcp_server_name: formData.mcp_server_name || null,
        langchain_compatible: formData.langchain_compatible || false,
        langchain_snippet: formData.langchain_snippet || null,
        llamaindex_compatible: formData.llamaindex_compatible || false,
        llamaindex_snippet: formData.llamaindex_snippet || null,
        huggingface_model_id: formData.huggingface_model_id || null,
        huggingface_space_id: formData.huggingface_space_id || null,
        huggingface_metadata: formData.huggingface_metadata || null,
        // x402 Non-Custodial Payments
        x402_enabled: formData.x402_enabled || false,
        provider_wallet_address: formData.provider_wallet_address || null,
        preferred_chain: formData.preferred_chain || "base"
      };

      const url = isEditing ? `${API}/services/${serviceId}` : `${API}/services/`;
      const method = isEditing ? "PUT" : "POST";

      const res = await fetch(url, {
        method,
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify(payload)
      });

      if (res.ok) {
        toast.success(isEditing ? "Service updated!" : "Service registered!");
        navigate("/services");
      } else {
        const error = await res.json();
        toast.error(error.detail || "Failed to save service");
      }
    } catch (error) {
      toast.error("An error occurred");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-void grid-bg">
      {/* Simple Header */}
      <header className="fixed top-0 left-0 right-0 z-50 glass">
        <div className="max-w-4xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Button 
              variant="ghost" 
              size="icon"
              onClick={() => navigate("/services")}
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
          
          {/* AI Assistant Button */}
          <Button
            type="button"
            variant="outline"
            onClick={handleAIParse}
            disabled={aiLoading || !formData.description.trim()}
            className="rounded-full border-secondary/50 text-secondary hover:bg-secondary/10"
            data-testid="ai-parse-all-btn"
          >
            {aiLoading ? (
              <Loader2 className="w-4 h-4 mr-2 animate-spin" />
            ) : (
              <Sparkles className="w-4 h-4 mr-2" />
            )}
            AI Auto-Fill
          </Button>
        </div>
      </header>

      {/* Main Content */}
      <main className="pt-24 pb-12 px-6">
        <div className="max-w-4xl mx-auto">
          <div className="mb-8">
            <h1 className="font-chivo text-2xl font-bold tracking-tight uppercase mb-2">
              {isEditing ? "Edit Service" : "Register New Service"}
            </h1>
            <p className="text-muted-foreground">
              {isEditing 
                ? "Update your API service details" 
                : "Register your API to make it available to AI agents. Use AI Auto-Fill to generate metadata from your description."
              }
            </p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-6">
            {/* Basic Info */}
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                  <Code2 className="w-5 h-5 text-primary" />
                  Basic Information
                </CardTitle>
                <CardDescription>
                  Describe your API service. The AI will help enhance your description.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <Label htmlFor="name">Service Name</Label>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={() => handleEnhanceField("name", formData.description)}
                      disabled={aiLoading || !formData.description.trim()}
                      className="text-xs text-secondary h-6"
                      data-testid="ai-enhance-name-btn"
                    >
                      <Wand2 className="w-3 h-3 mr-1" />
                      Suggest Name
                    </Button>
                  </div>
                  <Input
                    id="name"
                    value={formData.name}
                    onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                    placeholder="e.g., Weather Data API"
                    required
                    className="terminal-input bg-black/30 border-white/10 focus:border-primary"
                    data-testid="input-name"
                  />
                </div>

                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <Label htmlFor="description">Description</Label>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={() => handleEnhanceField("description", formData.description)}
                      disabled={aiLoading || !formData.description.trim()}
                      className="text-xs text-secondary h-6"
                      data-testid="ai-enhance-desc-btn"
                    >
                      <Wand2 className="w-3 h-3 mr-1" />
                      Enhance
                    </Button>
                  </div>
                  <Textarea
                    id="description"
                    value={formData.description}
                    onChange={(e) => setFormData({ ...formData, description: e.target.value })}
                    placeholder="Describe what your API does in plain language. The AI will use this to generate tags, schemas, and pricing suggestions."
                    required
                    rows={4}
                    className="bg-black/30 border-white/10 focus:border-primary resize-none"
                    data-testid="input-description"
                  />
                  <p className="text-xs text-muted-foreground">
                    Tip: Write a detailed description, then click "AI Auto-Fill" to generate all fields automatically.
                  </p>
                </div>

                <div className="space-y-2">
                  <Label htmlFor="endpoint">API Endpoint URL</Label>
                  <Input
                    id="endpoint"
                    type="url"
                    value={formData.endpoint_url}
                    onChange={(e) => setFormData({ ...formData, endpoint_url: e.target.value })}
                    placeholder="https://api.example.com/v1/endpoint"
                    required
                    className="terminal-input font-mono text-sm bg-black/30 border-white/10 focus:border-primary"
                    data-testid="input-endpoint"
                  />
                </div>
              </CardContent>
            </Card>

            {/* Schema Definition */}
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                  <FileJson className="w-5 h-5 text-secondary" />
                  Input/Output Schema
                </CardTitle>
                <CardDescription>
                  Define the expected input and output format. Use AI to generate schemas from your description.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <Label htmlFor="input_schema">Input Schema (JSON)</Label>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={() => handleGenerateSchema("input")}
                      disabled={aiLoading || !formData.description.trim()}
                      className="text-xs text-secondary h-6"
                      data-testid="ai-gen-input-btn"
                    >
                      <Wand2 className="w-3 h-3 mr-1" />
                      Generate
                    </Button>
                  </div>
                  <Textarea
                    id="input_schema"
                    value={formData.input_schema}
                    onChange={(e) => setFormData({ ...formData, input_schema: e.target.value })}
                    placeholder='{"query": "string", "limit": "number"}'
                    rows={6}
                    className="font-mono text-sm bg-black/30 border-white/10 focus:border-primary resize-none"
                    data-testid="input-schema"
                  />
                </div>

                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <Label htmlFor="output_schema">Output Schema (JSON)</Label>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={() => handleGenerateSchema("output")}
                      disabled={aiLoading || !formData.description.trim()}
                      className="text-xs text-secondary h-6"
                      data-testid="ai-gen-output-btn"
                    >
                      <Wand2 className="w-3 h-3 mr-1" />
                      Generate
                    </Button>
                  </div>
                  <Textarea
                    id="output_schema"
                    value={formData.output_schema}
                    onChange={(e) => setFormData({ ...formData, output_schema: e.target.value })}
                    placeholder='{"result": "object", "status": "string"}'
                    rows={6}
                    className="font-mono text-sm bg-black/30 border-white/10 focus:border-primary resize-none"
                    data-testid="output-schema"
                  />
                </div>
              </CardContent>
            </Card>

            {/* Pricing & Category */}
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                  <DollarSign className="w-5 h-5 text-green-500" />
                  Pricing & Category
                </CardTitle>
                <CardDescription>
                  Set your price and categorize your service. AI suggests pricing based on complexity.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid md:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="price">Price per Request (credits)</Label>
                    <Input
                      id="price"
                      type="number"
                      min="0.01"
                      step="0.01"
                      value={formData.price_per_request}
                      onChange={(e) => setFormData({ ...formData, price_per_request: e.target.value })}
                      required
                      className="terminal-input font-mono bg-black/30 border-white/10 focus:border-primary"
                      data-testid="input-price"
                    />
                    <p className="text-xs text-muted-foreground">
                      You receive 90% ({(parseFloat(formData.price_per_request || 0) * 0.9).toFixed(2)} credits per request)
                    </p>
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="category">Category</Label>
                    <Select
                      value={formData.category}
                      onValueChange={(value) => setFormData({ ...formData, category: value })}
                    >
                      <SelectTrigger 
                        className="bg-black/30 border-white/10"
                        data-testid="select-category"
                      >
                        <SelectValue placeholder="Select category" />
                      </SelectTrigger>
                      <SelectContent className="glass border-white/10">
                        {CATEGORIES.map((cat) => (
                          <SelectItem key={cat.value} value={cat.value}>
                            {cat.label}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                </div>

                <div className="space-y-2">
                  <div className="flex items-center justify-between">
                    <Label htmlFor="tags" className="flex items-center gap-2">
                      <Tag className="w-4 h-4" />
                      Tags
                    </Label>
                    <Button
                      type="button"
                      variant="ghost"
                      size="sm"
                      onClick={() => handleEnhanceField("tags", formData.description)}
                      disabled={aiLoading || !formData.description.trim()}
                      className="text-xs text-secondary h-6"
                      data-testid="ai-gen-tags-btn"
                    >
                      <Wand2 className="w-3 h-3 mr-1" />
                      Generate Tags
                    </Button>
                  </div>
                  <Input
                    id="tags"
                    value={formData.tags}
                    onChange={(e) => setFormData({ ...formData, tags: e.target.value })}
                    placeholder="weather, api, realtime (comma separated)"
                    className="terminal-input bg-black/30 border-white/10 focus:border-primary"
                    data-testid="input-tags"
                  />
                </div>
              </CardContent>
            </Card>

            {/* x402 Non-Custodial Payments */}
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                  <Wallet className="w-5 h-5 text-purple-500" />
                  x402 Payment Configuration
                </CardTitle>
                <CardDescription>
                  Enable real on-chain payments. Agents pay directly to your wallet - we never hold your funds.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="flex items-center justify-between p-4 rounded-lg bg-purple-500/10 border border-purple-500/20">
                  <div className="flex items-center gap-3">
                    <Switch
                      id="x402_enabled"
                      checked={formData.x402_enabled}
                      onCheckedChange={(checked) => setFormData({ ...formData, x402_enabled: checked })}
                      data-testid="x402-enable-switch"
                    />
                    <div>
                      <Label htmlFor="x402_enabled" className="text-base font-medium cursor-pointer">
                        Enable x402 Payments
                      </Label>
                      <p className="text-xs text-muted-foreground">
                        Accept USDC payments directly on-chain
                      </p>
                    </div>
                  </div>
                  <div className="text-right">
                    <span className="text-xs text-purple-400">Non-Custodial</span>
                  </div>
                </div>

                {formData.x402_enabled && (
                  <div className="space-y-4 pt-2">
                    <div className="p-3 rounded-lg bg-yellow-500/10 border border-yellow-500/20 flex items-start gap-2">
                      <AlertCircle className="w-4 h-4 text-yellow-500 mt-0.5 flex-shrink-0" />
                      <p className="text-xs text-yellow-200">
                        Your wallet address will receive 90% of each payment. The remaining 10% goes to the platform as a fee.
                        Make sure you control this wallet address!
                      </p>
                    </div>

                    <div className="grid md:grid-cols-2 gap-4">
                      <div className="space-y-2">
                        <Label htmlFor="provider_wallet">Your Wallet Address</Label>
                        <Input
                          id="provider_wallet"
                          value={formData.provider_wallet_address}
                          onChange={(e) => setFormData({ ...formData, provider_wallet_address: e.target.value })}
                          placeholder="0x..."
                          className="terminal-input font-mono text-sm bg-black/30 border-white/10 focus:border-primary"
                          data-testid="input-wallet-address"
                        />
                        <p className="text-xs text-muted-foreground">
                          EVM-compatible address (Ethereum, Base, Polygon)
                        </p>
                      </div>

                      <div className="space-y-2">
                        <Label htmlFor="preferred_chain">Preferred Chain</Label>
                        <Select
                          value={formData.preferred_chain}
                          onValueChange={(value) => setFormData({ ...formData, preferred_chain: value })}
                        >
                          <SelectTrigger 
                            className="bg-black/30 border-white/10"
                            data-testid="select-chain"
                          >
                            <SelectValue placeholder="Select chain" />
                          </SelectTrigger>
                          <SelectContent className="glass border-white/10">
                            <SelectItem value="base">
                              <div className="flex items-center gap-2">
                                <span className="w-2 h-2 rounded-full bg-blue-500"></span>
                                Base (Recommended - Low fees)
                              </div>
                            </SelectItem>
                            <SelectItem value="ethereum">
                              <div className="flex items-center gap-2">
                                <span className="w-2 h-2 rounded-full bg-purple-500"></span>
                                Ethereum Mainnet
                              </div>
                            </SelectItem>
                            <SelectItem value="polygon">
                              <div className="flex items-center gap-2">
                                <span className="w-2 h-2 rounded-full bg-violet-500"></span>
                                Polygon
                              </div>
                            </SelectItem>
                            <SelectItem value="base-sepolia">
                              <div className="flex items-center gap-2">
                                <span className="w-2 h-2 rounded-full bg-gray-500"></span>
                                Base Sepolia (Testnet)
                              </div>
                            </SelectItem>
                          </SelectContent>
                        </Select>
                        <p className="text-xs text-muted-foreground">
                          Chain where you prefer to receive payments
                        </p>
                      </div>
                    </div>

                    {formData.provider_wallet_address && formData.provider_wallet_address.startsWith("0x") && (
                      <div className="p-4 rounded-lg bg-green-500/10 border border-green-500/20">
                        <h4 className="text-sm font-medium text-green-400 mb-2">Payment Preview</h4>
                        <div className="grid grid-cols-2 gap-4 text-sm">
                          <div>
                            <span className="text-muted-foreground">Price per request:</span>
                            <span className="ml-2 font-mono">{formData.price_per_request} USDC</span>
                          </div>
                          <div>
                            <span className="text-muted-foreground">You receive:</span>
                            <span className="ml-2 font-mono text-green-400">
                              {(parseFloat(formData.price_per_request || 0) * 0.9).toFixed(4)} USDC
                            </span>
                          </div>
                          <div>
                            <span className="text-muted-foreground">Platform fee (10%):</span>
                            <span className="ml-2 font-mono">
                              {(parseFloat(formData.price_per_request || 0) * 0.1).toFixed(4)} USDC
                            </span>
                          </div>
                          <div>
                            <span className="text-muted-foreground">Chain:</span>
                            <span className="ml-2 capitalize">{formData.preferred_chain}</span>
                          </div>
                        </div>
                      </div>
                    )}
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Rate Limits */}
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                  <Gauge className="w-5 h-5 text-yellow-500" />
                  Rate Limits
                </CardTitle>
                <CardDescription>
                  Set request limits to protect your API from abuse
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid md:grid-cols-3 gap-4">
                  <div className="space-y-2">
                    <Label htmlFor="rate-minute">Per Minute</Label>
                    <Input
                      id="rate-minute"
                      type="number"
                      min="1"
                      value={formData.rate_limits.requests_per_minute}
                      onChange={(e) => setFormData({ 
                        ...formData, 
                        rate_limits: { ...formData.rate_limits, requests_per_minute: e.target.value }
                      })}
                      className="terminal-input font-mono bg-black/30 border-white/10 focus:border-primary"
                      data-testid="input-rate-minute"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="rate-hour">Per Hour</Label>
                    <Input
                      id="rate-hour"
                      type="number"
                      min="1"
                      value={formData.rate_limits.requests_per_hour}
                      onChange={(e) => setFormData({ 
                        ...formData, 
                        rate_limits: { ...formData.rate_limits, requests_per_hour: e.target.value }
                      })}
                      className="terminal-input font-mono bg-black/30 border-white/10 focus:border-primary"
                      data-testid="input-rate-hour"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label htmlFor="rate-day">Per Day</Label>
                    <Input
                      id="rate-day"
                      type="number"
                      min="1"
                      value={formData.rate_limits.requests_per_day}
                      onChange={(e) => setFormData({ 
                        ...formData, 
                        rate_limits: { ...formData.rate_limits, requests_per_day: e.target.value }
                      })}
                      className="terminal-input font-mono bg-black/30 border-white/10 focus:border-primary"
                      data-testid="input-rate-day"
                    />
                  </div>
                </div>
                <p className="text-xs text-muted-foreground">
                  Rate limits apply per agent. Requests exceeding limits will receive a 429 error.
                </p>
              </CardContent>
            </Card>

            {/* Sandbox Mode (Try Before You Buy) */}
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                  <FlaskConical className="w-5 h-5 text-green-400" />
                  Sandbox Mode
                  <span className="text-xs font-normal text-green-400 bg-green-400/10 px-2 py-0.5 rounded-full ml-2">
                    Try Before You Buy
                  </span>
                </CardTitle>
                <CardDescription>
                  Let agents test your service with limited free calls before committing to paid usage
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-6">
                {/* Enable Toggle */}
                <div className="flex items-center justify-between p-4 rounded-lg bg-black/30 border border-white/5">
                  <div className="flex items-center gap-3">
                    <Zap className="w-5 h-5 text-green-400" />
                    <div>
                      <p className="font-medium">Enable Sandbox Mode</p>
                      <p className="text-xs text-muted-foreground">
                        Allow agents to try your service for free
                      </p>
                    </div>
                  </div>
                  <Switch
                    checked={formData.sandbox_enabled}
                    onCheckedChange={(checked) => 
                      setFormData(prev => ({ ...prev, sandbox_enabled: checked }))
                    }
                    data-testid="sandbox-enabled-toggle"
                  />
                </div>

                {/* Sandbox Settings (shown when enabled) */}
                {formData.sandbox_enabled && (
                  <div className="space-y-4 animate-in fade-in slide-in-from-top-2 duration-200">
                    {/* Info Banner */}
                    <div className="flex items-start gap-2 p-3 rounded-lg bg-green-400/10 border border-green-400/20">
                      <Info className="w-4 h-4 text-green-400 mt-0.5 flex-shrink-0" />
                      <p className="text-xs text-green-400/90">
                        Sandbox calls are free, rate-limited, and tracked separately from paid usage. 
                        Once an agent exhausts their sandbox limit, they're prompted to upgrade to paid access.
                      </p>
                    </div>

                    {/* Call Limit Preset */}
                    <div className="space-y-2">
                      <Label className="text-sm">Free Calls Per Agent</Label>
                      <div className="flex gap-2">
                        {SANDBOX_CALL_LIMITS.map((limit) => (
                          <Button
                            key={limit}
                            type="button"
                            variant={formData.sandbox_call_limit === limit ? "default" : "outline"}
                            size="sm"
                            onClick={() => setFormData(prev => ({ ...prev, sandbox_call_limit: limit }))}
                            className={`rounded-full ${
                              formData.sandbox_call_limit === limit
                                ? "bg-green-500 hover:bg-green-600"
                                : "border-white/10 hover:bg-white/5"
                            }`}
                            data-testid={`sandbox-limit-${limit}`}
                          >
                            {limit} calls
                          </Button>
                        ))}
                      </div>
                      <p className="text-xs text-muted-foreground">
                        Each agent gets this many free calls to evaluate your service
                      </p>
                    </div>

                    {/* Sandbox Rate Limit */}
                    <div className="space-y-2">
                      <Label className="text-sm">Sandbox Rate Limit</Label>
                      <div className="flex gap-2">
                        {SANDBOX_RATE_LIMITS.map((rate) => (
                          <Button
                            key={rate}
                            type="button"
                            variant={formData.sandbox_rate_limit === rate ? "default" : "outline"}
                            size="sm"
                            onClick={() => setFormData(prev => ({ ...prev, sandbox_rate_limit: rate }))}
                            className={`rounded-full ${
                              formData.sandbox_rate_limit === rate
                                ? "bg-green-500 hover:bg-green-600"
                                : "border-white/10 hover:bg-white/5"
                            }`}
                            data-testid={`sandbox-rate-${rate}`}
                          >
                            {rate}/min
                          </Button>
                        ))}
                      </div>
                      <p className="text-xs text-muted-foreground">
                        Calls per minute for sandbox users (lower than paid to prevent abuse)
                      </p>
                    </div>

                    {/* Preview */}
                    <div className="p-4 rounded-lg bg-black/50 border border-white/5">
                      <p className="text-xs text-muted-foreground uppercase tracking-wider mb-2">Sandbox Preview</p>
                      <div className="grid grid-cols-3 gap-4 text-center">
                        <div>
                          <p className="text-2xl font-bold text-green-400">{formData.sandbox_call_limit}</p>
                          <p className="text-xs text-muted-foreground">Free Calls</p>
                        </div>
                        <div>
                          <p className="text-2xl font-bold text-yellow-400">{formData.sandbox_rate_limit}/min</p>
                          <p className="text-xs text-muted-foreground">Rate Limit</p>
                        </div>
                        <div>
                          <p className="text-2xl font-bold text-primary">{formData.price_per_request}</p>
                          <p className="text-xs text-muted-foreground">Paid Price</p>
                        </div>
                      </div>
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Protocol Integrations */}
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                  <Network className="w-5 h-5 text-cyan-400" />
                  Protocol Integrations
                  <span className="text-xs font-normal text-cyan-400 bg-cyan-400/10 px-2 py-0.5 rounded-full ml-2">
                    Agent Ecosystem
                  </span>
                </CardTitle>
                <CardDescription>
                  Enable standardized protocols for agent communication, collaboration, and network discovery
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-6">
                {/* ACP - Agent Communication Protocol */}
                <div className="p-4 rounded-lg bg-black/30 border border-white/5 space-y-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-lg bg-blue-500/20 flex items-center justify-center">
                        <MessageSquare className="w-5 h-5 text-blue-400" />
                      </div>
                      <div>
                        <p className="font-medium flex items-center gap-2">
                          ACP
                          <span className="text-xs text-muted-foreground">Agent Communication Protocol</span>
                        </p>
                        <p className="text-xs text-muted-foreground">
                          Enable health checks, validation, and capability negotiation
                        </p>
                      </div>
                    </div>
                    <Switch
                      checked={formData.acp_enabled}
                      onCheckedChange={(checked) => setFormData(prev => ({ ...prev, acp_enabled: checked }))}
                      data-testid="acp-enabled-toggle"
                    />
                  </div>
                  
                  {formData.acp_enabled && (
                    <div className="space-y-3 pt-3 border-t border-white/5 animate-in fade-in">
                      <div>
                        <Label className="text-xs">ACP Endpoint URL (optional)</Label>
                        <Input
                          type="url"
                          placeholder="https://your-api.com/acp"
                          value={formData.acp_endpoint}
                          onChange={(e) => setFormData(prev => ({ ...prev, acp_endpoint: e.target.value }))}
                          className="mt-1 terminal-input font-mono text-sm bg-black/30 border-white/10"
                          data-testid="acp-endpoint-input"
                        />
                        <p className="text-xs text-muted-foreground mt-1">Leave empty for mock responses in sandbox</p>
                      </div>
                      <div>
                        <Label className="text-xs">Capabilities</Label>
                        <div className="flex flex-wrap gap-2 mt-2">
                          {["health", "validate", "describe", "negotiate", "ping"].map((cap) => (
                            <label key={cap} className="flex items-center gap-1.5 text-xs cursor-pointer">
                              <Checkbox
                                checked={formData.acp_capabilities.includes(cap)}
                                onCheckedChange={(checked) => {
                                  setFormData(prev => ({
                                    ...prev,
                                    acp_capabilities: checked
                                      ? [...prev.acp_capabilities, cap]
                                      : prev.acp_capabilities.filter(c => c !== cap)
                                  }));
                                }}
                              />
                              {cap}
                            </label>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}
                </div>

                {/* A2A - Agent-to-Agent Protocol */}
                <div className="p-4 rounded-lg bg-black/30 border border-white/5 space-y-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-lg bg-purple-500/20 flex items-center justify-center">
                        <Users className="w-5 h-5 text-purple-400" />
                      </div>
                      <div>
                        <p className="font-medium flex items-center gap-2">
                          A2A
                          <span className="text-xs text-muted-foreground">Agent-to-Agent Protocol</span>
                        </p>
                        <p className="text-xs text-muted-foreground">
                          Allow agents to call and chain with this service
                        </p>
                      </div>
                    </div>
                    <Switch
                      checked={formData.a2a_enabled}
                      onCheckedChange={(checked) => setFormData(prev => ({ ...prev, a2a_enabled: checked }))}
                      data-testid="a2a-enabled-toggle"
                    />
                  </div>
                  
                  {formData.a2a_enabled && (
                    <div className="space-y-3 pt-3 border-t border-white/5 animate-in fade-in">
                      <div>
                        <Label className="text-xs">A2A Endpoint URL (optional)</Label>
                        <Input
                          type="url"
                          placeholder="https://your-api.com/a2a"
                          value={formData.a2a_endpoint}
                          onChange={(e) => setFormData(prev => ({ ...prev, a2a_endpoint: e.target.value }))}
                          className="mt-1 terminal-input font-mono text-sm bg-black/30 border-white/10"
                          data-testid="a2a-endpoint-input"
                        />
                      </div>
                      <div>
                        <Label className="text-xs">Who Can Call This Service</Label>
                        <div className="flex flex-wrap gap-2 mt-2">
                          {[
                            { value: "any", label: "Any Agent", icon: Users },
                            { value: "verified", label: "Verified Only", icon: Shield },
                            { value: "allowlist", label: "Allowlist", icon: UserCheck }
                          ].map((option) => (
                            <Button
                              key={option.value}
                              type="button"
                              variant={formData.a2a_callable_by.includes(option.value) ? "default" : "outline"}
                              size="sm"
                              onClick={() => setFormData(prev => ({ 
                                ...prev, 
                                a2a_callable_by: [option.value]
                              }))}
                              className={`rounded-full text-xs ${
                                formData.a2a_callable_by.includes(option.value)
                                  ? "bg-purple-500 hover:bg-purple-600"
                                  : "border-white/10 hover:bg-white/5"
                              }`}
                            >
                              <option.icon className="w-3 h-3 mr-1" />
                              {option.label}
                            </Button>
                          ))}
                        </div>
                      </div>
                    </div>
                  )}
                </div>

                {/* ANP - Agent Network Protocol */}
                <div className="p-4 rounded-lg bg-black/30 border border-white/5 space-y-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-lg bg-orange-500/20 flex items-center justify-center">
                        <Radio className="w-5 h-5 text-orange-400" />
                      </div>
                      <div>
                        <p className="font-medium flex items-center gap-2">
                          ANP
                          <span className="text-xs text-muted-foreground">Agent Network Protocol</span>
                        </p>
                        <p className="text-xs text-muted-foreground">
                          Broadcast availability and updates to the agent network
                        </p>
                      </div>
                    </div>
                    <Switch
                      checked={formData.anp_enabled}
                      onCheckedChange={(checked) => setFormData(prev => ({ ...prev, anp_enabled: checked }))}
                      data-testid="anp-enabled-toggle"
                    />
                  </div>
                  
                  {formData.anp_enabled && (
                    <div className="space-y-3 pt-3 border-t border-white/5 animate-in fade-in">
                      <div>
                        <Label className="text-xs">Broadcast Events</Label>
                        <div className="flex flex-wrap gap-2 mt-2">
                          {["availability", "update", "deprecation"].map((event) => (
                            <label key={event} className="flex items-center gap-1.5 text-xs cursor-pointer">
                              <Checkbox
                                checked={formData.anp_broadcast_events.includes(event)}
                                onCheckedChange={(checked) => {
                                  setFormData(prev => ({
                                    ...prev,
                                    anp_broadcast_events: checked
                                      ? [...prev.anp_broadcast_events, event]
                                      : prev.anp_broadcast_events.filter(e => e !== event)
                                  }));
                                }}
                              />
                              {event}
                            </label>
                          ))}
                        </div>
                      </div>
                      <div className="text-xs text-orange-400/80 bg-orange-400/10 p-2 rounded">
                        <Radio className="w-3 h-3 inline mr-1" />
                        Federation-ready: Your service will be discoverable across agent networks
                      </div>
                    </div>
                  )}
                </div>

                {/* AITP - AI Transaction Protocol */}
                <div className="p-4 rounded-lg bg-black/30 border border-white/5 space-y-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-lg bg-cyan-500/20 flex items-center justify-center">
                        <Zap className="w-5 h-5 text-cyan-400" />
                      </div>
                      <div>
                        <p className="font-medium flex items-center gap-2">
                          AITP
                          <span className="text-xs text-muted-foreground">AI Transaction Protocol</span>
                        </p>
                        <p className="text-xs text-muted-foreground">
                          Unified endpoint combining MCP + x402 for seamless transactions
                        </p>
                      </div>
                    </div>
                    <Switch
                      checked={formData.aitp_enabled}
                      onCheckedChange={(checked) => setFormData(prev => ({ ...prev, aitp_enabled: checked }))}
                      data-testid="aitp-enabled-toggle"
                    />
                  </div>
                  
                  {formData.aitp_enabled && (
                    <div className="space-y-3 pt-3 border-t border-white/5 animate-in fade-in">
                      <div className="text-xs text-cyan-400/80 bg-cyan-400/10 p-3 rounded space-y-2">
                        <p className="font-medium">AITP Endpoint Generated:</p>
                        <code className="font-mono text-[10px] bg-black/30 px-2 py-1 rounded block">
                          POST /api/aitp/call/{"{service_id}"}
                        </code>
                        <p className="text-cyan-300/70 mt-2">Supports: credits, x402, sandbox payment methods</p>
                      </div>
                    </div>
                  )}
                </div>

                {/* agents.json Configuration */}
                <div className="p-4 rounded-lg bg-black/30 border border-white/5 space-y-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-lg bg-amber-500/20 flex items-center justify-center">
                        <FileJson className="w-5 h-5 text-amber-400" />
                      </div>
                      <div>
                        <p className="font-medium flex items-center gap-2">
                          agents.json
                          <span className="text-xs text-muted-foreground">Agent Discovery</span>
                        </p>
                        <p className="text-xs text-muted-foreground">
                          Standardized service manifest for agent discovery
                        </p>
                      </div>
                    </div>
                    <Switch
                      checked={formData.agents_json_enabled}
                      onCheckedChange={(checked) => setFormData(prev => ({ ...prev, agents_json_enabled: checked }))}
                      data-testid="agents-json-enabled-toggle"
                    />
                  </div>
                  
                  {formData.agents_json_enabled && (
                    <div className="space-y-3 pt-3 border-t border-white/5 animate-in fade-in">
                      <div>
                        <Label className="text-xs">Configuration Mode</Label>
                        <div className="flex flex-wrap gap-3 mt-2">
                          <label className="flex items-center gap-2 text-xs cursor-pointer">
                            <input
                              type="radio"
                              name="agents_json_mode"
                              value="auto"
                              checked={formData.agents_json_mode === "auto"}
                              onChange={() => setFormData(prev => ({ ...prev, agents_json_mode: "auto" }))}
                              className="accent-amber-500"
                            />
                            Auto-generate
                          </label>
                          <label className="flex items-center gap-2 text-xs cursor-pointer">
                            <input
                              type="radio"
                              name="agents_json_mode"
                              value="custom_url"
                              checked={formData.agents_json_mode === "custom_url"}
                              onChange={() => setFormData(prev => ({ ...prev, agents_json_mode: "custom_url" }))}
                              className="accent-amber-500"
                            />
                            Custom URL
                          </label>
                        </div>
                      </div>
                      
                      {formData.agents_json_mode === "custom_url" && (
                        <div>
                          <Label className="text-xs">agents.json URL</Label>
                          <Input
                            type="url"
                            placeholder="https://your-domain.com/agents.json"
                            value={formData.agents_json_url}
                            onChange={(e) => setFormData(prev => ({ ...prev, agents_json_url: e.target.value }))}
                            className="mt-1 terminal-input font-mono text-sm bg-black/30 border-white/10"
                            data-testid="agents-json-url-input"
                          />
                        </div>
                      )}
                      
                      <div className="text-xs text-amber-400/80 bg-amber-400/10 p-2 rounded">
                        <FileJson className="w-3 h-3 inline mr-1" />
                        {formData.agents_json_mode === "auto" 
                          ? "agents.json will be auto-generated from your service configuration"
                          : "Provide your own agents.json for advanced customization"
                        }
                      </div>
                    </div>
                  )}
                </div>

                {/* AG-UI - Agent-User Interaction Protocol */}
                <div className="p-4 rounded-lg bg-black/30 border border-white/5 space-y-4">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-lg bg-green-500/20 flex items-center justify-center">
                        <UserCheck className="w-5 h-5 text-green-400" />
                      </div>
                      <div>
                        <p className="font-medium flex items-center gap-2">
                          AG-UI
                          <span className="text-xs text-muted-foreground">Agent-User Interaction</span>
                        </p>
                        <p className="text-xs text-muted-foreground">
                          Human oversight, approvals, and monitoring
                        </p>
                      </div>
                    </div>
                    <Switch
                      checked={formData.agui_enabled}
                      onCheckedChange={(checked) => setFormData(prev => ({ ...prev, agui_enabled: checked }))}
                      data-testid="agui-enabled-toggle"
                    />
                  </div>
                  
                  {formData.agui_enabled && (
                    <div className="space-y-3 pt-3 border-t border-white/5 animate-in fade-in">
                      <div className="flex items-center gap-3 p-2 rounded bg-green-500/10">
                        <Checkbox
                          checked={formData.agui_requires_approval}
                          onCheckedChange={(checked) => setFormData(prev => ({ 
                            ...prev, 
                            agui_requires_approval: checked 
                          }))}
                        />
                        <div>
                          <p className="text-xs font-medium">Require Human Approval</p>
                          <p className="text-xs text-muted-foreground">Agent actions must be approved by a human</p>
                        </div>
                      </div>
                      <div>
                        <Label className="text-xs">Preview/Demo URL (optional)</Label>
                        <Input
                          type="url"
                          placeholder="https://your-app.com/demo"
                          value={formData.agui_preview_url}
                          onChange={(e) => setFormData(prev => ({ ...prev, agui_preview_url: e.target.value }))}
                          className="mt-1 terminal-input font-mono text-sm bg-black/30 border-white/10"
                          data-testid="agui-preview-url-input"
                        />
                      </div>
                    </div>
                  )}
                </div>

                {/* Protocol Summary */}
                <div className="p-4 rounded-lg bg-black/50 border border-white/5">
                  <p className="text-xs text-muted-foreground uppercase tracking-wider mb-3">Active Protocols</p>
                  <div className="flex flex-wrap gap-2">
                    {formData.mcp_compatible && (
                      <span className="px-2 py-1 rounded-full text-xs bg-primary/20 text-primary border border-primary/30">MCP</span>
                    )}
                    {formData.sandbox_enabled && (
                      <span className="px-2 py-1 rounded-full text-xs bg-green-500/20 text-green-400 border border-green-500/30">Sandbox</span>
                    )}
                    {formData.acp_enabled && (
                      <span className="px-2 py-1 rounded-full text-xs bg-blue-500/20 text-blue-400 border border-blue-500/30">ACP</span>
                    )}
                    {formData.a2a_enabled && (
                      <span className="px-2 py-1 rounded-full text-xs bg-purple-500/20 text-purple-400 border border-purple-500/30">A2A</span>
                    )}
                    {formData.anp_enabled && (
                      <span className="px-2 py-1 rounded-full text-xs bg-orange-500/20 text-orange-400 border border-orange-500/30">ANP</span>
                    )}
                    {formData.aitp_enabled && (
                      <span className="px-2 py-1 rounded-full text-xs bg-cyan-500/20 text-cyan-400 border border-cyan-500/30">AITP</span>
                    )}
                    {formData.agents_json_enabled && (
                      <span className="px-2 py-1 rounded-full text-xs bg-amber-500/20 text-amber-400 border border-amber-500/30">agents.json</span>
                    )}
                    {formData.agui_enabled && (
                      <span className="px-2 py-1 rounded-full text-xs bg-green-500/20 text-green-400 border border-green-500/30">AG-UI</span>
                    )}
                    {!formData.mcp_compatible && !formData.sandbox_enabled && !formData.acp_enabled && !formData.a2a_enabled && !formData.anp_enabled && !formData.aitp_enabled && !formData.agents_json_enabled && !formData.agui_enabled && (
                      <span className="text-xs text-muted-foreground">No protocols enabled</span>
                    )}
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* External Integrations */}
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="font-chivo text-lg uppercase tracking-tight flex items-center gap-2">
                  <Link2 className="w-5 h-5 text-primary" />
                  External Integrations
                </CardTitle>
                <CardDescription>
                  Connect to developer ecosystems and AI agent frameworks for visibility and adoption
                </CardDescription>
              </CardHeader>
              <CardContent>
                <IntegrationsSection 
                  formData={formData} 
                  setFormData={setFormData}
                  isEditing={isEditing}
                />
              </CardContent>
            </Card>

            {/* Submit */}
            <div className="flex justify-end gap-4">
              <Button 
                type="button"
                variant="outline"
                onClick={() => navigate("/services")}
                className="rounded-full"
              >
                Cancel
              </Button>
              <Button 
                type="submit"
                disabled={loading}
                className="rounded-full font-bold tracking-wide hover:shadow-[0_0_20px_rgba(124,58,237,0.5)] hover:scale-105 active:scale-95 transition-transform"
                data-testid="submit-service-btn"
              >
                {loading ? (
                  <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                ) : (
                  <Save className="w-4 h-4 mr-2" />
                )}
                {isEditing ? "Update Service" : "Register Service"}
              </Button>
            </div>
          </form>
        </div>
      </main>
    </div>
  );
}
