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

  async getMyDisputes() {
    const res = await fetch(`${API}/my/disputes`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Failed to fetch disputes');
    return res.json();
  },

  async getDispute(id) {
    const res = await fetch(`${API}/disputes/${id}`, {
      headers: getAuthHeaders()
    });
    if (!res.ok) throw new Error('Dispute not found');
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

  // Categories
  async getCategories() {
    const res = await fetch(`${API}/categories`);
    if (!res.ok) throw new Error('Failed to fetch categories');
    return res.json();
  }
};

export default api;
