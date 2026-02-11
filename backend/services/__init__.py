"""
Services module - Business logic
"""
from .websocket import ConnectionManager, WSEventType, ws_manager
from .email import EmailTemplates, send_email_notification, EMAIL_ENABLED
from .behavior import (
    AgentBehaviorSignal, 
    log_agent_behavior, 
    get_reputation_impact
)
from .alerts import (
    send_tier_limit_alert,
    send_rate_limit_alert,
    send_payment_alert
)

__all__ = [
    'ConnectionManager', 'WSEventType', 'ws_manager',
    'EmailTemplates', 'send_email_notification', 'EMAIL_ENABLED',
    'AgentBehaviorSignal', 'log_agent_behavior', 'get_reputation_impact',
    'send_tier_limit_alert', 'send_rate_limit_alert', 'send_payment_alert'
]
