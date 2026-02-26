"""
NEXUS Regex Generator Tool for Olas Mech

Generates regex patterns from descriptions.
"""

import requests
import os
from typing import Any, Tuple


NEXUS_API_URL = os.environ.get("NEXUS_API_URL", "https://ai-service-hub-15.emergent.host")


def run(**kwargs) -> Tuple[str, Any, Any, Any]:
    """
    Generate regex pattern from description.
    
    Args:
        description (str): Description of what to match
        
    Returns:
        Tuple of (result, prompt_used, None, None)
    """
    description = kwargs.get("description", "")
    
    if not description:
        return "Error: No description provided", None, None, None
    
    try:
        response = requests.post(
            f"{NEXUS_API_URL}/api/original-services/regex-generator",
            json={"description": description},
            headers={
                "Content-Type": "application/json",
                "X-Payment-Proof": "sandbox_test"
            },
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        return result.get("result", "No result returned"), description, None, None
    except Exception as e:
        return f"Error: {str(e)}", description, None, None
