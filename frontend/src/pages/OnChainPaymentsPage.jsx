import { useState, useEffect, useCallback } from "react";
import { useNavigate } from "react-router-dom";
import { Button } from "../components/ui/button";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Label } from "../components/ui/label";
import { Badge } from "../components/ui/badge";
import { Tabs, TabsList, TabsTrigger, TabsContent } from "../components/ui/tabs";
import {
  Layers,
  ArrowLeft,
  Wallet,
  Link2,
  Link2Off,
  Send,
  RefreshCw,
  ExternalLink,
  CheckCircle2,
  AlertCircle,
  Clock,
  Coins,
  Building2,
  Percent,
  Copy,
  Check
} from "lucide-react";
import { toast } from "sonner";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
const API = `${BACKEND_URL}/api`;

export default function OnChainPaymentsPage() {
  const navigate = useNavigate();
  const [chainConfig, setChainConfig] = useState(null);
  const [connectionStatus, setConnectionStatus] = useState(null);
  const [walletConnected, setWalletConnected] = useState(false);
  const [walletAddress, setWalletAddress] = useState("");
  const [chainId, setChainId] = useState(null);
  const [balance, setBalance] = useState(null);
  const [loading, setLoading] = useState(false);
  const [paymentStats, setPaymentStats] = useState(null);
  const [copiedText, setCopiedText] = useState(null);
  
  // Payment form state
  const [providerAddress, setProviderAddress] = useState("");
  const [serviceId, setServiceId] = useState("");
  const [amount, setAmount] = useState("");
  const [pendingPayment, setPendingPayment] = useState(null);

  // Fetch chain config on load
  useEffect(() => {
    fetchChainConfig();
    fetchConnectionStatus();
    fetchPaymentStats();
  }, []);

  const fetchChainConfig = async () => {
    try {
      const res = await fetch(`${API}/payments/onchain/config`);
      const data = await res.json();
      setChainConfig(data);
    } catch (error) {
      console.error("Failed to fetch chain config:", error);
    }
  };

  const fetchConnectionStatus = async () => {
    try {
      const res = await fetch(`${API}/payments/onchain/status`);
      const data = await res.json();
      setConnectionStatus(data);
    } catch (error) {
      console.error("Failed to fetch connection status:", error);
    }
  };

  const fetchPaymentStats = async () => {
    try {
      const res = await fetch(`${API}/payments/onchain/stats`);
      const data = await res.json();
      setPaymentStats(data);
    } catch (error) {
      console.error("Failed to fetch payment stats:", error);
    }
  };

  const fetchBalance = useCallback(async (address) => {
    try {
      const res = await fetch(`${API}/payments/onchain/balance/${address}`);
      const data = await res.json();
      setBalance(data);
    } catch (error) {
      console.error("Failed to fetch balance:", error);
    }
  }, []);

  // Wallet connection
  const connectWallet = async () => {
    if (!window.ethereum) {
      toast.error("Please install MetaMask to use on-chain payments");
      return;
    }

    try {
      setLoading(true);
      
      // Request accounts
      const accounts = await window.ethereum.request({
        method: "eth_requestAccounts"
      });
      
      if (accounts.length > 0) {
        setWalletAddress(accounts[0]);
        setWalletConnected(true);
        
        // Get chain ID
        const chainIdHex = await window.ethereum.request({
          method: "eth_chainId"
        });
        setChainId(parseInt(chainIdHex, 16));
        
        // Fetch balance
        await fetchBalance(accounts[0]);
        
        toast.success("Wallet connected!");
        
        // Set up listeners
        window.ethereum.on("accountsChanged", handleAccountsChanged);
        window.ethereum.on("chainChanged", handleChainChanged);
      }
    } catch (error) {
      console.error("Failed to connect wallet:", error);
      toast.error("Failed to connect wallet");
    } finally {
      setLoading(false);
    }
  };

  const handleAccountsChanged = (accounts) => {
    if (accounts.length === 0) {
      disconnectWallet();
    } else {
      setWalletAddress(accounts[0]);
      fetchBalance(accounts[0]);
    }
  };

  const handleChainChanged = (chainIdHex) => {
    setChainId(parseInt(chainIdHex, 16));
  };

  const disconnectWallet = () => {
    setWalletConnected(false);
    setWalletAddress("");
    setChainId(null);
    setBalance(null);
    toast.info("Wallet disconnected");
  };

  const switchToBaseSepolia = async () => {
    if (!chainConfig) return;

    try {
      await window.ethereum.request({
        method: "wallet_switchEthereumChain",
        params: [{ chainId: chainConfig.chain_id_hex }]
      });
    } catch (error) {
      // Chain doesn't exist, add it
      if (error.code === 4902) {
        try {
          await window.ethereum.request({
            method: "wallet_addEthereumChain",
            params: [{
              chainId: chainConfig.chain_id_hex,
              chainName: chainConfig.chain_name,
              rpcUrls: [chainConfig.rpc_url],
              blockExplorerUrls: [chainConfig.explorer_url],
              nativeCurrency: chainConfig.native_currency
            }]
          });
        } catch (addError) {
          toast.error("Failed to add Base Sepolia network");
        }
      }
    }
  };

  const isCorrectChain = chainConfig && chainId === chainConfig.chain_id;

  // Build payment
  const buildPayment = async () => {
    if (!providerAddress || !serviceId || !amount) {
      toast.error("Please fill all fields");
      return;
    }

    try {
      setLoading(true);
      
      const res = await fetch(`${API}/payments/onchain/build`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          agent_address: walletAddress,
          provider_address: providerAddress,
          service_id: serviceId,
          amount_usdc: parseFloat(amount)
        })
      });

      if (!res.ok) {
        const error = await res.json();
        throw new Error(error.detail || "Failed to build payment");
      }

      const data = await res.json();
      setPendingPayment(data);
      toast.success("Payment prepared! Ready to sign transactions.");
      
    } catch (error) {
      toast.error(error.message);
    } finally {
      setLoading(false);
    }
  };

  // Sign and send transactions
  const signAndSendPayment = async () => {
    if (!pendingPayment) return;

    try {
      setLoading(true);

      // Sign provider transaction
      const providerTxHash = await window.ethereum.request({
        method: "eth_sendTransaction",
        params: [{
          from: pendingPayment.transactions.provider.from,
          to: pendingPayment.transactions.provider.to,
          data: pendingPayment.transactions.provider.data,
          gas: pendingPayment.transactions.provider.gas,
          gasPrice: pendingPayment.transactions.provider.gasPrice
        }]
      });

      toast.success("Provider payment sent! Signing platform fee...");

      // Sign platform transaction
      const platformTxHash = await window.ethereum.request({
        method: "eth_sendTransaction",
        params: [{
          from: pendingPayment.transactions.platform.from,
          to: pendingPayment.transactions.platform.to,
          data: pendingPayment.transactions.platform.data,
          gas: pendingPayment.transactions.platform.gas,
          gasPrice: pendingPayment.transactions.platform.gasPrice
        }]
      });

      // Submit to backend
      const res = await fetch(`${API}/payments/onchain/submit`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          payment_id: pendingPayment.payment_id,
          provider_tx_hash: providerTxHash,
          platform_tx_hash: platformTxHash
        })
      });

      if (!res.ok) throw new Error("Failed to record payment");

      const result = await res.json();
      
      toast.success("Payment submitted successfully!");
      setPendingPayment(null);
      setAmount("");
      fetchBalance(walletAddress);
      fetchPaymentStats();

      // Open explorer
      if (result.explorer_url) {
        window.open(result.explorer_url, "_blank");
      }

    } catch (error) {
      console.error("Payment failed:", error);
      toast.error(error.message || "Payment failed");
    } finally {
      setLoading(false);
    }
  };

  const copyToClipboard = async (text, id) => {
    await navigator.clipboard.writeText(text);
    setCopiedText(id);
    toast.success("Copied!");
    setTimeout(() => setCopiedText(null), 2000);
  };

  return (
    <div className="min-h-screen bg-void grid-bg">
      {/* Header */}
      <header className="fixed top-0 left-0 right-0 z-50 glass">
        <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Button
              variant="ghost"
              size="icon"
              onClick={() => navigate("/registry")}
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
          <div className="flex items-center gap-3">
            {walletConnected ? (
              <>
                <Badge className={isCorrectChain ? "bg-green-500/20 text-green-400" : "bg-yellow-500/20 text-yellow-400"}>
                  {isCorrectChain ? chainConfig?.chain_name : "Wrong Network"}
                </Badge>
                <Badge variant="outline" className="font-mono">
                  {walletAddress.slice(0, 6)}...{walletAddress.slice(-4)}
                </Badge>
                <Button variant="outline" size="sm" onClick={disconnectWallet} className="border-white/10">
                  <Link2Off className="w-4 h-4 mr-1" />
                  Disconnect
                </Button>
              </>
            ) : (
              <Button onClick={connectWallet} disabled={loading}>
                <Wallet className="w-4 h-4 mr-2" />
                Connect Wallet
              </Button>
            )}
          </div>
        </div>
      </header>

      {/* Main Content */}
      <main className="pt-24 pb-12 px-6">
        <div className="max-w-6xl mx-auto">
          {/* Title */}
          <div className="mb-8">
            <h1 className="font-chivo text-3xl font-bold tracking-tight uppercase mb-2">
              On-Chain <span className="text-primary">Payments</span>
            </h1>
            <p className="text-muted-foreground">
              Pay for services with USDC on Base Sepolia. Non-custodial, instant settlements.
            </p>
          </div>

          {/* Stats Cards */}
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
            <Card className="glass border-white/5">
              <CardContent className="p-4 text-center">
                <div className="text-2xl font-bold text-primary">
                  {connectionStatus?.status === "connected" ? (
                    <CheckCircle2 className="w-8 h-8 mx-auto text-green-400" />
                  ) : (
                    <AlertCircle className="w-8 h-8 mx-auto text-yellow-400" />
                  )}
                </div>
                <div className="text-xs text-muted-foreground mt-1">
                  {connectionStatus?.status || "Unknown"}
                </div>
              </CardContent>
            </Card>
            <Card className="glass border-white/5">
              <CardContent className="p-4 text-center">
                <div className="text-2xl font-bold text-white">
                  {paymentStats?.payments?.confirmed || 0}
                </div>
                <div className="text-xs text-muted-foreground">Confirmed Payments</div>
              </CardContent>
            </Card>
            <Card className="glass border-white/5">
              <CardContent className="p-4 text-center">
                <div className="text-2xl font-bold text-green-400">
                  ${paymentStats?.volume?.total_usdc?.toFixed(2) || "0.00"}
                </div>
                <div className="text-xs text-muted-foreground">Total Volume</div>
              </CardContent>
            </Card>
            <Card className="glass border-white/5">
              <CardContent className="p-4 text-center">
                <div className="text-2xl font-bold text-yellow-400">
                  ${paymentStats?.volume?.platform_fees_usdc?.toFixed(2) || "0.00"}
                </div>
                <div className="text-xs text-muted-foreground">Platform Fees</div>
              </CardContent>
            </Card>
          </div>

          <div className="grid lg:grid-cols-2 gap-6">
            {/* Wallet & Balance */}
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Wallet className="w-5 h-5 text-primary" />
                  Wallet
                </CardTitle>
              </CardHeader>
              <CardContent className="space-y-4">
                {!walletConnected ? (
                  <div className="text-center py-8">
                    <Wallet className="w-16 h-16 text-muted-foreground/30 mx-auto mb-4" />
                    <h3 className="font-bold mb-2">Connect Your Wallet</h3>
                    <p className="text-sm text-muted-foreground mb-4">
                      Connect MetaMask to make on-chain payments
                    </p>
                    <Button onClick={connectWallet} disabled={loading}>
                      {loading ? <RefreshCw className="w-4 h-4 mr-2 animate-spin" /> : <Link2 className="w-4 h-4 mr-2" />}
                      Connect MetaMask
                    </Button>
                  </div>
                ) : (
                  <>
                    {!isCorrectChain && (
                      <div className="p-3 bg-yellow-500/10 border border-yellow-500/30 rounded-lg flex items-center justify-between">
                        <span className="text-sm text-yellow-400">
                          Please switch to {chainConfig?.chain_name}
                        </span>
                        <Button size="sm" onClick={switchToBaseSepolia}>
                          Switch Network
                        </Button>
                      </div>
                    )}

                    <div className="p-4 bg-black/30 rounded-lg">
                      <div className="text-xs text-muted-foreground mb-1">Address</div>
                      <div className="font-mono text-sm flex items-center gap-2">
                        {walletAddress}
                        <Button
                          variant="ghost"
                          size="icon"
                          className="h-6 w-6"
                          onClick={() => copyToClipboard(walletAddress, "address")}
                        >
                          {copiedText === "address" ? <Check className="w-3 h-3" /> : <Copy className="w-3 h-3" />}
                        </Button>
                      </div>
                    </div>

                    {balance && (
                      <div className="grid grid-cols-2 gap-4">
                        <div className="p-4 bg-black/30 rounded-lg">
                          <div className="text-xs text-muted-foreground mb-1">USDC Balance</div>
                          <div className="text-2xl font-bold text-green-400">
                            ${balance.usdc?.balance?.toFixed(2) || "0.00"}
                          </div>
                        </div>
                        <div className="p-4 bg-black/30 rounded-lg">
                          <div className="text-xs text-muted-foreground mb-1">ETH (Gas)</div>
                          <div className="text-2xl font-bold text-blue-400">
                            {balance.eth?.balance?.toFixed(4) || "0.0000"}
                          </div>
                        </div>
                      </div>
                    )}

                    <div className="flex gap-2">
                      <Button
                        variant="outline"
                        size="sm"
                        className="flex-1 border-white/10"
                        onClick={() => fetchBalance(walletAddress)}
                      >
                        <RefreshCw className="w-4 h-4 mr-1" />
                        Refresh
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        className="flex-1 border-white/10"
                        onClick={() => window.open(chainConfig?.faucet_url, "_blank")}
                      >
                        <Coins className="w-4 h-4 mr-1" />
                        Get Test ETH
                      </Button>
                    </div>
                  </>
                )}
              </CardContent>
            </Card>

            {/* Payment Form */}
            <Card className="glass border-white/5">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Send className="w-5 h-5 text-primary" />
                  Send Payment
                </CardTitle>
                <CardDescription>
                  Pay for marketplace services with USDC
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                {!pendingPayment ? (
                  <>
                    <div>
                      <Label className="text-xs text-muted-foreground">Provider Address</Label>
                      <Input
                        placeholder="0x..."
                        value={providerAddress}
                        onChange={(e) => setProviderAddress(e.target.value)}
                        disabled={!walletConnected || !isCorrectChain}
                        className="mt-1 bg-black/30 border-white/10 font-mono"
                      />
                    </div>
                    <div>
                      <Label className="text-xs text-muted-foreground">Service ID</Label>
                      <Input
                        placeholder="svc_..."
                        value={serviceId}
                        onChange={(e) => setServiceId(e.target.value)}
                        disabled={!walletConnected || !isCorrectChain}
                        className="mt-1 bg-black/30 border-white/10"
                      />
                    </div>
                    <div>
                      <Label className="text-xs text-muted-foreground">Amount (USDC)</Label>
                      <Input
                        type="number"
                        step="0.01"
                        min="0"
                        placeholder="10.00"
                        value={amount}
                        onChange={(e) => setAmount(e.target.value)}
                        disabled={!walletConnected || !isCorrectChain}
                        className="mt-1 bg-black/30 border-white/10"
                      />
                    </div>

                    {amount && parseFloat(amount) > 0 && (
                      <div className="p-4 bg-black/30 rounded-lg space-y-2">
                        <div className="flex justify-between text-sm">
                          <span className="flex items-center gap-1">
                            <Building2 className="w-4 h-4 text-green-400" />
                            Provider (90%)
                          </span>
                          <span className="font-mono text-green-400">
                            ${(parseFloat(amount) * 0.9).toFixed(2)} USDC
                          </span>
                        </div>
                        <div className="flex justify-between text-sm">
                          <span className="flex items-center gap-1">
                            <Percent className="w-4 h-4 text-yellow-400" />
                            Platform (10%)
                          </span>
                          <span className="font-mono text-yellow-400">
                            ${(parseFloat(amount) * 0.1).toFixed(2)} USDC
                          </span>
                        </div>
                      </div>
                    )}

                    <Button
                      className="w-full"
                      onClick={buildPayment}
                      disabled={!walletConnected || !isCorrectChain || !amount || loading}
                    >
                      {loading ? <RefreshCw className="w-4 h-4 mr-2 animate-spin" /> : <Send className="w-4 h-4 mr-2" />}
                      Prepare Payment
                    </Button>
                  </>
                ) : (
                  <div className="space-y-4">
                    <div className="p-4 bg-green-500/10 border border-green-500/30 rounded-lg">
                      <div className="flex items-center gap-2 mb-2">
                        <CheckCircle2 className="w-5 h-5 text-green-400" />
                        <span className="font-bold text-green-400">Payment Ready</span>
                      </div>
                      <div className="text-sm text-muted-foreground">
                        Payment ID: <span className="font-mono">{pendingPayment.payment_id}</span>
                      </div>
                    </div>

                    <div className="p-4 bg-black/30 rounded-lg space-y-2">
                      <div className="flex justify-between">
                        <span>Total</span>
                        <span className="font-mono">${pendingPayment.total_amount_usdc} USDC</span>
                      </div>
                      <div className="flex justify-between text-green-400">
                        <span>To Provider</span>
                        <span className="font-mono">${pendingPayment.provider_amount_usdc} USDC</span>
                      </div>
                      <div className="flex justify-between text-yellow-400">
                        <span>Platform Fee</span>
                        <span className="font-mono">${pendingPayment.platform_amount_usdc} USDC</span>
                      </div>
                      <div className="text-xs text-muted-foreground mt-2">
                        Est. Gas: ~{pendingPayment.gas_estimate_eth?.toFixed(6)} ETH
                      </div>
                    </div>

                    <div className="flex gap-2">
                      <Button
                        variant="outline"
                        className="flex-1 border-white/10"
                        onClick={() => setPendingPayment(null)}
                      >
                        Cancel
                      </Button>
                      <Button
                        className="flex-1"
                        onClick={signAndSendPayment}
                        disabled={loading}
                      >
                        {loading ? <RefreshCw className="w-4 h-4 mr-2 animate-spin" /> : <Send className="w-4 h-4 mr-2" />}
                        Sign & Send
                      </Button>
                    </div>
                  </div>
                )}
              </CardContent>
            </Card>
          </div>

          {/* Chain Info */}
          {chainConfig && (
            <Card className="glass border-white/5 mt-6">
              <CardHeader>
                <CardTitle className="text-lg">Network Configuration</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid md:grid-cols-3 gap-4">
                  <div className="p-4 bg-black/30 rounded-lg">
                    <div className="text-xs text-muted-foreground mb-1">Network</div>
                    <div className="font-bold">{chainConfig.chain_name}</div>
                    <div className="text-xs text-muted-foreground mt-1">
                      Chain ID: {chainConfig.chain_id}
                    </div>
                  </div>
                  <div className="p-4 bg-black/30 rounded-lg">
                    <div className="text-xs text-muted-foreground mb-1">USDC Contract</div>
                    <div className="font-mono text-xs break-all">{chainConfig.usdc_contract}</div>
                    <Button
                      variant="link"
                      size="sm"
                      className="p-0 h-auto text-xs"
                      onClick={() => window.open(`${chainConfig.explorer_url}/token/${chainConfig.usdc_contract}`, "_blank")}
                    >
                      View on Explorer <ExternalLink className="w-3 h-3 ml-1" />
                    </Button>
                  </div>
                  <div className="p-4 bg-black/30 rounded-lg">
                    <div className="text-xs text-muted-foreground mb-1">Fee Split</div>
                    <div className="text-sm">
                      <span className="text-green-400">{chainConfig.fee_split.provider_percent}%</span> Provider / 
                      <span className="text-yellow-400 ml-1">{chainConfig.fee_split.platform_percent}%</span> Platform
                    </div>
                    <Badge className="mt-2 bg-blue-500/20 text-blue-400">
                      {chainConfig.is_testnet ? "Testnet" : "Mainnet"}
                    </Badge>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      </main>
    </div>
  );
}
