"""
NEXUS Error Explainer Tool for Olas Mech

Explains error messages and suggests fixes.
"""

import requests
import os
from typing import Any, Tuple


NEXUS_API_URL = os.environ.get("NEXUS_API_URL", "https://ai-service-hub-15.emergent.host")


def run(**kwargs) -> Tuple[str, Any, Any, Any]:
    """
    Explain error message and suggest fixes.
    
    Args:
        error_message (str): The error message to explain
        context (str): Additional context about the error
        
    Returns:
        Tuple of (result, prompt_used, None, None)
    """
    error_message = kwargs.get("error_message", "")
    context = kwargs.get("context", "")
    
    if not error_message:
        return "Error: No error message provided", None, None, None
    
    try:
        response = requests.post(
            f"{NEXUS_API_URL}/api/original-services/error-explainer",
            json={"error_message": error_message, "context": context},
            headers={
                "Content-Type": "application/json",
                "X-Payment-Proof": "sandbox_test"
            },
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        return result.get("result", "No result returned"), error_message, None, None
    except Exception as e:
        return f"Error: {str(e)}", error_message, None, None
