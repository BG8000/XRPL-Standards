import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Button } from '../components/ui/button';
import { Card, CardContent } from '../components/ui/card';
import { Badge } from '../components/ui/badge';
import ListingCard from '../components/ListingCard';
import { api } from '../lib/api';
import { useWallet } from '../context/WalletContext';
import { motion } from 'framer-motion';
import { 
  Package, 
  Plus, 
  Loader2,
  Edit,
  Trash2,
  Eye
} from 'lucide-react';
import { toast } from 'sonner';

const MyListingsPage = () => {
  const navigate = useNavigate();
  const { isConnected } = useWallet();
  const [listings, setListings] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (isConnected) {
      fetchListings();
    }
  }, [isConnected]);

  const fetchListings = async () => {
    setLoading(true);
    try {
      const data = await api.getMyListings();
      setListings(data);
    } catch (err) {
      console.error('Failed to fetch listings:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (listingId) => {
    if (!window.confirm('Are you sure you want to delete this listing?')) return;
    
    try {
      await api.deleteListing(listingId);
      toast.success('Listing deleted');
      fetchListings();
    } catch (err) {
      toast.error('Failed to delete listing');
    }
  };

  if (!isConnected) {
    return (
      <div className="min-h-screen pt-24 flex items-center justify-center">
        <Card className="max-w-md w-full mx-4 bg-card border-border">
          <CardContent className="pt-6 text-center">
            <Package className="w-12 h-12 mx-auto mb-4 text-muted-foreground" />
            <p className="text-muted-foreground mb-4">
              Please connect your wallet to view your listings
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  const activeListings = listings.filter(l => l.status === 'active');
  const soldListings = listings.filter(l => l.status === 'sold');

  return (
    <div className="min-h-screen pt-24 pb-16" data-testid="my-listings-page">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex items-center justify-between mb-8"
        >
          <div>
            <h1 className="text-3xl font-bold mb-2">My Listings</h1>
            <p className="text-muted-foreground">
              Manage your marketplace listings
            </p>
          </div>
          <Link to="/create-listing">
            <Button className="gap-2 bg-primary hover:bg-primary/90" data-testid="new-listing-btn">
              <Plus className="w-4 h-4" />
              New Listing
            </Button>
          </Link>
        </motion.div>

        {loading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="w-8 h-8 animate-spin text-primary" />
          </div>
        ) : listings.length > 0 ? (
          <div className="space-y-8">
            {/* Active Listings */}
            {activeListings.length > 0 && (
              <div>
                <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
                  <Badge className="bg-green-500/20 text-green-400 border-0">
                    Active
                  </Badge>
                  {activeListings.length} listing{activeListings.length !== 1 ? 's' : ''}
                </h2>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
                  {activeListings.map((listing, index) => (
                    <div key={listing.id} className="relative group">
                      <ListingCard listing={listing} index={index} />
                      <div className="absolute top-2 right-2 opacity-0 group-hover:opacity-100 transition-opacity flex gap-1">
                        <Button
                          size="icon"
                          variant="secondary"
                          className="w-8 h-8 bg-black/60 hover:bg-black/80"
                          onClick={(e) => {
                            e.preventDefault();
                            navigate(`/listing/${listing.id}`);
                          }}
                        >
                          <Eye className="w-4 h-4" />
                        </Button>
                        <Button
                          size="icon"
                          variant="destructive"
                          className="w-8 h-8"
                          onClick={(e) => {
                            e.preventDefault();
                            handleDelete(listing.id);
                          }}
                        >
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Sold Listings */}
            {soldListings.length > 0 && (
              <div>
                <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
                  <Badge className="bg-blue-500/20 text-blue-400 border-0">
                    Sold
                  </Badge>
                  {soldListings.length} listing{soldListings.length !== 1 ? 's' : ''}
                </h2>
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
                  {soldListings.map((listing, index) => (
                    <div key={listing.id} className="opacity-75">
                      <ListingCard listing={listing} index={index} />
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        ) : (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="text-center py-20"
          >
            <div className="w-16 h-16 rounded-full bg-white/5 flex items-center justify-center mx-auto mb-4">
              <Package className="w-8 h-8 text-muted-foreground" />
            </div>
            <h3 className="text-xl font-medium mb-2">No listings yet</h3>
            <p className="text-muted-foreground mb-6">
              Start selling by creating your first listing
            </p>
            <Link to="/create-listing">
              <Button className="bg-primary hover:bg-primary/90">
                Create Listing
              </Button>
            </Link>
          </motion.div>
        )}
      </div>
    </div>
  );
};

export default MyListingsPage;
