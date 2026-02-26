"""
NEXUS Translator Tool for Olas Mech

Translates text between languages.
"""

import requests
import os
from typing import Any, Tuple


NEXUS_API_URL = os.environ.get("NEXUS_API_URL", "https://ai-service-hub-15.emergent.host")


def run(**kwargs) -> Tuple[str, Any, Any, Any]:
    """
    Translate text to target language.
    
    Args:
        text (str): The text to translate
        target_language (str): Target language code (es, fr, de, ja, zh, etc.)
        
    Returns:
        Tuple of (result, prompt_used, None, None)
    """
    text = kwargs.get("text", "")
    target_language = kwargs.get("target_language", "en")
    
    if not text:
        return "Error: No text provided", None, None, None
    
    try:
        response = requests.post(
            f"{NEXUS_API_URL}/api/original-services/translator",
            json={"text": text, "target_language": target_language},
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
