"""
NEXUS Research Assistant Tool for Olas Mech

Provides deep research on any topic.
"""

import requests
import os
from typing import Any, Tuple


NEXUS_API_URL = os.environ.get("NEXUS_API_URL", "https://ai-service-hub-15.emergent.host")


def run(**kwargs) -> Tuple[str, Any, Any, Any]:
    """
    Research a topic in depth.
    
    Args:
        topic (str): Topic to research
        depth (str): Research depth (quick, detailed, comprehensive)
        
    Returns:
        Tuple of (result, prompt_used, None, None)
    """
    topic = kwargs.get("topic", "")
    depth = kwargs.get("depth", "detailed")
    
    if not topic:
        return "Error: No topic provided", None, None, None
    
    try:
        response = requests.post(
            f"{NEXUS_API_URL}/api/original-services/research",
            json={"topic": topic, "depth": depth},
            headers={
                "Content-Type": "application/json",
                "X-Payment-Proof": "sandbox_test"
            },
            timeout=90
        )
        response.raise_for_status()
        result = response.json()
        return result.get("result", "No result returned"), topic, None, None
    except Exception as e:
        return f"Error: {str(e)}", topic, None, None
