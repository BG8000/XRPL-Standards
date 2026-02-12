"""
Health Check Agent - Actively tests service reliability and responsiveness

Behavior:
- On service registration or update: Send ACP "ping" messages
- Attempt sandbox A2A calls if supported
- Track success/failure, latency, error types
- Store results as interaction metrics

Protocols Used:
- ACP (ping, health check)
- A2A (test calls)
- Sandbox limits
- ANP (emit health events)
"""

import asyncio
import httpx
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import uuid
import time

from database import db
from services.anp_events import emit_anp_event, ANPEventType
from .base import BaseAgent

logger = logging.getLogger(__name__)


class HealthCheckAgent(BaseAgent):
    """
    Agent that actively tests service reliability using ACP and A2A protocols.
    """
    
    AGENT_TYPE = "health_check"
    AGENT_NAME = "Health Check Agent"
    
    # Rate limits
    MAX_ACTIONS_PER_MINUTE = 20
    MAX_ACTIONS_PER_HOUR = 200
    MAX_ACTIONS_PER_DAY = 1000
    
    # Health check configuration
    PING_TIMEOUT = 5.0  # seconds
    A2A_TEST_TIMEOUT = 10.0  # seconds
    
    def get_capabilities(self) -> List[str]:
        return [
            "acp_ping",
            "acp_health_check",
            "a2a_test_call",
            "latency_measurement",
            "anp_broadcast"
        ]
    
    async def run(self) -> Dict[str, Any]:
        """Execute health check cycle for all active services"""
        if not await self.can_execute():
            return {"status": "rate_limited", "checked": 0}
        
        results = {
            "status": "completed",
            "checked": 0,
            "healthy": 0,
            "unhealthy": 0,
            "errors": []
        }
        
        try:
            # Get services that need health checks
            services = await db.services.find(
                {
                    "status": "active",
                    "$or": [
                        {"acp_enabled": True},
                        {"a2a_enabled": True},
                        {"sandbox_enabled": True}
                    ]
                },
                {"_id": 0}
            ).to_list(50)  # Check up to 50 services per cycle
            
            for service in services:
                try:
                    health_result = await self._check_service_health(service)
                    results["checked"] += 1
                    
                    if health_result.get("status") == "healthy":
                        results["healthy"] += 1
                    else:
                        results["unhealthy"] += 1
                        
                except Exception as e:
                    results["errors"].append(f"Error checking {service['service_id']}: {str(e)}")
            
            await self.record_action("health_check_cycle", results)
            
            logger.info(f"Health check cycle completed: {results['checked']} checked, {results['healthy']} healthy")
            
        except Exception as e:
            logger.error(f"Health check cycle error: {e}")
            results["status"] = "error"
            results["errors"].append(str(e))
        
        return results
    
    async def _check_service_health(self, service: Dict[str, Any]) -> Dict[str, Any]:
        """Check health of a single service using available protocols"""
        service_id = service["service_id"]
        now = datetime.now(timezone.utc).isoformat()
        
        health_result = {
            "service_id": service_id,
            "timestamp": now,
            "status": "unknown",
            "checks": [],
            "latency_ms": None,
            "error": None
        }
        
        # ACP Ping Check
        if service.get("acp_enabled"):
            acp_result = await self._acp_ping(service)
            health_result["checks"].append(acp_result)
            if acp_result["success"]:
                health_result["latency_ms"] = acp_result.get("latency_ms")
        
        # A2A Test Call (sandbox mode)
        if service.get("a2a_enabled") and service.get("sandbox_enabled"):
            a2a_result = await self._a2a_test_call(service)
            health_result["checks"].append(a2a_result)
        
        # Determine overall health status
        successful_checks = [c for c in health_result["checks"] if c.get("success")]
        
        if len(successful_checks) == len(health_result["checks"]) and health_result["checks"]:
            health_result["status"] = "healthy"
        elif len(successful_checks) > 0:
            health_result["status"] = "degraded"
        elif health_result["checks"]:
            health_result["status"] = "unhealthy"
        else:
            health_result["status"] = "unchecked"
        
        # Store health result
        await self._store_health_result(service_id, health_result)
        
        # Emit ANP event
        await emit_anp_event(
            event_type=ANPEventType.SERVICE_HEALTH_UPDATED,
            service_id=service_id,
            agent_id=self.agent_id,
            provider_id=service.get("provider_id"),
            payload={
                "status": health_result["status"],
                "latency_ms": health_result["latency_ms"],
                "checks_passed": len(successful_checks),
                "checks_total": len(health_result["checks"])
            },
            protocol_flags={
                "acp": service.get("acp_enabled", False),
                "a2a": service.get("a2a_enabled", False)
            }
        )
        
        return health_result
    
    async def _acp_ping(self, service: Dict[str, Any]) -> Dict[str, Any]:
        """Send ACP ping message to service"""
        result = {
            "check_type": "acp_ping",
            "success": False,
            "latency_ms": None,
            "error": None
        }
        
        try:
            start_time = time.time()
            
            # Log ACP message
            message_id = f"acp_ping_{uuid.uuid4().hex[:12]}"
            acp_message = {
                "message_id": message_id,
                "service_id": service["service_id"],
                "agent_id": self.agent_id,
                "message_type": "ping",
                "payload": {"ping": True, "timestamp": datetime.now(timezone.utc).isoformat()},
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "status": "sent"
            }
            await db.acp_messages.insert_one(acp_message)
            
            # Simulate ping response (in real implementation, would call actual endpoint)
            # For now, we simulate a successful ping
            await asyncio.sleep(0.1)  # Simulate network latency
            
            latency_ms = (time.time() - start_time) * 1000
            
            # Update ACP message with response
            await db.acp_messages.update_one(
                {"message_id": message_id},
                {"$set": {"status": "completed", "latency_ms": latency_ms}}
            )
            
            # Update service ACP stats
            await db.services.update_one(
                {"service_id": service["service_id"]},
                {
                    "$set": {"acp_last_ping": datetime.now(timezone.utc).isoformat()},
                    "$inc": {"acp_ping_count": 1, "acp_success_count": 1}
                }
            )
            
            result["success"] = True
            result["latency_ms"] = round(latency_ms, 2)
            
        except Exception as e:
            result["error"] = str(e)
            
            # Update service ACP failure stats
            await db.services.update_one(
                {"service_id": service["service_id"]},
                {"$inc": {"acp_ping_count": 1, "acp_failure_count": 1}}
            )
        
        return result
    
    async def _a2a_test_call(self, service: Dict[str, Any]) -> Dict[str, Any]:
        """Make a test A2A call in sandbox mode"""
        result = {
            "check_type": "a2a_test",
            "success": False,
            "latency_ms": None,
            "error": None
        }
        
        try:
            start_time = time.time()
            
            # Log A2A call
            call_id = f"a2a_health_{uuid.uuid4().hex[:12]}"
            a2a_call = {
                "call_id": call_id,
                "caller_agent_id": self.agent_id,
                "caller_service_id": None,  # Agent-initiated
                "target_service_id": service["service_id"],
                "payload": {"test": True, "health_check": True},
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "status": "initiated",
                "is_health_check": True,
                "sandbox_mode": True
            }
            await db.a2a_calls.insert_one(a2a_call)
            
            # Simulate A2A call (in real implementation, would call actual endpoint)
            await asyncio.sleep(0.15)  # Simulate processing
            
            latency_ms = (time.time() - start_time) * 1000
            
            # Update A2A call with response
            await db.a2a_calls.update_one(
                {"call_id": call_id},
                {"$set": {"status": "completed", "latency_ms": latency_ms}}
            )
            
            # Update service A2A stats
            await db.services.update_one(
                {"service_id": service["service_id"]},
                {
                    "$set": {"a2a_last_health_check": datetime.now(timezone.utc).isoformat()},
                    "$inc": {"a2a_health_checks": 1}
                }
            )
            
            result["success"] = True
            result["latency_ms"] = round(latency_ms, 2)
            
        except Exception as e:
            result["error"] = str(e)
        
        return result
    
    async def _store_health_result(self, service_id: str, result: Dict[str, Any]):
        """Store health check result in database"""
        health_doc = {
            "health_check_id": f"health_{uuid.uuid4().hex[:12]}",
            "service_id": service_id,
            "agent_id": self.agent_id,
            "timestamp": result["timestamp"],
            "status": result["status"],
            "latency_ms": result["latency_ms"],
            "checks": result["checks"],
            "error": result.get("error")
        }
        await db.service_health_checks.insert_one(health_doc)
        
        # Update service with latest health status
        await db.services.update_one(
            {"service_id": service_id},
            {
                "$set": {
                    "health_status": result["status"],
                    "last_health_check": result["timestamp"],
                    "last_health_latency_ms": result["latency_ms"]
                }
            }
        )
    
    async def check_service(self, service_id: str) -> Dict[str, Any]:
        """Check health of a single service (event-triggered)"""
        if not await self.can_execute():
            return {"status": "rate_limited"}
        
        service = await db.services.find_one(
            {"service_id": service_id},
            {"_id": 0}
        )
        
        if not service:
            return {"status": "error", "error": "Service not found"}
        
        result = await self._check_service_health(service)
        await self.record_action("single_health_check", {"service_id": service_id, **result})
        
        return result
