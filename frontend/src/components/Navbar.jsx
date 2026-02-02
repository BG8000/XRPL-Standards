import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { useWallet } from '../context/WalletContext';
import { Button } from './ui/button';
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from './ui/dropdown-menu';
import { 
  Wallet, 
  Menu, 
  X, 
  User, 
  Package, 
  ShoppingBag, 
  Plus, 
  LogOut,
  Shield,
  AlertTriangle
} from 'lucide-react';
import WalletModal from './WalletModal';
import NotificationBell from './NotificationBell';
import LanguageSelector from './LanguageSelector';

const Navbar = () => {
  const { t } = useTranslation();
  const { isConnected, walletAddress, user, balance, logout } = useWallet();
  const [isWalletModalOpen, setIsWalletModalOpen] = useState(false);
  const [isMobileMenuOpen, setIsMobileMenuOpen] = useState(false);
  const navigate = useNavigate();

  const truncateAddress = (address) => {
    if (!address) return '';
    return `${address.slice(0, 6)}...${address.slice(-4)}`;
  };

  return (
    <>
      <nav className="fixed top-0 left-0 right-0 z-50 glass border-b border-white/5">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            {/* Logo */}
            <Link 
              to="/" 
              className="flex items-center gap-2"
              data-testid="logo-link"
            >
              <div className="w-8 h-8 rounded-lg bg-primary flex items-center justify-center">
                <span className="font-bold text-white text-sm">XM</span>
              </div>
              <span className="font-bold text-lg tracking-tight hidden sm:block">
                XRP Market
              </span>
            </Link>

            {/* Desktop Navigation */}
            <div className="hidden md:flex items-center gap-6">
              <Link 
                to="/marketplace" 
                className="text-muted-foreground hover:text-white transition-colors"
                data-testid="nav-marketplace"
              >
                Marketplace
              </Link>
              {isConnected && (
                <>
                  <Link 
                    to="/create-listing" 
                    className="text-muted-foreground hover:text-white transition-colors"
                    data-testid="nav-create-listing"
                  >
                    Sell
                  </Link>
                  <Link 
                    to="/my-orders" 
                    className="text-muted-foreground hover:text-white transition-colors"
                    data-testid="nav-my-orders"
                  >
                    Orders
                  </Link>
                </>
              )}
            </div>

            {/* Right Side */}
            <div className="flex items-center gap-3">
              {/* Language Selector */}
              <LanguageSelector />
              
              {isConnected ? (
                <>
                  {/* Notification Bell */}
                  <NotificationBell />

                  {/* Balance Display */}
                  <div className="hidden sm:flex items-center gap-2 px-3 py-1.5 rounded-lg bg-white/5 border border-white/10">
                    <span className="text-sm text-muted-foreground">Balance:</span>
                    <span className="text-sm font-mono font-medium text-accent">{balance} XRP</span>
                  </div>

                  {/* User Menu */}
                  <DropdownMenu>
                    <DropdownMenuTrigger asChild>
                      <Button 
                        variant="outline" 
                        className="gap-2 bg-white/5 border-white/10 hover:bg-white/10"
                        data-testid="user-menu-trigger"
                      >
                        <Wallet className="w-4 h-4" />
                        <span className="font-mono text-sm hidden sm:inline">
                          {truncateAddress(walletAddress)}
                        </span>
                      </Button>
                    </DropdownMenuTrigger>
                    <DropdownMenuContent align="end" className="w-56 bg-card border-border">
                      <div className="px-2 py-1.5">
                        <p className="text-sm font-medium">{user?.username}</p>
                        <p className="text-xs text-muted-foreground font-mono">
                          {truncateAddress(walletAddress)}
                        </p>
                      </div>
                      <DropdownMenuSeparator />
                      <DropdownMenuItem 
                        onClick={() => navigate('/buyer-dashboard')}
                        data-testid="menu-buyer-dashboard"
                      >
                        <ShoppingBag className="w-4 h-4 mr-2" />
                        Buyer Dashboard
                      </DropdownMenuItem>
                      <DropdownMenuItem 
                        onClick={() => navigate('/seller-dashboard')}
                        data-testid="menu-seller-dashboard"
                      >
                        <Package className="w-4 h-4 mr-2" />
                        Seller Dashboard
                      </DropdownMenuItem>
                      <DropdownMenuSeparator />
                      <DropdownMenuItem 
                        onClick={() => navigate('/my-orders')}
                        data-testid="menu-my-orders"
                      >
                        <ShoppingBag className="w-4 h-4 mr-2" />
                        My Orders
                      </DropdownMenuItem>
                      <DropdownMenuItem 
                        onClick={() => navigate('/my-listings')}
                        data-testid="menu-my-listings"
                      >
                        <Package className="w-4 h-4 mr-2" />
                        My Listings
                      </DropdownMenuItem>
                      <DropdownMenuItem 
                        onClick={() => navigate('/disputes')}
                        data-testid="menu-disputes"
                      >
                        <AlertTriangle className="w-4 h-4 mr-2" />
                        Disputes
                      </DropdownMenuItem>
                      <DropdownMenuItem 
                        onClick={() => navigate('/profile')}
                        data-testid="menu-profile"
                      >
                        <User className="w-4 h-4 mr-2" />
                        Profile
                      </DropdownMenuItem>
                      {user?.role === 'admin' && (
                        <>
                          <DropdownMenuSeparator />
                          <DropdownMenuItem 
                            onClick={() => navigate('/admin')}
                            data-testid="menu-admin"
                          >
                            <Shield className="w-4 h-4 mr-2" />
                            Admin Dashboard
                          </DropdownMenuItem>
                        </>
                      )}
                      <DropdownMenuSeparator />
                      <DropdownMenuItem 
                        onClick={logout}
                        className="text-destructive"
                        data-testid="menu-logout"
                      >
                        <LogOut className="w-4 h-4 mr-2" />
                        Disconnect
                      </DropdownMenuItem>
                    </DropdownMenuContent>
                  </DropdownMenu>
                </>
              ) : (
                <Button 
                  onClick={() => setIsWalletModalOpen(true)}
                  className="gap-2 bg-primary hover:bg-primary/90 glow-primary"
                  data-testid="connect-wallet-btn"
                >
                  <Wallet className="w-4 h-4" />
                  <span className="hidden sm:inline">Connect Wallet</span>
                  <span className="sm:hidden">Connect</span>
                </Button>
              )}

              {/* Mobile Menu Button */}
              <Button
                variant="ghost"
                size="icon"
                className="md:hidden"
                onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
                data-testid="mobile-menu-btn"
              >
                {isMobileMenuOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
              </Button>
            </div>
          </div>
        </div>

        {/* Mobile Menu */}
        {isMobileMenuOpen && (
          <div className="md:hidden border-t border-white/5 bg-background/95 backdrop-blur-xl">
            <div className="px-4 py-4 space-y-3">
              <Link 
                to="/marketplace" 
                className="block py-2 text-muted-foreground hover:text-white"
                onClick={() => setIsMobileMenuOpen(false)}
              >
                Marketplace
              </Link>
              {isConnected && (
                <>
                  <Link 
                    to="/create-listing" 
                    className="block py-2 text-muted-foreground hover:text-white"
                    onClick={() => setIsMobileMenuOpen(false)}
                  >
                    Sell Item
                  </Link>
                  <Link 
                    to="/my-orders" 
                    className="block py-2 text-muted-foreground hover:text-white"
                    onClick={() => setIsMobileMenuOpen(false)}
                  >
                    My Orders
                  </Link>
                  <Link 
                    to="/my-listings" 
                    className="block py-2 text-muted-foreground hover:text-white"
                    onClick={() => setIsMobileMenuOpen(false)}
                  >
                    My Listings
                  </Link>
                  <div className="pt-2 border-t border-white/10">
                    <p className="text-sm text-muted-foreground">Balance</p>
                    <p className="font-mono font-medium text-accent">{balance} XRP</p>
                  </div>
                </>
              )}
            </div>
          </div>
        )}
      </nav>

      <WalletModal 
        isOpen={isWalletModalOpen} 
        onClose={() => setIsWalletModalOpen(false)} 
      />
    </>
  );
};

export default Navbar;
