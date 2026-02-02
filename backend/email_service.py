"""
Email Service using Resend API
Handles transactional emails for marketplace notifications
"""

import os
import asyncio
import logging
import resend
from typing import Optional

logger = logging.getLogger(__name__)

# Initialize Resend with API key
resend.api_key = os.environ.get("RESEND_API_KEY")
SENDER_EMAIL = os.environ.get("SENDER_EMAIL", "onboarding@resend.dev")


async def send_email(
    to_email: str,
    subject: str,
    html_content: str
) -> Optional[dict]:
    """
    Send an email using Resend API (non-blocking)
    
    Args:
        to_email: Recipient email address
        subject: Email subject line
        html_content: HTML content of the email
    
    Returns:
        dict with email_id on success, None on failure
    """
    if not resend.api_key:
        logger.warning("RESEND_API_KEY not configured, skipping email send")
        return None
    
    params = {
        "from": SENDER_EMAIL,
        "to": [to_email],
        "subject": subject,
        "html": html_content
    }
    
    try:
        # Run sync SDK in thread to keep FastAPI non-blocking
        result = await asyncio.to_thread(resend.Emails.send, params)
        logger.info(f"Email sent to {to_email}: {result.get('id')}")
        return result
    except Exception as e:
        logger.error(f"Failed to send email to {to_email}: {str(e)}")
        return None


# ===================== EMAIL TEMPLATES =====================

