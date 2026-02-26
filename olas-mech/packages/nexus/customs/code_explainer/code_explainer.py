"""
NEXUS Code Explainer Tool for Olas Mech

Explains code snippets in plain English.
"""

import requests
import os
from typing import Any, Tuple


NEXUS_API_URL = os.environ.get("NEXUS_API_URL", "https://ai-service-hub-15.emergent.host")


def run(**kwargs) -> Tuple[str, Any, Any, Any]:
    """
    Explain code in plain English.
    
    Args:
        code (str): The code to explain
        language (str): Programming language (optional, auto-detected)
        
    Returns:
        Tuple of (result, prompt_used, None, None)
    """
    code = kwargs.get("code", "")
    language = kwargs.get("language", "auto")
    
    if not code:
        return "Error: No code provided", None, None, None
    
    try:
        response = requests.post(
            f"{NEXUS_API_URL}/api/original-services/code-explainer",
            json={"code": code, "language": language},
            headers={
                "Content-Type": "application/json",
                "X-Payment-Proof": "sandbox_test"
            },
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        return result.get("result", "No result returned"), code, None, None
    except Exception as e:
        return f"Error: {str(e)}", code, None, None
