"""
NEXUS Meeting Notes Tool for Olas Mech

Generates structured meeting notes with action items.
"""

import requests
import os
from typing import Any, Tuple


NEXUS_API_URL = os.environ.get("NEXUS_API_URL", "https://ai-service-hub-15.emergent.host")


def run(**kwargs) -> Tuple[str, Any, Any, Any]:
    """
    Generate meeting notes from transcript.
    
    Args:
        transcript (str): Meeting transcript or notes
        
    Returns:
        Tuple of (result, prompt_used, None, None)
    """
    transcript = kwargs.get("transcript", "")
    
    if not transcript:
        return "Error: No transcript provided", None, None, None
    
    try:
        response = requests.post(
            f"{NEXUS_API_URL}/api/original-services/meeting-notes",
            json={"transcript": transcript},
            headers={
                "Content-Type": "application/json",
                "X-Payment-Proof": "sandbox_test"
            },
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        return result.get("result", "No result returned"), transcript[:200], None, None
    except Exception as e:
        return f"Error: {str(e)}", transcript[:200], None, None
