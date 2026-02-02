import React from 'react';
import { Badge } from './ui/badge';
import { 
  Clock, 
  Lock, 
  CheckCircle, 
  XCircle, 
  AlertTriangle,
  Truck,
  Package,
  DollarSign
} from 'lucide-react';

const statusConfig = {
  pending_payment: {
    label: 'Awaiting Payment',
    color: 'bg-amber-500/20 text-amber-400 border-amber-500/30',
    icon: Clock,
    description: 'Buyer needs to complete payment'
  },
  paid: {
    label: 'Paid',
    color: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
    icon: DollarSign,
    description: 'Payment received, awaiting shipment'
  },
  shipped: {
    label: 'Shipped',
    color: 'bg-cyan-500/20 text-cyan-400 border-cyan-500/30',
    icon: Truck,
    description: 'Item has been shipped'
  },
  delivered: {
    label: 'Delivered',
    color: 'bg-purple-500/20 text-purple-400 border-purple-500/30',
    icon: Package,
    description: 'Item delivered, awaiting confirmation'
  },
  completed: {
    label: 'Completed',
    color: 'bg-green-500/20 text-green-400 border-green-500/30',
    icon: CheckCircle,
    description: 'Transaction completed successfully'
  },
  disputed: {
    label: 'Disputed',
    color: 'bg-red-500/20 text-red-400 border-red-500/30',
    icon: AlertTriangle,
    description: 'Under dispute review'
  },
  refunded: {
    label: 'Refunded',
    color: 'bg-gray-500/20 text-gray-400 border-gray-500/30',
    icon: XCircle,
    description: 'Funds returned to buyer'
  }
};

const escrowStatusConfig = {
  pending: {
    label: 'Pending',
    color: 'bg-amber-500/20 text-amber-400 border-amber-500/30',
    icon: Clock
  },
  locked: {
    label: 'Locked',
    color: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
    icon: Lock
  },
  released: {
    label: 'Released',
    color: 'bg-green-500/20 text-green-400 border-green-500/30',
    icon: CheckCircle
  },
  refunded: {
    label: 'Refunded',
    color: 'bg-gray-500/20 text-gray-400 border-gray-500/30',
    icon: XCircle
  }
};

export const OrderStatusBadge = ({ status }) => {
  const config = statusConfig[status] || statusConfig.pending_payment;
  const Icon = config.icon;

  return (
    <Badge 
      variant="outline" 
      className={`${config.color} gap-1.5 font-medium`}
      data-testid={`order-status-${status}`}
    >
      <Icon className="w-3 h-3" />
      {config.label}
    </Badge>
  );
};

export const EscrowStatusBadge = ({ status }) => {
  const config = escrowStatusConfig[status] || escrowStatusConfig.pending;
  const Icon = config.icon;

  return (
    <Badge 
      variant="outline" 
      className={`${config.color} gap-1.5 font-medium`}
      data-testid={`escrow-status-${status}`}
    >
      <Icon className="w-3 h-3" />
      Escrow: {config.label}
    </Badge>
  );
};

export const OrderStatusTimeline = ({ order }) => {
  const steps = [
    { key: 'pending_payment', label: 'Payment', icon: DollarSign },
    { key: 'paid', label: 'Confirmed', icon: CheckCircle },
    { key: 'shipped', label: 'Shipped', icon: Truck },
    { key: 'delivered', label: 'Delivered', icon: Package },
    { key: 'completed', label: 'Complete', icon: CheckCircle }
  ];

  const statusOrder = ['pending_payment', 'paid', 'shipped', 'delivered', 'completed'];
  const currentIndex = statusOrder.indexOf(order.order_status);

  return (
    <div className="w-full" data-testid="order-timeline">
      <div className="flex items-center justify-between relative">
        {/* Progress Line */}
        <div className="absolute top-4 left-0 right-0 h-0.5 bg-white/10">
          <div 
            className="h-full bg-primary transition-all duration-500"
            style={{ width: `${(currentIndex / (steps.length - 1)) * 100}%` }}
          />
        </div>

        {steps.map((step, index) => {
          const isCompleted = index <= currentIndex;
          const isCurrent = index === currentIndex;
          const Icon = step.icon;

          return (
            <div 
              key={step.key}
              className="relative flex flex-col items-center z-10"
            >
              <div 
                className={`w-8 h-8 rounded-full flex items-center justify-center transition-all duration-300 ${
                  isCompleted 
                    ? 'bg-primary text-white' 
                    : 'bg-white/10 text-muted-foreground'
                } ${isCurrent ? 'ring-2 ring-primary ring-offset-2 ring-offset-background' : ''}`}
              >
                <Icon className="w-4 h-4" />
              </div>
              <span className={`text-xs mt-2 ${isCompleted ? 'text-white' : 'text-muted-foreground'}`}>
                {step.label}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export const getStatusDescription = (status) => {
  return statusConfig[status]?.description || 'Status unknown';
};

export default { OrderStatusBadge, EscrowStatusBadge, OrderStatusTimeline };
