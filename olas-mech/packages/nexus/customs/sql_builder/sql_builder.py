"""
NEXUS SQL Builder Tool for Olas Mech

Generates SQL queries from natural language descriptions.
"""

import requests
import os
from typing import Any, Tuple


NEXUS_API_URL = os.environ.get("NEXUS_API_URL", "https://ai-service-hub-15.emergent.host")


def run(**kwargs) -> Tuple[str, Any, Any, Any]:
    """
    Generate SQL query from natural language.
    
    Args:
        description (str): Natural language description of the query
        dialect (str): SQL dialect (mysql, postgresql, sqlite, etc.)
        
    Returns:
        Tuple of (result, prompt_used, None, None)
    """
    description = kwargs.get("description", "")
    dialect = kwargs.get("dialect", "postgresql")
    
    if not description:
        return "Error: No description provided", None, None, None
    
    try:
        response = requests.post(
            f"{NEXUS_API_URL}/api/original-services/sql-builder",
            json={"description": description, "dialect": dialect},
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
