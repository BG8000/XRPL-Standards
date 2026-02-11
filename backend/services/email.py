"""Email notification service"""
import logging
from typing import Optional
from config import RESEND_API_KEY, SENDER_EMAIL

logger = logging.getLogger(__name__)

EMAIL_ENABLED = bool(RESEND_API_KEY)


class EmailTemplates:
    """Email template generator"""
    
    @staticmethod
    def tier_limit_alert(agent_id: str, tier_name: str, usage_type: str, 
                         current: float, limit: float, percent: float) -> dict:
        return {
            "subject": f"⚠️ Agent Tier Limit Warning - {usage_type.title()}",
            "html": f"""
            <h2>Tier Limit Alert</h2>
            <p>Agent <strong>{agent_id}</strong> on tier <strong>{tier_name}</strong> 
            is approaching the {usage_type} limit.</p>
            <ul>
                <li>Current Usage: {current}</li>
                <li>Limit: {limit}</li>
                <li>Usage: {percent:.1f}%</li>
            </ul>
            <p>Consider upgrading to a higher tier to avoid service interruption.</p>
            """
        }
    
    @staticmethod
    def rate_limit_alert(service_id: str, service_name: str, 
                         current: int, limit: int, period: str) -> dict:
        return {
            "subject": f"⚠️ Rate Limit Warning - {service_name}",
            "html": f"""
            <h2>Rate Limit Alert</h2>
            <p>Service <strong>{service_name}</strong> ({service_id}) is approaching 
            the rate limit.</p>
            <ul>
                <li>Current: {current} requests</li>
                <li>Limit: {limit} requests per {period}</li>
            </ul>
            """
        }
    
    @staticmethod
    def payment_received(service_name: str, amount: float, 
                         provider_amount: float, transaction_id: str) -> dict:
        return {
            "subject": f"💰 Payment Received - {service_name}",
            "html": f"""
            <h2>Payment Received</h2>
            <p>A payment has been processed for your service <strong>{service_name}</strong>.</p>
            <ul>
                <li>Amount: {amount} credits</li>
                <li>Your Share: {provider_amount} credits</li>
                <li>Transaction ID: {transaction_id}</li>
            </ul>
            """
        }


async def send_email_notification(
    to_email: str,
    subject: str,
    html: str,
    from_email: Optional[str] = None
) -> bool:
    """Send email notification via Resend API"""
    if not EMAIL_ENABLED:
        logger.info(f"Email disabled - would send to {to_email}: {subject}")
        return False
    
    try:
        import resend
        resend.api_key = RESEND_API_KEY
        
        params = {
            "from": from_email or SENDER_EMAIL,
            "to": [to_email],
            "subject": subject,
            "html": html
        }
        
        email = resend.Emails.send(params)
        logger.info(f"Email sent to {to_email}: {email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {e}")
        return False
