import React, { useState, useEffect } from 'react';
import { Card, CardContent, CardHeader, CardTitle } from './ui/card';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Badge } from './ui/badge';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from './ui/select';
import { api } from '../lib/api';
import { toast } from 'sonner';
import { motion } from 'framer-motion';
import {
  Truck,
  Package,
  MapPin,
  Clock,
  CheckCircle,
  AlertCircle,
  ExternalLink,
  Loader2,
  RefreshCw
} from 'lucide-react';

// Shipping status colors
const statusColors = {
  pre_transit: 'bg-gray-500/20 text-gray-400',
  in_transit: 'bg-blue-500/20 text-blue-400',
  out_for_delivery: 'bg-amber-500/20 text-amber-400',
  delivered: 'bg-green-500/20 text-green-400',
  returned: 'bg-red-500/20 text-red-400',
  failure: 'bg-red-500/20 text-red-400',
  unknown: 'bg-gray-500/20 text-gray-400'
};

const statusIcons = {
  pre_transit: <Package className="w-4 h-4" />,
  in_transit: <Truck className="w-4 h-4" />,
  out_for_delivery: <Truck className="w-4 h-4" />,
  delivered: <CheckCircle className="w-4 h-4" />,
  returned: <AlertCircle className="w-4 h-4" />,
  failure: <AlertCircle className="w-4 h-4" />,
  unknown: <Package className="w-4 h-4" />
};

