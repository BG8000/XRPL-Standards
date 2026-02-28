import { useState, useEffect } from "react";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Badge } from "../components/ui/badge";
import { Input } from "../components/ui/input";
import { Textarea } from "../components/ui/textarea";
import { Label } from "../components/ui/label";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "../components/ui/tabs";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "../components/ui/select";
import { 
  Brain, 
  Code2, 
  FileText, 
  Sparkles, 
  PenTool, 
  Database, 
  Heart, 
  FileSearch, 
  Languages,
  Image,
  CheckCircle,
  Bot,
  Network,
  Loader2,
  Copy,
  ExternalLink,
  Zap,
  DollarSign,
  ArrowRight,
  Terminal,
  Play,
  Shield,
  Users,
  HardDrive,
  Mail,
  DatabaseZap,
  Regex,
  ScrollText,
  FileJson,
  BarChart3,
  ClipboardList,
  BookOpen,
  GitCommit,
  AlertTriangle,
  Clock,
  Wand2,
  MessageSquareText,
  Globe2
} from "lucide-react";
import { toast } from "sonner";

const API_URL = process.env.REACT_APP_BACKEND_URL;

// Service definitions with icons and colors
const SERVICES = [
  {
    id: "ipfs_storage",
    name: "IPFS Decentralized Storage",
    description: "Pin, retrieve, and manage content on IPFS via Pinata - real decentralized storage",
    icon: HardDrive,
    color: "from-teal-500 to-emerald-500",
    price: "0.05",
    endpoint: "/pin/json",
    category: "storage",
    isIPFS: true,
    testInput: { content: { message: "Hello IPFS!", timestamp: new Date().toISOString() }, name: "test_pin" }
  },
  {
    id: "ai_research",
    name: "AI Research Assistant",
    description: "Deep research on any topic with structured findings and recommendations",
    icon: Brain,
    color: "from-blue-500 to-cyan-500",
    price: "0.50",
    endpoint: "/research",
    category: "research",
    testInput: { topic: "Benefits of AI agents in business", depth: "quick" }
  },
  {
    id: "code_review",
    name: "Code Review API",
    description: "Security, performance, and style analysis for your code",
    icon: Code2,
    color: "from-green-500 to-emerald-500",
    price: "0.25",
    endpoint: "/code-review",
    category: "development",
    testInput: { code: "def hello():\n  print('Hello World')", language: "python" }
  },
  {
    id: "document_extract",
    name: "Document Extractor",
    description: "Extract structured data (dates, names, amounts) from text documents",
    icon: FileText,
    color: "from-orange-500 to-amber-500",
    price: "0.30",
    endpoint: "/document-extract",
    category: "data",
    testInput: { text: "John Smith signed on Jan 15, 2024 for $50,000", extract_fields: ["names", "dates", "amounts"] }
  },
  {
    id: "multi_model",
    name: "Multi-Model AI Router",
    description: "Intelligently routes prompts to the best AI model",
    icon: Sparkles,
    color: "from-purple-500 to-pink-500",
    price: "0.15",
    endpoint: "/multi-model",
    category: "ai",
    testInput: { prompt: "Write a haiku about coding", optimize_for: "quality", task_type: "creative" }
  },
  {
    id: "content_generator",
    name: "AI Content Generator",
    description: "Create blog posts, social media, emails, and marketing copy",
    icon: PenTool,
    color: "from-pink-500 to-rose-500",
    price: "0.40",
    endpoint: "/content-generator",
    category: "content",
    testInput: { content_type: "social_media", topic: "AI innovation", tone: "professional", length: "short" }
  },
  {
    id: "text_to_sql",
    name: "Text-to-SQL Converter",
    description: "Convert natural language questions to optimized SQL queries",
    icon: Database,
    color: "from-indigo-500 to-blue-500",
    price: "0.20",
    endpoint: "/text-to-sql",
    category: "development",
    testInput: { question: "Get all active users", table_schema: "CREATE TABLE users (id INT, name VARCHAR, active BOOLEAN)", database_type: "postgresql" }
  },
  {
    id: "sentiment_analysis",
    name: "Sentiment Analysis API",
    description: "Analyze emotional tone, detect emotions, and aspect-based opinions",
    icon: Heart,
    color: "from-red-500 to-pink-500",
    price: "0.10",
    endpoint: "/sentiment-analysis",
    category: "analysis",
    testInput: { text: "I absolutely love this product! Amazing quality!", analysis_type: "comprehensive" }
  },
  {
    id: "summarizer",
    name: "AI Data Summarizer",
    description: "Summarize long documents while preserving key information",
    icon: FileSearch,
    color: "from-teal-500 to-cyan-500",
    price: "0.15",
    endpoint: "/summarize",
    category: "content",
    testInput: { content: "Artificial intelligence is transforming industries worldwide. Machine learning enables computers to learn from data patterns.", summary_type: "concise" }
  },
  {
    id: "translation",
    name: "AI Translation Service",
    description: "High-quality translations with cultural awareness (50+ languages)",
    icon: Languages,
    color: "from-violet-500 to-purple-500",
    price: "0.12",
    endpoint: "/translate",
    category: "content",
    testInput: { text: "Hello, how are you today?", target_language: "spanish", formality: "neutral" }
  },
  {
    id: "image_analysis",
    name: "Image Analysis API",
    description: "Comprehensive image understanding - objects, text, colors, and Q&A",
    icon: Image,
    color: "from-amber-500 to-orange-500",
    price: "0.35",
    endpoint: "/image-analysis",
    category: "analysis",
    testInput: { image_description: "A sunset over mountains with orange and purple sky", analysis_type: "comprehensive" }
  },
  {
    id: "data_validation",
    name: "Data Validation API",
    description: "Intelligent data quality checks, schema validation, and business rules",
    icon: CheckCircle,
    color: "from-emerald-500 to-green-500",
    price: "0.18",
    endpoint: "/data-validation",
    category: "data",
    testInput: { data: { email: "test@example.com", age: 25, name: "John" }, validation_type: "comprehensive" }
  },
  {
    id: "ai_teammate",
    name: "AI Teammate Agent",
    description: "Context-aware AI partner for data processing, content, debugging, and workflows",
    icon: Bot,
    color: "from-cyan-500 to-blue-500",
    price: "0.60",
    endpoint: "/teammate",
    category: "agent",
    isAgent: true,
    testInput: { task: "Help me write a Python function to calculate fibonacci numbers", task_type: "debugging" }
  },
  {
    id: "mcp_bridge",
    name: "MCP Bridge Agent",
    description: "Intelligent bridge to MCP servers - formats requests and parses responses",
    icon: Network,
    color: "from-slate-500 to-zinc-500",
    price: "0.25",
    endpoint: "/mcp-bridge",
    category: "agent",
    isAgent: true,
    testInput: { mcp_server: "ipfs", operation: "upload", parameters: { file: "test.txt", pin: true } }
  },
  // === NEW DEVELOPER TOOLS (12 services) ===
  {
    id: "email_compose",
    name: "Email/Message Composer",
    description: "Draft professional emails, Slack messages, and LinkedIn outreach",
    icon: Mail,
    color: "from-rose-500 to-pink-500",
    price: "0.10",
    endpoint: "/email-compose",
    category: "content",
    testInput: { purpose: "follow up on job interview", tone: "professional", recipient_context: "hiring manager" }
  },
  {
    id: "sql_builder",
    name: "SQL Query Builder",
    description: "Convert natural language to optimized SQL queries",
    icon: DatabaseZap,
    color: "from-blue-600 to-indigo-600",
    price: "0.15",
    endpoint: "/sql-builder",
    category: "development",
    testInput: { natural_language: "get all users who signed up last month", database_type: "postgresql" }
  },
  {
    id: "regex_generator",
    name: "Regex Generator",
    description: "Natural language to regex patterns with testing",
    icon: Regex,
    color: "from-amber-500 to-orange-500",
    price: "0.10",
    endpoint: "/regex-generator",
    category: "development",
    testInput: { description: "match email addresses", test_strings: ["test@example.com", "invalid"], flavor: "python" }
  },
  {
    id: "log_analyzer",
    name: "Log Analyzer",
    description: "Parse logs, identify errors, patterns, and suggest fixes",
    icon: ScrollText,
    color: "from-red-500 to-rose-500",
    price: "0.25",
    endpoint: "/log-analyzer",
    category: "analysis",
    testInput: { logs: "ERROR 2024-01-15 Connection timeout\nWARN 2024-01-15 Retry attempt 1", focus: "errors" }
  },
  {
    id: "data_transform",
    name: "CSV/JSON Transformer",
    description: "Convert and reshape data between formats",
    icon: FileJson,
    color: "from-emerald-500 to-green-500",
    price: "0.10",
    endpoint: "/data-transform",
    category: "data",
    testInput: { data: "name,age\\nAlice,30\\nBob,25", input_format: "csv", output_format: "json" }
  },
  {
    id: "data_profile",
    name: "Data Profiler",
    description: "Analyze dataset structure, types, and quality",
    icon: BarChart3,
    color: "from-violet-500 to-purple-500",
    price: "0.20",
    endpoint: "/data-profile",
    category: "analysis",
    testInput: { data: "[{\"name\":\"Alice\",\"age\":30},{\"name\":\"Bob\",\"age\":null}]", detect_anomalies: true }
  },
  {
    id: "meeting_notes",
    name: "Meeting Notes Summarizer",
    description: "Transcript to action items, decisions, and structured notes",
    icon: ClipboardList,
    color: "from-sky-500 to-cyan-500",
    price: "0.20",
    endpoint: "/meeting-notes",
    category: "content",
    testInput: { transcript: "John: We need to ship by Friday. Sarah: I'll handle the frontend. Action: Sarah to complete UI by Thursday.", meeting_type: "standup" }
  },
  {
    id: "doc_writer",
    name: "Documentation Writer",
    description: "Generate API docs, README, docstrings from code",
    icon: BookOpen,
    color: "from-teal-500 to-cyan-500",
    price: "0.25",
    endpoint: "/doc-writer",
    category: "development",
    testInput: { code: "def calculate_tax(amount, rate=0.1):\\n    return amount * rate", doc_type: "docstring", language: "python" }
  },
  {
    id: "changelog",
    name: "Changelog Generator",
    description: "Git commits to readable, categorized changelog",
    icon: GitCommit,
    color: "from-gray-500 to-slate-500",
    price: "0.15",
    endpoint: "/changelog",
    category: "development",
    testInput: { commits: "feat: add user auth\\nfix: resolve login bug\\nchore: update deps", version: "1.2.0" }
  },
  {
    id: "error_explain",
    name: "Error Explainer",
    description: "Stack trace to human explanation with fix suggestions",
    icon: AlertTriangle,
    color: "from-red-600 to-orange-600",
    price: "0.15",
    endpoint: "/error-explain",
    category: "development",
    testInput: { error: "TypeError: Cannot read property 'map' of undefined\\n    at Array.map (<anonymous>)", language: "javascript" }
  },
  {
    id: "commit_message",
    name: "Git Commit Message Writer",
    description: "Generate conventional commit messages from diffs",
    icon: GitCommit,
    color: "from-orange-500 to-amber-500",
    price: "0.05",
    endpoint: "/commit-message",
    category: "development",
    testInput: { diff: "Added new login component with email validation", style: "conventional" }
  },
  {
    id: "cron_builder",
    name: "Cron Expression Builder",
    description: "Natural language to cron syntax with explanations",
    icon: Clock,
    color: "from-indigo-500 to-violet-500",
    price: "0.05",
    endpoint: "/cron-builder",
    category: "development",
    testInput: { description: "every weekday at 9:30 AM", format: "standard" }
  },
  // === HIGH-VOLUME AGENTS (3 services) ===
  {
    id: "grammar_fix",
    name: "Grammar/Tone Fixer",
    description: "Fix grammar, spelling, punctuation and adjust tone instantly",
    icon: Wand2,
    color: "from-pink-500 to-rose-500",
    price: "0.02",
    endpoint: "/grammar-fix",
    category: "content",
    isHighVolume: true,
    testInput: { text: "i cant beleive how good this is working, its amazing!", tone: "professional", fix_grammar: true }
  },
  {
    id: "code_explain",
    name: "Code Snippet Explainer",
    description: "Explain any code in plain English - perfect for learning",
    icon: MessageSquareText,
    color: "from-cyan-500 to-blue-500",
    price: "0.05",
    endpoint: "/code-explain",
    category: "development",
    isHighVolume: true,
    testInput: { code: "const debounce = (fn, ms) => { let t; return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), ms); }; };", language: "javascript", detail_level: "medium" }
  },
  {
    id: "quick_translate",
    name: "Quick Translator",
    description: "Fast, accurate translation for short text snippets",
    icon: Globe2,
    color: "from-green-500 to-emerald-500",
    price: "0.03",
    endpoint: "/quick-translate",
    category: "content",
    isHighVolume: true,
    testInput: { text: "Hello, how are you today?", target_language: "Spanish", source_language: "auto" }
  },
  // === HIGH-VALUE AGENTS ===
  {
    id: "orchestrator",
    name: "Orchestrator Agent",
    description: "Chain multiple AI services into automated workflows. Describe a goal, it plans and executes.",
    icon: Sparkles,
    color: "from-amber-500 to-orange-500",
    price: "1.00",
    endpoint: "/orchestrator",
    category: "agent",
    isAgent: true,
    testInput: { goal: "Research AI safety, then summarize the findings", max_steps: 2 }
  },
  {
    id: "trust_score",
    name: "Trust & Reputation Agent",
    description: "Generate on-chain trust scores for Cardano wallets and agents using Masumi transaction data",
    icon: Shield,
    color: "from-emerald-500 to-teal-500",
    price: "0.75",
    endpoint: "/trust-score",
    category: "agent",
    isAgent: true,
    testInput: { wallet_address: "addr1qx9an958ggledheyjkqctjh99tzxx7an06tuccx883lwanwquwzf3z3al2sap22qszlg9rcn2wlvdawe5rrcje5ej0ls0resat", include_details: true }
  }
];

