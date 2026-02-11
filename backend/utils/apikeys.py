"""API Key utilities"""
import secrets
import hashlib


def generate_api_key() -> tuple[str, str, str]:
    """Generate an API key and return (full_key, prefix, hash)"""
    full_key = f"nxs_{secrets.token_urlsafe(32)}"
    prefix = full_key[:12]
    key_hash = hashlib.sha256(full_key.encode()).hexdigest()
    return full_key, prefix, key_hash


def hash_api_key(key: str) -> str:
    """Hash an API key for storage"""
    return hashlib.sha256(key.encode()).hexdigest()


def verify_api_key(provided_key: str, stored_hash: str) -> bool:
    """Verify an API key against its stored hash"""
    return hash_api_key(provided_key) == stored_hash
