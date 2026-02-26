"""
NEXUS Code Review Tool for Olas Mech

Reviews code for security, performance, and best practices.
"""

import requests
import os
from typing import Any, Tuple


NEXUS_API_URL = os.environ.get("NEXUS_API_URL", "https://ai-service-hub-15.emergent.host")


def run(**kwargs) -> Tuple[str, Any, Any, Any]:
    """
    Review code for issues and improvements.
    
    Args:
        code (str): Code to review
        focus (str): Review focus (security, performance, style, all)
        
    Returns:
        Tuple of (result, prompt_used, None, None)
    """
    code = kwargs.get("code", "")
    focus = kwargs.get("focus", "all")
    
    if not code:
        return "Error: No code provided", None, None, None
    
    try:
        response = requests.post(
            f"{NEXUS_API_URL}/api/original-services/code-review",
            json={"code": code, "focus": focus},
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
