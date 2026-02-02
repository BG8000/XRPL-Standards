import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Button } from '../components/ui/button';
import { Card, CardContent } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '../components/ui/tabs';
import { OrderStatusBadge, EscrowStatusBadge } from '../components/EscrowStatus';
import { api } from '../lib/api';
import { useWallet } from '../context/WalletContext';
import { motion } from 'framer-motion';
import { 
  ShoppingBag, 
  Package, 
  ArrowRight, 
  Loader2,
  Calendar,
  ExternalLink
} from 'lucide-react';

const MyOrdersPage = () => {
  const navigate = useNavigate();
  const { isConnected } = useWallet();
  const [orders, setOrders] = useState([]);
  const [sales, setSales] = useState([]);
  const [loading, setLoading] = useState(true);
  const [activeTab, setActiveTab] = useState('purchases');

  useEffect(() => {
    if (isConnected) {
      fetchData();
    }
  }, [isConnected]);

  const fetchData = async () => {
    setLoading(true);
    try {
      const [ordersData, salesData] = await Promise.all([
        api.getMyOrders(),
        api.getMySales()
      ]);
      setOrders(ordersData);
      setSales(salesData);
    } catch (err) {
      console.error('Failed to fetch orders:', err);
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

  const defaultImage = 'https://images.unsplash.com/photo-1707849401033-3fe7fdd26e75?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2Njl8MHwxfHNlYXJjaHwxfHx2aW50YWdlJTIwY2FtZXJhJTIwcHJvZHVjdHxlbnwwfHx8fDE3Njk5OTc2NDR8MA&ixlib=rb-4.1.0&q=85';

  if (!isConnected) {
    return (
      <div className="min-h-screen pt-24 flex items-center justify-center">
        <Card className="max-w-md w-full mx-4 bg-card border-border">
          <CardContent className="pt-6 text-center">
            <ShoppingBag className="w-12 h-12 mx-auto mb-4 text-muted-foreground" />
            <p className="text-muted-foreground mb-4">
              Please connect your wallet to view orders
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  const OrderCard = ({ order, isSeller = false }) => (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
    >
      <Link to={`/order/${order.id}`}>
        <Card className="bg-card border-border hover:border-primary/50 transition-colors card-hover">
          <CardContent className="p-4">
            <div className="flex gap-4">
              {/* Image */}
              <div className="w-20 h-20 rounded-lg overflow-hidden bg-white/5 flex-shrink-0">
                <img
                  src={order.listing_image || defaultImage}
                  alt={order.listing_title}
                  className="w-full h-full object-cover"
                  onError={(e) => { e.target.src = defaultImage; }}
                />
              </div>

              {/* Details */}
              <div className="flex-1 min-w-0">
                <div className="flex items-start justify-between gap-2 mb-2">
                  <h3 className="font-medium line-clamp-1">{order.listing_title}</h3>
                  <ArrowRight className="w-4 h-4 text-muted-foreground flex-shrink-0" />
                </div>

                <div className="flex flex-wrap gap-2 mb-2">
                  <OrderStatusBadge status={order.order_status} />
                  <EscrowStatusBadge status={order.escrow_status} />
                </div>

                <div className="flex items-center justify-between text-sm">
                  <div className="flex items-center gap-1 text-muted-foreground">
                    <Calendar className="w-3 h-3" />
                    {formatDate(order.created_at)}
                  </div>
                  <div className="font-medium">
                    {order.price_xrp} <span className="text-accent font-mono">XRP</span>
                  </div>
                </div>

                {isSeller && (
                  <p className="text-xs text-muted-foreground mt-2">
                    Buyer: {order.buyer_address?.slice(0, 8)}...
                  </p>
                )}
              </div>
            </div>
          </CardContent>
        </Card>
      </Link>
    </motion.div>
  );

  const EmptyState = ({ title, description, action }) => (
    <div className="text-center py-12">
      <div className="w-16 h-16 rounded-full bg-white/5 flex items-center justify-center mx-auto mb-4">
        <ShoppingBag className="w-8 h-8 text-muted-foreground" />
      </div>
      <h3 className="text-lg font-medium mb-2">{title}</h3>
      <p className="text-muted-foreground mb-6">{description}</p>
      {action}
    </div>
  );

  return (
    <div className="min-h-screen pt-24 pb-16" data-testid="my-orders-page">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <h1 className="text-3xl font-bold mb-2">My Orders</h1>
          <p className="text-muted-foreground">
            Track your purchases and sales
          </p>
        </motion.div>

        {/* Tabs */}
        <Tabs value={activeTab} onValueChange={setActiveTab}>
          <TabsList className="grid w-full grid-cols-2 mb-6">
            <TabsTrigger value="purchases" className="gap-2" data-testid="purchases-tab">
              <ShoppingBag className="w-4 h-4" />
              Purchases ({orders.length})
            </TabsTrigger>
            <TabsTrigger value="sales" className="gap-2" data-testid="sales-tab">
              <Package className="w-4 h-4" />
              Sales ({sales.length})
            </TabsTrigger>
          </TabsList>

          {loading ? (
            <div className="flex items-center justify-center py-20">
              <Loader2 className="w-8 h-8 animate-spin text-primary" />
            </div>
          ) : (
            <>
              <TabsContent value="purchases" className="space-y-4">
                {orders.length > 0 ? (
                  orders.map((order) => (
                    <OrderCard key={order.id} order={order} />
                  ))
                ) : (
                  <EmptyState
                    title="No purchases yet"
                    description="Items you buy will appear here"
                    action={
                      <Link to="/marketplace">
                        <Button className="bg-primary hover:bg-primary/90">
                          Browse Marketplace
                        </Button>
                      </Link>
                    }
                  />
                )}
              </TabsContent>

              <TabsContent value="sales" className="space-y-4">
                {sales.length > 0 ? (
                  sales.map((order) => (
                    <OrderCard key={order.id} order={order} isSeller />
                  ))
                ) : (
                  <EmptyState
                    title="No sales yet"
                    description="Items you sell will appear here"
                    action={
                      <Link to="/create-listing">
                        <Button className="bg-primary hover:bg-primary/90">
                          Create Listing
                        </Button>
                      </Link>
                    }
                  />
                )}
              </TabsContent>
            </>
          )}
        </Tabs>
      </div>
    </div>
  );
};

export default MyOrdersPage;
