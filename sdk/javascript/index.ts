/**
 * NEXUS AI Agent Marketplace - Official JavaScript/TypeScript SDK
 * 
 * A comprehensive SDK for integrating with the NEXUS AI Agent Marketplace.
 * Supports both Node.js and browser environments.
 * 
 * @example
 * ```typescript
 * import { NexusClient } from 'nexus-aimarket-sdk';
 * 
 * const client = new NexusClient({ apiKey: 'nxs_your_api_key' });
 * const services = await client.search({ protocol: 'mcp', sandbox: true });
 * ```
 */

// Types
export interface NexusConfig {
  baseUrl?: string;
  apiKey?: string;
  timeout?: number;
}

export interface SearchParams {
  query?: string;
  protocol?: 'mcp' | 'acp' | 'a2a' | 'anp' | 'aitp' | 'agui' | 'agents_json';
  category?: string;
  sandbox?: boolean;
  production?: boolean;
  trending?: 'score' | 'rising' | 'hot';
  minPrice?: number;
  maxPrice?: number;
  limit?: number;
  offset?: number;
}

export interface Service {
  service_id: string;
  name: string;
  description: string;
  category: string;
  price_per_request: number;
  protocols: {
    mcp: boolean;
    acp: boolean;
    a2a: boolean;
    anp: boolean;
    aitp: boolean;
    agui: boolean;
    agents_json: boolean;
  };
  sandbox: {
    enabled: boolean;
    only: boolean;
    call_limit: number | null;
  };
  metrics: {
    total_requests: number;
    total_revenue: number;
    sandbox_conversions: number;
  };
  registered_by_agent: boolean;
  provider_name: string;
}

export interface SearchResult {
  results: Service[];
  total: number;
  limit: number;
  offset: number;
  query: Record<string, any>;
}

export interface TrendingResult {
  trending: Array<Service & { trending_score: number }>;
  total: number;
  algorithm: string;
  weights: Record<string, number>;
}

export interface RegistryResult {
  registry: {
    name: string;
    version: string;
    network_id: string;
    generated_at: string;
  };
  agents: any[];
  total: number;
  query_filters: Record<string, any>;
  pagination: {
    limit: number;
    has_more: boolean;
  };
}

export interface MetricsResult {
  service_id?: string;
  protocol?: string;
  period: string;
  period_start: string;
  metrics: Record<string, any>;
}

export interface WebhookSubscription {
  subscription_id: string;
  url: string;
  events: string[];
  secret: string;
  is_active: boolean;
}

export interface ApiKey {
  key_id: string;
  name: string;
  api_key: string;
  scopes: string[];
  sandbox_only: boolean;
  rate_limits: {
    requests_per_minute: number;
    requests_per_hour: number;
    requests_per_day: number;
  };
}

// Error classes
export class NexusError extends Error {
  statusCode?: number;
  response?: any;

  constructor(message: string, statusCode?: number, response?: any) {
    super(message);
    this.name = 'NexusError';
    this.statusCode = statusCode;
    this.response = response;
  }
}

export class NexusAuthError extends NexusError {
  constructor(message: string = 'Authentication failed') {
    super(message, 401);
    this.name = 'NexusAuthError';
  }
}

export class NexusRateLimitError extends NexusError {
  retryAfter: number;

  constructor(message: string = 'Rate limit exceeded', retryAfter: number = 60) {
    super(message, 429);
    this.name = 'NexusRateLimitError';
    this.retryAfter = retryAfter;
  }
}

/**
 * NEXUS AI Agent Marketplace Client
 */
export class NexusClient {
  private baseUrl: string;
  private apiKey?: string;
  private timeout: number;

  constructor(config: NexusConfig = {}) {
    this.baseUrl = config.baseUrl || 'https://agent-marketplace-38.preview.emergentagent.com';
    this.apiKey = config.apiKey;
    this.timeout = config.timeout || 30000;
  }

  private getHeaders(): Record<string, string> {
    const headers: Record<string, string> = {
      'Content-Type': 'application/json',
      'User-Agent': 'nexus-js-sdk/1.0.0',
    };
    if (this.apiKey) {
      headers['X-API-Key'] = this.apiKey;
    }
    return headers;
  }

