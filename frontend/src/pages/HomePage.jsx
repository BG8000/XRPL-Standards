import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { Button } from '../components/ui/button';
import { Badge } from '../components/ui/badge';
import ListingCard from '../components/ListingCard';
import { useWallet } from '../context/WalletContext';
import { api } from '../lib/api';
import { motion } from 'framer-motion';
import { 
  ArrowRight, 
  Shield, 
  Zap, 
  Globe, 
  Lock,
  Laptop,
  Shirt,
  Trophy,
  Palette,
  Gamepad2,
  Gem,
  Dumbbell,
  Package
} from 'lucide-react';

const categoryIcons = {
  electronics: Laptop,
  fashion: Shirt,
  collectibles: Trophy,
  art: Palette,
  gaming: Gamepad2,
  jewelry: Gem,
  sports: Dumbbell,
  other: Package
};

const HomePage = () => {
  const { isConnected } = useWallet();
  const [featuredListings, setFeaturedListings] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [listings, cats] = await Promise.all([
          api.getFeaturedListings(),
          api.getCategories()
        ]);
        setFeaturedListings(listings);
        setCategories(cats);
      } catch (err) {
        console.error('Failed to fetch data:', err);
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, []);

  const features = [
    {
      icon: Shield,
      title: 'Secure Escrow',
      description: 'Funds locked until delivery confirmed. Protected by XRPL smart contracts.'
    },
    {
      icon: Zap,
      title: 'Instant Settlement',
      description: '3-5 second transaction finality. No waiting for confirmations.'
    },
    {
      icon: Globe,
      title: 'Global Access',
      description: 'Trade with anyone worldwide. No banks, no borders, no limits.'
    },
    {
      icon: Lock,
      title: 'Self-Custody',
      description: 'Your keys, your funds. We never hold your private keys.'
    }
  ];

  return (
    <div className="min-h-screen" data-testid="home-page">
      {/* Hero Section */}
      <section className="relative pt-32 pb-20 overflow-hidden gradient-hero">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid lg:grid-cols-2 gap-12 items-center">
            {/* Left Content */}
            <motion.div 
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5 }}
              className="space-y-8"
            >
              <Badge variant="outline" className="w-fit border-primary/30 text-primary">
                Powered by XRP Ledger Testnet
              </Badge>
              
              <h1 className="text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight leading-tight">
                Trade Physical Goods with{' '}
                <span className="gradient-text">Crypto Trust</span>
              </h1>
              
              <p className="text-lg text-muted-foreground max-w-xl">
                A decentralized marketplace where escrow protects every transaction. 
                Buy and sell confidently using XRP, with blockchain-secured payments 
                and dispute resolution.
              </p>

              <div className="flex flex-wrap gap-4">
                <Link to="/marketplace">
                  <Button 
                    size="lg" 
                    className="gap-2 bg-primary hover:bg-primary/90 glow-primary"
                    data-testid="explore-marketplace-btn"
                  >
                    Explore Marketplace
                    <ArrowRight className="w-4 h-4" />
                  </Button>
                </Link>
                {isConnected && (
                  <Link to="/create-listing">
                    <Button 
                      size="lg" 
                      variant="outline"
                      className="gap-2 bg-white/5 border-white/10 hover:bg-white/10"
                      data-testid="start-selling-btn"
                    >
                      Start Selling
                    </Button>
                  </Link>
                )}
              </div>

              {/* Stats */}
              <div className="grid grid-cols-3 gap-6 pt-8 border-t border-white/10">
                <div>
                  <p className="text-2xl font-bold">100%</p>
                  <p className="text-sm text-muted-foreground">Escrowed</p>
                </div>
                <div>
                  <p className="text-2xl font-bold">3-5s</p>
                  <p className="text-sm text-muted-foreground">Settlement</p>
                </div>
                <div>
                  <p className="text-2xl font-bold">0%</p>
                  <p className="text-sm text-muted-foreground">Custody Risk</p>
                </div>
              </div>
            </motion.div>

            {/* Right - Hero Image */}
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.5, delay: 0.2 }}
              className="relative hidden lg:block"
            >
              <div className="relative aspect-square rounded-2xl overflow-hidden">
                <img
                  src="https://images.unsplash.com/photo-1639762681485-074b7f938ba0?auto=format&fit=crop&q=80"
                  alt="Blockchain marketplace"
                  className="w-full h-full object-cover opacity-60"
                />
                <div className="absolute inset-0 bg-gradient-to-br from-primary/20 via-transparent to-accent/20" />
              </div>
              
              {/* Floating Cards */}
              <div className="absolute -bottom-6 -left-6 p-4 rounded-xl glass animate-float">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-green-500/20 flex items-center justify-center">
                    <Shield className="w-5 h-5 text-green-400" />
                  </div>
                  <div>
                    <p className="text-sm font-medium">Escrow Protected</p>
                    <p className="text-xs text-muted-foreground">Funds secured on-chain</p>
                  </div>
                </div>
              </div>
            </motion.div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section className="py-24 bg-surface">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="text-center mb-16"
          >
            <h2 className="text-3xl md:text-4xl font-semibold mb-4">
              Why Trade on XRP Market?
            </h2>
            <p className="text-muted-foreground max-w-2xl mx-auto">
              Built on the XRP Ledger for speed, security, and true ownership
            </p>
          </motion.div>

          <div className="grid md:grid-cols-2 lg:grid-cols-4 gap-6">
            {features.map((feature, index) => (
              <motion.div
                key={feature.title}
                initial={{ opacity: 0, y: 20 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ delay: index * 0.1 }}
                className="p-6 rounded-xl bg-card border border-border hover:border-primary/50 transition-colors"
              >
                <div className="w-12 h-12 rounded-lg bg-primary/10 flex items-center justify-center mb-4">
                  <feature.icon className="w-6 h-6 text-primary" />
                </div>
                <h3 className="text-lg font-medium mb-2">{feature.title}</h3>
                <p className="text-sm text-muted-foreground">{feature.description}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* Categories Section */}
      <section className="py-24">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="flex items-center justify-between mb-12"
          >
            <div>
              <h2 className="text-3xl font-semibold mb-2">Browse Categories</h2>
              <p className="text-muted-foreground">Find what you're looking for</p>
            </div>
          </motion.div>

          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-4">
            {categories.map((category, index) => {
              const Icon = categoryIcons[category.id] || Package;
              return (
                <motion.div
                  key={category.id}
                  initial={{ opacity: 0, scale: 0.9 }}
                  whileInView={{ opacity: 1, scale: 1 }}
                  viewport={{ once: true }}
                  transition={{ delay: index * 0.05 }}
                >
                  <Link
                    to={`/marketplace?category=${category.id}`}
                    className="flex flex-col items-center p-4 rounded-xl bg-card border border-border hover:border-primary/50 hover:bg-white/5 transition-all group"
                    data-testid={`category-${category.id}`}
                  >
                    <div className="w-12 h-12 rounded-lg bg-white/5 flex items-center justify-center mb-3 group-hover:bg-primary/10 transition-colors">
                      <Icon className="w-6 h-6 text-muted-foreground group-hover:text-primary transition-colors" />
                    </div>
                    <span className="text-sm font-medium text-center">{category.name}</span>
                  </Link>
                </motion.div>
              );
            })}
          </div>
        </div>
      </section>

      {/* Featured Listings Section */}
      <section className="py-24 bg-surface">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="flex items-center justify-between mb-12"
          >
            <div>
              <h2 className="text-3xl font-semibold mb-2">Featured Listings</h2>
              <p className="text-muted-foreground">Hot items on the marketplace</p>
            </div>
            <Link to="/marketplace">
              <Button variant="outline" className="gap-2 hidden sm:flex">
                View All
                <ArrowRight className="w-4 h-4" />
              </Button>
            </Link>
          </motion.div>

          {loading ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
              {[...Array(4)].map((_, i) => (
                <div key={i} className="aspect-square rounded-xl bg-white/5 animate-pulse" />
              ))}
            </div>
          ) : featuredListings.length > 0 ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
              {featuredListings.slice(0, 8).map((listing, index) => (
                <ListingCard key={listing.id} listing={listing} index={index} />
              ))}
            </div>
          ) : (
            <div className="text-center py-12">
              <p className="text-muted-foreground mb-4">No listings yet. Be the first to sell!</p>
              {isConnected && (
                <Link to="/create-listing">
                  <Button className="bg-primary hover:bg-primary/90">
                    Create Listing
                  </Button>
                </Link>
              )}
            </div>
          )}

          <div className="mt-8 text-center sm:hidden">
            <Link to="/marketplace">
              <Button variant="outline" className="gap-2">
                View All Listings
                <ArrowRight className="w-4 h-4" />
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* CTA Section */}
      <section className="py-24">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true }}
            className="relative p-12 rounded-2xl bg-gradient-to-br from-primary/20 via-card to-accent/10 border border-primary/20 overflow-hidden"
          >
            <div className="relative z-10 max-w-2xl">
              <h2 className="text-3xl md:text-4xl font-semibold mb-4">
                Ready to Start Trading?
              </h2>
              <p className="text-lg text-muted-foreground mb-8">
                Connect your wallet and join the decentralized marketplace revolution. 
                No fees until your sale completes.
              </p>
              <div className="flex flex-wrap gap-4">
                <Link to="/marketplace">
                  <Button size="lg" className="gap-2 bg-primary hover:bg-primary/90">
                    Browse Marketplace
                    <ArrowRight className="w-4 h-4" />
                  </Button>
                </Link>
              </div>
            </div>
            
            {/* Background decoration */}
            <div className="absolute top-0 right-0 w-1/2 h-full opacity-20">
              <div className="absolute top-1/4 right-1/4 w-32 h-32 rounded-full bg-primary blur-3xl" />
              <div className="absolute bottom-1/4 right-1/3 w-24 h-24 rounded-full bg-accent blur-3xl" />
            </div>
          </motion.div>
        </div>
      </section>

      {/* Footer */}
      <footer className="py-12 border-t border-white/5">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex flex-col md:flex-row items-center justify-between gap-4">
            <div className="flex items-center gap-2">
              <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
                <span className="font-bold text-white text-sm">XM</span>
              </div>
              <span className="font-bold">XRP Market</span>
            </div>
            <p className="text-sm text-muted-foreground">
              Built on XRP Ledger Testnet. Demo purposes only.
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
};

export default HomePage;
