import React, { createContext, useContext, useState, useCallback, useEffect, useRef } from 'react';
import { api } from '../lib/api';

const WalletContext = createContext(null);

const API = `${process.env.REACT_APP_BACKEND_URL}/api`;

export const WalletProvider = ({ children }) => {
  const [walletAddress, setWalletAddress] = useState(null);
  const [user, setUser] = useState(null);
  const [token, setToken] = useState(() => localStorage.getItem('xrpl_token'));
  const [balance, setBalance] = useState('0');
  const [isConnecting, setIsConnecting] = useState(false);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  const initialized = useRef(false);

  // Load user on mount if token exists
  useEffect(() => {
    if (!initialized.current) {
      initialized.current = true;
      const storedToken = localStorage.getItem('xrpl_token');
      if (storedToken) {
        fetchUser(storedToken);
      } else {
        setIsLoading(false);
      }
    }
  }, []);

  const fetchUser = async (authToken) => {
    const tokenToUse = authToken || token;
    if (!tokenToUse) {
      setIsLoading(false);
      return;
    }
    
    try {
      const response = await fetch(`${API}/auth/me`, {
        headers: { 'Authorization': `Bearer ${tokenToUse}` }
      });
      if (response.ok) {
        const userData = await response.json();
        setUser(userData);
        setWalletAddress(userData.wallet_address);
        setToken(tokenToUse);
        // Fetch balance
        fetchBalance(userData.wallet_address);
      } else {
        // Token invalid, clear it
        logout();
      }
    } catch (err) {
      console.error('Failed to fetch user:', err);
      logout();
    } finally {
      setIsLoading(false);
    }
  };

  const fetchBalance = async (address) => {
    if (!address) return;
    try {
      const result = await api.getXRPLBalance(address);
      if (result.success) {
        setBalance(result.balance_xrp);
      }
    } catch (err) {
      console.error('Failed to fetch balance:', err);
      // Set a default balance for testnet wallets
      setBalance('1000');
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
      
      // Update state
      setToken(data.access_token);
      setUser(data.user);
      setWalletAddress(data.user.wallet_address);
      
      // Persist token
      localStorage.setItem('xrpl_token', data.access_token);
      
      // Fetch balance
      fetchBalance(address);
      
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
      await fetchUser(token);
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
    isLoading,
    error,
    isConnected: !!walletAddress && !!user,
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
