from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from typing import List, Dict, Any

from db.database import get_db
from services.graph_service import GraphAnalyticsService
from services.ml_service import MLService
from ml.graph_analytics import TransactionNetworkAnalyzer
from schemas.analytics_schemas import NetworkAnalysisRequest, MuleNetworkResponse

router = APIRouter()
graph_service = GraphAnalyticsService()
ml_service = MLService()

@router.post("/network/build")
async def build_transaction_network(
    background_tasks: BackgroundTasks,
    days_back: int = 30,
    db: Session = Depends(get_db)
):
    """Build transaction network graph from recent data"""
    
    try:
        # Run network building in background
        background_tasks.add_task(
            graph_service.build_network_from_db,
            db, days_back
        )
        
        return {
            "status": "initiated",
            "message": f"Building network from last {days_back} days of data",
            "note": "This process runs in the background"
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Network building failed: {str(e)}")

@router.get("/network/statistics")
async def get_network_statistics():
    """Get current network statistics"""
    
    try:
        stats = graph_service.get_network_stats()
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get network stats: {str(e)}")

@router.get("/network/visualization")
async def get_network_visualization(
    max_nodes: int = 50,
    center_account: str = None
):
    """Get network visualization HTML"""
    
    try:
        if center_account:
            html_content = graph_service.generate_subnetwork_visualization(center_account, max_nodes)
        else:
            html_content = graph_service.generate_full_network_visualization(max_nodes)
        
        return {"visualization_html": html_content}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Visualization generation failed: {str(e)}")

@router.post("/mule-detection/scan")
async def scan_for_mule_networks(
    background_tasks: BackgroundTasks,
    min_network_size: int = 3,
    db: Session = Depends(get_db)
):
    """Scan for potential mule networks"""
    
    try:
        # Run mule detection in background
        background_tasks.add_task(
            graph_service.detect_and_store_mule_networks,
            db, min_network_size
        )
        
        return {
            "status": "initiated",
            "message": "Mule network detection started",
            "min_network_size": min_network_size
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Mule detection failed: {str(e)}")

@router.get("/mule-detection/results")
async def get_mule_detection_results(
    min_risk_score: float = 0.5,
    db: Session = Depends(get_db)
):
    """Get mule detection results"""
    
    try:
        results = await graph_service.get_mule_detection_results(db, min_risk_score)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get mule detection results: {str(e)}")

@router.get("/account/{account_number}/analysis")
async def analyze_account_network(
    account_number: str,
    max_hops: int = 2,
    db: Session = Depends(get_db)
):
    """Analyze network around a specific account"""
    
    try:
        analysis = await graph_service.analyze_account_network(db, account_number, max_hops)
        return analysis
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Account network analysis failed: {str(e)}")

@router.post("/money-flow/trace")
async def trace_money_flow(
    source_accounts: List[str],
    destination_accounts: List[str],
    max_hops: int = 5,
    db: Session = Depends(get_db)
):
    """Trace money flow paths between accounts"""
    
    try:
        paths = await graph_service.trace_money_flow_paths(
            db, source_accounts, destination_accounts, max_hops
        )
        return {
            "source_accounts": source_accounts,
            "destination_accounts": destination_accounts,
            "max_hops": max_hops,
            "paths_found": len(paths),
            "paths": paths
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Money flow tracing failed: {str(e)}")

@router.get("/centrality/top-accounts")
async def get_top_central_accounts(
    metric: str = "betweenness",  # betweenness, closeness, eigenvector, pagerank
    limit: int = 20
):
    """Get top accounts by centrality measures"""
    
    try:
        if metric not in ["betweenness", "closeness", "eigenvector", "pagerank"]:
            raise HTTPException(status_code=400, detail="Invalid centrality metric")
        
        top_accounts = graph_service.get_top_central_accounts(metric, limit)
        return {
            "metric": metric,
            "limit": limit,
            "accounts": top_accounts
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Centrality analysis failed: {str(e)}")

@router.post("/anomaly-detection/run")
async def run_network_anomaly_detection(
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """Run network-based anomaly detection"""
    
    try:
        background_tasks.add_task(
            graph_service.run_network_anomaly_detection,
            db
        )
        
        return {
            "status": "initiated",
            "message": "Network anomaly detection started"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Anomaly detection failed: {str(e)}")

@router.get("/cluster-analysis")
async def perform_cluster_analysis(
    algorithm: str = "louvain",  # louvain, leiden, spectral
    min_cluster_size: int = 3
):
    """Perform community/cluster analysis on the transaction network"""
    
    try:
        clusters = await graph_service.perform_cluster_analysis(algorithm, min_cluster_size)
        return {
            "algorithm": algorithm,
            "min_cluster_size": min_cluster_size,
            "clusters_found": len(clusters),
            "clusters": clusters
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Cluster analysis failed: {str(e)}")