import React, { useState, useEffect, useMemo } from 'react';
import { Link } from 'react-router-dom';
import { Card, CardContent } from './ui/card';
import { Badge } from './ui/badge';
import { User, Clock, Gavel, TrendingUp } from 'lucide-react';
import { motion } from 'framer-motion';

// Helper function outside component
const calculateTimeRemaining = (endTimeStr) => {
  if (!endTimeStr) return null;
  const endTime = new Date(endTimeStr).getTime();
  const now = Date.now();
  const diff = endTime - now;
  
  if (diff <= 0) return { ended: true };
  
  const hours = Math.floor(diff / (1000 * 60 * 60));
  const minutes = Math.floor((diff % (1000 * 60 * 60)) / (1000 * 60));
  
  if (hours >= 24) {
    const days = Math.floor(hours / 24);
    return { days, ended: false };
  }
  return { hours, minutes, ended: false };
};

const ListingCard = ({ listing, index = 0 }) => {
  const {
    id,
    title,
    price_xrp,
    images,
    category,
    condition,
    seller_username,
    created_at,
    listing_type,
    current_bid,
    starting_price,
    total_bids,
    auction_end_time,
    currency,
    price_in_currency,
    currency_symbol
  } = listing;

  // Use lazy initialization for timeLeft state
  const [timeLeft, setTimeLeft] = useState(() => 
    listing_type === 'auction' ? calculateTimeRemaining(auction_end_time) : null
  );

  useEffect(() => {
    if (listing_type !== 'auction' || !auction_end_time) return;
    
    const timer = setInterval(() => {
      setTimeLeft(calculateTimeRemaining(auction_end_time));
    }, 60000);
    
    return () => clearInterval(timer);
  }, [listing_type, auction_end_time]);

  const formatTimeAgo = (dateString) => {
    const date = new Date(dateString);
    const now = new Date();
    const diffMs = now - date;
    const diffMins = Math.floor(diffMs / 60000);
    const diffHours = Math.floor(diffMins / 60);
    const diffDays = Math.floor(diffHours / 24);

    if (diffDays > 0) return `${diffDays}d ago`;
    if (diffHours > 0) return `${diffHours}h ago`;
    if (diffMins > 0) return `${diffMins}m ago`;
    return 'Just now';
  };

  const displayPrice = listing_type === 'auction' 
    ? (current_bid || starting_price || price_xrp)
    : price_xrp;

  // Show currency-specific price if available and not XRP
  const showCurrencyPrice = currency && currency !== 'XRP' && price_in_currency;
  const currencyDisplay = currency_symbol || currency || 'XRP';

  const defaultImage = 'https://images.unsplash.com/photo-1707849401033-3fe7fdd26e75?crop=entropy&cs=srgb&fm=jpg&ixid=M3w3NTY2Njl8MHwxfHNlYXJjaHwxfHx2aW50YWdlJTIwY2FtZXJhJTIwcHJvZHVjdHxlbnwwfHx8fDE3Njk5OTc2NDR8MA&ixlib=rb-4.1.0&q=85';

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3, delay: index * 0.05 }}
    >
      <Link to={`/listing/${id}`} data-testid={`listing-card-${id}`}>
        <Card className="group overflow-hidden bg-card border-border hover:border-primary/50 transition-all duration-300 card-hover">
          {/* Image Container */}
          <div className="relative aspect-square overflow-hidden bg-black/20">
            <img
              src={images?.[0] || defaultImage}
              alt={title}
              className="w-full h-full object-cover transition-transform duration-500 group-hover:scale-105"
              onError={(e) => {
                e.target.src = defaultImage;
              }}
            />
            
            {/* Category Badge */}
            <div className="absolute top-3 left-3 flex gap-2">
              <Badge variant="secondary" className="bg-black/60 backdrop-blur-sm border-0 text-xs">
                {category}
              </Badge>
              {listing_type === 'auction' && (
                <Badge className="bg-amber-500/80 text-white border-0 text-xs">
                  <Gavel className="w-3 h-3 mr-1" />
                  Auction
                </Badge>
              )}
            </div>

            {/* Condition Badge */}
            <div className="absolute top-3 right-3">
              <Badge 
                variant="outline" 
                className={`text-xs border-0 backdrop-blur-sm ${
                  condition === 'new' 
                    ? 'bg-green-500/20 text-green-400' 
                    : 'bg-amber-500/20 text-amber-400'
                }`}
              >
                {condition}
              </Badge>
            </div>

            {/* Auction Timer */}
            {listing_type === 'auction' && timeLeft && !timeLeft.ended && (
              <div className="absolute bottom-3 left-3 right-3">
                <div className="bg-black/70 backdrop-blur-sm rounded-lg px-3 py-1.5 flex items-center justify-between">
                  <div className="flex items-center gap-1.5 text-xs">
                    <Clock className="w-3 h-3 text-amber-400" />
                    <span className="text-amber-400 font-medium">
                      {timeLeft.days 
                        ? `${timeLeft.days}d left`
                        : `${timeLeft.hours}h ${timeLeft.minutes}m`
                      }
                    </span>
                  </div>
                  {total_bids > 0 && (
                    <span className="text-xs text-muted-foreground">
                      {total_bids} bid{total_bids !== 1 ? 's' : ''}
                    </span>
                  )}
                </div>
              </div>
            )}

            {/* Auction Ended */}
            {listing_type === 'auction' && timeLeft?.ended && (
              <div className="absolute bottom-3 left-3 right-3">
                <div className="bg-red-500/80 backdrop-blur-sm rounded-lg px-3 py-1.5 text-center">
                  <span className="text-xs text-white font-medium">Auction Ended</span>
                </div>
              </div>
            )}

            {/* Hover Overlay */}
            <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-transparent to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300" />
          </div>

          <CardContent className="p-4 space-y-3">
            {/* Title */}
            <h3 className="font-medium text-sm line-clamp-2 group-hover:text-primary transition-colors">
              {title}
            </h3>

            {/* Price */}
            <div className="flex flex-col gap-0.5">
              <div className="flex items-baseline gap-1">
                {listing_type === 'auction' && (
                  <span className="text-xs text-muted-foreground mr-1">
                    {current_bid ? 'Bid:' : 'Start:'}
                  </span>
                )}
                <span className={`text-xl font-bold ${listing_type === 'auction' ? 'text-amber-400' : 'text-white'}`}>
                  {displayPrice}
                </span>
                <span className="text-sm text-accent font-mono">XRP</span>
                {listing_type === 'auction' && current_bid && (
                  <TrendingUp className="w-3 h-3 text-green-400 ml-1" />
                )}
              </div>
              {showCurrencyPrice && (
                <span className="text-xs text-muted-foreground">
                  ≈ {currencyDisplay}{price_in_currency?.toFixed(2)}
                </span>
              )}
            </div>

            {/* Footer */}
            <div className="flex items-center justify-between pt-2 border-t border-white/5">
              <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
                <User className="w-3 h-3" />
                <span>{seller_username || 'Anonymous'}</span>
              </div>
              <div className="flex items-center gap-1 text-xs text-muted-foreground">
                <Clock className="w-3 h-3" />
                <span>{formatTimeAgo(created_at)}</span>
              </div>
            </div>
          </CardContent>
        </Card>
      </Link>
    </motion.div>
  );
};

export default ListingCard;
