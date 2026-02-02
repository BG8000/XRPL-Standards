import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '../components/ui/dialog';
import { api } from '../lib/api';
import { useWallet } from '../context/WalletContext';
import { motion } from 'framer-motion';
import {
  Scale,
  Users,
  Coins,
  Award,
  Clock,
  CheckCircle,
  XCircle,
  Loader2,
  Wallet,
  TrendingUp,
  Shield,
  AlertTriangle,
  Gavel
} from 'lucide-react';
import { toast } from 'sonner';

const JurorDashboardPage = () => {
  const { isConnected, user } = useWallet();
  const [config, setConfig] = useState(null);
  const [stats, setStats] = useState(null);
  const [myStatus, setMyStatus] = useState(null);
  const [leaderboard, setLeaderboard] = useState([]);
  const [loading, setLoading] = useState(true);
  const [stakeAmount, setStakeAmount] = useState('50');
  const [showStakeModal, setShowStakeModal] = useState(false);
  const [showVoteModal, setShowVoteModal] = useState(false);
  const [selectedCase, setSelectedCase] = useState(null);
  const [voteDecision, setVoteDecision] = useState('');
  const [voteReasoning, setVoteReasoning] = useState('');
  const [actionLoading, setActionLoading] = useState(false);

  useEffect(() => {
    loadData();
  }, [isConnected]);

  const loadData = async () => {
    try {
      const [configData, statsData, leaderboardData] = await Promise.all([
        api.getJurorConfig(),
        api.getJurorStats(),
        api.getJurorLeaderboard()
      ]);
      setConfig(configData);
      setStats(statsData);
      setLeaderboard(leaderboardData.leaderboard || []);
      
      if (isConnected) {
        const statusData = await api.getMyJurorStatus();
        setMyStatus(statusData);
      }
    } catch (err) {
      console.error('Failed to load juror data');
    } finally {
      setLoading(false);
    }
  };

  const handleStake = async () => {
    const amount = parseFloat(stakeAmount);
    if (isNaN(amount) || amount < (config?.min_stake_xrp || 50)) {
      toast.error(`Minimum stake is ${config?.min_stake_xrp || 50} XRP`);
      return;
    }
    
    setActionLoading(true);
    try {
      await api.stakeToBeJuror(amount);
      toast.success('Successfully became a juror!');
      setShowStakeModal(false);
      loadData();
    } catch (err) {
      toast.error(err.message);
    } finally {
      setActionLoading(false);
    }
  };

  const handleWithdraw = async () => {
    setActionLoading(true);
    try {
      await api.withdrawJurorStake();
      toast.success('Stake withdrawn successfully');
      loadData();
    } catch (err) {
      toast.error(err.message);
    } finally {
      setActionLoading(false);
    }
  };

  const handleVote = async () => {
    if (!voteDecision) {
      toast.error('Please select a decision');
      return;
    }
    
    setActionLoading(true);
    try {
      await api.submitJuryVote(selectedCase.dispute_id, voteDecision, voteReasoning);
      toast.success('Vote submitted successfully!');
      setShowVoteModal(false);
      setSelectedCase(null);
      setVoteDecision('');
      setVoteReasoning('');
      loadData();
    } catch (err) {
      toast.error(err.message);
    } finally {
      setActionLoading(false);
    }
  };

  const openVoteModal = (caseData) => {
    setSelectedCase(caseData);
    setShowVoteModal(true);
  };

  if (loading) {
    return (
      <div className="min-h-screen pt-24 flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  const isJuror = myStatus?.is_juror;
  const jurorData = myStatus?.juror;
  const pendingCases = myStatus?.cases_to_vote || [];

  return (
    <div className="min-h-screen pt-24 pb-12">
      <div className="max-w-7xl mx-auto px-4 sm:px-6">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-bold flex items-center gap-3">
            <Scale className="w-8 h-8 text-primary" />
            Decentralized Jury System
          </h1>
          <p className="text-muted-foreground mt-2">
            Stake XRP to become a juror and earn rewards by resolving disputes fairly
          </p>
        </div>

        {/* Global Stats */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}>
            <Card className="bg-gradient-to-br from-purple-500/10 to-pink-500/10 border-purple-500/20">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-muted-foreground">Active Jurors</p>
                    <p className="text-3xl font-bold text-purple-400">{stats?.total_active_jurors || 0}</p>
                  </div>
                  <Users className="w-8 h-8 text-purple-400" />
                </div>
              </CardContent>
            </Card>
          </motion.div>

          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 }}>
            <Card className="bg-gradient-to-br from-amber-500/10 to-orange-500/10 border-amber-500/20">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-muted-foreground">Total Staked</p>
                    <p className="text-3xl font-bold text-amber-400">{stats?.total_staked_xrp || 0}<span className="text-lg ml-1">XRP</span></p>
                  </div>
                  <Coins className="w-8 h-8 text-amber-400" />
                </div>
              </CardContent>
            </Card>
          </motion.div>

          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }}>
            <Card className="bg-gradient-to-br from-blue-500/10 to-cyan-500/10 border-blue-500/20">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-muted-foreground">Cases Resolved</p>
                    <p className="text-3xl font-bold text-blue-400">{stats?.resolved_by_jury || 0}</p>
                  </div>
                  <CheckCircle className="w-8 h-8 text-blue-400" />
                </div>
              </CardContent>
            </Card>
          </motion.div>

          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.25 }}>
            <Card className="bg-gradient-to-br from-green-500/10 to-emerald-500/10 border-green-500/20">
              <CardContent className="pt-6">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm text-muted-foreground">Pending Cases</p>
                    <p className="text-3xl font-bold text-green-400">{stats?.pending_cases || 0}</p>
                  </div>
                  <Clock className="w-8 h-8 text-green-400" />
                </div>
              </CardContent>
            </Card>
          </motion.div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left Column - Juror Status / Become Juror */}
          <div className="lg:col-span-2 space-y-6">
            {/* My Juror Status */}
            {isConnected ? (
              <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3 }}>
                <Card className="bg-card border-border">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Shield className="w-5 h-5 text-primary" />
                      {isJuror ? 'Your Juror Status' : 'Become a Juror'}
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    {isJuror ? (
                      <div className="space-y-4">
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                          <div className="p-3 rounded-lg bg-white/5">
                            <p className="text-xs text-muted-foreground">Staked</p>
                            <p className="text-lg font-bold text-amber-400">{jurorData?.stake_amount_xrp} XRP</p>
                          </div>
                          <div className="p-3 rounded-lg bg-white/5">
                            <p className="text-xs text-muted-foreground">Reputation</p>
                            <p className="text-lg font-bold text-green-400">{jurorData?.reputation_score?.toFixed(1)}</p>
                          </div>
                          <div className="p-3 rounded-lg bg-white/5">
                            <p className="text-xs text-muted-foreground">Cases Voted</p>
                            <p className="text-lg font-bold">{jurorData?.cases_voted} / {jurorData?.total_cases}</p>
                          </div>
                          <div className="p-3 rounded-lg bg-white/5">
                            <p className="text-xs text-muted-foreground">Earnings</p>
                            <p className="text-lg font-bold text-primary">{jurorData?.earnings_xrp} XRP</p>
                          </div>
                        </div>
                        
                        <div className="flex gap-3">
                          <Button variant="outline" onClick={handleWithdraw} disabled={actionLoading || pendingCases.some(c => !c.has_voted)}>
                            Withdraw Stake
                          </Button>
                        </div>
                      </div>
                    ) : (
                      <div className="space-y-4">
                        <div className="p-4 rounded-lg bg-primary/10 border border-primary/20">
                          <h4 className="font-medium mb-2">Why become a juror?</h4>
                          <ul className="text-sm text-muted-foreground space-y-1">
                            <li>• Earn {config?.reward_per_case_xrp} XRP per case resolved</li>
                            <li>• Help maintain marketplace trust</li>
                            <li>• Build reputation in the community</li>
                          </ul>
                        </div>
                        
                        <div className="p-4 rounded-lg bg-amber-500/10 border border-amber-500/20">
                          <p className="text-sm">
                            <strong>Minimum Stake:</strong> {config?.min_stake_xrp} XRP
                            <br />
                            <strong>Voting Period:</strong> {config?.voting_period_hours} hours per case
                          </p>
                        </div>
                        
                        <Button onClick={() => setShowStakeModal(true)} className="w-full">
                          <Coins className="w-4 h-4 mr-2" />
                          Stake to Become a Juror
                        </Button>
                      </div>
                    )}
                  </CardContent>
                </Card>
              </motion.div>
            ) : (
              <Card className="bg-card border-border">
                <CardContent className="pt-6 text-center">
                  <Wallet className="w-12 h-12 mx-auto text-muted-foreground mb-4" />
                  <h2 className="text-xl font-bold mb-2">Connect Your Wallet</h2>
                  <p className="text-muted-foreground">Connect your wallet to become a juror or view your status</p>
                </CardContent>
              </Card>
            )}

            {/* Pending Cases */}
            {isJuror && pendingCases.length > 0 && (
              <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.35 }}>
                <Card className="bg-card border-border">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <Gavel className="w-5 h-5 text-amber-400" />
                      Cases Awaiting Your Vote
                      <Badge className="bg-amber-500/20 text-amber-400 border-0">{pendingCases.filter(c => !c.has_voted).length}</Badge>
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-3">
                      {pendingCases.map((caseData) => (
                        <div
                          key={caseData.dispute_id}
                          className={`p-4 rounded-lg border ${caseData.has_voted ? 'bg-green-500/10 border-green-500/20' : 'bg-amber-500/10 border-amber-500/20'}`}
                        >
                          <div className="flex items-center justify-between">
                            <div>
                              <p className="font-medium">Case #{caseData.dispute_id.slice(0, 8)}</p>
                              <p className="text-sm text-muted-foreground line-clamp-1">{caseData.reason}</p>
                              {caseData.voting_deadline && (
                                <p className="text-xs text-amber-400 mt-1">
                                  <Clock className="w-3 h-3 inline mr-1" />
                                  Deadline: {new Date(caseData.voting_deadline).toLocaleString()}
                                </p>
                              )}
                            </div>
                            {caseData.has_voted ? (
                              <Badge className="bg-green-500/20 text-green-400 border-0">
                                <CheckCircle className="w-3 h-3 mr-1" /> Voted
                              </Badge>
                            ) : (
                              <Button size="sm" onClick={() => openVoteModal(caseData)}>
                                Cast Vote
                              </Button>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            )}
          </div>

          {/* Right Column - Leaderboard */}
          <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.4 }}>
            <Card className="bg-card border-border">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Award className="w-5 h-5 text-amber-400" />
                  Top Jurors
                </CardTitle>
              </CardHeader>
              <CardContent>
                {leaderboard.length > 0 ? (
                  <div className="space-y-3">
                    {leaderboard.slice(0, 10).map((juror, index) => (
                      <div
                        key={juror.wallet_address}
                        className="flex items-center gap-3 p-2 rounded-lg hover:bg-white/5"
                      >
                        <div className={`w-6 h-6 rounded-full flex items-center justify-center text-xs font-bold ${
                          index === 0 ? 'bg-amber-500 text-black' :
                          index === 1 ? 'bg-gray-400 text-black' :
                          index === 2 ? 'bg-amber-700 text-white' :
                          'bg-white/10'
                        }`}>
                          {index + 1}
                        </div>
                        <div className="flex-1 min-w-0">
                          <p className="font-medium truncate">{juror.username}</p>
                          <p className="text-xs text-muted-foreground">{juror.cases_voted} cases</p>
                        </div>
                        <div className="text-right">
                          <p className="font-mono text-sm text-green-400">{juror.reputation_score.toFixed(1)}</p>
                          <p className="text-xs text-muted-foreground">{juror.earnings_xrp} XRP</p>
                        </div>
                      </div>
                    ))}
                  </div>
                ) : (
                  <div className="text-center py-6">
                    <Users className="w-12 h-12 mx-auto text-muted-foreground mb-3" />
                    <p className="text-muted-foreground">No jurors yet</p>
                    <p className="text-sm text-muted-foreground">Be the first to stake!</p>
                  </div>
                )}
              </CardContent>
            </Card>
          </motion.div>
        </div>
      </div>

      {/* Stake Modal */}
      <Dialog open={showStakeModal} onOpenChange={setShowStakeModal}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Become a Juror</DialogTitle>
            <DialogDescription>
              Stake XRP to join the jury pool and earn rewards for resolving disputes.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 pt-4">
            <div className="space-y-2">
              <Label>Stake Amount (XRP)</Label>
              <Input
                type="number"
                min={config?.min_stake_xrp || 50}
                value={stakeAmount}
                onChange={(e) => setStakeAmount(e.target.value)}
                placeholder="50"
              />
              <p className="text-xs text-muted-foreground">Minimum: {config?.min_stake_xrp || 50} XRP</p>
            </div>
            
            <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/20 text-sm">
              <p><strong>Note:</strong> Your stake will be locked while you're an active juror. You can withdraw anytime when you have no pending cases.</p>
            </div>
            
            <div className="flex gap-3">
              <Button variant="outline" onClick={() => setShowStakeModal(false)} className="flex-1">
                Cancel
              </Button>
              <Button onClick={handleStake} disabled={actionLoading} className="flex-1">
                {actionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Stake & Join'}
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* Vote Modal */}
      <Dialog open={showVoteModal} onOpenChange={setShowVoteModal}>
        <DialogContent className="max-w-lg">
          <DialogHeader>
            <DialogTitle>Cast Your Vote</DialogTitle>
            <DialogDescription>
              Review the dispute and cast your vote. Your decision helps maintain marketplace trust.
            </DialogDescription>
          </DialogHeader>
          {selectedCase && (
            <div className="space-y-4 pt-4">
              <div className="p-3 rounded-lg bg-white/5">
                <p className="text-sm text-muted-foreground">Dispute Reason</p>
                <p className="mt-1">{selectedCase.reason}</p>
              </div>
              
              <div className="space-y-2">
                <Label>Your Decision</Label>
                <div className="grid grid-cols-2 gap-3">
                  <Button
                    variant={voteDecision === 'buyer' ? 'default' : 'outline'}
                    onClick={() => setVoteDecision('buyer')}
                    className="h-auto py-4 flex-col gap-2"
                  >
                    <CheckCircle className="w-6 h-6 text-green-400" />
                    <span>Buyer Wins</span>
                    <span className="text-xs text-muted-foreground">Refund the buyer</span>
                  </Button>
                  <Button
                    variant={voteDecision === 'seller' ? 'default' : 'outline'}
                    onClick={() => setVoteDecision('seller')}
                    className="h-auto py-4 flex-col gap-2"
                  >
                    <XCircle className="w-6 h-6 text-red-400" />
                    <span>Seller Wins</span>
                    <span className="text-xs text-muted-foreground">Complete the sale</span>
                  </Button>
                </div>
              </div>
              
              <div className="space-y-2">
                <Label>Reasoning (Optional)</Label>
                <Textarea
                  placeholder="Explain your decision..."
                  value={voteReasoning}
                  onChange={(e) => setVoteReasoning(e.target.value)}
                  rows={3}
                />
              </div>
              
              <div className="flex gap-3">
                <Button variant="outline" onClick={() => setShowVoteModal(false)} className="flex-1">
                  Cancel
                </Button>
                <Button onClick={handleVote} disabled={actionLoading || !voteDecision} className="flex-1">
                  {actionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Submit Vote'}
                </Button>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default JurorDashboardPage;
