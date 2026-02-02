import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Button } from '../components/ui/button';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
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
import { OrderStatusBadge, EscrowStatusBadge, OrderStatusTimeline } from '../components/EscrowStatus';
import ShippingTracker from '../components/ShippingTracker';
import { api } from '../lib/api';
import { useWallet } from '../context/WalletContext';
import { toast } from 'sonner';
import { motion } from 'framer-motion';
import {
  ArrowLeft,
  Package,
  Truck,
  CheckCircle,
  AlertTriangle,
  User,
  MapPin,
  Loader2,
  ExternalLink,
  Copy
} from 'lucide-react';

const OrderDetailPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const { user } = useWallet();
  
  const [order, setOrder] = useState(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);
  
  // Modals
  const [showShipModal, setShowShipModal] = useState(false);
  const [showDisputeModal, setShowDisputeModal] = useState(false);
  const [trackingNumber, setTrackingNumber] = useState('');
  const [disputeReason, setDisputeReason] = useState('');
  const [disputeEvidence, setDisputeEvidence] = useState('');

  useEffect(() => {
    fetchOrder();
  }, [id]);

  const fetchOrder = async () => {
    try {
      const data = await api.getOrder(id);
      setOrder(data);
    } catch (err) {
      toast.error('Order not found');
      navigate('/my-orders');
    } finally {
      setLoading(false);
    }
  };

  const isBuyer = user?.id === order?.buyer_id;
  const isSeller = user?.id === order?.seller_id;

  const handleMarkShipped = async () => {
    if (!trackingNumber.trim()) {
      toast.error('Please enter a tracking number');
      return;
    }

    setActionLoading(true);
    try {
      await api.updateOrderStatus(order.id, 'shipped', trackingNumber);
      toast.success('Order marked as shipped');
      setShowShipModal(false);
      fetchOrder();
    } catch (err) {
      toast.error(err.message || 'Failed to update order');
    } finally {
      setActionLoading(false);
    }
  };

  const handleConfirmDelivery = async () => {
    setActionLoading(true);
    try {
      await api.releaseEscrow(order.id);
      toast.success('Delivery confirmed! Funds released to seller.');
      fetchOrder();
    } catch (err) {
      toast.error(err.message || 'Failed to confirm delivery');
    } finally {
      setActionLoading(false);
    }
  };

  const handleOpenDispute = async () => {
    if (!disputeReason.trim()) {
      toast.error('Please provide a reason');
      return;
    }

    setActionLoading(true);
    try {
      await api.createDispute(order.id, disputeReason, disputeEvidence);
      toast.success('Dispute opened successfully');
      setShowDisputeModal(false);
      fetchOrder();
    } catch (err) {
      toast.error(err.message || 'Failed to open dispute');
    } finally {
      setActionLoading(false);
    }
  };

  const copyToClipboard = (text) => {
    navigator.clipboard.writeText(text);
    toast.success('Copied to clipboard');
  };

  const defaultImage = 'https://images.unsplash.com/photo-1707849401033-3fe7fdd26e75?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2Njl8MHwxfHNlYXJjaHwxfHx2aW50YWdlJTIwY2FtZXJhJTIwcHJvZHVjdHxlbnwwfHx8fDE3Njk5OTc2NDR8MA&ixlib=rb-4.1.0&q=85';

  if (loading) {
    return (
      <div className="min-h-screen pt-24 flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  if (!order) return null;

  return (
    <div className="min-h-screen pt-24 pb-16" data-testid="order-detail-page">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <Button
            variant="ghost"
            onClick={() => navigate('/my-orders')}
            className="gap-2 text-muted-foreground hover:text-white mb-4"
          >
            <ArrowLeft className="w-4 h-4" />
            Back to Orders
          </Button>
          
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <h1 className="text-2xl font-bold mb-2">Order Details</h1>
              <p className="text-sm text-muted-foreground font-mono">
                ID: {order.id}
              </p>
            </div>
            <div className="flex gap-2">
              <OrderStatusBadge status={order.order_status} />
              <EscrowStatusBadge status={order.escrow_status} />
            </div>
          </div>
        </motion.div>

        <div className="space-y-6">
          {/* Status Timeline */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
          >
            <Card className="bg-card border-border">
              <CardHeader>
                <CardTitle className="text-lg">Order Progress</CardTitle>
              </CardHeader>
              <CardContent>
                <OrderStatusTimeline order={order} />
              </CardContent>
            </Card>
          </motion.div>

          {/* Item Details */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
          >
            <Card className="bg-card border-border">
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-lg">
                  <Package className="w-5 h-5 text-primary" />
                  Item
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="flex gap-4">
                  <div className="w-24 h-24 rounded-lg overflow-hidden bg-white/5">
                    <img
                      src={order.listing_image || defaultImage}
                      alt={order.listing_title}
                      className="w-full h-full object-cover"
                      onError={(e) => { e.target.src = defaultImage; }}
                    />
                  </div>
                  <div className="flex-1">
                    <h3 className="font-medium text-lg mb-2">{order.listing_title}</h3>
                    <p className="text-2xl font-bold">
                      {order.price_xrp} <span className="text-accent font-mono text-base">XRP</span>
                    </p>
                    {/* Fee Breakdown */}
                    {order.platform_fee_xrp !== undefined && (
                      <div className="mt-3 pt-3 border-t border-white/10 space-y-1 text-sm">
                        <div className="flex justify-between text-muted-foreground">
                          <span>Platform Fee ({order.platform_fee_percent || 2.5}%)</span>
                          <span className="text-amber-400">{order.platform_fee_xrp?.toFixed(4)} XRP</span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-muted-foreground">Seller Receives</span>
                          <span className="text-green-400">{order.seller_receives_xrp?.toFixed(4)} XRP</span>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </CardContent>
            </Card>
          </motion.div>

          {/* Parties */}
          <div className="grid md:grid-cols-2 gap-6">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
            >
              <Card className="bg-card border-border">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-lg">
                    <User className="w-5 h-5 text-primary" />
                    {isBuyer ? 'Seller' : 'Buyer'}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-full bg-white/10 flex items-center justify-center">
                      <User className="w-5 h-5 text-muted-foreground" />
                    </div>
                    <div className="flex-1">
                      <p className="font-medium">
                        {isBuyer ? 'Seller' : 'Buyer'}
                      </p>
                      <div className="flex items-center gap-2">
                        <p className="text-sm text-muted-foreground font-mono truncate">
                          {isBuyer 
                            ? `${order.seller_address?.slice(0, 10)}...` 
                            : `${order.buyer_address?.slice(0, 10)}...`
                          }
                        </p>
                        <Button
                          variant="ghost"
                          size="icon"
                          className="w-6 h-6"
                          onClick={() => copyToClipboard(isBuyer ? order.seller_address : order.buyer_address)}
                        >
                          <Copy className="w-3 h-3" />
                        </Button>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.4 }}
            >
              <Card className="bg-card border-border">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-lg">
                    <MapPin className="w-5 h-5 text-primary" />
                    Shipping Address
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-muted-foreground whitespace-pre-line">
                    {order.shipping_address}
                  </p>
                </CardContent>
              </Card>
            </motion.div>
          </div>

          {/* Tracking */}
          {order.tracking_number && (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.5 }}
            >
              <Card className="bg-card border-border">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-lg">
                    <Truck className="w-5 h-5 text-primary" />
                    Tracking Information
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="flex items-center gap-3">
                    <p className="font-mono">{order.tracking_number}</p>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => copyToClipboard(order.tracking_number)}
                    >
                      <Copy className="w-4 h-4" />
                    </Button>
                  </div>
                </CardContent>
              </Card>
            </motion.div>
          )}

          {/* Actions */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.6 }}
            className="flex flex-wrap gap-3"
          >
            {/* Seller Actions */}
            {isSeller && order.order_status === 'paid' && (
              <Button
                onClick={() => setShowShipModal(true)}
                className="gap-2 bg-primary hover:bg-primary/90"
                data-testid="mark-shipped-btn"
              >
                <Truck className="w-4 h-4" />
                Mark as Shipped
              </Button>
            )}

            {/* Buyer Actions */}
            {isBuyer && order.order_status === 'shipped' && (
              <>
                <Button
                  onClick={handleConfirmDelivery}
                  disabled={actionLoading}
                  className="gap-2 bg-green-600 hover:bg-green-700"
                  data-testid="confirm-delivery-btn"
                >
                  {actionLoading ? (
                    <Loader2 className="w-4 h-4 animate-spin" />
                  ) : (
                    <CheckCircle className="w-4 h-4" />
                  )}
                  Confirm Delivery
                </Button>
                
                <Button
                  onClick={() => setShowDisputeModal(true)}
                  variant="outline"
                  className="gap-2 border-destructive text-destructive hover:bg-destructive/10"
                  data-testid="open-dispute-btn"
                >
                  <AlertTriangle className="w-4 h-4" />
                  Open Dispute
                </Button>
              </>
            )}

            {isBuyer && order.order_status === 'delivered' && order.escrow_status === 'locked' && (
              <Button
                onClick={handleConfirmDelivery}
                disabled={actionLoading}
                className="gap-2 bg-green-600 hover:bg-green-700"
              >
                {actionLoading ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <CheckCircle className="w-4 h-4" />
                )}
                Release Funds to Seller
              </Button>
            )}
          </motion.div>
        </div>
      </div>

      {/* Ship Modal */}
      <Dialog open={showShipModal} onOpenChange={setShowShipModal}>
        <DialogContent className="bg-card border-border">
          <DialogHeader>
            <DialogTitle>Mark Order as Shipped</DialogTitle>
            <DialogDescription>
              Enter the tracking number for this shipment
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 pt-4">
            <div className="space-y-2">
              <Label>Tracking Number</Label>
              <Input
                placeholder="e.g., 1Z999AA10123456784"
                value={trackingNumber}
                onChange={(e) => setTrackingNumber(e.target.value)}
                className="bg-background border-border"
                data-testid="tracking-number-input"
              />
            </div>
            <div className="flex gap-3">
              <Button
                variant="outline"
                onClick={() => setShowShipModal(false)}
                className="flex-1"
              >
                Cancel
              </Button>
              <Button
                onClick={handleMarkShipped}
                disabled={actionLoading}
                className="flex-1 bg-primary hover:bg-primary/90"
                data-testid="confirm-ship-btn"
              >
                {actionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Confirm'}
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* Dispute Modal */}
      <Dialog open={showDisputeModal} onOpenChange={setShowDisputeModal}>
        <DialogContent className="bg-card border-border">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <AlertTriangle className="w-5 h-5 text-destructive" />
              Open Dispute
            </DialogTitle>
            <DialogDescription>
              Explain the issue with your order. An admin will review your case.
            </DialogDescription>
          </DialogHeader>
          <div className="space-y-4 pt-4">
            <div className="space-y-2">
              <Label>Reason for Dispute *</Label>
              <Textarea
                placeholder="Describe the issue..."
                value={disputeReason}
                onChange={(e) => setDisputeReason(e.target.value)}
                rows={3}
                className="bg-background border-border"
                data-testid="dispute-reason-input"
              />
            </div>
            <div className="space-y-2">
              <Label>Evidence (optional)</Label>
              <Textarea
                placeholder="Add any links or additional information..."
                value={disputeEvidence}
                onChange={(e) => setDisputeEvidence(e.target.value)}
                rows={2}
                className="bg-background border-border"
              />
            </div>
            <div className="flex gap-3">
              <Button
                variant="outline"
                onClick={() => setShowDisputeModal(false)}
                className="flex-1"
              >
                Cancel
              </Button>
              <Button
                onClick={handleOpenDispute}
                disabled={actionLoading}
                className="flex-1 bg-destructive hover:bg-destructive/90"
                data-testid="submit-dispute-btn"
              >
                {actionLoading ? <Loader2 className="w-4 h-4 animate-spin" /> : 'Submit Dispute'}
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default OrderDetailPage;