def get_base_template(content: str) -> str:
    """Wrap content in base email template"""
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="utf-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
    </head>
    <body style="margin: 0; padding: 0; background-color: #0a0a0f; font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;">
        <table width="100%" cellpadding="0" cellspacing="0" style="background-color: #0a0a0f; padding: 40px 20px;">
            <tr>
                <td align="center">
                    <table width="100%" style="max-width: 600px; background-color: #13131a; border-radius: 12px; overflow: hidden;">
                        <!-- Header -->
                        <tr>
                            <td style="padding: 30px 40px; background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%);">
                                <h1 style="margin: 0; color: #ffffff; font-size: 24px; font-weight: 700;">
                                    XRPL Marketplace
                                </h1>
                            </td>
                        </tr>
                        <!-- Content -->
                        <tr>
                            <td style="padding: 40px;">
                                {content}
                            </td>
                        </tr>
                        <!-- Footer -->
                        <tr>
                            <td style="padding: 20px 40px; background-color: #0a0a0f; border-top: 1px solid #1f1f2e;">
                                <p style="margin: 0; color: #6b7280; font-size: 12px; text-align: center;">
                                    This is an automated notification from XRPL Marketplace.
                                    <br>Powered by XRP Ledger
                                </p>
                            </td>
                        </tr>
                    </table>
                </td>
            </tr>
        </table>
    </body>
    </html>
    """


def get_outbid_email(
    username: str,
    listing_title: str,
    new_bid_amount: float,
    listing_url: str
) -> tuple[str, str]:
    """Generate outbid notification email"""
    subject = f"You've been outbid on {listing_title}"
    
    content = f"""
        <h2 style="margin: 0 0 20px 0; color: #f59e0b; font-size: 20px;">
            ⚠️ You've Been Outbid!
        </h2>
        <p style="margin: 0 0 15px 0; color: #e5e7eb; font-size: 16px; line-height: 1.6;">
            Hi {username or 'there'},
        </p>
        <p style="margin: 0 0 25px 0; color: #9ca3af; font-size: 14px; line-height: 1.6;">
            Someone has placed a higher bid on an item you're watching.
        </p>
        
        <table width="100%" style="background-color: #1f1f2e; border-radius: 8px; padding: 20px; margin-bottom: 25px;">
            <tr>
                <td>
                    <p style="margin: 0 0 8px 0; color: #6b7280; font-size: 12px; text-transform: uppercase;">Item</p>
                    <p style="margin: 0 0 15px 0; color: #ffffff; font-size: 16px; font-weight: 600;">{listing_title}</p>
                    <p style="margin: 0 0 8px 0; color: #6b7280; font-size: 12px; text-transform: uppercase;">New Highest Bid</p>
                    <p style="margin: 0; color: #f59e0b; font-size: 24px; font-weight: 700;">{new_bid_amount} XRP</p>
                </td>
            </tr>
        </table>
        
        <table width="100%" cellpadding="0" cellspacing="0">
            <tr>
                <td align="center">
                    <a href="{listing_url}" style="display: inline-block; padding: 14px 32px; background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%); color: #ffffff; text-decoration: none; font-weight: 600; font-size: 14px; border-radius: 8px;">
                        Place a Higher Bid →
                    </a>
                </td>
            </tr>
        </table>
        
        <p style="margin: 25px 0 0 0; color: #6b7280; font-size: 12px; text-align: center;">
            Don't miss out! The auction could end soon.
        </p>
    """
    
    return subject, get_base_template(content)


def get_auction_won_email(
    username: str,
    listing_title: str,
    winning_bid: float,
    listing_url: str
) -> tuple[str, str]:
    """Generate auction won notification email"""
    subject = f"🎉 Congratulations! You won {listing_title}"
    
    content = f"""
        <h2 style="margin: 0 0 20px 0; color: #22c55e; font-size: 20px;">
            🏆 You Won the Auction!
        </h2>
        <p style="margin: 0 0 15px 0; color: #e5e7eb; font-size: 16px; line-height: 1.6;">
            Congratulations {username or 'there'}!
        </p>
        <p style="margin: 0 0 25px 0; color: #9ca3af; font-size: 14px; line-height: 1.6;">
            Your bid was the highest when the auction ended. Complete your purchase to claim your item.
        </p>
        
        <table width="100%" style="background-color: #1f1f2e; border-radius: 8px; padding: 20px; margin-bottom: 25px;">
            <tr>
                <td>
                    <p style="margin: 0 0 8px 0; color: #6b7280; font-size: 12px; text-transform: uppercase;">Item Won</p>
                    <p style="margin: 0 0 15px 0; color: #ffffff; font-size: 16px; font-weight: 600;">{listing_title}</p>
                    <p style="margin: 0 0 8px 0; color: #6b7280; font-size: 12px; text-transform: uppercase;">Winning Bid</p>
                    <p style="margin: 0; color: #22c55e; font-size: 24px; font-weight: 700;">{winning_bid} XRP</p>
                </td>
            </tr>
        </table>
        
        <table width="100%" cellpadding="0" cellspacing="0">
            <tr>
                <td align="center">
                    <a href="{listing_url}" style="display: inline-block; padding: 14px 32px; background: linear-gradient(135deg, #22c55e 0%, #16a34a 100%); color: #ffffff; text-decoration: none; font-weight: 600; font-size: 14px; border-radius: 8px;">
                        Complete Purchase →
                    </a>
                </td>
            </tr>
        </table>
    """
    
    return subject, get_base_template(content)


def get_auction_ended_email(
    username: str,
    listing_title: str,
    had_bids: bool,
    winning_bid: Optional[float] = None,
    listing_url: str = ""
) -> tuple[str, str]:
    """Generate auction ended notification email for sellers"""
    subject = f"Your auction for {listing_title} has ended"
    
    if had_bids:
        result_text = f"""
            <p style="margin: 0 0 15px 0; color: #22c55e; font-size: 16px;">
                ✅ Your item sold for <strong>{winning_bid} XRP</strong>
            </p>
            <p style="margin: 0 0 25px 0; color: #9ca3af; font-size: 14px;">
                The winning bidder will complete their purchase. You'll receive the funds in escrow.
            </p>
        """
    else:
        result_text = """
            <p style="margin: 0 0 25px 0; color: #f59e0b; font-size: 14px;">
                Unfortunately, your auction ended without any bids. Consider relisting with a lower starting price.
            </p>
        """
    
    content = f"""
        <h2 style="margin: 0 0 20px 0; color: #8b5cf6; font-size: 20px;">
            ⏰ Auction Ended
        </h2>
        <p style="margin: 0 0 15px 0; color: #e5e7eb; font-size: 16px; line-height: 1.6;">
            Hi {username or 'Seller'},
        </p>
        <p style="margin: 0 0 15px 0; color: #9ca3af; font-size: 14px; line-height: 1.6;">
            Your auction for <strong style="color: #ffffff;">{listing_title}</strong> has ended.
        </p>
        
        {result_text}
        
        <table width="100%" cellpadding="0" cellspacing="0">
            <tr>
                <td align="center">
                    <a href="{listing_url}" style="display: inline-block; padding: 14px 32px; background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%); color: #ffffff; text-decoration: none; font-weight: 600; font-size: 14px; border-radius: 8px;">
                        View Listing →
                    </a>
                </td>
            </tr>
        </table>
    """
    
    return subject, get_base_template(content)


def get_order_update_email(
    username: str,
    order_status: str,
    listing_title: str,
    order_url: str
) -> tuple[str, str]:
    """Generate order status update email"""
    
    status_info = {
        "paid": ("💳 Payment Confirmed", "#22c55e", "The seller has been notified and will ship your item soon."),
        "shipped": ("📦 Order Shipped", "#3b82f6", "Your item is on its way! Track your shipment for delivery updates."),
        "delivered": ("✅ Order Delivered", "#22c55e", "Your order has been delivered. Please confirm receipt."),
        "completed": ("🎉 Order Complete", "#8b5cf6", "Thank you for your purchase! Leave a review for the seller."),
        "disputed": ("⚠️ Dispute Opened", "#f59e0b", "A dispute has been opened for this order. Our team will review it."),
    }
    
    emoji_title, color, description = status_info.get(
        order_status, 
        ("📋 Order Update", "#6366f1", "There's an update on your order.")
    )
    
    subject = f"{emoji_title} - {listing_title}"
    
    content = f"""
        <h2 style="margin: 0 0 20px 0; color: {color}; font-size: 20px;">
            {emoji_title}
        </h2>
        <p style="margin: 0 0 15px 0; color: #e5e7eb; font-size: 16px; line-height: 1.6;">
            Hi {username or 'there'},
        </p>
        <p style="margin: 0 0 25px 0; color: #9ca3af; font-size: 14px; line-height: 1.6;">
            {description}
        </p>
        
        <table width="100%" style="background-color: #1f1f2e; border-radius: 8px; padding: 20px; margin-bottom: 25px;">
            <tr>
                <td>
                    <p style="margin: 0 0 8px 0; color: #6b7280; font-size: 12px; text-transform: uppercase;">Item</p>
                    <p style="margin: 0 0 15px 0; color: #ffffff; font-size: 16px; font-weight: 600;">{listing_title}</p>
                    <p style="margin: 0 0 8px 0; color: #6b7280; font-size: 12px; text-transform: uppercase;">Status</p>
                    <p style="margin: 0; color: {color}; font-size: 18px; font-weight: 600; text-transform: capitalize;">{order_status}</p>
                </td>
            </tr>
        </table>
        
        <table width="100%" cellpadding="0" cellspacing="0">
            <tr>
                <td align="center">
                    <a href="{order_url}" style="display: inline-block; padding: 14px 32px; background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%); color: #ffffff; text-decoration: none; font-weight: 600; font-size: 14px; border-radius: 8px;">
                        View Order Details →
                    </a>
                </td>
            </tr>
        </table>
    """
    
    return subject, get_base_template(content)
