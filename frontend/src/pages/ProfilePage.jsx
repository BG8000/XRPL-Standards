import React, { useState, useEffect } from 'react';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { useWallet } from '../context/WalletContext';
import { api } from '../lib/api';
import { motion } from 'framer-motion';
import { 
  User, 
  Wallet, 
  Star, 
  ShoppingBag,
  Copy,
  ExternalLink,
  RefreshCw,
  Loader2,
  ArrowUpRight,
  ArrowDownLeft,
  Mail,
  Bell,
  Check
} from 'lucide-react';
import { toast } from 'sonner';

const ProfilePage = () => {
  const { isConnected, user, walletAddress, balance, logout, refreshBalance, refreshUser } = useWallet();
  const [transactions, setTransactions] = useState([]);
  const [escrows, setEscrows] = useState([]);
  const [loadingTx, setLoadingTx] = useState(false);
  const [refreshingBalance, setRefreshingBalance] = useState(false);
  
  // Email settings
  const [email, setEmail] = useState('');
  const [savingEmail, setSavingEmail] = useState(false);
  const [emailSaved, setEmailSaved] = useState(false);

  useEffect(() => {
    if (walletAddress) {
      fetchTransactions();
      fetchEscrows();
    }
  }, [walletAddress]);

  // Initialize email from user
  useEffect(() => {
    if (user?.email) {
      setEmail(user.email);
    }
  }, [user]);

  const fetchTransactions = async () => {
    setLoadingTx(true);
    try {
      const result = await api.getXRPLTransactions(walletAddress, 10);
      if (result.success) {
        setTransactions(result.transactions);
      }
    } catch (err) {
      console.error('Failed to fetch transactions:', err);
    } finally {
      setLoadingTx(false);
    }
  };

  const fetchEscrows = async () => {
    try {
      const result = await api.getXRPLEscrows(walletAddress);
      if (result.success) {
        setEscrows(result.escrows);
      }
    } catch (err) {
      console.error('Failed to fetch escrows:', err);
    }
  };

  const handleRefreshBalance = async () => {
    setRefreshingBalance(true);
    try {
      await refreshBalance();
      toast.success('Balance updated');
    } catch (err) {
      toast.error('Failed to refresh balance');
    } finally {
      setRefreshingBalance(false);
    }
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    toast.success('Copied to clipboard');
  };

  const handleSaveEmail = async () => {
    if (!email || !email.includes('@')) {
      toast.error('Please enter a valid email address');
      return;
    }
    
    setSavingEmail(true);
    try {
      await api.updateProfile({ email });
      setEmailSaved(true);
      toast.success('Email saved! You will receive notifications at this address.');
      if (refreshUser) {
        await refreshUser();
      }
      setTimeout(() => setEmailSaved(false), 2000);
    } catch (err) {
      toast.error('Failed to save email');
    } finally {
      setSavingEmail(false);
    }
  };

  if (!isConnected) {
    return (
      <div className="min-h-screen pt-24 flex items-center justify-center">
        <Card className="max-w-md w-full mx-4 bg-card border-border">
          <CardContent className="pt-6 text-center">
            <User className="w-12 h-12 mx-auto mb-4 text-muted-foreground" />
            <p className="text-muted-foreground mb-4">
              Please connect your wallet to view your profile
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen pt-24 pb-16" data-testid="profile-page">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <h1 className="text-3xl font-bold mb-2">Profile</h1>
          <p className="text-muted-foreground">
            Your XRPL account and transaction history
          </p>
        </motion.div>

        <div className="grid lg:grid-cols-2 gap-6">
          {/* Left Column */}
          <div className="space-y-6">
            {/* Profile Card */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
            >
              <Card className="bg-card border-border">
                <CardContent className="p-6">
                  <div className="flex items-center gap-4 mb-6">
                    <div className="w-16 h-16 rounded-full bg-primary/20 flex items-center justify-center">
                      <User className="w-8 h-8 text-primary" />
                    </div>
                    <div>
                      <h2 className="text-xl font-bold">{user?.username}</h2>
                      <div className="flex items-center gap-2 mt-1">
                        <Badge 
                          className={`border-0 ${
                            user?.role === 'admin' 
                              ? 'bg-purple-500/20 text-purple-400'
                              : user?.role === 'seller'
                              ? 'bg-blue-500/20 text-blue-400'
                              : 'bg-green-500/20 text-green-400'
                          }`}
                        >
                          {user?.role?.charAt(0).toUpperCase() + user?.role?.slice(1)}
                        </Badge>
                      </div>
                    </div>
                  </div>

                  {/* Wallet Address */}
                  <div className="p-4 rounded-lg bg-white/5 border border-white/10 mb-4">
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-2">
                        <Wallet className="w-4 h-4 text-muted-foreground" />
                        <span className="text-sm text-muted-foreground">XRPL Address</span>
                      </div>
                      <a
                        href={`https://testnet.xrpl.org/accounts/${walletAddress}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-xs text-primary flex items-center gap-1 hover:underline"
                      >
                        Explorer <ExternalLink className="w-3 h-3" />
                      </a>
                    </div>
                    <div className="flex items-center gap-2">
                      <p className="font-mono text-sm truncate flex-1">{walletAddress}</p>
                      <Button
                        variant="ghost"
                        size="icon"
                        className="w-8 h-8"
                        onClick={() => copyToClipboard(walletAddress)}
                      >
                        <Copy className="w-4 h-4" />
                      </Button>
                    </div>
                  </div>

                  {/* Balance */}
                  <div className="p-4 rounded-lg bg-primary/10 border border-primary/20">
                    <div className="flex items-center justify-between mb-2">
                      <span className="text-sm text-muted-foreground">Balance (Testnet)</span>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={handleRefreshBalance}
                        disabled={refreshingBalance}
                        className="h-6 px-2"
                      >
                        <RefreshCw className={`w-3 h-3 ${refreshingBalance ? 'animate-spin' : ''}`} />
                      </Button>
                    </div>
                    <p className="text-3xl font-bold">
                      {balance} <span className="text-accent text-lg font-mono">XRP</span>
                    </p>
                  </div>
                </CardContent>
              </Card>
            </motion.div>

            {/* Email Notifications Card */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.15 }}
            >
              <Card className="bg-card border-border">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-lg">
                    <Bell className="w-5 h-5 text-primary" />
                    Email Notifications
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-muted-foreground mb-4">
                    Get notified when you&apos;re outbid, win an auction, or receive order updates.
                  </p>
                  <div className="flex gap-2">
                    <div className="flex-1">
                      <Label htmlFor="email" className="sr-only">Email</Label>
                      <div className="relative">
                        <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
                        <Input
                          id="email"
                          type="email"
                          placeholder="your@email.com"
                          value={email}
                          onChange={(e) => setEmail(e.target.value)}
                          className="pl-10"
                          data-testid="email-input"
                        />
                      </div>
                    </div>
                    <Button
                      onClick={handleSaveEmail}
                      disabled={savingEmail || !email}
                      className="bg-primary hover:bg-primary/90"
                      data-testid="save-email-btn"
                    >
                      {savingEmail ? (
                        <Loader2 className="w-4 h-4 animate-spin" />
                      ) : emailSaved ? (
                        <Check className="w-4 h-4" />
                      ) : (
                        'Save'
                      )}
                    </Button>
                  </div>
                  {user?.email && (
                    <p className="text-xs text-green-400 mt-2 flex items-center gap-1">
                      <Check className="w-3 h-3" />
                      Notifications enabled for {user.email}
                    </p>
                  )}
                </CardContent>
              </Card>
            </motion.div>

            {/* Stats */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
            >
              <Card className="bg-card border-border">
                <CardHeader>
                  <CardTitle className="text-lg">Platform Statistics</CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-2 gap-4">
                    <div className="p-4 rounded-lg bg-white/5 text-center">
                      <Star className="w-5 h-5 text-amber-400 mx-auto mb-2" />
                      <p className="text-2xl font-bold">{user?.reputation_score?.toFixed(1) || '0.0'}</p>
                      <p className="text-sm text-muted-foreground">Reputation</p>
                    </div>
                    <div className="p-4 rounded-lg bg-white/5 text-center">
                      <ShoppingBag className="w-5 h-5 text-primary mx-auto mb-2" />
                      <p className="text-2xl font-bold">{user?.total_transactions || 0}</p>
                      <p className="text-sm text-muted-foreground">Transactions</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </motion.div>

            {/* Active Escrows */}
            {escrows.length > 0 && (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3 }}
              >
                <Card className="bg-card border-border">
                  <CardHeader>
                    <CardTitle className="text-lg flex items-center gap-2">
                      <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse" />
                      Active Escrows ({escrows.length})
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-3">
                    {escrows.map((escrow, index) => (
                      <div key={index} className="p-3 rounded-lg bg-white/5 border border-white/10">
                        <div className="flex justify-between items-center">
                          <span className="font-mono text-sm">{escrow.amount_xrp} XRP</span>
                          <span className="text-xs text-muted-foreground">
                            to {escrow.destination?.slice(0, 8)}...
                          </span>
                        </div>
                      </div>
                    ))}
                  </CardContent>
                </Card>
              </motion.div>
            )}

            <Button
              variant="outline"
              onClick={logout}
              className="w-full border-destructive text-destructive hover:bg-destructive/10"
              data-testid="disconnect-wallet-btn"
            >
              Disconnect Wallet
            </Button>
          </div>

          {/* Right Column - Transaction History */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
          >
            <Card className="bg-card border-border">
              <CardHeader>
                <div className="flex items-center justify-between">
                  <CardTitle className="text-lg">Recent XRPL Transactions</CardTitle>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={fetchTransactions}
                    disabled={loadingTx}
                  >
                    <RefreshCw className={`w-4 h-4 ${loadingTx ? 'animate-spin' : ''}`} />
                  </Button>
                </div>
              </CardHeader>
              <CardContent>
                {loadingTx ? (
                  <div className="flex items-center justify-center py-8">
                    <Loader2 className="w-6 h-6 animate-spin text-primary" />
                  </div>
                ) : transactions.length > 0 ? (
                  <div className="space-y-3">
                    {transactions.map((tx, index) => (
                      <a
                        key={index}
                        href={`https://testnet.xrpl.org/transactions/${tx.hash}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="block p-3 rounded-lg bg-white/5 border border-white/10 hover:border-primary/30 transition-colors"
                      >
                        <div className="flex items-center justify-between mb-2">
                          <div className="flex items-center gap-2">
                            {tx.type === 'Payment' ? (
                              tx.account === walletAddress ? (
                                <ArrowUpRight className="w-4 h-4 text-red-400" />
                              ) : (
                                <ArrowDownLeft className="w-4 h-4 text-green-400" />
                              )
                            ) : (
                              <Wallet className="w-4 h-4 text-primary" />
                            )}
                            <span className="text-sm font-medium">{tx.type}</span>
                          </div>
                          <ExternalLink className="w-3 h-3 text-muted-foreground" />
                        </div>
                        <div className="flex justify-between text-sm">
                          <span className="font-mono text-xs text-muted-foreground">
                            {tx.hash?.slice(0, 12)}...
                          </span>
                          {tx.amount && (
                            <span className={tx.account === walletAddress ? 'text-red-400' : 'text-green-400'}>
                              {tx.account === walletAddress ? '-' : '+'}{tx.amount} XRP
                            </span>
                          )}
                        </div>
                      </a>
                    ))}
                  </div>
                ) : (
                  <div className="text-center py-8">
                    <p className="text-muted-foreground">No transactions yet</p>
                    <p className="text-sm text-muted-foreground mt-1">
                      Make a purchase to see transactions here
                    </p>
                  </div>
                )}
              </CardContent>
            </Card>
          </motion.div>
        </div>

        {/* Testnet Notice */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.4 }}
          className="mt-6"
        >
          <Card className="bg-primary/5 border-primary/10">
            <CardContent className="p-4">
              <div className="flex items-start gap-3">
                <div className="w-8 h-8 rounded-lg bg-primary/20 flex items-center justify-center flex-shrink-0">
                  <span className="text-primary font-bold text-sm">XRP</span>
                </div>
                <div>
                  <p className="font-medium text-primary">Connected to XRPL Testnet</p>
                  <p className="text-sm text-muted-foreground mt-1">
                    All transactions are real and verifiable on the{' '}
                    <a 
                      href="https://testnet.xrpl.org" 
                      target="_blank" 
                      rel="noopener noreferrer"
                      className="text-primary hover:underline"
                    >
                      XRPL Testnet Explorer
                    </a>
                    . Test XRP has no real value.
                  </p>
                </div>
              </div>
            </CardContent>
          </Card>
        </motion.div>
      </div>
    </div>
  );
};

export default ProfilePage;
