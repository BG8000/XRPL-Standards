import React, { useState, useEffect } from 'react';
import { useSearchParams, Link } from 'react-router-dom';
import { Input } from '../components/ui/input';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import ListingCard from '../components/ListingCard';
import { api } from '../lib/api';
import { motion } from 'framer-motion';
import { Search, SlidersHorizontal, X, Loader2, Gavel, Tag } from 'lucide-react';

const MarketplacePage = () => {
  const [searchParams, setSearchParams] = useSearchParams();
  const [listings, setListings] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showFilters, setShowFilters] = useState(false);

  // Filter states
  const [searchQuery, setSearchQuery] = useState(searchParams.get('search') || '');
  const [selectedCategory, setSelectedCategory] = useState(searchParams.get('category') || 'all');
  const [sortBy, setSortBy] = useState(searchParams.get('sort') || 'newest');
  const [minPrice, setMinPrice] = useState(searchParams.get('min_price') || '');
  const [maxPrice, setMaxPrice] = useState(searchParams.get('max_price') || '');
  const [listingType, setListingType] = useState(searchParams.get('type') || 'all');

  useEffect(() => {
    fetchCategories();
  }, []);

  useEffect(() => {
    const loadListings = async () => {
      setLoading(true);
      try {
        const params = {};
        if (selectedCategory && selectedCategory !== 'all') params.category = selectedCategory;
        if (searchQuery) params.search = searchQuery;
        if (minPrice) params.min_price = minPrice;
        if (maxPrice) params.max_price = maxPrice;
        if (listingType && listingType !== 'all') params.listing_type = listingType;
        params.sort_by = sortBy;

        const data = await api.getListings(params);
        setListings(data);
      } catch (err) {
        console.error('Failed to fetch listings:', err);
      } finally {
        setLoading(false);
      }
    };
    loadListings();
  }, [selectedCategory, sortBy, listingType, searchQuery, minPrice, maxPrice]);

  const fetchCategories = async () => {
    try {
      const cats = await api.getCategories();
      setCategories(cats);
    } catch (err) {
      console.error('Failed to fetch categories:', err);
    }
  };

  const fetchListings = async () => {
    setLoading(true);
    try {
      const params = {};
      if (selectedCategory && selectedCategory !== 'all') params.category = selectedCategory;
      if (searchQuery) params.search = searchQuery;
      if (minPrice) params.min_price = minPrice;
      if (maxPrice) params.max_price = maxPrice;
      if (listingType && listingType !== 'all') params.listing_type = listingType;
      params.sort_by = sortBy;

      const data = await api.getListings(params);
      setListings(data);
    } catch (err) {
      console.error('Failed to fetch listings:', err);
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = (e) => {
    e.preventDefault();
    fetchListings();
    updateSearchParams();
  };

  const updateSearchParams = () => {
    const params = new URLSearchParams();
    if (searchQuery) params.set('search', searchQuery);
    if (selectedCategory && selectedCategory !== 'all') params.set('category', selectedCategory);
    if (sortBy !== 'newest') params.set('sort', sortBy);
    if (minPrice) params.set('min_price', minPrice);
    if (maxPrice) params.set('max_price', maxPrice);
    if (listingType && listingType !== 'all') params.set('type', listingType);
    setSearchParams(params);
  };

  const clearFilters = () => {
    setSearchQuery('');
    setSelectedCategory('all');
    setSortBy('newest');
    setMinPrice('');
    setMaxPrice('');
    setListingType('all');
    setSearchParams({});
  };

  const hasActiveFilters = searchQuery || (selectedCategory && selectedCategory !== 'all') || minPrice || maxPrice || (listingType && listingType !== 'all');

  return (
    <div className="min-h-screen pt-24 pb-16" data-testid="marketplace-page">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <h1 className="text-3xl md:text-4xl font-bold mb-2">Marketplace</h1>
          <p className="text-muted-foreground">
            Browse escrow-protected listings from sellers worldwide
          </p>
        </motion.div>

        {/* Search & Filters Bar */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
          className="mb-8 space-y-4"
        >
          <form onSubmit={handleSearch} className="flex gap-3">
            <div className="flex-1 relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-muted-foreground" />
              <Input
                placeholder="Search listings..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="pl-10 bg-card border-border"
                data-testid="search-input"
              />
            </div>
            <Button type="submit" className="bg-primary hover:bg-primary/90" data-testid="search-btn">
              Search
            </Button>
            <Button
              type="button"
              variant="outline"
              onClick={() => setShowFilters(!showFilters)}
              className="gap-2 lg:hidden"
            >
              <SlidersHorizontal className="w-4 h-4" />
            </Button>
          </form>

          {/* Desktop Filters */}
          <div className="hidden lg:flex items-center gap-4 flex-wrap">
            {/* Listing Type Tabs */}
            <div className="flex items-center gap-1 p-1 rounded-lg bg-card border border-border">
              <button
                onClick={() => setListingType('all')}
                className={`px-3 py-1.5 rounded text-sm font-medium transition-colors ${
                  listingType === 'all' ? 'bg-primary text-white' : 'text-muted-foreground hover:text-white'
                }`}
                data-testid="filter-all"
              >
                All
              </button>
              <button
                onClick={() => setListingType('fixed_price')}
                className={`px-3 py-1.5 rounded text-sm font-medium transition-colors flex items-center gap-1 ${
                  listingType === 'fixed_price' ? 'bg-primary text-white' : 'text-muted-foreground hover:text-white'
                }`}
                data-testid="filter-fixed"
              >
                <Tag className="w-3 h-3" />
                Buy Now
              </button>
              <button
                onClick={() => setListingType('auction')}
                className={`px-3 py-1.5 rounded text-sm font-medium transition-colors flex items-center gap-1 ${
                  listingType === 'auction' ? 'bg-amber-500 text-white' : 'text-muted-foreground hover:text-white'
                }`}
                data-testid="filter-auction"
              >
                <Gavel className="w-3 h-3" />
                Auctions
              </button>
            </div>

            <Select value={selectedCategory} onValueChange={setSelectedCategory}>
              <SelectTrigger className="w-[180px] bg-card border-border" data-testid="category-filter">
                <SelectValue placeholder="Category" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Categories</SelectItem>
                {categories.map((cat) => (
                  <SelectItem key={cat.id} value={cat.id}>{cat.name}</SelectItem>
                ))}
              </SelectContent>
            </Select>

            <Select value={sortBy} onValueChange={setSortBy}>
              <SelectTrigger className="w-[180px] bg-card border-border" data-testid="sort-filter">
                <SelectValue placeholder="Sort by" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="newest">Newest First</SelectItem>
                <SelectItem value="price_low">Price: Low to High</SelectItem>
                <SelectItem value="price_high">Price: High to Low</SelectItem>
                {listingType === 'auction' && (
                  <SelectItem value="most_bids">Most Bids</SelectItem>
                )}
              </SelectContent>
            </Select>

            <div className="flex items-center gap-2">
              <Input
                type="number"
                placeholder="Min XRP"
                value={minPrice}
                onChange={(e) => setMinPrice(e.target.value)}
                className="w-28 bg-card border-border"
                data-testid="min-price-input"
              />
              <span className="text-muted-foreground">-</span>
              <Input
                type="number"
                placeholder="Max XRP"
                value={maxPrice}
                onChange={(e) => setMaxPrice(e.target.value)}
                className="w-28 bg-card border-border"
                data-testid="max-price-input"
              />
              <Button 
                variant="outline" 
                size="sm" 
                onClick={() => { fetchListings(); updateSearchParams(); }}
              >
                Apply
              </Button>
            </div>

            {hasActiveFilters && (
              <Button
                variant="ghost"
                size="sm"
                onClick={clearFilters}
                className="text-muted-foreground hover:text-white gap-1"
              >
                <X className="w-4 h-4" />
                Clear filters
              </Button>
            )}
          </div>

          {/* Mobile Filters Panel */}
          {showFilters && (
            <motion.div
              initial={{ opacity: 0, height: 0 }}
              animate={{ opacity: 1, height: 'auto' }}
              exit={{ opacity: 0, height: 0 }}
              className="lg:hidden p-4 rounded-lg bg-card border border-border space-y-4"
            >
              <Select value={selectedCategory} onValueChange={setSelectedCategory}>
                <SelectTrigger className="w-full bg-background border-border">
                  <SelectValue placeholder="Category" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All Categories</SelectItem>
                  {categories.map((cat) => (
                    <SelectItem key={cat.id} value={cat.id}>{cat.name}</SelectItem>
                  ))}
                </SelectContent>
              </Select>

              <Select value={sortBy} onValueChange={setSortBy}>
                <SelectTrigger className="w-full bg-background border-border">
                  <SelectValue placeholder="Sort by" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="newest">Newest First</SelectItem>
                  <SelectItem value="price_low">Price: Low to High</SelectItem>
                  <SelectItem value="price_high">Price: High to Low</SelectItem>
                </SelectContent>
              </Select>

              <div className="grid grid-cols-2 gap-2">
                <Input
                  type="number"
                  placeholder="Min XRP"
                  value={minPrice}
                  onChange={(e) => setMinPrice(e.target.value)}
                  className="bg-background border-border"
                />
                <Input
                  type="number"
                  placeholder="Max XRP"
                  value={maxPrice}
                  onChange={(e) => setMaxPrice(e.target.value)}
                  className="bg-background border-border"
                />
              </div>

              <div className="flex gap-2">
                <Button 
                  className="flex-1 bg-primary hover:bg-primary/90" 
                  onClick={() => { fetchListings(); updateSearchParams(); setShowFilters(false); }}
                >
                  Apply Filters
                </Button>
                {hasActiveFilters && (
                  <Button variant="outline" onClick={clearFilters}>
                    Clear
                  </Button>
                )}
              </div>
            </motion.div>
          )}

          {/* Active Filters Tags */}
          {hasActiveFilters && (
            <div className="flex flex-wrap gap-2">
              {searchQuery && (
                <Badge variant="secondary" className="gap-1">
                  Search: {searchQuery}
                  <X className="w-3 h-3 cursor-pointer" onClick={() => setSearchQuery('')} />
                </Badge>
              )}
              {selectedCategory && selectedCategory !== 'all' && (
                <Badge variant="secondary" className="gap-1">
                  {categories.find(c => c.id === selectedCategory)?.name}
                  <X className="w-3 h-3 cursor-pointer" onClick={() => setSelectedCategory('all')} />
                </Badge>
              )}
              {minPrice && (
                <Badge variant="secondary" className="gap-1">
                  Min: {minPrice} XRP
                  <X className="w-3 h-3 cursor-pointer" onClick={() => setMinPrice('')} />
                </Badge>
              )}
              {maxPrice && (
                <Badge variant="secondary" className="gap-1">
                  Max: {maxPrice} XRP
                  <X className="w-3 h-3 cursor-pointer" onClick={() => setMaxPrice('')} />
                </Badge>
              )}
            </div>
          )}
        </motion.div>

        {/* Results */}
        {loading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="w-8 h-8 animate-spin text-primary" />
          </div>
        ) : listings.length > 0 ? (
          <>
            <p className="text-sm text-muted-foreground mb-6">
              {listings.length} listing{listings.length !== 1 ? 's' : ''} found
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
              {listings.map((listing, index) => (
                <ListingCard key={listing.id} listing={listing} index={index} />
              ))}
            </div>
          </>
        ) : (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="text-center py-20"
          >
            <div className="w-16 h-16 rounded-full bg-white/5 flex items-center justify-center mx-auto mb-4">
              <Search className="w-8 h-8 text-muted-foreground" />
            </div>
            <h3 className="text-xl font-medium mb-2">No listings found</h3>
            <p className="text-muted-foreground mb-6">
              Try adjusting your filters or search query
            </p>
            {hasActiveFilters && (
              <Button variant="outline" onClick={clearFilters}>
                Clear All Filters
              </Button>
            )}
          </motion.div>
        )}
      </div>
    </div>
  );
};

export default MarketplacePage;
