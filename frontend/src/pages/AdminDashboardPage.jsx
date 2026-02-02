import React, { useState, useEffect } from 'react';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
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
import { toast } from 'sonner';
import { motion } from 'framer-motion';
import { 
  Shield, 
  Users, 
  Package, 
  AlertTriangle,
  Loader2,
  Calendar,
  CheckCircle,
  XCircle,
  ArrowRight
} from 'lucide-react';

const AdminDashboardPage = () => {
  const { user, isConnected } = useWallet();
  const [stats, setStats] = useState(null);
  const [disputes, setDisputes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedDispute, setSelectedDispute] = useState(null);
  const [showResolveModal, setShowResolveModal] = useState(false);
  const [decision, setDecision] = useState('');
  const [notes, setNotes] = useState('');
  const [resolving, setResolving] = useState(false);

  useEffect(() => {
    if (isConnected && user?.role === 'admin') {
      fetchData();
    }
  }, [isConnected, user]);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [statsData, disputesData] = await Promise.all([
        api.getAdminStats(),
        api.getAdminDisputes()
      ]);
      setStats(statsData);
      setDisputes(disputesData);
    } catch (err) {
      console.error('Failed to fetch admin data:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleResolve = async () => {
    if (!decision) {
      toast.error('Please select a decision');
      return;
    }

    setResolving(true);
    try {
      await api.resolveDispute(selectedDispute.id, decision, notes);
      toast.success('Dispute resolved successfully');
      setShowResolveModal(false);
      setSelectedDispute(null);
      setDecision('');
      setNotes('');
      fetchData();
    } catch (err) {
      toast.error(err.message || 'Failed to resolve dispute');
    } finally {
      setResolving(false);
    }
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit'
    });
  };

  if (!isConnected) {
    return (
      <div className="min-h-screen pt-24 flex items-center justify-center">
        <Card className="max-w-md w-full mx-4 bg-card border-border">
          <CardContent className="pt-6 text-center">
            <Shield className="w-12 h-12 mx-auto mb-4 text-muted-foreground" />
            <p className="text-muted-foreground">
              Please connect your wallet to access admin dashboard
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  if (user?.role !== 'admin') {
    return (
      <div className="min-h-screen pt-24 flex items-center justify-center">
        <Card className="max-w-md w-full mx-4 bg-card border-border">
          <CardContent className="pt-6 text-center">
            <Shield className="w-12 h-12 mx-auto mb-4 text-destructive" />
            <h3 className="text-xl font-medium mb-2">Access Denied</h3>
            <p className="text-muted-foreground">
              You don't have admin privileges
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  const openDisputes = disputes.filter(d => d.status === 'open');
  const resolvedDisputes = disputes.filter(d => d.status === 'resolved');

  return (
    <div className="min-h-screen pt-24 pb-16" data-testid="admin-dashboard-page">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <div className="flex items-center gap-3 mb-2">
            <Shield className="w-8 h-8 text-primary" />
            <h1 className="text-3xl font-bold">Admin Dashboard</h1>
          </div>
          <p className="text-muted-foreground">
            Manage disputes and monitor platform activity
          </p>
        </motion.div>

        {loading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="w-8 h-8 animate-spin text-primary" />
          </div>
        ) : (
          <>
            {/* Stats Cards */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
              className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8"
            >
              <Card className="bg-card border-border">
                <CardContent className="p-6">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-lg bg-primary/10 flex items-center justify-center">
                      <Users className="w-5 h-5 text-primary" />
                    </div>
                    <div>
                      <p className="text-2xl font-bold">{stats?.total_users || 0}</p>
                      <p className="text-sm text-muted-foreground">Total Users</p>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card className="bg-card border-border">
                <CardContent className="p-6">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-lg bg-green-500/10 flex items-center justify-center">
                      <Package className="w-5 h-5 text-green-400" />
                    </div>
                    <div>
                      <p className="text-2xl font-bold">{stats?.active_listings || 0}</p>
                      <p className="text-sm text-muted-foreground">Active Listings</p>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card className="bg-card border-border">
                <CardContent className="p-6">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-lg bg-blue-500/10 flex items-center justify-center">
                      <CheckCircle className="w-5 h-5 text-blue-400" />
                    </div>
                    <div>
                      <p className="text-2xl font-bold">{stats?.total_orders || 0}</p>
                      <p className="text-sm text-muted-foreground">Total Orders</p>
                    </div>
                  </div>
                </CardContent>
              </Card>

              <Card className="bg-card border-border">
                <CardContent className="p-6">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-lg bg-amber-500/10 flex items-center justify-center">
                      <AlertTriangle className="w-5 h-5 text-amber-400" />
                    </div>
                    <div>
                      <p className="text-2xl font-bold">{stats?.open_disputes || 0}</p>
                      <p className="text-sm text-muted-foreground">Open Disputes</p>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </motion.div>

            {/* Open Disputes */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
            >
              <Card className="bg-card border-border mb-8">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2">
                    <AlertTriangle className="w-5 h-5 text-amber-400" />
                    Open Disputes ({openDisputes.length})
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  {openDisputes.length > 0 ? (
                    <div className="space-y-4">
                      {openDisputes.map((dispute) => (
                        <div
                          key={dispute.id}
                          className="p-4 rounded-lg bg-white/5 border border-white/10 hover:border-primary/30 transition-colors"
                        >
                          <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4">
                            <div className="flex-1">
                              <div className="flex items-center gap-2 mb-2">
                                <Badge className="bg-amber-500/20 text-amber-400 border-0">
                                  Open
                                </Badge>
                                <span className="text-sm text-muted-foreground">
                                  {formatDate(dispute.created_at)}
                                </span>
                              </div>
                              <p className="text-sm mb-2">
                                <span className="text-muted-foreground">Order: </span>
                                <span className="font-mono">{dispute.order_id.slice(0, 12)}...</span>
                              </p>
                              <p className="text-sm">
                                <span className="text-muted-foreground">Reason: </span>
                                {dispute.reason}
                              </p>
                              {dispute.evidence && (
                                <p className="text-sm mt-1">
                                  <span className="text-muted-foreground">Evidence: </span>
                                  {dispute.evidence}
                                </p>
                              )}
                            </div>
                            <Button
                              onClick={() => {
                                setSelectedDispute(dispute);
                                setShowResolveModal(true);
                              }}
                              className="bg-primary hover:bg-primary/90"
                              data-testid={`resolve-dispute-${dispute.id}`}
                            >
                              Resolve
                              <ArrowRight className="w-4 h-4 ml-2" />
                            </Button>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="text-center py-8">
                      <CheckCircle className="w-12 h-12 mx-auto mb-4 text-green-400" />
                      <p className="text-muted-foreground">No open disputes</p>
                    </div>
                  )}
                </CardContent>
              </Card>
            </motion.div>

            {/* Resolved Disputes */}
            {resolvedDisputes.length > 0 && (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3 }}
              >
                <Card className="bg-card border-border">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <CheckCircle className="w-5 h-5 text-green-400" />
                      Resolved Disputes ({resolvedDisputes.length})
                    </CardTitle>
                  </CardHeader>
                  <CardContent>
                    <div className="space-y-4">
                      {resolvedDisputes.slice(0, 5).map((dispute) => (
                        <div
                          key={dispute.id}
                          className="p-4 rounded-lg bg-white/5 border border-white/10"
                        >
                          <div className="flex items-start justify-between gap-4">
                            <div>
                              <div className="flex items-center gap-2 mb-2">
                                <Badge 
                                  className={`border-0 ${
                                    dispute.admin_decision === 'buyer' 
                                      ? 'bg-green-500/20 text-green-400'
                                      : 'bg-blue-500/20 text-blue-400'
                                  }`}
                                >
                                  {dispute.admin_decision === 'buyer' ? 'Buyer Favored' : 'Seller Favored'}
                                </Badge>
                                <span className="text-sm text-muted-foreground">
                                  {formatDate(dispute.resolved_at)}
                                </span>
                              </div>
                              <p className="text-sm">
                                <span className="text-muted-foreground">Reason: </span>
                                {dispute.reason}
                              </p>
                              {dispute.admin_notes && (
                                <p className="text-sm mt-1">
                                  <span className="text-muted-foreground">Notes: </span>
                                  {dispute.admin_notes}
                                </p>
                              )}
                            </div>
                          </div>
                        </div>
                      ))}
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            )}
          </>
        )}
      </div>

      {/* Resolve Modal */}
      <Dialog open={showResolveModal} onOpenChange={setShowResolveModal}>
        <DialogContent className="bg-card border-border">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Shield className="w-5 h-5 text-primary" />
              Resolve Dispute
            </DialogTitle>
            <DialogDescription>
              Make a decision on this dispute case
            </DialogDescription>
          </DialogHeader>

          {selectedDispute && (
            <div className="space-y-4 pt-4">
              {/* Dispute Info */}
              <div className="p-4 rounded-lg bg-white/5 border border-white/10">
                <p className="text-sm mb-2">
                  <span className="text-muted-foreground">Reason: </span>
                  {selectedDispute.reason}
                </p>
                {selectedDispute.evidence && (
                  <p className="text-sm">
                    <span className="text-muted-foreground">Evidence: </span>
                    {selectedDispute.evidence}
                  </p>
                )}
              </div>

              {/* Decision Buttons */}
              <div className="space-y-2">
                <p className="text-sm font-medium">Decision</p>
                <div className="grid grid-cols-2 gap-3">
                  <Button
                    type="button"
                    variant={decision === 'buyer' ? 'default' : 'outline'}
                    onClick={() => setDecision('buyer')}
                    className={`h-auto py-4 flex flex-col gap-1 ${
                      decision === 'buyer' ? 'bg-green-600 hover:bg-green-700' : ''
                    }`}
                    data-testid="decision-buyer-btn"
                  >
                    <CheckCircle className="w-5 h-5" />
                    <span>Favor Buyer</span>
                    <span className="text-xs opacity-70">Refund funds</span>
                  </Button>
                  <Button
                    type="button"
                    variant={decision === 'seller' ? 'default' : 'outline'}
                    onClick={() => setDecision('seller')}
                    className={`h-auto py-4 flex flex-col gap-1 ${
                      decision === 'seller' ? 'bg-blue-600 hover:bg-blue-700' : ''
                    }`}
                    data-testid="decision-seller-btn"
                  >
                    <CheckCircle className="w-5 h-5" />
                    <span>Favor Seller</span>
                    <span className="text-xs opacity-70">Release funds</span>
                  </Button>
                </div>
              </div>

              {/* Notes */}
              <div className="space-y-2">
                <p className="text-sm font-medium">Resolution Notes (optional)</p>
                <Textarea
                  placeholder="Add notes about your decision..."
                  value={notes}
                  onChange={(e) => setNotes(e.target.value)}
                  rows={3}
                  className="bg-background border-border"
                  data-testid="resolution-notes-input"
                />
              </div>

              {/* Actions */}
              <div className="flex gap-3 pt-2">
                <Button
                  variant="outline"
                  onClick={() => {
                    setShowResolveModal(false);
                    setSelectedDispute(null);
                    setDecision('');
                    setNotes('');
                  }}
                  className="flex-1"
                >
                  Cancel
                </Button>
                <Button
                  onClick={handleResolve}
                  disabled={resolving || !decision}
                  className="flex-1 bg-primary hover:bg-primary/90"
                  data-testid="confirm-resolve-btn"
                >
                  {resolving ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Confirm Decision'}
                </Button>
              </div>
            </div>
          )}
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default AdminDashboardPage;
