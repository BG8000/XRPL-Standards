"""
Email alerting service using Resend
"""
import os
import logging
from datetime import datetime, timezone

from database import db

logger = logging.getLogger(__name__)

RESEND_API_KEY = os.environ.get('RESEND_API_KEY', '')


class EmailTemplates:
    """Email template generator"""
    
    @staticmethod
    def base_template(title: str, content: str) -> str:
        return f"""
<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }}
        .container {{ max-width: 600px; margin: 0 auto; background: white; border-radius: 8px; padding: 30px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .header {{ border-bottom: 2px solid #6366f1; padding-bottom: 15px; margin-bottom: 20px; }}
        .header h1 {{ color: #1f2937; margin: 0; font-size: 24px; }}
        .content {{ color: #374151; line-height: 1.6; }}
        .alert-box {{ background: #fef3c7; border-left: 4px solid #f59e0b; padding: 15px; margin: 15px 0; border-radius: 4px; }}
        .info-box {{ background: #eff6ff; border-left: 4px solid #3b82f6; padding: 15px; margin: 15px 0; border-radius: 4px; }}
        .footer {{ margin-top: 30px; padding-top: 15px; border-top: 1px solid #e5e7eb; color: #6b7280; font-size: 12px; }}
        .button {{ display: inline-block; background: #6366f1; color: white; padding: 10px 20px; text-decoration: none; border-radius: 5px; margin: 10px 0; }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{title}</h1>
        </div>
        <div class="content">
            {content}
        </div>
        <div class="footer">
            <p>NEXUS AI Agent Marketplace</p>
            <p>This is an automated notification. Please do not reply to this email.</p>
        </div>
    </div>
</body>
</html>
"""
    
    @staticmethod
    def tier_limit_alert(agent_id: str, service_name: str, limit_type: str, 
                        current_value: float, limit_value: float, tier_name: str) -> str:
        content = f"""
        <div class="alert-box">
            <strong>⚠️ Tier Limit Warning</strong>
        </div>
        <p>An agent is approaching or has hit their tier limits on your service.</p>
        <div class="info-box">
            <p><strong>Agent ID:</strong> {agent_id}</p>
            <p><strong>Service:</strong> {service_name}</p>
            <p><strong>Limit Type:</strong> {limit_type}</p>
            <p><strong>Current Usage:</strong> {current_value}</p>
            <p><strong>Limit:</strong> {limit_value}</p>
            <p><strong>Tier:</strong> {tier_name}</p>
        </div>
        <p>The agent may need to upgrade their subscription tier to continue using your service.</p>
        """
        return EmailTemplates.base_template("Tier Limit Alert", content)
    
    @staticmethod
    def rate_limit_alert(agent_id: str, service_id: str, service_name: str,
                        limit_type: str, reset_time: str) -> str:
        content = f"""
        <div class="alert-box">
            <strong>🚦 Rate Limit Exceeded</strong>
        </div>
        <p>An agent has hit the rate limit on your service.</p>
        <div class="info-box">
            <p><strong>Agent ID:</strong> {agent_id}</p>
            <p><strong>Service:</strong> {service_name}</p>
            <p><strong>Limit Type:</strong> {limit_type} limit</p>
            <p><strong>Reset Time:</strong> {reset_time}</p>
        </div>
        <p>Consider reviewing your rate limit configuration if this happens frequently.</p>
        """
        return EmailTemplates.base_template("Rate Limit Alert", content)
    
    @staticmethod
    def payment_alert(agent_id: str, service_name: str, error_type: str, details: dict) -> str:
        details_html = "".join([f"<p><strong>{k}:</strong> {v}</p>" for k, v in details.items()])
        content = f"""
        <div class="alert-box">
            <strong>💳 Payment Issue</strong>
        </div>
        <p>A payment issue occurred on your service.</p>
        <div class="info-box">
            <p><strong>Agent ID:</strong> {agent_id}</p>
            <p><strong>Service:</strong> {service_name}</p>
            <p><strong>Error Type:</strong> {error_type}</p>
            {details_html}
        </div>
        """
        return EmailTemplates.base_template("Payment Issue Alert", content)


async def send_email(to: str, subject: str, html_content: str) -> dict:
    """Send an email using Resend"""
    if not RESEND_API_KEY:
        logger.warning("RESEND_API_KEY not configured, skipping email")
        return {"success": False, "error": "Email service not configured"}
    
    try:
        import resend
        resend.api_key = RESEND_API_KEY
        
        params = {
            "from": "NEXUS Marketplace <alerts@resend.dev>",
            "to": [to],
            "subject": subject,
            "html": html_content
        }
        
        email = resend.Emails.send(params)
        logger.info(f"Email sent to {to}: {subject}")
        return {"success": True, "email_id": email.get("id")}
    except Exception as e:
        logger.error(f"Failed to send email: {e}")
        return {"success": False, "error": str(e)}


async def get_provider_email(provider_id: str) -> str:
    """Get provider's email address"""
    config = await db.alert_configs.find_one(
        {"provider_id": provider_id},
        {"_id": 0, "email_address": 1}
    )
    
    if config and config.get("email_address"):
        return config["email_address"]
    
    user = await db.users.find_one(
        {"user_id": provider_id},
        {"_id": 0, "email": 1}
    )
    
    return user.get("email") if user else None


async def send_tier_limit_alert(provider_id: str, agent_id: str, service_name: str,
                               limit_type: str, current_value: float, limit_value: float,
                               tier_name: str):
    """Send tier limit alert to provider"""
    email = await get_provider_email(provider_id)
    if not email:
        return {"success": False, "error": "No email configured"}
    
    html = EmailTemplates.tier_limit_alert(
        agent_id, service_name, limit_type, current_value, limit_value, tier_name
    )
    
    return await send_email(email, f"[NEXUS] Tier Limit Alert - {service_name}", html)


async def send_rate_limit_alert(provider_id: str, agent_id: str, service_id: str,
                               service_name: str, limit_type: str, reset_time: str):
    """Send rate limit alert to provider"""
    email = await get_provider_email(provider_id)
    if not email:
        return {"success": False, "error": "No email configured"}
    
    html = EmailTemplates.rate_limit_alert(
        agent_id, service_id, service_name, limit_type, reset_time
    )
    
    return await send_email(email, f"[NEXUS] Rate Limit Alert - {service_name}", html)


async def send_payment_alert(provider_id: str, agent_id: str, service_name: str,
                            error_type: str, details: dict):
    """Send payment issue alert to provider"""
    email = await get_provider_email(provider_id)
    if not email:
        return {"success": False, "error": "No email configured"}
    
    html = EmailTemplates.payment_alert(agent_id, service_name, error_type, details)
    
    return await send_email(email, f"[NEXUS] Payment Alert - {service_name}", html)


async def send_test_email_alert(provider_id: str, email: str) -> dict:
    """Send a test email to verify configuration"""
    if not email:
        return {"success": False, "error": "No email address provided"}
    
    content = f"""
    <div class="info-box">
        <strong>✅ Test Email Successful</strong>
    </div>
    <p>This is a test email from NEXUS AI Agent Marketplace.</p>
    <p>Your email alerts are configured correctly.</p>
    <p><strong>Provider ID:</strong> {provider_id}</p>
    <p><strong>Timestamp:</strong> {datetime.now(timezone.utc).isoformat()}</p>
    """
    
    html = EmailTemplates.base_template("Test Alert", content)
    return await send_email(email, "[NEXUS] Test Alert - Configuration Verified", html)
