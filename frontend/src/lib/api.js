const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

const getAuthHeaders = () => {
  const token = localStorage.getItem('xrpl_token');
  return token ? { 'Authorization': `Bearer ${token}` } : {};
};

export const api = {
  // Auth
  async connectWallet(walletAddress, username) {
    const res = await fetch(`${API}/auth/connect`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ wallet_address: walletAddress, username })
    });
    if (!res.ok) throw new Error('Connection failed');
    return res.json();
  },

  async getMe() {
    const res = await fetch(`${API}/auth/me`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Not authenticated');
    return res.json();
  },

  async becomeSeller() {
    const res = await fetch(`${API}/auth/become-seller`, {
      method: 'POST',
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to become seller');
    return res.json();
  },

  async updateProfile(data) {
    const params = new URLSearchParams();
    if (data.username) params.set('username', data.username);
    if (data.email) params.set('email', data.email);
    
    const res = await fetch(`${API}/auth/profile?${params}`, {
      method: 'PUT',
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to update profile');
    return res.json();
  },

  // Listings
  async getListings(params = {}) {
    const queryParams = new URLSearchParams(params).toString();
    const res = await fetch(`${API}/listings?${queryParams}`);
    if (!res.ok) throw new Error('Failed to fetch listings');
    return res.json();
  },

  async getFeaturedListings() {
    const res = await fetch(`${API}/listings/featured`);
    if (!res.ok) throw new Error('Failed to fetch featured listings');
    return res.json();
  },

  async getListing(id) {
    const res = await fetch(`${API}/listings/${id}`);
    if (!res.ok) throw new Error('Listing not found');
    return res.json();
  },

  // Platform Config
  async getPlatformConfig() {
    const res = await fetch(`${API}/config/platform`);
    if (!res.ok) throw new Error('Failed to fetch platform config');
    return res.json();
  },

  // Currency Support
  async getCurrencies() {
    const res = await fetch(`${API}/currencies`);
    if (!res.ok) throw new Error('Failed to fetch currencies');
    return res.json();
  },

  async getCurrencyInfo(currencyCode) {
    const res = await fetch(`${API}/currencies/${currencyCode}`);
    if (!res.ok) throw new Error('Failed to fetch currency info');
    return res.json();
  },

  async convertCurrency(fromCurrency, toCurrency, amount) {
    const res = await fetch(`${API}/currencies/convert/${fromCurrency}/${toCurrency}?amount=${amount}`);
    if (!res.ok) throw new Error('Failed to convert currency');
    return res.json();
  },

  // Bond Management
  async getBondConfig() {
    const res = await fetch(`${API}/config/bond`);
    if (!res.ok) throw new Error('Failed to fetch bond config');
    return res.json();
  },

  async payListingBond(listingId, txHash = null) {
    const params = txHash ? `?tx_hash=${txHash}` : '';
    const res = await fetch(`${API}/listings/${listingId}/pay-bond${params}`, {
      method: 'POST',
      headers: getAuthHeaders()
    });
    if (!res.ok) {
      const error = await res.json();
      throw new Error(error.detail || 'Failed to pay bond');
    }
    return res.json();
  },

  async releaseListingBond(listingId) {
    const res = await fetch(`${API}/listings/${listingId}/release-bond`, {
      method: 'POST',
      headers: getAuthHeaders()
    });
    if (!res.ok) {
      const error = await res.json();
      throw new Error(error.detail || 'Failed to release bond');
    }
    return res.json();
  },

  async getMyBonds() {
    const res = await fetch(`${API}/my/bonds`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to fetch bonds');
    return res.json();
  },

  async createListing(listing) {
    const res = await fetch(`${API}/listings`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
      body: JSON.stringify(listing)
    });
    if (!res.ok) throw new Error('Failed to create listing');
    return res.json();
  },

  async updateListing(id, listing) {
    const res = await fetch(`${API}/listings/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
      body: JSON.stringify(listing)
    });
    if (!res.ok) throw new Error('Failed to update listing');
    return res.json();
  },

  async deleteListing(id) {
    const res = await fetch(`${API}/listings/${id}`, {
      method: 'DELETE',
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to delete listing');
    return res.json();
  },

  async getMyListings() {
    const res = await fetch(`${API}/my/listings`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to fetch listings');
    return res.json();
  },

  // Orders
  async createOrder(listingId, shippingAddress) {
    const res = await fetch(`${API}/orders`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
      body: JSON.stringify({ listing_id: listingId, shipping_address: shippingAddress })
    });
    if (!res.ok) throw new Error('Failed to create order');
    return res.json();
  },

  async getOrder(id) {
    const res = await fetch(`${API}/orders/${id}`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Order not found');
    return res.json();
  },

  async getMyOrders() {
    const res = await fetch(`${API}/my/orders`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to fetch orders');
    return res.json();
  },

  async getMySales() {
    const res = await fetch(`${API}/my/sales`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to fetch sales');
    return res.json();
  },

  // Shipping
  async getShippingCarriers() {
    const res = await fetch(`${API}/shipping/carriers`);
    if (!res.ok) throw new Error('Failed to fetch carriers');
    return res.json();
  },

  async trackShipment(carrier, trackingNumber) {
    const res = await fetch(`${API}/shipping/track/${carrier}/${trackingNumber}`);
    if (!res.ok) throw new Error('Failed to track shipment');
    return res.json();
  },

  async updateOrderShipping(orderId, trackingNumber, carrier) {
    const res = await fetch(`${API}/orders/${orderId}/shipping`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
      body: JSON.stringify({ tracking_number: trackingNumber, carrier })
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Failed to update shipping');
    }
    return res.json();
  },

  async getOrderTracking(orderId) {
    const res = await fetch(`${API}/orders/${orderId}/tracking`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to get tracking');
    return res.json();
  },

  async updateOrderStatus(orderId, status, trackingNumber) {
    const res = await fetch(`${API}/orders/${orderId}/status`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
      body: JSON.stringify({ status, tracking_number: trackingNumber })
    });
    if (!res.ok) throw new Error('Failed to update order');
    return res.json();
  },

  async createEscrow(orderId) {
    const res = await fetch(`${API}/orders/${orderId}/escrow/create`, {
      method: 'POST',
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to create escrow');
    return res.json();
  },

  async releaseEscrow(orderId) {
    const res = await fetch(`${API}/orders/${orderId}/escrow/release`, {
      method: 'POST',
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to release escrow');
    return res.json();
  },

  // Disputes
  async createDispute(orderId, reason, evidence) {
    const res = await fetch(`${API}/disputes`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
      body: JSON.stringify({ order_id: orderId, reason, evidence })
    });
    if (!res.ok) throw new Error('Failed to create dispute');
    return res.json();
  },

  // Buyer Dashboard
  async getBuyerDashboard() {
    const res = await fetch(`${API}/buyer/dashboard`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to fetch buyer dashboard');
    return res.json();
  },

  async getMyDisputes() {
    const res = await fetch(`${API}/my/disputes`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to fetch disputes');
    return res.json();
  },

  // Juror System
  async getJurorConfig() {
    const res = await fetch(`${API}/jurors/config`);
    if (!res.ok) throw new Error('Failed to fetch juror config');
    return res.json();
  },

  async getJurorStats() {
    const res = await fetch(`${API}/jurors/stats`);
    if (!res.ok) throw new Error('Failed to fetch juror stats');
    return res.json();
  },

  async getMyJurorStatus() {
    const res = await fetch(`${API}/jurors/me`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to fetch juror status');
    return res.json();
  },

  async stakeToBeJuror(amountXrp) {
    const res = await fetch(`${API}/jurors/stake`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
      body: JSON.stringify({ amount_xrp: amountXrp })
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Failed to stake');
    }
    return res.json();
  },

  async withdrawJurorStake() {
    const res = await fetch(`${API}/jurors/withdraw`, {
      method: 'POST',
      headers: getAuthHeaders()
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Failed to withdraw');
    }
    return res.json();
  },

  async submitJuryVote(disputeId, decision, reasoning) {
    const res = await fetch(`${API}/disputes/${disputeId}/vote`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
      body: JSON.stringify({ decision, reasoning })
    });
    if (!res.ok) {
      const err = await res.json();
      throw new Error(err.detail || 'Failed to submit vote');
    }
    return res.json();
  },

  async getJurorLeaderboard() {
    const res = await fetch(`${API}/jurors/leaderboard`);
    if (!res.ok) throw new Error('Failed to fetch leaderboard');
    return res.json();
  },

  async getDispute(id) {
    const res = await fetch(`${API}/disputes/${id}`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Dispute not found');
    return res.json();
  },

  // Dashboards
  async getSellerDashboard() {
    const res = await fetch(`${API}/seller/dashboard`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to fetch seller dashboard');
    return res.json();
  },

  async getBuyerDashboard() {
    const res = await fetch(`${API}/buyer/dashboard`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to fetch buyer dashboard');
    return res.json();
  },

  // Admin
  async getAdminDisputes() {
    const res = await fetch(`${API}/admin/disputes`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to fetch disputes');
    return res.json();
  },

  async resolveDispute(disputeId, decision, notes) {
    const res = await fetch(`${API}/admin/disputes/${disputeId}/resolve`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
      body: JSON.stringify({ decision, notes })
    });
    if (!res.ok) throw new Error('Failed to resolve dispute');
    return res.json();
  },

  async getAdminStats() {
    const res = await fetch(`${API}/admin/stats`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to fetch stats');
    return res.json();
  },

  async getAdminFees() {
    const res = await fetch(`${API}/admin/fees`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to fetch fee stats');
    return res.json();
  },

  // Categories
  async getCategories() {
    const res = await fetch(`${API}/categories`);
    if (!res.ok) throw new Error('Failed to fetch categories');
    return res.json();
  },

  // XRPL Operations
  async generateXRPLWallet() {
    const res = await fetch(`${API}/xrpl/wallet/generate`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    });
    if (!res.ok) throw new Error('Failed to generate wallet');
    return res.json();
  },

  async getXRPLBalance(address) {
    const res = await fetch(`${API}/xrpl/wallet/${address}/balance`);
    if (!res.ok) throw new Error('Failed to fetch balance');
    return res.json();
  },

  async getXRPLAccountInfo(address) {
    const res = await fetch(`${API}/xrpl/wallet/${address}/info`);
    if (!res.ok) throw new Error('Failed to fetch account info');
    return res.json();
  },

  async getXRPLTransactions(address, limit = 20) {
    const res = await fetch(`${API}/xrpl/wallet/${address}/transactions?limit=${limit}`);
    if (!res.ok) throw new Error('Failed to fetch transactions');
    return res.json();
  },

  async getXRPLEscrows(address) {
    const res = await fetch(`${API}/xrpl/wallet/${address}/escrows`);
    if (!res.ok) throw new Error('Failed to fetch escrows');
    return res.json();
  },

  async createXRPLEscrow(orderId, buyerSeed) {
    const res = await fetch(`${API}/xrpl/escrow/create`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
      body: JSON.stringify({ order_id: orderId, buyer_seed: buyerSeed })
    });
    if (!res.ok) {
      const error = await res.json();
      throw new Error(error.detail || 'Failed to create escrow');
    }
    return res.json();
  },

  async releaseXRPLEscrow(orderId, finisherSeed) {
    const res = await fetch(`${API}/xrpl/escrow/release`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
      body: JSON.stringify({ order_id: orderId, finisher_seed: finisherSeed })
    });
    if (!res.ok) {
      const error = await res.json();
      throw new Error(error.detail || 'Failed to release escrow');
    }
    return res.json();
  },

  // XUMM Wallet Integration
  async createXummSignin() {
    const res = await fetch(`${API}/xumm/signin`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    });
    if (!res.ok) {
      const error = await res.json();
      throw new Error(error.detail || 'Failed to create XUMM signin');
    }
    return res.json();
  },

  async getXummPayloadStatus(payloadUuid) {
    const res = await fetch(`${API}/xumm/payload/${payloadUuid}/status`);
    if (!res.ok) {
      const error = await res.json();
      throw new Error(error.detail || 'Failed to get payload status');
    }
    return res.json();
  },

  async completeXummSignin(payloadUuid) {
    const res = await fetch(`${API}/xumm/signin/complete?payload_uuid=${payloadUuid}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' }
    });
    if (!res.ok) {
      const error = await res.json();
      throw new Error(error.detail || 'Failed to complete signin');
    }
    return res.json();
  },

  async pingXumm() {
    const res = await fetch(`${API}/xumm/ping`);
    return res.json();
  },

  // Auction/Bid Methods
  async placeBid(listingId, amount) {
    const res = await fetch(`${API}/bids`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', ...getAuthHeaders() },
      body: JSON.stringify({ listing_id: listingId, amount })
    });
    if (!res.ok) {
      const error = await res.json();
      throw new Error(error.detail || 'Failed to place bid');
    }
    return res.json();
  },

  async getListingBids(listingId, limit = 20) {
    const res = await fetch(`${API}/bids/listing/${listingId}?limit=${limit}`);
    if (!res.ok) throw new Error('Failed to fetch bids');
    return res.json();
  },

  async getMyBids() {
    const res = await fetch(`${API}/bids/my`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to fetch bids');
    return res.json();
  },

  async getActiveAuctions() {
    const res = await fetch(`${API}/auctions/active`);
    if (!res.ok) throw new Error('Failed to fetch auctions');
    return res.json();
  },

  async getEndingSoonAuctions() {
    const res = await fetch(`${API}/auctions/ending-soon`);
    if (!res.ok) throw new Error('Failed to fetch auctions');
    return res.json();
  },

  async endAuction(listingId) {
    const res = await fetch(`${API}/auctions/${listingId}/end`, {
      method: 'POST',
      headers: getAuthHeaders()
    });
    if (!res.ok) {
      const error = await res.json();
      throw new Error(error.detail || 'Failed to end auction');
    }
    return res.json();
  },

  // Notifications
  async getNotifications(unreadOnly = false, limit = 20) {
    const params = new URLSearchParams();
    if (unreadOnly) params.set('unread_only', 'true');
    params.set('limit', limit.toString());
    
    const res = await fetch(`${API}/notifications?${params}`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to fetch notifications');
    return res.json();
  },

  async getUnreadCount() {
    const res = await fetch(`${API}/notifications/unread-count`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to fetch unread count');
    return res.json();
  },

  async markNotificationRead(notificationId) {
    const res = await fetch(`${API}/notifications/${notificationId}/read`, {
      method: 'PUT',
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to mark notification as read');
    return res.json();
  },

  async markAllNotificationsRead() {
    const res = await fetch(`${API}/notifications/read-all`, {
      method: 'PUT',
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to mark all as read');
    return res.json();
  },

  async deleteNotification(notificationId) {
    const res = await fetch(`${API}/notifications/${notificationId}`, {
      method: 'DELETE',
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to delete notification');
    return res.json();
  }
};

export default api;
