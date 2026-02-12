"""
ANP Federation Routes - Cross-Network Service Discovery and Sharing

Features:
1. Inbound Federation - Accept service listings from external ANP networks
2. Cross-Network Discovery - Query other ANP registries
3. Agent Reputation Portability - Share reputation across networks
4. Network Peering - Establish trust relationships with other networks
"""

from fastapi import APIRouter, HTTPException, Request, Query, BackgroundTasks
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone
from pydantic import BaseModel, Field
import uuid
import logging
import httpx
import asyncio

from database import db
from config import ANP_NETWORK_ID, ANP_PROTOCOL_VERSION
from services.anp_events import emit_anp_event, ANPEventType

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/anp/federation", tags=["ANP Federation"])


# ============================================================
# Models
# ============================================================

class ExternalNetwork(BaseModel):
    """External ANP network peer"""
    network_id: str = Field(..., description="Unique network identifier")
    network_name: str = Field(..., description="Human-readable network name")
    base_url: str = Field(..., description="Base URL of the ANP API")
    protocol_version: str = Field(default="1.0.0")
    trust_level: str = Field(default="unverified", description="verified, trusted, unverified")
    capabilities: List[str] = Field(default=[], description="Supported capabilities")


class FederatedService(BaseModel):
    """Service from external network"""
    service_id: str = Field(..., description="Original service ID")
    source_network_id: str = Field(..., description="Network this service originated from")
    name: str = Field(..., description="Service name")
    description: str = Field(..., description="Service description")
    category: str = Field(default="general")
    endpoint: Optional[str] = Field(None, description="Direct endpoint if exposed")
    proxy_endpoint: Optional[str] = Field(None, description="Proxy through source network")
    price_per_request: float = Field(default=0)
    input_schema: Dict = Field(default={})
    output_schema: Dict = Field(default={})
    protocols: Dict[str, bool] = Field(default={})
    reputation_score: float = Field(default=0)
    health_status: str = Field(default="unknown")
    metadata: Dict = Field(default={})


class ReputationExport(BaseModel):
    """Portable agent reputation for cross-network sharing"""
    agent_id: str
    source_network_id: str
    reputation_score: float
    tier: str
    components: Dict[str, float]
    stats: Dict[str, int]
    signature: Optional[str] = None  # For cryptographic verification
    exported_at: str


class CrossNetworkQuery(BaseModel):
    """Query for cross-network service discovery"""
    query: Optional[str] = None
    category: Optional[str] = None
    protocol: Optional[str] = None
    min_reputation: Optional[float] = None
    max_price: Optional[float] = None
    networks: Optional[List[str]] = None  # Specific networks to query
    limit: int = Field(default=50, le=200)


# ============================================================
# Network Peering
# ============================================================

@router.get("/network/info")
async def get_network_info():
    """
    Get this network's ANP federation info.
    External networks can use this to peer with us.
    """
    # Count local services
    total_services = await db.services.count_documents({"status": {"$ne": "deleted"}})
    healthy_services = await db.services.count_documents({"health_status": "healthy"})
    
    # Count federated services
    federated_count = await db.federated_services.count_documents({})
    
    # Count peer networks
    peer_count = await db.anp_networks.count_documents({"status": "active"})
    
    return {
        "network_id": ANP_NETWORK_ID,
        "network_name": "NEXUS AI Agent Marketplace",
        "protocol_version": ANP_PROTOCOL_VERSION,
        "capabilities": [
            "service_discovery",
            "inbound_federation", 
            "outbound_federation",
            "reputation_portability",
            "real_time_events",
            "sandbox_testing"
        ],
        "endpoints": {
            "services": "/api/anp/federation/services",
            "inbound": "/api/anp/federation/inbound",
            "reputation": "/api/anp/federation/reputation",
            "events": "/api/anp/subscriptions/ws",
            "discovery": "/api/anp/federation/discover"
        },
        "stats": {
            "total_services": total_services,
            "healthy_services": healthy_services,
            "federated_services": federated_count,
            "peer_networks": peer_count
        },
        "trust_requirements": {
            "minimum_protocol_version": "1.0.0",
            "required_capabilities": ["service_discovery"],
            "verification_method": "api_key_exchange"
        }
    }


