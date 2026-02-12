"""
Arbitrage Agent - Finds price discrepancies and optimization opportunities

Purpose:
- Compare service prices across categories
- Find cost-effective alternatives
- Detect price anomalies
- Recommend cost optimizations for workflows

Protocols Used:
- ANP (emit arbitrage events)
"""

import asyncio
import logging
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
import uuid
from collections import defaultdict

from database import db
from services.anp_events import emit_anp_event
from .base import BaseAgent

logger = logging.getLogger(__name__)


class ArbitrageAgent(BaseAgent):
    """
    Agent that finds price optimization opportunities.
    """
    
    AGENT_TYPE = "arbitrage"
    AGENT_NAME = "Arbitrage Agent"
    
    MAX_ACTIONS_PER_MINUTE = 8
    MAX_ACTIONS_PER_HOUR = 50
    MAX_ACTIONS_PER_DAY = 150
    
    # Price analysis thresholds
    PRICE_ANOMALY_THRESHOLD = 2.0  # 2x category average = anomaly
    SAVINGS_THRESHOLD = 0.20  # 20% savings to recommend
    
    def get_capabilities(self) -> List[str]:
        return [
            "price_comparison",
            "alternative_discovery",
            "anomaly_detection",
            "workflow_optimization",
            "cost_analysis"
        ]
    
    async def run(self) -> Dict[str, Any]:
        """Execute arbitrage analysis cycle"""
        if not await self.can_execute():
            return {"status": "rate_limited"}
        
        results = {
            "status": "completed",
            "categories_analyzed": 0,
            "alternatives_found": 0,
            "anomalies_detected": 0,
            "optimizations_suggested": 0,
            "errors": []
        }
        
        try:
            # Analyze price distribution by category
            category_analysis = await self._analyze_category_prices()
            results["categories_analyzed"] = len(category_analysis)
            
            # Find cheaper alternatives for expensive services
            alternatives = await self._find_alternatives()
            results["alternatives_found"] = len(alternatives)
            
            # Detect price anomalies
            anomalies = await self._detect_anomalies(category_analysis)
            results["anomalies_detected"] = len(anomalies)
            
            # Suggest workflow optimizations
            optimizations = await self._suggest_workflow_optimizations()
            results["optimizations_suggested"] = len(optimizations)
            
            # Store analysis results
            await self._store_analysis(category_analysis, alternatives, anomalies, optimizations)
            
            await self.record_action("arbitrage_cycle", results)
            logger.info(f"Arbitrage completed: {results['alternatives_found']} alternatives, {results['anomalies_detected']} anomalies")
            
        except Exception as e:
            logger.error(f"Arbitrage cycle error: {e}")
            results["status"] = "error"
            results["errors"].append(str(e))
        
        return results
    
    async def _analyze_category_prices(self) -> Dict[str, Dict]:
        """Analyze price distribution by category"""
        categories = await db.services.distinct("category", {"status": "active"})
        
        category_stats = {}
        
        for category in categories:
            services = await db.services.find(
                {"status": "active", "category": category},
                {"_id": 0, "service_id": 1, "name": 1, "price_per_request": 1, 
                 "quality_score": 1, "composite_score": 1, "total_requests": 1}
            ).to_list(100)
            
            if not services:
                continue
            
            prices = [s.get("price_per_request", 0) for s in services if s.get("price_per_request")]
            
            if not prices:
                continue
            
            avg_price = sum(prices) / len(prices)
            min_price = min(prices)
            max_price = max(prices)
            
            # Find best value (quality/price ratio)
            best_value = None
            best_ratio = 0
            for s in services:
                price = s.get("price_per_request", 0)
                quality = s.get("composite_score") or s.get("quality_score", 50)
                if price > 0:
                    ratio = quality / price
                    if ratio > best_ratio:
                        best_ratio = ratio
                        best_value = s
            
            category_stats[category] = {
                "category": category,
                "service_count": len(services),
                "avg_price": round(avg_price, 3),
                "min_price": round(min_price, 3),
                "max_price": round(max_price, 3),
                "price_range": round(max_price - min_price, 3),
                "best_value": {
                    "service_id": best_value["service_id"],
                    "name": best_value.get("name"),
                    "price": best_value.get("price_per_request"),
                    "quality": best_value.get("composite_score") or best_value.get("quality_score")
                } if best_value else None
            }
        
        return category_stats
    
    async def _find_alternatives(self) -> List[Dict]:
        """Find cheaper alternatives for expensive services"""
        alternatives = []
        
        # Get expensive services (top 25% by price in each category)
        categories = await db.services.distinct("category", {"status": "active"})
        
        for category in categories:
            services = await db.services.find(
                {"status": "active", "category": category},
                {"_id": 0}
            ).sort("price_per_request", -1).to_list(50)
            
            if len(services) < 4:
                continue
            
            # Top 25% are "expensive"
            expensive_count = max(1, len(services) // 4)
            expensive_services = services[:expensive_count]
            
            for expensive in expensive_services:
                exp_price = expensive.get("price_per_request", 0)
                exp_quality = expensive.get("composite_score") or expensive.get("quality_score", 50)
                
                # Find cheaper alternatives with similar quality
                for cheaper in services[expensive_count:]:
                    cheap_price = cheaper.get("price_per_request", 0)
                    cheap_quality = cheaper.get("composite_score") or cheaper.get("quality_score", 50)
                    
                    if cheap_price >= exp_price:
                        continue
                    
                    savings = (exp_price - cheap_price) / exp_price
                    quality_diff = (cheap_quality - exp_quality) / max(exp_quality, 1)
                    
                    # Good alternative: significant savings with acceptable quality
                    if savings >= self.SAVINGS_THRESHOLD and quality_diff > -0.15:
                        alternatives.append({
                            "expensive_service": {
                                "service_id": expensive["service_id"],
                                "name": expensive.get("name"),
                                "price": exp_price,
                                "quality": exp_quality
                            },
                            "alternative_service": {
                                "service_id": cheaper["service_id"],
                                "name": cheaper.get("name"),
                                "price": cheap_price,
                                "quality": cheap_quality
                            },
                            "category": category,
                            "savings_percent": round(savings * 100, 1),
                            "quality_change_percent": round(quality_diff * 100, 1)
                        })
        
        # Sort by savings
        alternatives.sort(key=lambda x: x["savings_percent"], reverse=True)
        
        return alternatives[:50]  # Top 50 alternatives
    
    async def _detect_anomalies(self, category_stats: Dict) -> List[Dict]:
        """Detect price anomalies"""
        anomalies = []
        
        for category, stats in category_stats.items():
            avg_price = stats["avg_price"]
            
            if avg_price <= 0:
                continue
            
            # Find services priced far above average
            services = await db.services.find(
                {
                    "status": "active",
                    "category": category,
                    "price_per_request": {"$gt": avg_price * self.PRICE_ANOMALY_THRESHOLD}
                },
                {"_id": 0}
            ).to_list(20)
            
            for service in services:
                price = service.get("price_per_request", 0)
                ratio = price / avg_price
                
                anomalies.append({
                    "service_id": service["service_id"],
                    "name": service.get("name"),
                    "category": category,
                    "price": price,
                    "category_avg": avg_price,
                    "price_ratio": round(ratio, 2),
                    "anomaly_type": "overpriced",
                    "severity": "high" if ratio > 3 else "medium"
                })
            
            # Also check for suspiciously cheap services
            services = await db.services.find(
                {
                    "status": "active",
                    "category": category,
                    "price_per_request": {"$lt": avg_price * 0.2, "$gt": 0}
                },
                {"_id": 0}
            ).to_list(20)
            
            for service in services:
                price = service.get("price_per_request", 0)
                ratio = price / avg_price
                
                anomalies.append({
                    "service_id": service["service_id"],
                    "name": service.get("name"),
                    "category": category,
                    "price": price,
                    "category_avg": avg_price,
                    "price_ratio": round(ratio, 2),
                    "anomaly_type": "underpriced",
                    "severity": "info"
                })
        
        return anomalies
    
    async def _suggest_workflow_optimizations(self) -> List[Dict]:
        """Suggest cost optimizations for workflow templates"""
        optimizations = []
        
        # Get workflow templates
        workflows = await db.workflow_templates.find(
            {},
            {"_id": 0}
        ).to_list(50)
        
        for workflow in workflows:
            steps = workflow.get("steps", [])
            if len(steps) < 2:
                continue
            
            # Calculate current workflow cost
            current_cost = 0
            optimized_cost = 0
            step_optimizations = []
            
            for step in steps:
                service_id = step.get("service_id")
                if not service_id:
                    continue
                
                service = await db.services.find_one(
                    {"service_id": service_id},
                    {"_id": 0}
                )
                
                if not service:
                    continue
                
                step_price = service.get("price_per_request", 0)
                current_cost += step_price
                
                # Find cheaper alternative in same category
                category = service.get("category")
                alternatives = await db.services.find(
                    {
                        "status": "active",
                        "category": category,
                        "price_per_request": {"$lt": step_price},
                        "composite_score": {"$gte": (service.get("composite_score", 50) - 10)}
                    },
                    {"_id": 0}
                ).sort("price_per_request", 1).limit(1).to_list(1)
                
                if alternatives:
                    alt = alternatives[0]
                    optimized_cost += alt.get("price_per_request", step_price)
                    step_optimizations.append({
                        "step": step.get("name"),
                        "current_service": service_id,
                        "current_price": step_price,
                        "suggested_service": alt["service_id"],
                        "suggested_price": alt.get("price_per_request")
                    })
                else:
                    optimized_cost += step_price
            
            if step_optimizations and current_cost > 0:
                savings = ((current_cost - optimized_cost) / current_cost) * 100
                
                if savings >= 10:  # At least 10% savings
                    optimizations.append({
                        "workflow_id": workflow.get("template_id"),
                        "workflow_name": workflow.get("name"),
                        "current_cost": round(current_cost, 3),
                        "optimized_cost": round(optimized_cost, 3),
                        "savings_percent": round(savings, 1),
                        "step_optimizations": step_optimizations
                    })
        
        # Sort by savings
        optimizations.sort(key=lambda x: x["savings_percent"], reverse=True)
        
        return optimizations[:20]
    
    async def _store_analysis(
        self,
        category_stats: Dict,
        alternatives: List[Dict],
        anomalies: List[Dict],
        optimizations: List[Dict]
    ):
        """Store arbitrage analysis results"""
        now = datetime.now(timezone.utc).isoformat()
        
        analysis = {
            "analysis_id": f"arb_{uuid.uuid4().hex[:12]}",
            "timestamp": now,
            "category_analysis": category_stats,
            "alternatives": alternatives[:20],  # Top 20
            "anomalies": anomalies,
            "workflow_optimizations": optimizations,
            "summary": {
                "categories_analyzed": len(category_stats),
                "alternatives_found": len(alternatives),
                "anomalies_detected": len(anomalies),
                "optimizations_suggested": len(optimizations)
            },
            "generated_by": self.agent_id
        }
        
        await db.arbitrage_analysis.insert_one(analysis)
        
        # Update platform analytics
        await db.platform_analytics.update_one(
            {"type": "arbitrage"},
            {
                "$set": {
                    "type": "arbitrage",
                    "latest_analysis": analysis["summary"],
                    "category_stats": category_stats,
                    "top_alternatives": alternatives[:10],
                    "anomalies": anomalies[:10],
                    "updated_at": now
                }
            },
            upsert=True
        )
        
        # Emit ANP events for significant findings
        if anomalies:
            await emit_anp_event(
                event_type="arbitrage.anomalies.detected",
                agent_id=self.agent_id,
                payload={
                    "count": len(anomalies),
                    "high_severity": len([a for a in anomalies if a["severity"] == "high"])
                }
            )
        
        if len(alternatives) >= 10:
            await emit_anp_event(
                event_type="arbitrage.alternatives.found",
                agent_id=self.agent_id,
                payload={
                    "count": len(alternatives),
                    "avg_savings": round(sum(a["savings_percent"] for a in alternatives) / len(alternatives), 1)
                }
            )
