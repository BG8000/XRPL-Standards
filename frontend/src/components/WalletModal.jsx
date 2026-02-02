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
import { Wallet, Loader2, Sparkles, ExternalLink } from 'lucide-react';
import { toast } from 'sonner';

const WalletModal = ({ isOpen, onClose }) => {
  const { connectWallet, isConnecting } = useWallet();
  const [mode, setMode] = useState('select'); // 'select', 'manual', 'generate'
  const [manualAddress, setManualAddress] = useState('');
  const [username, setUsername] = useState('');
  const [generatedWallet, setGeneratedWallet] = useState(null);

  const generateTestWallet = () => {
    // Generate a mock testnet wallet address
    const chars = 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789';
    let address = 'r';
    for (let i = 0; i < 33; i++) {
      address += chars.charAt(Math.floor(Math.random() * chars.length));
    }
    return {
      address,
      seed: `s${Array(28).fill(0).map(() => chars.charAt(Math.floor(Math.random() * chars.length))).join('')}`
    };
  };

  const handleGenerateWallet = async () => {
    const wallet = generateTestWallet();
    setGeneratedWallet(wallet);
    setMode('generate');
  };

  const handleConnectGenerated = async () => {
    if (!generatedWallet) return;
    
    try {
      await connectWallet(generatedWallet.address, username || undefined);
      toast.success('Wallet connected successfully!');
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
      toast.success('Wallet connected successfully!');
      onClose();
      resetState();
    } catch (err) {
      toast.error('Failed to connect wallet');
    }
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
            Connect your XRPL wallet to start trading on the marketplace
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 pt-4">
          {mode === 'select' && (
            <>
              {/* Generate Test Wallet */}
              <Button
                onClick={handleGenerateWallet}
                className="w-full h-auto py-4 flex flex-col items-start gap-1 bg-primary/10 hover:bg-primary/20 border border-primary/20"
                variant="ghost"
                data-testid="generate-wallet-btn"
              >
                <div className="flex items-center gap-2">
                  <Sparkles className="w-5 h-5 text-primary" />
                  <span className="font-medium">Generate Test Wallet</span>
                </div>
                <span className="text-xs text-muted-foreground">
                  Create a new testnet wallet instantly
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

              <p className="text-xs text-center text-muted-foreground pt-2">
                This is a testnet demo. No real XRP is used.
              </p>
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
              <div className="p-4 rounded-lg bg-primary/10 border border-primary/20 space-y-3">
                <div>
                  <p className="text-xs text-muted-foreground mb-1">Wallet Address</p>
                  <p className="font-mono text-sm break-all">{generatedWallet.address}</p>
                </div>
                <div>
                  <p className="text-xs text-muted-foreground mb-1">Secret Seed (Save this!)</p>
                  <p className="font-mono text-sm break-all text-warning">{generatedWallet.seed}</p>
                </div>
              </div>

              <div className="p-3 rounded-lg bg-warning/10 border border-warning/20">
                <p className="text-xs text-warning">
                  This is a testnet wallet with 1000 test XRP. Save your seed phrase - it won't be shown again!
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
            </>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
};

export default WalletModal;
