"""
NEXUS Documentation Writer Tool for Olas Mech

Generates documentation for code.
"""

import requests
import os
from typing import Any, Tuple


NEXUS_API_URL = os.environ.get("NEXUS_API_URL", "https://ai-service-hub-15.emergent.host")


def run(**kwargs) -> Tuple[str, Any, Any, Any]:
    """
    Generate documentation for code.
    
    Args:
        code (str): Code to document
        style (str): Documentation style (readme, api, inline)
        
    Returns:
        Tuple of (result, prompt_used, None, None)
    """
    code = kwargs.get("code", "")
    style = kwargs.get("style", "readme")
    
    if not code:
        return "Error: No code provided", None, None, None
    
    try:
        response = requests.post(
            f"{NEXUS_API_URL}/api/original-services/documentation-writer",
            json={"code": code, "style": style},
            headers={
                "Content-Type": "application/json",
                "X-Payment-Proof": "sandbox_test"
            },
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        return result.get("result", "No result returned"), code[:200], None, None
    except Exception as e:
        return f"Error: {str(e)}", code[:200], None, None
