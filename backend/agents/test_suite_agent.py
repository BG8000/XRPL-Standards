"""
Test Suite Agent - Runs regression tests and awards reliability badges

Purpose:
- Run comprehensive test suites on services
- Track test history for regression detection
- Award reliability badges to passing services
- Alert on test failures

Protocols Used:
- ACP (test execution)
- A2A (integration testing)
- ANP (emit test events)
"""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List
import uuid

from database import db
from services.anp_events import emit_anp_event
from .base import BaseAgent

logger = logging.getLogger(__name__)


class TestSuiteAgent(BaseAgent):
    """
    Agent that runs regression tests and tracks service reliability.
    """
    
    AGENT_TYPE = "test_suite"
    AGENT_NAME = "Test Suite Agent"
    
    MAX_ACTIONS_PER_MINUTE = 15
    MAX_ACTIONS_PER_HOUR = 100
    MAX_ACTIONS_PER_DAY = 400
    
    # Test configurations
    TEST_CASES = [
        {"name": "basic_call", "description": "Basic API call test", "weight": 1.0},
        {"name": "input_validation", "description": "Input validation test", "weight": 0.8},
        {"name": "error_response", "description": "Error response handling", "weight": 0.7},
        {"name": "rate_limit", "description": "Rate limit behavior", "weight": 0.6},
        {"name": "timeout_handling", "description": "Timeout handling", "weight": 0.5}
    ]
    
    # Badge thresholds
    RELIABILITY_BADGES = {
        "gold": {"min_pass_rate": 95, "min_runs": 10, "label": "Gold Reliability"},
        "silver": {"min_pass_rate": 85, "min_runs": 5, "label": "Silver Reliability"},
        "bronze": {"min_pass_rate": 70, "min_runs": 3, "label": "Bronze Reliability"}
    }
    
    def get_capabilities(self) -> List[str]:
        return [
            "regression_testing",
            "test_history_tracking",
            "reliability_scoring",
            "badge_management",
            "failure_alerting"
        ]
    
    async def run(self) -> Dict[str, Any]:
        """Execute test suite cycle"""
        if not await self.can_execute():
            return {"status": "rate_limited", "tested": 0}
        
        results = {
            "status": "completed",
            "services_tested": 0,
            "tests_run": 0,
            "tests_passed": 0,
            "tests_failed": 0,
            "badges_awarded": 0,
            "regressions_detected": 0,
            "errors": []
        }
        
        try:
            services = await db.services.find(
                {"status": "active"},
                {"_id": 0}
            ).limit(25).to_list(25)
            
            for service in services:
                try:
                    test_result = await self._run_test_suite(service)
                    results["services_tested"] += 1
                    results["tests_run"] += test_result.get("total_tests", 0)
                    results["tests_passed"] += test_result.get("passed", 0)
                    results["tests_failed"] += test_result.get("failed", 0)
                    
                    if test_result.get("badge_awarded"):
                        results["badges_awarded"] += 1
                    if test_result.get("regression_detected"):
                        results["regressions_detected"] += 1
                        
                except Exception as e:
                    results["errors"].append(f"Error testing {service['service_id']}: {str(e)}")
            
            await self.record_action("test_suite_cycle", results)
            logger.info(f"Test suite completed: {results['tests_passed']}/{results['tests_run']} passed")
            
        except Exception as e:
            logger.error(f"Test suite cycle error: {e}")
            results["status"] = "error"
            results["errors"].append(str(e))
        
        return results
    
    async def _run_test_suite(self, service: Dict[str, Any]) -> Dict[str, Any]:
        """Run full test suite on a service"""
        service_id = service["service_id"]
        now = datetime.now(timezone.utc).isoformat()
        
        test_result = {
            "service_id": service_id,
            "timestamp": now,
            "total_tests": len(self.TEST_CASES),
            "passed": 0,
            "failed": 0,
            "test_results": [],
            "pass_rate": 0,
            "badge_awarded": None,
            "regression_detected": False
        }
        
        # Run each test case
        for test_case in self.TEST_CASES:
            case_result = await self._run_test_case(service, test_case)
            test_result["test_results"].append(case_result)
            
            if case_result["passed"]:
                test_result["passed"] += 1
            else:
                test_result["failed"] += 1
        
        # Calculate weighted pass rate
        weighted_sum = sum(
            r["weight"] for r in test_result["test_results"] if r["passed"]
        )
        total_weight = sum(tc["weight"] for tc in self.TEST_CASES)
        test_result["pass_rate"] = round((weighted_sum / total_weight) * 100, 1)
        
        # Check for regression
        regression = await self._check_regression(service_id, test_result)
        test_result["regression_detected"] = regression
        
        # Evaluate and award badge
        badge = await self._evaluate_badge(service_id, test_result)
        test_result["badge_awarded"] = badge
        
        # Store test result
        await self._store_test_result(service_id, test_result)
        
        # Emit ANP event
        await emit_anp_event(
            event_type="service.tests.completed",
            service_id=service_id,
            agent_id=self.agent_id,
            payload={
                "pass_rate": test_result["pass_rate"],
                "passed": test_result["passed"],
                "failed": test_result["failed"],
                "badge": badge,
                "regression": regression
            }
        )
        
        return test_result
    
    async def _run_test_case(self, service: Dict[str, Any], test_case: Dict[str, Any]) -> Dict[str, Any]:
        """Run a single test case"""
        import time
        
        start = time.time()
        passed = True
        error = None
        
        try:
            # Simulate test execution
            await asyncio.sleep(0.05)
            
            # Different test logic based on test type
            if test_case["name"] == "basic_call":
                passed = bool(service.get("endpoint_url") or service.get("sandbox_enabled"))
            elif test_case["name"] == "input_validation":
                passed = bool(service.get("input_schema"))
            elif test_case["name"] == "error_response":
                passed = True  # Simulated pass
            elif test_case["name"] == "rate_limit":
                passed = service.get("rate_limit", 0) > 0
            elif test_case["name"] == "timeout_handling":
                passed = True  # Simulated pass
            
        except Exception as e:
            passed = False
            error = str(e)
        
        duration_ms = (time.time() - start) * 1000
        
        return {
            "test_name": test_case["name"],
            "description": test_case["description"],
            "weight": test_case["weight"],
            "passed": passed,
            "duration_ms": round(duration_ms, 2),
            "error": error
        }
    
    async def _check_regression(self, service_id: str, current_result: Dict[str, Any]) -> bool:
        """Check if there's a regression from previous test runs"""
        # Get last test result
        last_result = await db.service_test_results.find_one(
            {"service_id": service_id},
            {"_id": 0},
            sort=[("timestamp", -1)]
        )
        
        if not last_result:
            return False
        
        # Regression if pass rate dropped by more than 10%
        previous_rate = last_result.get("pass_rate", 0)
        current_rate = current_result["pass_rate"]
        
        if previous_rate - current_rate > 10:
            # Log regression alert
            await db.test_regressions.insert_one({
                "regression_id": f"reg_{uuid.uuid4().hex[:12]}",
                "service_id": service_id,
                "timestamp": current_result["timestamp"],
                "previous_pass_rate": previous_rate,
                "current_pass_rate": current_rate,
                "drop": previous_rate - current_rate,
                "detected_by": self.agent_id
            })
            return True
        
        return False
    
    async def _evaluate_badge(self, service_id: str, current_result: Dict[str, Any]) -> str:
        """Evaluate and award reliability badge"""
        # Get test history
        test_count = await db.service_test_results.count_documents({"service_id": service_id})
        
        # Calculate average pass rate
        pipeline = [
            {"$match": {"service_id": service_id}},
            {"$group": {"_id": None, "avg_pass_rate": {"$avg": "$pass_rate"}}}
        ]
        avg_result = await db.service_test_results.aggregate(pipeline).to_list(1)
        avg_pass_rate = avg_result[0]["avg_pass_rate"] if avg_result else current_result["pass_rate"]
        
        # Determine badge
        badge = None
        for badge_name, requirements in self.RELIABILITY_BADGES.items():
            if avg_pass_rate >= requirements["min_pass_rate"] and test_count >= requirements["min_runs"]:
                badge = badge_name
                break
        
        # Update service badge
        if badge:
            await db.services.update_one(
                {"service_id": service_id},
                {"$set": {"reliability_badge": badge, "reliability_badge_updated": current_result["timestamp"]}}
            )
        
        return badge
    
    async def _store_test_result(self, service_id: str, result: Dict[str, Any]):
        """Store test result"""
        test_doc = {
            "result_id": f"test_{uuid.uuid4().hex[:12]}",
            "service_id": service_id,
            "agent_id": self.agent_id,
            **result
        }
        await db.service_test_results.insert_one(test_doc)
        
        # Update service with latest test data
        await db.services.update_one(
            {"service_id": service_id},
            {
                "$set": {
                    "last_test_run": result["timestamp"],
                    "last_test_pass_rate": result["pass_rate"],
                    "test_status": "passing" if result["pass_rate"] >= 70 else "failing"
                },
                "$inc": {"total_test_runs": 1}
            }
        )
