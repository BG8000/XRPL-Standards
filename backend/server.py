from fastapi import FastAPI, APIRouter, Depends, HTTPException, status, UploadFile, File, BackgroundTasks
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.staticfiles import StaticFiles
from dotenv import load_dotenv
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
from pathlib import Path
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Dict
import uuid
from datetime import datetime, timezone, timedelta
import jwt
import hashlib
import base64
import json
import aiofiles
import shutil
import httpx
import asyncio

ROOT_DIR = Path(__file__).parent
UPLOAD_DIR = ROOT_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Frontend URL for email links
FRONTEND_URL = os.environ.get('FRONTEND_URL', 'https://xrp-bazaar.preview.emergentagent.com')

# Platform Configuration
SELLER_BOND_AMOUNT_XRP = float(os.environ.get('SELLER_BOND_AMOUNT_XRP', '10'))  # Default 10 XRP bond
PLATFORM_FEE_PERCENT = float(os.environ.get('PLATFORM_FEE_PERCENT', '2.5'))  # 2.5% platform fee
PLATFORM_WALLET_ADDRESS = os.environ.get('PLATFORM_WALLET_ADDRESS', 'rPLatformFeeWa11etXRPLMarketplace')  # Platform fee wallet

# Supported Currencies Configuration
# XRP is the native currency, others are XRPL issued tokens
SUPPORTED_CURRENCIES = {
    "XRP": {
        "code": "XRP", "name": "XRP", "symbol": "XRP",
        "issuer": None, "decimals": 6, "icon": "💎", "is_native": True, "coingecko_id": "ripple"
    },
    "USD": {
        "code": "USD", "name": "US Dollar", "symbol": "$",
        "issuer": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B", "decimals": 2, "icon": "🇺🇸", "is_native": False, "coingecko_id": "usd"
    },
    "EUR": {
        "code": "EUR", "name": "Euro", "symbol": "€",
        "issuer": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B", "decimals": 2, "icon": "🇪🇺", "is_native": False, "coingecko_id": "eur"
    },
    "GBP": {
        "code": "GBP", "name": "British Pound", "symbol": "£",
        "issuer": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B", "decimals": 2, "icon": "🇬🇧", "is_native": False, "coingecko_id": "gbp"
    },
    "JPY": {
        "code": "JPY", "name": "Japanese Yen", "symbol": "¥",
        "issuer": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B", "decimals": 0, "icon": "🇯🇵", "is_native": False, "coingecko_id": "jpy"
    },
    "CNY": {
        "code": "CNY", "name": "Chinese Yuan", "symbol": "¥",
        "issuer": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B", "decimals": 2, "icon": "🇨🇳", "is_native": False, "coingecko_id": "cny"
    },
    "CAD": {
        "code": "CAD", "name": "Canadian Dollar", "symbol": "C$",
        "issuer": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B", "decimals": 2, "icon": "🇨🇦", "is_native": False, "coingecko_id": "cad"
    },
    "CHF": {
        "code": "CHF", "name": "Swiss Franc", "symbol": "Fr",
        "issuer": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B", "decimals": 2, "icon": "🇨🇭", "is_native": False, "coingecko_id": "chf"
    },
    "AUD": {
        "code": "AUD", "name": "Australian Dollar", "symbol": "A$",
        "issuer": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B", "decimals": 2, "icon": "🇦🇺", "is_native": False, "coingecko_id": "aud"
    },
    "MXN": {
        "code": "MXN", "name": "Mexican Peso", "symbol": "MX$",
        "issuer": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B", "decimals": 2, "icon": "🇲🇽", "is_native": False, "coingecko_id": "mxn"
    },
    "BRL": {
        "code": "BRL", "name": "Brazilian Real", "symbol": "R$",
        "issuer": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B", "decimals": 2, "icon": "🇧🇷", "is_native": False, "coingecko_id": "brl"
    },
    "BTC": {
        "code": "BTC", "name": "Bitcoin", "symbol": "₿",
        "issuer": "rvYAfWj5gh67oV6fW32ZzP3Aw4Eubs59B", "decimals": 8, "icon": "🪙", "is_native": False, "coingecko_id": "bitcoin"
    }
}

# Live Exchange Rate Cache
exchange_rate_cache: Dict[str, dict] = {
    "rates": {},
    "last_updated": None,
    "cache_duration_seconds": 300  # 5 minutes cache
}

async def fetch_live_exchange_rates():
    """Fetch live exchange rates from CoinGecko API"""
    try:
        async with httpx.AsyncClient() as client:
            # Get XRP price in multiple fiat currencies
            response = await client.get(
                "https://api.coingecko.com/api/v3/simple/price",
                params={
                    "ids": "ripple,bitcoin",
                    "vs_currencies": "usd,eur,gbp,jpy,cny,cad,chf,aud,mxn,brl"
                },
                timeout=10.0
            )
            
            if response.status_code == 200:
                data = response.json()
                xrp_prices = data.get("ripple", {})
                btc_prices = data.get("bitcoin", {})
                
                xrp_usd = xrp_prices.get("usd", 0.5)
                
                # Calculate exchange rates to XRP for all currencies
                rates = {"XRP": 1.0}
                for currency, xrp_price in xrp_prices.items():
                    if xrp_price and xrp_price > 0:
                        rates[currency.upper()] = round(1 / xrp_price, 6)
                
                # Calculate BTC to XRP
                btc_usd = btc_prices.get("usd", 50000)
                if xrp_usd > 0:
                    rates["BTC"] = round(btc_usd / xrp_usd, 6)
                
                # Store raw XRP prices for display
                rates["xrp_usd"] = xrp_usd
                rates["xrp_eur"] = xrp_prices.get("eur", 0.45)
                rates["btc_usd"] = btc_usd
                
                exchange_rate_cache["rates"] = rates
                exchange_rate_cache["last_updated"] = datetime.now(timezone.utc)
                logger.info(f"Exchange rates updated: 1 USD = {rates.get('USD', 0):.4f} XRP")
                return rates
    except Exception as e:
        logger.error(f"Failed to fetch exchange rates: {e}")
    
    # Return fallback rates if fetch fails
    return {
        "XRP": 1.0, "USD": 0.6, "EUR": 0.55, "GBP": 0.48, "JPY": 90.0,
        "CNY": 4.3, "CAD": 0.83, "CHF": 0.53, "AUD": 0.93, "MXN": 12.0,
        "BRL": 3.5, "BTC": 60000.0, "xrp_usd": 1.65, "xrp_eur": 1.5, "btc_usd": 100000
    }

async def get_exchange_rates():
    """Get exchange rates with caching"""
    now = datetime.now(timezone.utc)
    cache_duration = timedelta(seconds=exchange_rate_cache["cache_duration_seconds"])
    
    if (exchange_rate_cache["last_updated"] is None or 
        now - exchange_rate_cache["last_updated"] > cache_duration):
        return await fetch_live_exchange_rates()
    
    return exchange_rate_cache["rates"]

def get_exchange_rate_to_xrp(currency_code: str, rates: dict) -> float:
    """Get the exchange rate for a currency to XRP"""
    return rates.get(currency_code.upper(), 1.0)

# JWT Configuration
JWT_SECRET = os.environ.get('JWT_SECRET', 'xrpl-marketplace-secret-key-2024')
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 24

security = HTTPBearer(auto_error=False)

# Create the main app
app = FastAPI(title="XRPL Decentralized Marketplace API")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# ===================== MODELS =====================

class UserCreate(BaseModel):
    wallet_address: str
    username: Optional[str] = None
    email: Optional[str] = None

class UserResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    wallet_address: str
    username: Optional[str] = None
    email: Optional[str] = None
    role: str = "buyer"
    reputation_score: float = 0.0
    total_transactions: int = 0
    created_at: str

class ListingCreate(BaseModel):
    title: str
    description: str
    price_xrp: float
    category: str
    images: List[str] = []
    shipping_info: Optional[str] = None
    condition: str = "new"
    # Currency fields
    currency: str = "XRP"  # XRP, USD, EUR, BTC
    price_in_currency: Optional[float] = None  # Price in selected currency
    # Auction fields
    listing_type: str = "fixed_price"  # "fixed_price" or "auction"
    starting_price: Optional[float] = None
    reserve_price: Optional[float] = None
    bid_increment: Optional[float] = 1.0
    auction_duration_hours: Optional[int] = 24

class ListingResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    title: str
    description: str
    price_xrp: float
    category: str
    images: List[str]
    shipping_info: Optional[str]
    condition: str
    seller_id: str
    seller_address: str
    seller_username: Optional[str]
    status: str
    created_at: str
    updated_at: Optional[str] = None
    # Currency fields
    currency: str = "XRP"
    price_in_currency: Optional[float] = None
    currency_symbol: Optional[str] = None
    currency_issuer: Optional[str] = None
    # Auction fields
    listing_type: str = "fixed_price"
    starting_price: Optional[float] = None
    current_bid: Optional[float] = None
    highest_bidder_id: Optional[str] = None
    highest_bidder_address: Optional[str] = None
    reserve_price: Optional[float] = None
    bid_increment: Optional[float] = None
    auction_end_time: Optional[str] = None
    total_bids: int = 0
    # Bond fields
    bond_amount: Optional[float] = None
    bond_status: str = "none"  # none, pending, locked, released, forfeited
    bond_tx_hash: Optional[str] = None

class BidCreate(BaseModel):
    listing_id: str
    amount: float

class BidResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    listing_id: str
    bidder_id: str
    bidder_address: str
    bidder_username: Optional[str]
    amount: float
    created_at: str
    is_winning: bool = False

class OrderCreate(BaseModel):
    listing_id: str
    shipping_address: str

class OrderResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    listing_id: str
    listing_title: str
    listing_image: Optional[str]
    buyer_id: str
    buyer_address: str
    seller_id: str
    seller_address: str
    price_xrp: float
    shipping_address: str
    escrow_status: str
    escrow_sequence: Optional[int] = None
    escrow_tx_hash: Optional[str] = None
    order_status: str
    tracking_number: Optional[str] = None
    shipping_carrier: Optional[str] = None
    tracking_url: Optional[str] = None
    shipping_status: Optional[str] = None
    created_at: str
    updated_at: Optional[str] = None
    # Fee breakdown
    platform_fee_xrp: Optional[float] = None
    platform_fee_percent: Optional[float] = None
    seller_receives_xrp: Optional[float] = None

class ShippingUpdate(BaseModel):
    tracking_number: str
    carrier: str = "other"

class OrderStatusUpdate(BaseModel):
    status: str
    tracking_number: Optional[str] = None
    shipping_carrier: Optional[str] = None

class DisputeCreate(BaseModel):
    order_id: str
    reason: str
    evidence: Optional[str] = None

class DisputeResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    order_id: str
    buyer_id: str
    seller_id: str
    reason: str
    evidence: Optional[str]
    status: str  # open, jury_voting, resolved, cancelled
    resolution_type: str = "admin"  # admin or jury
    admin_decision: Optional[str] = None
    admin_notes: Optional[str] = None
    jury_decision: Optional[str] = None
    jury_votes: Optional[List[dict]] = None
    juror_ids: Optional[List[str]] = None
    voting_deadline: Optional[str] = None
    resolved_at: Optional[str] = None
    created_at: str

class DisputeResolve(BaseModel):
    decision: str  # "buyer" or "seller"
    notes: Optional[str] = None

# ===================== JUROR MODELS =====================

class JurorStake(BaseModel):
    amount_xrp: float = 50.0  # Default stake amount

class JurorVote(BaseModel):
    decision: str  # "buyer" or "seller"
    reasoning: Optional[str] = None

class JurorResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    user_id: str
    wallet_address: str
    username: Optional[str]
    stake_amount_xrp: float
    stake_status: str  # active, withdrawn, penalized
    stake_tx_hash: Optional[str]
    total_cases: int = 0
    cases_voted: int = 0
    cases_missed: int = 0
    reputation_score: float = 100.0
    earnings_xrp: float = 0.0
    created_at: str

