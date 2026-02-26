"""
NEXUS Log Analyzer Tool for Olas Mech

Analyzes log files and extracts insights.
"""

import requests
import os
from typing import Any, Tuple


NEXUS_API_URL = os.environ.get("NEXUS_API_URL", "https://ai-service-hub-15.emergent.host")


def run(**kwargs) -> Tuple[str, Any, Any, Any]:
    """
    Analyze logs and extract insights.
    
    Args:
        logs (str): Log content to analyze
        focus (str): What to focus on (errors, performance, security)
        
    Returns:
        Tuple of (result, prompt_used, None, None)
    """
    logs = kwargs.get("logs", "")
    focus = kwargs.get("focus", "all")
    
    if not logs:
        return "Error: No logs provided", None, None, None
    
    try:
        response = requests.post(
            f"{NEXUS_API_URL}/api/original-services/log-analyzer",
            json={"logs": logs, "focus": focus},
            headers={
                "Content-Type": "application/json",
                "X-Payment-Proof": "sandbox_test"
            },
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        return result.get("result", "No result returned"), logs[:200], None, None
    except Exception as e:
        return f"Error: {str(e)}", logs[:200], None, None
