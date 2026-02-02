"""
Shipping Carrier Integration Service
Supports multiple carriers: USPS, UPS, FedEx, DHL, and more
"""
import httpx
import os
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, List
import logging

logger = logging.getLogger(__name__)

# Supported shipping carriers with their tracking URL templates
SHIPPING_CARRIERS = {
    "usps": {
        "name": "USPS",
        "full_name": "United States Postal Service",
        "tracking_url": "https://tools.usps.com/go/TrackConfirmAction?qtc_tLabels1={tracking_number}",
        "icon": "📮",
        "regex_patterns": [r"^(94|93|92|94|95)\d{20}$", r"^\d{22}$"]
    },
    "ups": {
        "name": "UPS",
        "full_name": "United Parcel Service",
        "tracking_url": "https://www.ups.com/track?tracknum={tracking_number}",
        "icon": "📦",
        "regex_patterns": [r"^1Z[A-Z0-9]{16}$", r"^T\d{10}$"]
    },
    "fedex": {
        "name": "FedEx",
        "full_name": "Federal Express",
        "tracking_url": "https://www.fedex.com/fedextrack/?trknbr={tracking_number}",
        "icon": "🚚",
        "regex_patterns": [r"^\d{12,22}$"]
    },
    "dhl": {
        "name": "DHL",
        "full_name": "DHL Express",
        "tracking_url": "https://www.dhl.com/en/express/tracking.html?AWB={tracking_number}",
        "icon": "✈️",
        "regex_patterns": [r"^\d{10,11}$"]
    },
    "amazon": {
        "name": "Amazon",
        "full_name": "Amazon Logistics",
        "tracking_url": "https://track.amazon.com/tracking/{tracking_number}",
        "icon": "📦",
        "regex_patterns": [r"^TBA\d+$"]
    },
    "royal_mail": {
        "name": "Royal Mail",
        "full_name": "Royal Mail (UK)",
        "tracking_url": "https://www.royalmail.com/track-your-item#/tracking-results/{tracking_number}",
        "icon": "👑",
        "regex_patterns": [r"^[A-Z]{2}\d{9}GB$"]
    },
    "canada_post": {
        "name": "Canada Post",
        "full_name": "Canada Post",
        "tracking_url": "https://www.canadapost-postescanada.ca/track-reperage/en#/search?searchFor={tracking_number}",
        "icon": "🍁",
        "regex_patterns": [r"^\d{16}$"]
    },
    "australia_post": {
        "name": "Australia Post",
        "full_name": "Australia Post",
        "tracking_url": "https://auspost.com.au/mypost/track/#/details/{tracking_number}",
        "icon": "🦘",
        "regex_patterns": [r"^[A-Z]{2}\d{9}AU$"]
    },
    "other": {
        "name": "Other",
        "full_name": "Other Carrier",
        "tracking_url": None,
        "icon": "📬",
        "regex_patterns": []
    }
}

# Shipment status mapping
SHIPMENT_STATUSES = {
    "pre_transit": {"label": "Pre-Transit", "description": "Label created, awaiting pickup", "color": "gray"},
    "in_transit": {"label": "In Transit", "description": "Package is on its way", "color": "blue"},
    "out_for_delivery": {"label": "Out for Delivery", "description": "Package will be delivered today", "color": "amber"},
    "delivered": {"label": "Delivered", "description": "Package has been delivered", "color": "green"},
    "returned": {"label": "Returned", "description": "Package returned to sender", "color": "red"},
    "failure": {"label": "Delivery Failed", "description": "Delivery attempt failed", "color": "red"},
    "unknown": {"label": "Unknown", "description": "Status unknown", "color": "gray"}
}

def get_carrier_info(carrier_code: str) -> Dict:
    """Get carrier information by code"""
    return SHIPPING_CARRIERS.get(carrier_code.lower(), SHIPPING_CARRIERS["other"])

def get_all_carriers() -> List[Dict]:
    """Get all supported carriers"""
    return [
        {"code": code, **info}
        for code, info in SHIPPING_CARRIERS.items()
    ]

def get_tracking_url(carrier_code: str, tracking_number: str) -> Optional[str]:
    """Generate tracking URL for a carrier"""
    carrier = get_carrier_info(carrier_code)
    url_template = carrier.get("tracking_url")
    if url_template and tracking_number:
        return url_template.format(tracking_number=tracking_number)
    return None

def detect_carrier(tracking_number: str) -> Optional[str]:
    """Try to detect carrier from tracking number format"""
    import re
    
    tracking_number = tracking_number.upper().strip()
    
    for carrier_code, carrier_info in SHIPPING_CARRIERS.items():
        for pattern in carrier_info.get("regex_patterns", []):
            if re.match(pattern, tracking_number):
                return carrier_code
    
    return None

async def get_tracking_status_mock(carrier_code: str, tracking_number: str) -> Dict:
    """
    Get tracking status - Mock implementation
    In production, this would call actual carrier APIs or a service like EasyPost/Shippo
    """
    # For demo purposes, return mock data based on tracking number
    # In production, integrate with actual carrier APIs
    
    import hashlib
    
    # Generate deterministic mock status based on tracking number
    hash_val = int(hashlib.md5(tracking_number.encode()).hexdigest(), 16)
    
    statuses = ["pre_transit", "in_transit", "in_transit", "out_for_delivery", "delivered"]
    status_index = hash_val % len(statuses)
    status = statuses[status_index]
    
    # Mock tracking events
    events = []
    base_date = datetime.now(timezone.utc)
    
    if status_index >= 0:
        events.append({
            "status": "pre_transit",
            "description": "Shipping label created",
            "location": "Origin facility",
            "timestamp": (base_date - timedelta(days=5)).isoformat()
        })
    
    if status_index >= 1:
        events.append({
            "status": "in_transit",
            "description": "Package picked up",
            "location": "Local post office",
            "timestamp": (base_date - timedelta(days=4)).isoformat()
        })
    
    if status_index >= 2:
        events.append({
            "status": "in_transit",
            "description": "In transit to destination",
            "location": "Regional distribution center",
            "timestamp": (base_date - timedelta(days=2)).isoformat()
        })
    
    if status_index >= 3:
        events.append({
            "status": "out_for_delivery",
            "description": "Out for delivery",
            "location": "Local delivery facility",
            "timestamp": (base_date - timedelta(hours=6)).isoformat()
        })
    
    if status_index >= 4:
        events.append({
            "status": "delivered",
            "description": "Delivered - Left at front door",
            "location": "Destination address",
            "timestamp": base_date.isoformat()
        })
    
    carrier = get_carrier_info(carrier_code)
    
    return {
        "carrier": carrier_code,
        "carrier_name": carrier["name"],
        "tracking_number": tracking_number,
        "tracking_url": get_tracking_url(carrier_code, tracking_number),
        "status": status,
        "status_details": SHIPMENT_STATUSES.get(status, SHIPMENT_STATUSES["unknown"]),
        "estimated_delivery": (base_date + timedelta(days=1)).isoformat() if status != "delivered" else None,
        "events": list(reversed(events)),
        "last_updated": datetime.now(timezone.utc).isoformat(),
        "is_delivered": status == "delivered"
    }

async def validate_tracking_number(carrier_code: str, tracking_number: str) -> Dict:
    """Validate a tracking number format"""
    if not tracking_number or len(tracking_number) < 5:
        return {"valid": False, "error": "Tracking number too short"}
    
    detected = detect_carrier(tracking_number)
    
    return {
        "valid": True,
        "tracking_number": tracking_number.upper().strip(),
        "detected_carrier": detected,
        "suggested_carrier": detected or carrier_code
    }
