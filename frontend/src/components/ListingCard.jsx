import React from 'react';
import { Link } from 'react-router-dom';
import { Card, CardContent } from './ui/card';
import { Badge } from './ui/badge';
import { User, Clock } from 'lucide-react';
import { motion } from 'framer-motion';

const ListingCard = ({ listing, index = 0 }) => {
  const {
    id,
    title,
    price_xrp,
    images,
    category,
    condition,
    seller_username,
    created_at
  } = listing;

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
            <div className="absolute top-3 left-3">
              <Badge variant="secondary" className="bg-black/60 backdrop-blur-sm border-0 text-xs">
                {category}
              </Badge>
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

            {/* Hover Overlay */}
            <div className="absolute inset-0 bg-gradient-to-t from-black/80 via-transparent to-transparent opacity-0 group-hover:opacity-100 transition-opacity duration-300" />
          </div>

          <CardContent className="p-4 space-y-3">
            {/* Title */}
            <h3 className="font-medium text-sm line-clamp-2 group-hover:text-primary transition-colors">
              {title}
            </h3>

            {/* Price */}
            <div className="flex items-baseline gap-1">
              <span className="text-xl font-bold text-white">{price_xrp}</span>
              <span className="text-sm text-accent font-mono">XRP</span>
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
