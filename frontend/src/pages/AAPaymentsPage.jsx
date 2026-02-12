import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { 
  Wallet, 
  Zap, 
  CheckCircle2, 
  XCircle, 
  Loader2,
  Code,
  ExternalLink,
  Copy,
  ArrowRight,
  Shield,
  Cpu,
  Fuel
} from 'lucide-react';

const API_URL = process.env.REACT_APP_BACKEND_URL || '';

export default function AAPaymentsPage() {
  const [status, setStatus] = useState(null);
  const [loading, setLoading] = useState(true);
  const [wallets, setWallets] = useState([]);
  const [activeTab, setActiveTab] = useState('overview');
  
  // Form states
  const [createWalletForm, setCreateWalletForm] = useState({
    agent_id: '',
    agent_name: ''
  });
  const [paymentForm, setPaymentForm] = useState({
    agent_id: '',
    service_id: '',
    amount_usd: '',
    provider_address: ''
  });
  const [formLoading, setFormLoading] = useState(false);
  const [result, setResult] = useState(null);

  useEffect(() => {
    fetchStatus();
    fetchWallets();
  }, []);

  const fetchStatus = async () => {
    try {
      const response = await fetch(`${API_URL}/api/aa/status`);
      const data = await response.json();
      setStatus(data);
    } catch (error) {
      console.error('Failed to fetch AA status:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchWallets = async () => {
    try {
      const response = await fetch(`${API_URL}/api/aa/agents/wallets`);
      const data = await response.json();
      setWallets(data.wallets || []);
    } catch (error) {
      console.error('Failed to fetch wallets:', error);
    }
  };

  const handleCreateWallet = async (e) => {
    e.preventDefault();
    setFormLoading(true);
    setResult(null);
    
    try {
      const response = await fetch(`${API_URL}/api/aa/agents/wallets`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(createWalletForm)
      });
      const data = await response.json();
      setResult({ type: 'wallet', data });
      if (data.status === 'created' || data.status === 'exists') {
        fetchWallets();
      }
    } catch (error) {
      setResult({ type: 'error', data: { error: error.message } });
    } finally {
      setFormLoading(false);
    }
  };

  const handleExecutePayment = async (e) => {
    e.preventDefault();
    setFormLoading(true);
    setResult(null);
    
    try {
      const response = await fetch(`${API_URL}/api/aa/payments/execute`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          ...paymentForm,
          amount_usd: parseFloat(paymentForm.amount_usd)
        })
      });
      const data = await response.json();
      setResult({ type: 'payment', data });
    } catch (error) {
      setResult({ type: 'error', data: { error: error.message } });
    } finally {
      setFormLoading(false);
    }
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
  };

  const StatusBadge = ({ enabled }) => (
    <span className={`inline-flex items-center gap-1 px-2 py-1 rounded-full text-xs font-medium ${
      enabled 
        ? 'bg-green-500/20 text-green-400' 
        : 'bg-yellow-500/20 text-yellow-400'
    }`}>
      {enabled ? <CheckCircle2 className="w-3 h-3" /> : <XCircle className="w-3 h-3" />}
      {enabled ? 'Enabled' : 'Not Configured'}
    </span>
  );

  if (loading) {
    return (
      <div className="min-h-screen bg-slate-900 flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-900 text-white p-6">
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-3xl font-bold flex items-center gap-3">
              <Zap className="w-8 h-8 text-yellow-400" />
              Account Abstraction Payments
            </h1>
            <p className="text-slate-400 mt-1">
              Gas-abstracted on-chain execution for AI agents
            </p>
          </div>
          <StatusBadge enabled={status?.enabled} />
        </div>

        {/* Architecture Overview */}
        <Card className="bg-slate-800 border-slate-700">
          <CardHeader>
            <CardTitle className="text-white flex items-center gap-2">
              <Shield className="w-5 h-5 text-blue-400" />
              P1 Architecture
            </CardTitle>
            <CardDescription>
              K8s-compatible, REST-only implementation
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="bg-slate-900/50 rounded-lg p-4 border border-slate-700">
                <div className="flex items-center gap-2 mb-2">
                  <Wallet className="w-5 h-5 text-purple-400" />
                  <h3 className="font-semibold text-white">Privy Server Wallets</h3>
                </div>
                <p className="text-sm text-slate-400 mb-2">
                  Server-side wallet management for AI agents via REST API
                </p>
                <StatusBadge enabled={status?.components?.privy_wallets?.enabled} />
              </div>
              
              <div className="bg-slate-900/50 rounded-lg p-4 border border-slate-700">
                <div className="flex items-center gap-2 mb-2">
                  <Cpu className="w-5 h-5 text-green-400" />
                  <h3 className="font-semibold text-white">Gelato Bundler</h3>
                </div>
                <p className="text-sm text-slate-400 mb-2">
                  ERC-4337 UserOperation bundling and submission
                </p>
                <StatusBadge enabled={status?.components?.gelato_bundler?.enabled} />
              </div>
              
              <div className="bg-slate-900/50 rounded-lg p-4 border border-slate-700">
                <div className="flex items-center gap-2 mb-2">
                  <Fuel className="w-5 h-5 text-orange-400" />
                  <h3 className="font-semibold text-white">Gelato Paymaster</h3>
                </div>
                <p className="text-sm text-slate-400 mb-2">
                  Gas sponsorship via unified Gas Tank
                </p>
                <StatusBadge enabled={status?.components?.gelato_paymaster?.enabled} />
              </div>
            </div>

            {/* Flow Diagram */}
            <div className="mt-6 p-4 bg-slate-900 rounded-lg border border-slate-700">
              <h4 className="text-sm font-medium text-slate-300 mb-3">Payment Flow</h4>
              <div className="flex items-center justify-between text-xs">
                <div className="text-center">
                  <div className="w-16 h-16 rounded-full bg-purple-500/20 flex items-center justify-center mb-1">
                    <span className="text-2xl">🤖</span>
                  </div>
                  <span className="text-slate-400">AI Agent</span>
                </div>
                <ArrowRight className="w-4 h-4 text-slate-600" />
                <div className="text-center">
                  <div className="w-16 h-16 rounded-full bg-blue-500/20 flex items-center justify-center mb-1">
                    <Wallet className="w-6 h-6 text-blue-400" />
                  </div>
                  <span className="text-slate-400">Privy Sign</span>
                </div>
                <ArrowRight className="w-4 h-4 text-slate-600" />
                <div className="text-center">
                  <div className="w-16 h-16 rounded-full bg-green-500/20 flex items-center justify-center mb-1">
                    <Cpu className="w-6 h-6 text-green-400" />
                  </div>
                  <span className="text-slate-400">Gelato Bundle</span>
                </div>
                <ArrowRight className="w-4 h-4 text-slate-600" />
                <div className="text-center">
                  <div className="w-16 h-16 rounded-full bg-orange-500/20 flex items-center justify-center mb-1">
                    <Fuel className="w-6 h-6 text-orange-400" />
                  </div>
                  <span className="text-slate-400">Gas Sponsor</span>
                </div>
                <ArrowRight className="w-4 h-4 text-slate-600" />
                <div className="text-center">
                  <div className="w-16 h-16 rounded-full bg-yellow-500/20 flex items-center justify-center mb-1">
                    <span className="text-2xl">⛓️</span>
                  </div>
                  <span className="text-slate-400">On-Chain</span>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Tabs */}
        <div className="flex gap-2 border-b border-slate-700 pb-2">
          {['overview', 'wallets', 'payments', 'integration'].map((tab) => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`px-4 py-2 rounded-t-lg text-sm font-medium transition-colors ${
                activeTab === tab
                  ? 'bg-slate-800 text-white'
                  : 'text-slate-400 hover:text-white'
              }`}
            >
              {tab.charAt(0).toUpperCase() + tab.slice(1)}
            </button>
          ))}
        </div>

        {/* Tab Content */}
        {activeTab === 'overview' && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* Supported Chains */}
            <Card className="bg-slate-800 border-slate-700">
              <CardHeader>
                <CardTitle className="text-white">Supported Chains</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {status?.supported_chains?.map((chain) => (
                    <div 
                      key={chain.chain_id}
                      className={`p-3 rounded-lg border ${
                        chain.chain_id === status?.default_chain_id
                          ? 'border-blue-500 bg-blue-500/10'
                          : 'border-slate-700 bg-slate-900/50'
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <div>
                          <span className="font-medium text-white">{chain.display_name}</span>
                          {chain.chain_id === status?.default_chain_id && (
                            <span className="ml-2 text-xs bg-blue-500/20 text-blue-400 px-2 py-0.5 rounded">
                              Default
                            </span>
                          )}
                        </div>
                        <span className={`text-xs px-2 py-1 rounded ${
                          chain.is_testnet 
                            ? 'bg-yellow-500/20 text-yellow-400' 
                            : 'bg-green-500/20 text-green-400'
                        }`}>
                          {chain.is_testnet ? 'Testnet' : 'Mainnet'}
                        </span>
                      </div>
                      <div className="text-xs text-slate-500 mt-1">
                        Chain ID: {chain.chain_id}
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>

            {/* Features */}
            <Card className="bg-slate-800 border-slate-700">
              <CardHeader>
                <CardTitle className="text-white">Features</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {Object.entries(status?.features || {}).map(([key, enabled]) => (
                    <div key={key} className="flex items-center justify-between p-3 bg-slate-900/50 rounded-lg">
                      <span className="text-slate-300">
                        {key.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ')}
                      </span>
                      <StatusBadge enabled={enabled} />
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        )}

        {activeTab === 'wallets' && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Create Wallet Form */}
            <Card className="bg-slate-800 border-slate-700">
              <CardHeader>
                <CardTitle className="text-white">Create Agent Wallet</CardTitle>
                <CardDescription>
                  Create a new wallet for an AI agent
                </CardDescription>
              </CardHeader>
              <CardContent>
                <form onSubmit={handleCreateWallet} className="space-y-4">
                  <div>
                    <Label htmlFor="agent_id" className="text-slate-300">Agent ID</Label>
                    <Input
                      id="agent_id"
                      placeholder="e.g., trading_bot_001"
                      value={createWalletForm.agent_id}
                      onChange={(e) => setCreateWalletForm({
                        ...createWalletForm,
                        agent_id: e.target.value
                      })}
                      className="bg-slate-900 border-slate-700 text-white"
                      required
                    />
                  </div>
                  <div>
                    <Label htmlFor="agent_name" className="text-slate-300">Agent Name</Label>
                    <Input
                      id="agent_name"
                      placeholder="e.g., Trading Bot Alpha"
                      value={createWalletForm.agent_name}
                      onChange={(e) => setCreateWalletForm({
                        ...createWalletForm,
                        agent_name: e.target.value
                      })}
                      className="bg-slate-900 border-slate-700 text-white"
                      required
                    />
                  </div>
                  <Button 
                    type="submit" 
                    disabled={formLoading || !status?.components?.privy_wallets?.enabled}
                    className="w-full"
                  >
                    {formLoading ? (
                      <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> Creating...</>
                    ) : (
                      <><Wallet className="w-4 h-4 mr-2" /> Create Wallet</>
                    )}
                  </Button>
                </form>

                {result?.type === 'wallet' && (
                  <div className={`mt-4 p-3 rounded-lg ${
                    result.data.error ? 'bg-red-500/20 border border-red-500/50' : 'bg-green-500/20 border border-green-500/50'
                  }`}>
                    <pre className="text-xs overflow-auto text-slate-300">
                      {JSON.stringify(result.data, null, 2)}
                    </pre>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Wallet List */}
            <Card className="bg-slate-800 border-slate-700">
              <CardHeader>
                <CardTitle className="text-white">Agent Wallets</CardTitle>
                <CardDescription>
                  {wallets.length} wallet(s) created
                </CardDescription>
              </CardHeader>
              <CardContent>
                {wallets.length === 0 ? (
                  <div className="text-center py-8 text-slate-500">
                    <Wallet className="w-12 h-12 mx-auto mb-2 opacity-50" />
                    <p>No wallets created yet</p>
                  </div>
                ) : (
                  <div className="space-y-3 max-h-96 overflow-auto">
                    {wallets.map((wallet, idx) => (
                      <div key={idx} className="p-3 bg-slate-900/50 rounded-lg border border-slate-700">
                        <div className="flex items-center justify-between mb-2">
                          <span className="font-medium text-white">{wallet.agent_name}</span>
                          <span className={`text-xs px-2 py-0.5 rounded ${
                            wallet.is_active ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'
                          }`}>
                            {wallet.is_active ? 'Active' : 'Inactive'}
                          </span>
                        </div>
                        <div className="text-xs text-slate-500 space-y-1">
                          <div className="flex items-center gap-2">
                            <span>Address:</span>
                            <code className="text-slate-400">
                              {wallet.wallet_address?.slice(0, 10)}...{wallet.wallet_address?.slice(-8)}
                            </code>
                            <button 
                              onClick={() => copyToClipboard(wallet.wallet_address)}
                              className="text-slate-500 hover:text-white"
                            >
                              <Copy className="w-3 h-3" />
                            </button>
                          </div>
                          <div>Agent ID: {wallet.agent_id}</div>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          </div>
        )}

        {activeTab === 'payments' && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Execute Payment Form */}
            <Card className="bg-slate-800 border-slate-700">
              <CardHeader>
                <CardTitle className="text-white">Execute Payment</CardTitle>
                <CardDescription>
                  Gas-abstracted USDC payment
                </CardDescription>
              </CardHeader>
              <CardContent>
                <form onSubmit={handleExecutePayment} className="space-y-4">
                  <div>
                    <Label className="text-slate-300">Agent ID</Label>
                    <Input
                      placeholder="Agent making the payment"
                      value={paymentForm.agent_id}
                      onChange={(e) => setPaymentForm({
                        ...paymentForm,
                        agent_id: e.target.value
                      })}
                      className="bg-slate-900 border-slate-700 text-white"
                      required
                    />
                  </div>
                  <div>
                    <Label className="text-slate-300">Service ID</Label>
                    <Input
                      placeholder="Service being paid for"
                      value={paymentForm.service_id}
                      onChange={(e) => setPaymentForm({
                        ...paymentForm,
                        service_id: e.target.value
                      })}
                      className="bg-slate-900 border-slate-700 text-white"
                      required
                    />
                  </div>
                  <div>
                    <Label className="text-slate-300">Amount (USD)</Label>
                    <Input
                      type="number"
                      step="0.01"
                      placeholder="0.50"
                      value={paymentForm.amount_usd}
                      onChange={(e) => setPaymentForm({
                        ...paymentForm,
                        amount_usd: e.target.value
                      })}
                      className="bg-slate-900 border-slate-700 text-white"
                      required
                    />
                  </div>
                  <div>
                    <Label className="text-slate-300">Provider Address</Label>
                    <Input
                      placeholder="0x..."
                      value={paymentForm.provider_address}
                      onChange={(e) => setPaymentForm({
                        ...paymentForm,
                        provider_address: e.target.value
                      })}
                      className="bg-slate-900 border-slate-700 text-white"
                      required
                    />
                  </div>
                  <Button 
                    type="submit" 
                    disabled={formLoading || !status?.enabled}
                    className="w-full bg-gradient-to-r from-yellow-500 to-orange-500 hover:from-yellow-600 hover:to-orange-600"
                  >
                    {formLoading ? (
                      <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> Processing...</>
                    ) : (
                      <><Zap className="w-4 h-4 mr-2" /> Execute Payment</>
                    )}
                  </Button>
                </form>

                {result?.type === 'payment' && (
                  <div className={`mt-4 p-3 rounded-lg ${
                    result.data.error ? 'bg-red-500/20 border border-red-500/50' : 'bg-green-500/20 border border-green-500/50'
                  }`}>
                    <pre className="text-xs overflow-auto text-slate-300">
                      {JSON.stringify(result.data, null, 2)}
                    </pre>
                  </div>
                )}
              </CardContent>
            </Card>

            {/* Info Card */}
            <Card className="bg-slate-800 border-slate-700">
              <CardHeader>
                <CardTitle className="text-white">How It Works</CardTitle>
              </CardHeader>
              <CardContent className="space-y-4 text-sm text-slate-400">
                <div className="flex gap-3">
                  <div className="w-6 h-6 rounded-full bg-blue-500/20 flex items-center justify-center text-blue-400 flex-shrink-0">
                    1
                  </div>
                  <p>Agent submits payment request with service ID and amount</p>
                </div>
                <div className="flex gap-3">
                  <div className="w-6 h-6 rounded-full bg-blue-500/20 flex items-center justify-center text-blue-400 flex-shrink-0">
                    2
                  </div>
                  <p>Backend builds ERC-4337 UserOperation for USDC transfer</p>
                </div>
                <div className="flex gap-3">
                  <div className="w-6 h-6 rounded-full bg-blue-500/20 flex items-center justify-center text-blue-400 flex-shrink-0">
                    3
                  </div>
                  <p>Gelato Paymaster sponsors gas (agent doesn't need ETH)</p>
                </div>
                <div className="flex gap-3">
                  <div className="w-6 h-6 rounded-full bg-blue-500/20 flex items-center justify-center text-blue-400 flex-shrink-0">
                    4
                  </div>
                  <p>Privy signs the UserOperation server-side</p>
                </div>
                <div className="flex gap-3">
                  <div className="w-6 h-6 rounded-full bg-blue-500/20 flex items-center justify-center text-blue-400 flex-shrink-0">
                    5
                  </div>
                  <p>Gelato Bundler submits to blockchain</p>
                </div>

                <div className="mt-4 p-3 bg-yellow-500/10 border border-yellow-500/30 rounded-lg">
                  <p className="text-yellow-400 text-xs">
                    <strong>Note:</strong> This feature requires configuration of PRIVY_APP_ID, 
                    PRIVY_APP_SECRET, and GELATO_API_KEY environment variables.
                  </p>
                </div>
              </CardContent>
            </Card>
          </div>
        )}

        {activeTab === 'integration' && (
          <div className="grid grid-cols-1 gap-6">
            {/* SDK Examples */}
            <Card className="bg-slate-800 border-slate-700">
              <CardHeader>
                <CardTitle className="text-white flex items-center gap-2">
                  <Code className="w-5 h-5" />
                  SDK Integration
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <div>
                    <h4 className="text-sm font-medium text-slate-300 mb-2 flex items-center gap-2">
                      <span className="w-2 h-2 rounded-full bg-blue-500"></span>
                      Python SDK
                    </h4>
                    <pre className="bg-slate-900 p-4 rounded-lg text-xs text-slate-400 overflow-auto">
{`from nexus_sdk import NexusClient

# Initialize client
client = NexusClient(api_key="your_api_key")

# Create agent wallet (one-time)
wallet = client.aa.create_wallet(
    agent_id="my_agent_001",
    agent_name="Trading Bot"
)

# Execute payment (gas-free!)
payment = client.aa.execute_payment(
    agent_id="my_agent_001",
    service_id="svc_translation_api",
    amount_usd=0.50,
    provider_address="0x..."
)

# Check status
status = client.aa.get_payment_status(
    payment.user_op_hash
)`}
                    </pre>
                  </div>
                  <div>
                    <h4 className="text-sm font-medium text-slate-300 mb-2 flex items-center gap-2">
                      <span className="w-2 h-2 rounded-full bg-yellow-500"></span>
                      JavaScript SDK
                    </h4>
                    <pre className="bg-slate-900 p-4 rounded-lg text-xs text-slate-400 overflow-auto">
{`import { NexusClient } from '@nexus/aimarket-sdk';

// Initialize client
const client = new NexusClient({ 
  apiKey: 'your_api_key' 
});

// Create agent wallet (one-time)
const wallet = await client.aa.createWallet({
  agentId: 'my_agent_001',
  agentName: 'Trading Bot'
});

// Execute payment (gas-free!)
const payment = await client.aa.executePayment({
  agentId: 'my_agent_001',
  serviceId: 'svc_translation_api',
  amountUsd: 0.50,
  providerAddress: '0x...'
});

// Check status
const status = await client.aa.getPaymentStatus(
  payment.userOpHash
);`}
                    </pre>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* API Endpoints */}
            <Card className="bg-slate-800 border-slate-700">
              <CardHeader>
                <CardTitle className="text-white">API Endpoints</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="overflow-auto">
                  <table className="w-full text-sm">
                    <thead>
                      <tr className="border-b border-slate-700">
                        <th className="text-left py-2 text-slate-400">Method</th>
                        <th className="text-left py-2 text-slate-400">Endpoint</th>
                        <th className="text-left py-2 text-slate-400">Description</th>
                      </tr>
                    </thead>
                    <tbody className="text-slate-300">
                      <tr className="border-b border-slate-700/50">
                        <td className="py-2"><code className="text-green-400">GET</code></td>
                        <td className="py-2 font-mono text-xs">/api/aa/status</td>
                        <td className="py-2">Get service status</td>
                      </tr>
                      <tr className="border-b border-slate-700/50">
                        <td className="py-2"><code className="text-blue-400">POST</code></td>
                        <td className="py-2 font-mono text-xs">/api/aa/agents/wallets</td>
                        <td className="py-2">Create agent wallet</td>
                      </tr>
                      <tr className="border-b border-slate-700/50">
                        <td className="py-2"><code className="text-green-400">GET</code></td>
                        <td className="py-2 font-mono text-xs">/api/aa/agents/wallets</td>
                        <td className="py-2">List all wallets</td>
                      </tr>
                      <tr className="border-b border-slate-700/50">
                        <td className="py-2"><code className="text-blue-400">POST</code></td>
                        <td className="py-2 font-mono text-xs">/api/aa/payments/execute</td>
                        <td className="py-2">Execute gas-abstracted payment</td>
                      </tr>
                      <tr className="border-b border-slate-700/50">
                        <td className="py-2"><code className="text-green-400">GET</code></td>
                        <td className="py-2 font-mono text-xs">/api/aa/payments/{'{hash}'}</td>
                        <td className="py-2">Get payment status</td>
                      </tr>
                      <tr>
                        <td className="py-2"><code className="text-green-400">GET</code></td>
                        <td className="py-2 font-mono text-xs">/api/aa/integration-guide</td>
                        <td className="py-2">Full integration guide</td>
                      </tr>
                    </tbody>
                  </table>
                </div>
              </CardContent>
            </Card>
          </div>
        )}
      </div>
    </div>
  );
}
