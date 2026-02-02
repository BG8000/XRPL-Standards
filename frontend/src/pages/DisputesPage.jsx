import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { api } from '../lib/api';
import { useWallet } from '../context/WalletContext';
import { motion } from 'framer-motion';
import { 
  AlertTriangle, 
  Loader2,
  Calendar,
  ExternalLink,
  CheckCircle,
  XCircle,
  Clock
} from 'lucide-react';

const DisputesPage = () => {
  const { isConnected } = useWallet();
  const [disputes, setDisputes] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (isConnected) {
      fetchDisputes();
    }
  }, [isConnected]);

  const fetchDisputes = async () => {
    setLoading(true);
    try {
      const data = await api.getMyDisputes();
      setDisputes(data);
    } catch (err) {
      console.error('Failed to fetch disputes:', err);
    } finally {
      setLoading(false);
    }
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric'
    });
  };

  const getStatusBadge = (status, decision) => {
    if (status === 'open') {
      return (
        <Badge className="bg-amber-500/20 text-amber-400 border-0 gap-1">
          <Clock className="w-3 h-3" />
          Under Review
        </Badge>
      );
    }
    if (status === 'resolved') {
      return decision === 'buyer' ? (
        <Badge className="bg-green-500/20 text-green-400 border-0 gap-1">
          <CheckCircle className="w-3 h-3" />
          Resolved - Refunded
        </Badge>
      ) : (
        <Badge className="bg-blue-500/20 text-blue-400 border-0 gap-1">
          <CheckCircle className="w-3 h-3" />
          Resolved - Released
        </Badge>
      );
    }
    return null;
  };

  if (!isConnected) {
    return (
      <div className="min-h-screen pt-24 flex items-center justify-center">
        <Card className="max-w-md w-full mx-4 bg-card border-border">
          <CardContent className="pt-6 text-center">
            <AlertTriangle className="w-12 h-12 mx-auto mb-4 text-muted-foreground" />
            <p className="text-muted-foreground mb-4">
              Please connect your wallet to view disputes
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen pt-24 pb-16" data-testid="disputes-page">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <h1 className="text-3xl font-bold mb-2">Disputes</h1>
          <p className="text-muted-foreground">
            Track your dispute cases and resolutions
          </p>
        </motion.div>

        {loading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="w-8 h-8 animate-spin text-primary" />
          </div>
        ) : disputes.length > 0 ? (
          <div className="space-y-4">
            {disputes.map((dispute, index) => (
              <motion.div
                key={dispute.id}
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.05 }}
              >
                <Card className="bg-card border-border">
                  <CardContent className="p-6">
                    <div className="flex flex-col sm:flex-row sm:items-start justify-between gap-4 mb-4">
                      <div>
                        <div className="flex items-center gap-2 mb-2">
                          <AlertTriangle className="w-5 h-5 text-destructive" />
                          <h3 className="font-medium">Dispute Case</h3>
                        </div>
                        <p className="text-sm text-muted-foreground font-mono">
                          Order: {dispute.order_id.slice(0, 8)}...
                        </p>
                      </div>
                      {getStatusBadge(dispute.status, dispute.admin_decision)}
                    </div>

                    <div className="p-4 rounded-lg bg-white/5 mb-4">
                      <p className="text-sm font-medium mb-1">Reason:</p>
                      <p className="text-muted-foreground">{dispute.reason}</p>
                      {dispute.evidence && (
                        <div className="mt-3 pt-3 border-t border-white/10">
                          <p className="text-sm font-medium mb-1">Evidence:</p>
                          <p className="text-sm text-muted-foreground">{dispute.evidence}</p>
                        </div>
                      )}
                    </div>

                    {dispute.status === 'resolved' && dispute.admin_notes && (
                      <div className="p-4 rounded-lg bg-primary/10 border border-primary/20 mb-4">
                        <p className="text-sm font-medium mb-1">Admin Decision:</p>
                        <p className="text-sm text-muted-foreground">{dispute.admin_notes}</p>
                      </div>
                    )}

                    <div className="flex items-center justify-between text-sm text-muted-foreground">
                      <div className="flex items-center gap-1">
                        <Calendar className="w-4 h-4" />
                        Opened: {formatDate(dispute.created_at)}
                      </div>
                      {dispute.resolved_at && (
                        <span>Resolved: {formatDate(dispute.resolved_at)}</span>
                      )}
                    </div>

                    <div className="mt-4 pt-4 border-t border-white/10">
                      <Link to={`/order/${dispute.order_id}`}>
                        <Button variant="outline" size="sm" className="gap-2">
                          View Order
                          <ExternalLink className="w-4 h-4" />
                        </Button>
                      </Link>
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            ))}
          </div>
        ) : (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="text-center py-20"
          >
            <div className="w-16 h-16 rounded-full bg-white/5 flex items-center justify-center mx-auto mb-4">
              <CheckCircle className="w-8 h-8 text-green-400" />
            </div>
            <h3 className="text-xl font-medium mb-2">No disputes</h3>
            <p className="text-muted-foreground">
              You haven't opened any disputes. That's great!
            </p>
          </motion.div>
        )}
      </div>
    </div>
  );
};

export default DisputesPage;
