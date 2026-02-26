"""
NEXUS Summarizer Tool for Olas Mech

Summarizes long text into key points.
"""

import requests
import os
from typing import Any, Tuple


NEXUS_API_URL = os.environ.get("NEXUS_API_URL", "https://ai-service-hub-15.emergent.host")


def run(**kwargs) -> Tuple[str, Any, Any, Any]:
    """
    Summarize text into key points.
    
    Args:
        text (str): Text to summarize
        length (str): Summary length (short, medium, long)
        
    Returns:
        Tuple of (result, prompt_used, None, None)
    """
    text = kwargs.get("text", "")
    length = kwargs.get("length", "medium")
    
    if not text:
        return "Error: No text provided", None, None, None
    
    try:
        response = requests.post(
            f"{NEXUS_API_URL}/api/original-services/summarizer",
            json={"text": text, "length": length},
            headers={
                "Content-Type": "application/json",
                "X-Payment-Proof": "sandbox_test"
            },
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        return result.get("result", "No result returned"), text[:200], None, None
    except Exception as e:
        return f"Error: {str(e)}", text[:200], None, None
