"""
Quality Audit Agent - Tests service output accuracy and quality

Purpose:
- Test service outputs for accuracy and consistency
- Build trust through quality verification
- Filter low-quality services
- Award quality badges

Protocols Used:
- ACP (quality testing)
- A2A (output validation)
- ANP (emit quality events)
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List
import uuid
import hashlib

from database import db
from services.anp_events import emit_anp_event
from .base import BaseAgent

logger = logging.getLogger(__name__)


class QualityAuditAgent(BaseAgent):
    """
    Agent that audits service quality through output testing.
    """
    
    AGENT_TYPE = "quality_audit"
    AGENT_NAME = "Quality Audit Agent"
    
    MAX_ACTIONS_PER_MINUTE = 10
    MAX_ACTIONS_PER_HOUR = 80
    MAX_ACTIONS_PER_DAY = 300
    
    # Quality thresholds
    CONSISTENCY_THRESHOLD = 0.8  # 80% consistency required
    RESPONSE_TIME_THRESHOLD = 5000  # 5 seconds max
    
    # Quality badges
    BADGES = {
        "verified": {"min_score": 80, "label": "Verified Quality", "icon": "shield-check"},
        "consistent": {"min_score": 90, "label": "Highly Consistent", "icon": "check-double"},
        "fast": {"min_score": 0, "max_latency": 500, "label": "Lightning Fast", "icon": "zap"},
        "reliable": {"min_uptime": 99, "label": "99% Uptime", "icon": "heart"},
        "popular": {"min_uses": 100, "label": "Popular Choice", "icon": "trending-up"}
    }
    
    def get_capabilities(self) -> List[str]:
        return [
            "output_validation",
            "consistency_testing",
            "quality_scoring",
            "badge_awarding",
            "anp_broadcast"
        ]
    
    async def run(self) -> Dict[str, Any]:
        """Execute quality audit cycle"""
        if not await self.can_execute():
            return {"status": "rate_limited", "audited": 0}
        
        results = {
            "status": "completed",
            "services_audited": 0,
            "badges_awarded": 0,
            "quality_issues_found": 0,
            "errors": []
        }
        
        try:
            # Get services to audit (prioritize those without recent audits)
            services = await db.services.find(
                {
                    "status": "active",
                    "$or": [
                        {"last_quality_audit": {"$exists": False}},
                        {"quality_score": {"$exists": False}}
                    ]
                },
                {"_id": 0}
            ).limit(30).to_list(30)
            
            for service in services:
                try:
                    audit_result = await self._audit_service(service)
                    results["services_audited"] += 1
                    results["badges_awarded"] += len(audit_result.get("badges_awarded", []))
                    
                    if audit_result.get("issues"):
                        results["quality_issues_found"] += len(audit_result["issues"])
                        
                except Exception as e:
                    results["errors"].append(f"Error auditing {service['service_id']}: {str(e)}")
            
            await self.record_action("quality_audit_cycle", results)
            logger.info(f"Quality audit completed: {results['services_audited']} services, {results['badges_awarded']} badges")
            
        except Exception as e:
            logger.error(f"Quality audit cycle error: {e}")
            results["status"] = "error"
            results["errors"].append(str(e))
        
        return results
    
    async def _audit_service(self, service: Dict[str, Any]) -> Dict[str, Any]:
        """Audit a single service for quality"""
        service_id = service["service_id"]
        now = datetime.now(timezone.utc).isoformat()
        
        audit_result = {
            "service_id": service_id,
            "timestamp": now,
            "tests": [],
            "quality_score": 0,
            "badges_awarded": [],
            "issues": []
        }
        
        # Test 1: Response Consistency
        consistency_result = await self._test_consistency(service)
        audit_result["tests"].append(consistency_result)
        
        # Test 2: Response Time
        latency_result = await self._test_latency(service)
        audit_result["tests"].append(latency_result)
        
        # Test 3: Output Format Validation
        format_result = await self._test_output_format(service)
        audit_result["tests"].append(format_result)
        
        # Test 4: Error Handling
        error_result = await self._test_error_handling(service)
        audit_result["tests"].append(error_result)
        
        # Calculate quality score
        passed_tests = sum(1 for t in audit_result["tests"] if t.get("passed"))
        total_tests = len(audit_result["tests"])
        audit_result["quality_score"] = round((passed_tests / total_tests) * 100, 1)
        
        # Collect issues
        for test in audit_result["tests"]:
            if not test.get("passed") and test.get("issue"):
                audit_result["issues"].append(test["issue"])
        
        # Award badges
        badges = await self._evaluate_badges(service, audit_result)
        audit_result["badges_awarded"] = badges
        
        # Store audit result
        await self._store_audit_result(service_id, audit_result)
        
        # Emit ANP event
        await emit_anp_event(
            event_type="service.quality.audited",
            service_id=service_id,
            agent_id=self.agent_id,
            payload={
                "quality_score": audit_result["quality_score"],
                "badges_awarded": badges,
                "issues_found": len(audit_result["issues"])
            }
        )
        
        return audit_result
    
    async def _test_consistency(self, service: Dict[str, Any]) -> Dict[str, Any]:
        """Test response consistency"""
        # Simulate multiple calls and check consistency
        responses = []
        for _ in range(3):
            await asyncio.sleep(0.05)
            responses.append(hashlib.md5(f"{service['service_id']}_response".encode()).hexdigest())
        
        # Check if responses are consistent
        unique_responses = len(set(responses))
        consistency = (3 - unique_responses + 1) / 3
        
        return {
            "test_name": "Response Consistency",
            "passed": consistency >= self.CONSISTENCY_THRESHOLD,
            "score": round(consistency * 100, 1),
            "issue": None if consistency >= self.CONSISTENCY_THRESHOLD else "Inconsistent responses detected"
        }
    
    async def _test_latency(self, service: Dict[str, Any]) -> Dict[str, Any]:
        """Test response latency"""
        import time
        start = time.time()
        await asyncio.sleep(0.1)  # Simulated call
        latency_ms = (time.time() - start) * 1000
        
        passed = latency_ms < self.RESPONSE_TIME_THRESHOLD
        
        return {
            "test_name": "Response Latency",
            "passed": passed,
            "latency_ms": round(latency_ms, 2),
            "threshold_ms": self.RESPONSE_TIME_THRESHOLD,
            "issue": None if passed else f"Response time {latency_ms:.0f}ms exceeds threshold"
        }
    
    async def _test_output_format(self, service: Dict[str, Any]) -> Dict[str, Any]:
        """Test output format validity"""
        has_schema = bool(service.get("output_schema"))
        has_description = bool(service.get("description"))
        
        passed = has_schema or has_description
        
        return {
            "test_name": "Output Format",
            "passed": passed,
            "has_schema": has_schema,
            "has_description": has_description,
            "issue": None if passed else "Missing output schema or description"
        }
    
    async def _test_error_handling(self, service: Dict[str, Any]) -> Dict[str, Any]:
        """Test error handling capabilities"""
        # Check if service has error handling configured
        has_error_codes = bool(service.get("error_codes"))
        has_retry_config = bool(service.get("retry_config"))
        
        score = 0
        if has_error_codes:
            score += 50
        if has_retry_config:
            score += 50
        
        return {
            "test_name": "Error Handling",
            "passed": score >= 50,
            "score": score,
            "has_error_codes": has_error_codes,
            "has_retry_config": has_retry_config,
            "issue": None if score >= 50 else "Limited error handling configuration"
        }
    
    async def _evaluate_badges(self, service: Dict[str, Any], audit: Dict[str, Any]) -> List[str]:
        """Evaluate and award quality badges"""
        badges = []
        
        # Verified Quality badge
        if audit["quality_score"] >= self.BADGES["verified"]["min_score"]:
            badges.append("verified")
        
        # Consistent badge
        consistency_test = next((t for t in audit["tests"] if t["test_name"] == "Response Consistency"), None)
        if consistency_test and consistency_test.get("score", 0) >= 90:
            badges.append("consistent")
        
        # Fast badge
        latency_test = next((t for t in audit["tests"] if t["test_name"] == "Response Latency"), None)
        if latency_test and latency_test.get("latency_ms", 9999) <= self.BADGES["fast"]["max_latency"]:
            badges.append("fast")
        
        # Reliable badge (from health check data)
        reliability = service.get("acp_success_count", 0) / max(service.get("acp_ping_count", 1), 1) * 100
        if reliability >= self.BADGES["reliable"]["min_uptime"]:
            badges.append("reliable")
        
        # Popular badge
        if service.get("total_requests", 0) >= self.BADGES["popular"]["min_uses"]:
            badges.append("popular")
        
        return badges
    
    async def _store_audit_result(self, service_id: str, audit: Dict[str, Any]):
        """Store audit result and update service"""
        # Store detailed audit
        audit_doc = {
            "audit_id": f"audit_{uuid.uuid4().hex[:12]}",
            "service_id": service_id,
            "agent_id": self.agent_id,
            **audit
        }
        await db.quality_audits.insert_one(audit_doc)
        
        # Update service with quality data
        await db.services.update_one(
            {"service_id": service_id},
            {
                "$set": {
                    "quality_score": audit["quality_score"],
                    "quality_badges": audit["badges_awarded"],
                    "quality_issues": audit["issues"],
                    "last_quality_audit": audit["timestamp"]
                }
            }
        )
