import { useState, useEffect, useRef, useCallback } from 'react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
// Convert http(s) to ws(s)
const WS_URL = BACKEND_URL?.replace(/^http/, 'ws');

export function useWebSocket(sessionToken, isAdmin = false) {
  const [isConnected, setIsConnected] = useState(false);
  const [lastEvent, setLastEvent] = useState(null);
  const [events, setEvents] = useState([]);
  const wsRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);
  const pingIntervalRef = useRef(null);

  const connect = useCallback(() => {
    if (!sessionToken || wsRef.current?.readyState === WebSocket.OPEN) return;

    const endpoint = isAdmin ? 'admin' : 'provider';
    const wsUrl = `${WS_URL}/ws/${endpoint}/${sessionToken}`;
    
    try {
      wsRef.current = new WebSocket(wsUrl);

      wsRef.current.onopen = () => {
        setIsConnected(true);
        // Start ping interval
        pingIntervalRef.current = setInterval(() => {
          if (wsRef.current?.readyState === WebSocket.OPEN) {
            wsRef.current.send('ping');
          }
        }, 25000);
      };

      wsRef.current.onmessage = (event) => {
        if (event.data === 'pong' || event.data === 'ping') return;
        
        try {
          const data = JSON.parse(event.data);
          setLastEvent(data);
          setEvents(prev => [data, ...prev].slice(0, 50)); // Keep last 50 events
        } catch (e) {
          console.error('Failed to parse WebSocket message:', e);
        }
      };

      wsRef.current.onclose = () => {
        setIsConnected(false);
        if (pingIntervalRef.current) {
          clearInterval(pingIntervalRef.current);
        }
        // Attempt reconnect after 3 seconds
        reconnectTimeoutRef.current = setTimeout(() => {
          connect();
        }, 3000);
      };

      wsRef.current.onerror = (error) => {
        console.error('WebSocket error:', error);
      };
    } catch (error) {
      console.error('Failed to create WebSocket:', error);
    }
  }, [sessionToken, isAdmin]);

  const disconnect = useCallback(() => {
    if (reconnectTimeoutRef.current) {
      clearTimeout(reconnectTimeoutRef.current);
    }
    if (pingIntervalRef.current) {
      clearInterval(pingIntervalRef.current);
    }
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    setIsConnected(false);
  }, []);

  const clearEvents = useCallback(() => {
    setEvents([]);
    setLastEvent(null);
  }, []);

  useEffect(() => {
    if (sessionToken) {
      connect();
    }
    return () => {
      disconnect();
    };
  }, [sessionToken, connect, disconnect]);

  return {
    isConnected,
    lastEvent,
    events,
    clearEvents,
    reconnect: connect
  };
}

export default useWebSocket;
