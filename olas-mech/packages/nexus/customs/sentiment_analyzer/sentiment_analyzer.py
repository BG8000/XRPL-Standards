"""
NEXUS Sentiment Analyzer Tool for Olas Mech

Analyzes sentiment and emotional tone.
"""

import requests
import os
from typing import Any, Tuple


NEXUS_API_URL = os.environ.get("NEXUS_API_URL", "https://ai-service-hub-15.emergent.host")


def run(**kwargs) -> Tuple[str, Any, Any, Any]:
    """
    Analyze sentiment and emotional tone.
    
    Args:
        text (str): Text to analyze
        
    Returns:
        Tuple of (result, prompt_used, None, None)
    """
    text = kwargs.get("text", "")
    
    if not text:
        return "Error: No text provided", None, None, None
    
    try:
        response = requests.post(
            f"{NEXUS_API_URL}/api/original-services/sentiment-analyzer",
            json={"text": text},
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