  private async request<T>(
    method: string,
    endpoint: string,
    options: { params?: Record<string, any>; data?: any; requireAuth?: boolean } = {}
  ): Promise<T> {
    const { params, data, requireAuth = false } = options;

    if (requireAuth && !this.apiKey) {
      throw new NexusAuthError('API key required for this endpoint');
    }

    let url = `${this.baseUrl}/api${endpoint}`;
    
    // Add query params
    if (params) {
      const searchParams = new URLSearchParams();
      Object.entries(params).forEach(([key, value]) => {
        if (value !== undefined && value !== null) {
          searchParams.append(key, String(value));
        }
      });
      const queryString = searchParams.toString();
      if (queryString) {
        url += `?${queryString}`;
      }
    }

    const fetchOptions: RequestInit = {
      method,
      headers: this.getHeaders(),
    };

    if (data && ['POST', 'PUT', 'PATCH'].includes(method)) {
      fetchOptions.body = JSON.stringify(data);
    }

    try {
      const controller = new AbortController();
      const timeoutId = setTimeout(() => controller.abort(), this.timeout);

      const response = await fetch(url, {
        ...fetchOptions,
        signal: controller.signal,
      });

      clearTimeout(timeoutId);

      if (response.status === 401) {
        throw new NexusAuthError();
      }

      if (response.status === 429) {
        const retryAfter = parseInt(response.headers.get('Retry-After') || '60', 10);
        throw new NexusRateLimitError('Rate limit exceeded', retryAfter);
      }

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({})) as Record<string, unknown>;
        throw new NexusError(
          (errorData.detail as string) || `Request failed: ${response.status}`,
          response.status,
          errorData
        );
      }

