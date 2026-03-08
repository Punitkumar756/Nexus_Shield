"""Analytics Router v2.0 – network analysis, community detection, layering, temporal snapshots."""

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional
from pydantic import BaseModel

from db.database import get_db
from ml.graph_analytics import TransactionNetworkAnalyzer

router = APIRouter()

# Shared analyzer instance (stateful – holds the graph)
_analyzer = TransactionNetworkAnalyzer()


# ── Pydantic request models ──────────────────────────────────────────────

class TransactionEdge(BaseModel):
    from_account: str
    to_account: str
    amount: float
    timestamp: str = ""
    transaction_type: str = "TRANSFER"


class BuildNetworkRequest(BaseModel):
    transactions: List[TransactionEdge]


class MoneyFlowRequest(BaseModel):
    source_accounts: List[str]
    destination_accounts: List[str]
    max_hops: int = 5


# ── Network lifecycle ────────────────────────────────────────────────────

@router.post("/network/build")
async def build_transaction_network(payload: BuildNetworkRequest):
    """Build transaction network graph from a list of transaction edges."""
    try:
        txn_dicts = [t.dict() for t in payload.transactions]
        _analyzer.build_network(txn_dicts)
        stats = _analyzer.get_network_stats()
        return {"status": "success", "message": "Network built", "stats": stats}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Network building failed: {str(e)}")


@router.get("/network/statistics")
async def get_network_statistics():
    """Get current network statistics."""
    try:
        return _analyzer.get_network_stats()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/network/export")
async def export_network():
    """Export graph as nodes + edges JSON for frontend rendering."""
    try:
        return _analyzer.export_graph_data()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Mule / risk detection ────────────────────────────────────────────────

@router.get("/mule-detection/scan")
async def scan_for_mule_accounts(
    min_risk: float = Query(0.5, ge=0.0, le=1.0, description="Minimum composite risk score"),
    limit: int = Query(50, ge=1, le=500),
):
    """Identify accounts with highest mule-risk composite scores."""
    try:
        all_scores = _analyzer.identify_mule_accounts()
        flagged = [s for s in all_scores if s.get("composite_risk", 0) >= min_risk]
        flagged.sort(key=lambda x: x["composite_risk"], reverse=True)
        return {
            "status": "success",
            "total_scanned": len(all_scores),
            "flagged": len(flagged),
            "results": flagged[:limit],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/account/{account_number}/analysis")
async def analyze_account_network(account_number: str, max_hops: int = 2):
    """Analyse the ego network around a specific account."""
    try:
        if account_number not in _analyzer.graph:
            raise HTTPException(status_code=404, detail="Account not found in graph")
        risk = _analyzer.identify_mule_accounts()
        account_risk = next((r for r in risk if r["account"] == account_number), None)
        neighbors = list(_analyzer.graph.predecessors(account_number)) + list(
            _analyzer.graph.successors(account_number)
        )
        return {
            "account": account_number,
            "risk_profile": account_risk,
            "neighbor_count": len(set(neighbors)),
            "neighbors": list(set(neighbors))[:100],
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Centrality ────────────────────────────────────────────────────────────

@router.get("/centrality/top-accounts")
async def get_top_central_accounts(
    metric: str = Query("betweenness", regex="^(betweenness|pagerank|katz|in_degree|out_degree)$"),
    limit: int = Query(20, ge=1, le=200),
):
    """Get top accounts ranked by a centrality metric."""
    try:
        top = _analyzer.get_top_accounts(metric=metric, limit=limit)
        return {"metric": metric, "limit": limit, "accounts": top}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Community detection ───────────────────────────────────────────────────

@router.get("/community-detection")
async def detect_communities(
    algorithm: str = Query("louvain", regex="^(louvain|label_propagation)$"),
    min_size: int = Query(2, ge=1),
):
    """Run community detection on the transaction graph."""
    try:
        communities = _analyzer.detect_communities(algorithm=algorithm)
        # Filter by min size
        filtered = {
            cid: members for cid, members in communities.items() if len(members) >= min_size
        }
        return {
            "algorithm": algorithm,
            "total_communities": len(communities),
            "filtered_communities": len(filtered),
            "communities": {
                str(cid): {"size": len(m), "members": m} for cid, m in filtered.items()
            },
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Layering detection ────────────────────────────────────────────────────

@router.get("/layering-detection")
async def detect_layering(
    max_depth: int = Query(6, ge=2, le=20),
    min_accounts: int = Query(3, ge=2),
):
    """Detect layering patterns – long transaction chains used to obscure fund origins."""
    try:
        patterns = _analyzer.detect_layering_patterns(max_depth=max_depth)
        filtered = [p for p in patterns if len(p.get("chain", [])) >= min_accounts]
        return {
            "status": "success",
            "total_patterns": len(patterns),
            "filtered": len(filtered),
            "patterns": filtered,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Temporal snapshots ────────────────────────────────────────────────────

@router.get("/temporal-snapshots")
async def get_temporal_snapshots(
    window_hours: int = Query(24, ge=1, le=720),
):
    """Build temporal graph snapshots to observe network evolution over time."""
    try:
        snapshots = _analyzer.build_temporal_snapshots(window_hours=window_hours)
        summaries = []
        for snap in snapshots:
            summaries.append({
                "start": snap["start"],
                "end": snap["end"],
                "nodes": snap["graph"].number_of_nodes(),
                "edges": snap["graph"].number_of_edges(),
            })
        return {"window_hours": window_hours, "snapshots": summaries}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Money-flow tracing ───────────────────────────────────────────────────

@router.post("/money-flow/trace")
async def trace_money_flow(payload: MoneyFlowRequest):
    """Trace shortest paths between source and destination accounts."""
    import networkx as nx

    try:
        paths_found: list = []
        for src in payload.source_accounts:
            for dst in payload.destination_accounts:
                try:
                    for path in nx.all_simple_paths(
                        _analyzer.graph, src, dst, cutoff=payload.max_hops
                    ):
                        paths_found.append({"from": src, "to": dst, "path": path, "hops": len(path) - 1})
                except (nx.NetworkXError, nx.NodeNotFound):
                    continue
        return {
            "source_accounts": payload.source_accounts,
            "destination_accounts": payload.destination_accounts,
            "max_hops": payload.max_hops,
            "paths_found": len(paths_found),
            "paths": paths_found[:200],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))