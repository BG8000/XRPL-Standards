"""AI Assistant models"""
from pydantic import BaseModel
from typing import Optional, List, Dict, Any


class AIParseRequest(BaseModel):
    description: str
    name: Optional[str] = None


class AIParseResponse(BaseModel):
    enhanced_description: str
    suggested_tags: List[str]
    suggested_category: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    suggested_price: float


class AIEnhanceRequest(BaseModel):
    text: str
    field_type: str  # "description", "name", "tags"