# Juror configuration
JUROR_MIN_STAKE_XRP = 50.0  # Minimum stake to become a juror
JUROR_REWARD_XRP = 5.0  # Reward per case voted
JUROR_PENALTY_XRP = 10.0  # Penalty for missing vote
JURY_SIZE = 3  # Number of jurors per dispute
VOTING_PERIOD_HOURS = 48  # Hours to vote on a dispute

# ===================== NOTIFICATION MODELS =====================

class NotificationResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str
    user_id: str
    type: str  # "outbid", "auction_won", "auction_ended", "order_update"
    title: str
    message: str
    link: Optional[str] = None
    read: bool = False
    created_at: str

class WalletBalanceResponse(BaseModel):
    address: str
    balance_xrp: str
    is_testnet: bool = True

class EscrowCreateRequest(BaseModel):
    order_id: str
    amount_xrp: float
    seller_address: str

class EscrowReleaseRequest(BaseModel):
    order_id: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse

# ===================== AUTH HELPERS =====================

def create_jwt_token(user_id: str, wallet_address: str, role: str) -> str:
    payload = {
        "sub": user_id,
        "wallet": wallet_address,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRATION_HOURS)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def verify_jwt_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token has expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")

async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")
    payload = verify_jwt_token(credentials.credentials)
    user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