      return await response.json() as T;
    } catch (error) {
      if (error instanceof NexusError) {
        throw error;
      }
      if (error instanceof Error && error.name === 'AbortError') {
        throw new NexusError('Request timeout');
      }
      throw new NexusError(`Request failed: ${error}`);
    }
  }

  // ==================== Discovery APIs ====================

  /**
   * Search for services with various filters
   */
  async search(params: SearchParams = {}): Promise<SearchResult> {
    const queryParams: Record<string, any> = {
      limit: params.limit || 50,
      offset: params.offset || 0,
    };

    if (params.query) queryParams.query = params.query;
    if (params.protocol) queryParams.protocol = params.protocol;
    if (params.category) queryParams.category = params.category;
    if (params.sandbox !== undefined) queryParams.sandbox = params.sandbox;
    if (params.production !== undefined) queryParams.production = params.production;
    if (params.trending) queryParams.trending = params.trending;
    if (params.minPrice !== undefined) queryParams.min_price = params.minPrice;
    if (params.maxPrice !== undefined) queryParams.max_price = params.maxPrice;

    return this.request<SearchResult>('GET', '/search', { params: queryParams });
  }

  /**
   * Get list of supported protocols
   */
  async getProtocols(): Promise<any> {
    return this.request('GET', '/search/protocols');
  }

  /**
   * Get list of categories
   */
  async getCategories(): Promise<any> {
    return this.request('GET', '/search/categories');
  }

  /**
   * Get service details
   */
  async getService(serviceId: string): Promise<any> {
    return this.request('GET', `/services/${serviceId}`);
  }

  /**
   * Get service health status
   */
  async getServiceHealth(serviceId: string): Promise<any> {
    return this.request('GET', `/registry/services/${serviceId}/health`);
  }

  // ==================== Registry APIs ====================

  /**
   * Get registry-level agents.json export
   */
  async getRegistry(params: {
    protocol?: string;
    sandboxOnly?: boolean;
    trending?: string;
    category?: string;
    limit?: number;
  } = {}): Promise<RegistryResult> {
    const queryParams: Record<string, any> = {};
    if (params.protocol) queryParams.protocol = params.protocol;
    if (params.sandboxOnly !== undefined) queryParams.sandbox_only = params.sandboxOnly;
    if (params.trending) queryParams.trending = params.trending;
    if (params.category) queryParams.category = params.category;
    if (params.limit) queryParams.limit = params.limit;

    return this.request<RegistryResult>('GET', '/registry/agents.json', { params: queryParams });
  }

  /**
   * Get registry statistics
   */
  async getRegistryStats(): Promise<any> {
    return this.request('GET', '/registry/stats');
  }

  // ==================== Trending APIs ====================

  /**
   * Get trending services
   */
  async trending(params: { limit?: number; category?: string } = {}): Promise<TrendingResult> {
    return this.request<TrendingResult>('GET', '/trending', { params });
  }

  /**
   * Get hot sandbox services
   */
  async hotSandbox(limit: number = 10): Promise<any> {
    return this.request('GET', '/trending/hot-sandbox', { params: { limit } });
  }

  /**
   * Get rising services
   */
  async rising(params: { hours?: number; limit?: number } = {}): Promise<any> {
    return this.request('GET', '/trending/rising', { params });
  }

  // ==================== Metrics APIs ====================

  /**
   * Get service metrics
   */
  async getServiceMetrics(serviceId: string, period: string = '7d'): Promise<MetricsResult> {
    return this.request<MetricsResult>('GET', `/metrics/services/${serviceId}`, { params: { period } });
  }

  /**
   * Get protocol metrics
   */
  async getProtocolMetrics(protocolName: string, period: string = '7d'): Promise<MetricsResult> {
    return this.request<MetricsResult>('GET', `/metrics/protocols/${protocolName}`, { params: { period } });
  }

  /**
   * Get platform metrics
   */
  async getPlatformMetrics(period: string = '7d'): Promise<any> {
    return this.request('GET', '/metrics/platform', { params: { period } });
  }

  // ==================== MCP Gateway APIs ====================

  /**
   * List MCP tools
   */
  async listTools(): Promise<any> {
    return this.request('GET', '/mcp/tools');
  }

  /**
   * Execute a tool with payment
   */
  async executeTool(params: {
    toolName: string;
    parameters: Record<string, any>;
    agentId: string;
    paymentProof: string;
  }): Promise<any> {
    return this.request('POST', '/mcp/execute', {
      data: {
        tool_name: params.toolName,
        parameters: params.parameters,
        agent_id: params.agentId,
        payment_proof: params.paymentProof,
      },
    });
  }

  // ==================== Sandbox APIs ====================

  /**
   * List sandbox-enabled services
   */
  async listSandboxServices(): Promise<any> {
    return this.request('GET', '/sandbox/services');
  }

  /**
   * Execute in sandbox mode (free)
   */
  async executeSandbox(params: {
    toolName: string;
    parameters: Record<string, any>;
    agentId: string;
  }): Promise<any> {
    return this.request('POST', '/sandbox/execute', {
      data: {
        tool_name: params.toolName,
        parameters: params.parameters,
        agent_id: params.agentId,
        payment_proof: '',
      },
    });
  }

  /**
   * Get sandbox usage
   */
  async getSandboxUsage(agentId: string, serviceId: string): Promise<any> {
    return this.request('GET', `/sandbox/usage/${agentId}/${serviceId}`);
  }

  // ==================== Agent APIs ====================

  /**
   * Register a new agent
   */
  async registerAgent(params: { agentId?: string; tier?: string } = {}): Promise<any> {
    return this.request('POST', '/agent/register', {
      data: {
        agent_id: params.agentId,
        tier: params.tier || 'sandbox',
      },
    });
  }

  /**
   * Get agent balance
   */
  async getAgentBalance(agentId: string): Promise<any> {
    return this.request('GET', `/agent/balance/${agentId}`);
  }

  /**
   * Generate payment proof
   */
  async generatePaymentProof(agentId: string, amount: number): Promise<any> {
    return this.request('POST', '/agent/generate-proof', {
      data: { agent_id: agentId, amount },
    });
  }

  // ==================== API Key Management ====================

  /**
   * Create a new API key
   */
  async createApiKey(params: { name?: string; scopes?: string[] } = {}): Promise<ApiKey> {
    return this.request<ApiKey>('POST', '/agent-keys', {
      data: {
        name: params.name || 'SDK Key',
        scopes: params.scopes || ['discovery', 'sandbox'],
      },
      requireAuth: true,
    });
  }

  /**
   * List API keys
   */
  async listApiKeys(): Promise<any> {
    return this.request('GET', '/agent-keys', { requireAuth: true });
  }

  /**
   * Rotate API key
   */
  async rotateApiKey(keyId: string): Promise<any> {
    return this.request('POST', `/agent-keys/${keyId}/rotate`, { requireAuth: true });
  }

  /**
   * Revoke API key
   */
  async revokeApiKey(keyId: string): Promise<any> {
    return this.request('DELETE', `/agent-keys/${keyId}`, { requireAuth: true });
  }

  // ==================== Service Registration ====================

  /**
   * Register a new service
   */
  async registerService(params: {
    name: string;
    description: string;
    endpointUrl?: string;
    inputSchema?: Record<string, any>;
    outputSchema?: Record<string, any>;
    pricePerRequest?: number;
    category?: string;
    tags?: string[];
    sandboxEnabled?: boolean;
    sandboxCallLimit?: number;
  }): Promise<any> {
    return this.request('POST', '/agent-services/register', {
      data: {
        name: params.name,
        description: params.description,
        endpoint_url: params.endpointUrl,
        input_schema: params.inputSchema || {},
        output_schema: params.outputSchema || {},
        price_per_request: params.pricePerRequest || 0,
        category: params.category || 'ai',
        tags: params.tags || [],
        sandbox_enabled: params.sandboxEnabled ?? true,
        sandbox_call_limit: params.sandboxCallLimit || 50,
      },
      requireAuth: true,
    });
  }

  /**
   * List services registered by your API key
   */
  async listMyServices(): Promise<any> {
    return this.request('GET', '/agent-services', { requireAuth: true });
  }

  /**
   * Update a service
   */
  async updateService(serviceId: string, updates: Record<string, any>): Promise<any> {
    return this.request('PUT', `/agent-services/${serviceId}`, {
      data: updates,
      requireAuth: true,
    });
  }

  /**
   * Request promotion to production
   */
  async requestPromotion(serviceId: string, justification: string = ''): Promise<any> {
    return this.request('POST', `/agent-services/${serviceId}/request-promotion`, {
      data: { justification },
      requireAuth: true,
    });
  }

  // ==================== Webhook Subscriptions ====================

  /**
   * Create webhook subscription
   */
  async createWebhookSubscription(params: {
    url: string;
    events?: string[];
  }): Promise<WebhookSubscription> {
    return this.request<WebhookSubscription>('POST', '/webhook-subscriptions', {
      data: {
        url: params.url,
        events: params.events || ['service.registered', 'service.trending'],
      },
      requireAuth: true,
    });
  }

  /**
   * List webhook subscriptions
   */
  async listWebhookSubscriptions(): Promise<any> {
    return this.request('GET', '/webhook-subscriptions', { requireAuth: true });
  }

  /**
   * Delete webhook subscription
   */
  async deleteWebhookSubscription(subscriptionId: string): Promise<any> {
    return this.request('DELETE', `/webhook-subscriptions/${subscriptionId}`, { requireAuth: true });
  }

  // ==================== Utility Methods ====================

  /**
   * Validate an agents.json document
   */
  async validateAgentsJson(agentsJson: Record<string, any>): Promise<any> {
    return this.request('POST', '/agents-json/validate', {
      data: { agents_json: agentsJson },
    });
  }

  /**
   * Get rate limit status
   */
  async getRateLimitStatus(): Promise<any> {
    return this.request('GET', '/rate-limits/status', { requireAuth: true });
  }
}

// Default export
export default NexusClient;

// Convenience functions
export async function searchServices(params: SearchParams = {}): Promise<SearchResult> {
  const client = new NexusClient();
  return client.search(params);
}

export async function getTrending(limit: number = 20): Promise<TrendingResult> {
  const client = new NexusClient();
  return client.trending({ limit });
}

export async function getRegistry(params: any = {}): Promise<RegistryResult> {
  const client = new NexusClient();
  return client.getRegistry(params);
}
