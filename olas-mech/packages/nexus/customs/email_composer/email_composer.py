"""
NEXUS Email Composer Tool for Olas Mech

Composes professional emails.
"""

import requests
import os
from typing import Any, Tuple


NEXUS_API_URL = os.environ.get("NEXUS_API_URL", "https://ai-service-hub-15.emergent.host")


def run(**kwargs) -> Tuple[str, Any, Any, Any]:
    """
    Compose a professional email.
    
    Args:
        context (str): Context/purpose of the email
        tone (str): Tone of the email (formal, friendly, urgent)
        recipient (str): Who the email is for
        
    Returns:
        Tuple of (result, prompt_used, None, None)
    """
    context = kwargs.get("context", "")
    tone = kwargs.get("tone", "professional")
    recipient = kwargs.get("recipient", "")
    
    if not context:
        return "Error: No context provided", None, None, None
    
    try:
        response = requests.post(
            f"{NEXUS_API_URL}/api/original-services/email-composer",
            json={"context": context, "tone": tone, "recipient": recipient},
            headers={
                "Content-Type": "application/json",
                "X-Payment-Proof": "sandbox_test"
            },
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        return result.get("result", "No result returned"), context, None, None
    except Exception as e:
        return f"Error: {str(e)}", context, None, None