async def get_current_user_optional(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if not credentials:
        return None
    try:
        payload = verify_jwt_token(credentials.credentials)
        user = await db.users.find_one({"id": payload["sub"]}, {"_id": 0})
        return user
    except:
        return None

async def require_admin(user: dict = Depends(get_current_user)):
    if user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return user

# ===================== EMAIL SERVICE IMPORT =====================

try:
    from email_service import (
        send_email,
        get_outbid_email,
        get_auction_won_email,
        get_auction_ended_email,
        get_order_update_email
    )
    EMAIL_ENABLED = True
except ImportError:
    EMAIL_ENABLED = False
    logging.warning("Email service not available")

# ===================== NOTIFICATION HELPERS =====================

async def create_notification(
    user_id: str,
    notification_type: str,
    title: str,
    message: str,
    link: Optional[str] = None,
    email_data: Optional[dict] = None
):
    """Create a notification for a user and optionally send email"""
    notification = {
        "id": str(uuid.uuid4()),
        "user_id": user_id,
        "type": notification_type,
        "title": title,
        "message": message,
        "link": link,
        "read": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.notifications.insert_one(notification)
    
    # Send email notification if enabled and user has email
    if EMAIL_ENABLED and email_data:
        user = await db.users.find_one({"id": user_id}, {"_id": 0})
        if user and user.get("email"):
            try:
                await send_email(
                    to_email=user["email"],
                    subject=email_data.get("subject", title),
                    html_content=email_data.get("html_content", message)
                )
            except Exception as e:
                logging.error(f"Failed to send email notification: {e}")
    
    return notification

async def send_outbid_notification(
    user_id: str,
    listing_title: str,
    new_bid_amount: float,
    listing_id: str,
    username: Optional[str] = None
):
    """Send outbid notification with email"""
    link = f"/listing/{listing_id}"
    
    # Prepare email if service is available
    email_data = None
    if EMAIL_ENABLED:
        subject, html_content = get_outbid_email(
            username=username or "Bidder",
            listing_title=listing_title,
            new_bid_amount=new_bid_amount,
            listing_url=f"{FRONTEND_URL}{link}"
        )
        email_data = {"subject": subject, "html_content": html_content}
    
    await create_notification(
        user_id=user_id,
        notification_type="outbid",
        title="You've been outbid!",
        message=f"Someone placed a higher bid of {new_bid_amount} XRP on '{listing_title}'",
        link=link,
        email_data=email_data
    )

async def send_auction_won_notification(
    user_id: str,
    listing_title: str,
    winning_bid: float,
    listing_id: str,
    username: Optional[str] = None
):
    """Send auction won notification with email"""
    link = f"/listing/{listing_id}"
    
    email_data = None
    if EMAIL_ENABLED:
        subject, html_content = get_auction_won_email(
            username=username or "Winner",
            listing_title=listing_title,
            winning_bid=winning_bid,
            listing_url=f"{FRONTEND_URL}{link}"
        )
        email_data = {"subject": subject, "html_content": html_content}
    
    await create_notification(
        user_id=user_id,
        notification_type="auction_won",
        title="You won the auction!",
        message=f"Congratulations! You won '{listing_title}' with a bid of {winning_bid} XRP",
        link=link,
        email_data=email_data
    )

async def send_order_update_notification(
    user_id: str,
    order_status: str,
    listing_title: str,
    order_id: str,
    username: Optional[str] = None
):
    """Send order update notification with email"""
    link = f"/order/{order_id}"
    
    status_messages = {
        "paid": "Payment confirmed",
        "shipped": "Your order has been shipped",
        "delivered": "Your order has been delivered",
        "completed": "Order completed successfully",
        "disputed": "A dispute has been opened"
    }
    
    email_data = None
    if EMAIL_ENABLED:
        subject, html_content = get_order_update_email(
            username=username or "Customer",
            order_status=order_status,
            listing_title=listing_title,
            order_url=f"{FRONTEND_URL}{link}"
        )
        email_data = {"subject": subject, "html_content": html_content}
    
    await create_notification(
        user_id=user_id,
        notification_type="order_update",
        title=status_messages.get(order_status, "Order update"),
        message=f"Your order for '{listing_title}' status: {order_status}",
        link=link,
        email_data=email_data
    )

# ===================== AUTH ROUTES =====================

@api_router.post("/auth/connect", response_model=TokenResponse)
async def connect_wallet(user_data: UserCreate):
    """Connect wallet and get/create user account"""
    existing_user = await db.users.find_one(
        {"wallet_address": user_data.wallet_address}, 
        {"_id": 0}
    )
    
    if existing_user:
        token = create_jwt_token(existing_user["id"], existing_user["wallet_address"], existing_user["role"])
        return TokenResponse(access_token=token, user=UserResponse(**existing_user))
    
    # Create new user
    new_user = {
        "id": str(uuid.uuid4()),
        "wallet_address": user_data.wallet_address,
        "username": user_data.username or f"user_{user_data.wallet_address[:8]}",
        "email": user_data.email,
        "role": "buyer",
        "reputation_score": 0.0,
        "total_transactions": 0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.users.insert_one(new_user)
    del_user = await db.users.find_one({"id": new_user["id"]}, {"_id": 0})
    
    token = create_jwt_token(new_user["id"], new_user["wallet_address"], new_user["role"])
    return TokenResponse(access_token=token, user=UserResponse(**del_user))

@api_router.get("/auth/me", response_model=UserResponse)
async def get_me(user: dict = Depends(get_current_user)):
    """Get current user profile"""
    return UserResponse(**user)

@api_router.put("/auth/profile", response_model=UserResponse)
async def update_profile(
    username: Optional[str] = None,
    email: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Update user profile"""
    updates = {"updated_at": datetime.now(timezone.utc).isoformat()}
    if username:
        updates["username"] = username
    if email:
        updates["email"] = email
    
    await db.users.update_one({"id": user["id"]}, {"$set": updates})
    updated_user = await db.users.find_one({"id": user["id"]}, {"_id": 0})
    return UserResponse(**updated_user)

@api_router.post("/auth/become-seller")
async def become_seller(user: dict = Depends(get_current_user)):
    """Upgrade user to seller role"""
    await db.users.update_one(
        {"id": user["id"]}, 
        {"$set": {"role": "seller", "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    return {"message": "You are now a seller", "role": "seller"}

# ===================== CURRENCY ROUTES =====================

@api_router.get("/currencies")
async def get_supported_currencies():
    """Get all supported currencies for listings with live exchange rates"""
    rates = await get_exchange_rates()
    currencies_with_rates = []
    
    for curr in SUPPORTED_CURRENCIES.values():
        curr_copy = curr.copy()
        curr_copy["exchange_rate_to_xrp"] = rates.get(curr["code"], 1.0)
        currencies_with_rates.append(curr_copy)
    
    return {
        "currencies": currencies_with_rates,
        "default": "XRP",
        "rates_updated_at": exchange_rate_cache["last_updated"].isoformat() if exchange_rate_cache["last_updated"] else None,
        "xrp_prices": {
            "usd": rates.get("xrp_usd", 0.5),
            "eur": rates.get("xrp_eur", 0.45)
        }
    }

@api_router.get("/currencies/rates")
async def get_live_rates():
    """Get current live exchange rates"""
    rates = await get_exchange_rates()
    return {
        "rates": rates,
        "last_updated": exchange_rate_cache["last_updated"].isoformat() if exchange_rate_cache["last_updated"] else None,
        "source": "CoinGecko",
        "cache_duration_seconds": exchange_rate_cache["cache_duration_seconds"]
    }

@api_router.get("/currencies/{currency_code}")
async def get_currency_info(currency_code: str):
    """Get info for a specific currency with live rate"""
    currency = SUPPORTED_CURRENCIES.get(currency_code.upper())
    if not currency:
        raise HTTPException(status_code=404, detail=f"Currency {currency_code} not supported")
    
    rates = await get_exchange_rates()
    result = currency.copy()
    result["exchange_rate_to_xrp"] = rates.get(currency_code.upper(), 1.0)
    return result

@api_router.get("/currencies/convert/{from_currency}/{to_currency}")
async def convert_currency(from_currency: str, to_currency: str, amount: float):
    """Convert between currencies using live exchange rates"""
    from_curr = SUPPORTED_CURRENCIES.get(from_currency.upper())
    to_curr = SUPPORTED_CURRENCIES.get(to_currency.upper())
    
    if not from_curr:
        raise HTTPException(status_code=404, detail=f"Currency {from_currency} not supported")
    if not to_curr:
        raise HTTPException(status_code=404, detail=f"Currency {to_currency} not supported")
    
    # Get live rates
    rates = await get_exchange_rates()
    from_rate = rates.get(from_currency.upper(), 1.0)
    to_rate = rates.get(to_currency.upper(), 1.0)
    
    # Convert to XRP first, then to target currency
    amount_in_xrp = amount * from_rate
    converted_amount = amount_in_xrp / to_rate
    
    return {
        "from_currency": from_currency.upper(),
        "to_currency": to_currency.upper(),
        "original_amount": amount,
        "converted_amount": round(converted_amount, to_curr["decimals"]),
        "exchange_rate": from_rate / to_rate,
        "rates_source": "CoinGecko (live)",
        "last_updated": exchange_rate_cache["last_updated"].isoformat() if exchange_rate_cache["last_updated"] else None
    }

# ===================== LISTING ROUTES =====================

@api_router.post("/listings", response_model=ListingResponse)
async def create_listing(listing: ListingCreate, user: dict = Depends(get_current_user)):
    """Create a new listing (sellers only)"""
    if user["role"] not in ["seller", "admin"]:
        # Auto-upgrade to seller
        await db.users.update_one({"id": user["id"]}, {"$set": {"role": "seller"}})
    
    # Validate and process currency
    currency_code = listing.currency.upper() if listing.currency else "XRP"
    currency_info = SUPPORTED_CURRENCIES.get(currency_code)
    
    if not currency_info:
        raise HTTPException(status_code=400, detail=f"Currency {currency_code} not supported")
    
    # Get live exchange rates
    rates = await get_exchange_rates()
    exchange_rate = rates.get(currency_code, 1.0)
    
    # Calculate price in XRP if using another currency
    price_in_currency = listing.price_in_currency or listing.price_xrp
    if currency_code != "XRP" and listing.price_in_currency:
        # Convert from selected currency to XRP using live rate
        price_xrp = listing.price_in_currency * exchange_rate
    else:
        price_xrp = listing.price_xrp
    
    new_listing = {
        "id": str(uuid.uuid4()),
        "title": listing.title,
        "description": listing.description,
        "price_xrp": round(price_xrp, 6),
        "category": listing.category,
        "images": listing.images,
        "shipping_info": listing.shipping_info,
        "condition": listing.condition,
        "seller_id": user["id"],
        "seller_address": user["wallet_address"],
        "seller_username": user.get("username"),
        "status": "pending_bond",  # Changed: starts as pending_bond
        "listing_type": listing.listing_type,
        "created_at": datetime.now(timezone.utc).isoformat(),
        # Currency fields
        "currency": currency_code,
        "price_in_currency": round(price_in_currency, currency_info["decimals"]),
        "currency_symbol": currency_info["symbol"],
        "currency_issuer": currency_info["issuer"],
        # Bond fields
        "bond_amount": SELLER_BOND_AMOUNT_XRP,
        "bond_status": "pending",
        "bond_tx_hash": None
    }
    
    # Handle auction listings
    if listing.listing_type == "auction":
        starting_price = listing.starting_price
        if not starting_price or starting_price <= 0:
            raise HTTPException(status_code=400, detail="Starting price required for auctions")
        
        # Convert starting price to XRP if using another currency
        if currency_code != "XRP":
            starting_price_xrp = starting_price * currency_info["exchange_rate_to_xrp"]
        else:
            starting_price_xrp = starting_price
        
        auction_end = datetime.now(timezone.utc) + timedelta(hours=listing.auction_duration_hours or 24)
        new_listing.update({
            "starting_price": round(starting_price_xrp, 6),
            "current_bid": None,
            "highest_bidder_id": None,
            "highest_bidder_address": None,
            "reserve_price": listing.reserve_price,
            "bid_increment": listing.bid_increment or 1.0,
            "auction_end_time": auction_end.isoformat(),
            "total_bids": 0,
            "price_xrp": round(starting_price_xrp, 6),  # Display price is starting price
            "price_in_currency": round(starting_price, currency_info["decimals"])
        })
    
    await db.listings.insert_one(new_listing)
    result = await db.listings.find_one({"id": new_listing["id"]}, {"_id": 0})
    return ListingResponse(**result)

@api_router.get("/listings", response_model=List[ListingResponse])
async def get_listings(
    category: Optional[str] = None,
    search: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    listing_type: Optional[str] = None,
    currency: Optional[str] = None,
    sort_by: Optional[str] = "newest",
    limit: int = 50,
    skip: int = 0
):
    """Get all active listings with filters"""
    query = {"status": "active"}
    
    if category:
        query["category"] = category
    if listing_type and listing_type != "all":
        query["listing_type"] = listing_type
    if currency and currency != "all":
        query["currency"] = currency.upper()
    if search:
        query["$or"] = [
            {"title": {"$regex": search, "$options": "i"}},
            {"description": {"$regex": search, "$options": "i"}}
        ]
    if min_price is not None:
        query["price_xrp"] = {"$gte": min_price}
    if max_price is not None:
        if "price_xrp" in query:
            query["price_xrp"]["$lte"] = max_price
        else:
            query["price_xrp"] = {"$lte": max_price}
    
    sort_field = "-created_at" if sort_by == "newest" else "price_xrp" if sort_by == "price_low" else "-price_xrp" if sort_by == "price_high" else "-total_bids" if sort_by == "most_bids" else "-created_at"
    sort_order = -1 if sort_field.startswith("-") else 1
    sort_key = sort_field.lstrip("-")
    
    listings = await db.listings.find(query, {"_id": 0}).sort(sort_key, sort_order).skip(skip).limit(limit).to_list(limit)
    return [ListingResponse(**l) for l in listings]

@api_router.get("/listings/featured", response_model=List[ListingResponse])
async def get_featured_listings():
    """Get featured listings for homepage"""
    listings = await db.listings.find(
        {"status": "active"}, 
        {"_id": 0}
    ).sort("created_at", -1).limit(8).to_list(8)
    return [ListingResponse(**l) for l in listings]

@api_router.get("/listings/{listing_id}", response_model=ListingResponse)
async def get_listing(listing_id: str):
    """Get a single listing by ID"""
    listing = await db.listings.find_one({"id": listing_id}, {"_id": 0})
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    return ListingResponse(**listing)

@api_router.get("/listings/seller/{seller_id}", response_model=List[ListingResponse])
async def get_seller_listings(seller_id: str):
    """Get all listings by a seller"""
    listings = await db.listings.find({"seller_id": seller_id}, {"_id": 0}).to_list(100)
    return [ListingResponse(**l) for l in listings]

@api_router.put("/listings/{listing_id}", response_model=ListingResponse)
async def update_listing(listing_id: str, listing: ListingCreate, user: dict = Depends(get_current_user)):
    """Update a listing"""
    existing = await db.listings.find_one({"id": listing_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Listing not found")
    if existing["seller_id"] != user["id"] and user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")
    
    updates = listing.model_dump()
    updates["updated_at"] = datetime.now(timezone.utc).isoformat()
    
    await db.listings.update_one({"id": listing_id}, {"$set": updates})
    updated = await db.listings.find_one({"id": listing_id}, {"_id": 0})
    return ListingResponse(**updated)

@api_router.delete("/listings/{listing_id}")
async def delete_listing(listing_id: str, user: dict = Depends(get_current_user)):
    """Delete/deactivate a listing"""
    existing = await db.listings.find_one({"id": listing_id}, {"_id": 0})
    if not existing:
        raise HTTPException(status_code=404, detail="Listing not found")
    if existing["seller_id"] != user["id"] and user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")
    
    await db.listings.update_one({"id": listing_id}, {"$set": {"status": "deleted"}})
    return {"message": "Listing deleted"}

@api_router.get("/my/listings", response_model=List[ListingResponse])
async def get_my_listings(user: dict = Depends(get_current_user)):
    """Get current user's listings"""
    listings = await db.listings.find({"seller_id": user["id"]}, {"_id": 0}).to_list(100)
    return [ListingResponse(**l) for l in listings]

# ===================== SELLER BOND ROUTES =====================

@api_router.get("/config/bond")
async def get_bond_config():
    """Get the current seller bond configuration"""
    return {
        "bond_amount_xrp": SELLER_BOND_AMOUNT_XRP,
        "platform_fee_percent": PLATFORM_FEE_PERCENT
    }

@api_router.get("/config/platform")
async def get_platform_config():
    """Get platform configuration including fees"""
    return {
        "platform_fee_percent": PLATFORM_FEE_PERCENT,
        "seller_bond_xrp": SELLER_BOND_AMOUNT_XRP,
        "platform_wallet": PLATFORM_WALLET_ADDRESS
    }

@api_router.post("/listings/{listing_id}/pay-bond")
async def pay_listing_bond(
    listing_id: str,
    tx_hash: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """
    Pay the seller bond to activate a listing.
    In testnet mode, we simulate the bond payment.
    In production, this would verify an actual XRPL transaction.
    """
    listing = await db.listings.find_one({"id": listing_id}, {"_id": 0})
    
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    
    if listing["seller_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if listing["status"] != "pending_bond":
        raise HTTPException(status_code=400, detail="Listing is not pending bond payment")
    
    # For testnet, we simulate the bond payment
    # In production, we would verify the tx_hash on XRPL
    simulated_tx_hash = tx_hash or f"BOND_{listing_id}_{datetime.now(timezone.utc).timestamp()}"
    
    # Update listing to active with locked bond
    update_data = {
        "status": "active",
        "bond_status": "locked",
        "bond_tx_hash": simulated_tx_hash,
        "bond_locked_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    # If it's an auction, set the end time from now
    if listing.get("listing_type") == "auction":
        auction_duration = listing.get("auction_duration_hours", 24)
        auction_end = datetime.now(timezone.utc) + timedelta(hours=auction_duration)
        update_data["auction_end_time"] = auction_end.isoformat()
    
    await db.listings.update_one({"id": listing_id}, {"$set": update_data})
    
    result = await db.listings.find_one({"id": listing_id}, {"_id": 0})
    return {
        "success": True,
        "message": f"Bond of {listing['bond_amount']} XRP locked. Listing is now active!",
        "listing": ListingResponse(**result)
    }

@api_router.post("/listings/{listing_id}/release-bond")
async def release_listing_bond(
    listing_id: str,
    user: dict = Depends(get_current_user)
):
    """
    Release the seller bond back to the seller.
    This is called when a listing is successfully sold or cancelled without issues.
    """
    listing = await db.listings.find_one({"id": listing_id}, {"_id": 0})
    
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    
    if listing["seller_id"] != user["id"] and user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if listing.get("bond_status") != "locked":
        raise HTTPException(status_code=400, detail="No locked bond to release")
    
    # Check if listing can have bond released
    valid_release_statuses = ["sold", "completed", "cancelled", "auction_ended", "auction_ended_no_sale"]
    if listing["status"] not in valid_release_statuses and user["role"] != "admin":
        raise HTTPException(
            status_code=400, 
            detail="Bond can only be released after listing is sold, completed, or cancelled"
        )
    
    # Release the bond (in production, this would create an XRPL transaction)
    await db.listings.update_one(
        {"id": listing_id},
        {"$set": {
            "bond_status": "released",
            "bond_released_at": datetime.now(timezone.utc).isoformat(),
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    return {
        "success": True,
        "message": f"Bond of {listing['bond_amount']} XRP has been released back to seller",
        "bond_amount": listing["bond_amount"]
    }

@api_router.get("/my/bonds")
async def get_my_bonds(user: dict = Depends(get_current_user)):
    """Get summary of user's bonds"""
    listings = await db.listings.find(
        {"seller_id": user["id"], "bond_amount": {"$exists": True}},
        {"_id": 0}
    ).to_list(100)
    
    total_locked = sum(l.get("bond_amount", 0) for l in listings if l.get("bond_status") == "locked")
    total_released = sum(l.get("bond_amount", 0) for l in listings if l.get("bond_status") == "released")
    pending_count = len([l for l in listings if l.get("bond_status") == "pending"])
    locked_count = len([l for l in listings if l.get("bond_status") == "locked"])
    
    return {
        "total_locked_xrp": total_locked,
        "total_released_xrp": total_released,
        "pending_bonds": pending_count,
        "locked_bonds": locked_count,
        "bond_amount_per_listing": SELLER_BOND_AMOUNT_XRP
    }

# ===================== AUCTION/BID ROUTES =====================

@api_router.post("/bids", response_model=BidResponse)
async def place_bid(bid: BidCreate, user: dict = Depends(get_current_user)):
    """Place a bid on an auction listing"""
    listing = await db.listings.find_one({"id": bid.listing_id}, {"_id": 0})
    
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    
    if listing.get("listing_type") != "auction":
        raise HTTPException(status_code=400, detail="This listing is not an auction")
    
    if listing["status"] != "active":
        raise HTTPException(status_code=400, detail="Auction is not active")
    
    if listing["seller_id"] == user["id"]:
        raise HTTPException(status_code=400, detail="Cannot bid on your own auction")
    
    # Check if auction has ended
    auction_end = datetime.fromisoformat(listing["auction_end_time"].replace('Z', '+00:00'))
    if datetime.now(timezone.utc) > auction_end:
        raise HTTPException(status_code=400, detail="Auction has ended")
    
    # Validate bid amount
    current_bid = listing.get("current_bid") or listing.get("starting_price", 0)
    min_bid = current_bid + listing.get("bid_increment", 1.0)
    
    if listing.get("current_bid") is None:
        # First bid must be at least starting price
        min_bid = listing.get("starting_price", 0)
    
    if bid.amount < min_bid:
        raise HTTPException(
            status_code=400, 
            detail=f"Bid must be at least {min_bid} XRP"
        )
    
    # Store previous highest bidder for notification
    previous_bidder_id = listing.get("highest_bidder_id")
    
    # Create bid record
    new_bid = {
        "id": str(uuid.uuid4()),
        "listing_id": listing["id"],
        "bidder_id": user["id"],
        "bidder_address": user["wallet_address"],
        "bidder_username": user.get("username"),
        "amount": bid.amount,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "is_winning": True
    }
    
    # Mark previous winning bid as not winning
    await db.bids.update_many(
        {"listing_id": listing["id"], "is_winning": True},
        {"$set": {"is_winning": False}}
    )
    
    await db.bids.insert_one(new_bid)
    
    # Update listing with new highest bid
    await db.listings.update_one(
        {"id": listing["id"]},
        {"$set": {
            "current_bid": bid.amount,
            "highest_bidder_id": user["id"],
            "highest_bidder_address": user["wallet_address"],
            "price_xrp": bid.amount,  # Update display price
            "updated_at": datetime.now(timezone.utc).isoformat()
        },
        "$inc": {"total_bids": 1}}
    )
    
    # Send outbid notification to previous highest bidder (with email)
    if previous_bidder_id and previous_bidder_id != user["id"]:
        # Get previous bidder info for email
        previous_bidder = await db.users.find_one({"id": previous_bidder_id}, {"_id": 0})
        await send_outbid_notification(
            user_id=previous_bidder_id,
            listing_title=listing['title'],
            new_bid_amount=bid.amount,
            listing_id=listing['id'],
            username=previous_bidder.get("username") if previous_bidder else None
        )
    
    result = await db.bids.find_one({"id": new_bid["id"]}, {"_id": 0})
    return BidResponse(**result)

@api_router.get("/bids/listing/{listing_id}", response_model=List[BidResponse])
async def get_listing_bids(listing_id: str, limit: int = 20):
    """Get bid history for a listing"""
    bids = await db.bids.find(
        {"listing_id": listing_id}, 
        {"_id": 0}
    ).sort("created_at", -1).limit(limit).to_list(limit)
    return [BidResponse(**b) for b in bids]

@api_router.get("/bids/my", response_model=List[BidResponse])
async def get_my_bids(user: dict = Depends(get_current_user)):
    """Get current user's bids"""
    bids = await db.bids.find(
        {"bidder_id": user["id"]}, 
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    return [BidResponse(**b) for b in bids]

@api_router.post("/auctions/{listing_id}/end")
async def end_auction(listing_id: str, user: dict = Depends(get_current_user)):
    """End an auction and create order for winner (seller or admin only)"""
    listing = await db.listings.find_one({"id": listing_id}, {"_id": 0})
    
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")
    
    if listing.get("listing_type") != "auction":
        raise HTTPException(status_code=400, detail="This listing is not an auction")
    
    if listing["seller_id"] != user["id"] and user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")
    
    if listing["status"] != "active":
        raise HTTPException(status_code=400, detail="Auction is not active")
    
    # Check reserve price
    reserve_met = True
    if listing.get("reserve_price"):
        current_bid = listing.get("current_bid", 0)
        if current_bid < listing["reserve_price"]:
            reserve_met = False
    
    if listing.get("highest_bidder_id") and reserve_met:
        # Get winner info
        winner = await db.users.find_one({"id": listing["highest_bidder_id"]}, {"_id": 0})
        
        # Update listing status
        await db.listings.update_one(
            {"id": listing_id},
            {"$set": {
                "status": "auction_ended",
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        # Send auction won notification to winner (with email)
        if winner:
            await send_auction_won_notification(
                user_id=winner["id"],
                listing_title=listing["title"],
                winning_bid=listing["current_bid"],
                listing_id=listing_id,
                username=winner.get("username")
            )
        
        return {
            "success": True,
            "message": "Auction ended successfully",
            "winner": {
                "id": winner["id"] if winner else None,
                "address": listing["highest_bidder_address"],
                "winning_bid": listing["current_bid"]
            },
            "reserve_met": reserve_met
        }
    else:
        # No bids or reserve not met
        await db.listings.update_one(
            {"id": listing_id},
            {"$set": {
                "status": "auction_ended_no_sale",
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
        
        return {
            "success": True,
            "message": "Auction ended with no winner" if not listing.get("highest_bidder_id") else "Reserve price not met",
            "winner": None,
            "reserve_met": reserve_met
        }

@api_router.get("/auctions/active", response_model=List[ListingResponse])
async def get_active_auctions():
    """Get all active auctions"""
    now = datetime.now(timezone.utc).isoformat()
    listings = await db.listings.find(
        {
            "listing_type": "auction",
            "status": "active",
            "auction_end_time": {"$gt": now}
        }, 
        {"_id": 0}
    ).sort("auction_end_time", 1).limit(20).to_list(20)
    return [ListingResponse(**l) for l in listings]

@api_router.get("/auctions/ending-soon", response_model=List[ListingResponse])
async def get_ending_soon_auctions():
    """Get auctions ending within 24 hours"""
    now = datetime.now(timezone.utc)
    soon = (now + timedelta(hours=24)).isoformat()
    listings = await db.listings.find(
        {
            "listing_type": "auction",
            "status": "active",
            "auction_end_time": {"$gt": now.isoformat(), "$lt": soon}
        }, 
        {"_id": 0}
    ).sort("auction_end_time", 1).limit(10).to_list(10)
    return [ListingResponse(**l) for l in listings]

# ===================== NOTIFICATION ROUTES =====================

@api_router.get("/notifications", response_model=List[NotificationResponse])
async def get_notifications(
    unread_only: bool = False,
    limit: int = 20,
    user: dict = Depends(get_current_user)
):
    """Get user's notifications"""
    query = {"user_id": user["id"]}
    if unread_only:
        query["read"] = False
    
    notifications = await db.notifications.find(
        query, 
        {"_id": 0}
    ).sort("created_at", -1).limit(limit).to_list(limit)
    return [NotificationResponse(**n) for n in notifications]

@api_router.get("/notifications/unread-count")
async def get_unread_count(user: dict = Depends(get_current_user)):
    """Get count of unread notifications"""
    count = await db.notifications.count_documents({
        "user_id": user["id"],
        "read": False
    })
    return {"unread_count": count}

@api_router.put("/notifications/{notification_id}/read")
async def mark_notification_read(
    notification_id: str,
    user: dict = Depends(get_current_user)
):
    """Mark a notification as read"""
    result = await db.notifications.update_one(
        {"id": notification_id, "user_id": user["id"]},
        {"$set": {"read": True}}
    )
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"success": True}

@api_router.put("/notifications/read-all")
async def mark_all_notifications_read(user: dict = Depends(get_current_user)):
    """Mark all notifications as read"""
    await db.notifications.update_many(
        {"user_id": user["id"], "read": False},
        {"$set": {"read": True}}
    )
    return {"success": True}

@api_router.delete("/notifications/{notification_id}")
async def delete_notification(
    notification_id: str,
    user: dict = Depends(get_current_user)
):
    """Delete a notification"""
    result = await db.notifications.delete_one({
        "id": notification_id, 
        "user_id": user["id"]
    })
    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"success": True}

# ===================== ORDER ROUTES =====================

@api_router.post("/orders", response_model=OrderResponse)
async def create_order(order: OrderCreate, user: dict = Depends(get_current_user)):
    """Create a new order (purchase a listing)"""
    listing = await db.listings.find_one({"id": order.listing_id, "status": "active"}, {"_id": 0})
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found or not available")
    
    if listing["seller_id"] == user["id"]:
        raise HTTPException(status_code=400, detail="Cannot buy your own listing")
    
    # Calculate platform fee
    price_xrp = listing["price_xrp"]
    platform_fee_xrp = round(price_xrp * (PLATFORM_FEE_PERCENT / 100), 6)
    seller_receives_xrp = round(price_xrp - platform_fee_xrp, 6)
    
    new_order = {
        "id": str(uuid.uuid4()),
        "listing_id": listing["id"],
        "listing_title": listing["title"],
        "listing_image": listing["images"][0] if listing["images"] else None,
        "buyer_id": user["id"],
        "buyer_address": user["wallet_address"],
        "seller_id": listing["seller_id"],
        "seller_address": listing["seller_address"],
        "price_xrp": price_xrp,
        "shipping_address": order.shipping_address,
        "escrow_status": "pending",
        "escrow_sequence": None,
        "escrow_tx_hash": None,
        "order_status": "pending_payment",
        "tracking_number": None,
        # Fee breakdown
        "platform_fee_xrp": platform_fee_xrp,
        "platform_fee_percent": PLATFORM_FEE_PERCENT,
        "seller_receives_xrp": seller_receives_xrp,
        "platform_wallet": PLATFORM_WALLET_ADDRESS,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.orders.insert_one(new_order)
    
    # Mark listing as sold
    await db.listings.update_one({"id": listing["id"]}, {"$set": {"status": "sold"}})
    
    result = await db.orders.find_one({"id": new_order["id"]}, {"_id": 0})
    return OrderResponse(**result)

@api_router.get("/orders/{order_id}", response_model=OrderResponse)
async def get_order(order_id: str, user: dict = Depends(get_current_user)):
    """Get order details"""
    order = await db.orders.find_one({"id": order_id}, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order["buyer_id"] != user["id"] and order["seller_id"] != user["id"] and user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return OrderResponse(**order)

@api_router.get("/my/orders", response_model=List[OrderResponse])
async def get_my_orders(user: dict = Depends(get_current_user)):
    """Get orders where user is buyer"""
    orders = await db.orders.find({"buyer_id": user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return [OrderResponse(**o) for o in orders]

@api_router.get("/my/sales", response_model=List[OrderResponse])
async def get_my_sales(user: dict = Depends(get_current_user)):
    """Get orders where user is seller"""
    orders = await db.orders.find({"seller_id": user["id"]}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return [OrderResponse(**o) for o in orders]

@api_router.put("/orders/{order_id}/status", response_model=OrderResponse)
async def update_order_status(order_id: str, status_update: OrderStatusUpdate, user: dict = Depends(get_current_user)):
    """Update order status (seller can mark shipped, buyer can confirm delivery)"""
    order = await db.orders.find_one({"id": order_id}, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    valid_transitions = {
        "pending_payment": ["paid"],
        "paid": ["shipped"],
        "shipped": ["delivered"],
        "delivered": ["completed", "disputed"]
    }
    
    current_status = order["order_status"]
    new_status = status_update.status
    
    if new_status not in valid_transitions.get(current_status, []):
        raise HTTPException(status_code=400, detail=f"Invalid status transition from {current_status} to {new_status}")
    
    # Verify permissions
    if new_status == "shipped" and order["seller_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Only seller can mark as shipped")
    if new_status in ["delivered", "completed"] and order["buyer_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Only buyer can confirm delivery")
    
    updates = {
        "order_status": new_status,
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    if status_update.tracking_number:
        updates["tracking_number"] = status_update.tracking_number
    
    # If completed, release escrow
    if new_status == "completed":
        updates["escrow_status"] = "released"
        # Update user reputation
        await db.users.update_one(
            {"id": order["seller_id"]},
            {"$inc": {"total_transactions": 1, "reputation_score": 0.1}}
        )
        await db.users.update_one(
            {"id": order["buyer_id"]},
            {"$inc": {"total_transactions": 1, "reputation_score": 0.1}}
        )
    
    await db.orders.update_one({"id": order_id}, {"$set": updates})
    updated = await db.orders.find_one({"id": order_id}, {"_id": 0})
    return OrderResponse(**updated)

@api_router.post("/orders/{order_id}/escrow/create")
async def create_escrow_for_order(order_id: str, user: dict = Depends(get_current_user)):
    """Mark escrow as created after buyer sends payment"""
    order = await db.orders.find_one({"id": order_id}, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order["buyer_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Only buyer can create escrow")
    
    if order["order_status"] != "pending_payment":
        raise HTTPException(status_code=400, detail="Order is not pending payment")
    
    # Generate mock escrow sequence for MVP
    escrow_sequence = int(datetime.now(timezone.utc).timestamp())
    
    await db.orders.update_one(
        {"id": order_id},
        {"$set": {
            "escrow_status": "locked",
            "escrow_sequence": escrow_sequence,
            "order_status": "paid",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    updated = await db.orders.find_one({"id": order_id}, {"_id": 0})
    return {"message": "Escrow created", "order": OrderResponse(**updated)}

@api_router.post("/orders/{order_id}/escrow/release")
async def release_escrow(order_id: str, user: dict = Depends(get_current_user)):
    """Release escrow funds to seller (buyer confirms delivery)"""
    order = await db.orders.find_one({"id": order_id}, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order["buyer_id"] != user["id"] and user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Only buyer or admin can release escrow")
    
    if order["escrow_status"] != "locked":
        raise HTTPException(status_code=400, detail="Escrow is not locked")
    
    await db.orders.update_one(
        {"id": order_id},
        {"$set": {
            "escrow_status": "released",
            "order_status": "completed",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Update reputation
    await db.users.update_one(
        {"id": order["seller_id"]},
        {"$inc": {"total_transactions": 1, "reputation_score": 0.1}}
    )
    await db.users.update_one(
        {"id": order["buyer_id"]},
        {"$inc": {"total_transactions": 1, "reputation_score": 0.1}}
    )
    
    updated = await db.orders.find_one({"id": order_id}, {"_id": 0})
    return {"message": "Escrow released", "order": OrderResponse(**updated)}

# ===================== SELLER DASHBOARD =====================

@api_router.get("/seller/dashboard")
async def get_seller_dashboard(user: dict = Depends(get_current_user)):
    """Get comprehensive seller dashboard with stats, earnings, and recent orders"""
    seller_id = user["id"]
    
    # Get all seller's orders
    orders = await db.orders.find(
        {"seller_id": seller_id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(1000)
    
    # Get seller's listings
    listings = await db.listings.find(
        {"seller_id": seller_id},
        {"_id": 0}
    ).to_list(100)
    
    # Calculate stats
    total_orders = len(orders)
    completed_orders = [o for o in orders if o.get("order_status") == "completed"]
    pending_orders = [o for o in orders if o.get("order_status") in ["pending_payment", "paid", "shipped"]]
    
    total_revenue = sum(o.get("price_xrp", 0) for o in completed_orders)
    total_fees_paid = sum(o.get("platform_fee_xrp", 0) or 0 for o in completed_orders)
    net_earnings = sum(o.get("seller_receives_xrp", 0) or o.get("price_xrp", 0) for o in completed_orders)
    
    # Active vs pending listings
    active_listings = len([l for l in listings if l.get("status") == "active"])
    pending_bond_listings = len([l for l in listings if l.get("status") == "pending_bond"])
    sold_listings = len([l for l in listings if l.get("status") == "sold"])
    
    # Bond summary
    total_bonds_locked = sum(l.get("bond_amount", 0) for l in listings if l.get("bond_status") == "locked")
    
    # Recent orders (last 10)
    recent_orders = orders[:10]
    
    # Monthly breakdown (last 6 months)
    monthly_stats = {}
    for order in completed_orders:
        created = order.get("created_at", "")[:7]  # YYYY-MM
        if created not in monthly_stats:
            monthly_stats[created] = {"revenue": 0, "fees": 0, "orders": 0}
        monthly_stats[created]["revenue"] += order.get("price_xrp", 0)
        monthly_stats[created]["fees"] += order.get("platform_fee_xrp", 0) or 0
        monthly_stats[created]["orders"] += 1
    
    # Sort monthly stats by date
    sorted_months = sorted(monthly_stats.items(), reverse=True)[:6]
    
    return {
        "summary": {
            "total_orders": total_orders,
            "completed_orders": len(completed_orders),
            "pending_orders": len(pending_orders),
            "total_revenue_xrp": round(total_revenue, 4),
            "total_fees_paid_xrp": round(total_fees_paid, 4),
            "net_earnings_xrp": round(net_earnings, 4),
            "platform_fee_percent": PLATFORM_FEE_PERCENT
        },
        "listings": {
            "total": len(listings),
            "active": active_listings,
            "pending_bond": pending_bond_listings,
            "sold": sold_listings,
            "bonds_locked_xrp": total_bonds_locked
        },
        "recent_orders": [
            {
                "id": o.get("id"),
                "listing_title": o.get("listing_title"),
                "price_xrp": o.get("price_xrp"),
                "platform_fee_xrp": o.get("platform_fee_xrp"),
                "seller_receives_xrp": o.get("seller_receives_xrp"),
                "status": o.get("order_status"),
                "created_at": o.get("created_at")
            }
            for o in recent_orders
        ],
        "monthly_breakdown": [
            {
                "month": month,
                "revenue_xrp": round(stats["revenue"], 4),
                "fees_xrp": round(stats["fees"], 4),
                "net_xrp": round(stats["revenue"] - stats["fees"], 4),
                "orders": stats["orders"]
            }
            for month, stats in sorted_months
        ]
    }

@api_router.get("/buyer/dashboard")
async def get_buyer_dashboard(user: dict = Depends(get_current_user)):
    """Get buyer dashboard with purchase history and stats"""
    buyer_id = user["id"]
    
    # Get all buyer's orders
    orders = await db.orders.find(
        {"buyer_id": buyer_id},
        {"_id": 0}
    ).sort("created_at", -1).to_list(100)
    
    # Calculate stats
    total_orders = len(orders)
    completed_orders = len([o for o in orders if o.get("order_status") == "completed"])
    pending_orders = len([o for o in orders if o.get("order_status") in ["pending_payment", "paid", "shipped"]])
    disputed_orders = len([o for o in orders if o.get("order_status") == "disputed"])
    total_spent = sum(o.get("price_xrp", 0) for o in orders)
    total_fees_paid = sum(o.get("platform_fee", 0) for o in orders)
    
    # Get active bids
    active_bids = await db.bids.find(
        {"bidder_id": buyer_id},
        {"_id": 0}
    ).sort("timestamp", -1).to_list(50)
    
    # Group active bids by listing
    bid_listing_ids = list(set(b.get("listing_id") for b in active_bids))
    active_auction_listings = await db.listings.find(
        {"id": {"$in": bid_listing_ids}, "status": "active", "listing_type": "auction"},
        {"_id": 0}
    ).to_list(50)
    
    winning_bids = []
    outbid_count = 0
    for listing in active_auction_listings:
        if listing.get("highest_bidder_id") == buyer_id:
            winning_bids.append({
                "listing_id": listing.get("id"),
                "listing_title": listing.get("title"),
                "listing_image": listing.get("images", [None])[0],
                "current_bid": listing.get("current_bid"),
                "auction_end_time": listing.get("auction_end_time")
            })
        else:
            # Check if user has bid on this but is not winning
            user_bids = [b for b in active_bids if b.get("listing_id") == listing.get("id")]
            if user_bids:
                outbid_count += 1
    
    # Monthly spending breakdown
    monthly_spending = {}
    for order in orders:
        created_at = order.get("created_at", "")
        if created_at:
            month = created_at[:7]  # YYYY-MM
            if month not in monthly_spending:
                monthly_spending[month] = {"spent": 0, "orders": 0}
            monthly_spending[month]["spent"] += order.get("price_xrp", 0)
            monthly_spending[month]["orders"] += 1
    
    sorted_months = sorted(monthly_spending.items(), reverse=True)[:6]
    
    return {
        "summary": {
            "total_orders": total_orders,
            "completed_orders": completed_orders,
            "pending_orders": pending_orders,
            "disputed_orders": disputed_orders,
            "total_spent_xrp": round(total_spent, 4),
            "total_fees_paid_xrp": round(total_fees_paid, 4),
            "active_bids": len(winning_bids),
            "outbid_count": outbid_count
        },
        "winning_bids": winning_bids,
        "recent_orders": [
            {
                "id": o.get("id"),
                "listing_title": o.get("listing_title"),
                "listing_image": o.get("listing_image"),
                "price_xrp": o.get("price_xrp"),
                "currency": o.get("currency", "XRP"),
                "status": o.get("order_status"),
                "seller_address": o.get("seller_address"),
                "created_at": o.get("created_at")
            }
            for o in orders[:10]
        ],
        "monthly_breakdown": [
            {
                "month": month,
                "spent_xrp": round(stats["spent"], 4),
                "orders": stats["orders"]
            }
            for month, stats in sorted_months
        ]
    }

# ===================== SHIPPING ROUTES =====================

from shipping_service import (
    get_all_carriers, get_carrier_info, get_tracking_url, 
    detect_carrier, get_tracking_status_mock, validate_tracking_number,
    SHIPMENT_STATUSES
)

@api_router.get("/shipping/carriers")
async def get_shipping_carriers():
    """Get all supported shipping carriers"""
    carriers = get_all_carriers()
    return {
        "carriers": [
            {
                "code": c["code"],
                "name": c["name"],
                "full_name": c["full_name"],
                "icon": c["icon"]
            }
            for c in carriers if c["code"] != "other"
        ] + [{"code": "other", "name": "Other", "full_name": "Other Carrier", "icon": "📬"}]
    }

@api_router.get("/shipping/track/{carrier}/{tracking_number}")
async def track_shipment(carrier: str, tracking_number: str):
    """Get tracking information for a shipment"""
    tracking_info = await get_tracking_status_mock(carrier, tracking_number)
    return tracking_info

@api_router.post("/shipping/validate")
async def validate_tracking(data: dict):
    """Validate a tracking number and detect carrier"""
    tracking_number = data.get("tracking_number", "")
    carrier = data.get("carrier", "")
    
    result = await validate_tracking_number(carrier, tracking_number)
    return result

@api_router.post("/orders/{order_id}/shipping")
async def update_order_shipping(order_id: str, shipping: ShippingUpdate, user: dict = Depends(get_current_user)):
    """Update shipping information for an order (seller only)"""
    order = await db.orders.find_one({"id": order_id}, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order["seller_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Only seller can update shipping")
    
    if order["order_status"] not in ["paid", "shipped"]:
        raise HTTPException(status_code=400, detail="Order must be paid before adding tracking")
    
    # Validate tracking number
    validation = await validate_tracking_number(shipping.carrier, shipping.tracking_number)
    if not validation["valid"]:
        raise HTTPException(status_code=400, detail=validation.get("error", "Invalid tracking number"))
    
    # Get tracking URL
    carrier_code = validation.get("suggested_carrier") or shipping.carrier
    tracking_url = get_tracking_url(carrier_code, shipping.tracking_number)
    carrier_info = get_carrier_info(carrier_code)
    
    # Update order
    update_data = {
        "tracking_number": shipping.tracking_number.upper().strip(),
        "shipping_carrier": carrier_code,
        "tracking_url": tracking_url,
        "shipping_status": "in_transit",
        "order_status": "shipped",
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.orders.update_one({"id": order_id}, {"$set": update_data})
    
    # Create notification for buyer
    notification = {
        "id": str(uuid.uuid4()),
        "user_id": order["buyer_id"],
        "type": "order_shipped",
        "title": "Order Shipped!",
        "message": f"Your order has been shipped via {carrier_info['name']}. Tracking: {shipping.tracking_number}",
        "link": f"/order/{order_id}",
        "read": False,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    await db.notifications.insert_one(notification)
    
    # Get updated order
    updated_order = await db.orders.find_one({"id": order_id}, {"_id": 0})
    return {
        "message": "Shipping information updated",
        "order": updated_order,
        "tracking": {
            "carrier": carrier_code,
            "carrier_name": carrier_info["name"],
            "tracking_number": shipping.tracking_number,
            "tracking_url": tracking_url
        }
    }

@api_router.get("/orders/{order_id}/tracking")
async def get_order_tracking(order_id: str, user: dict = Depends(get_current_user)):
    """Get tracking status for an order"""
    order = await db.orders.find_one({"id": order_id}, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    # Verify user is buyer or seller
    if order["buyer_id"] != user["id"] and order["seller_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Access denied")
    
    if not order.get("tracking_number"):
        return {"has_tracking": False, "message": "No tracking information available"}
    
    carrier = order.get("shipping_carrier", "other")
    tracking_number = order["tracking_number"]
    
    tracking_info = await get_tracking_status_mock(carrier, tracking_number)
    
    # If delivered, check if we should auto-complete the order
    if tracking_info.get("is_delivered") and order["order_status"] == "shipped":
        # Update shipping status
        await db.orders.update_one(
            {"id": order_id},
            {"$set": {
                "shipping_status": "delivered",
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
    
    return {
        "has_tracking": True,
        "order_id": order_id,
        **tracking_info
    }

# ===================== DISPUTE ROUTES =====================

async def select_random_jurors(exclude_user_ids: List[str], count: int = JURY_SIZE) -> List[dict]:
    """Select random active jurors excluding specified users"""
    eligible_jurors = await db.jurors.find(
        {
            "stake_status": "active",
            "user_id": {"$nin": exclude_user_ids}
        },
        {"_id": 0}
    ).to_list(100)
    
    if len(eligible_jurors) < count:
        return []  # Not enough jurors, fall back to admin
    
    import random
    # Weight by reputation score
    weights = [j.get("reputation_score", 100) for j in eligible_jurors]
    selected = random.choices(eligible_jurors, weights=weights, k=min(count, len(eligible_jurors)))
    
    # Ensure unique jurors
    unique_jurors = []
    seen_ids = set()
    for j in selected:
        if j["user_id"] not in seen_ids:
            unique_jurors.append(j)
            seen_ids.add(j["user_id"])
    
    # If we don't have enough unique jurors, add more
    while len(unique_jurors) < count and len(unique_jurors) < len(eligible_jurors):
        for j in eligible_jurors:
            if j["user_id"] not in seen_ids:
                unique_jurors.append(j)
                seen_ids.add(j["user_id"])
                if len(unique_jurors) >= count:
                    break
    
    return unique_jurors[:count]

@api_router.post("/disputes", response_model=DisputeResponse)
async def create_dispute(dispute: DisputeCreate, user: dict = Depends(get_current_user)):
    """Open a dispute for an order - automatically assigns jury if available"""
    order = await db.orders.find_one({"id": dispute.order_id}, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order["buyer_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Only buyer can open a dispute")
    
    if order["order_status"] in ["pending_payment", "completed"]:
        raise HTTPException(status_code=400, detail="Cannot dispute this order")
    
    # Check for existing dispute
    existing = await db.disputes.find_one({"order_id": dispute.order_id}, {"_id": 0})
    if existing:
        raise HTTPException(status_code=400, detail="Dispute already exists for this order")
    
    # Try to select jurors (exclude buyer and seller)
    exclude_ids = [order["buyer_id"], order["seller_id"]]
    jurors = await select_random_jurors(exclude_ids, JURY_SIZE)
    
    use_jury = len(jurors) >= JURY_SIZE
    voting_deadline = (datetime.now(timezone.utc) + timedelta(hours=VOTING_PERIOD_HOURS)).isoformat() if use_jury else None
    
    new_dispute = {
        "id": str(uuid.uuid4()),
        "order_id": order["id"],
        "buyer_id": order["buyer_id"],
        "seller_id": order["seller_id"],
        "reason": dispute.reason,
        "evidence": dispute.evidence,
        "status": "jury_voting" if use_jury else "open",
        "resolution_type": "jury" if use_jury else "admin",
        "juror_ids": [j["user_id"] for j in jurors] if use_jury else None,
        "jury_votes": [],
        "voting_deadline": voting_deadline,
        "admin_decision": None,
        "admin_notes": None,
        "jury_decision": None,
        "resolved_at": None,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.disputes.insert_one(new_dispute)
    
    # Update order status
    await db.orders.update_one(
        {"id": order["id"]},
        {"$set": {"order_status": "disputed", "updated_at": datetime.now(timezone.utc).isoformat()}}
    )
    
    # Notify jurors if jury selected
    if use_jury:
        for juror in jurors:
            notification = {
                "id": str(uuid.uuid4()),
                "user_id": juror["user_id"],
                "type": "jury_duty",
                "title": "Jury Duty Assignment",
                "message": f"You have been selected to arbitrate a dispute. Please review and vote within {VOTING_PERIOD_HOURS} hours.",
                "link": f"/disputes/{new_dispute['id']}",
                "read": False,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.notifications.insert_one(notification)
            
            # Update juror's case count
            await db.jurors.update_one(
                {"user_id": juror["user_id"]},
                {"$inc": {"total_cases": 1}}
            )
    
    result = await db.disputes.find_one({"id": new_dispute["id"]}, {"_id": 0})
    return DisputeResponse(**result)

@api_router.get("/disputes/{dispute_id}", response_model=DisputeResponse)
async def get_dispute(dispute_id: str, user: dict = Depends(get_current_user)):
    """Get dispute details"""
    dispute = await db.disputes.find_one({"id": dispute_id}, {"_id": 0})
    if not dispute:
        raise HTTPException(status_code=404, detail="Dispute not found")
    
    # Allow access to buyer, seller, assigned jurors, or admin
    is_juror = dispute.get("juror_ids") and user["id"] in dispute["juror_ids"]
    if dispute["buyer_id"] != user["id"] and dispute["seller_id"] != user["id"] and not is_juror and user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Not authorized")
    
    return DisputeResponse(**dispute)

@api_router.get("/my/disputes", response_model=List[DisputeResponse])
async def get_my_disputes(user: dict = Depends(get_current_user)):
    """Get user's disputes"""
    disputes = await db.disputes.find(
        {"$or": [{"buyer_id": user["id"]}, {"seller_id": user["id"]}]},
        {"_id": 0}
    ).to_list(100)
    return [DisputeResponse(**d) for d in disputes]

# ===================== JUROR ROUTES =====================

@api_router.get("/jurors/config")
async def get_juror_config():
    """Get juror system configuration"""
    return {
        "min_stake_xrp": JUROR_MIN_STAKE_XRP,
        "reward_per_case_xrp": JUROR_REWARD_XRP,
        "penalty_for_missed_xrp": JUROR_PENALTY_XRP,
        "jury_size": JURY_SIZE,
        "voting_period_hours": VOTING_PERIOD_HOURS
    }

@api_router.get("/jurors/stats")
async def get_juror_stats():
    """Get global juror statistics"""
    total_jurors = await db.jurors.count_documents({"stake_status": "active"})
    total_staked = await db.jurors.aggregate([
        {"$match": {"stake_status": "active"}},
        {"$group": {"_id": None, "total": {"$sum": "$stake_amount_xrp"}}}
    ]).to_list(1)
    total_cases = await db.disputes.count_documents({"resolution_type": "jury"})
    resolved_by_jury = await db.disputes.count_documents({"resolution_type": "jury", "status": "resolved"})
    
    return {
        "total_active_jurors": total_jurors,
        "total_staked_xrp": total_staked[0]["total"] if total_staked else 0,
        "total_jury_cases": total_cases,
        "resolved_by_jury": resolved_by_jury,
        "pending_cases": total_cases - resolved_by_jury
    }

@api_router.post("/jurors/stake")
async def stake_to_become_juror(stake: JurorStake, user: dict = Depends(get_current_user)):
    """Stake XRP to become a juror"""
    if stake.amount_xrp < JUROR_MIN_STAKE_XRP:
        raise HTTPException(status_code=400, detail=f"Minimum stake is {JUROR_MIN_STAKE_XRP} XRP")
    
    # Check if already a juror
    existing = await db.jurors.find_one({"user_id": user["id"]}, {"_id": 0})
    if existing and existing.get("stake_status") == "active":
        raise HTTPException(status_code=400, detail="Already an active juror")
    
    # In production, this would create an actual XRPL escrow transaction
    # For now, we simulate the staking
    juror_data = {
        "id": str(uuid.uuid4()),
        "user_id": user["id"],
        "wallet_address": user["wallet_address"],
        "username": user.get("username"),
        "stake_amount_xrp": stake.amount_xrp,
        "stake_status": "active",
        "stake_tx_hash": f"STAKE_{uuid.uuid4().hex[:16].upper()}",
        "total_cases": 0,
        "cases_voted": 0,
        "cases_missed": 0,
        "reputation_score": 100.0,
        "earnings_xrp": 0.0,
        "created_at": datetime.now(timezone.utc).isoformat()
    }
    
    if existing:
        # Reactivate juror
        await db.jurors.update_one(
            {"user_id": user["id"]},
            {"$set": {
                "stake_amount_xrp": stake.amount_xrp,
                "stake_status": "active",
                "stake_tx_hash": juror_data["stake_tx_hash"],
                "updated_at": datetime.now(timezone.utc).isoformat()
            }}
        )
    else:
        await db.jurors.insert_one(juror_data)
    
    result = await db.jurors.find_one({"user_id": user["id"]}, {"_id": 0})
    return {"message": "Successfully staked to become a juror", "juror": result}

@api_router.post("/jurors/withdraw")
async def withdraw_juror_stake(user: dict = Depends(get_current_user)):
    """Withdraw stake and stop being a juror"""
    juror = await db.jurors.find_one({"user_id": user["id"]}, {"_id": 0})
    if not juror:
        raise HTTPException(status_code=404, detail="Not a juror")
    
    if juror.get("stake_status") != "active":
        raise HTTPException(status_code=400, detail="Stake already withdrawn")
    
    # Check for pending cases
    pending_disputes = await db.disputes.find({
        "juror_ids": user["id"],
        "status": "jury_voting"
    }).to_list(10)
    
    # Check if user has voted on all pending
    for dispute in pending_disputes:
        votes = dispute.get("jury_votes", [])
        has_voted = any(v.get("juror_id") == user["id"] for v in votes)
        if not has_voted:
            raise HTTPException(
                status_code=400, 
                detail="Cannot withdraw while you have pending cases to vote on"
            )
    
    await db.jurors.update_one(
        {"user_id": user["id"]},
        {"$set": {
            "stake_status": "withdrawn",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    return {"message": "Stake withdrawn successfully", "amount_xrp": juror["stake_amount_xrp"]}

@api_router.get("/jurors/me")
async def get_my_juror_status(user: dict = Depends(get_current_user)):
    """Get current user's juror status"""
    juror = await db.jurors.find_one({"user_id": user["id"]}, {"_id": 0})
    if not juror:
        return {"is_juror": False}
    
    # Get pending cases
    pending_cases = await db.disputes.find({
        "juror_ids": user["id"],
        "status": "jury_voting"
    }, {"_id": 0}).to_list(20)
    
    return {
        "is_juror": juror.get("stake_status") == "active",
        "juror": juror,
        "pending_cases": len(pending_cases),
        "cases_to_vote": [
            {
                "dispute_id": d["id"],
                "order_id": d["order_id"],
                "reason": d["reason"],
                "voting_deadline": d.get("voting_deadline"),
                "has_voted": any(v.get("juror_id") == user["id"] for v in d.get("jury_votes", []))
            }
            for d in pending_cases
        ]
    }

@api_router.post("/disputes/{dispute_id}/vote")
async def submit_jury_vote(dispute_id: str, vote: JurorVote, user: dict = Depends(get_current_user)):
    """Submit a vote on a dispute (jurors only)"""
    dispute = await db.disputes.find_one({"id": dispute_id}, {"_id": 0})
    if not dispute:
        raise HTTPException(status_code=404, detail="Dispute not found")
    
    if dispute.get("status") != "jury_voting":
        raise HTTPException(status_code=400, detail="This dispute is not in voting phase")
    
    if not dispute.get("juror_ids") or user["id"] not in dispute["juror_ids"]:
        raise HTTPException(status_code=403, detail="You are not assigned to this case")
    
    # Check if already voted
    existing_votes = dispute.get("jury_votes", [])
    if any(v.get("juror_id") == user["id"] for v in existing_votes):
        raise HTTPException(status_code=400, detail="You have already voted")
    
    if vote.decision not in ["buyer", "seller"]:
        raise HTTPException(status_code=400, detail="Decision must be 'buyer' or 'seller'")
    
    # Check voting deadline
    deadline = dispute.get("voting_deadline")
    if deadline and datetime.fromisoformat(deadline.replace('Z', '+00:00')) < datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Voting period has ended")
    
    # Add vote
    new_vote = {
        "juror_id": user["id"],
        "decision": vote.decision,
        "reasoning": vote.reasoning,
        "voted_at": datetime.now(timezone.utc).isoformat()
    }
    
    existing_votes.append(new_vote)
    
    # Update juror stats
    await db.jurors.update_one(
        {"user_id": user["id"]},
        {
            "$inc": {"cases_voted": 1, "earnings_xrp": JUROR_REWARD_XRP}
        }
    )
    
    # Check if all jurors have voted
    update_data = {"jury_votes": existing_votes}
    
    if len(existing_votes) >= len(dispute["juror_ids"]):
        # Tally votes
        buyer_votes = sum(1 for v in existing_votes if v["decision"] == "buyer")
        seller_votes = sum(1 for v in existing_votes if v["decision"] == "seller")
        
        jury_decision = "buyer" if buyer_votes > seller_votes else "seller"
        
        update_data["status"] = "resolved"
        update_data["jury_decision"] = jury_decision
        update_data["resolved_at"] = datetime.now(timezone.utc).isoformat()
        
        # Update order based on decision
        order = await db.orders.find_one({"id": dispute["order_id"]}, {"_id": 0})
        if order:
            new_order_status = "refunded" if jury_decision == "buyer" else "completed"
            await db.orders.update_one(
                {"id": dispute["order_id"]},
                {"$set": {
                    "order_status": new_order_status,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }}
            )
        
        # Notify parties
        winner_id = dispute["buyer_id"] if jury_decision == "buyer" else dispute["seller_id"]
        loser_id = dispute["seller_id"] if jury_decision == "buyer" else dispute["buyer_id"]
        
        for uid, is_winner in [(winner_id, True), (loser_id, False)]:
            notification = {
                "id": str(uuid.uuid4()),
                "user_id": uid,
                "type": "dispute_resolved",
                "title": "Dispute Resolved" + (" in Your Favor!" if is_winner else ""),
                "message": f"The jury has ruled in favor of the {'buyer' if jury_decision == 'buyer' else 'seller'}. Votes: {buyer_votes}-{seller_votes}",
                "link": f"/order/{dispute['order_id']}",
                "read": False,
                "created_at": datetime.now(timezone.utc).isoformat()
            }
            await db.notifications.insert_one(notification)
    
    await db.disputes.update_one({"id": dispute_id}, {"$set": update_data})
    
    result = await db.disputes.find_one({"id": dispute_id}, {"_id": 0})
    return {"message": "Vote submitted successfully", "dispute": result}

@api_router.get("/jurors/leaderboard")
async def get_juror_leaderboard():
    """Get top jurors by reputation and cases"""
    jurors = await db.jurors.find(
        {"stake_status": "active"},
        {"_id": 0}
    ).sort("reputation_score", -1).limit(20).to_list(20)
    
    return {
        "leaderboard": [
            {
                "username": j.get("username") or f"Juror {j['wallet_address'][:8]}",
                "wallet_address": j["wallet_address"],
                "reputation_score": j.get("reputation_score", 100),
                "cases_voted": j.get("cases_voted", 0),
                "total_cases": j.get("total_cases", 0),
                "earnings_xrp": j.get("earnings_xrp", 0)
            }
            for j in jurors
        ]
    }

# ===================== ADMIN ROUTES =====================

@api_router.get("/admin/disputes", response_model=List[DisputeResponse])
async def get_all_disputes(user: dict = Depends(require_admin)):
    """Get all disputes (admin only)"""
    disputes = await db.disputes.find({}, {"_id": 0}).sort("created_at", -1).to_list(100)
    return [DisputeResponse(**d) for d in disputes]

@api_router.put("/admin/disputes/{dispute_id}/resolve", response_model=DisputeResponse)
async def resolve_dispute(dispute_id: str, resolution: DisputeResolve, user: dict = Depends(require_admin)):
    """Resolve a dispute (admin only)"""
    dispute = await db.disputes.find_one({"id": dispute_id}, {"_id": 0})
    if not dispute:
        raise HTTPException(status_code=404, detail="Dispute not found")
    
    if dispute["status"] != "open":
        raise HTTPException(status_code=400, detail="Dispute is not open")
    
    if resolution.decision not in ["buyer", "seller"]:
        raise HTTPException(status_code=400, detail="Decision must be 'buyer' or 'seller'")
    
    now = datetime.now(timezone.utc).isoformat()
    
    await db.disputes.update_one(
        {"id": dispute_id},
        {"$set": {
            "status": "resolved",
            "admin_decision": resolution.decision,
            "admin_notes": resolution.notes,
            "resolved_at": now
        }}
    )
    
    # Update order based on decision
    order = await db.orders.find_one({"id": dispute["order_id"]}, {"_id": 0})
    if order:
        if resolution.decision == "buyer":
            # Refund to buyer
            await db.orders.update_one(
                {"id": order["id"]},
                {"$set": {
                    "escrow_status": "refunded",
                    "order_status": "refunded",
                    "updated_at": now
                }}
            )
            # Relist the item
            await db.listings.update_one(
                {"id": order["listing_id"]},
                {"$set": {"status": "active"}}
            )
        else:
            # Release to seller
            await db.orders.update_one(
                {"id": order["id"]},
                {"$set": {
                    "escrow_status": "released",
                    "order_status": "completed",
                    "updated_at": now
                }}
            )
    
    result = await db.disputes.find_one({"id": dispute_id}, {"_id": 0})
    return DisputeResponse(**result)

@api_router.get("/admin/stats")
async def get_admin_stats(user: dict = Depends(require_admin)):
    """Get platform statistics"""
    total_users = await db.users.count_documents({})
    total_listings = await db.listings.count_documents({"status": "active"})
    total_orders = await db.orders.count_documents({})
    total_disputes = await db.disputes.count_documents({"status": "open"})
    
    return {
        "total_users": total_users,
        "active_listings": total_listings,
        "total_orders": total_orders,
        "open_disputes": total_disputes
    }

@api_router.get("/admin/fees")
async def get_platform_fees(user: dict = Depends(require_admin)):
    """Get platform fee statistics (admin only)"""
    # Get all completed orders with fees
    pipeline = [
        {"$match": {"order_status": {"$in": ["completed", "paid", "shipped", "delivered"]}}},
        {"$group": {
            "_id": None,
            "total_fees_collected": {"$sum": "$platform_fee_xrp"},
            "total_sales_volume": {"$sum": "$price_xrp"},
            "total_orders": {"$sum": 1}
        }}
    ]
    
    result = await db.orders.aggregate(pipeline).to_list(1)
    
    if result:
        stats = result[0]
        return {
            "total_fees_collected_xrp": round(stats.get("total_fees_collected", 0) or 0, 6),
            "total_sales_volume_xrp": round(stats.get("total_sales_volume", 0) or 0, 6),
            "total_orders_with_fees": stats.get("total_orders", 0),
            "platform_fee_percent": PLATFORM_FEE_PERCENT,
            "platform_wallet": PLATFORM_WALLET_ADDRESS
        }
    
    return {
        "total_fees_collected_xrp": 0,
        "total_sales_volume_xrp": 0,
        "total_orders_with_fees": 0,
        "platform_fee_percent": PLATFORM_FEE_PERCENT,
        "platform_wallet": PLATFORM_WALLET_ADDRESS
    }

@api_router.post("/admin/make-admin/{user_id}")
async def make_user_admin(user_id: str, admin: dict = Depends(require_admin)):
    """Make a user an admin"""
    target_user = await db.users.find_one({"id": user_id}, {"_id": 0})
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")
    
    await db.users.update_one({"id": user_id}, {"$set": {"role": "admin"}})
    return {"message": "User is now an admin"}

# ===================== CATEGORIES =====================

@api_router.get("/categories")
async def get_categories():
    """Get all listing categories"""
    categories = [
        {"id": "electronics", "name": "Electronics", "icon": "Laptop"},
        {"id": "fashion", "name": "Fashion", "icon": "Shirt"},
        {"id": "collectibles", "name": "Collectibles", "icon": "Trophy"},
        {"id": "art", "name": "Art", "icon": "Palette"},
        {"id": "gaming", "name": "Gaming", "icon": "Gamepad2"},
        {"id": "jewelry", "name": "Jewelry", "icon": "Gem"},
        {"id": "sports", "name": "Sports", "icon": "Dumbbell"},
        {"id": "other", "name": "Other", "icon": "Package"}
    ]
    return categories

# ===================== XRPL ROUTES =====================

from xrpl_service import xrpl_service

class XRPLWalletCreate(BaseModel):
    """Request to generate a new funded testnet wallet"""
    pass

class XRPLEscrowCreate(BaseModel):
    order_id: str
    buyer_seed: str

class XRPLEscrowRelease(BaseModel):
    order_id: str
    finisher_seed: str

@api_router.post("/xrpl/wallet/generate")
async def generate_xrpl_wallet():
    """Generate a new funded XRPL testnet wallet"""
    result = await xrpl_service.generate_funded_wallet()
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error", "Failed to generate wallet"))
    return result

@api_router.get("/xrpl/wallet/{address}/balance")
async def get_xrpl_balance(address: str):
    """Get the XRP balance for a wallet address"""
    result = await xrpl_service.get_account_balance(address)
    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("error", "Account not found"))
    return result

@api_router.get("/xrpl/wallet/{address}/info")
async def get_xrpl_account_info(address: str):
    """Get detailed account info from the ledger"""
    result = await xrpl_service.get_account_info(address)
    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("error", "Account not found"))
    return result

@api_router.get("/xrpl/wallet/{address}/transactions")
async def get_xrpl_transactions(address: str, limit: int = 20):
    """Get transaction history for a wallet"""
    result = await xrpl_service.get_transaction_history(address, limit)
    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("error", "Failed to fetch transactions"))
    return result

@api_router.get("/xrpl/wallet/{address}/escrows")
async def get_xrpl_escrows(address: str):
    """Get pending escrows for a wallet"""
    result = await xrpl_service.get_account_escrows(address)
    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("error", "Failed to fetch escrows"))
    return result

@api_router.post("/xrpl/escrow/create")
async def create_xrpl_escrow(data: XRPLEscrowCreate, user: dict = Depends(get_current_user)):
    """Create a real XRPL escrow for an order"""
    order = await db.orders.find_one({"id": data.order_id}, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order["buyer_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Only buyer can create escrow")
    
    if order["order_status"] != "pending_payment":
        raise HTTPException(status_code=400, detail="Order is not pending payment")
    
    # Create real escrow on XRPL testnet
    result = await xrpl_service.create_escrow(
        sender_seed=data.buyer_seed,
        recipient_address=order["seller_address"],
        amount_xrp=order["price_xrp"],
        release_after_seconds=120,  # 2 minutes for demo
        cancel_after_seconds=86400  # 24 hours
    )
    
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to create escrow"))
    
    # Update order with escrow details
    await db.orders.update_one(
        {"id": data.order_id},
        {"$set": {
            "escrow_status": "locked",
            "escrow_sequence": result["sequence"],
            "escrow_tx_hash": result["tx_hash"],
            "escrow_finish_after": result["finish_after"],
            "escrow_cancel_after": result["cancel_after"],
            "order_status": "paid",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    updated_order = await db.orders.find_one({"id": data.order_id}, {"_id": 0})
    return {
        "message": "Escrow created on XRPL testnet",
        "escrow": result,
        "order": OrderResponse(**updated_order)
    }

@api_router.post("/xrpl/escrow/release")
async def release_xrpl_escrow(data: XRPLEscrowRelease, user: dict = Depends(get_current_user)):
    """Release XRPL escrow funds to seller"""
    order = await db.orders.find_one({"id": data.order_id}, {"_id": 0})
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order["buyer_id"] != user["id"] and user["role"] != "admin":
        raise HTTPException(status_code=403, detail="Only buyer or admin can release escrow")
    
    if order["escrow_status"] != "locked":
        raise HTTPException(status_code=400, detail="Escrow is not locked")
    
    if not order.get("escrow_sequence"):
        raise HTTPException(status_code=400, detail="No escrow sequence found - use mock release instead")
    
    # Release escrow on XRPL
    result = await xrpl_service.finish_escrow(
        finisher_seed=data.finisher_seed,
        escrow_owner=order["buyer_address"],
        escrow_sequence=order["escrow_sequence"]
    )
    
    if not result.get("success"):
        # If release fails due to time, provide helpful message
        error = result.get("error", "Failed to release escrow")
        if "time" in error.lower() or "permission" in error.lower():
            raise HTTPException(
                status_code=400, 
                detail=f"Escrow release time not reached yet. Try again after the finish_after time. Error: {error}"
            )
        raise HTTPException(status_code=400, detail=error)
    
    # Update order
    await db.orders.update_one(
        {"id": data.order_id},
        {"$set": {
            "escrow_status": "released",
            "escrow_release_tx_hash": result["tx_hash"],
            "order_status": "completed",
            "updated_at": datetime.now(timezone.utc).isoformat()
        }}
    )
    
    # Update reputation
    await db.users.update_one(
        {"id": order["seller_id"]},
        {"$inc": {"total_transactions": 1, "reputation_score": 0.1}}
    )
    await db.users.update_one(
        {"id": order["buyer_id"]},
        {"$inc": {"total_transactions": 1, "reputation_score": 0.1}}
    )
    
    updated_order = await db.orders.find_one({"id": data.order_id}, {"_id": 0})
    return {
        "message": "Escrow released on XRPL testnet",
        "release": result,
        "order": OrderResponse(**updated_order)
    }

# ===================== XUMM WALLET ROUTES =====================

from xumm_service import xumm_service

class XummPayloadResponse(BaseModel):
    success: bool
    payload_uuid: Optional[str] = None
    qr_png: Optional[str] = None
    deeplink: Optional[str] = None
    websocket_url: Optional[str] = None
    error: Optional[str] = None

class XummStatusResponse(BaseModel):
    success: bool
    status: Optional[str] = None
    signed: Optional[bool] = None
    account: Optional[str] = None
    txid: Optional[str] = None
    error: Optional[str] = None

@api_router.get("/xumm/ping")
async def xumm_ping():
    """Test XUMM API connection"""
    result = await xumm_service.ping()
    return result

@api_router.post("/xumm/signin", response_model=XummPayloadResponse)
async def xumm_signin():
    """Create a XUMM sign-in payload for wallet authentication"""
    result = await xumm_service.create_signin_payload()
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error", "Failed to create XUMM payload"))
    return XummPayloadResponse(**result)

@api_router.get("/xumm/payload/{payload_uuid}/status", response_model=XummStatusResponse)
async def xumm_payload_status(payload_uuid: str):
    """Check the status of a XUMM payload"""
    result = await xumm_service.get_payload_status(payload_uuid)
    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("error", "Payload not found"))
    return XummStatusResponse(**result)

@api_router.post("/xumm/signin/complete")
async def xumm_signin_complete(payload_uuid: str):
    """Complete sign-in after user approves XUMM payload"""
    # Get payload status
    result = await xumm_service.get_payload_status(payload_uuid)
    
    if not result.get("success"):
        raise HTTPException(status_code=404, detail="Payload not found")
    
    if not result.get("signed"):
        raise HTTPException(status_code=400, detail="Payload not signed")
    
    wallet_address = result.get("account")
    if not wallet_address:
        raise HTTPException(status_code=400, detail="No wallet address in payload")
    
    # Check if user exists, create if not
    existing_user = await db.users.find_one(
        {"wallet_address": wallet_address}, 
        {"_id": 0}
    )
    
    if existing_user:
        user = existing_user
    else:
        # Create new user
        user = {
            "id": str(uuid.uuid4()),
            "wallet_address": wallet_address,
            "username": f"xumm_{wallet_address[:8]}",
            "email": None,
            "role": "buyer",
            "reputation_score": 0.0,
            "total_transactions": 0,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await db.users.insert_one(user)
        user = await db.users.find_one({"id": user["id"]}, {"_id": 0})
    
    # Generate JWT token
    token = create_jwt_token(user["id"], user["wallet_address"], user["role"])
    
    return {
        "success": True,
        "access_token": token,
        "token_type": "bearer",
        "user": UserResponse(**user),
        "txid": result.get("txid")
    }

@api_router.post("/xumm/payment")
async def xumm_create_payment(
    destination: str,
    amount_xrp: float,
    memo: Optional[str] = None,
    user: dict = Depends(get_current_user)
):
    """Create a XUMM payment payload for user to sign"""
    result = await xumm_service.create_payment_payload(destination, amount_xrp, memo)
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error", "Failed to create payment payload"))
    return result

@api_router.post("/xumm/escrow")
async def xumm_create_escrow(
    destination: str,
    amount_xrp: float,
    user: dict = Depends(get_current_user)
):
    """Create a XUMM escrow payload for user to sign"""
    result = await xumm_service.create_escrow_payload(destination, amount_xrp)
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error", "Failed to create escrow payload"))
    return result

# ===================== IMAGE UPLOAD ROUTES =====================

ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.webp'}
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB

class ImageUploadResponse(BaseModel):
    success: bool
    url: Optional[str] = None
    filename: Optional[str] = None
    error: Optional[str] = None

@api_router.post("/upload/image", response_model=ImageUploadResponse)
async def upload_image(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user)
):
    """Upload an image for a listing"""
    try:
        # Validate file extension
        ext = Path(file.filename).suffix.lower()
        if ext not in ALLOWED_EXTENSIONS:
            raise HTTPException(
                status_code=400, 
                detail=f"File type not allowed. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"
            )
        
        # Read file content
        content = await file.read()
        
        # Validate file size
        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=400, 
                detail=f"File too large. Max size: {MAX_FILE_SIZE // (1024*1024)}MB"
            )
        
        # Generate unique filename
        unique_id = str(uuid.uuid4())[:8]
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        safe_filename = f"{timestamp}_{unique_id}{ext}"
        
        # Save file
        file_path = UPLOAD_DIR / safe_filename
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(content)
        
        # Generate URL (will be served via static files)
        image_url = f"/api/uploads/{safe_filename}"
        
        logger.info(f"Image uploaded: {safe_filename} by user {user['id']}")
        
        return ImageUploadResponse(
            success=True,
            url=image_url,
            filename=safe_filename
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Image upload failed: {e}")
        return ImageUploadResponse(
            success=False,
            error=str(e)
        )

@api_router.post("/upload/images")
async def upload_multiple_images(
    files: List[UploadFile] = File(...),
    user: dict = Depends(get_current_user)
):
    """Upload multiple images for a listing"""
    if len(files) > 5:
        raise HTTPException(status_code=400, detail="Maximum 5 images allowed")
    
    uploaded = []
    errors = []
    
    for file in files:
        try:
            ext = Path(file.filename).suffix.lower()
            if ext not in ALLOWED_EXTENSIONS:
                errors.append(f"{file.filename}: Invalid file type")
                continue
            
            content = await file.read()
            
            if len(content) > MAX_FILE_SIZE:
                errors.append(f"{file.filename}: File too large")
                continue
            
            unique_id = str(uuid.uuid4())[:8]
            timestamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
            safe_filename = f"{timestamp}_{unique_id}{ext}"
            
            file_path = UPLOAD_DIR / safe_filename
            async with aiofiles.open(file_path, 'wb') as f:
                await f.write(content)
            
            image_url = f"/api/uploads/{safe_filename}"
            uploaded.append({
                "url": image_url,
                "filename": safe_filename,
                "original_name": file.filename
            })
            
        except Exception as e:
            errors.append(f"{file.filename}: {str(e)}")
    
    return {
        "success": len(uploaded) > 0,
        "uploaded": uploaded,
        "errors": errors,
        "count": len(uploaded)
    }

@api_router.delete("/upload/{filename}")
async def delete_image(filename: str, user: dict = Depends(get_current_user)):
    """Delete an uploaded image"""
    file_path = UPLOAD_DIR / filename
    
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="Image not found")
    
    # Security check - ensure filename is safe
    if ".." in filename or "/" in filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    
    try:
        file_path.unlink()
        return {"success": True, "message": "Image deleted"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to delete: {str(e)}")

# ===================== HEALTH CHECK =====================

@api_router.get("/")
async def root():
    return {"message": "XRPL Marketplace API", "version": "1.0.0"}

@api_router.get("/health")
async def health_check():
    return {"status": "healthy", "service": "XRPL Marketplace API"}

# Include the router in the main app
app.include_router(api_router)

# Mount static files for uploaded images
app.mount("/api/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# ===================== BACKGROUND TASKS =====================

import asyncio

async def process_expired_auctions():
    """Background task to automatically end expired auctions"""
    while True:
        try:
            now = datetime.now(timezone.utc).isoformat()
            
            # Find all active auctions that have passed their end time
            expired_auctions = await db.listings.find({
                "listing_type": "auction",
                "status": "active",
                "auction_end_time": {"$lt": now}
            }, {"_id": 0}).to_list(100)
            
            for auction in expired_auctions:
                try:
                    listing_id = auction["id"]
                    
                    # Check reserve price
                    reserve_met = True
                    if auction.get("reserve_price"):
                        current_bid = auction.get("current_bid", 0)
                        if current_bid < auction["reserve_price"]:
                            reserve_met = False
                    
                    if auction.get("highest_bidder_id") and reserve_met:
                        # Auction has a winner
                        winner = await db.users.find_one(
                            {"id": auction["highest_bidder_id"]}, 
                            {"_id": 0}
                        )
                        seller = await db.users.find_one(
                            {"id": auction["seller_id"]}, 
                            {"_id": 0}
                        )
                        
                        # Update listing status
                        await db.listings.update_one(
                            {"id": listing_id},
                            {"$set": {
                                "status": "auction_ended",
                                "updated_at": datetime.now(timezone.utc).isoformat()
                            }}
                        )
                        
                        # Send auction won notification to winner
                        if winner:
                            await send_auction_won_notification(
                                user_id=winner["id"],
                                listing_title=auction["title"],
                                winning_bid=auction["current_bid"],
                                listing_id=listing_id,
                                username=winner.get("username")
                            )
                        
                        # Notify seller that auction ended with winner
                        if seller and EMAIL_ENABLED:
                            try:
                                from email_service import get_auction_ended_email, send_email
                                subject, html_content = get_auction_ended_email(
                                    username=seller.get("username"),
                                    listing_title=auction["title"],
                                    had_bids=True,
                                    winning_bid=auction["current_bid"],
                                    listing_url=f"{FRONTEND_URL}/listing/{listing_id}"
                                )
                                if seller.get("email"):
                                    await send_email(seller["email"], subject, html_content)
                            except Exception as e:
                                logger.error(f"Failed to send seller notification: {e}")
                        
                        logger.info(f"Auto-ended auction {listing_id} with winner {auction.get('highest_bidder_address')}")
                    else:
                        # No bids or reserve not met
                        await db.listings.update_one(
                            {"id": listing_id},
                            {"$set": {
                                "status": "auction_ended_no_sale",
                                "updated_at": datetime.now(timezone.utc).isoformat()
                            }}
                        )
                        
                        # Notify seller
                        seller = await db.users.find_one(
                            {"id": auction["seller_id"]}, 
                            {"_id": 0}
                        )
                        if seller:
                            await create_notification(
                                user_id=seller["id"],
                                notification_type="auction_ended",
                                title="Auction Ended",
                                message=f"Your auction for '{auction['title']}' ended without a winner",
                                link=f"/listing/{listing_id}"
                            )
                        
                        logger.info(f"Auto-ended auction {listing_id} with no winner")
                        
                except Exception as e:
                    logger.error(f"Error processing expired auction {auction.get('id')}: {e}")
                    
        except Exception as e:
            logger.error(f"Error in auction expiry task: {e}")
        
        # Check every 30 seconds
        await asyncio.sleep(30)

@app.on_event("startup")
async def startup_event():
    """Start background tasks on application startup"""
    asyncio.create_task(process_expired_auctions())
    logger.info("Started auction expiry background task")

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
