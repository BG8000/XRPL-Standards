import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate, Link, useLocation } from 'react-router-dom';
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
import { toast } from 'sonner';
import { motion } from 'framer-motion';
import {
  ArrowLeft,
  Shield,
  Truck,
  User,
  Star,
  ChevronLeft,
  ChevronRight,
  Lock,
  ShoppingCart,
  Loader2,
  MapPin,
  ExternalLink,
  Zap,
  Gavel,
  Clock,
  TrendingUp,
  History,
  AlertCircle,
  Unlock
} from 'lucide-react';

const ListingDetailPage = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const { isConnected, user, getSeed, refreshBalance } = useWallet();
  
  const [listing, setListing] = useState(null);
  const [loading, setLoading] = useState(true);
  const [currentImageIndex, setCurrentImageIndex] = useState(0);
  const [showPurchaseModal, setShowPurchaseModal] = useState(false);
  const [shippingAddress, setShippingAddress] = useState('');
  const [isPurchasing, setIsPurchasing] = useState(false);
  const [useRealEscrow, setUseRealEscrow] = useState(true);
  
  // Auction state
  const [bids, setBids] = useState([]);
  const [bidAmount, setBidAmount] = useState('');
  const [isPlacingBid, setIsPlacingBid] = useState(false);
  const [timeLeft, setTimeLeft] = useState(null);
  const [showBidModal, setShowBidModal] = useState(false);
  
  // Bond state
  const [isPayingBond, setIsPayingBond] = useState(false);
  const [showBondModal, setShowBondModal] = useState(false);
  
  // Platform config (fees)
  const [platformConfig, setPlatformConfig] = useState({ platform_fee_percent: 2.5 });

  const fetchListing = useCallback(async () => {
    try {
      const [data, config] = await Promise.all([
        api.getListing(id),
        api.getPlatformConfig().catch(() => ({ platform_fee_percent: 2.5 }))
      ]);
      setListing(data);
      setPlatformConfig(config);
      
      // Fetch bids if auction
      if (data.listing_type === 'auction') {
        const bidsData = await api.getListingBids(id);
        setBids(bidsData);
      }
      
      // Show bond payment modal if redirected from create listing
      if (location.state?.showBondPayment && data.status === 'pending_bond') {
        setShowBondModal(true);
      }
    } catch (err) {
      toast.error('Listing not found');
      navigate('/marketplace');
    } finally {
      setLoading(false);
    }
  }, [id, navigate, location.state]);

  useEffect(() => {
    fetchListing();
  }, [fetchListing]);

  // Handle bond payment
  const handlePayBond = async () => {
    setIsPayingBond(true);
    try {
      const result = await api.payListingBond(listing.id);
      toast.success(result.message);
      setShowBondModal(false);
      await fetchListing(); // Refresh listing to show active status
    } catch (err) {
      toast.error(err.message || 'Failed to pay bond');
    } finally {
      setIsPayingBond(false);
    }
  };

  // Countdown timer for auctions
  useEffect(() => {
    if (!listing || listing.listing_type !== 'auction' || !listing.auction_end_time) return;
    
    const calculateTimeLeft = () => {
      const endTime = new Date(listing.auction_end_time).getTime();
      const now = Date.now();
      const diff = endTime - now;
      
      if (diff <= 0) {
        return { ended: true };
      }
      
      const days = Math.floor(diff / (1000 * 60 * 60 * 24));
      const hours = Math.floor((diff % (1000 * 60 * 60 * 24)) / (1000 * 60 * 60));
      const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
      const seconds = Math.floor((diff % (1000 * 60)) / 1000);
      
      return { days, hours, minutes, seconds, ended: false };
    };
    
    setTimeLeft(calculateTimeLeft());
    const timer = setInterval(() => {
      setTimeLeft(calculateTimeLeft());
    }, 1000);
    
    return () => clearInterval(timer);
  }, [listing]);

  const getMinBidAmount = () => {
    if (!listing) return 0;
    if (listing.current_bid) {
      return listing.current_bid + (listing.bid_increment || 1);
    }
    return listing.starting_price || listing.price_xrp;
  };

  const handlePlaceBid = async () => {
    const amount = parseFloat(bidAmount);
    const minBid = getMinBidAmount();
    
    if (isNaN(amount) || amount < minBid) {
      toast.error(`Bid must be at least ${minBid} XRP`);
      return;
    }
    
    setIsPlacingBid(true);
    try {
      await api.placeBid(listing.id, amount);
      toast.success('Bid placed successfully!');
      setBidAmount('');
      setShowBidModal(false);
      // Refresh listing and bids
      await fetchListing();
    } catch (err) {
      toast.error(err.message || 'Failed to place bid');
    } finally {
      setIsPlacingBid(false);
    }
  };

  const handleEndAuction = async () => {
    try {
      const result = await api.endAuction(listing.id);
      if (result.winner) {
        toast.success(`Auction ended! Winner: ${result.winner.address.slice(0, 8)}... with ${result.winner.winning_bid} XRP`);
      } else {
        toast.info(result.message || 'Auction ended with no winner');
      }
      await fetchListing();
    } catch (err) {
      toast.error(err.message || 'Failed to end auction');
    }
  };

  const handlePurchase = async () => {
    if (!shippingAddress.trim()) {
      toast.error('Please enter a shipping address');
      return;
    }

    setIsPurchasing(true);
    try {
      // Create order first
      const order = await api.createOrder(listing.id, shippingAddress);
      
      const buyerSeed = getSeed();
      
      if (useRealEscrow && buyerSeed) {
        // Create real XRPL escrow
        try {
          const escrowResult = await api.createXRPLEscrow(order.id, buyerSeed);
          toast.success(
            <div>
              <p className="font-medium">Escrow created on XRPL!</p>
              <a 
                href={escrowResult.escrow.explorer_url} 
                target="_blank" 
                rel="noopener noreferrer"
                className="text-xs text-primary underline"
              >
                View on Explorer →
              </a>
            </div>
          );
          await refreshBalance();
        } catch (escrowErr) {
          console.error('Real escrow failed, using mock:', escrowErr);
          // Fallback to mock escrow
          await api.createEscrow(order.id);
          toast.success('Order placed! (Mock escrow - real escrow requires funded wallet)');
        }
      } else {
        // Use mock escrow if no seed available
        await api.createEscrow(order.id);
        toast.success('Order placed successfully!');
      }
      
      setShowPurchaseModal(false);
      navigate('/order/' + order.id);
    } catch (err) {
      toast.error(err.message || 'Failed to create order');
    } finally {
      setIsPurchasing(false);
    }
  };

  const nextImage = () => {
    if (listing?.images?.length > 1) {
      setCurrentImageIndex((prev) => (prev + 1) % listing.images.length);
    }
  };

  const prevImage = () => {
    if (listing?.images?.length > 1) {
      setCurrentImageIndex((prev) => (prev - 1 + listing.images.length) % listing.images.length);
    }
  };

  const defaultImage = 'https://images.unsplash.com/photo-1707849401033-3fe7fdd26e75?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2Njl8MHwxfHNlYXJjaHwxfHx2aW50YWdlJTIwY2FtZXJhJTIwcHJvZHVjdHxlbnwwfHx8fDE3Njk5OTc2NDR8MA&ixlib=rb-4.1.0&q=85';

  if (loading) {
    return (
      <div className="min-h-screen pt-24 flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  if (!listing) {
    return null;
  }

  const isOwner = user?.id === listing.seller_id;
  const images = listing.images?.length > 0 ? listing.images : [defaultImage];

  return (
    <div className="min-h-screen pt-24 pb-16" data-testid="listing-detail-page">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Back Button */}
        <motion.div
          initial={{ opacity: 0, x: -20 }}
          animate={{ opacity: 1, x: 0 }}
          className="mb-6"
        >
          <Button
            variant="ghost"
            onClick={() => navigate(-1)}
            className="gap-2 text-muted-foreground hover:text-white"
            data-testid="back-btn"
          >
            <ArrowLeft className="w-4 h-4" />
            Back
          </Button>
        </motion.div>

        <div className="grid lg:grid-cols-2 gap-12">
          {/* Image Gallery */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="space-y-4"
          >
            <div className="relative aspect-square rounded-2xl overflow-hidden bg-card border border-border">
              <img
                src={images[currentImageIndex]}
                alt={listing.title}
                className="w-full h-full object-cover"
                onError={(e) => { e.target.src = defaultImage; }}
              />
              
              {images.length > 1 && (
                <>
                  <button
                    onClick={prevImage}
                    className="absolute left-4 top-1/2 -translate-y-1/2 w-10 h-10 rounded-full bg-black/60 backdrop-blur-sm flex items-center justify-center hover:bg-black/80 transition-colors"
                    data-testid="prev-image-btn"
                  >
                    <ChevronLeft className="w-5 h-5" />
                  </button>
                  <button
                    onClick={nextImage}
                    className="absolute right-4 top-1/2 -translate-y-1/2 w-10 h-10 rounded-full bg-black/60 backdrop-blur-sm flex items-center justify-center hover:bg-black/80 transition-colors"
                    data-testid="next-image-btn"
                  >
                    <ChevronRight className="w-5 h-5" />
                  </button>
                </>
              )}

              {/* Badges */}
              <div className="absolute top-4 left-4 flex gap-2">
                <Badge variant="secondary" className="bg-black/60 backdrop-blur-sm border-0">
                  {listing.category}
                </Badge>
              </div>
              <div className="absolute top-4 right-4">
                <Badge 
                  className={`border-0 backdrop-blur-sm ${
                    listing.condition === 'new' 
                      ? 'bg-green-500/20 text-green-400' 
                      : 'bg-amber-500/20 text-amber-400'
                  }`}
                >
                  {listing.condition}
                </Badge>
              </div>
            </div>

            {/* Thumbnail Strip */}
            {images.length > 1 && (
              <div className="flex gap-2 overflow-x-auto pb-2">
                {images.map((img, index) => (
                  <button
                    key={index}
                    onClick={() => setCurrentImageIndex(index)}
                    className={`flex-shrink-0 w-20 h-20 rounded-lg overflow-hidden border-2 transition-colors ${
                      index === currentImageIndex 
                        ? 'border-primary' 
                        : 'border-transparent hover:border-white/20'
                    }`}
                  >
                    <img
                      src={img}
                      alt={`${listing.title} ${index + 1}`}
                      className="w-full h-full object-cover"
                      onError={(e) => { e.target.src = defaultImage; }}
                    />
                  </button>
                ))}
              </div>
            )}
          </motion.div>

          {/* Details */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
            className="space-y-6"
          >
            <div>
              {/* Listing Type Badge */}
              {listing.listing_type === 'auction' && (
                <Badge className="mb-3 bg-amber-500/20 text-amber-400 border-0">
                  <Gavel className="w-3 h-3 mr-1" />
                  Auction
                </Badge>
              )}
              
              <h1 className="text-3xl font-bold mb-4" data-testid="listing-title">
                {listing.title}
              </h1>
              
              {/* Price - Fixed Price */}
              {listing.listing_type !== 'auction' && (
                <div className="flex items-baseline gap-2 mb-6">
                  <span className="text-4xl font-bold" data-testid="listing-price">
                    {listing.price_xrp}
                  </span>
                  <span className="text-xl text-accent font-mono">XRP</span>
                </div>
              )}
              
              {/* Auction Info */}
              {listing.listing_type === 'auction' && (
                <div className="space-y-4 mb-6">
                  {/* Current Bid / Starting Price */}
                  <div className="p-4 rounded-lg bg-gradient-to-r from-amber-500/10 to-orange-500/10 border border-amber-500/20">
                    <div className="flex items-center justify-between">
                      <div>
                        <p className="text-sm text-muted-foreground">
                          {listing.current_bid ? 'Current Bid' : 'Starting Price'}
                        </p>
                        <div className="flex items-baseline gap-2">
                          <span className="text-4xl font-bold text-amber-400" data-testid="listing-price">
                            {listing.current_bid || listing.starting_price || listing.price_xrp}
                          </span>
                          <span className="text-xl text-accent font-mono">XRP</span>
                        </div>
                        {listing.total_bids > 0 && (
                          <p className="text-sm text-muted-foreground mt-1">
                            {listing.total_bids} bid{listing.total_bids !== 1 ? 's' : ''}
                          </p>
                        )}
                      </div>
                      <div className="text-right">
                        <TrendingUp className="w-8 h-8 text-amber-400" />
                      </div>
                    </div>
                  </div>
                  
                  {/* Countdown Timer */}
                  {timeLeft && !timeLeft.ended && (
                    <div className="p-4 rounded-lg bg-card border border-border">
                      <div className="flex items-center gap-2 mb-2">
                        <Clock className="w-4 h-4 text-primary" />
                        <span className="text-sm text-muted-foreground">Time Remaining</span>
                      </div>
                      <div className="grid grid-cols-4 gap-2 text-center" data-testid="auction-countdown">
                        <div className="p-2 rounded bg-white/5">
                          <span className="text-2xl font-bold">{timeLeft.days}</span>
                          <p className="text-xs text-muted-foreground">Days</p>
                        </div>
                        <div className="p-2 rounded bg-white/5">
                          <span className="text-2xl font-bold">{timeLeft.hours}</span>
                          <p className="text-xs text-muted-foreground">Hours</p>
                        </div>
                        <div className="p-2 rounded bg-white/5">
                          <span className="text-2xl font-bold">{timeLeft.minutes}</span>
                          <p className="text-xs text-muted-foreground">Min</p>
                        </div>
                        <div className="p-2 rounded bg-white/5">
                          <span className="text-2xl font-bold">{timeLeft.seconds}</span>
                          <p className="text-xs text-muted-foreground">Sec</p>
                        </div>
                      </div>
                    </div>
                  )}
                  
                  {/* Auction Ended */}
                  {timeLeft?.ended && (
                    <div className="p-4 rounded-lg bg-red-500/10 border border-red-500/20">
                      <div className="flex items-center gap-2">
                        <AlertCircle className="w-5 h-5 text-red-400" />
                        <span className="font-medium text-red-400">Auction Has Ended</span>
                      </div>
                      {listing.highest_bidder_address && (
                        <p className="text-sm text-muted-foreground mt-2">
                          Winner: {listing.highest_bidder_address.slice(0, 8)}...{listing.highest_bidder_address.slice(-6)}
                        </p>
                      )}
                    </div>
                  )}
                  
                  {/* Reserve Price Notice */}
                  {listing.reserve_price && !listing.current_bid && (
                    <p className="text-sm text-muted-foreground flex items-center gap-1">
                      <Lock className="w-3 h-3" />
                      Reserve price not yet met
                    </p>
                  )}
                </div>
              )}

              {/* Seller Info */}
              <div className="flex items-center gap-4 p-4 rounded-lg bg-card border border-border mb-6">
                <div className="w-12 h-12 rounded-full bg-white/10 flex items-center justify-center">
                  <User className="w-6 h-6 text-muted-foreground" />
                </div>
                <div className="flex-1">
                  <p className="font-medium">{listing.seller_username || 'Anonymous'}</p>
                  <p className="text-sm text-muted-foreground font-mono">
                    {listing.seller_address?.slice(0, 8)}...{listing.seller_address?.slice(-6)}
                  </p>
                </div>
                <div className="flex items-center gap-1 text-amber-400">
                  <Star className="w-4 h-4 fill-current" />
                  <span className="text-sm">New Seller</span>
                </div>
              </div>

              {/* Trust Badges */}
              <div className="grid grid-cols-2 gap-3 mb-6">
                <div className="flex items-center gap-3 p-3 rounded-lg bg-primary/10 border border-primary/20">
                  <Shield className="w-5 h-5 text-primary" />
                  <div>
                    <p className="text-sm font-medium">Escrow Protected</p>
                    <p className="text-xs text-muted-foreground">Funds secured until delivery</p>
                  </div>
                </div>
                <div className="flex items-center gap-3 p-3 rounded-lg bg-accent/10 border border-accent/20">
                  <Lock className="w-5 h-5 text-accent" />
                  <div>
                    <p className="text-sm font-medium">Dispute Resolution</p>
                    <p className="text-xs text-muted-foreground">Admin-reviewed cases</p>
                  </div>
                </div>
              </div>

              {/* Description */}
              <div className="mb-6">
                <h3 className="text-lg font-medium mb-2">Description</h3>
                <p className="text-muted-foreground whitespace-pre-line">
                  {listing.description}
                </p>
              </div>

              {/* Shipping Info */}
              {listing.shipping_info && (
                <div className="mb-6">
                  <h3 className="text-lg font-medium mb-2 flex items-center gap-2">
                    <Truck className="w-5 h-5" />
                    Shipping Information
                  </h3>
                  <p className="text-muted-foreground">{listing.shipping_info}</p>
                </div>
              )}

              {/* Action Buttons */}
              <div className="space-y-3">
                {isOwner ? (
                  <div className="p-4 rounded-lg bg-white/5 border border-white/10 text-center">
                    <p className="text-muted-foreground">This is your listing</p>
                    
                    {/* Bond Status */}
                    {listing.status === 'pending_bond' && (
                      <div className="mt-3 p-3 rounded-lg bg-amber-500/10 border border-amber-500/20">
                        <div className="flex items-center justify-center gap-2 text-amber-400 mb-2">
                          <Lock className="w-4 h-4" />
                          <span className="font-medium">Bond Payment Required</span>
                        </div>
                        <p className="text-xs text-muted-foreground mb-3">
                          Pay {listing.bond_amount} XRP to activate this listing
                        </p>
                        <Button 
                          onClick={() => setShowBondModal(true)}
                          className="bg-amber-500 hover:bg-amber-600"
                          data-testid="pay-bond-btn"
                        >
                          <Unlock className="w-4 h-4 mr-2" />
                          Pay Bond & Activate
                        </Button>
                      </div>
                    )}
                    
                    {listing.bond_status === 'locked' && (
                      <div className="mt-3 p-2 rounded bg-green-500/10 text-xs text-green-400 flex items-center justify-center gap-1">
                        <Shield className="w-3 h-3" />
                        Bond locked: {listing.bond_amount} XRP
                      </div>
                    )}
                    
                    <div className="flex gap-2 justify-center mt-3">
                      <Link to="/my-listings">
                        <Button variant="outline">
                          Manage Listings
                        </Button>
                      </Link>
                      {listing.listing_type === 'auction' && listing.status === 'active' && timeLeft?.ended && (
                        <Button onClick={handleEndAuction} className="bg-amber-500 hover:bg-amber-600">
                          <Gavel className="w-4 h-4 mr-2" />
                          End Auction
                        </Button>
                      )}
                    </div>
                  </div>
                ) : isConnected ? (
                  listing.status !== 'active' ? (
                    // Listing not active (pending bond, ended, etc.)
                    <div className="p-4 rounded-lg bg-white/5 border border-white/10 text-center">
                      <p className="text-muted-foreground">This listing is not currently active</p>
                      <Badge variant="outline" className="mt-2">
                        {listing.status.replace(/_/g, ' ')}
                      </Badge>
                    </div>
                  ) : listing.listing_type === 'auction' ? (
                    // Auction buttons
                    <div className="space-y-3">
                      {!timeLeft?.ended && listing.status === 'active' && (
                        <Button
                          size="lg"
                          className="w-full gap-2 bg-amber-500 hover:bg-amber-600"
                          onClick={() => setShowBidModal(true)}
                          data-testid="place-bid-btn"
                        >
                          <Gavel className="w-5 h-5" />
                          Place Bid (Min: {getMinBidAmount()} XRP)
                        </Button>
                      )}
                      {timeLeft?.ended && listing.highest_bidder_id === user?.id && (
                        <Button
                          size="lg"
                          className="w-full gap-2 bg-green-500 hover:bg-green-600"
                          onClick={() => setShowPurchaseModal(true)}
                          data-testid="claim-auction-btn"
                        >
                          <ShoppingCart className="w-5 h-5" />
                          Complete Purchase ({listing.current_bid} XRP)
                        </Button>
                      )}
                      {user?.id && listing.highest_bidder_id === user?.id && !timeLeft?.ended && (
                        <div className="p-3 rounded-lg bg-green-500/10 border border-green-500/20 text-center">
                          <p className="text-sm text-green-400 font-medium">You are the highest bidder!</p>
                        </div>
                      )}
                    </div>
                  ) : (
                    // Fixed price button
                    <Button
                      size="lg"
                      className="w-full gap-2 bg-primary hover:bg-primary/90 glow-primary"
                      onClick={() => setShowPurchaseModal(true)}
                      data-testid="buy-now-btn"
                    >
                      <ShoppingCart className="w-5 h-5" />
                      Buy Now for {listing.price_xrp} XRP
                    </Button>
                  )
                ) : (
                  <div className="p-4 rounded-lg bg-white/5 border border-white/10 text-center">
                    <p className="text-muted-foreground mb-3">Connect your wallet to {listing.listing_type === 'auction' ? 'place a bid' : 'purchase'}</p>
                    <p className="text-sm text-primary">Click &quot;Connect Wallet&quot; in the navigation</p>
                  </div>
                )}
              </div>
              
              {/* Bid History for Auctions */}
              {listing.listing_type === 'auction' && bids.length > 0 && (
                <div className="mt-6">
                  <h3 className="text-lg font-medium mb-3 flex items-center gap-2">
                    <History className="w-5 h-5" />
                    Bid History
                  </h3>
                  <div className="space-y-2 max-h-60 overflow-y-auto" data-testid="bid-history">
                    {bids.map((bid, index) => (
                      <div 
                        key={bid.id} 
                        className={`flex items-center justify-between p-3 rounded-lg ${
                          index === 0 ? 'bg-amber-500/10 border border-amber-500/20' : 'bg-white/5'
                        }`}
                      >
                        <div className="flex items-center gap-3">
                          <div className={`w-8 h-8 rounded-full flex items-center justify-center ${
                            index === 0 ? 'bg-amber-500/20' : 'bg-white/10'
                          }`}>
                            <User className={`w-4 h-4 ${index === 0 ? 'text-amber-400' : 'text-muted-foreground'}`} />
                          </div>
                          <div>
                            <p className="text-sm font-medium">
                              {bid.bidder_username || bid.bidder_address?.slice(0, 8) + '...'}
                              {bid.bidder_id === user?.id && (
                                <span className="text-xs text-primary ml-2">(You)</span>
                              )}
                            </p>
                            <p className="text-xs text-muted-foreground">
                              {new Date(bid.created_at).toLocaleString()}
                            </p>
                          </div>
                        </div>
                        <div className="text-right">
                          <span className={`font-bold ${index === 0 ? 'text-amber-400' : ''}`}>
                            {bid.amount} XRP
                          </span>
                          {index === 0 && (
                            <p className="text-xs text-amber-400">Winning</p>
                          )}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </motion.div>
        </div>
      </div>

      {/* Bid Modal */}
      <Dialog open={showBidModal} onOpenChange={setShowBidModal}>
        <DialogContent className="sm:max-w-md bg-card border-border">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Gavel className="w-5 h-5 text-amber-400" />
              Place Your Bid
            </DialogTitle>
            <DialogDescription>
              Enter your bid amount. You cannot retract a bid once placed.
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4 pt-4">
            {/* Item Summary */}
            <div className="p-4 rounded-lg bg-white/5 border border-white/10">
              <div className="flex gap-4">
                <img
                  src={images[0]}
                  alt={listing.title}
                  className="w-16 h-16 rounded-lg object-cover"
                  onError={(e) => { e.target.src = defaultImage; }}
                />
                <div className="flex-1">
                  <p className="font-medium line-clamp-1">{listing.title}</p>
                  <p className="text-sm text-muted-foreground mt-1">
                    Current: <span className="text-amber-400 font-bold">
                      {listing.current_bid || listing.starting_price} XRP
                    </span>
                  </p>
                </div>
              </div>
            </div>

            {/* Bid Input */}
            <div className="space-y-2">
              <Label htmlFor="bidAmount">Your Bid (Minimum: {getMinBidAmount()} XRP)</Label>
              <div className="relative">
                <Input
                  id="bidAmount"
                  type="number"
                  step="0.01"
                  min={getMinBidAmount()}
                  placeholder={getMinBidAmount().toString()}
                  value={bidAmount}
                  onChange={(e) => setBidAmount(e.target.value)}
                  className="pr-16"
                  data-testid="bid-amount-input"
                />
                <span className="absolute right-3 top-1/2 -translate-y-1/2 text-accent font-mono">XRP</span>
              </div>
            </div>

            {/* Warning */}
            <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/20">
              <div className="flex items-start gap-3">
                <AlertCircle className="w-5 h-5 text-amber-400 flex-shrink-0 mt-0.5" />
                <div className="text-sm">
                  <p className="font-medium text-amber-400">Bid Commitment</p>
                  <p className="text-muted-foreground mt-1">
                    By placing a bid, you commit to purchasing this item if you win. 
                    Ensure you have sufficient XRP balance.
                  </p>
                </div>
              </div>
            </div>

            {/* Action Buttons */}
            <div className="flex gap-3 pt-2">
              <Button
                variant="outline"
                className="flex-1"
                onClick={() => setShowBidModal(false)}
              >
                Cancel
              </Button>
              <Button
                className="flex-1 bg-amber-500 hover:bg-amber-600"
                onClick={handlePlaceBid}
                disabled={isPlacingBid || !bidAmount || parseFloat(bidAmount) < getMinBidAmount()}
                data-testid="confirm-bid-btn"
              >
                {isPlacingBid ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  `Place Bid`
                )}
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* Purchase Modal */}
      <Dialog open={showPurchaseModal} onOpenChange={setShowPurchaseModal}>
        <DialogContent className="sm:max-w-md bg-card border-border">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <ShoppingCart className="w-5 h-5 text-primary" />
              Complete Purchase
            </DialogTitle>
            <DialogDescription>
              Your payment will be held in escrow until you confirm delivery
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4 pt-4">
            {/* Order Summary */}
            <div className="p-4 rounded-lg bg-white/5 border border-white/10">
              <div className="flex gap-4">
                <img
                  src={images[0]}
                  alt={listing.title}
                  className="w-16 h-16 rounded-lg object-cover"
                  onError={(e) => { e.target.src = defaultImage; }}
                />
                <div className="flex-1">
                  <p className="font-medium line-clamp-1">{listing.title}</p>
                  <p className="text-2xl font-bold mt-1">
                    {listing.price_xrp} <span className="text-accent text-sm font-mono">XRP</span>
                  </p>
                </div>
              </div>
            </div>

            {/* Fee Breakdown */}
            <div className="p-3 rounded-lg bg-white/5 border border-white/10 space-y-2">
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Item Price</span>
                <span>{listing.price_xrp} XRP</span>
              </div>
              <div className="flex justify-between text-sm">
                <span className="text-muted-foreground">Platform Fee ({platformConfig.platform_fee_percent}%)</span>
                <span className="text-amber-400">
                  {(listing.price_xrp * platformConfig.platform_fee_percent / 100).toFixed(4)} XRP
                </span>
              </div>
              <div className="border-t border-white/10 pt-2 flex justify-between font-medium">
                <span>You Pay</span>
                <span className="text-primary">{listing.price_xrp} XRP</span>
              </div>
              <p className="text-xs text-muted-foreground">
                Seller receives: {(listing.price_xrp * (1 - platformConfig.platform_fee_percent / 100)).toFixed(4)} XRP
              </p>
            </div>

            {/* Shipping Address */}
            <div className="space-y-2">
              <Label htmlFor="shipping" className="flex items-center gap-2">
                <MapPin className="w-4 h-4" />
                Shipping Address
              </Label>
              <Textarea
                id="shipping"
                placeholder="Enter your full shipping address..."
                value={shippingAddress}
                onChange={(e) => setShippingAddress(e.target.value)}
                rows={3}
                className="bg-background border-border"
                data-testid="shipping-address-input"
              />
            </div>

            {/* Escrow Notice */}
            <div className="p-3 rounded-lg bg-primary/10 border border-primary/20">
              <div className="flex items-start gap-3">
                <Shield className="w-5 h-5 text-primary flex-shrink-0 mt-0.5" />
                <div className="text-sm">
                  <p className="font-medium text-primary">Escrow Protection</p>
                  <p className="text-muted-foreground mt-1">
                    Your {listing.price_xrp} XRP will be locked in escrow until you confirm delivery 
                    or the dispute period ends.
                  </p>
                </div>
              </div>
            </div>

            {/* Action Buttons */}
            <div className="flex gap-3 pt-2">
              <Button
                variant="outline"
                className="flex-1"
                onClick={() => setShowPurchaseModal(false)}
              >
                Cancel
              </Button>
              <Button
                className="flex-1 bg-primary hover:bg-primary/90"
                onClick={handlePurchase}
                disabled={isPurchasing || !shippingAddress.trim()}
                data-testid="confirm-purchase-btn"
              >
                {isPurchasing ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  `Pay ${listing.price_xrp} XRP`
                )}
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>

      {/* Bond Payment Modal */}
      <Dialog open={showBondModal} onOpenChange={setShowBondModal}>
        <DialogContent className="sm:max-w-md bg-card border-border">
          <DialogHeader>
            <DialogTitle className="flex items-center gap-2">
              <Shield className="w-5 h-5 text-amber-400" />
              Pay Seller Bond
            </DialogTitle>
            <DialogDescription>
              Activate your listing by paying the refundable seller bond.
            </DialogDescription>
          </DialogHeader>

          <div className="space-y-4 pt-4">
            {/* Bond Details */}
            <div className="p-4 rounded-lg bg-amber-500/10 border border-amber-500/20">
              <div className="flex items-center justify-between mb-3">
                <span className="text-muted-foreground">Bond Amount</span>
                <span className="text-2xl font-bold text-amber-400">
                  {listing?.bond_amount} XRP
                </span>
              </div>
              <div className="space-y-2 text-sm">
                <div className="flex items-center gap-2 text-muted-foreground">
                  <Lock className="w-4 h-4" />
                  <span>Locked until listing is sold or cancelled</span>
                </div>
                <div className="flex items-center gap-2 text-muted-foreground">
                  <Unlock className="w-4 h-4" />
                  <span>Fully refundable after successful transaction</span>
                </div>
              </div>
            </div>

            {/* Listing Preview */}
            <div className="p-3 rounded-lg bg-white/5">
              <p className="text-sm text-muted-foreground mb-1">Listing</p>
              <p className="font-medium">{listing?.title}</p>
              <p className="text-sm text-primary mt-1">
                {listing?.listing_type === 'auction' ? 'Auction' : 'Fixed'}: {listing?.price_xrp} XRP
              </p>
            </div>

            {/* Info Notice */}
            <div className="p-3 rounded-lg bg-primary/10 border border-primary/20">
              <p className="text-xs text-muted-foreground">
                <strong className="text-primary">Why is this required?</strong>
                <br />
                The seller bond protects buyers by ensuring sellers are committed to their listings. 
                It deters fraudulent listings and no-shows.
              </p>
            </div>

            {/* Action Buttons */}
            <div className="flex gap-3 pt-2">
              <Button
                variant="outline"
                className="flex-1"
                onClick={() => setShowBondModal(false)}
              >
                Later
              </Button>
              <Button
                className="flex-1 bg-amber-500 hover:bg-amber-600"
                onClick={handlePayBond}
                disabled={isPayingBond}
                data-testid="confirm-bond-btn"
              >
                {isPayingBond ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : (
                  <>
                    <Unlock className="w-4 h-4 mr-2" />
                    Pay Bond & Activate
                  </>
                )}
              </Button>
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default ListingDetailPage;
