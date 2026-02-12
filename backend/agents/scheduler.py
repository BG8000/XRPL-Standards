"""
Agent Scheduler - Manages scheduled and event-triggered agent execution

Supports:
- Fixed interval scheduling (cron-like)
- Event-triggered execution
- Background task management
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any, Optional, Callable
import uuid

from database import db
from .discovery_agent import DiscoveryAgent
from .health_check_agent import HealthCheckAgent
from .workflow_agent import WorkflowAgent
from .recommendation_agent import RecommendationAgent
from .benchmark_agent import BenchmarkAgent
from .onboarding_agent import OnboardingAgent
from .documentation_agent import DocumentationAgent
from .quality_audit_agent import QualityAuditAgent
from .test_suite_agent import TestSuiteAgent
from .usage_analytics_agent import UsageAnalyticsAgent
from .curation_agent import CurationAgent
from .federation_agent import FederationAgent
from .arbitrage_agent import ArbitrageAgent

logger = logging.getLogger(__name__)


class AgentScheduler:
    """
    Scheduler for marketplace resident agents.
    
    Manages both scheduled (periodic) and event-triggered agent execution.
    """
    
    # Schedule configuration (in seconds)
    SCHEDULES = {
        "discovery": 6 * 3600,        # Every 6 hours
        "health_check": 1 * 3600,     # Every 1 hour
        "workflow": 2 * 3600,         # Every 2 hours
        "recommendation": 4 * 3600,   # Every 4 hours
        "benchmark": 3 * 3600,        # Every 3 hours
        "onboarding": 1 * 3600,       # Every 1 hour
        "documentation": 2 * 3600,    # Every 2 hours
        "quality_audit": 4 * 3600,    # Every 4 hours
        "test_suite": 2 * 3600,       # Every 2 hours
        "usage_analytics": 6 * 3600,  # Every 6 hours
        "curation": 3 * 3600,         # Every 3 hours
        "federation": 8 * 3600,       # Every 8 hours
        "arbitrage": 4 * 3600         # Every 4 hours
    }
    
    def __init__(self):
        # Core agents
        self.discovery_agent = DiscoveryAgent()
        self.health_check_agent = HealthCheckAgent()
        self.workflow_agent = WorkflowAgent()
        
        # Phase A agents
        self.recommendation_agent = RecommendationAgent()
        self.benchmark_agent = BenchmarkAgent()
        self.onboarding_agent = OnboardingAgent()
        self.documentation_agent = DocumentationAgent()
        
        # Phase B agents
        self.quality_audit_agent = QualityAuditAgent()
        self.test_suite_agent = TestSuiteAgent()
        self.usage_analytics_agent = UsageAnalyticsAgent()
        
        # Phase C agents
        self.curation_agent = CurationAgent()
        self.federation_agent = FederationAgent()
        self.arbitrage_agent = ArbitrageAgent()
        
        self._running = False
        self._tasks: Dict[str, asyncio.Task] = {}
        self._last_run: Dict[str, str] = {}
    
    async def initialize(self):
        """Initialize all agents"""
        # Core agents
        await self.discovery_agent.initialize()
        await self.health_check_agent.initialize()
        await self.workflow_agent.initialize()
        
        # Phase A agents
        await self.recommendation_agent.initialize()
        await self.benchmark_agent.initialize()
        await self.onboarding_agent.initialize()
        await self.documentation_agent.initialize()
        
        # Phase B agents
        await self.quality_audit_agent.initialize()
        await self.test_suite_agent.initialize()
        await self.usage_analytics_agent.initialize()
        
        # Phase C agents
        await self.curation_agent.initialize()
        await self.federation_agent.initialize()
        await self.arbitrage_agent.initialize()
        
        logger.info("All marketplace agents initialized (13 agents)")
    
    async def start(self):
        """Start the scheduler with all background tasks"""
        if self._running:
            logger.warning("Scheduler already running")
            return
        
        self._running = True
        
        # Initialize agents
        await self.initialize()
        
        # Start core agent tasks
        self._tasks["discovery"] = asyncio.create_task(
            self._run_scheduled("discovery", self.discovery_agent.run, self.SCHEDULES["discovery"])
        )
        self._tasks["health_check"] = asyncio.create_task(
            self._run_scheduled("health_check", self.health_check_agent.run, self.SCHEDULES["health_check"])
        )
        self._tasks["workflow"] = asyncio.create_task(
            self._run_scheduled("workflow", self.workflow_agent.run, self.SCHEDULES["workflow"])
        )
        
        # Start Phase A agent tasks
        self._tasks["recommendation"] = asyncio.create_task(
            self._run_scheduled("recommendation", self.recommendation_agent.run, self.SCHEDULES["recommendation"])
        )
        self._tasks["benchmark"] = asyncio.create_task(
            self._run_scheduled("benchmark", self.benchmark_agent.run, self.SCHEDULES["benchmark"])
        )
        self._tasks["onboarding"] = asyncio.create_task(
            self._run_scheduled("onboarding", self.onboarding_agent.run, self.SCHEDULES["onboarding"])
        )
        self._tasks["documentation"] = asyncio.create_task(
            self._run_scheduled("documentation", self.documentation_agent.run, self.SCHEDULES["documentation"])
        )
        
        # Start Phase B agent tasks
        self._tasks["quality_audit"] = asyncio.create_task(
            self._run_scheduled("quality_audit", self.quality_audit_agent.run, self.SCHEDULES["quality_audit"])
        )
        self._tasks["test_suite"] = asyncio.create_task(
            self._run_scheduled("test_suite", self.test_suite_agent.run, self.SCHEDULES["test_suite"])
        )
        self._tasks["usage_analytics"] = asyncio.create_task(
            self._run_scheduled("usage_analytics", self.usage_analytics_agent.run, self.SCHEDULES["usage_analytics"])
        )
        
        # Start Phase C agent tasks
        self._tasks["curation"] = asyncio.create_task(
            self._run_scheduled("curation", self.curation_agent.run, self.SCHEDULES["curation"])
        )
        self._tasks["federation"] = asyncio.create_task(
            self._run_scheduled("federation", self.federation_agent.run, self.SCHEDULES["federation"])
        )
        self._tasks["arbitrage"] = asyncio.create_task(
            self._run_scheduled("arbitrage", self.arbitrage_agent.run, self.SCHEDULES["arbitrage"])
        )
        
        logger.info("Agent scheduler started with 13 background tasks")
    
    async def stop(self):
        """Stop the scheduler and all tasks"""
        self._running = False
        
        for name, task in self._tasks.items():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        
        self._tasks.clear()
        logger.info("Agent scheduler stopped")
    
    async def _run_scheduled(
        self,
        agent_name: str,
        run_func: Callable,
        interval_seconds: int
    ):
        """Run an agent on a schedule"""
        # Initial delay to stagger agent starts
        initial_delay = {
            "discovery": 10,
            "health_check": 30,
            "workflow": 60,
            "recommendation": 90,
            "benchmark": 120,
            "onboarding": 45,
            "documentation": 75,
            "quality_audit": 150,
            "test_suite": 180,
            "usage_analytics": 210,
            "curation": 240,
            "federation": 270,
            "arbitrage": 300
        }.get(agent_name, 0)
        
        await asyncio.sleep(initial_delay)
        
        while self._running:
            try:
                logger.info(f"Running scheduled {agent_name} agent")
                result = await run_func()
                
                self._last_run[agent_name] = datetime.now(timezone.utc).isoformat()
                
                # Log result
                await db.agent_scheduler_logs.insert_one({
                    "log_id": f"sched_{uuid.uuid4().hex[:12]}",
                    "agent_name": agent_name,
                    "trigger": "scheduled",
                    "timestamp": self._last_run[agent_name],
                    "result": result,
                    "next_run_seconds": interval_seconds
                })
                
            except Exception as e:
                logger.error(f"Scheduled {agent_name} agent error: {e}")
                
                await db.agent_scheduler_logs.insert_one({
                    "log_id": f"sched_{uuid.uuid4().hex[:12]}",
                    "agent_name": agent_name,
                    "trigger": "scheduled",
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "error": str(e)
                })
            
            # Wait for next scheduled run
            await asyncio.sleep(interval_seconds)
    
    # Event-triggered methods
    async def trigger_discovery(self, url: Optional[str] = None) -> Dict[str, Any]:
        """Trigger discovery agent (event-triggered)"""
        logger.info(f"Event-triggered discovery: {url or 'full cycle'}")
        
        if url:
            result = await self.discovery_agent.discover_single_url(url)
        else:
            result = await self.discovery_agent.run()
        
        await db.agent_scheduler_logs.insert_one({
            "log_id": f"event_{uuid.uuid4().hex[:12]}",
            "agent_name": "discovery",
            "trigger": "event",
            "trigger_data": {"url": url},
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "result": result
        })
        
        return result
    
    async def trigger_health_check(self, service_id: Optional[str] = None) -> Dict[str, Any]:
        """Trigger health check agent (event-triggered)"""
        logger.info(f"Event-triggered health check: {service_id or 'all services'}")
        
        if service_id:
            result = await self.health_check_agent.check_service(service_id)
        else:
            result = await self.health_check_agent.run()
        
        await db.agent_scheduler_logs.insert_one({
            "log_id": f"event_{uuid.uuid4().hex[:12]}",
            "agent_name": "health_check",
            "trigger": "event",
            "trigger_data": {"service_id": service_id},
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "result": result
        })
        
        return result
    
    async def trigger_workflow(self, workflow_id: Optional[str] = None) -> Dict[str, Any]:
        """Trigger workflow agent (event-triggered)"""
        logger.info(f"Event-triggered workflow: {workflow_id or 'all templates'}")
        
        if workflow_id:
            result = await self.workflow_agent.execute_workflow_template(workflow_id)
        else:
            result = await self.workflow_agent.run()
        
        await db.agent_scheduler_logs.insert_one({
            "log_id": f"event_{uuid.uuid4().hex[:12]}",
            "agent_name": "workflow",
            "trigger": "event",
            "trigger_data": {"workflow_id": workflow_id},
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "result": result
        })
        
        return result
    
    async def trigger_recommendation(self) -> Dict[str, Any]:
        """Trigger recommendation agent (event-triggered)"""
        logger.info("Event-triggered recommendation")
        result = await self.recommendation_agent.run()
        await db.agent_scheduler_logs.insert_one({
            "log_id": f"event_{uuid.uuid4().hex[:12]}",
            "agent_name": "recommendation",
            "trigger": "event",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "result": result
        })
        return result
    
    async def trigger_benchmark(self, category: Optional[str] = None) -> Dict[str, Any]:
        """Trigger benchmark agent (event-triggered)"""
        logger.info(f"Event-triggered benchmark: {category or 'all categories'}")
        result = await self.benchmark_agent.run()
        await db.agent_scheduler_logs.insert_one({
            "log_id": f"event_{uuid.uuid4().hex[:12]}",
            "agent_name": "benchmark",
            "trigger": "event",
            "trigger_data": {"category": category},
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "result": result
        })
        return result
    
    async def trigger_onboarding(self, service_id: Optional[str] = None) -> Dict[str, Any]:
        """Trigger onboarding agent (event-triggered)"""
        logger.info(f"Event-triggered onboarding: {service_id or 'all new services'}")
        if service_id:
            result = await self.onboarding_agent.onboard_single_service(service_id)
        else:
            result = await self.onboarding_agent.run()
        await db.agent_scheduler_logs.insert_one({
            "log_id": f"event_{uuid.uuid4().hex[:12]}",
            "agent_name": "onboarding",
            "trigger": "event",
            "trigger_data": {"service_id": service_id},
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "result": result
        })
        return result
    
    async def trigger_documentation(self, service_id: Optional[str] = None) -> Dict[str, Any]:
        """Trigger documentation agent (event-triggered)"""
        logger.info(f"Event-triggered documentation: {service_id or 'all services'}")
        result = await self.documentation_agent.run()
        await db.agent_scheduler_logs.insert_one({
            "log_id": f"event_{uuid.uuid4().hex[:12]}",
            "agent_name": "documentation",
            "trigger": "event",
            "trigger_data": {"service_id": service_id},
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "result": result
        })
        return result
    
    async def trigger_quality_audit(self, service_id: Optional[str] = None) -> Dict[str, Any]:
        """Trigger quality audit agent (event-triggered)"""
        logger.info(f"Event-triggered quality audit: {service_id or 'all services'}")
        result = await self.quality_audit_agent.run()
        await db.agent_scheduler_logs.insert_one({
            "log_id": f"event_{uuid.uuid4().hex[:12]}",
            "agent_name": "quality_audit",
            "trigger": "event",
            "trigger_data": {"service_id": service_id},
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "result": result
        })
        return result
    
    async def trigger_test_suite(self, service_id: Optional[str] = None) -> Dict[str, Any]:
        """Trigger test suite agent (event-triggered)"""
        logger.info(f"Event-triggered test suite: {service_id or 'all services'}")
        result = await self.test_suite_agent.run()
        await db.agent_scheduler_logs.insert_one({
            "log_id": f"event_{uuid.uuid4().hex[:12]}",
            "agent_name": "test_suite",
            "trigger": "event",
            "trigger_data": {"service_id": service_id},
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "result": result
        })
        return result
    
    async def trigger_usage_analytics(self) -> Dict[str, Any]:
        """Trigger usage analytics agent (event-triggered)"""
        logger.info("Event-triggered usage analytics")
        result = await self.usage_analytics_agent.run()
        await db.agent_scheduler_logs.insert_one({
            "log_id": f"event_{uuid.uuid4().hex[:12]}",
            "agent_name": "usage_analytics",
            "trigger": "event",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "result": result
        })
        return result
    
    async def trigger_curation(self) -> Dict[str, Any]:
        """Trigger curation agent (event-triggered)"""
        logger.info("Event-triggered curation")
        result = await self.curation_agent.run()
        await db.agent_scheduler_logs.insert_one({
            "log_id": f"event_{uuid.uuid4().hex[:12]}",
            "agent_name": "curation",
            "trigger": "event",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "result": result
        })
        return result
    
    async def trigger_federation(self) -> Dict[str, Any]:
        """Trigger federation agent (event-triggered)"""
        logger.info("Event-triggered federation")
        result = await self.federation_agent.run()
        await db.agent_scheduler_logs.insert_one({
            "log_id": f"event_{uuid.uuid4().hex[:12]}",
            "agent_name": "federation",
            "trigger": "event",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "result": result
        })
        return result
    
    async def trigger_arbitrage(self) -> Dict[str, Any]:
        """Trigger arbitrage agent (event-triggered)"""
        logger.info("Event-triggered arbitrage")
        result = await self.arbitrage_agent.run()
        await db.agent_scheduler_logs.insert_one({
            "log_id": f"event_{uuid.uuid4().hex[:12]}",
            "agent_name": "arbitrage",
            "trigger": "event",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "result": result
        })
        return result
    
    async def get_status(self) -> Dict[str, Any]:
        """Get scheduler and agent status"""
        return {
            "scheduler_running": self._running,
            "agents": {
                "discovery": await self.discovery_agent.get_status(),
                "health_check": await self.health_check_agent.get_status(),
                "workflow": await self.workflow_agent.get_status(),
                "recommendation": await self.recommendation_agent.get_status(),
                "benchmark": await self.benchmark_agent.get_status(),
                "onboarding": await self.onboarding_agent.get_status(),
                "documentation": await self.documentation_agent.get_status(),
                "quality_audit": await self.quality_audit_agent.get_status(),
                "test_suite": await self.test_suite_agent.get_status(),
                "usage_analytics": await self.usage_analytics_agent.get_status(),
                "curation": await self.curation_agent.get_status(),
                "federation": await self.federation_agent.get_status(),
                "arbitrage": await self.arbitrage_agent.get_status()
            },
            "schedules": self.SCHEDULES,
            "last_runs": self._last_run,
            "active_tasks": list(self._tasks.keys())
        }
    
    def get_workflow_templates(self) -> list:
        """Get available workflow templates"""
        return WorkflowAgent.get_workflow_templates()


# Global scheduler instance
agent_scheduler = AgentScheduler()