@router.post("/network/peer")
async def register_peer_network(network: ExternalNetwork, request: Request):
    """
    Register a new peer network for federation.
    This establishes a trust relationship with the external network.
    """
    # Check if network already exists
    existing = await db.anp_networks.find_one({"network_id": network.network_id})
    if existing:
        # Update existing peer
        await db.anp_networks.update_one(
            {"network_id": network.network_id},
            {
                "$set": {
                    "network_name": network.network_name,
                    "base_url": network.base_url,
                    "protocol_version": network.protocol_version,
                    "capabilities": network.capabilities,
                    "updated_at": datetime.now(timezone.utc).isoformat()
                }
            }
        )
        return {"status": "updated", "network_id": network.network_id}
    
    # Create new peer
    peer_doc = {
        "network_id": network.network_id,
        "network_name": network.network_name,
        "base_url": network.base_url,
        "protocol_version": network.protocol_version,
        "trust_level": "unverified",
        "capabilities": network.capabilities,
        "status": "active",
        "services_synced": 0,
        "last_sync": None,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "updated_at": datetime.now(timezone.utc).isoformat()
    }
    
    await db.anp_networks.insert_one(peer_doc)
    
    # Emit federation event
    await emit_anp_event(
        ANPEventType.FEDERATION_SERVICE_IMPORTED,
        payload={
            "type": "network_peered",
            "network_id": network.network_id,
            "network_name": network.network_name
        }
    )
    
    return {
        "status": "registered",
        "network_id": network.network_id,
        "trust_level": "unverified",
        "message": "Network registered. Contact admin to upgrade trust level."
    }


@router.get("/network/peers")
async def list_peer_networks():
    """
    List all registered peer networks.
    """
    peers = await db.anp_networks.find(
        {"status": "active"},
        {"_id": 0}
    ).to_list(100)
    
    return {
        "peers": peers,
        "total": len(peers),
        "local_network": ANP_NETWORK_ID
    }


# ============================================================
# Inbound Federation (Accept services from external networks)
# ============================================================

@router.post("/inbound/services")
async def receive_federated_services(
    services: List[FederatedService],
    request: Request,
    background_tasks: BackgroundTasks
):
    """
    Receive service listings from an external ANP network.
    Services are validated and stored in the federated services collection.
    """
    if not services:
        raise HTTPException(status_code=400, detail="No services provided")
    
    source_network = services[0].source_network_id
    
    # Verify source network is a registered peer
    peer = await db.anp_networks.find_one({"network_id": source_network, "status": "active"})
    if not peer:
        raise HTTPException(
            status_code=403, 
            detail=f"Network {source_network} is not a registered peer"
        )
    
    imported_count = 0
    updated_count = 0
    errors = []
    
    for service in services:
        try:
            # Create federated service ID
            federated_id = f"fed_{service.source_network_id}_{service.service_id}"
            
            fed_doc = {
                "federated_id": federated_id,
                "original_service_id": service.service_id,
                "source_network_id": service.source_network_id,
                "name": service.name,
                "description": service.description,
                "category": service.category,
                "endpoint": service.endpoint,
                "proxy_endpoint": service.proxy_endpoint or f"{peer['base_url']}/api/aitp/call/{service.service_id}",
                "price_per_request": service.price_per_request,
                "input_schema": service.input_schema,
                "output_schema": service.output_schema,
                "protocols": service.protocols,
                "reputation_score": service.reputation_score,
                "health_status": service.health_status,
                "metadata": service.metadata,
                "federation_metadata": {
                    "imported_at": datetime.now(timezone.utc).isoformat(),
                    "source_trust_level": peer.get("trust_level", "unverified"),
                    "local_verified": False
                },
                "updated_at": datetime.now(timezone.utc).isoformat()
            }
            
            # Upsert the federated service
            result = await db.federated_services.update_one(
                {"federated_id": federated_id},
                {"$set": fed_doc},
                upsert=True
            )
            
            if result.upserted_id:
                imported_count += 1
            else:
                updated_count += 1
                
        except Exception as e:
            errors.append({"service_id": service.service_id, "error": str(e)})
    
    # Update peer sync stats
    await db.anp_networks.update_one(
        {"network_id": source_network},
        {
            "$set": {"last_sync": datetime.now(timezone.utc).isoformat()},
            "$inc": {"services_synced": imported_count}
        }
    )
    
    # Emit federation event
    await emit_anp_event(
        ANPEventType.FEDERATION_SERVICE_IMPORTED,
        payload={
            "source_network": source_network,
            "imported": imported_count,
            "updated": updated_count
        }
    )
    
    return {
        "status": "success",
        "imported": imported_count,
        "updated": updated_count,
        "errors": errors,
        "source_network": source_network
    }


