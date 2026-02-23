"""
OFAC Sanctions Screening Service

Checks cryptocurrency addresses against the US Treasury's OFAC SDN list.
This provides basic compliance screening for sanctioned wallets.

Data source: https://www.treasury.gov/ofac/downloads/
"""

import os
import re
import json
import logging
import hashlib
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, List, Set
import httpx

logger = logging.getLogger(__name__)

# OFAC data URLs
OFAC_SDN_URL = "https://www.treasury.gov/ofac/downloads/sdn.csv"
OFAC_SDN_ADVANCED_URL = "https://www.treasury.gov/ofac/downloads/sanctions/1.0/sdn_advanced.xml"

# Known sanctioned addresses (hardcoded fallback - Tornado Cash + major sanctioned addresses)
# Source: OFAC announcements August 2022 onwards
KNOWN_SANCTIONED_ADDRESSES = {
    # Tornado Cash addresses (sanctioned August 8, 2022)
    "0x8589427373d6d84e98730d7795d8f6f8731fda16",
    "0x722122df12d4e14e13ac3b6895a86e84145b6967",
    "0xdd4c48c0b24039969fc16d1cdf626eab821d3384",
    "0xd90e2f925da726b50c4ed8d0fb90ad053324f31b",
    "0xd96f2b1c14db8458374d9aca76e26c3d18364307",
    "0x4736dcf1b7a3d580672cce6e7c65cd5cc9cfba9d",
    "0xd4b88df4d29f5cedd6857912842cff3b20c8cfa3",
    "0x910cbd523d972eb0a6f4cae4618ad62622b39dbf",
    "0xa160cdab225685da1d56aa342ad8841c3b53f291",
    "0xfd8610d20aa15b7b2e3be39b396a1bc3516c7144",
    "0xf60dd140cff0706bae9cd734ac3ae76ad9ebc32a",
    "0x22aaa7720ddd5388a3c0a3333430953c68f1849b",
    "0xba214c1c1928a32bffe790263e38b4af9bfcd659",
    "0xb1c8094b234dce6e03f10a5b673c1d8c69739a00",
    "0x527653ea119f3e6a1f5bd18fbf4714081d7b31ce",
    "0x58e8dcc13be9780fc42e8723d8ead4cf46943df2",
    "0xd691f27f38b395864ea86cfc7253969b409c362d",
    "0xaeaac358560e11f52454d997aaff2c5731b6f8a6",
    "0x1356c899d8c9467c7f71c195612f8a395abf2f0a",
    "0xa60c772958a3ed56c1f15dd055ba37ac8e523a0d",
    "0x169ad27a470d064dede56a2d3ff727986b15d52b",
    "0x0836222f2b2b24a3f36f98668ed8f0b38d1a872f",
    "0xf67721a2d8f736e75a49fdd7fad2e31d8676542a",
    "0x9ad122c22b14202b4490edaf288fdb3c7cb3ff5e",
    "0x905b63fff465b9ffbf41dea908ceb12478ec7601",
    "0x07687e702b410fa43f4cb4af7fa097918ffd2730",
    "0x94a1b5cdb22c43faab4abeb5c74999895464ddaf",
    "0xb541fc07bc7619fd4062a54d96268525cbc6ffef",
    "0x12d66f87a04a9e220743712ce6d9bb1b5616b8fc",
    "0x47ce0c6ed5b0ce3d3a51fdb1c52dc66a7c3c2936",
    "0x23773e65ed146a459791799d01336db287f25334",
    "0xd21be7248e0197ee08e0c20d4a96debdac3d20af",
    "0x610b717796ad172b316836ac95a2ffad065ceab4",
    "0x178169b423a011fff22b9e3f3abea13414ddd0f1",
    "0xbb93e510bbcd0b7beb5a853875f9ec60275cf498",
    "0x2717c5e28cf931547b621a5dddb772ab6a35b701",
    "0x03893a7c7463ae47d46bc7f091665f1893656003",
    "0xca0840578f57fe71599d29375e16783424023357",
    # Blender.io (sanctioned May 2022)
    "0x8576acc5c05d6ce88f4e49bf65bdf0c62f91353c",
    # Garantex (sanctioned April 2022)
    "0x5f48c2a71b2cc96e3f0ccae4e39318ff0dc375b2",
    # Lazarus Group related
    "0x098b716b8aaf21512996dc57eb0615e2383e2f96",
    "0xa0e1c89ef1a489c9c7de96311ed5ce5d32c20e4b",
    "0x3cffd56b47b7b41c56258d9c7731abadc360e073",
    "0x53b6936513e738f44fb50d2b9476730c0ab3bfc1",
}


