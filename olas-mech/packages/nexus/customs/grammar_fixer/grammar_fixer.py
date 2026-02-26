"""
NEXUS Grammar Fixer Tool for Olas Mech

Fixes grammar errors and improves writing quality.
"""

import requests
import os
from typing import Any, Dict, Tuple


NEXUS_API_URL = os.environ.get("NEXUS_API_URL", "https://ai-service-hub-15.emergent.host")


def run(**kwargs) -> Tuple[str, Any, Any, Any]:
    """
    Fix grammar and improve writing quality.
    
    Args:
        text (str): The text to fix
        
    Returns:
        Tuple of (result, prompt_used, None, None)
    """
    text = kwargs.get("text", "")
    
    if not text:
        return "Error: No text provided", None, None, None
    
    try:
        response = requests.post(
            f"{NEXUS_API_URL}/api/original-services/grammar-fixer",
            json={"text": text},
            headers={
                "Content-Type": "application/json",
                "X-Payment-Proof": "sandbox_test"
            },
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        return result.get("result", "No result returned"), text, None, None
    except Exception as e:
        return f"Error: {str(e)}", text, None, None
