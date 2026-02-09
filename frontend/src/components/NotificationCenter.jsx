import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Bell, X, Wifi, WifiOff, DollarSign, AlertTriangle, Zap, Server, CheckCircle } from 'lucide-react';
import { Button } from './ui/button';
import { Badge } from './ui/badge';

const eventIcons = {
  tool_usage: Zap,
  payment_received: DollarSign,
  error: AlertTriangle,
  limit_threshold: AlertTriangle,
  service_status: Server,
  new_agent: Server,
  connected: CheckCircle
};

const eventColors = {
  tool_usage: 'text-primary',
  payment_received: 'text-green-400',
  error: 'text-red-400',
  limit_threshold: 'text-yellow-400',
  service_status: 'text-blue-400',
  new_agent: 'text-secondary',
  connected: 'text-green-400'
};

export function NotificationCenter({ isConnected, events, onClear }) {
  const { t } = useTranslation();
  const [isOpen, setIsOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    if (events.length > 0 && !isOpen) {
      setUnreadCount(prev => prev + 1);
    }
  }, [events.length, isOpen]);

  const handleOpen = () => {
    setIsOpen(true);
    setUnreadCount(0);
  };

  const handleClose = () => {
    setIsOpen(false);
  };

  const formatTime = (timestamp) => {
    try {
      return new Date(timestamp).toLocaleTimeString();
    } catch {
      return '';
    }
  };

  const getEventTitle = (type) => {
    const titles = {
      tool_usage: t('notifications.toolUsage'),
      payment_received: t('notifications.paymentReceived'),
      error: t('notifications.error'),
      limit_threshold: t('notifications.limitThreshold'),
      service_status: t('notifications.serviceStatus'),
      new_agent: t('notifications.newAgent'),
      connected: t('notifications.connected')
    };
    return titles[type] || type;
  };

  return (
    <div className="relative">
      {/* Notification Bell */}
      <Button
        variant="ghost"
        size="sm"
        className="relative"
        onClick={handleOpen}
        data-testid="notification-bell"
      >
        <Bell className="w-5 h-5" />
        {unreadCount > 0 && (
          <span className="absolute -top-1 -right-1 w-5 h-5 bg-red-500 rounded-full text-xs flex items-center justify-center text-white">
            {unreadCount > 9 ? '9+' : unreadCount}
          </span>
        )}
        {/* Connection status indicator */}
        <span className={`absolute bottom-0 right-0 w-2 h-2 rounded-full ${isConnected ? 'bg-green-500' : 'bg-red-500'}`} />
      </Button>

      {/* Notification Panel */}
      {isOpen && (
        <div className="absolute right-0 top-12 w-96 max-h-[500px] glass border border-white/10 rounded-xl shadow-2xl z-50 overflow-hidden" data-testid="notification-panel">
          {/* Header */}
          <div className="p-4 border-b border-white/10 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <h3 className="font-chivo font-bold uppercase text-sm">{t('notifications.title')}</h3>
              <Badge variant="outline" className={`text-xs ${isConnected ? 'border-green-500/50 text-green-400' : 'border-red-500/50 text-red-400'}`}>
                {isConnected ? <Wifi className="w-3 h-3 mr-1" /> : <WifiOff className="w-3 h-3 mr-1" />}
                {isConnected ? 'Live' : 'Offline'}
              </Badge>
            </div>
            <div className="flex items-center gap-2">
              {events.length > 0 && (
                <Button variant="ghost" size="sm" onClick={onClear} className="text-xs">
                  Clear
                </Button>
              )}
              <Button variant="ghost" size="sm" onClick={handleClose}>
                <X className="w-4 h-4" />
              </Button>
            </div>
          </div>

          {/* Events List */}
          <div className="max-h-[400px] overflow-y-auto">
            {events.length === 0 ? (
              <div className="p-8 text-center text-muted-foreground">
                <Bell className="w-8 h-8 mx-auto mb-2 opacity-30" />
                <p className="text-sm">{t('common.noData')}</p>
              </div>
            ) : (
              <div className="divide-y divide-white/5">
                {events.map((event, idx) => {
                  const Icon = eventIcons[event.type] || Bell;
                  const colorClass = eventColors[event.type] || 'text-muted-foreground';
                  
                  return (
                    <div key={idx} className="p-3 hover:bg-white/5 transition-colors">
                      <div className="flex items-start gap-3">
                        <div className={`w-8 h-8 rounded-full bg-white/5 flex items-center justify-center flex-shrink-0 ${colorClass}`}>
                          <Icon className="w-4 h-4" />
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center justify-between gap-2">
                            <span className={`font-medium text-sm ${colorClass}`}>
                              {getEventTitle(event.type)}
                            </span>
                            <span className="text-xs text-muted-foreground">
                              {formatTime(event.timestamp)}
                            </span>
                          </div>
                          <div className="text-xs text-muted-foreground mt-1">
                            {event.data?.service_name && (
                              <span className="mr-2">Service: {event.data.service_name}</span>
                            )}
                            {event.data?.amount !== undefined && (
                              <span className="text-green-400">{event.data.amount} credits</span>
                            )}
                            {event.data?.message && (
                              <p className="mt-1">{event.data.message}</p>
                            )}
                            {event.data?.agent_id && (
                              <p className="font-mono text-xs opacity-50 truncate">
                                Agent: {event.data.agent_id.slice(0, 16)}...
                              </p>
                            )}
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

export default NotificationCenter;
