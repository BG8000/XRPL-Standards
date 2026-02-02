import React, { useState, useEffect, useCallback } from 'react';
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
import { Wallet, Loader2, Sparkles, ExternalLink, CheckCircle, Copy, Smartphone, QrCode } from 'lucide-react';
import { toast } from 'sonner';
import { api } from '../lib/api';
import { QRCodeSVG } from 'qrcode.react';

const WalletModal = ({ isOpen, onClose }) => {
  const { connectWallet, isConnecting } = useWallet();
  const [mode, setMode] = useState('select');
  const [manualAddress, setManualAddress] = useState('');
  const [username, setUsername] = useState('');
  const [generatedWallet, setGeneratedWallet] = useState(null);
  const [isGenerating, setIsGenerating] = useState(false);
  
  // XUMM state
  const [xummPayload, setXummPayload] = useState(null);
  const [xummPolling, setXummPolling] = useState(false);

  // Poll for XUMM payload status
  useEffect(() => {
    let pollInterval;
    
    if (xummPayload && xummPolling) {
      pollInterval = setInterval(async () => {
        try {
          const status = await api.getXummPayloadStatus(xummPayload.payload_uuid);
          
          if (status.signed) {
            setXummPolling(false);
            // Complete the signin
            const result = await api.completeXummSignin(xummPayload.payload_uuid);
            
            if (result.success) {
              localStorage.setItem('xrpl_token', result.access_token);
              await connectWallet(result.user.wallet_address, result.user.username);
              toast.success('Connected via XUMM!');
              onClose();
              resetState();
            }
          } else if (status.status === 'rejected' || status.status === 'expired' || status.status === 'cancelled') {
            setXummPolling(false);
            toast.error(`Sign-in ${status.status}`);
            setMode('select');
            setXummPayload(null);
          }
        } catch (err) {
          console.error('Poll error:', err);
        }
      }, 2000);
    }
    
    return () => {
      if (pollInterval) clearInterval(pollInterval);
    };
  }, [xummPayload, xummPolling]);

  const handleGenerateWallet = async () => {
    setIsGenerating(true);
    try {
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

  const handleXummSignin = async () => {
    setIsGenerating(true);
    try {
      const result = await api.createXummSignin();
      
      if (result.success) {
        setXummPayload(result);
        setMode('xumm');
        setXummPolling(true);
        
        // Auto-open on mobile
        const isMobile = /iPhone|iPad|Android/i.test(navigator.userAgent);
        if (isMobile && result.deeplink) {
          window.location.href = result.deeplink;
        }
      } else {
        throw new Error(result.error || 'Failed to create XUMM payload');
      }
    } catch (err) {
      console.error('XUMM signin error:', err);
      toast.error(err.message || 'XUMM not configured. Use Generate Wallet instead.');
    } finally {
      setIsGenerating(false);
    }
  };

  const handleConnectGenerated = async () => {
    if (!generatedWallet) return;
    
    try {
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
    setXummPayload(null);
    setXummPolling(false);
  };

  const handleClose = () => {
    setXummPolling(false);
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
              {/* XUMM Wallet */}
              <Button
                onClick={handleXummSignin}
                disabled={isGenerating}
                className="w-full h-auto py-4 flex flex-col items-start gap-1 bg-blue-600/10 hover:bg-blue-600/20 border border-blue-600/20"
                variant="ghost"
                data-testid="xumm-wallet-btn"
              >
                <div className="flex items-center gap-2">
                  {isGenerating ? (
                    <Loader2 className="w-5 h-5 text-blue-400 animate-spin" />
                  ) : (
                    <Smartphone className="w-5 h-5 text-blue-400" />
                  )}
                  <span className="font-medium">XUMM Wallet</span>
                </div>
                <span className="text-xs text-muted-foreground">
                  Sign in with your XUMM mobile app
                </span>
              </Button>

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
                    {isGenerating ? 'Generating...' : 'Generate Testnet Wallet'}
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

              <div className="p-3 rounded-lg bg-primary/5 border border-primary/10">
                <p className="text-xs text-muted-foreground text-center">
                  <span className="text-primary font-medium">Real XRPL Testnet</span> - 
                  Transactions are verifiable on the blockchain explorer
                </p>
              </div>
            </>
          )}

          {mode === 'xumm' && xummPayload && (
            <>
              <div className="flex flex-col items-center gap-4">
                <div className="p-4 bg-white rounded-xl">
                  <QRCodeSVG 
                    value={xummPayload.deeplink || ''} 
                    size={200}
                    level="M"
                  />
                </div>
                
                <div className="text-center">
                  <p className="font-medium mb-1">Scan with XUMM App</p>
                  <p className="text-sm text-muted-foreground">
                    Open your XUMM wallet and scan the QR code
                  </p>
                </div>

                {xummPolling && (
                  <div className="flex items-center gap-2 text-sm text-muted-foreground">
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Waiting for approval...
                  </div>
                )}

                <Button
                  variant="outline"
                  onClick={() => {
                    if (xummPayload.deeplink) {
                      window.open(xummPayload.deeplink, '_blank');
                    }
                  }}
                  className="gap-2"
                >
                  <ExternalLink className="w-4 h-4" />
                  Open XUMM App
                </Button>
              </div>

              <Button
                variant="ghost"
                onClick={() => {
                  setXummPolling(false);
                  setXummPayload(null);
                  setMode('select');
                }}
                className="w-full"
              >
                Cancel
              </Button>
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
                <Button variant="outline" onClick={() => setMode('select')} className="flex-1">
                  Back
                </Button>
                <Button
                  onClick={handleManualConnect}
                  disabled={isConnecting || !manualAddress}
                  className="flex-1 bg-primary hover:bg-primary/90"
                  data-testid="connect-manual-btn"
                >
                  {isConnecting ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Connect'}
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
                  {isConnecting ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Connect Wallet'}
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
