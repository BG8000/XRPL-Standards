import React, { useState } from 'react';
import { useWallet } from '../context/WalletContext';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from './ui/dialog';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Wallet, Loader2, Sparkles, ExternalLink, CheckCircle, Copy } from 'lucide-react';
import { toast } from 'sonner';
import { api } from '../lib/api';

const WalletModal = ({ isOpen, onClose }) => {
  const { connectWallet, isConnecting } = useWallet();
  const [mode, setMode] = useState('select');
  const [manualAddress, setManualAddress] = useState('');
  const [username, setUsername] = useState('');
  const [generatedWallet, setGeneratedWallet] = useState(null);
  const [isGenerating, setIsGenerating] = useState(false);

  const handleGenerateWallet = async () => {
    setIsGenerating(true);
    try {
      // Generate real XRPL testnet wallet via backend
      const result = await api.generateXRPLWallet();
      
      if (result.success) {
        setGeneratedWallet({
          address: result.address,
          seed: result.seed,
          balance: result.balance_xrp,
          network: result.network
        });
        setMode('generate');
        toast.success('Wallet funded from XRPL Testnet faucet!');
      } else {
        throw new Error(result.error || 'Failed to generate wallet');
      }
    } catch (err) {
      console.error('Wallet generation error:', err);
      toast.error(err.message || 'Failed to generate wallet. Try again.');
    } finally {
      setIsGenerating(false);
    }
  };

  const handleConnectGenerated = async () => {
    if (!generatedWallet) return;
    
    try {
      // Store seed in localStorage for transaction signing
      localStorage.setItem('xrpl_seed', generatedWallet.seed);
      
      await connectWallet(generatedWallet.address, username || undefined);
      toast.success('Connected to XRPL Testnet!');
      onClose();
      resetState();
    } catch (err) {
      toast.error('Failed to connect wallet');
    }
  };

  const handleManualConnect = async () => {
    if (!manualAddress || !manualAddress.startsWith('r')) {
      toast.error('Please enter a valid XRPL address starting with "r"');
      return;
    }

    try {
      await connectWallet(manualAddress, username || undefined);
      toast.success('Wallet connected!');
      onClose();
      resetState();
    } catch (err) {
      toast.error('Failed to connect wallet');
    }
  };

  const copyToClipboard = (text, label) => {
    navigator.clipboard.writeText(text);
    toast.success(`${label} copied!`);
  };

  const resetState = () => {
    setMode('select');
    setManualAddress('');
    setUsername('');
    setGeneratedWallet(null);
  };

  const handleClose = () => {
    resetState();
    onClose();
  };

  return (
    <Dialog open={isOpen} onOpenChange={handleClose}>
      <DialogContent className="sm:max-w-md bg-card border-border glass">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Wallet className="w-5 h-5 text-primary" />
            Connect Wallet
          </DialogTitle>
          <DialogDescription>
            Connect to XRP Ledger Testnet to start trading
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 pt-4">
          {mode === 'select' && (
            <>
              {/* Generate Real XRPL Wallet */}
              <Button
                onClick={handleGenerateWallet}
                disabled={isGenerating}
                className="w-full h-auto py-4 flex flex-col items-start gap-1 bg-primary/10 hover:bg-primary/20 border border-primary/20"
                variant="ghost"
                data-testid="generate-wallet-btn"
              >
                <div className="flex items-center gap-2">
                  {isGenerating ? (
                    <Loader2 className="w-5 h-5 text-primary animate-spin" />
                  ) : (
                    <Sparkles className="w-5 h-5 text-primary" />
                  )}
                  <span className="font-medium">
                    {isGenerating ? 'Generating & Funding...' : 'Generate Testnet Wallet'}
                  </span>
                </div>
                <span className="text-xs text-muted-foreground">
                  Creates a real XRPL wallet funded via testnet faucet
                </span>
              </Button>

              {/* Manual Entry */}
              <Button
                onClick={() => setMode('manual')}
                className="w-full h-auto py-4 flex flex-col items-start gap-1 bg-white/5 hover:bg-white/10 border border-white/10"
                variant="ghost"
                data-testid="manual-wallet-btn"
              >
                <div className="flex items-center gap-2">
                  <Wallet className="w-5 h-5" />
                  <span className="font-medium">Enter Wallet Address</span>
                </div>
                <span className="text-xs text-muted-foreground">
                  Connect with your existing XRPL address
                </span>
              </Button>

              {/* XUMM Placeholder */}
              <Button
                disabled
                className="w-full h-auto py-4 flex flex-col items-start gap-1 bg-white/5 border border-white/10 opacity-50 cursor-not-allowed"
                variant="ghost"
              >
                <div className="flex items-center gap-2">
                  <ExternalLink className="w-5 h-5" />
                  <span className="font-medium">XUMM Wallet</span>
                  <span className="text-xs px-2 py-0.5 rounded bg-white/10">Coming Soon</span>
                </div>
                <span className="text-xs text-muted-foreground">
                  Connect using XUMM mobile app
                </span>
              </Button>

              <div className="p-3 rounded-lg bg-primary/5 border border-primary/10">
                <p className="text-xs text-muted-foreground text-center">
                  <span className="text-primary font-medium">Real XRPL Testnet</span> - 
                  Transactions are verifiable on the blockchain explorer
                </p>
              </div>
            </>
          )}

          {mode === 'manual' && (
            <>
              <div className="space-y-2">
                <Label htmlFor="address">Wallet Address</Label>
                <Input
                  id="address"
                  placeholder="rN7n7otQDd6FczFgLdlqtyMVrJzP7vXR3d"
                  value={manualAddress}
                  onChange={(e) => setManualAddress(e.target.value)}
                  className="font-mono text-sm"
                  data-testid="wallet-address-input"
                />
              </div>

              <div className="space-y-2">
                <Label htmlFor="username">Username (optional)</Label>
                <Input
                  id="username"
                  placeholder="Your display name"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  data-testid="username-input"
                />
              </div>

              <div className="flex gap-2 pt-2">
                <Button
                  variant="outline"
                  onClick={() => setMode('select')}
                  className="flex-1"
                >
                  Back
                </Button>
                <Button
                  onClick={handleManualConnect}
                  disabled={isConnecting || !manualAddress}
                  className="flex-1 bg-primary hover:bg-primary/90"
                  data-testid="connect-manual-btn"
                >
                  {isConnecting ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    'Connect'
                  )}
                </Button>
              </div>
            </>
          )}

          {mode === 'generate' && generatedWallet && (
            <>
              <div className="p-4 rounded-lg bg-green-500/10 border border-green-500/20 space-y-4">
                <div className="flex items-center gap-2 text-green-400">
                  <CheckCircle className="w-5 h-5" />
                  <span className="font-medium">Wallet Created on XRPL Testnet!</span>
                </div>

                <div>
                  <p className="text-xs text-muted-foreground mb-1">Wallet Address</p>
                  <div className="flex items-center gap-2">
                    <p className="font-mono text-sm break-all flex-1">{generatedWallet.address}</p>
                    <Button
                      variant="ghost"
                      size="icon"
                      className="w-8 h-8"
                      onClick={() => copyToClipboard(generatedWallet.address, 'Address')}
                    >
                      <Copy className="w-4 h-4" />
                    </Button>
                  </div>
                </div>

                <div>
                  <p className="text-xs text-muted-foreground mb-1">Balance (from faucet)</p>
                  <p className="font-mono text-lg text-accent">{generatedWallet.balance} XRP</p>
                </div>
              </div>

              <div className="p-4 rounded-lg bg-amber-500/10 border border-amber-500/20 space-y-3">
                <p className="text-xs text-amber-400 font-medium">Secret Seed - SAVE THIS!</p>
                <div className="flex items-center gap-2">
                  <p className="font-mono text-xs break-all flex-1 text-amber-300">{generatedWallet.seed}</p>
                  <Button
                    variant="ghost"
                    size="icon"
                    className="w-8 h-8"
                    onClick={() => copyToClipboard(generatedWallet.seed, 'Seed')}
                  >
                    <Copy className="w-4 h-4" />
                  </Button>
                </div>
                <p className="text-xs text-muted-foreground">
                  This seed is required to sign transactions. It won't be shown again!
                </p>
              </div>

              <div className="space-y-2">
                <Label htmlFor="gen-username">Username (optional)</Label>
                <Input
                  id="gen-username"
                  placeholder="Your display name"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  data-testid="gen-username-input"
                />
              </div>

              <div className="flex gap-2 pt-2">
                <Button
                  variant="outline"
                  onClick={() => {
                    setGeneratedWallet(null);
                    setMode('select');
                  }}
                  className="flex-1"
                >
                  Back
                </Button>
                <Button
                  onClick={handleConnectGenerated}
                  disabled={isConnecting}
                  className="flex-1 bg-primary hover:bg-primary/90"
                  data-testid="connect-generated-btn"
                >
                  {isConnecting ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    'Connect Wallet'
                  )}
                </Button>
              </div>

              <a
                href={`https://testnet.xrpl.org/accounts/${generatedWallet.address}`}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center justify-center gap-2 text-xs text-primary hover:underline"
              >
                <ExternalLink className="w-3 h-3" />
                View on XRPL Explorer
              </a>
            </>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default WalletModal;