// Add Shipping Form Component
export const AddShippingForm = ({ orderId, onSuccess }) => {
  const [carriers, setCarriers] = useState([]);
  const [trackingNumber, setTrackingNumber] = useState('');
  const [selectedCarrier, setSelectedCarrier] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const loadCarriers = async () => {
      try {
        const data = await api.getShippingCarriers();
        setCarriers(data.carriers || []);
      } catch (err) {
        console.error('Failed to load carriers');
      } finally {
        setLoading(false);
      }
    };
    loadCarriers();
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!trackingNumber.trim()) {
      toast.error('Please enter a tracking number');
      return;
    }
    if (!selectedCarrier) {
      toast.error('Please select a carrier');
      return;
    }

    setIsSubmitting(true);
    try {
      await api.updateOrderShipping(orderId, trackingNumber, selectedCarrier);
      toast.success('Shipping information added successfully');
      onSuccess?.();
    } catch (err) {
      toast.error(err.message || 'Failed to add shipping info');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (loading) {
    return <div className="flex justify-center py-4"><Loader2 className="w-6 h-6 animate-spin" /></div>;
  }

  return (
    <form onSubmit={handleSubmit} className="space-y-4">
      <div className="space-y-2">
        <Label>Shipping Carrier</Label>
        <Select value={selectedCarrier} onValueChange={setSelectedCarrier}>
          <SelectTrigger data-testid="carrier-select">
            <SelectValue placeholder="Select carrier" />
          </SelectTrigger>
          <SelectContent>
            {carriers.map((carrier) => (
              <SelectItem key={carrier.code} value={carrier.code}>
                <span className="flex items-center gap-2">
                  <span>{carrier.icon}</span>
                  <span>{carrier.name}</span>
                </span>
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <div className="space-y-2">
        <Label htmlFor="tracking">Tracking Number</Label>
        <Input
          id="tracking"
          placeholder="Enter tracking number"
          value={trackingNumber}
          onChange={(e) => setTrackingNumber(e.target.value.toUpperCase())}
          data-testid="tracking-number-input"
        />
      </div>

      <Button 
        type="submit" 
        className="w-full" 
        disabled={isSubmitting}
        data-testid="submit-shipping-btn"
      >
        {isSubmitting ? (
          <><Loader2 className="w-4 h-4 mr-2 animate-spin" /> Adding...</>
        ) : (
          <><Truck className="w-4 h-4 mr-2" /> Add Tracking & Mark as Shipped</>
        )}
      </Button>
    </form>
  );
};

// Tracking Status Display Component
export const TrackingStatus = ({ orderId, initialData }) => {
  const [tracking, setTracking] = useState(initialData || null);
  const [loading, setLoading] = useState(!initialData);
  const [refreshing, setRefreshing] = useState(false);

  const fetchTracking = async () => {
    try {
      const data = await api.getOrderTracking(orderId);
      setTracking(data);
    } catch (err) {
      console.error('Failed to fetch tracking');
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  };

  useEffect(() => {
    if (!initialData) {
      fetchTracking();
    }
  }, [orderId]);

  const handleRefresh = () => {
    setRefreshing(true);
    fetchTracking();
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center py-8">
        <Loader2 className="w-6 h-6 animate-spin text-primary" />
      </div>
    );
  }

  if (!tracking?.has_tracking) {
    return (
      <div className="text-center py-6">
        <Package className="w-12 h-12 mx-auto text-muted-foreground mb-3" />
        <p className="text-muted-foreground">No tracking information available yet</p>
      </div>
    );
  }

  const status = tracking.status || 'unknown';
  const statusDetails = tracking.status_details || {};

  return (
    <div className="space-y-4">
      {/* Status Header */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Badge className={`${statusColors[status]} border-0 px-3 py-1`}>
            {statusIcons[status]}
            <span className="ml-2">{statusDetails.label || status}</span>
          </Badge>
          {tracking.carrier_name && (
            <span className="text-sm text-muted-foreground">via {tracking.carrier_name}</span>
          )}
        </div>
        <Button variant="ghost" size="sm" onClick={handleRefresh} disabled={refreshing}>
          <RefreshCw className={`w-4 h-4 ${refreshing ? 'animate-spin' : ''}`} />
        </Button>
      </div>

      {/* Tracking Number */}
      <div className="p-3 rounded-lg bg-white/5 border border-white/10">
        <div className="flex items-center justify-between">
          <div>
            <p className="text-xs text-muted-foreground">Tracking Number</p>
            <p className="font-mono font-medium">{tracking.tracking_number}</p>
          </div>
          {tracking.tracking_url && (
            <a
              href={tracking.tracking_url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-primary hover:underline flex items-center gap-1 text-sm"
            >
              Track on {tracking.carrier_name}
              <ExternalLink className="w-3 h-3" />
            </a>
          )}
        </div>
      </div>

      {/* Estimated Delivery */}
      {tracking.estimated_delivery && !tracking.is_delivered && (
        <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/20">
          <div className="flex items-center gap-2">
            <Clock className="w-4 h-4 text-amber-400" />
            <span className="text-sm">
              Estimated delivery: {new Date(tracking.estimated_delivery).toLocaleDateString()}
            </span>
          </div>
        </div>
      )}

      {/* Tracking Events Timeline */}
      {tracking.events && tracking.events.length > 0 && (
        <div className="space-y-1">
          <p className="text-sm font-medium text-muted-foreground mb-3">Tracking History</p>
          <div className="relative pl-4 border-l-2 border-white/10 space-y-4">
            {tracking.events.map((event, index) => (
              <motion.div
                key={index}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.1 }}
                className="relative"
              >
                <div className={`absolute -left-[21px] w-3 h-3 rounded-full ${
                  index === 0 ? 'bg-primary' : 'bg-white/20'
                }`} />
                <div className="pl-4">
                  <p className="font-medium text-sm">{event.description}</p>
                  <div className="flex items-center gap-2 text-xs text-muted-foreground">
                    {event.location && (
                      <span className="flex items-center gap-1">
                        <MapPin className="w-3 h-3" />
                        {event.location}
                      </span>
                    )}
                    <span>
                      {new Date(event.timestamp).toLocaleString()}
                    </span>
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      )}

      {/* Last Updated */}
      <p className="text-xs text-muted-foreground text-right">
        Last updated: {new Date(tracking.last_updated).toLocaleString()}
      </p>
    </div>
  );
};

// Main Shipping Card Component
const ShippingTracker = ({ order, isSeller, onUpdate }) => {
  const hasTracking = order?.tracking_number;

  return (
    <Card className="bg-card border-border">
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-lg">
          <Truck className="w-5 h-5 text-primary" />
          Shipping & Tracking
        </CardTitle>
      </CardHeader>
      <CardContent>
        {hasTracking ? (
          <TrackingStatus orderId={order.id} />
        ) : isSeller && order?.order_status === 'paid' ? (
          <AddShippingForm orderId={order.id} onSuccess={onUpdate} />
        ) : (
          <div className="text-center py-6">
            <Package className="w-12 h-12 mx-auto text-muted-foreground mb-3" />
            <p className="text-muted-foreground">
              {isSeller ? 'Add tracking information to mark this order as shipped' : 'Waiting for seller to ship'}
            </p>
          </div>
        )}
      </CardContent>
    </Card>
  );
};

export default ShippingTracker;
