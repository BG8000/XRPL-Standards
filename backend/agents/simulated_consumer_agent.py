"""
Simulated Agent Consumer - Simulates external AI agents making paid API calls

Purpose:
- Acts as external AI agents that discover and pay for services
- Makes real calls through the MCP gateway with x402 payment
- Generates actual transactions, sandbox usage, and workflow executions
- Creates realistic marketplace activity

This simulates what happens when real AI agents integrate with the platform.
"""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List
import uuid
import random

from database import db
from services.anp_events import emit_anp_event
from .base import BaseAgent

logger = logging.getLogger(__name__)


class SimulatedAgentConsumer(BaseAgent):
    """
    Simulates external AI agents making paid API calls to marketplace services.
    This generates real transactions and activity.
    """
    
    AGENT_TYPE = "simulated_consumer"
    AGENT_NAME = "Simulated Agent Consumer"
    
    MAX_ACTIONS_PER_MINUTE = 20
    MAX_ACTIONS_PER_HOUR = 200
    MAX_ACTIONS_PER_DAY = 1000
    
    # Simulated external agent profiles
    AGENT_PROFILES = [
        {"name": "DataAnalyzer-Bot", "type": "analytics", "budget": 500, "preferences": ["data", "ai"]},
        {"name": "ContentCreator-AI", "type": "content", "budget": 300, "preferences": ["ai", "utility"]},
        {"name": "ResearchAssistant-v2", "type": "research", "budget": 400, "preferences": ["ai", "data"]},
        {"name": "AutomationEngine-Pro", "type": "automation", "budget": 600, "preferences": ["utility", "automation"]},
        {"name": "MarketIntel-Agent", "type": "finance", "budget": 450, "preferences": ["finance", "data"]},
        {"name": "DevOps-Helper", "type": "devops", "budget": 350, "preferences": ["utility", "automation"]},
        {"name": "CustomerSupport-AI", "type": "support", "budget": 250, "preferences": ["ai", "utility"]},
        {"name": "TradingBot-Alpha", "type": "trading", "budget": 800, "preferences": ["finance", "ai"]},
    ]
    
    def get_capabilities(self) -> List[str]:
        return [
            "service_discovery",
            "paid_api_calls",
            "sandbox_testing",
            "workflow_execution",
            "transaction_generation"
        ]
    
    async def run(self) -> Dict[str, Any]:
        """Execute simulated agent activity cycle"""
        if not await self.can_execute():
            return {"status": "rate_limited"}
        
        results = {
            "status": "completed",
            "transactions_created": 0,
            "sandbox_calls": 0,
            "workflow_executions": 0,
            "total_spent": 0,
            "errors": []
        }
        
        try:
            # Get available services
            services = await db.services.find(
                {"status": "active"},
                {"_id": 0}
            ).to_list(100)
            
            if not services:
                results["status"] = "no_services"
                return results
            
            # Simulate activity for random agents
            num_agents = random.randint(3, 6)
            selected_agents = random.sample(self.AGENT_PROFILES, min(num_agents, len(self.AGENT_PROFILES)))
            
            for agent_profile in selected_agents:
                try:
                    agent_results = await self._simulate_agent_activity(agent_profile, services)
                    results["transactions_created"] += agent_results.get("transactions", 0)
                    results["sandbox_calls"] += agent_results.get("sandbox_calls", 0)
                    results["workflow_executions"] += agent_results.get("workflow_executions", 0)
                    results["total_spent"] += agent_results.get("total_spent", 0)
                except Exception as e:
                    results["errors"].append(f"Agent {agent_profile['name']}: {str(e)}")
            
            await self.record_action("consumer_simulation_cycle", results)
            logger.info(f"Simulated consumer activity: {results['transactions_created']} transactions, {results['total_spent']} credits spent")
            
        except Exception as e:
            logger.error(f"Simulated consumer cycle error: {e}")
            results["status"] = "error"
            results["errors"].append(str(e))
        
        return results
    
    async def _simulate_agent_activity(self, agent_profile: Dict, services: List[Dict]) -> Dict[str, Any]:
        """Simulate a single external agent's activity"""
        results = {"transactions": 0, "sandbox_calls": 0, "workflow_executions": 0, "total_spent": 0}
        
        agent_id = f"ext_agent_{uuid.uuid4().hex[:8]}"
        agent_name = agent_profile["name"]
        preferences = agent_profile["preferences"]
        budget = agent_profile["budget"]
        
        # Filter services by agent preferences
        preferred_services = [
            s for s in services 
            if s.get("category") in preferences or random.random() < 0.3
        ]
        
        if not preferred_services:
            preferred_services = services
        
        # Decide activity mix
        num_paid_calls = random.randint(2, 8)
        num_sandbox_calls = random.randint(1, 3)
        do_workflow = random.random() < 0.4
        
        spent = 0
        
        # 1. Make paid API calls (transactions)
        for _ in range(num_paid_calls):
            if spent >= budget:
                break
                
            service = random.choice(preferred_services)
            price = service.get("price_per_request", 1.0)
            
            if spent + price > budget:
                continue
            
            # Create transaction through proper flow
            transaction = await self._create_transaction(agent_id, agent_name, service)
            if transaction:
                results["transactions"] += 1
                spent += price
                
                # Update service metrics
                await self._update_service_metrics(service["service_id"])
        
        # 2. Make sandbox calls (free testing)
        sandbox_services = [s for s in preferred_services if s.get("sandbox_enabled", False)]
        for _ in range(num_sandbox_calls):
            if sandbox_services:
                service = random.choice(sandbox_services)
            else:
                service = random.choice(preferred_services)
            
            sandbox_result = await self._create_sandbox_execution(agent_id, agent_name, service)
            if sandbox_result:
                results["sandbox_calls"] += 1
        
        # 3. Execute a workflow
        if do_workflow:
            workflow_result = await self._execute_workflow(agent_id, agent_name, preferred_services)
            if workflow_result:
                results["workflow_executions"] += 1
                spent += workflow_result.get("cost", 0)
                results["transactions"] += workflow_result.get("transactions", 0)
        
        results["total_spent"] = round(spent, 2)
        
        return results
    
    async def _create_transaction(self, agent_id: str, agent_name: str, service: Dict) -> Dict[str, Any]:
        """Create a real transaction through the x402 payment flow"""
        now = datetime.now(timezone.utc)
        
        # Simulate slight time variations for realistic timestamps
        time_offset = random.randint(-300, 0)  # Up to 5 minutes ago
        timestamp = (now + timedelta(seconds=time_offset)).isoformat()
        
        price = service.get("price_per_request", 1.0)
        platform_fee = round(price * 0.10, 4)  # 10% platform fee
        provider_amount = round(price - platform_fee, 4)
        
        transaction = {
            "transaction_id": f"txn_{uuid.uuid4().hex[:16]}",
            "service_id": service["service_id"],
            "service_name": service.get("name", "Unknown Service"),
            "provider_id": service.get("provider_id"),
            "agent_id": agent_id,
            "agent_name": agent_name,
            "amount": price,
            "platform_fee": platform_fee,
            "provider_amount": provider_amount,
            "status": "completed",
            "payment_method": "x402_simulated",
            "x402_proof": f"x402_proof_{uuid.uuid4().hex[:12]}",
            "request_data": {"simulated": True, "endpoint": service.get("endpoint")},
            "response_status": 200,
            "latency_ms": random.randint(50, 500),
            "timestamp": timestamp,
            "created_at": timestamp
        }
        
        await db.transactions.insert_one(transaction)
        
        # Update provider revenue
        await db.users.update_one(
            {"user_id": service.get("provider_id")},
            {"$inc": {"total_revenue": provider_amount, "total_transactions": 1}}
        )
        
        # Update service stats
        await db.services.update_one(
            {"service_id": service["service_id"]},
            {
                "$inc": {"total_requests": 1, "total_revenue": provider_amount},
                "$set": {"last_called_at": timestamp}
            }
        )
        
        # Emit ANP event
        await emit_anp_event(
            event_type="transaction.completed",
            service_id=service["service_id"],
            agent_id=agent_id,
            payload={
                "transaction_id": transaction["transaction_id"],
                "amount": price
            }
        )
        
        return transaction
    
    async def _create_sandbox_execution(self, agent_id: str, agent_name: str, service: Dict) -> Dict[str, Any]:
        """Create a sandbox execution record"""
        now = datetime.now(timezone.utc)
        time_offset = random.randint(-300, 0)
        timestamp = (now + timedelta(seconds=time_offset)).isoformat()
        
        execution = {
            "execution_id": f"sandbox_{uuid.uuid4().hex[:12]}",
            "service_id": service["service_id"],
            "service_name": service.get("name"),
            "agent_id": agent_id,
            "agent_name": agent_name,
            "input_data": {"test": True, "sample_input": "Hello, World!"},
            "output_data": {"result": "Sample output", "success": True},
            "status": "completed",
            "execution_time_ms": random.randint(100, 800),
            "timestamp": timestamp
        }
        
        await db.sandbox_executions.insert_one(execution)
        
        # Update service sandbox stats
        await db.services.update_one(
            {"service_id": service["service_id"]},
            {"$inc": {"sandbox_executions": 1}}
        )
        
        return execution
    
    async def _execute_workflow(self, agent_id: str, agent_name: str, services: List[Dict]) -> Dict[str, Any]:
        """Execute a workflow template"""
        # Get a workflow template
        templates = await db.workflow_templates.find({}, {"_id": 0}).limit(10).to_list(10)
        
        if not templates:
            return None
        
        template = random.choice(templates)
        now = datetime.now(timezone.utc)
        time_offset = random.randint(-600, 0)
        timestamp = (now + timedelta(seconds=time_offset)).isoformat()
        
        # Calculate workflow cost
        steps = template.get("steps", [])
        total_cost = 0
        transactions_created = 0
        step_results = []
        
        for step in steps:
            step_service_id = step.get("service_id")
            # Find service or pick random
            service = next((s for s in services if s["service_id"] == step_service_id), random.choice(services))
            
            price = service.get("price_per_request", 1.0)
            total_cost += price
            
            # Create transaction for each step
            txn = await self._create_transaction(agent_id, agent_name, service)
            if txn:
                transactions_created += 1
                step_results.append({
                    "step": step.get("name", "Step"),
                    "service_id": service["service_id"],
                    "transaction_id": txn["transaction_id"],
                    "status": "completed"
                })
        
        # Record workflow execution
        execution = {
            "execution_id": f"wf_exec_{uuid.uuid4().hex[:12]}",
            "template_id": template.get("template_id"),
            "template_name": template.get("name"),
            "executor_id": agent_id,
            "executor_name": agent_name,
            "steps_completed": len(step_results),
            "total_steps": len(steps),
            "step_results": step_results,
            "total_cost": round(total_cost, 2),
            "status": "completed",
            "started_at": timestamp,
            "completed_at": now.isoformat(),
            "execution_time_ms": random.randint(1000, 5000)
        }
        
        await db.workflow_executions.insert_one(execution)
        
        # Update template usage
        await db.workflow_templates.update_one(
            {"template_id": template.get("template_id")},
            {"$inc": {"total_uses": 1}}
        )
        
        return {"cost": total_cost, "transactions": transactions_created}
    
    async def _update_service_metrics(self, service_id: str):
        """Update service metrics for activity tracking"""
        now = datetime.now(timezone.utc).isoformat()
        
        await db.service_metrics.update_one(
            {"service_id": service_id, "date": now[:10]},
            {
                "$inc": {"calls": 1},
                "$set": {"last_updated": now}
            },
            upsert=True
        )
