import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Badge } from "../components/ui/badge";
import { Textarea } from "../components/ui/textarea";
import { Progress } from "../components/ui/progress";
import { Switch } from "../components/ui/switch";
import {
  Layers,
  ArrowLeft,
  ArrowRight,
  Check,
  Upload,
  FileJson,
  Globe,
  Code2,
  Zap,
  Sparkles,
  BookOpen,
  Target,
  DollarSign,
  Shield,
  RefreshCw,
  ExternalLink,
  Lightbulb,
  AlertCircle,
  Wallet,
  Link2
} from "lucide-react";
import { toast } from "sonner";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function ProviderOnboardingWizard() {
  const navigate = useNavigate();
  const [step, setStep] = useState(1);
  const [loading, setLoading] = useState(false);
  const [importLoading, setImportLoading] = useState(false);
  
  // Form state
  const [formData, setFormData] = useState({
    name: "",
    description: "",
    endpoint: "",
    category: "general",
    price_per_request: 1,
    tags: [],
    inputSchema: {},
    outputSchema: {},
    sandbox_enabled: true,
    sandbox_call_limit: 10,
    mcp_compatible: true,
    acp_enabled: false,
    a2a_enabled: false,
    anp_enabled: false,
    // x402 Non-Custodial Payment Settings
    x402_enabled: false,
    provider_wallet_address: "",
    preferred_chain: "base"
  });
  
  // x402 state
  const [feeSplit, setFeeSplit] = useState(null);
  const [walletValid, setWalletValid] = useState(false);
  
  // Import state
  const [importMethod, setImportMethod] = useState(null);
  const [openApiUrl, setOpenApiUrl] = useState("");
  const [githubUrl, setGithubUrl] = useState("");
  const [importedData, setImportedData] = useState(null);

  const totalSteps = 5;
  const progress = (step / totalSteps) * 100;

  const steps = [
    { number: 1, title: "Import Source", icon: Upload, description: "Import from existing API spec or start fresh" },
    { number: 2, title: "Basic Info", icon: BookOpen, description: "Name, description, and category" },
    { number: 3, title: "API Configuration", icon: Code2, description: "Endpoint and schemas" },
    { number: 4, title: "Pricing & Access", icon: DollarSign, description: "Set pricing and sandbox mode" },
    { number: 5, title: "Review & Submit", icon: Check, description: "Review and publish your service" }
  ];

  const categories = [
    { value: "ai", label: "AI & ML", description: "AI models, LLMs, embeddings" },
    { value: "data", label: "Data & Analytics", description: "Data processing, transformation" },
    { value: "utility", label: "Utility", description: "General purpose tools" },
    { value: "finance", label: "Finance", description: "Financial data and services" },
    { value: "communication", label: "Communication", description: "Email, SMS, notifications" },
    { value: "search", label: "Search", description: "Search engines, indexing" },
    { value: "media", label: "Media", description: "Images, video, audio" },
    { value: "general", label: "General", description: "Other services" }
  ];

  const handleImportOpenApi = async () => {
    if (!openApiUrl) {
      toast.error("Please enter an OpenAPI URL");
      return;
    }
    
    setImportLoading(true);
    try {
      const res = await fetch(`${API}/integrations/openapi/fetch`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ spec_url: openApiUrl })
      });
      
      if (!res.ok) throw new Error("Failed to fetch OpenAPI spec");
      
      const data = await res.json();
      
      if (data.error) {
        toast.error(data.error);
        return;
      }
      
      // Pre-fill form with imported data
      setFormData(prev => ({
        ...prev,
        name: data.title || "",
        description: data.description || "",
        endpoint: data.servers?.[0]?.url || "",
        tags: ["openapi", "imported"]
      }));
      
      setImportedData(data);
      toast.success(`Imported: ${data.title} with ${data.endpoint_count} endpoints`);
      setStep(2);
      
    } catch (error) {
      toast.error("Failed to import OpenAPI specification");
    } finally {
      setImportLoading(false);
    }
  };

  const handleImportGitHub = async () => {
    if (!githubUrl) {
      toast.error("Please enter a GitHub repository URL");
      return;
    }
    
    setImportLoading(true);
    try {
      const res = await fetch(`${API}/integrations/github/fetch`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ repo_url: githubUrl })
      });
      
      if (!res.ok) throw new Error("Failed to fetch GitHub repo");
      
      const data = await res.json();
      
      if (data.error) {
        toast.error(data.error);
        return;
      }
      
      // Pre-fill form with GitHub data
      setFormData(prev => ({
        ...prev,
        name: data.full_name?.split("/")[1] || "",
        description: data.description || "",
        tags: data.topics?.slice(0, 5) || []
      }));
      
      setImportedData(data);
      toast.success(`Imported from: ${data.full_name}`);
      setStep(2);
      
    } catch (error) {
      toast.error("Failed to import from GitHub");
    } finally {
      setImportLoading(false);
    }
  };

  const handleSubmit = async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API}/services/`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        credentials: "include",
        body: JSON.stringify(formData)
      });
      
      if (!res.ok) {
        const error = await res.json();
        throw new Error(error.detail || "Failed to create service");
      }
      
      toast.success("Service created successfully!");
      navigate("/services");
      
    } catch (error) {
      toast.error(error.message);
    } finally {
      setLoading(false);
    }
  };

  const renderStep1 = () => (
    <div className="space-y-6">
      <div className="text-center mb-8">
        <h2 className="font-chivo text-2xl font-bold mb-2">How would you like to start?</h2>
        <p className="text-muted-foreground">Import from an existing spec or configure manually</p>
      </div>

      <div className="grid md:grid-cols-3 gap-4">
        {/* OpenAPI Import */}
        <Card 
          className={`glass border-white/10 cursor-pointer transition-all hover:border-primary/50 ${
            importMethod === "openapi" ? "border-primary" : ""
          }`}
          onClick={() => setImportMethod("openapi")}
        >
          <CardContent className="p-6 text-center">
            <div className="w-12 h-12 rounded-lg bg-blue-500/20 flex items-center justify-center mx-auto mb-4">
              <FileJson className="w-6 h-6 text-blue-400" />
            </div>
            <h3 className="font-bold mb-2">OpenAPI/Swagger</h3>
            <p className="text-sm text-muted-foreground">Import from OpenAPI 3.0 or Swagger 2.0 spec URL</p>
          </CardContent>
        </Card>

        {/* GitHub Import */}
        <Card 
          className={`glass border-white/10 cursor-pointer transition-all hover:border-primary/50 ${
            importMethod === "github" ? "border-primary" : ""
          }`}
          onClick={() => setImportMethod("github")}
        >
          <CardContent className="p-6 text-center">
            <div className="w-12 h-12 rounded-lg bg-gray-500/20 flex items-center justify-center mx-auto mb-4">
              <Globe className="w-6 h-6 text-gray-400" />
            </div>
            <h3 className="font-bold mb-2">GitHub Repository</h3>
            <p className="text-sm text-muted-foreground">Import metadata from a GitHub repository</p>
          </CardContent>
        </Card>

        {/* Manual */}
        <Card 
          className={`glass border-white/10 cursor-pointer transition-all hover:border-primary/50 ${
            importMethod === "manual" ? "border-primary" : ""
          }`}
          onClick={() => setImportMethod("manual")}
        >
          <CardContent className="p-6 text-center">
            <div className="w-12 h-12 rounded-lg bg-primary/20 flex items-center justify-center mx-auto mb-4">
              <Code2 className="w-6 h-6 text-primary" />
            </div>
            <h3 className="font-bold mb-2">Manual Setup</h3>
            <p className="text-sm text-muted-foreground">Configure everything from scratch</p>
          </CardContent>
        </Card>
      </div>

      {/* Import Forms */}
      {importMethod === "openapi" && (
        <Card className="glass border-white/10 mt-6">
          <CardContent className="p-6">
            <Label className="text-sm text-muted-foreground">OpenAPI Specification URL</Label>
            <div className="flex gap-2 mt-2">
              <Input
                placeholder="https://api.example.com/openapi.json"
                value={openApiUrl}
                onChange={(e) => setOpenApiUrl(e.target.value)}
                className="flex-1 bg-black/30 border-white/10"
              />
              <Button onClick={handleImportOpenApi} disabled={importLoading}>
                {importLoading ? <RefreshCw className="w-4 h-4 animate-spin" /> : "Import"}
              </Button>
            </div>
            <p className="text-xs text-muted-foreground mt-2">
              Supports OpenAPI 3.0, 3.1, or Swagger 2.0 JSON/YAML
            </p>
          </CardContent>
        </Card>
      )}

      {importMethod === "github" && (
        <Card className="glass border-white/10 mt-6">
          <CardContent className="p-6">
            <Label className="text-sm text-muted-foreground">GitHub Repository URL</Label>
            <div className="flex gap-2 mt-2">
              <Input
                placeholder="https://github.com/owner/repo"
                value={githubUrl}
                onChange={(e) => setGithubUrl(e.target.value)}
                className="flex-1 bg-black/30 border-white/10"
              />
              <Button onClick={handleImportGitHub} disabled={importLoading}>
                {importLoading ? <RefreshCw className="w-4 h-4 animate-spin" /> : "Import"}
              </Button>
            </div>
            <p className="text-xs text-muted-foreground mt-2">
              We'll import the repo name, description, and topics
            </p>
          </CardContent>
        </Card>
      )}

      {importMethod === "manual" && (
        <div className="text-center mt-6">
          <Button onClick={() => setStep(2)}>
            Continue to Manual Setup
            <ArrowRight className="w-4 h-4 ml-2" />
          </Button>
        </div>
      )}
    </div>
  );

  const renderStep2 = () => (
    <div className="space-y-6">
      <div>
        <Label htmlFor="name">Service Name *</Label>
        <Input
          id="name"
          value={formData.name}
          onChange={(e) => setFormData({ ...formData, name: e.target.value })}
          placeholder="e.g., Weather Forecast API"
          className="mt-2 bg-black/30 border-white/10"
        />
      </div>

      <div>
        <Label htmlFor="description">Description *</Label>
        <Textarea
          id="description"
          value={formData.description}
          onChange={(e) => setFormData({ ...formData, description: e.target.value })}
          placeholder="Describe what your API does and how agents can use it..."
          className="mt-2 bg-black/30 border-white/10 min-h-[120px]"
        />
        <p className="text-xs text-muted-foreground mt-1">
          Write in plain language. AI agents will use this to understand your service.
        </p>
      </div>

      <div>
        <Label>Category *</Label>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mt-2">
          {categories.map((cat) => (
            <Card
              key={cat.value}
              className={`cursor-pointer transition-all p-3 ${
                formData.category === cat.value
                  ? "border-primary bg-primary/10"
                  : "border-white/10 hover:border-white/20"
              }`}
              onClick={() => setFormData({ ...formData, category: cat.value })}
            >
              <div className="font-medium text-sm">{cat.label}</div>
              <div className="text-xs text-muted-foreground">{cat.description}</div>
            </Card>
          ))}
        </div>
      </div>

      <div>
        <Label htmlFor="tags">Tags (comma-separated)</Label>
        <Input
          id="tags"
          value={formData.tags.join(", ")}
          onChange={(e) => setFormData({ 
            ...formData, 
            tags: e.target.value.split(",").map(t => t.trim()).filter(Boolean)
          })}
          placeholder="weather, forecast, api"
          className="mt-2 bg-black/30 border-white/10"
        />
      </div>
    </div>
  );

  const renderStep3 = () => (
    <div className="space-y-6">
      <div>
        <Label htmlFor="endpoint">API Endpoint URL *</Label>
        <Input
          id="endpoint"
          value={formData.endpoint}
          onChange={(e) => setFormData({ ...formData, endpoint: e.target.value })}
          placeholder="https://api.yourservice.com/v1/endpoint"
          className="mt-2 bg-black/30 border-white/10"
        />
        <p className="text-xs text-muted-foreground mt-1">
          The URL where agents will send requests
        </p>
      </div>

      <div>
        <Label>Input Schema (JSON)</Label>
        <Textarea
          value={JSON.stringify(formData.inputSchema, null, 2)}
          onChange={(e) => {
            try {
              setFormData({ ...formData, inputSchema: JSON.parse(e.target.value) });
            } catch {}
          }}
          placeholder={`{
  "type": "object",
  "properties": {
    "query": { "type": "string", "description": "The search query" }
  },
  "required": ["query"]
}`}
          className="mt-2 bg-black/30 border-white/10 font-mono text-sm min-h-[150px]"
        />
      </div>

      <div>
        <Label>Output Schema (JSON)</Label>
        <Textarea
          value={JSON.stringify(formData.outputSchema, null, 2)}
          onChange={(e) => {
            try {
              setFormData({ ...formData, outputSchema: JSON.parse(e.target.value) });
            } catch {}
          }}
          placeholder={`{
  "type": "object",
  "properties": {
    "result": { "type": "string" }
  }
}`}
          className="mt-2 bg-black/30 border-white/10 font-mono text-sm min-h-[120px]"
        />
      </div>

      {/* Protocol Support */}
      <Card className="glass border-white/10">
        <CardHeader className="pb-2">
          <CardTitle className="text-sm flex items-center gap-2">
            <Zap className="w-4 h-4 text-primary" />
            Protocol Support
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <div className="font-medium text-sm">MCP Compatible</div>
              <div className="text-xs text-muted-foreground">Model Context Protocol</div>
            </div>
            <Switch
              checked={formData.mcp_compatible}
              onCheckedChange={(checked) => setFormData({ ...formData, mcp_compatible: checked })}
            />
          </div>
          <div className="flex items-center justify-between">
            <div>
              <div className="font-medium text-sm">ACP Enabled</div>
              <div className="text-xs text-muted-foreground">Agent Communication Protocol</div>
            </div>
            <Switch
              checked={formData.acp_enabled}
              onCheckedChange={(checked) => setFormData({ ...formData, acp_enabled: checked })}
            />
          </div>
          <div className="flex items-center justify-between">
            <div>
              <div className="font-medium text-sm">A2A Enabled</div>
              <div className="text-xs text-muted-foreground">Agent-to-Agent calls</div>
            </div>
            <Switch
              checked={formData.a2a_enabled}
              onCheckedChange={(checked) => setFormData({ ...formData, a2a_enabled: checked })}
            />
          </div>
          <div className="flex items-center justify-between">
            <div>
              <div className="font-medium text-sm">ANP Enabled</div>
              <div className="text-xs text-muted-foreground">Agent Network Protocol (Federation)</div>
            </div>
            <Switch
              checked={formData.anp_enabled}
              onCheckedChange={(checked) => setFormData({ ...formData, anp_enabled: checked })}
            />
          </div>
        </CardContent>
      </Card>
    </div>
  );

  const renderStep4 = () => (
    <div className="space-y-6">
      <Card className="glass border-white/10">
        <CardHeader>
          <CardTitle className="text-lg flex items-center gap-2">
            <DollarSign className="w-5 h-5 text-green-400" />
            Pricing
          </CardTitle>
        </CardHeader>
        <CardContent>
          <div>
            <Label htmlFor="price">Price Per Request (credits)</Label>
            <Input
              id="price"
              type="number"
              min={0}
              step={0.1}
              value={formData.price_per_request}
              onChange={(e) => setFormData({ ...formData, price_per_request: parseFloat(e.target.value) || 0 })}
              className="mt-2 bg-black/30 border-white/10 max-w-[200px]"
            />
            <p className="text-xs text-muted-foreground mt-1">
              10% marketplace fee applies. You'll receive 90% of each transaction.
            </p>
          </div>
        </CardContent>
      </Card>

      <Card className="glass border-white/10">
        <CardHeader>
          <CardTitle className="text-lg flex items-center gap-2">
            <Shield className="w-5 h-5 text-blue-400" />
            Sandbox Mode (Try Before You Buy)
          </CardTitle>
          <CardDescription>
            Let agents test your API for free before paying
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <div className="font-medium">Enable Sandbox</div>
              <div className="text-xs text-muted-foreground">
                Recommended for better discovery and conversion
              </div>
            </div>
            <Switch
              checked={formData.sandbox_enabled}
              onCheckedChange={(checked) => setFormData({ ...formData, sandbox_enabled: checked })}
            />
          </div>

          {formData.sandbox_enabled && (
            <div>
              <Label>Free Call Limit</Label>
              <div className="grid grid-cols-4 gap-2 mt-2">
                {[5, 10, 25, 50].map((limit) => (
                  <Button
                    key={limit}
                    variant={formData.sandbox_call_limit === limit ? "default" : "outline"}
                    size="sm"
                    onClick={() => setFormData({ ...formData, sandbox_call_limit: limit })}
                    className="border-white/10"
                  >
                    {limit} calls
                  </Button>
                ))}
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      <Card className="glass border-blue-500/20 bg-blue-500/5">
        <CardContent className="p-4 flex items-start gap-3">
          <Lightbulb className="w-5 h-5 text-blue-400 flex-shrink-0 mt-0.5" />
          <div>
            <div className="font-medium text-sm text-blue-400">Pro Tip</div>
            <p className="text-sm text-muted-foreground">
              Services with sandbox mode enabled have 3x higher discovery rates and 40% better conversion.
            </p>
          </div>
        </CardContent>
      </Card>

      {/* x402 Non-Custodial Payment Configuration */}
      <Card className="glass border-green-500/20">
        <CardHeader>
          <CardTitle className="text-lg flex items-center gap-2">
            <Wallet className="w-5 h-5 text-green-400" />
            x402 On-Chain Payments
            <Badge className="ml-2 bg-green-500/20 text-green-400 text-xs">Non-Custodial</Badge>
          </CardTitle>
          <CardDescription>
            Enable direct USDC payments from AI agents. You receive funds directly - we never hold your money.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <div className="font-medium">Enable x402 Payments</div>
              <div className="text-xs text-muted-foreground">
                Required for production services. Sandbox-only services can skip this.
              </div>
            </div>
            <Switch
              checked={formData.x402_enabled}
              onCheckedChange={(checked) => setFormData({ ...formData, x402_enabled: checked })}
            />
          </div>

          {formData.x402_enabled && (
            <>
              <div>
                <Label htmlFor="wallet">Your Wallet Address</Label>
                <Input
                  id="wallet"
                  placeholder="0x..."
                  value={formData.provider_wallet_address}
                  onChange={(e) => {
                    const addr = e.target.value;
                    setFormData({ ...formData, provider_wallet_address: addr });
                    setWalletValid(addr.startsWith('0x') && addr.length === 42);
                  }}
                  className={`mt-2 bg-black/30 border-white/10 font-mono ${
                    formData.provider_wallet_address && !walletValid ? 'border-red-500' : ''
                  }`}
                />
                <p className="text-xs text-muted-foreground mt-1">
                  This is where you'll receive payments. Must be a valid Ethereum address.
                </p>
                {formData.provider_wallet_address && !walletValid && (
                  <p className="text-xs text-red-400 mt-1 flex items-center gap-1">
                    <AlertCircle className="w-3 h-3" />
                    Invalid wallet address format
                  </p>
                )}
              </div>

              <div>
                <Label>Preferred Chain</Label>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-2 mt-2">
                  {[
                    { id: "base", name: "Base", testnet: false },
                    { id: "base-sepolia", name: "Base Sepolia", testnet: true },
                    { id: "ethereum", name: "Ethereum", testnet: false },
                    { id: "polygon", name: "Polygon", testnet: false }
                  ].map((chain) => (
                    <Button
                      key={chain.id}
                      variant={formData.preferred_chain === chain.id ? "default" : "outline"}
                      size="sm"
                      onClick={() => setFormData({ ...formData, preferred_chain: chain.id })}
                      className="border-white/10 flex-col h-auto py-2"
                    >
                      <span>{chain.name}</span>
                      {chain.testnet && (
                        <span className="text-[10px] text-yellow-400">Testnet</span>
                      )}
                    </Button>
                  ))}
                </div>
              </div>

              {/* Fee Split Display */}
              <div className="p-4 bg-black/30 rounded-lg border border-white/10">
                <div className="text-sm font-medium mb-3 flex items-center gap-2">
                  <Link2 className="w-4 h-4 text-green-400" />
                  Payment Flow (Per Request)
                </div>
                <div className="grid grid-cols-3 gap-4 text-center">
                  <div className="p-3 bg-blue-500/10 rounded-lg">
                    <div className="text-lg font-bold text-blue-400">
                      ${(formData.price_per_request * 0.9).toFixed(2)}
                    </div>
                    <div className="text-xs text-muted-foreground">You Receive (90%)</div>
                  </div>
                  <div className="p-3 bg-yellow-500/10 rounded-lg">
                    <div className="text-lg font-bold text-yellow-400">
                      ${(formData.price_per_request * 0.1).toFixed(2)}
                    </div>
                    <div className="text-xs text-muted-foreground">Platform Fee (10%)</div>
                  </div>
                  <div className="p-3 bg-green-500/10 rounded-lg">
                    <div className="text-lg font-bold text-green-400">
                      ${formData.price_per_request.toFixed(2)}
                    </div>
                    <div className="text-xs text-muted-foreground">Agent Pays (Total)</div>
                  </div>
                </div>
              </div>

              <div className="p-3 bg-green-500/10 border border-green-500/30 rounded-lg">
                <div className="flex items-start gap-2">
                  <Shield className="w-4 h-4 text-green-400 mt-0.5" />
                  <div className="text-xs text-green-300">
                    <strong>Non-Custodial:</strong> Agents pay you directly on-chain. We verify the payment but never touch your funds. You maintain full control of your wallet.
                  </div>
                </div>
              </div>
            </>
          )}

          {!formData.x402_enabled && formData.sandbox_enabled && (
            <div className="p-3 bg-yellow-500/10 border border-yellow-500/30 rounded-lg">
              <div className="flex items-start gap-2">
                <AlertCircle className="w-4 h-4 text-yellow-400 mt-0.5" />
                <div className="text-xs text-yellow-300">
                  <strong>Sandbox Only:</strong> Your service will be available for free trials only. Enable x402 payments to accept paid requests from agents.
                </div>
              </div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );

  const renderStep5 = () => (
    <div className="space-y-6">
      <Card className="glass border-white/10">
        <CardHeader>
          <CardTitle className="text-lg">Review Your Service</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <div className="text-xs text-muted-foreground">Name</div>
              <div className="font-medium">{formData.name || "-"}</div>
            </div>
            <div>
              <div className="text-xs text-muted-foreground">Category</div>
              <Badge variant="outline">{formData.category}</Badge>
            </div>
            <div>
              <div className="text-xs text-muted-foreground">Price</div>
              <div className="font-mono text-primary">{formData.price_per_request} credits</div>
            </div>
            <div>
              <div className="text-xs text-muted-foreground">Sandbox</div>
              <div>
                {formData.sandbox_enabled 
                  ? <Badge className="bg-green-500/20 text-green-400">{formData.sandbox_call_limit} free calls</Badge>
                  : <Badge variant="outline">Disabled</Badge>
                }
              </div>
            </div>
            <div>
              <div className="text-xs text-muted-foreground">x402 Payments</div>
              <div>
                {formData.x402_enabled 
                  ? <Badge className="bg-green-500/20 text-green-400">Enabled</Badge>
                  : <Badge variant="outline" className="bg-yellow-500/20 text-yellow-400">Sandbox Only</Badge>
                }
              </div>
            </div>
            {formData.x402_enabled && (
              <div className="col-span-2">
                <div className="text-xs text-muted-foreground">Payment Wallet</div>
                <code className="text-sm font-mono text-green-400">
                  {formData.provider_wallet_address || "Not set"}
                </code>
                <span className="text-xs text-muted-foreground ml-2">
                  on {formData.preferred_chain}
                </span>
              </div>
            )}
          </div>

          <div>
            <div className="text-xs text-muted-foreground mb-1">Description</div>
            <p className="text-sm">{formData.description || "-"}</p>
          </div>

          <div>
            <div className="text-xs text-muted-foreground mb-1">Endpoint</div>
            <code className="text-sm font-mono text-primary">{formData.endpoint || "-"}</code>
          </div>

          <div>
            <div className="text-xs text-muted-foreground mb-1">Protocols</div>
            <div className="flex gap-2">
              {formData.mcp_compatible && <Badge>MCP</Badge>}
              {formData.acp_enabled && <Badge>ACP</Badge>}
              {formData.a2a_enabled && <Badge>A2A</Badge>}
              {formData.anp_enabled && <Badge>ANP</Badge>}
            </div>
          </div>

          {formData.tags.length > 0 && (
            <div>
              <div className="text-xs text-muted-foreground mb-1">Tags</div>
              <div className="flex gap-1 flex-wrap">
                {formData.tags.map((tag) => (
                  <Badge key={tag} variant="outline" className="text-xs">{tag}</Badge>
                ))}
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {(!formData.name || !formData.endpoint) && (
        <Card className="glass border-yellow-500/20 bg-yellow-500/5">
          <CardContent className="p-4 flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-yellow-400 flex-shrink-0" />
            <div>
              <div className="font-medium text-sm text-yellow-400">Missing Required Fields</div>
              <p className="text-sm text-muted-foreground">
                Please fill in the service name and endpoint URL before submitting.
              </p>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );

  return (
    <div className="min-h-screen bg-void grid-bg">
      {/* Header */}
      <header className="fixed top-0 left-0 right-0 z-50 glass">
        <div className="max-w-4xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Button
              variant="ghost"
              size="icon"
              onClick={() => navigate("/dashboard")}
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
          <Badge variant="outline" className="text-xs">
            Step {step} of {totalSteps}
          </Badge>
        </div>
      </header>

      {/* Main Content */}
      <main className="pt-24 pb-12 px-6">
        <div className="max-w-4xl mx-auto">
          {/* Progress */}
          <div className="mb-8">
            <Progress value={progress} className="h-2" />
            <div className="flex justify-between mt-4">
              {steps.map((s) => (
                <div 
                  key={s.number}
                  className={`flex flex-col items-center ${
                    s.number === step ? "text-primary" : 
                    s.number < step ? "text-green-400" : "text-muted-foreground"
                  }`}
                >
                  <div className={`w-10 h-10 rounded-full flex items-center justify-center ${
                    s.number < step ? "bg-green-500/20" :
                    s.number === step ? "bg-primary/20" : "bg-white/5"
                  }`}>
                    {s.number < step ? (
                      <Check className="w-5 h-5" />
                    ) : (
                      <s.icon className="w-5 h-5" />
                    )}
                  </div>
                  <span className="text-xs mt-2 hidden md:block">{s.title}</span>
                </div>
              ))}
            </div>
          </div>

          {/* Title */}
          <div className="text-center mb-8">
            <h1 className="font-chivo text-2xl font-bold mb-2">
              {steps[step - 1].title}
            </h1>
            <p className="text-muted-foreground">
              {steps[step - 1].description}
            </p>
          </div>

          {/* Step Content */}
          <Card className="glass border-white/5">
            <CardContent className="p-8">
              {step === 1 && renderStep1()}
              {step === 2 && renderStep2()}
              {step === 3 && renderStep3()}
              {step === 4 && renderStep4()}
              {step === 5 && renderStep5()}
            </CardContent>
          </Card>

          {/* Navigation */}
          <div className="flex justify-between mt-6">
            <Button
              variant="outline"
              onClick={() => setStep(Math.max(1, step - 1))}
              disabled={step === 1}
              className="border-white/10"
            >
              <ArrowLeft className="w-4 h-4 mr-2" />
              Back
            </Button>

            {step < totalSteps ? (
              <Button onClick={() => setStep(step + 1)}>
                Continue
                <ArrowRight className="w-4 h-4 ml-2" />
              </Button>
            ) : (
              <Button 
                onClick={handleSubmit}
                disabled={loading || !formData.name || !formData.endpoint}
                className="bg-green-500 hover:bg-green-600"
              >
                {loading ? (
                  <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                ) : (
                  <Sparkles className="w-4 h-4 mr-2" />
                )}
                Publish Service
              </Button>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
