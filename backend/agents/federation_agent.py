"""
Federation Agent - Handles cross-network service discovery and syndication

Purpose:
- Discover services from federated ANP networks
- Syndicate local services to external networks
- Maintain federation partnerships
- Handle cross-network reputation

Protocols Used:
- ANP (federation protocol)
"""

import asyncio
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional
import uuid
import hashlib

from database import db
from services.anp_events import emit_anp_event
from .base import BaseAgent

logger = logging.getLogger(__name__)


class FederationAgent(BaseAgent):
    """
    Agent that manages cross-network federation via ANP.
    """
    
    AGENT_TYPE = "federation"
    AGENT_NAME = "Federation Agent"
    
    MAX_ACTIONS_PER_MINUTE = 5
    MAX_ACTIONS_PER_HOUR = 30
    MAX_ACTIONS_PER_DAY = 100
    
    # Federation configuration
    FEDERATION_CONFIG = {
        "network_id": "nexus-marketplace",
        "version": "1.0",
        "capabilities": ["service_discovery", "health_check", "reputation_exchange"],
        "export_formats": ["json", "ndjson"],
        "import_cooldown_hours": 6
    }
    
    # Mock federated networks (in production, these would be real network endpoints)
    FEDERATED_NETWORKS = [
        {
            "network_id": "agent-tools-hub",
            "name": "Agent Tools Hub",
            "endpoint": "https://agent-tools-hub.example.com/api/anp",
            "status": "active",
            "trust_level": "verified"
        },
        {
            "network_id": "ai-services-network",
            "name": "AI Services Network",
            "endpoint": "https://ai-services.example.com/api/anp",
            "status": "active",
            "trust_level": "verified"
        },
        {
            "network_id": "defi-agents",
            "name": "DeFi Agents Network",
            "endpoint": "https://defi-agents.example.com/api/anp",
            "status": "pending",
            "trust_level": "unverified"
        }
    ]
    
    def get_capabilities(self) -> List[str]:
        return [
            "network_discovery",
            "service_import",
            "service_export",
            "reputation_sync",
            "federation_management"
        ]
    
    async def run(self) -> Dict[str, Any]:
        """Execute federation cycle"""
        if not await self.can_execute():
            return {"status": "rate_limited"}
        
        results = {
            "status": "completed",
            "networks_checked": 0,
            "services_imported": 0,
            "services_exported": 0,
            "reputation_synced": 0,
            "errors": []
        }
        
        try:
            # Update federation status
            await self._update_federation_status()
            
            # Check each federated network
            for network in self.FEDERATED_NETWORKS:
                if network["status"] != "active":
                    continue
                    
                try:
                    network_result = await self._process_network(network)
                    results["networks_checked"] += 1
                    results["services_imported"] += network_result.get("imported", 0)
                    results["reputation_synced"] += network_result.get("reputation_synced", 0)
                except Exception as e:
                    results["errors"].append(f"Error with {network['network_id']}: {str(e)}")
            
            # Export local services to federation
            export_result = await self._export_services()
            results["services_exported"] = export_result.get("exported", 0)
            
            # Update federation stats
            await self._update_federation_stats(results)
            
            await self.record_action("federation_cycle", results)
            logger.info(f"Federation completed: {results['services_imported']} imported, {results['services_exported']} exported")
            
        except Exception as e:
            logger.error(f"Federation cycle error: {e}")
            results["status"] = "error"
            results["errors"].append(str(e))
        
        return results
    
    async def _update_federation_status(self):
        """Update federation network status"""
        now = datetime.now(timezone.utc).isoformat()
        
        for network in self.FEDERATED_NETWORKS:
            # In production, this would ping the actual network
            # For now, we simulate health checks
            health_status = "healthy" if network["status"] == "active" else "unknown"
            
            await db.federation_networks.update_one(
                {"network_id": network["network_id"]},
                {
                    "$set": {
                        "network_id": network["network_id"],
                        "name": network["name"],
                        "endpoint": network["endpoint"],
                        "status": network["status"],
                        "trust_level": network["trust_level"],
                        "health_status": health_status,
                        "last_checked": now,
                        "checked_by": self.agent_id
                    }
                },
                upsert=True
            )
    
    async def _process_network(self, network: Dict[str, Any]) -> Dict[str, Any]:
        """Process a single federated network"""
        result = {"imported": 0, "reputation_synced": 0}
        now = datetime.now(timezone.utc)
        
        # Check import cooldown
        last_import = await db.federation_imports.find_one(
            {"network_id": network["network_id"]},
            sort=[("timestamp", -1)]
        )
        
        if last_import:
            last_time = datetime.fromisoformat(last_import["timestamp"].replace("Z", "+00:00"))
            cooldown = timedelta(hours=self.FEDERATION_CONFIG["import_cooldown_hours"])
            if now - last_time < cooldown:
                return result
        
        # Simulate fetching services from federated network
        # In production, this would make actual HTTP requests
        federated_services = await self._fetch_federated_services(network)
        
        for service in federated_services:
            try:
                imported = await self._import_federated_service(service, network)
                if imported:
                    result["imported"] += 1
            except Exception as e:
                logger.warning(f"Failed to import service from {network['network_id']}: {e}")
        
        # Sync reputation data
        result["reputation_synced"] = await self._sync_reputation(network)
        
        # Log import
        await db.federation_imports.insert_one({
            "import_id": f"imp_{uuid.uuid4().hex[:12]}",
            "network_id": network["network_id"],
            "services_imported": result["imported"],
            "reputation_synced": result["reputation_synced"],
            "timestamp": now.isoformat(),
            "agent_id": self.agent_id
        })
        
        return result
    
    async def _fetch_federated_services(self, network: Dict[str, Any]) -> List[Dict]:
        """Fetch services from a federated network (simulated)"""
        # In production, this would make HTTP request to network endpoint
        # For now, return mock federated services
        
        network_prefix = network["network_id"].split("-")[0]
        
        mock_services = [
            {
                "service_id": f"fed_{network_prefix}_{i}",
                "name": f"Federated Service {i} from {network['name']}",
                "description": f"A service imported from {network['name']}",
                "category": ["ai", "data", "utility"][i % 3],
                "price_per_request": round(0.5 + (i * 0.1), 2),
                "federation_source": network["network_id"],
                "federation_trust": network["trust_level"],
                "remote_endpoint": f"{network['endpoint']}/services/{i}"
            }
            for i in range(3)  # 3 services per network
        ]
        
        return mock_services
    
    async def _import_federated_service(self, service: Dict[str, Any], network: Dict[str, Any]) -> bool:
        """Import a single service from federation"""
        now = datetime.now(timezone.utc).isoformat()
        
        # Check if already exists
        existing = await db.federated_services.find_one(
            {"service_id": service["service_id"]}
        )
        
        if existing:
            # Update existing
            await db.federated_services.update_one(
                {"service_id": service["service_id"]},
                {"$set": {**service, "last_synced": now}}
            )
            return False
        
        # Create new federated service listing
        federated_doc = {
            **service,
            "is_federated": True,
            "federation_network": network["network_id"],
            "federation_trust_level": network["trust_level"],
            "imported_at": now,
            "last_synced": now,
            "imported_by": self.agent_id,
            "local_calls": 0,
            "status": "active"
        }
        
        await db.federated_services.insert_one(federated_doc)
        
        # Emit ANP event
        await emit_anp_event(
            event_type="federation.service.imported",
            service_id=service["service_id"],
            agent_id=self.agent_id,
            payload={
                "source_network": network["network_id"],
                "service_name": service["name"]
            }
        )
        
        return True
    
    async def _sync_reputation(self, network: Dict[str, Any]) -> int:
        """Sync reputation data with federated network"""
        # In production, this would exchange reputation scores
        # For now, simulate reputation sync
        
        synced = 0
        
        # Get top local services to share reputation
        local_services = await db.services.find(
            {"status": "active", "composite_score": {"$exists": True}},
            {"_id": 0, "service_id": 1, "composite_score": 1, "quality_score": 1}
        ).sort("composite_score", -1).limit(10).to_list(10)
        
        for service in local_services:
            # Store reputation share record
            await db.federation_reputation.update_one(
                {
                    "service_id": service["service_id"],
                    "network_id": network["network_id"]
                },
                {
                    "$set": {
                        "service_id": service["service_id"],
                        "network_id": network["network_id"],
                        "local_score": service.get("composite_score", 0),
                        "shared_at": datetime.now(timezone.utc).isoformat(),
                        "shared_by": self.agent_id
                    }
                },
                upsert=True
            )
            synced += 1
        
        return synced
    
    async def _export_services(self) -> Dict[str, Any]:
        """Export local services for federation"""
        now = datetime.now(timezone.utc).isoformat()
        
        # Get services eligible for federation export
        services = await db.services.find(
            {
                "status": "active",
                "anp_enabled": True,
                "$or": [
                    {"federation_export": True},
                    {"composite_score": {"$gte": 70}}
                ]
            },
            {"_id": 0}
        ).limit(50).to_list(50)
        
        # Create federation export
        export_doc = {
            "export_id": f"exp_{uuid.uuid4().hex[:12]}",
            "network_id": self.FEDERATION_CONFIG["network_id"],
            "version": self.FEDERATION_CONFIG["version"],
            "timestamp": now,
            "service_count": len(services),
            "services": [
                {
                    "service_id": s["service_id"],
                    "name": s.get("name"),
                    "category": s.get("category"),
                    "price_per_request": s.get("price_per_request"),
                    "composite_score": s.get("composite_score"),
                    "anp_global_id": s.get("anp_global_id")
                }
                for s in services
            ],
            "exported_by": self.agent_id
        }
        
        await db.federation_exports.insert_one(export_doc)
        
        # Mark services as exported
        service_ids = [s["service_id"] for s in services]
        await db.services.update_many(
            {"service_id": {"$in": service_ids}},
            {"$set": {"federation_exported_at": now}}
        )
        
        return {"exported": len(services)}
    
    async def _update_federation_stats(self, results: Dict[str, Any]):
        """Update overall federation statistics"""
        now = datetime.now(timezone.utc).isoformat()
        
        # Count totals
        total_networks = await db.federation_networks.count_documents({"status": "active"})
        total_imported = await db.federated_services.count_documents({})
        total_exported = await db.services.count_documents({"federation_exported_at": {"$exists": True}})
        
        stats = {
            "type": "federation_stats",
            "total_networks": total_networks,
            "total_services_imported": total_imported,
            "total_services_exported": total_exported,
            "last_cycle": results,
            "updated_at": now,
            "updated_by": self.agent_id
        }
        
        await db.platform_analytics.update_one(
            {"type": "federation_stats"},
            {"$set": stats},
            upsert=True
        )