@router.get("/inbound/services")
async def list_federated_services(
    network_id: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = Query(default=50, le=200)
):
    """
    List services imported from external networks.
    """
    query = {}
    if network_id:
        query["source_network_id"] = network_id
    if category:
        query["category"] = category
    
    services = await db.federated_services.find(
        query,
        {"_id": 0}
    ).sort("reputation_score", -1).limit(limit).to_list(limit)
    
    return {
        "services": services,
        "total": len(services),
        "filters": {"network_id": network_id, "category": category}
    }


# ============================================================
# Cross-Network Discovery
# ============================================================

@router.post("/discover")
async def cross_network_discovery(query: CrossNetworkQuery):
    """
    Query multiple ANP networks for services.
    Aggregates results from local and federated services.
    """
    results = []
    
    # Query local services first
    local_query = {}
    if query.query:
        local_query["$or"] = [
            {"name": {"$regex": query.query, "$options": "i"}},
            {"description": {"$regex": query.query, "$options": "i"}}
        ]
    if query.category:
        local_query["category"] = query.category
    if query.max_price:
        local_query["price_per_request"] = {"$lte": query.max_price}
    
    local_services = await db.services.find(
        local_query,
        {"_id": 0, "service_id": 1, "name": 1, "description": 1, 
         "category": 1, "price_per_request": 1, "health_status": 1}
    ).limit(query.limit // 2).to_list(query.limit // 2)
    
    for svc in local_services:
        svc["source_network"] = ANP_NETWORK_ID
        svc["federated"] = False
        results.append(svc)
    
    # Query federated services
    fed_query = {}
    if query.query:
        fed_query["$or"] = [
            {"name": {"$regex": query.query, "$options": "i"}},
            {"description": {"$regex": query.query, "$options": "i"}}
        ]
    if query.category:
        fed_query["category"] = query.category
    if query.max_price:
        fed_query["price_per_request"] = {"$lte": query.max_price}
    if query.networks:
        fed_query["source_network_id"] = {"$in": query.networks}
    if query.min_reputation:
        fed_query["reputation_score"] = {"$gte": query.min_reputation}
    
    fed_services = await db.federated_services.find(
        fed_query,
        {"_id": 0}
    ).sort("reputation_score", -1).limit(query.limit // 2).to_list(query.limit // 2)
    
    for svc in fed_services:
        svc["source_network"] = svc.get("source_network_id")
        svc["federated"] = True
        svc["service_id"] = svc.get("federated_id")
        results.append(svc)
    
    # Query external networks if requested
    external_results = []
    if query.networks:
        peers = await db.anp_networks.find(
            {"network_id": {"$in": query.networks}, "status": "active"}
        ).to_list(10)
        
        async def query_external_network(peer):
            try:
                async with httpx.AsyncClient(timeout=10.0) as client:
                    response = await client.get(
                        f"{peer['base_url']}/api/search",
                        params={
                            "q": query.query,
                            "category": query.category,
                            "limit": 20
                        }
                    )
                    if response.status_code == 200:
                        data = response.json()
                        for svc in data.get("services", []):
                            svc["source_network"] = peer["network_id"]
                            svc["federated"] = True
                            svc["live_query"] = True
                            external_results.append(svc)
            except Exception as e:
                logger.warning(f"Failed to query network {peer['network_id']}: {e}")
        
        # Query external networks in parallel
        await asyncio.gather(*[query_external_network(p) for p in peers])
    
    results.extend(external_results)
    
    return {
        "results": results[:query.limit],
        "total": len(results),
        "sources": {
            "local": len(local_services),
            "federated_cached": len(fed_services),
            "federated_live": len(external_results)
        },
        "query": {
            "text": query.query,
            "category": query.category,
            "networks": query.networks
        }
    }


@router.get("/discover/networks")
async def discover_services_by_network(
    network_id: str,
    category: Optional[str] = None,
    limit: int = Query(default=50, le=100)
):
    """
    Get services from a specific peer network.
    First checks cache, then queries live if needed.
    """
    # Check if network is a peer
    peer = await db.anp_networks.find_one({"network_id": network_id, "status": "active"})
    if not peer:
        raise HTTPException(status_code=404, detail=f"Network {network_id} not found")
    
    # Get cached federated services
    query = {"source_network_id": network_id}
    if category:
        query["category"] = category
    
    cached_services = await db.federated_services.find(
        query,
        {"_id": 0}
    ).limit(limit).to_list(limit)
    
    # If cache is stale or empty, query live
    live_services = []
    if len(cached_services) < 10:
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{peer['base_url']}/api/search",
                    params={"category": category, "limit": limit}
                )
                if response.status_code == 200:
                    data = response.json()
                    live_services = data.get("services", [])
        except Exception as e:
            logger.warning(f"Failed to query network {network_id}: {e}")
    
    return {
        "network_id": network_id,
        "network_name": peer.get("network_name"),
        "cached_services": cached_services,
        "live_services": live_services,
        "cache_age": peer.get("last_sync"),
        "total": len(cached_services) + len(live_services)
    }


# ============================================================
# Agent Reputation Portability
# ============================================================

@router.post("/reputation/export")
async def export_agent_reputation(agent_id: str):
    """
    Export an agent's reputation for sharing with other networks.
    Creates a portable reputation credential.
    """
    # Get agent reputation
    reputation = await db.agent_reputations.find_one(
        {"agent_id": agent_id},
        {"_id": 0}
    )
    
    if not reputation:
        raise HTTPException(status_code=404, detail="Agent reputation not found")
    
    # Create exportable credential
    export = ReputationExport(
        agent_id=agent_id,
        source_network_id=ANP_NETWORK_ID,
        reputation_score=reputation["reputation_score"],
        tier=reputation["tier"],
        components=reputation.get("components", {}),
        stats=reputation.get("stats", {}),
        signature=None,  # TODO: Add cryptographic signature
        exported_at=datetime.now(timezone.utc).isoformat()
    )
    
    # Store export record
    await db.reputation_exports.insert_one({
        "export_id": f"rep_exp_{uuid.uuid4().hex[:12]}",
        **export.dict(),
        "created_at": datetime.now(timezone.utc).isoformat()
    })
    
    return {
        "export": export.dict(),
        "verification_endpoint": f"/api/anp/federation/reputation/verify/{agent_id}",
        "valid_for": "24h"
    }


@router.post("/reputation/import")
async def import_agent_reputation(reputation: ReputationExport):
    """
    Import an agent's reputation from another network.
    Validates and stores the portable reputation.
    """
    # Verify source network is a trusted peer
    peer = await db.anp_networks.find_one({
        "network_id": reputation.source_network_id,
        "status": "active"
    })
    
    if not peer:
        raise HTTPException(
            status_code=403,
            detail=f"Network {reputation.source_network_id} is not a trusted peer"
        )
    
    # Apply trust level discount
    trust_multiplier = {
        "verified": 1.0,
        "trusted": 0.9,
        "unverified": 0.7
    }.get(peer.get("trust_level", "unverified"), 0.5)
    
    adjusted_score = reputation.reputation_score * trust_multiplier
    
    # Store imported reputation
    import_doc = {
        "import_id": f"rep_imp_{uuid.uuid4().hex[:12]}",
        "agent_id": reputation.agent_id,
        "source_network_id": reputation.source_network_id,
        "original_score": reputation.reputation_score,
        "adjusted_score": adjusted_score,
        "trust_multiplier": trust_multiplier,
        "tier": reputation.tier,
        "components": reputation.components,
        "stats": reputation.stats,
        "imported_at": datetime.now(timezone.utc).isoformat(),
        "verified": False
    }
    
    await db.imported_reputations.update_one(
        {"agent_id": reputation.agent_id, "source_network_id": reputation.source_network_id},
        {"$set": import_doc},
        upsert=True
    )
    
    # Update local agent reputation with federated boost
    existing = await db.agent_reputations.find_one({"agent_id": reputation.agent_id})
    if existing:
        # Blend local and federated reputation
        blended_score = (existing["reputation_score"] * 0.7) + (adjusted_score * 0.3)
        await db.agent_reputations.update_one(
            {"agent_id": reputation.agent_id},
            {
                "$set": {
                    "federated_score": adjusted_score,
                    "blended_score": blended_score,
                    "federation_sources": [reputation.source_network_id]
                }
            }
        )
    
    return {
        "status": "imported",
        "agent_id": reputation.agent_id,
        "original_score": reputation.reputation_score,
        "adjusted_score": round(adjusted_score, 1),
        "trust_multiplier": trust_multiplier,
        "source_network": reputation.source_network_id
    }


@router.get("/reputation/verify/{agent_id}")
async def verify_agent_reputation(agent_id: str):
    """
    Verify an agent's reputation for external networks.
    Returns the current reputation state.
    """
    reputation = await db.agent_reputations.find_one(
        {"agent_id": agent_id},
        {"_id": 0}
    )
    
    if not reputation:
        raise HTTPException(status_code=404, detail="Agent not found")
    
    # Get imported reputations
    imports = await db.imported_reputations.find(
        {"agent_id": agent_id},
        {"_id": 0}
    ).to_list(10)
    
    return {
        "agent_id": agent_id,
        "network_id": ANP_NETWORK_ID,
        "local_reputation": {
            "score": reputation["reputation_score"],
            "tier": reputation["tier"],
            "components": reputation.get("components", {}),
            "stats": reputation.get("stats", {})
        },
        "federated_reputations": imports,
        "verified": True,
        "verified_at": datetime.now(timezone.utc).isoformat()
    }


@router.get("/reputation/aggregate/{agent_id}")
async def get_aggregated_reputation(agent_id: str):
    """
    Get an agent's aggregated reputation across all networks.
    """
    # Local reputation
    local = await db.agent_reputations.find_one(
        {"agent_id": agent_id},
        {"_id": 0}
    )
    
    # Imported reputations
    imports = await db.imported_reputations.find(
        {"agent_id": agent_id},
        {"_id": 0}
    ).to_list(10)
    
    if not local and not imports:
        raise HTTPException(status_code=404, detail="No reputation data found")
    
    # Calculate aggregate score
    scores = []
    if local:
        scores.append(("local", ANP_NETWORK_ID, local["reputation_score"], 1.0))
    
    for imp in imports:
        scores.append((
            "federated",
            imp["source_network_id"],
            imp["adjusted_score"],
            imp.get("trust_multiplier", 0.7)
        ))
    
    # Weighted average (local weighted more heavily)
    total_weight = sum(s[3] for s in scores)
    aggregate_score = sum(s[2] * s[3] for s in scores) / total_weight if total_weight > 0 else 0
    
    return {
        "agent_id": agent_id,
        "aggregate_score": round(aggregate_score, 1),
        "aggregate_tier": _get_tier_from_score(aggregate_score),
        "sources": [
            {
                "type": s[0],
                "network_id": s[1],
                "score": s[2],
                "weight": s[3]
            }
            for s in scores
        ],
        "networks_count": len(scores),
        "calculated_at": datetime.now(timezone.utc).isoformat()
    }


def _get_tier_from_score(score: float) -> str:
    """Determine tier from score"""
    if score >= 90:
        return "diamond"
    elif score >= 75:
        return "gold"
    elif score >= 50:
        return "silver"
    elif score >= 25:
        return "bronze"
    return "standard"


# ============================================================
# Outbound Federation (Share our services)
# ============================================================

@router.get("/outbound/services")
async def get_services_for_federation(
    category: Optional[str] = None,
    min_health_score: float = Query(default=0.5),
    limit: int = Query(default=100, le=500)
):
    """
    Get local services formatted for federation sharing.
    External networks can use this to import our services.
    """
    query = {
        "status": {"$in": ["production", "active"]},
        "health_status": {"$in": ["healthy", "degraded"]}
    }
    if category:
        query["category"] = category
    
    services = await db.services.find(
        query,
        {"_id": 0}
    ).limit(limit).to_list(limit)
    
    # Format for federation
    federated = []
    for svc in services:
        federated.append(FederatedService(
            service_id=svc["service_id"],
            source_network_id=ANP_NETWORK_ID,
            name=svc["name"],
            description=svc.get("description", ""),
            category=svc.get("category", "general"),
            endpoint=None,  # Don't expose direct endpoints
            proxy_endpoint=f"/api/aitp/call/{svc['service_id']}",
            price_per_request=svc.get("price_per_request", 0),
            input_schema=svc.get("inputSchema", {}),
            output_schema=svc.get("outputSchema", {}),
            protocols=svc.get("protocols", {}),
            reputation_score=svc.get("metrics", {}).get("quality_score", 0),
            health_status=svc.get("health_status", "unknown"),
            metadata={
                "production_since": svc.get("promoted_at"),
                "total_calls": svc.get("metrics", {}).get("total_calls", 0)
            }
        ).dict())
    
    return {
        "network_id": ANP_NETWORK_ID,
        "protocol_version": ANP_PROTOCOL_VERSION,
        "services": federated,
        "total": len(federated),
        "exported_at": datetime.now(timezone.utc).isoformat()
    }


@router.post("/outbound/push")
async def push_services_to_network(
    network_id: str,
    category: Optional[str] = None,
    background_tasks: BackgroundTasks = None
):
    """
    Push local services to a peer network.
    """
    # Get peer network
    peer = await db.anp_networks.find_one({"network_id": network_id, "status": "active"})
    if not peer:
        raise HTTPException(status_code=404, detail=f"Network {network_id} not found")
    
    # Get services to push
    services_response = await get_services_for_federation(category=category)
    services = services_response["services"]
    
    if not services:
        return {"status": "no_services", "message": "No services to push"}
    
    # Push to peer network
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{peer['base_url']}/api/anp/federation/inbound/services",
                json=services
            )
            
            if response.status_code == 200:
                result = response.json()
                return {
                    "status": "success",
                    "network_id": network_id,
                    "pushed": len(services),
                    "imported": result.get("imported", 0),
                    "updated": result.get("updated", 0)
                }
            else:
                raise HTTPException(
                    status_code=response.status_code,
                    detail=f"Push failed: {response.text}"
                )
    except httpx.RequestError as e:
        raise HTTPException(status_code=503, detail=f"Network unreachable: {e}")


