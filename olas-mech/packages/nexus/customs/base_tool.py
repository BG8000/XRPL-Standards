"""
NEXUS AI Services - Base Tool Module

This module provides the base functionality for all NEXUS AI tools
that can be deployed as Olas mechs.
"""

import os
import requests
from typing import Any, Dict, Optional
import logging

logger = logging.getLogger(__name__)

# Configuration
NEXUS_API_URL = os.environ.get("NEXUS_API_URL", "https://ai-service-hub-15.emergent.host")
NEXUS_API_KEY = os.environ.get("NEXUS_API_KEY", "sandbox_test")


class NexusToolBase:
    """Base class for all NEXUS AI tools."""
    
    service_endpoint: str = ""
    service_name: str = ""
    description: str = ""
    
    @classmethod
    def call_nexus_api(
        cls,
        payload: Dict[str, Any],
        timeout: int = 60
    ) -> Dict[str, Any]:
        """
        Call the NEXUS API endpoint for this tool.
        
        Args:
            payload: Request payload for the API
            timeout: Request timeout in seconds
            
        Returns:
            API response as dictionary
        """
        url = f"{NEXUS_API_URL}/api/original-services/{cls.service_endpoint}"
        headers = {
            "Content-Type": "application/json",
            "X-Payment-Proof": NEXUS_API_KEY
        }
        
        try:
            response = requests.post(
                url,
                json=payload,
                headers=headers,
                timeout=timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            logger.error(f"NEXUS API call failed: {e}")
            return {"error": str(e), "success": False}
    
    @classmethod
    def run(cls, **kwargs) -> str:
        """
        Execute the tool. Override in subclasses.
        
        Args:
            **kwargs: Tool-specific arguments
            
        Returns:
            Result string
        """
        raise NotImplementedError("Subclasses must implement run()")


def create_tool_response(result: str, success: bool = True, metadata: Optional[Dict] = None) -> Dict[str, Any]:
    """
    Create a standardized tool response.
    
    Args:
        result: The main result string
        success: Whether the operation succeeded
        metadata: Optional additional metadata
        
    Returns:
        Standardized response dictionary
    """
    response = {
        "result": result,
        "success": success,
        "source": "nexus-ai-services"
    }
    if metadata:
        response["metadata"] = metadata
    return response
