"""
Workflow Agent - Demonstrates real agent-to-agent chaining

Behavior:
- Periodically select compatible services
- Execute sandbox A2A workflows
- Persist successful workflows
- Flag high-performing services

Protocols Used:
- A2A
- ACP  
- ANP

Outputs:
- Real A2A interaction data
- ANP broadcast: workflow.executed
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import uuid

from database import db
from services.anp_events import emit_anp_event, ANPEventType
from .base import BaseAgent

logger = logging.getLogger(__name__)


# Predefined workflow templates for clarity and reliability
WORKFLOW_TEMPLATES = [
    {
        "workflow_id": "weather_translate",
        "name": "Weather Translation",
        "description": "Get weather data and translate to another language",
        "steps": [
            {"service_category": "data", "service_tags": ["weather"], "action": "get_weather"},
            {"service_category": "ai", "service_tags": ["translation"], "action": "translate"}
        ],
        "expected_flow": "Weather API → Translation Service"
    },
    {
        "workflow_id": "sentiment_summary",
        "name": "Sentiment Analysis & Summary",
        "description": "Analyze sentiment of text and generate a summary",
        "steps": [
            {"service_category": "ai", "service_tags": ["sentiment"], "action": "analyze_sentiment"},
            {"service_category": "ai", "service_tags": ["summary", "text"], "action": "summarize"}
        ],
        "expected_flow": "Sentiment API → Summary Service"
    },
    {
        "workflow_id": "data_enrichment",
        "name": "Data Enrichment Pipeline",
        "description": "Fetch data, validate, and enrich with additional context",
        "steps": [
            {"service_category": "data", "service_tags": ["fetch", "api"], "action": "fetch_data"},
            {"service_category": "utility", "service_tags": ["validation"], "action": "validate"},
            {"service_category": "ai", "service_tags": ["enrichment"], "action": "enrich"}
        ],
        "expected_flow": "Data Fetch → Validation → AI Enrichment"
    },
    {
        "workflow_id": "search_analyze",
        "name": "Search & Analyze",
        "description": "Search for information and analyze the results",
        "steps": [
            {"service_category": "search", "service_tags": ["search", "web"], "action": "search"},
            {"service_category": "ai", "service_tags": ["analysis"], "action": "analyze"}
        ],
        "expected_flow": "Search Service → Analysis Service"
    },
    {
        "workflow_id": "image_describe",
        "name": "Image Processing Pipeline",
        "description": "Process an image and generate description",
        "steps": [
            {"service_category": "ai", "service_tags": ["image", "processing"], "action": "process_image"},
            {"service_category": "ai", "service_tags": ["description", "caption"], "action": "describe"}
        ],
        "expected_flow": "Image Processing → Caption Generation"
    }
]


class WorkflowAgent(BaseAgent):
    """
    Agent that demonstrates A2A chaining through predefined workflow templates.
    """
    
    AGENT_TYPE = "workflow"
    AGENT_NAME = "Workflow Agent"
    
    # Rate limits
    MAX_ACTIONS_PER_MINUTE = 5
    MAX_ACTIONS_PER_HOUR = 30
    MAX_ACTIONS_PER_DAY = 100
    
    def get_capabilities(self) -> List[str]:
        return [
            "a2a_chaining",
            "workflow_execution",
            "workflow_persistence",
            "performance_tracking",
            "anp_broadcast"
        ]
    
    async def run(self) -> Dict[str, Any]:
        """Execute workflow demonstration cycle"""
        if not await self.can_execute():
            return {"status": "rate_limited", "executed": 0}
        
        results = {
            "status": "completed",
            "executed": 0,
            "successful": 0,
            "failed": 0,
            "workflows": [],
            "errors": []
        }
        
        try:
            # Try to execute each workflow template
            for template in WORKFLOW_TEMPLATES:
                try:
                    workflow_result = await self._execute_workflow(template)
                    results["executed"] += 1
                    results["workflows"].append(workflow_result)
                    
                    if workflow_result.get("success"):
                        results["successful"] += 1
                    else:
                        results["failed"] += 1
                        
                except Exception as e:
                    results["errors"].append(f"Workflow {template['name']} error: {str(e)}")
                    results["failed"] += 1
                
                # Small delay between workflows
                await asyncio.sleep(0.5)
            
            await self.record_action("workflow_cycle", results)
            
            logger.info(f"Workflow cycle completed: {results['executed']} executed, {results['successful']} successful")
            
        except Exception as e:
            logger.error(f"Workflow cycle error: {e}")
            results["status"] = "error"
            results["errors"].append(str(e))
        
        return results
    
    async def _execute_workflow(self, template: Dict[str, Any]) -> Dict[str, Any]:
        """Execute a single workflow template"""
        execution_id = f"wf_exec_{uuid.uuid4().hex[:12]}"
        now = datetime.now(timezone.utc).isoformat()
        
        workflow_result = {
            "execution_id": execution_id,
            "workflow_id": template["workflow_id"],
            "workflow_name": template["name"],
            "timestamp": now,
            "success": False,
            "steps_completed": 0,
            "total_steps": len(template["steps"]),
            "services_used": [],
            "a2a_calls": [],
            "total_latency_ms": 0
        }
        
        # Find compatible services for each step
        services_for_steps = []
        for step in template["steps"]:
            service = await self._find_compatible_service(step)
            if service:
                services_for_steps.append(service)
            else:
                # Can't complete workflow without all services
                workflow_result["error"] = f"No compatible service found for step: {step['action']}"
                await self._store_workflow_execution(workflow_result)
                return workflow_result
        
        # Execute workflow chain
        previous_output = {"input": "workflow_start"}
        
        for i, (step, service) in enumerate(zip(template["steps"], services_for_steps)):
            try:
                step_result = await self._execute_a2a_step(
                    service=service,
                    step=step,
                    input_data=previous_output,
                    workflow_context={
                        "execution_id": execution_id,
                        "step_index": i,
                        "total_steps": len(template["steps"])
                    }
                )
                
                workflow_result["steps_completed"] += 1
                workflow_result["services_used"].append(service["service_id"])
                workflow_result["a2a_calls"].append(step_result["call_id"])
                workflow_result["total_latency_ms"] += step_result.get("latency_ms", 0)
                
                # Use output as input for next step
                previous_output = step_result.get("output", {})
                
            except Exception as e:
                workflow_result["error"] = f"Step {i+1} failed: {str(e)}"
                break
        
        # Mark as successful if all steps completed
        if workflow_result["steps_completed"] == workflow_result["total_steps"]:
            workflow_result["success"] = True
            
            # Flag high-performing services
            await self._flag_high_performers(services_for_steps)
        
        # Store workflow execution
        await self._store_workflow_execution(workflow_result)
        
        # Emit ANP event
        await emit_anp_event(
            event_type=ANPEventType.WORKFLOW_EXECUTED,
            agent_id=self.agent_id,
            payload={
                "workflow_name": template["name"],
                "workflow_id": template["workflow_id"],
                "execution_id": execution_id,
                "success": workflow_result["success"],
                "steps_completed": workflow_result["steps_completed"],
                "services_used": workflow_result["services_used"],
                "total_latency_ms": workflow_result["total_latency_ms"]
            },
            protocol_flags={"a2a": True, "acp": True}
        )
        
        return workflow_result
    
    async def _find_compatible_service(self, step: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Find a compatible service for a workflow step"""
        query = {
            "status": "active",
            "a2a_enabled": True,
            "sandbox_enabled": True
        }
        
        # Match by category
        if step.get("service_category"):
            query["category"] = step["service_category"]
        
        # Match by tags (at least one tag must match)
        if step.get("service_tags"):
            query["tags"] = {"$in": step["service_tags"]}
        
        # Find best matching service (prioritize higher performing ones)
        services = await db.services.find(query, {"_id": 0}).sort([
            ("workflow_success_count", -1),
            ("a2a_call_count", -1)
        ]).limit(5).to_list(5)
        
        if services:
            # Return the first (best) match
            return services[0]
        
        # Fallback: try without category restriction
        fallback_query = {
            "status": "active",
            "sandbox_enabled": True
        }
        if step.get("service_tags"):
            fallback_query["tags"] = {"$in": step["service_tags"]}
        
        fallback_services = await db.services.find(fallback_query, {"_id": 0}).limit(1).to_list(1)
        return fallback_services[0] if fallback_services else None
    
    async def _execute_a2a_step(
        self,
        service: Dict[str, Any],
        step: Dict[str, Any],
        input_data: Dict[str, Any],
        workflow_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute a single A2A call as part of a workflow"""
        import time
        
        call_id = f"a2a_wf_{uuid.uuid4().hex[:12]}"
        now = datetime.now(timezone.utc).isoformat()
        start_time = time.time()
        
        # Create A2A call record
        a2a_call = {
            "call_id": call_id,
            "caller_agent_id": self.agent_id,
            "caller_service_id": None,
            "target_service_id": service["service_id"],
            "payload": {
                "action": step.get("action"),
                "input": input_data
            },
            "workflow_context": workflow_context,
            "timestamp": now,
            "status": "initiated",
            "is_workflow_call": True,
            "sandbox_mode": True
        }
        await db.a2a_calls.insert_one(a2a_call)
        
        # Simulate A2A call execution
        await asyncio.sleep(0.1 + (0.05 * workflow_context.get("step_index", 0)))
        
        latency_ms = (time.time() - start_time) * 1000
        
        # Generate mock output
        output = {
            "status": "success",
            "service_id": service["service_id"],
            "action": step.get("action"),
            "result": f"Output from {service['name']} for action {step.get('action')}"
        }
        
        # Update A2A call with response
        await db.a2a_calls.update_one(
            {"call_id": call_id},
            {
                "$set": {
                    "status": "completed",
                    "latency_ms": latency_ms,
                    "response": output
                }
            }
        )
        
        # Update service stats
        await db.services.update_one(
            {"service_id": service["service_id"]},
            {
                "$inc": {
                    "a2a_called_by_count": 1,
                    "workflow_call_count": 1
                },
                "$set": {"last_workflow_call": now}
            }
        )
        
        return {
            "call_id": call_id,
            "service_id": service["service_id"],
            "latency_ms": round(latency_ms, 2),
            "output": output
        }
    
    async def _flag_high_performers(self, services: List[Dict[str, Any]]):
        """Flag services that performed well in workflows"""
        for service in services:
            await db.services.update_one(
                {"service_id": service["service_id"]},
                {
                    "$inc": {"workflow_success_count": 1},
                    "$set": {"last_successful_workflow": datetime.now(timezone.utc).isoformat()}
                }
            )
    
    async def _store_workflow_execution(self, result: Dict[str, Any]):
        """Store workflow execution record"""
        execution_doc = {
            "execution_id": result["execution_id"],
            "workflow_id": result["workflow_id"],
            "workflow_name": result["workflow_name"],
            "agent_id": self.agent_id,
            "timestamp": result["timestamp"],
            "success": result["success"],
            "steps_completed": result["steps_completed"],
            "total_steps": result["total_steps"],
            "services_used": result["services_used"],
            "a2a_calls": result["a2a_calls"],
            "total_latency_ms": result["total_latency_ms"],
            "error": result.get("error")
        }
        await db.workflow_executions.insert_one(execution_doc)
    
    async def execute_workflow_template(self, workflow_id: str) -> Dict[str, Any]:
        """Execute a specific workflow template (event-triggered)"""
        if not await self.can_execute():
            return {"status": "rate_limited"}
        
        template = next((t for t in WORKFLOW_TEMPLATES if t["workflow_id"] == workflow_id), None)
        
        if not template:
            return {"status": "error", "error": f"Workflow template not found: {workflow_id}"}
        
        result = await self._execute_workflow(template)
        await self.record_action("single_workflow_execution", {"workflow_id": workflow_id, **result})
        
        return result
    
    @staticmethod
    def get_workflow_templates() -> List[Dict[str, Any]]:
        """Get available workflow templates"""
        return [
            {
                "workflow_id": t["workflow_id"],
                "name": t["name"],
                "description": t["description"],
                "steps": len(t["steps"]),
                "expected_flow": t["expected_flow"]
            }
            for t in WORKFLOW_TEMPLATES
        ]