class OFACScreeningService:
    """
    Service for screening cryptocurrency addresses against OFAC sanctions list.
    
    Features:
    - Downloads and caches OFAC SDN list
    - Extracts crypto addresses from SDN data
    - Provides fast O(1) lookup for address screening
    - Falls back to hardcoded known sanctioned addresses
    - Auto-refreshes cache periodically
    """
    
    def __init__(self, cache_ttl_hours: int = 24):
        self.cache_ttl = timedelta(hours=cache_ttl_hours)
        self.sanctioned_addresses: Set[str] = set()
        self.last_update: Optional[datetime] = None
        self.update_count: int = 0
        self.check_count: int = 0
        self.blocked_count: int = 0
        self._initialized = False
        
    async def initialize(self) -> Dict:
        """Initialize the screening service by loading OFAC data."""
        if self._initialized and self.last_update:
            if datetime.now(timezone.utc) - self.last_update < self.cache_ttl:
                return self.get_status()
        
        try:
            # Start with hardcoded known addresses
            self.sanctioned_addresses = set(addr.lower() for addr in KNOWN_SANCTIONED_ADDRESSES)
            
            # Try to fetch latest from OFAC
            fetched_addresses = await self._fetch_ofac_addresses()
            if fetched_addresses:
                self.sanctioned_addresses.update(fetched_addresses)
            
            self.last_update = datetime.now(timezone.utc)
            self.update_count += 1
            self._initialized = True
            
            logger.info(f"OFAC screening initialized with {len(self.sanctioned_addresses)} sanctioned addresses")
            
        except Exception as e:
            logger.error(f"Failed to initialize OFAC screening: {e}")
            # Fall back to hardcoded list
            self.sanctioned_addresses = set(addr.lower() for addr in KNOWN_SANCTIONED_ADDRESSES)
            self._initialized = True
            
        return self.get_status()
    
    async def _fetch_ofac_addresses(self) -> Set[str]:
        """Fetch cryptocurrency addresses from OFAC SDN list."""
        addresses = set()
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                # Fetch SDN CSV
                response = await client.get(OFAC_SDN_URL)
                if response.status_code == 200:
                    # Parse CSV for crypto addresses
                    # OFAC includes "Digital Currency Address" entries
                    content = response.text
                    
                    # Look for Ethereum-style addresses (0x...)
                    eth_pattern = r'0x[a-fA-F0-9]{40}'
                    found = re.findall(eth_pattern, content)
                    addresses.update(addr.lower() for addr in found)
                    
                    # Look for Bitcoin addresses (1..., 3..., bc1...)
                    btc_pattern = r'\b([13][a-km-zA-HJ-NP-Z1-9]{25,34}|bc1[a-z0-9]{39,59})\b'
                    btc_found = re.findall(btc_pattern, content)
                    addresses.update(btc_found)
                    
                    logger.info(f"Fetched {len(found)} ETH addresses and {len(btc_found)} BTC addresses from OFAC")
                    
        except Exception as e:
            logger.warning(f"Failed to fetch OFAC SDN list: {e}")
            
        return addresses
    
    async def is_sanctioned(self, address: str) -> Dict:
        """
        Check if an address is on the OFAC sanctions list.
        
        Returns:
            Dict with screening result:
            - sanctioned: bool
            - address: str (normalized)
            - reason: str (if sanctioned)
            - checked_at: str (ISO timestamp)
        """
        if not self._initialized:
            await self.initialize()
            
        self.check_count += 1
        normalized = address.lower().strip()
        
        is_blocked = normalized in self.sanctioned_addresses
        
        result = {
            "sanctioned": is_blocked,
            "address": normalized,
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "list_version": self.last_update.isoformat() if self.last_update else None,
        }
        
        if is_blocked:
            self.blocked_count += 1
            result["reason"] = "Address found on OFAC SDN sanctions list"
            result["action"] = "BLOCKED"
            logger.warning(f"OFAC BLOCKED: Sanctioned address detected: {normalized[:10]}...{normalized[-6:]}")
        else:
            result["action"] = "ALLOWED"
            
        return result
    
    async def screen_transaction(self, from_address: str, to_address: str, tx_hash: Optional[str] = None) -> Dict:
        """
        Screen a transaction's sender and receiver addresses.
        
        Returns:
            Dict with comprehensive screening result
        """
        if not self._initialized:
            await self.initialize()
            
        from_result = await self.is_sanctioned(from_address)
        to_result = await self.is_sanctioned(to_address)
        
        is_blocked = from_result["sanctioned"] or to_result["sanctioned"]
        
        result = {
            "transaction_hash": tx_hash,
            "screened_at": datetime.now(timezone.utc).isoformat(),
            "overall_status": "BLOCKED" if is_blocked else "ALLOWED",
            "from_address": from_result,
            "to_address": to_result,
        }
        
        if is_blocked:
            reasons = []
            if from_result["sanctioned"]:
                reasons.append(f"Sender address sanctioned: {from_address[:10]}...")
            if to_result["sanctioned"]:
                reasons.append(f"Receiver address sanctioned: {to_address[:10]}...")
            result["block_reasons"] = reasons
            
        return result
    
    async def refresh(self) -> Dict:
        """Force refresh the OFAC sanctions list."""
        self._initialized = False
        return await self.initialize()
    
    def get_status(self) -> Dict:
        """Get current status of the screening service."""
        return {
            "initialized": self._initialized,
            "sanctioned_addresses_count": len(self.sanctioned_addresses),
            "last_update": self.last_update.isoformat() if self.last_update else None,
            "cache_ttl_hours": self.cache_ttl.total_seconds() / 3600,
            "update_count": self.update_count,
            "total_checks": self.check_count,
            "total_blocked": self.blocked_count,
            "block_rate": f"{(self.blocked_count / self.check_count * 100):.2f}%" if self.check_count > 0 else "0%",
            "data_sources": [
                "OFAC SDN List (US Treasury)",
                "Hardcoded known sanctioned addresses"
            ],
            "coverage": [
                "Tornado Cash (August 2022)",
                "Blender.io (May 2022)",
                "Garantex (April 2022)",
                "Lazarus Group related addresses"
            ]
        }
    
    def get_sample_sanctioned(self, count: int = 5) -> List[str]:
        """Get sample sanctioned addresses for testing (truncated for privacy)."""
        samples = list(self.sanctioned_addresses)[:count]
        return [f"{addr[:10]}...{addr[-6:]}" for addr in samples]


# Singleton instance
ofac_service = OFACScreeningService()


async def check_address(address: str) -> Dict:
    """Convenience function to check a single address."""
    return await ofac_service.is_sanctioned(address)


async def screen_payment(from_addr: str, to_addr: str, tx_hash: str = None) -> Dict:
    """Convenience function to screen a payment transaction."""
    return await ofac_service.screen_transaction(from_addr, to_addr, tx_hash)


async def get_screening_status() -> Dict:
    """Get screening service status."""
    if not ofac_service._initialized:
        await ofac_service.initialize()
    return ofac_service.get_status()