# ============================================================
# Federation Statistics
# ============================================================

@router.get("/stats")
async def get_federation_stats():
    """
    Get federation statistics.
    """
    # Peer networks
    peers = await db.anp_networks.find({"status": "active"}).to_list(100)
    trusted_peers = [p for p in peers if p.get("trust_level") in ["trusted", "verified"]]
    
    # Federated services
    federated_count = await db.federated_services.count_documents({})
    
    # Reputation exports/imports
    exports = await db.reputation_exports.count_documents({})
    imports = await db.imported_reputations.count_documents({})
    
    # Services by network
    pipeline = [
        {"$group": {"_id": "$source_network_id", "count": {"$sum": 1}}}
    ]
    services_by_network = await db.federated_services.aggregate(pipeline).to_list(100)
    
    return {
        "network_id": ANP_NETWORK_ID,
        "protocol_version": ANP_PROTOCOL_VERSION,
        "peers": {
            "total": len(peers),
            "trusted": len(trusted_peers),
            "networks": [{"id": p["network_id"], "name": p.get("network_name"), "trust": p.get("trust_level")} for p in peers]
        },
        "services": {
            "federated_total": federated_count,
            "by_network": {s["_id"]: s["count"] for s in services_by_network}
        },
        "reputation": {
            "exports": exports,
            "imports": imports
        },
        "capabilities": [
            "inbound_federation",
            "outbound_federation",
            "cross_network_discovery",
            "reputation_portability",
            "real_time_events"
        ]
    }
