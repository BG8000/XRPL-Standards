import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Button } from '../components/ui/button';
import { Input } from '../components/ui/input';
import { Label } from '../components/ui/label';
import { Textarea } from '../components/ui/textarea';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '../components/ui/select';
import { Card, CardContent, CardHeader, CardTitle } from '../components/ui/card';
import ImageUploader from '../components/ImageUploader';
import { api } from '../lib/api';
import { useWallet } from '../context/WalletContext';
import { toast } from 'sonner';
import { motion } from 'framer-motion';
import {
  ArrowLeft,
  Loader2,
  FileText,
  DollarSign,
  Truck,
  Image as ImageIcon,
  Gavel,
  Tag,
  Clock,
  Shield,
  Lock,
  Coins,
  RefreshCw
} from 'lucide-react';

const CreateListingPage = () => {
  const navigate = useNavigate();
  const { isConnected, isLoading } = useWallet();
  const [categories, setCategories] = useState([]);
  const [bondConfig, setBondConfig] = useState({ bond_amount_xrp: 10 });
  const [currencies, setCurrencies] = useState([]);
  
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [priceXrp, setPriceXrp] = useState('');
  const [category, setCategory] = useState('');
  const [condition, setCondition] = useState('new');
  const [shippingInfo, setShippingInfo] = useState('');
  const [images, setImages] = useState([]);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [errors, setErrors] = useState({});
  
  // Currency fields
  const [selectedCurrency, setSelectedCurrency] = useState('XRP');
  const [priceInCurrency, setPriceInCurrency] = useState('');
  const [convertedXrpPrice, setConvertedXrpPrice] = useState(null);
  const [isConverting, setIsConverting] = useState(false);
  
  // Auction fields
  const [listingType, setListingType] = useState('fixed_price');
  const [startingPrice, setStartingPrice] = useState('');
  const [reservePrice, setReservePrice] = useState('');
  const [bidIncrement, setBidIncrement] = useState('1');
  const [auctionDuration, setAuctionDuration] = useState('24');

  useEffect(() => {
    const loadData = async () => {
      try {
        const [cats, config, currencyData] = await Promise.all([
          api.getCategories(),
          api.getBondConfig(),
          api.getCurrencies()
        ]);
        setCategories(cats);
        setBondConfig(config);
        setCurrencies(currencyData.currencies || []);
      } catch (err) {
        console.error('Failed to load data');
      }
    };
    loadData();
  }, []);

  // Convert currency when price or currency changes
  useEffect(() => {
    const convertPrice = async () => {
      if (selectedCurrency === 'XRP') {
        setConvertedXrpPrice(null);
        return;
      }
      
      const price = listingType === 'fixed_price' ? priceInCurrency : startingPrice;
      if (!price || parseFloat(price) <= 0) {
        setConvertedXrpPrice(null);
        return;
      }
      
      setIsConverting(true);
      try {
        const result = await api.convertCurrency(selectedCurrency, 'XRP', parseFloat(price));
        setConvertedXrpPrice(result.converted_amount);
      } catch (err) {
        console.error('Conversion failed');
      } finally {
        setIsConverting(false);
      }
    };
    
    const debounce = setTimeout(convertPrice, 500);
    return () => clearTimeout(debounce);
  }, [selectedCurrency, priceInCurrency, startingPrice, listingType]);

  const getCurrentCurrency = () => {
    return currencies.find(c => c.code === selectedCurrency) || { symbol: 'XRP', code: 'XRP' };
  }

  const validateForm = () => {
    const newErrors = {};
    if (!title.trim()) newErrors.title = 'Title is required';
    if (!description.trim()) newErrors.description = 'Description is required';
    if (!category) newErrors.category = 'Category is required';
    
    if (listingType === 'fixed_price') {
      const price = selectedCurrency === 'XRP' ? priceXrp : priceInCurrency;
      if (!price || parseFloat(price) <= 0) newErrors.price = 'Valid price is required';
    } else {
      if (!startingPrice || parseFloat(startingPrice) <= 0) newErrors.startingPrice = 'Valid starting price is required';
      if (reservePrice && parseFloat(reservePrice) <= parseFloat(startingPrice)) {
        newErrors.reservePrice = 'Reserve price must be higher than starting price';
      }
      if (!bidIncrement || parseFloat(bidIncrement) <= 0) newErrors.bidIncrement = 'Valid bid increment is required';
    }
    
    setErrors(newErrors);
    return Object.keys(newErrors).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!validateForm()) {
      toast.error('Please fix the errors before submitting');
      return;
    }
    setIsSubmitting(true);
    try {
      const listingData = {
        title,
        description,
        category,
        condition,
        shipping_info: shippingInfo,
        images,
        listing_type: listingType,
        currency: selectedCurrency,
      };
      
      if (listingType === 'fixed_price') {
        if (selectedCurrency === 'XRP') {
          listingData.price_xrp = parseFloat(priceXrp);
        } else {
          listingData.price_in_currency = parseFloat(priceInCurrency);
          listingData.price_xrp = convertedXrpPrice || parseFloat(priceInCurrency);
        }
      } else {
        listingData.starting_price = parseFloat(startingPrice);
        listingData.price_xrp = selectedCurrency === 'XRP' ? parseFloat(startingPrice) : (convertedXrpPrice || parseFloat(startingPrice));
        listingData.price_in_currency = parseFloat(startingPrice);
        listingData.reserve_price = reservePrice ? parseFloat(reservePrice) : null;
        listingData.bid_increment = parseFloat(bidIncrement);
        listingData.auction_duration_hours = parseInt(auctionDuration);
      }
      
      const listing = await api.createListing(listingData);
      toast.success('Listing created! Now pay the seller bond to activate it.');
      // Navigate to listing page where they can pay the bond
      navigate('/listing/' + listing.id, { state: { showBondPayment: true } });
    } catch (err) {
      toast.error(err.message || 'Failed to create listing');
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen pt-24 flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  if (!isConnected) {
    return (
      <div className="min-h-screen pt-24 flex items-center justify-center">
        <Card className="max-w-md w-full mx-4 bg-card border-border">
          <CardContent className="pt-6 text-center">
            <p className="text-muted-foreground mb-4">
              Please connect your wallet to create a listing
            </p>
          </CardContent>
        </Card>
      </div>
    );
  }

  return (
    <div className="min-h-screen pt-24 pb-16" data-testid="create-listing-page">
      <div className="max-w-3xl mx-auto px-4 sm:px-6 lg:px-8">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          className="mb-8"
        >
          <Button
            variant="ghost"
            onClick={() => navigate(-1)}
            className="gap-2 text-muted-foreground hover:text-white mb-4"
          >
            <ArrowLeft className="w-4 h-4" />
            Back
          </Button>
          <h1 className="text-3xl font-bold mb-2">Create Listing</h1>
          <p className="text-muted-foreground">
            List your item for sale with escrow protection
          </p>
        </motion.div>

        <form onSubmit={handleSubmit}>
          <div className="space-y-6">
            {/* Images - Now First */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.1 }}
            >
              <Card className="bg-card border-border">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-lg">
                    <ImageIcon className="w-5 h-5 text-primary" />
                    Product Images
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <ImageUploader 
                    images={images} 
                    setImages={setImages} 
                    maxImages={5}
                  />
                </CardContent>
              </Card>
            </motion.div>

            {/* Basic Info */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
            >
              <Card className="bg-card border-border">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-lg">
                    <FileText className="w-5 h-5 text-primary" />
                    Basic Information
                  </CardTitle>
                </CardHeader>
                <CardContent className="space-y-4">
                  <div className="space-y-2">
                    <Label htmlFor="title">Title *</Label>
                    <Input
                      id="title"
                      placeholder="What are you selling?"
                      value={title}
                      onChange={(e) => setTitle(e.target.value)}
                      className={errors.title ? 'border-destructive' : ''}
                      data-testid="listing-title-input"
                    />
                    {errors.title && <p className="text-sm text-destructive">{errors.title}</p>}
                  </div>

                  <div className="space-y-2">
                    <Label htmlFor="description">Description *</Label>
                    <Textarea
                      id="description"
                      placeholder="Describe your item in detail..."
                      value={description}
                      onChange={(e) => setDescription(e.target.value)}
                      rows={4}
                      className={errors.description ? 'border-destructive' : ''}
                      data-testid="listing-description-input"
                    />
                    {errors.description && <p className="text-sm text-destructive">{errors.description}</p>}
                  </div>

                  <div className="grid grid-cols-2 gap-4">
                    <div className="space-y-2">
                      <Label>Category *</Label>
                      <Select value={category} onValueChange={setCategory}>
                        <SelectTrigger className={errors.category ? 'border-destructive' : ''} data-testid="listing-category-select">
                          <SelectValue placeholder="Select category" />
                        </SelectTrigger>
                        <SelectContent>
                          {categories.map((cat) => (
                            <SelectItem key={cat.id} value={cat.id}>{cat.name}</SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      {errors.category && <p className="text-sm text-destructive">{errors.category}</p>}
                    </div>

                    <div className="space-y-2">
                      <Label>Condition</Label>
                      <Select value={condition} onValueChange={setCondition}>
                        <SelectTrigger data-testid="listing-condition-select">
                          <SelectValue placeholder="Select condition" />
                        </SelectTrigger>
                        <SelectContent>
                          <SelectItem value="new">New</SelectItem>
                          <SelectItem value="like_new">Like New</SelectItem>
                          <SelectItem value="good">Good</SelectItem>
                          <SelectItem value="fair">Fair</SelectItem>
                        </SelectContent>
                      </Select>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </motion.div>

            {/* Listing Type */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.3 }}
            >
              <Card className="bg-card border-border">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-lg">
                    <Tag className="w-5 h-5 text-primary" />
                    Listing Type
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="grid grid-cols-2 gap-4">
                    <button
                      type="button"
                      onClick={() => setListingType('fixed_price')}
                      className={`p-4 rounded-lg border-2 transition-all ${
                        listingType === 'fixed_price'
                          ? 'border-primary bg-primary/10'
                          : 'border-border hover:border-white/30'
                      }`}
                      data-testid="listing-type-fixed"
                    >
                      <DollarSign className={`w-6 h-6 mx-auto mb-2 ${listingType === 'fixed_price' ? 'text-primary' : 'text-muted-foreground'}`} />
                      <p className="font-medium">Fixed Price</p>
                      <p className="text-xs text-muted-foreground mt-1">Sell at a set price</p>
                    </button>
                    <button
                      type="button"
                      onClick={() => setListingType('auction')}
                      className={`p-4 rounded-lg border-2 transition-all ${
                        listingType === 'auction'
                          ? 'border-primary bg-primary/10'
                          : 'border-border hover:border-white/30'
                      }`}
                      data-testid="listing-type-auction"
                    >
                      <Gavel className={`w-6 h-6 mx-auto mb-2 ${listingType === 'auction' ? 'text-primary' : 'text-muted-foreground'}`} />
                      <p className="font-medium">Auction</p>
                      <p className="text-xs text-muted-foreground mt-1">Let buyers bid</p>
                    </button>
                  </div>
                </CardContent>
              </Card>
            </motion.div>

            {/* Pricing - Fixed Price */}
            {listingType === 'fixed_price' && (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.35 }}
              >
                <Card className="bg-card border-border">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2 text-lg">
                      <DollarSign className="w-5 h-5 text-primary" />
                      Pricing
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    {/* Currency Selection */}
                    <div className="space-y-2">
                      <Label>Currency</Label>
                      <Select value={selectedCurrency} onValueChange={setSelectedCurrency}>
                        <SelectTrigger data-testid="currency-select">
                          <Coins className="w-4 h-4 mr-2 text-muted-foreground" />
                          <SelectValue placeholder="Select currency" />
                        </SelectTrigger>
                        <SelectContent>
                          {currencies.map((curr) => (
                            <SelectItem key={curr.code} value={curr.code}>
                              <span className="flex items-center gap-2">
                                <span>{curr.icon}</span>
                                <span>{curr.name}</span>
                                <span className="text-muted-foreground">({curr.symbol})</span>
                              </span>
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                      {selectedCurrency !== 'XRP' && (
                        <p className="text-xs text-muted-foreground">
                          Payment will be settled in XRP on the XRPL
                        </p>
                      )}
                    </div>
                    
                    {/* Price Input */}
                    <div className="space-y-2">
                      <Label htmlFor="price">Price ({getCurrentCurrency().symbol}) *</Label>
                      <div className="relative">
                        <Input
                          id="price"
                          type="number"
                          step="0.01"
                          min="0"
                          placeholder="0.00"
                          value={selectedCurrency === 'XRP' ? priceXrp : priceInCurrency}
                          onChange={(e) => {
                            if (selectedCurrency === 'XRP') {
                              setPriceXrp(e.target.value);
                            } else {
                              setPriceInCurrency(e.target.value);
                            }
                          }}
                          className={errors.price ? 'border-destructive pr-16' : 'pr-16'}
                          data-testid="listing-price-input"
                        />
                        <span className="absolute right-3 top-1/2 -translate-y-1/2 text-accent font-mono">
                          {getCurrentCurrency().symbol}
                        </span>
                      </div>
                      {errors.price && <p className="text-sm text-destructive">{errors.price}</p>}
                    </div>
                    
                    {/* XRP Conversion Display */}
                    {selectedCurrency !== 'XRP' && (priceInCurrency || convertedXrpPrice) && (
                      <div className="p-3 rounded-lg bg-primary/10 border border-primary/20">
                        <div className="flex items-center justify-between">
                          <span className="text-sm text-muted-foreground flex items-center gap-2">
                            {isConverting ? (
                              <RefreshCw className="w-4 h-4 animate-spin" />
                            ) : (
                              <Coins className="w-4 h-4 text-primary" />
                            )}
                            XRP Equivalent
                          </span>
                          <span className="font-bold text-primary">
                            {isConverting ? '...' : `≈ ${convertedXrpPrice?.toFixed(4) || '0'} XRP`}
                          </span>
                        </div>
                        <p className="text-xs text-muted-foreground mt-1">
                          Buyers will pay this amount in XRP
                        </p>
                      </div>
                    )}
                  </CardContent>
                </Card>
              </motion.div>
            )}

            {/* Auction Settings */}
            {listingType === 'auction' && (
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.35 }}
              >
                <Card className="bg-card border-border">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2 text-lg">
                      <Gavel className="w-5 h-5 text-primary" />
                      Auction Settings
                    </CardTitle>
                  </CardHeader>
                  <CardContent className="space-y-4">
                    {/* Currency Selection for Auction */}
                    <div className="space-y-2">
                      <Label>Currency</Label>
                      <Select value={selectedCurrency} onValueChange={setSelectedCurrency}>
                        <SelectTrigger data-testid="auction-currency-select">
                          <Coins className="w-4 h-4 mr-2 text-muted-foreground" />
                          <SelectValue placeholder="Select currency" />
                        </SelectTrigger>
                        <SelectContent>
                          {currencies.map((curr) => (
                            <SelectItem key={curr.code} value={curr.code}>
                              <span className="flex items-center gap-2">
                                <span>{curr.icon}</span>
                                <span>{curr.name}</span>
                                <span className="text-muted-foreground">({curr.symbol})</span>
                              </span>
                            </SelectItem>
                          ))}
                        </SelectContent>
                      </Select>
                    </div>
                    
                    <div className="grid grid-cols-2 gap-4">
                      <div className="space-y-2">
                        <Label htmlFor="startingPrice">Starting Price ({getCurrentCurrency().symbol}) *</Label>
                        <div className="relative">
                          <Input
                            id="startingPrice"
                            type="number"
                            step="0.01"
                            min="0"
                            placeholder="0.00"
                            value={startingPrice}
                            onChange={(e) => setStartingPrice(e.target.value)}
                            className={errors.startingPrice ? 'border-destructive pr-16' : 'pr-16'}
                            data-testid="auction-starting-price-input"
                          />
                          <span className="absolute right-3 top-1/2 -translate-y-1/2 text-accent font-mono text-sm">
                            {getCurrentCurrency().symbol}
                          </span>
                        </div>
                        {errors.startingPrice && <p className="text-sm text-destructive">{errors.startingPrice}</p>}
                      </div>
                      
                      <div className="space-y-2">
                        <Label htmlFor="reservePrice">Reserve Price (Optional)</Label>
                        <div className="relative">
                          <Input
                            id="reservePrice"
                            type="number"
                            step="0.01"
                            min="0"
                            placeholder="0.00"
                            value={reservePrice}
                            onChange={(e) => setReservePrice(e.target.value)}
                            className={errors.reservePrice ? 'border-destructive pr-16' : 'pr-16'}
                            data-testid="auction-reserve-price-input"
                          />
                          <span className="absolute right-3 top-1/2 -translate-y-1/2 text-accent font-mono text-sm">
                            {getCurrentCurrency().symbol}
                          </span>
                        </div>
                        {errors.reservePrice && <p className="text-sm text-destructive">{errors.reservePrice}</p>}
                        <p className="text-xs text-muted-foreground">Minimum price to sell</p>
                      </div>
                    </div>
                    
                    {/* XRP Conversion for Auction */}
                    {selectedCurrency !== 'XRP' && (startingPrice || convertedXrpPrice) && (
                      <div className="p-3 rounded-lg bg-primary/10 border border-primary/20">
                        <div className="flex items-center justify-between">
                          <span className="text-sm text-muted-foreground flex items-center gap-2">
                            {isConverting ? (
                              <RefreshCw className="w-4 h-4 animate-spin" />
                            ) : (
                              <Coins className="w-4 h-4 text-primary" />
                            )}
                            Starting Price in XRP
                          </span>
                          <span className="font-bold text-primary">
                            {isConverting ? '...' : `≈ ${convertedXrpPrice?.toFixed(4) || '0'} XRP`}
                          </span>
                        </div>
                      </div>
                    )}
                    
                    <div className="grid grid-cols-2 gap-4">
                      <div className="space-y-2">
                        <Label htmlFor="bidIncrement">Bid Increment ({getCurrentCurrency().symbol}) *</Label>
                        <div className="relative">
                          <Input
                            id="bidIncrement"
                            type="number"
                            step="0.1"
                            min="0.1"
                            placeholder="1"
                            value={bidIncrement}
                            onChange={(e) => setBidIncrement(e.target.value)}
                            className={errors.bidIncrement ? 'border-destructive pr-16' : 'pr-16'}
                            data-testid="auction-bid-increment-input"
                          />
                          <span className="absolute right-3 top-1/2 -translate-y-1/2 text-accent font-mono text-sm">
                            {getCurrentCurrency().symbol}
                          </span>
                        </div>
                        {errors.bidIncrement && <p className="text-sm text-destructive">{errors.bidIncrement}</p>}
                      </div>
                      
                      <div className="space-y-2">
                        <Label>Auction Duration</Label>
                        <Select value={auctionDuration} onValueChange={setAuctionDuration}>
                          <SelectTrigger data-testid="auction-duration-select">
                            <Clock className="w-4 h-4 mr-2 text-muted-foreground" />
                            <SelectValue placeholder="Select duration" />
                          </SelectTrigger>
                          <SelectContent>
                            <SelectItem value="1">1 Hour</SelectItem>
                            <SelectItem value="6">6 Hours</SelectItem>
                            <SelectItem value="12">12 Hours</SelectItem>
                            <SelectItem value="24">1 Day</SelectItem>
                            <SelectItem value="72">3 Days</SelectItem>
                            <SelectItem value="168">7 Days</SelectItem>
                          </SelectContent>
                        </Select>
                      </div>
                    </div>
                    
                    <div className="p-3 rounded-lg bg-amber-500/10 border border-amber-500/20">
                      <p className="text-sm text-amber-400">
                        <strong>Note:</strong> Once an auction starts, you cannot modify the starting price or duration. 
                        The auction will automatically end when the timer expires.
                      </p>
                    </div>
                  </CardContent>
                </Card>
              </motion.div>
            )}

            {/* Shipping */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.4 }}
            >
              <Card className="bg-card border-border">
                <CardHeader>
                  <CardTitle className="flex items-center gap-2 text-lg">
                    <Truck className="w-5 h-5 text-primary" />
                    Shipping
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <div className="space-y-2">
                    <Label htmlFor="shipping">Shipping Information</Label>
                    <Textarea
                      id="shipping"
                      placeholder="Describe shipping options, estimated delivery times, countries you ship to..."
                      value={shippingInfo}
                      onChange={(e) => setShippingInfo(e.target.value)}
                      rows={3}
                      data-testid="listing-shipping-input"
                    />
                  </div>
                </CardContent>
              </Card>
            </motion.div>

            {/* Seller Bond Notice */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.45 }}
            >
              <Card className="bg-amber-500/10 border-amber-500/20">
                <CardContent className="pt-6">
                  <div className="flex items-start gap-4">
                    <div className="w-10 h-10 rounded-full bg-amber-500/20 flex items-center justify-center flex-shrink-0">
                      <Shield className="w-5 h-5 text-amber-400" />
                    </div>
                    <div className="flex-1">
                      <h3 className="font-semibold text-amber-400 mb-1">Seller Bond Required</h3>
                      <p className="text-sm text-muted-foreground mb-3">
                        A refundable bond of <span className="text-amber-400 font-bold">{bondConfig.bond_amount_xrp} XRP</span> is 
                        required to activate your listing. This protects buyers and ensures seller commitment.
                      </p>
                      <div className="flex flex-wrap gap-4 text-xs text-muted-foreground">
                        <div className="flex items-center gap-1">
                          <Lock className="w-3 h-3" />
                          <span>Locked until sale or cancellation</span>
                        </div>
                        <div className="flex items-center gap-1">
                          <DollarSign className="w-3 h-3" />
                          <span>Fully refundable</span>
                        </div>
                      </div>
                    </div>
                  </div>
                </CardContent>
              </Card>
            </motion.div>

            {/* Submit Buttons */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.5 }}
              className="flex gap-4"
            >
              <Button type="button" variant="outline" onClick={() => navigate(-1)} className="flex-1">
                Cancel
              </Button>
              <Button
                type="submit"
                disabled={isSubmitting}
                className="flex-1 bg-primary hover:bg-primary/90 glow-primary"
                data-testid="create-listing-submit-btn"
              >
                {isSubmitting ? (
                  <Loader2 className="w-4 h-4 animate-spin" />
                ) : listingType === 'auction' ? (
                  <>
                    <Gavel className="w-4 h-4 mr-2" />
                    Start Auction
                  </>
                ) : (
                  'Create Listing'
                )}
              </Button>
            </motion.div>
          </div>
        </form>
      </div>
    </div>
  );
};

export default CreateListingPage;
