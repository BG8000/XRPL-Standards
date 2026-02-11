"""
Protocol-specific routes
"""
from .acp import router as acp_router
from .a2a import router as a2a_router
from .anp import router as anp_router
from .agui import router as agui_router
from .aitp import router as aitp_router
from .agents_json import router as agents_json_router

__all__ = [
    'acp_router',
    'a2a_router', 
    'anp_router',
    'agui_router',
    'aitp_router',
    'agents_json_router'
]
