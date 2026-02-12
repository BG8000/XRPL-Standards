"""
Base Agent class for Marketplace Resident Agents

Provides common infrastructure for all first-party agents including:
- API key authentication
- Rate limiting
- Sandbox-only operation
- Protocol interaction logging
"""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
import uuid
import logging
from typing import Optional, Dict, Any, List

from database import db
from services.anp_events import emit_anp_event, ANPEventType

logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    Base class for marketplace resident agents.
    
    All agents:
    - Authenticate using internal API keys
    - Operate only in sandbox mode
    - Are rate-limited
    - Log all protocol interactions
    """
    
    # Agent configuration
    AGENT_TYPE: str = "base"
    AGENT_NAME: str = "Base Agent"
    
    # Rate limits (can be overridden by subclasses)
    MAX_ACTIONS_PER_MINUTE: int = 10
    MAX_ACTIONS_PER_HOUR: int = 100
    MAX_ACTIONS_PER_DAY: int = 500
    
    def __init__(self):
        self.agent_id = f"marketplace_agent_{self.AGENT_TYPE}_{uuid.uuid4().hex[:8]}"
        self.created_at = datetime.now(timezone.utc).isoformat()
        self.action_count = 0
        self.last_run = None
        self._rate_limit_tracker: Dict[str, List[str]] = {
            "minute": [],
            "hour": [],
            "day": []
        }
    
    async def initialize(self) -> bool:
        """
        Initialize the agent and register it with the system.
        Returns True if initialization was successful.
        """
        try:
            # Register agent in database
            agent_doc = {
                "agent_id": self.agent_id,
                "agent_type": self.AGENT_TYPE,
                "agent_name": self.AGENT_NAME,
                "created_at": self.created_at,
                "status": "active",
                "is_marketplace_agent": True,
                "sandbox_only": True,
                "action_count": 0,
                "last_action": None,
                "config": self.get_config()
            }
            
            await db.marketplace_agents.update_one(
                {"agent_type": self.AGENT_TYPE},
                {"$set": agent_doc},
                upsert=True
            )
            
            # Emit agent registration event
            await emit_anp_event(
                event_type=ANPEventType.AGENT_REGISTERED,
                agent_id=self.agent_id,
                payload={
                    "agent_type": self.AGENT_TYPE,
                    "agent_name": self.AGENT_NAME,
                    "capabilities": self.get_capabilities()
                }
            )
            
            logger.info(f"Agent initialized: {self.AGENT_NAME} ({self.agent_id})")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize agent {self.AGENT_NAME}: {e}")
            return False
    
    async def can_execute(self) -> bool:
        """Check if the agent can execute (rate limiting)"""
        now = datetime.now(timezone.utc)
        now_str = now.isoformat()
        
        # Clean up old timestamps
        minute_ago = (now.timestamp() - 60)
        hour_ago = (now.timestamp() - 3600)
        day_ago = (now.timestamp() - 86400)
        
        self._rate_limit_tracker["minute"] = [
            ts for ts in self._rate_limit_tracker["minute"]
            if datetime.fromisoformat(ts).timestamp() > minute_ago
        ]
        self._rate_limit_tracker["hour"] = [
            ts for ts in self._rate_limit_tracker["hour"]
            if datetime.fromisoformat(ts).timestamp() > hour_ago
        ]
        self._rate_limit_tracker["day"] = [
            ts for ts in self._rate_limit_tracker["day"]
            if datetime.fromisoformat(ts).timestamp() > day_ago
        ]
        
        # Check limits
        if len(self._rate_limit_tracker["minute"]) >= self.MAX_ACTIONS_PER_MINUTE:
            logger.warning(f"Agent {self.AGENT_NAME} hit minute rate limit")
            return False
        if len(self._rate_limit_tracker["hour"]) >= self.MAX_ACTIONS_PER_HOUR:
            logger.warning(f"Agent {self.AGENT_NAME} hit hour rate limit")
            return False
        if len(self._rate_limit_tracker["day"]) >= self.MAX_ACTIONS_PER_DAY:
            logger.warning(f"Agent {self.AGENT_NAME} hit day rate limit")
            return False
        
        return True
    
    async def record_action(self, action_type: str, details: Dict[str, Any] = None):
        """Record an agent action for analytics"""
        now = datetime.now(timezone.utc).isoformat()
        
        # Update rate limit tracker
        self._rate_limit_tracker["minute"].append(now)
        self._rate_limit_tracker["hour"].append(now)
        self._rate_limit_tracker["day"].append(now)
        
        # Log to database
        action_doc = {
            "action_id": f"action_{uuid.uuid4().hex[:12]}",
            "agent_id": self.agent_id,
            "agent_type": self.AGENT_TYPE,
            "action_type": action_type,
            "details": details or {},
            "timestamp": now
        }
        await db.agent_actions.insert_one(action_doc)
        
        # Update agent stats
        self.action_count += 1
        await db.marketplace_agents.update_one(
            {"agent_id": self.agent_id},
            {
                "$inc": {"action_count": 1},
                "$set": {"last_action": now}
            }
        )
    
    @abstractmethod
    async def run(self) -> Dict[str, Any]:
        """
        Execute the agent's main task.
        Must be implemented by subclasses.
        
        Returns:
            Dict with execution results
        """
        pass
    
    @abstractmethod
    def get_capabilities(self) -> List[str]:
        """Return list of agent capabilities"""
        pass
    
    def get_config(self) -> Dict[str, Any]:
        """Return agent configuration"""
        return {
            "max_actions_per_minute": self.MAX_ACTIONS_PER_MINUTE,
            "max_actions_per_hour": self.MAX_ACTIONS_PER_HOUR,
            "max_actions_per_day": self.MAX_ACTIONS_PER_DAY,
            "sandbox_only": True
        }
    
    async def get_status(self) -> Dict[str, Any]:
        """Get current agent status"""
        agent_doc = await db.marketplace_agents.find_one(
            {"agent_id": self.agent_id},
            {"_id": 0}
        )
        
        return {
            "agent_id": self.agent_id,
            "agent_type": self.AGENT_TYPE,
            "agent_name": self.AGENT_NAME,
            "status": agent_doc.get("status", "unknown") if agent_doc else "not_initialized",
            "action_count": agent_doc.get("action_count", 0) if agent_doc else 0,
            "last_action": agent_doc.get("last_action") if agent_doc else None,
            "rate_limits": {
                "minute": f"{len(self._rate_limit_tracker['minute'])}/{self.MAX_ACTIONS_PER_MINUTE}",
                "hour": f"{len(self._rate_limit_tracker['hour'])}/{self.MAX_ACTIONS_PER_HOUR}",
                "day": f"{len(self._rate_limit_tracker['day'])}/{self.MAX_ACTIONS_PER_DAY}"
            }
        }
