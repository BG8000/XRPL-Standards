import React, { createContext, useContext, useState, useCallback, useEffect } from 'react';
import { api } from '../lib/api';

const WalletContext = createContext(null);

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export const WalletProvider = ({ children }) => {
  const [walletAddress, setWalletAddress] = useState(null);
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(localStorage.getItem('xrpl_token'));
  const [walletSeed, setWalletSeed] = useState(localStorage.getItem('xrpl_seed'));
  const [balance, setBalance] = useState('0');
  const [isConnecting, setIsConnecting] = useState(false);
  const [error, setError] = useState(null);

  // Load user on mount if token exists
  useEffect(() => {
    if (token) {
      fetchUser();
    }
  }, []);

  const fetchUser = async () => {
    try {
      const response = await fetch(`${API}/auth/me`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (response.ok) {
        const userData = await response.json();
        setUser(userData);
        setWalletAddress(userData.wallet_address);
        // Fetch real balance from XRPL
        fetchBalance(userData.wallet_address);
      } else {
        logout();
      }
    } catch (err) {
      console.error('Failed to fetch user:', err);
      logout();
    }
  };

  const fetchBalance = async (address) => {
    try {
      const result = await api.getXRPLBalance(address);
      if (result.success) {
        setBalance(result.balance_xrp);
      }
    } catch (err) {
      console.error('Failed to fetch balance:', err);
      // Fallback for accounts that may not be activated yet
      setBalance('0');
    }
  };

  const connectWallet = useCallback(async (address, username) => {
    setIsConnecting(true);
    setError(null);
    
    try {
      const response = await fetch(`${API}/auth/connect`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          wallet_address: address,
          username: username || undefined
        })
      });

      if (!response.ok) {
        throw new Error('Failed to connect wallet');
      }

      const data = await response.json();
      setToken(data.access_token);
      setUser(data.user);
      setWalletAddress(data.user.wallet_address);
      localStorage.setItem('xrpl_token', data.access_token);
      
      // Fetch real balance from XRPL
      await fetchBalance(address);
      
      return data;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setIsConnecting(false);
    }
  }, []);

  const logout = useCallback(() => {
    setWalletAddress(null);
    setUser(null);
    setToken(null);
    setWalletSeed(null);
    setBalance('0');
    localStorage.removeItem('xrpl_token');
    localStorage.removeItem('xrpl_seed');
  }, []);

  const updateBalance = useCallback((newBalance) => {
    setBalance(newBalance);
  }, []);

  const refreshBalance = useCallback(async () => {
    if (walletAddress) {
      await fetchBalance(walletAddress);
    }
  }, [walletAddress]);

  const refreshUser = useCallback(async () => {
    if (token) {
      await fetchUser();
    }
  }, [token]);

  const getSeed = useCallback(() => {
    return localStorage.getItem('xrpl_seed');
  }, []);

  const value = {
    walletAddress,
    user,
    token,
    balance,
    isConnecting,
    error,
    isConnected: !!walletAddress,
    connectWallet,
    logout,
    updateBalance,
    refreshBalance,
    refreshUser,
    setError,
    getSeed
  };

  return (
    <WalletContext.Provider value={value}>
      {children}
    </WalletContext.Provider>
  );
};

export const useWallet = () => {
  const context = useContext(WalletContext);
  if (!context) {
    throw new Error('useWallet must be used within a WalletProvider');
  }
  return context;
};

export default WalletContext;
