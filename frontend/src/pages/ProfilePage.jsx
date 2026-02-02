import React from 'react';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { useWallet } from '../context/WalletContext';
import { motion } from 'framer-motion';
import { 
  User, 
  Wallet, 
  Star, 
  ShoppingBag,
  Copy,
  ExternalLink
} from 'lucide-react';
import { toast } from 'sonner';

const ProfilePage = () => {
  const { isConnected, user, walletAddress, balance, logout } = useWallet();

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    toast.success('Copied to clipboard');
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
      <div className="max-w-2xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <h1 className="text-3xl font-bold mb-2">Profile</h1>
          <p className="text-muted-foreground">
            Your account information and settings
          </p>
        </motion.div>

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

                <div className="space-y-4">
                  {/* Wallet Address */}
                  <div className="p-4 rounded-lg bg-white/5 border border-white/10">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <Wallet className="w-5 h-5 text-muted-foreground" />
                        <div>
                          <p className="text-sm text-muted-foreground">Wallet Address</p>
                          <p className="font-mono text-sm">{walletAddress}</p>
                        </div>
                      </div>
                      <Button
                        variant="ghost"
                        size="icon"
                        onClick={() => copyToClipboard(walletAddress)}
                      >
                        <Copy className="w-4 h-4" />
                      </Button>
                    </div>
                  </div>

                  {/* Balance */}
                  <div className="p-4 rounded-lg bg-primary/10 border border-primary/20">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-lg bg-primary/20 flex items-center justify-center">
                        <span className="text-lg font-bold text-primary">X</span>
                      </div>
                      <div>
                        <p className="text-sm text-muted-foreground">Balance</p>
                        <p className="text-2xl font-bold">
                          {balance} <span className="text-accent text-base font-mono">XRP</span>
                        </p>
                      </div>
                    </div>
                  </div>
                </div>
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
                <CardTitle className="text-lg">Statistics</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-2 gap-4">
                  <div className="p-4 rounded-lg bg-white/5 text-center">
                    <div className="flex items-center justify-center gap-2 mb-2">
                      <Star className="w-5 h-5 text-amber-400" />
                    </div>
                    <p className="text-2xl font-bold">{user?.reputation_score?.toFixed(1) || '0.0'}</p>
                    <p className="text-sm text-muted-foreground">Reputation</p>
                  </div>
                  <div className="p-4 rounded-lg bg-white/5 text-center">
                    <div className="flex items-center justify-center gap-2 mb-2">
                      <ShoppingBag className="w-5 h-5 text-primary" />
                    </div>
                    <p className="text-2xl font-bold">{user?.total_transactions || 0}</p>
                    <p className="text-sm text-muted-foreground">Transactions</p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>

          {/* Testnet Notice */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.3 }}
          >
            <Card className="bg-amber-500/10 border-amber-500/20">
              <CardContent className="p-4">
                <div className="flex items-start gap-3">
                  <div className="w-8 h-8 rounded-lg bg-amber-500/20 flex items-center justify-center flex-shrink-0">
                    <span className="text-amber-400 font-bold">!</span>
                  </div>
                  <div>
                    <p className="font-medium text-amber-400">Testnet Mode</p>
                    <p className="text-sm text-muted-foreground mt-1">
                      You're using the XRP Ledger Testnet. All transactions use test XRP 
                      with no real value. This is for demonstration purposes only.
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>

          {/* Actions */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.4 }}
          >
            <Button
              variant="outline"
              onClick={logout}
              className="w-full border-destructive text-destructive hover:bg-destructive/10"
              data-testid="disconnect-wallet-btn"
            >
              Disconnect Wallet
            </Button>
          </motion.div>
        </div>
      </div>
    </div>
  );
};

export default ProfilePage;
