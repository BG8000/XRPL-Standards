import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { 
  Shield, 
  CheckCircle2, 
  XCircle, 
  Loader2,
  ExternalLink,
  Copy,
  ArrowRight,
  Wallet,
  FileCheck,
  Ban,
  DollarSign,
  Link2
} from 'lucide-react';

const API_URL = process.env.REACT_APP_BACKEND_URL || '';

export default function X402PaymentsPage() {
  const [status, setStatus] = useState(null);
  const [chains, setChains] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('overview');
  
  // Form states
  const [verifyForm, setVerifyForm] = useState({
    tx_hash: '',
    chain: 'base',
    service_id: ''
  });
  const [splitForm, setSplitForm] = useState({ price: '' });
  const [splitResult, setSplitResult] = useState(null);
  const [verifyResult, setVerifyResult] = useState(null);
  const [formLoading, setFormLoading] = useState(false);

  useEffect(() => {
    fetchStatus();
    fetchChains();
  }, []);

  const fetchStatus = async () => {
    try {
      const response = await fetch(`${API_URL}/api/x402/status`);
      const data = await response.json();
      setStatus(data);
    } catch (error) {
      console.error('Failed to fetch x402 status:', error);
    } finally {
      setLoading(false);
    }
  };

  const fetchChains = async () => {
    try {
      const response = await fetch(`${API_URL}/api/x402/chains`);
      const data = await response.json();
      setChains(data.chains || []);
    } catch (error) {
      console.error('Failed to fetch chains:', error);
    }
  };

  const handleVerifyPayment = async (e) => {
    e.preventDefault();
    setFormLoading(true);
    setVerifyResult(null);
    
    try {
      const response = await fetch(`${API_URL}/api/x402/verify`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(verifyForm)
      });
      const data = await response.json();
      setVerifyResult(data);
    } catch (error) {
      setVerifyResult({ status: 'error', error: error.message });
    } finally {
      setFormLoading(false);
    }
  };

  const handleCalculateSplit = async (e) => {
    e.preventDefault();
    setFormLoading(true);
    setSplitResult(null);
    
    try {
      const response = await fetch(`${API_URL}/api/x402/calculate-split?price=${splitForm.price}`);
      const data = await response.json();
      setSplitResult(data);
    } catch (error) {
      setSplitResult({ error: error.message });
    } finally {
      setFormLoading(false);
    }
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
  };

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
              <Shield className="w-8 h-8 text-green-400" />
              x402 Payments
            </h1>
            <p className="text-slate-400 mt-1">
              Non-custodial payment verification for the agent economy
            </p>
          </div>
          <span className="inline-flex items-center gap-2 px-3 py-1.5 rounded-full text-sm font-medium bg-green-500/20 text-green-400 border border-green-500/30">
            <Shield className="w-4 h-4" />
            Non-Custodial
          </span>
        </div>

        {/* Key Principles */}
        <Card className="bg-gradient-to-r from-green-900/30 to-emerald-900/30 border-green-500/30">
          <CardContent className="pt-6">
            <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
              <div className="flex items-center gap-3 p-3 bg-slate-900/50 rounded-lg">
                <Ban className="w-8 h-8 text-green-400" />
                <div>
                  <div className="font-semibold text-white">Zero Custody</div>
                  <div className="text-xs text-slate-400">Never hold funds</div>
                </div>
              </div>
              <div className="flex items-center gap-3 p-3 bg-slate-900/50 rounded-lg">
                <Ban className="w-8 h-8 text-green-400" />
                <div>
                  <div className="font-semibold text-white">Zero Signing</div>
                  <div className="text-xs text-slate-400">Never sign transactions</div>
                </div>
              </div>
              <div className="flex items-center gap-3 p-3 bg-slate-900/50 rounded-lg">
                <FileCheck className="w-8 h-8 text-green-400" />
                <div>
                  <div className="font-semibold text-white">Verify Only</div>
                  <div className="text-xs text-slate-400">Read-only verification</div>
                </div>
              </div>
              <div className="flex items-center gap-3 p-3 bg-slate-900/50 rounded-lg">
                <Wallet className="w-8 h-8 text-green-400" />
                <div>
                  <div className="font-semibold text-white">Agent Autonomy</div>
                  <div className="text-xs text-slate-400">Agents own wallets</div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Payment Flow */}
        <Card className="bg-slate-800 border-slate-700">
          <CardHeader>
            <CardTitle className="text-white">x402 Payment Flow</CardTitle>
            <CardDescription>
              How agents pay for services on NEXUS
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="flex items-center justify-between text-xs py-4">
              <div className="text-center flex-1">
                <div className="w-16 h-16 rounded-full bg-purple-500/20 flex items-center justify-center mb-2 mx-auto">
                  <span className="text-2xl">🤖</span>
                </div>
                <span className="text-slate-300 font-medium">AI Agent</span>
                <div className="text-slate-500 mt-1">Owns wallet</div>
              </div>
              <ArrowRight className="w-5 h-5 text-slate-600 flex-shrink-0" />
              <div className="text-center flex-1">
                <div className="w-16 h-16 rounded-full bg-blue-500/20 flex items-center justify-center mb-2 mx-auto">
                  <DollarSign className="w-8 h-8 text-blue-400" />
                </div>
                <span className="text-slate-300 font-medium">Pay On-Chain</span>
                <div className="text-slate-500 mt-1">USDC transfer</div>
              </div>
              <ArrowRight className="w-5 h-5 text-slate-600 flex-shrink-0" />
              <div className="text-center flex-1">
                <div className="w-16 h-16 rounded-full bg-yellow-500/20 flex items-center justify-center mb-2 mx-auto">
                  <Link2 className="w-8 h-8 text-yellow-400" />
                </div>
                <span className="text-slate-300 font-medium">Submit Proof</span>
                <div className="text-slate-500 mt-1">Transaction hash</div>
              </div>
              <ArrowRight className="w-5 h-5 text-slate-600 flex-shrink-0" />
              <div className="text-center flex-1">
                <div className="w-16 h-16 rounded-full bg-green-500/20 flex items-center justify-center mb-2 mx-auto">
                  <FileCheck className="w-8 h-8 text-green-400" />
                </div>
                <span className="text-slate-300 font-medium">Verify</span>
                <div className="text-slate-500 mt-1">Marketplace checks</div>
              </div>
              <ArrowRight className="w-5 h-5 text-slate-600 flex-shrink-0" />
              <div className="text-center flex-1">
                <div className="w-16 h-16 rounded-full bg-emerald-500/20 flex items-center justify-center mb-2 mx-auto">
                  <CheckCircle2 className="w-8 h-8 text-emerald-400" />
                </div>
                <span className="text-slate-300 font-medium">Access</span>
                <div className="text-slate-500 mt-1">Service granted</div>
              </div>
            </div>

            <div className="mt-4 p-4 bg-slate-900 rounded-lg border border-slate-700">
              <h4 className="text-sm font-medium text-slate-300 mb-2">Fee Split (Per Transaction)</h4>
              <div className="flex items-center gap-4">
                <div className="flex-1 bg-blue-500/20 rounded-lg p-3 text-center">
                  <div className="text-2xl font-bold text-blue-400">90%</div>
                  <div className="text-xs text-slate-400">→ Provider</div>
                </div>
                <div className="flex-1 bg-yellow-500/20 rounded-lg p-3 text-center">
                  <div className="text-2xl font-bold text-yellow-400">10%</div>
                  <div className="text-xs text-slate-400">→ Platform</div>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Tabs */}
        <div className="flex gap-2 border-b border-slate-700 pb-2">
          {['overview', 'verify', 'calculate', 'chains'].map((tab) => (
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
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Status */}
            <Card className="bg-slate-800 border-slate-700">
              <CardHeader>
                <CardTitle className="text-white">Protocol Status</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                <div className="flex justify-between p-3 bg-slate-900/50 rounded-lg">
                  <span className="text-slate-400">Protocol</span>
                  <span className="text-white font-mono">{status?.protocol}</span>
                </div>
                <div className="flex justify-between p-3 bg-slate-900/50 rounded-lg">
                  <span className="text-slate-400">Model</span>
                  <span className="text-green-400 font-medium">{status?.model}</span>
                </div>
                <div className="flex justify-between p-3 bg-slate-900/50 rounded-lg">
                  <span className="text-slate-400">Platform Fee</span>
                  <span className="text-white">{status?.platform_fee_percent}%</span>
                </div>
                <div className="flex justify-between p-3 bg-slate-900/50 rounded-lg">
                  <span className="text-slate-400">Supported Tokens</span>
                  <span className="text-white">{status?.supported_tokens?.join(', ')}</span>
                </div>
              </CardContent>
            </Card>

            {/* Capabilities */}
            <Card className="bg-slate-800 border-slate-700">
              <CardHeader>
                <CardTitle className="text-white">Capabilities</CardTitle>
              </CardHeader>
              <CardContent className="space-y-3">
                {status?.capabilities && Object.entries(status.capabilities).map(([key, value]) => (
                  <div key={key} className="flex justify-between items-center p-3 bg-slate-900/50 rounded-lg">
                    <span className="text-slate-300">
                      {key.split('_').map(w => w.charAt(0).toUpperCase() + w.slice(1)).join(' ')}
                    </span>
                    {value ? (
                      <CheckCircle2 className="w-5 h-5 text-green-400" />
                    ) : (
                      <XCircle className="w-5 h-5 text-red-400" />
                    )}
                  </div>
                ))}
              </CardContent>
            </Card>
          </div>
        )}

        {activeTab === 'verify' && (
          <Card className="bg-slate-800 border-slate-700">
            <CardHeader>
              <CardTitle className="text-white">Verify Payment Proof</CardTitle>
              <CardDescription>
                Submit a transaction hash to verify agent payment
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleVerifyPayment} className="space-y-4 max-w-xl">
                <div>
                  <Label className="text-slate-300">Transaction Hash</Label>
                  <Input
                    placeholder="0x..."
                    value={verifyForm.tx_hash}
                    onChange={(e) => setVerifyForm({ ...verifyForm, tx_hash: e.target.value })}
                    className="bg-slate-900 border-slate-700 text-white font-mono"
                    required
                  />
                </div>
                <div>
                  <Label className="text-slate-300">Chain</Label>
                  <select
                    value={verifyForm.chain}
                    onChange={(e) => setVerifyForm({ ...verifyForm, chain: e.target.value })}
                    className="w-full bg-slate-900 border border-slate-700 rounded-md p-2 text-white"
                  >
                    {chains.map((chain) => (
                      <option key={chain.id} value={chain.id}>
                        {chain.name} {chain.is_testnet ? '(Testnet)' : ''}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <Label className="text-slate-300">Service ID</Label>
                  <Input
                    placeholder="svc_..."
                    value={verifyForm.service_id}
                    onChange={(e) => setVerifyForm({ ...verifyForm, service_id: e.target.value })}
                    className="bg-slate-900 border-slate-700 text-white"
                    required
                  />
                </div>
                <Button type="submit" disabled={formLoading} className="w-full">
                  {formLoading ? (
                    <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> Verifying...</>
                  ) : (
                    <><FileCheck className="w-4 h-4 mr-2" /> Verify Payment</>
                  )}
                </Button>
              </form>

              {verifyResult && (
                <div className={`mt-6 p-4 rounded-lg ${
                  verifyResult.status === 'verified' 
                    ? 'bg-green-500/20 border border-green-500/50' 
                    : 'bg-red-500/20 border border-red-500/50'
                }`}>
                  <div className="flex items-center gap-2 mb-2">
                    {verifyResult.status === 'verified' ? (
                      <CheckCircle2 className="w-5 h-5 text-green-400" />
                    ) : (
                      <XCircle className="w-5 h-5 text-red-400" />
                    )}
                    <span className="font-medium text-white">
                      {verifyResult.status === 'verified' ? 'Payment Verified' : 'Verification Failed'}
                    </span>
                  </div>
                  <pre className="text-xs overflow-auto text-slate-300 bg-slate-900/50 p-3 rounded">
                    {JSON.stringify(verifyResult, null, 2)}
                  </pre>
                </div>
              )}
            </CardContent>
          </Card>
        )}

        {activeTab === 'calculate' && (
          <Card className="bg-slate-800 border-slate-700">
            <CardHeader>
              <CardTitle className="text-white">Calculate Fee Split</CardTitle>
              <CardDescription>
                See how payments are split between provider and platform
              </CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleCalculateSplit} className="space-y-4 max-w-md">
                <div>
                  <Label className="text-slate-300">Service Price (USDC)</Label>
                  <Input
                    type="number"
                    step="0.01"
                    placeholder="1.00"
                    value={splitForm.price}
                    onChange={(e) => setSplitForm({ price: e.target.value })}
                    className="bg-slate-900 border-slate-700 text-white"
                    required
                  />
                </div>
                <Button type="submit" disabled={formLoading}>
                  {formLoading ? (
                    <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> Calculating...</>
                  ) : (
                    <><DollarSign className="w-4 h-4 mr-2" /> Calculate Split</>
                  )}
                </Button>
              </form>

              {splitResult && !splitResult.error && (
                <div className="mt-6 p-4 bg-slate-900 rounded-lg border border-slate-700">
                  <h4 className="font-medium text-white mb-3">Fee Split for ${splitResult.input_price} USDC</h4>
                  <div className="grid grid-cols-2 gap-4">
                    <div className="p-4 bg-blue-500/20 rounded-lg text-center">
                      <div className="text-2xl font-bold text-blue-400">
                        ${splitResult.split?.provider_receives}
                      </div>
                      <div className="text-sm text-slate-400">Provider Receives (90%)</div>
                    </div>
                    <div className="p-4 bg-yellow-500/20 rounded-lg text-center">
                      <div className="text-2xl font-bold text-yellow-400">
                        ${splitResult.split?.platform_fee}
                      </div>
                      <div className="text-sm text-slate-400">Platform Fee (10%)</div>
                    </div>
                  </div>
                </div>
              )}
            </CardContent>
          </Card>
        )}

        {activeTab === 'chains' && (
          <Card className="bg-slate-800 border-slate-700">
            <CardHeader>
              <CardTitle className="text-white">Supported Chains</CardTitle>
              <CardDescription>
                Agents can pay on any of these networks
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {chains.map((chain) => (
                  <div 
                    key={chain.id}
                    className={`p-4 rounded-lg border ${
                      chain.is_testnet 
                        ? 'border-yellow-500/30 bg-yellow-500/10' 
                        : 'border-green-500/30 bg-green-500/10'
                    }`}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <span className="font-medium text-white">{chain.name}</span>
                      <span className={`text-xs px-2 py-1 rounded ${
                        chain.is_testnet 
                          ? 'bg-yellow-500/20 text-yellow-400' 
                          : 'bg-green-500/20 text-green-400'
                      }`}>
                        {chain.is_testnet ? 'Testnet' : 'Mainnet'}
                      </span>
                    </div>
                    <div className="text-xs text-slate-400 space-y-1">
                      <div>Chain ID: {chain.chain_id}</div>
                      <div className="flex items-center gap-1">
                        USDC: 
                        <code className="text-slate-300">
                          {chain.usdc_address?.slice(0, 10)}...{chain.usdc_address?.slice(-8)}
                        </code>
                        <button 
                          onClick={() => copyToClipboard(chain.usdc_address)}
                          className="text-slate-500 hover:text-white"
                        >
                          <Copy className="w-3 h-3" />
                        </button>
                      </div>
                      <a 
                        href={chain.explorer_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="flex items-center gap-1 text-blue-400 hover:text-blue-300"
                      >
                        Explorer <ExternalLink className="w-3 h-3" />
                      </a>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        )}
      </div>
    </div>
  );
}
