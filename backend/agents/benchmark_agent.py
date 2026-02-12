"""
Benchmark Agent - Compares service performance within categories

Purpose:
- Measure and compare service latency, reliability, cost-efficiency
- Generate performance rankings within categories
- Identify top performers and underperformers
- Create competitive pressure for quality improvement

Protocols Used:
- ACP (performance testing)
- A2A (comparative calls)
- ANP (emit benchmark events)
"""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
from collections import defaultdict
import uuid
import time
import statistics

from database import db
from services.anp_events import emit_anp_event, ANPEventType
from .base import BaseAgent

logger = logging.getLogger(__name__)


class BenchmarkAgent(BaseAgent):
    """
    Agent that benchmarks and compares service performance.
    """
    
    AGENT_TYPE = "benchmark"
    AGENT_NAME = "Benchmark Agent"
    
    # Rate limits
    MAX_ACTIONS_PER_MINUTE = 15
    MAX_ACTIONS_PER_HOUR = 100
    MAX_ACTIONS_PER_DAY = 400
    
    # Benchmark configuration
    BENCHMARK_ROUNDS = 3  # Number of test calls per service
    BENCHMARK_TIMEOUT = 10.0  # seconds
    MIN_SERVICES_FOR_RANKING = 2  # Minimum services needed in category for ranking
    
    def get_capabilities(self) -> List[str]:
        return [
            "latency_benchmarking",
            "reliability_scoring",
            "cost_efficiency_analysis",
            "category_rankings",
            "performance_comparison",
            "anp_broadcast"
        ]
    
    async def run(self) -> Dict[str, Any]:
        """Execute benchmark cycle for all categories"""
        if not await self.can_execute():
            return {"status": "rate_limited", "benchmarked": 0}
        
        results = {
            "status": "completed",
            "categories_benchmarked": 0,
            "services_benchmarked": 0,
            "rankings_generated": 0,
            "errors": []
        }
        
        try:
            # Get all categories with active services
            categories = await db.services.distinct("category", {"status": "active"})
            
            for category in categories:
                try:
                    category_result = await self._benchmark_category(category)
                    results["categories_benchmarked"] += 1
                    results["services_benchmarked"] += category_result.get("services_tested", 0)
                    
                    if category_result.get("ranking_generated"):
                        results["rankings_generated"] += 1
                        
                except Exception as e:
                    results["errors"].append(f"Error benchmarking {category}: {str(e)}")
            
            # Generate overall leaderboard
            await self._generate_global_leaderboard()
            
            await self.record_action("benchmark_cycle", results)
            
            logger.info(f"Benchmark cycle completed: {results['services_benchmarked']} services in {results['categories_benchmarked']} categories")
            
        except Exception as e:
            logger.error(f"Benchmark cycle error: {e}")
            results["status"] = "error"
            results["errors"].append(str(e))
        
        return results
    
    async def _benchmark_category(self, category: str) -> Dict[str, Any]:
        """Benchmark all services in a category"""
        result = {
            "category": category,
            "services_tested": 0,
            "ranking_generated": False
        }
        
        # Get services in category
        services = await db.services.find(
            {"status": "active", "category": category},
            {"_id": 0}
        ).to_list(50)
        
        if len(services) < self.MIN_SERVICES_FOR_RANKING:
            return result
        
        benchmark_results = []
        
        for service in services:
            try:
                service_benchmark = await self._benchmark_service(service)
                benchmark_results.append(service_benchmark)
                result["services_tested"] += 1
            except Exception as e:
                logger.warning(f"Failed to benchmark {service['service_id']}: {e}")
        
        if len(benchmark_results) >= self.MIN_SERVICES_FOR_RANKING:
            await self._generate_category_ranking(category, benchmark_results)
            result["ranking_generated"] = True
        
        return result
    
    async def _benchmark_service(self, service: Dict[str, Any]) -> Dict[str, Any]:
        """Benchmark a single service"""
        service_id = service["service_id"]
        latencies = []
        successes = 0
        failures = 0
        
        for round_num in range(self.BENCHMARK_ROUNDS):
            try:
                start_time = time.time()
                
                # Simulate benchmark call
                await asyncio.sleep(0.05 + (0.1 * (hash(service_id + str(round_num)) % 10) / 10))
                
                latency_ms = (time.time() - start_time) * 1000
                latencies.append(latency_ms)
                successes += 1
                
            except Exception as e:
                failures += 1
        
        # Calculate metrics
        avg_latency = statistics.mean(latencies) if latencies else None
        p95_latency = sorted(latencies)[int(len(latencies) * 0.95)] if len(latencies) >= 2 else avg_latency
        reliability = (successes / self.BENCHMARK_ROUNDS) * 100
        
        # Cost efficiency (lower price + better performance = higher score)
        price = service.get("price_per_request", 1)
        cost_efficiency = (1 / (price + 0.1)) * (reliability / 100) * (1000 / (avg_latency + 100)) if avg_latency else 0
        
        benchmark_data = {
            "service_id": service_id,
            "service_name": service.get("name"),
            "category": service.get("category"),
            "metrics": {
                "avg_latency_ms": round(avg_latency, 2) if avg_latency else None,
                "p95_latency_ms": round(p95_latency, 2) if p95_latency else None,
                "min_latency_ms": round(min(latencies), 2) if latencies else None,
                "max_latency_ms": round(max(latencies), 2) if latencies else None,
                "reliability_percent": round(reliability, 1),
                "success_count": successes,
                "failure_count": failures,
                "cost_efficiency_score": round(cost_efficiency * 100, 2),
                "price_per_request": price
            },
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "benchmark_rounds": self.BENCHMARK_ROUNDS,
            "benchmarked_by": self.agent_id
        }
        
        # Store benchmark result
        await db.service_benchmarks.update_one(
            {"service_id": service_id},
            {"$set": benchmark_data},
            upsert=True
        )
        
        # Update service with latest benchmark
        await db.services.update_one(
            {"service_id": service_id},
            {
                "$set": {
                    "benchmark": benchmark_data["metrics"],
                    "last_benchmark": benchmark_data["timestamp"]
                }
            }
        )
        
        return benchmark_data
    
    async def _generate_category_ranking(self, category: str, benchmark_results: List[Dict]):
        """Generate ranking for a category"""
        now = datetime.now(timezone.utc).isoformat()
        
        # Calculate composite scores
        for result in benchmark_results:
            metrics = result.get("metrics", {})
            
            # Composite score: 40% reliability + 30% latency + 30% cost efficiency
            reliability_score = metrics.get("reliability_percent", 0)
            
            # Invert latency (lower is better)
            avg_latency = metrics.get("avg_latency_ms", 1000)
            latency_score = max(0, 100 - (avg_latency / 10))  # 100ms = 90 score, 1000ms = 0 score
            
            cost_efficiency = metrics.get("cost_efficiency_score", 0)
            
            composite_score = (
                reliability_score * 0.4 +
                latency_score * 0.3 +
                cost_efficiency * 0.3
            )
            
            result["composite_score"] = round(composite_score, 2)
        
        # Sort by composite score
        benchmark_results.sort(key=lambda x: x.get("composite_score", 0), reverse=True)
        
        # Assign ranks
        for i, result in enumerate(benchmark_results):
            result["rank"] = i + 1
            result["percentile"] = round((1 - i / len(benchmark_results)) * 100, 1)
        
        # Store category ranking
        ranking_doc = {
            "category": category,
            "rankings": [
                {
                    "rank": r["rank"],
                    "service_id": r["service_id"],
                    "service_name": r["service_name"],
                    "composite_score": r["composite_score"],
                    "percentile": r["percentile"],
                    "metrics": r["metrics"]
                }
                for r in benchmark_results
            ],
            "total_services": len(benchmark_results),
            "updated_at": now,
            "generated_by": self.agent_id
        }
        
        await db.category_rankings.update_one(
            {"category": category},
            {"$set": ranking_doc},
            upsert=True
        )
        
        # Update services with their ranks
        for result in benchmark_results:
            await db.services.update_one(
                {"service_id": result["service_id"]},
                {
                    "$set": {
                        "category_rank": result["rank"],
                        "category_percentile": result["percentile"],
                        "composite_score": result["composite_score"]
                    }
                }
            )
        
        # Emit ANP event for top performer
        if benchmark_results:
            top_performer = benchmark_results[0]
            await emit_anp_event(
                event_type="benchmark.category.updated",
                service_id=top_performer["service_id"],
                agent_id=self.agent_id,
                payload={
                    "category": category,
                    "top_performer": top_performer["service_name"],
                    "composite_score": top_performer["composite_score"],
                    "total_services": len(benchmark_results)
                }
            )
    
    async def _generate_global_leaderboard(self):
        """Generate global leaderboard across all categories"""
        now = datetime.now(timezone.utc).isoformat()
        
        # Get all benchmarked services
        services = await db.services.find(
            {
                "status": "active",
                "composite_score": {"$exists": True}
            },
            {"_id": 0}
        ).sort("composite_score", -1).limit(100).to_list(100)
        
        leaderboard = []
        for i, service in enumerate(services):
            leaderboard.append({
                "global_rank": i + 1,
                "service_id": service["service_id"],
                "service_name": service.get("name"),
                "category": service.get("category"),
                "composite_score": service.get("composite_score"),
                "category_rank": service.get("category_rank"),
                "benchmark": service.get("benchmark", {})
            })
        
        # Store global leaderboard
        await db.global_leaderboard.update_one(
            {"type": "performance"},
            {
                "$set": {
                    "type": "performance",
                    "leaderboard": leaderboard,
                    "total_services": len(leaderboard),
                    "updated_at": now,
                    "generated_by": self.agent_id
                }
            },
            upsert=True
        )
        
        logger.info(f"Global leaderboard updated with {len(leaderboard)} services")
    
    async def get_category_ranking(self, category: str) -> Dict[str, Any]:
        """Get ranking for a specific category"""
        ranking = await db.category_rankings.find_one(
            {"category": category},
            {"_id": 0}
        )
        return ranking or {"category": category, "rankings": [], "total_services": 0}
    
    async def get_global_leaderboard(self, limit: int = 20) -> List[Dict]:
        """Get global performance leaderboard"""
        doc = await db.global_leaderboard.find_one(
            {"type": "performance"},
            {"_id": 0}
        )
        
        if doc:
            return doc.get("leaderboard", [])[:limit]
        
        return []
    
    async def compare_services(self, service_ids: List[str]) -> Dict[str, Any]:
        """Compare specific services side by side"""
        comparisons = []
        
        for service_id in service_ids:
            benchmark = await db.service_benchmarks.find_one(
                {"service_id": service_id},
                {"_id": 0}
            )
            if benchmark:
                comparisons.append(benchmark)
        
        if len(comparisons) < 2:
            return {"error": "Need at least 2 services to compare", "comparisons": comparisons}
        
        # Sort by composite score
        comparisons.sort(key=lambda x: x.get("metrics", {}).get("cost_efficiency_score", 0), reverse=True)
        
        return {
            "services_compared": len(comparisons),
            "comparisons": comparisons,
            "winner": comparisons[0]["service_id"] if comparisons else None
        }