const CATEGORIES = [
  { id: "all", name: "All Services", count: 31 },
  { id: "storage", name: "Storage", count: 1 },
  { id: "agent", name: "AI Agents", count: 4 },
  { id: "ai", name: "AI/ML", count: 1 },
  { id: "content", name: "Content", count: 7 },
  { id: "development", name: "Development", count: 10 },
  { id: "analysis", name: "Analysis", count: 4 },
  { id: "data", name: "Data", count: 3 },
  { id: "research", name: "Research", count: 1 }
];

export default function OriginalServicesPage() {
  const [services, setServices] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedCategory, setSelectedCategory] = useState("all");
  const [selectedService, setSelectedService] = useState(null);
  const [testInput, setTestInput] = useState("");
  const [testResult, setTestResult] = useState(null);
  const [testing, setTesting] = useState(false);

  useEffect(() => {
    fetchServices();
  }, []);

  const fetchServices = async () => {
    try {
      const response = await fetch(`${API_URL}/api/original-services/`);
      const data = await response.json();
      setServices(data.services || []);
    } catch (error) {
      console.error("Failed to fetch services:", error);
      toast.error("Failed to load services");
    } finally {
      setLoading(false);
    }
  };

  const testService = async (service) => {
    setTesting(true);
    setTestResult(null);
    
    try {
      // IPFS services use /api/ipfs/ endpoint, others use /api/original-services/
      const endpoint = service.isIPFS 
        ? `${API_URL}/api/ipfs${service.endpoint}`
        : `${API_URL}/api/original-services${service.endpoint}`;
      
      const response = await fetch(endpoint, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Payment-Proof": "sandbox_test"
        },
        body: testInput || JSON.stringify(service.testInput)
      });
      
      const data = await response.json();
      setTestResult(data);
      toast.success("Service tested successfully!");
    } catch (error) {
      console.error("Test failed:", error);
      toast.error("Test failed");
      setTestResult({ error: error.message });
    } finally {
      setTesting(false);
    }
  };

  const filteredServices = selectedCategory === "all" 
    ? SERVICES 
    : SERVICES.filter(s => s.category === selectedCategory);

  const copyEndpoint = (service) => {
    const endpoint = service.isIPFS 
      ? `${API_URL}/api/ipfs${service.endpoint}`
      : `${API_URL}/api/original-services${service.endpoint}`;
    navigator.clipboard.writeText(endpoint);
    toast.success("Endpoint copied!");
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-background via-background to-purple-950/10">
      {/* Hero Section */}
      <div className="relative overflow-hidden">
        <div className="absolute inset-0 bg-grid-white/5 [mask-image:radial-gradient(ellipse_at_center,transparent_20%,black)]" />
        <div className="relative max-w-7xl mx-auto px-4 py-16 sm:py-24">
          <div className="text-center">
            <Badge className="mb-4 bg-purple-500/20 text-purple-300 border-purple-500/30">
              <Zap className="w-3 h-3 mr-1" />
              Powered by Emergent LLM Key
            </Badge>
            <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight">
              <span className="bg-gradient-to-r from-purple-400 via-pink-400 to-cyan-400 bg-clip-text text-transparent">
                AI Services Catalog
              </span>
            </h1>
            <p className="mt-4 text-lg sm:text-xl text-muted-foreground max-w-3xl mx-auto">
              31 production-ready AI services for autonomous agents. 
              Pay with ADA via Masumi Protocol on Cardano. Non-custodial escrow.
            </p>
            
            {/* Stats */}
            <div className="mt-8 flex flex-wrap justify-center gap-8">
              <div className="text-center">
                <div className="text-3xl font-bold text-purple-400">31</div>
                <div className="text-sm text-muted-foreground">Services</div>
              </div>
              <div className="text-center">
                <div className="text-3xl font-bold text-green-400">$0.02</div>
                <div className="text-sm text-muted-foreground">Starting Price</div>
              </div>
              <div className="text-center">
                <div className="text-3xl font-bold text-cyan-400">4</div>
                <div className="text-sm text-muted-foreground">AI Agents</div>
              </div>
              <div className="text-center">
                <div className="text-3xl font-bold text-pink-400">Masumi</div>
                <div className="text-sm text-muted-foreground">Cardano Escrow</div>
              </div>
            </div>

            {/* AI Disclosure Banner */}
            <div className="mt-8 max-w-2xl mx-auto">
              <div className="p-4 rounded-xl bg-purple-500/10 border border-purple-500/20 backdrop-blur-sm">
                <div className="flex items-center justify-center gap-2 text-sm text-muted-foreground">
                  <Sparkles className="w-4 h-4 text-purple-400" />
                  <span>
                    <strong className="text-purple-300">Powered by AI:</strong> Services use OpenAI GPT-5.2, Anthropic Claude & Google Gemini. 
                    <a href="/terms#ai-disclosure" className="ml-1 text-purple-400 hover:text-purple-300 underline">Learn more</a>
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 pb-16">
        {/* Category Filter */}
        <div className="mb-8">
          <div className="flex flex-wrap gap-2 justify-center">
            {CATEGORIES.map((cat) => (
              <Button
                key={cat.id}
                variant={selectedCategory === cat.id ? "default" : "outline"}
                size="sm"
                onClick={() => setSelectedCategory(cat.id)}
                className={selectedCategory === cat.id ? "bg-purple-600 hover:bg-purple-700" : ""}
                data-testid={`filter-${cat.id}`}
              >
                {cat.name}
                <Badge variant="secondary" className="ml-2 text-xs">
                  {cat.count}
                </Badge>
              </Button>
            ))}
          </div>
        </div>

        {/* Services Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredServices.map((service) => {
            const Icon = service.icon;
            return (
              <Card 
                key={service.id}
                className={`group relative overflow-hidden border-white/10 bg-black/40 backdrop-blur-sm hover:border-purple-500/50 transition-all duration-300 cursor-pointer ${
                  selectedService?.id === service.id ? "ring-2 ring-purple-500" : ""
                }`}
                onClick={() => {
                  setSelectedService(service);
                  setTestInput(JSON.stringify(service.testInput, null, 2));
                  setTestResult(null);
                }}
                data-testid={`service-card-${service.id}`}
              >
                {/* Gradient background */}
                <div className={`absolute inset-0 bg-gradient-to-br ${service.color} opacity-5 group-hover:opacity-10 transition-opacity`} />
                
                {service.isAgent && (
                  <div className="absolute top-3 right-3">
                    <Badge className="bg-cyan-500/20 text-cyan-300 border-cyan-500/30">
                      <Bot className="w-3 h-3 mr-1" />
                      Agent
                    </Badge>
                  </div>
                )}
                
                {service.isIPFS && (
                  <div className="absolute top-3 right-3">
                    <Badge className="bg-teal-500/20 text-teal-300 border-teal-500/30">
                      <HardDrive className="w-3 h-3 mr-1" />
                      IPFS
                    </Badge>
                  </div>
                )}
                
                <CardHeader className="pb-3">
                  <div className={`w-12 h-12 rounded-xl bg-gradient-to-br ${service.color} flex items-center justify-center mb-3`}>
                    <Icon className="w-6 h-6 text-white" />
                  </div>
                  <CardTitle className="text-lg font-semibold">{service.name}</CardTitle>
                  <CardDescription className="text-sm line-clamp-2">
                    {service.description}
                  </CardDescription>
                </CardHeader>
                
                <CardContent>
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <DollarSign className="w-4 h-4 text-green-400" />
                      <span className="font-mono font-bold text-green-400">{service.price} USDC</span>
                    </div>
                    <Button 
                      size="sm" 
                      variant="ghost" 
                      className="text-purple-400 hover:text-purple-300"
                      onClick={(e) => {
                        e.stopPropagation();
                        copyEndpoint(service);
                      }}
                    >
                      <Copy className="w-4 h-4" />
                    </Button>
                  </div>
                  
                  <div className="mt-3 flex items-center text-xs text-muted-foreground">
                    <Terminal className="w-3 h-3 mr-1" />
                    <code className="truncate">{service.isIPFS ? `/api/ipfs${service.endpoint}` : `/api/original-services${service.endpoint}`}</code>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>

        {/* Test Panel */}
        {selectedService && (
          <Card className="mt-8 border-purple-500/30 bg-black/60 backdrop-blur-sm" data-testid="test-panel">
            <CardHeader>
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className={`w-10 h-10 rounded-lg bg-gradient-to-br ${selectedService.color} flex items-center justify-center`}>
                    <selectedService.icon className="w-5 h-5 text-white" />
                  </div>
                  <div>
                    <CardTitle>Test: {selectedService.name}</CardTitle>
                    <CardDescription>
                      Sandbox mode - Free testing with X-Payment-Proof: sandbox_test
                    </CardDescription>
                  </div>
                </div>
                <Badge variant="outline" className="text-green-400 border-green-400/30">
                  Sandbox Mode
                </Badge>
              </div>
            </CardHeader>
            
            <CardContent>
              <Tabs defaultValue="test" className="w-full">
                <TabsList className="grid w-full grid-cols-3 bg-black/40">
                  <TabsTrigger value="test">Test Service</TabsTrigger>
                  <TabsTrigger value="docs">Documentation</TabsTrigger>
                  <TabsTrigger value="curl">cURL Example</TabsTrigger>
                </TabsList>
                
                <TabsContent value="test" className="space-y-4 mt-4">
                  <div>
                    <Label>Request Body (JSON)</Label>
                    <Textarea
                      value={testInput}
                      onChange={(e) => setTestInput(e.target.value)}
                      className="font-mono text-sm h-40 bg-black/40 border-white/10"
                      placeholder="Enter JSON request body..."
                      data-testid="test-input"
                    />
                  </div>
                  
                  <Button 
                    onClick={() => testService(selectedService)}
                    disabled={testing}
                    className="w-full bg-gradient-to-r from-purple-600 to-pink-600 hover:from-purple-700 hover:to-pink-700"
                    data-testid="run-test-btn"
                  >
                    {testing ? (
                      <>
                        <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                        Testing...
                      </>
                    ) : (
                      <>
                        <Play className="w-4 h-4 mr-2" />
                        Run Test (Free - Sandbox Mode)
                      </>
                    )}
                  </Button>
                  
                  {testResult && (
                    <div className="mt-4">
                      <Label>Response</Label>
                      <pre className="p-4 rounded-lg bg-black/60 border border-white/10 overflow-auto max-h-96 text-xs text-green-400 font-mono">
                        {JSON.stringify(testResult, null, 2)}
                      </pre>
                    </div>
                  )}
                </TabsContent>
                
                <TabsContent value="docs" className="mt-4">
                  <div className="space-y-4">
                    <div className="grid grid-cols-2 gap-4">
                      <div className="p-4 rounded-lg bg-black/40 border border-white/10">
                        <h4 className="font-semibold mb-2 flex items-center gap-2">
                          <DollarSign className="w-4 h-4 text-green-400" />
                          Pricing
                        </h4>
                        <p className="text-2xl font-mono font-bold text-green-400">{selectedService.price} USDC</p>
                        <p className="text-xs text-muted-foreground mt-1">
                          90% to provider, 10% platform fee
                        </p>
                      </div>
                      <div className="p-4 rounded-lg bg-black/40 border border-white/10">
                        <h4 className="font-semibold mb-2 flex items-center gap-2">
                          <Shield className="w-4 h-4 text-purple-400" />
                          Payment
                        </h4>
                        <p className="text-sm">Masumi Protocol</p>
                        <p className="text-xs text-muted-foreground mt-1">
                          Non-custodial escrow on Cardano
                        </p>
                      </div>
                    </div>
                    
                    <div className="p-4 rounded-lg bg-black/40 border border-white/10">
                      <h4 className="font-semibold mb-2">Endpoint</h4>
                      <code className="text-sm text-purple-400 break-all">
                        POST {API_URL}{selectedService.isIPFS ? `/api/ipfs${selectedService.endpoint}` : `/api/original-services${selectedService.endpoint}`}
                      </code>
                    </div>
                    
                    <div className="p-4 rounded-lg bg-black/40 border border-white/10">
                      <h4 className="font-semibold mb-2">Sample Input</h4>
                      <pre className="text-xs text-muted-foreground font-mono overflow-auto">
                        {JSON.stringify(selectedService.testInput, null, 2)}
                      </pre>
                    </div>
                  </div>
                </TabsContent>
                
                <TabsContent value="curl" className="mt-4">
                  <div className="p-4 rounded-lg bg-black/60 border border-white/10">
                    <pre className="text-xs text-green-400 font-mono whitespace-pre-wrap">
{`# Sandbox Test (Free)
curl -X POST "${API_URL}${selectedService.isIPFS ? `/api/ipfs${selectedService.endpoint}` : `/api/original-services${selectedService.endpoint}`}" \\
  -H "Content-Type: application/json" \\
  -H "X-Payment-Proof: sandbox_test" \\
  -d '${JSON.stringify(selectedService.testInput)}'

# Production (with Masumi escrow payment)
# 1. Create payment: POST ${API_URL}/api/masumi/create-payment
# 2. Lock ADA in escrow via Masumi
# 3. Include payment_id in header:
curl -X POST "${API_URL}${selectedService.isIPFS ? `/api/ipfs${selectedService.endpoint}` : `/api/original-services${selectedService.endpoint}`}" \\
  -H "Content-Type: application/json" \\
  -H "X-Payment-Proof: <masumi_payment_id>" \\
  -d '${JSON.stringify(selectedService.testInput)}'`}
                    </pre>
                    <Button
                      variant="outline"
                      size="sm"
                      className="mt-4"
                      onClick={() => {
                        const endpoint = selectedService.isIPFS 
                          ? `${API_URL}/api/ipfs${selectedService.endpoint}`
                          : `${API_URL}/api/original-services${selectedService.endpoint}`;
                        navigator.clipboard.writeText(
                          `curl -X POST "${endpoint}" -H "Content-Type: application/json" -H "X-Payment-Proof: sandbox_test" -d '${JSON.stringify(selectedService.testInput)}'`
                        );
                        toast.success("cURL command copied!");
                      }}
                    >
                      <Copy className="w-4 h-4 mr-2" />
                      Copy cURL Command
                    </Button>
                  </div>
                </TabsContent>
              </Tabs>
            </CardContent>
          </Card>
        )}

        {/* Agent Services Highlight */}
        <div className="mt-16">
          <div className="text-center mb-8">
            <Badge className="mb-4 bg-cyan-500/20 text-cyan-300 border-cyan-500/30">
              <Bot className="w-3 h-3 mr-1" />
              Advanced AI Agents
            </Badge>
            <h2 className="text-2xl sm:text-3xl font-bold">
              Intelligent Agent Services
            </h2>
            <p className="mt-2 text-muted-foreground max-w-2xl mx-auto">
              4 specialized AI agents — from workflow orchestration to on-chain trust scoring
            </p>
          </div>
          
          <div className="grid md:grid-cols-2 gap-6">
            {/* Orchestrator Agent */}
            <Card className="border-amber-500/30 bg-gradient-to-br from-amber-950/50 to-orange-950/50">
              <CardHeader>
                <div className="flex items-center gap-3">
                  <div className="w-14 h-14 rounded-xl bg-gradient-to-br from-amber-500 to-orange-500 flex items-center justify-center">
                    <Sparkles className="w-7 h-7 text-white" />
                  </div>
                  <div>
                    <CardTitle className="text-xl">Orchestrator Agent</CardTitle>
                    <CardDescription>Chain services into workflows</CardDescription>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-2 gap-3">
                  <div className="p-3 rounded-lg bg-black/30 border border-white/5">
                    <Zap className="w-5 h-5 text-amber-400 mb-2" />
                    <h4 className="font-medium text-sm">Auto-Planning</h4>
                    <p className="text-xs text-muted-foreground">LLM plans which services to chain</p>
                  </div>
                  <div className="p-3 rounded-lg bg-black/30 border border-white/5">
                    <Network className="w-5 h-5 text-orange-400 mb-2" />
                    <h4 className="font-medium text-sm">Service Chaining</h4>
                    <p className="text-xs text-muted-foreground">Up to 10 services in one workflow</p>
                  </div>
                </div>
                <p className="text-sm text-muted-foreground">
                  "Research quantum computing, summarize findings, translate to Japanese" — all in one call.
                </p>
                <div className="flex items-center justify-between pt-2 border-t border-white/10">
                  <span className="font-mono text-lg font-bold text-green-400">$1.00 USDC</span>
                  <Button 
                    size="sm"
                    className="bg-amber-600 hover:bg-amber-700"
                    onClick={() => {
                      const svc = SERVICES.find(s => s.id === "orchestrator");
                      setSelectedService(svc);
                      setTestInput(JSON.stringify(svc.testInput, null, 2));
                      document.querySelector('[data-testid="test-panel"]')?.scrollIntoView({ behavior: 'smooth' });
                    }}
                  >
                    Try It
                    <ArrowRight className="w-4 h-4 ml-2" />
                  </Button>
                </div>
              </CardContent>
            </Card>

            {/* Trust & Reputation Agent */}
            <Card className="border-emerald-500/30 bg-gradient-to-br from-emerald-950/50 to-teal-950/50">
              <CardHeader>
                <div className="flex items-center gap-3">
                  <div className="w-14 h-14 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-500 flex items-center justify-center">
                    <Shield className="w-7 h-7 text-white" />
                  </div>
                  <div>
                    <CardTitle className="text-xl">Trust & Reputation Agent</CardTitle>
                    <CardDescription>On-chain trust scores on Cardano</CardDescription>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-2 gap-3">
                  <div className="p-3 rounded-lg bg-black/30 border border-white/5">
                    <CheckCircle className="w-5 h-5 text-emerald-400 mb-2" />
                    <h4 className="font-medium text-sm">5 Trust Factors</h4>
                    <p className="text-xs text-muted-foreground">Completion, volume, diversity, disputes, maturity</p>
                  </div>
                  <div className="p-3 rounded-lg bg-black/30 border border-white/5">
                    <BarChart3 className="w-5 h-5 text-teal-400 mb-2" />
                    <h4 className="font-medium text-sm">Trust Tiers</h4>
                    <p className="text-xs text-muted-foreground">Platinum, Gold, Silver, Bronze, Unrated</p>
                  </div>
                </div>
                <p className="text-sm text-muted-foreground">
                  Analyze any Cardano wallet or agent's Masumi transaction history before you transact.
                </p>
                <div className="flex items-center justify-between pt-2 border-t border-white/10">
                  <span className="font-mono text-lg font-bold text-green-400">$0.75 USDC</span>
                  <Button 
                    size="sm"
                    className="bg-emerald-600 hover:bg-emerald-700"
                    onClick={() => {
                      const svc = SERVICES.find(s => s.id === "trust_score");
                      setSelectedService(svc);
                      setTestInput(JSON.stringify(svc.testInput, null, 2));
                      document.querySelector('[data-testid="test-panel"]')?.scrollIntoView({ behavior: 'smooth' });
                    }}
                  >
                    Try It
                    <ArrowRight className="w-4 h-4 ml-2" />
                  </Button>
                </div>
              </CardContent>
            </Card>

            {/* AI Teammate */}
            <Card className="border-cyan-500/30 bg-gradient-to-br from-cyan-950/50 to-blue-950/50">
              <CardHeader>
                <div className="flex items-center gap-3">
                  <div className="w-14 h-14 rounded-xl bg-gradient-to-br from-cyan-500 to-blue-500 flex items-center justify-center">
                    <Bot className="w-7 h-7 text-white" />
                  </div>
                  <div>
                    <CardTitle className="text-xl">AI Teammate Agent</CardTitle>
                    <CardDescription>Your intelligent work partner</CardDescription>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-2 gap-3">
                  <div className="p-3 rounded-lg bg-black/30 border border-white/5">
                    <Users className="w-5 h-5 text-cyan-400 mb-2" />
                    <h4 className="font-medium text-sm">Session Memory</h4>
                    <p className="text-xs text-muted-foreground">Maintains context across interactions</p>
                  </div>
                  <div className="p-3 rounded-lg bg-black/30 border border-white/5">
                    <Zap className="w-5 h-5 text-yellow-400 mb-2" />
                    <h4 className="font-medium text-sm">Multi-Task</h4>
                    <p className="text-xs text-muted-foreground">Data, content, debugging, workflows</p>
                  </div>
                </div>
                <div className="flex items-center justify-between pt-2 border-t border-white/10">
                  <span className="font-mono text-lg font-bold text-green-400">$0.60 USDC</span>
                  <Button 
                    size="sm"
                    className="bg-cyan-600 hover:bg-cyan-700"
                    onClick={() => {
                      const svc = SERVICES.find(s => s.id === "ai_teammate");
                      setSelectedService(svc);
                      setTestInput(JSON.stringify(svc.testInput, null, 2));
                      document.querySelector('[data-testid="test-panel"]')?.scrollIntoView({ behavior: 'smooth' });
                    }}
                  >
                    Try It
                    <ArrowRight className="w-4 h-4 ml-2" />
                  </Button>
                </div>
              </CardContent>
            </Card>
            
            {/* MCP Bridge */}
            <Card className="border-slate-500/30 bg-gradient-to-br from-slate-950/50 to-zinc-950/50">
              <CardHeader>
                <div className="flex items-center gap-3">
                  <div className="w-14 h-14 rounded-xl bg-gradient-to-br from-slate-500 to-zinc-500 flex items-center justify-center">
                    <Network className="w-7 h-7 text-white" />
                  </div>
                  <div>
                    <CardTitle className="text-xl">MCP Bridge Agent</CardTitle>
                    <CardDescription>Connect to any MCP server</CardDescription>
                  </div>
                </div>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-2">
                  <h4 className="font-medium text-sm">Supported MCP Servers</h4>
                  <div className="flex flex-wrap gap-2">
                    <Badge variant="outline" className="bg-blue-500/10 border-blue-500/30">IPFS</Badge>
                    <Badge variant="outline" className="bg-purple-500/10 border-purple-500/30">GitHub</Badge>
                    <Badge variant="outline" className="bg-green-500/10 border-green-500/30">Filesystem</Badge>
                    <Badge variant="outline" className="bg-orange-500/10 border-orange-500/30">Custom</Badge>
                  </div>
                </div>
                <div className="flex items-center justify-between pt-2 border-t border-white/10">
                  <span className="font-mono text-lg font-bold text-green-400">$0.25 USDC</span>
                  <Button 
                    size="sm"
                    className="bg-slate-600 hover:bg-slate-700"
                    onClick={() => {
                      const svc = SERVICES.find(s => s.id === "mcp_bridge");
                      setSelectedService(svc);
                      setTestInput(JSON.stringify(svc.testInput, null, 2));
                      document.querySelector('[data-testid="test-panel"]')?.scrollIntoView({ behavior: 'smooth' });
                    }}
                  >
                    Try It
                    <ArrowRight className="w-4 h-4 ml-2" />
                  </Button>
                </div>
              </CardContent>
            </Card>
          </div>
        </div>

        {/* How It Works */}
        <div className="mt-16">
          <div className="text-center mb-8">
            <h2 className="text-2xl sm:text-3xl font-bold">How It Works</h2>
            <p className="mt-2 text-muted-foreground">Non-custodial payments via Masumi Protocol on Cardano</p>
          </div>
          
          <div className="grid md:grid-cols-4 gap-4">
            <div className="text-center p-6 rounded-xl bg-black/40 border border-white/10">
              <div className="w-12 h-12 rounded-full bg-purple-500/20 flex items-center justify-center mx-auto mb-4">
                <span className="text-xl font-bold text-purple-400">1</span>
              </div>
              <h3 className="font-semibold mb-2">Discover</h3>
              <p className="text-sm text-muted-foreground">Browse 31 AI services or search via SKILL.md registry</p>
            </div>
            <div className="text-center p-6 rounded-xl bg-black/40 border border-white/10">
              <div className="w-12 h-12 rounded-full bg-green-500/20 flex items-center justify-center mx-auto mb-4">
                <span className="text-xl font-bold text-green-400">2</span>
              </div>
              <h3 className="font-semibold mb-2">Pay</h3>
              <p className="text-sm text-muted-foreground">Lock ADA in Masumi escrow on Cardano mainnet</p>
            </div>
            <div className="text-center p-6 rounded-xl bg-black/40 border border-white/10">
              <div className="w-12 h-12 rounded-full bg-cyan-500/20 flex items-center justify-center mx-auto mb-4">
                <span className="text-xl font-bold text-cyan-400">3</span>
              </div>
              <h3 className="font-semibold mb-2">Invoke</h3>
              <p className="text-sm text-muted-foreground">Call via A2A, MCP, or direct API with payment proof</p>
            </div>
            <div className="text-center p-6 rounded-xl bg-black/40 border border-white/10">
              <div className="w-12 h-12 rounded-full bg-pink-500/20 flex items-center justify-center mx-auto mb-4">
                <span className="text-xl font-bold text-pink-400">4</span>
              </div>
              <h3 className="font-semibold mb-2">Settle</h3>
              <p className="text-sm text-muted-foreground">Escrow auto-releases to provider. Non-custodial.</p>
            </div>
          </div>
        </div>

        {/* API Endpoint Summary */}
        <Card className="mt-16 border-white/10 bg-black/40">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Terminal className="w-5 h-5" />
              Quick Reference
            </CardTitle>
            <CardDescription>All service endpoints at a glance</CardDescription>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-white/10">
                    <th className="text-left py-3 px-4">Service</th>
                    <th className="text-left py-3 px-4">Endpoint</th>
                    <th className="text-right py-3 px-4">Price</th>
                  </tr>
                </thead>
                <tbody>
                  {SERVICES.map((service) => (
                    <tr key={service.id} className="border-b border-white/5 hover:bg-white/5">
                      <td className="py-3 px-4">
                        <div className="flex items-center gap-2">
                          <service.icon className="w-4 h-4 text-muted-foreground" />
                          {service.name}
                          {service.isAgent && (
                            <Badge variant="outline" className="text-xs">Agent</Badge>
                          )}
                          {service.isIPFS && (
                            <Badge variant="outline" className="text-xs text-teal-400 border-teal-400/30">IPFS</Badge>
                          )}
                        </div>
                      </td>
                      <td className="py-3 px-4">
                        <code className="text-xs text-purple-400">{service.isIPFS ? `/api/ipfs${service.endpoint}` : `/api/original-services${service.endpoint}`}</code>
                      </td>
                      <td className="py-3 px-4 text-right">
                        <span className="font-mono text-green-400">${service.price}</span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </CardContent>
        </Card>

        {/* Footer with Legal Links */}
        <div className="mt-12 pt-8 border-t border-white/10">
          <div className="flex flex-col sm:flex-row items-center justify-between gap-4 text-sm text-muted-foreground">
            <div className="flex items-center gap-2">
              <Sparkles className="w-4 h-4 text-purple-400" />
              <span>NEXUS AaaS on Cardano</span>
            </div>
            <div className="flex items-center gap-6">
              <a href="/terms" className="hover:text-purple-400 transition-colors">Terms of Service</a>
              <a href="/privacy" className="hover:text-purple-400 transition-colors">Privacy Policy</a>
              <a href="/developers" className="hover:text-purple-400 transition-colors">Developers</a>
            </div>
            <div className="text-xs">
              Masumi Protocol on Cardano Mainnet
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
