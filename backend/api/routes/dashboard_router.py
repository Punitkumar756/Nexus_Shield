from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session
from typing import List, Dict, Any
import json
from datetime import datetime, timedelta

from db.database import get_db
from services.dashboard_service import DashboardService
from services.websocket_manager import WebSocketManager

router = APIRouter()
dashboard_service = DashboardService()
websocket_manager = WebSocketManager()

@router.get("/summary")
async def get_dashboard_summary(
    db: Session = Depends(get_db)
):
    """Get high-level dashboard summary metrics"""
    
    try:
        summary = await dashboard_service.get_dashboard_summary(db)
        return summary
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Dashboard summary failed: {str(e)}")

@router.get("/alerts/recent")
async def get_recent_alerts(
    hours: int = 24,
    severity: str = None,
    db: Session = Depends(get_db)
):
    """Get recent alerts"""
    
    try:
        alerts = await dashboard_service.get_recent_alerts(db, hours, severity)
        return alerts
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get recent alerts: {str(e)}")

@router.get("/metrics/real-time")
async def get_real_time_metrics(
    db: Session = Depends(get_db)
):
    """Get real-time system metrics"""
    
    try:
        metrics = await dashboard_service.get_real_time_metrics(db)
        return metrics
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get real-time metrics: {str(e)}")

@router.get("/charts/transaction-volume")
async def get_transaction_volume_chart(
    days: int = 7,
    db: Session = Depends(get_db)
):
    """Get transaction volume chart data"""
    
    try:
        chart_data = await dashboard_service.get_transaction_volume_chart(db, days)
        return chart_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Chart data generation failed: {str(e)}")

@router.get("/charts/risk-distribution")
async def get_risk_distribution_chart(
    db: Session = Depends(get_db)
):
    """Get risk score distribution chart data"""
    
    try:
        chart_data = await dashboard_service.get_risk_distribution_chart(db)
        return chart_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Risk distribution chart failed: {str(e)}")

@router.get("/charts/mule-detection-trends")
async def get_mule_detection_trends(
    days: int = 30,
    db: Session = Depends(get_db)
):
    """Get mule detection trends over time"""
    
    try:
        trends = await dashboard_service.get_mule_detection_trends(db, days)
        return trends
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Mule detection trends failed: {str(e)}")

@router.get("/top-risk-accounts")
async def get_top_risk_accounts(
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """Get top risk accounts"""
    
    try:
        accounts = await dashboard_service.get_top_risk_accounts(db, limit)
        return accounts
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Top risk accounts query failed: {str(e)}")

@router.get("/network-health")
async def get_network_health_status():
    """Get network analysis health status"""
    
    try:
        health = dashboard_service.get_network_health_status()
        return health
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Network health check failed: {str(e)}")

@router.get("/model-performance")
async def get_model_performance_metrics():
    """Get ML model performance dashboard"""
    
    try:
        performance = dashboard_service.get_model_performance_metrics()
        return performance
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Model performance metrics failed: {str(e)}")

@router.get("/system-status")
async def get_system_status():
    """Get overall system health status"""
    
    try:
        status = dashboard_service.get_system_status()
        return status
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"System status check failed: {str(e)}")

@router.post("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: int,
    db: Session = Depends(get_db)
):
    """Acknowledge an alert"""
    
    try:
        result = await dashboard_service.acknowledge_alert(db, alert_id)
        
        # Notify connected clients via WebSocket
        await websocket_manager.broadcast({
            "type": "alert_acknowledged",
            "alert_id": alert_id,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Alert acknowledgment failed: {str(e)}")

@router.post("/alerts/{alert_id}/resolve")
async def resolve_alert(
    alert_id: int,
    resolution_notes: str,
    db: Session = Depends(get_db)
):
    """Resolve an alert with notes"""
    
    try:
        result = await dashboard_service.resolve_alert(db, alert_id, resolution_notes)
        
        # Notify connected clients via WebSocket
        await websocket_manager.broadcast({
            "type": "alert_resolved",
            "alert_id": alert_id,
            "resolution_notes": resolution_notes,
            "timestamp": datetime.utcnow().isoformat()
        })
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Alert resolution failed: {str(e)}")

@router.get("/export/alerts")
async def export_alerts(
    days: int = 7,
    format: str = "csv",
    db: Session = Depends(get_db)
):
    """Export alerts data"""
    
    try:
        if format not in ["csv", "json", "xlsx"]:
            raise HTTPException(status_code=400, detail="Invalid export format")
        
        export_data = await dashboard_service.export_alerts_data(db, days, format)
        return export_data
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Data export failed: {str(e)}")

@router.get("/search")
async def search_dashboard(
    query: str,
    search_type: str = "all",  # all, accounts, transactions, alerts
    db: Session = Depends(get_db)
):
    """Search across dashboard entities"""
    
    try:
        results = await dashboard_service.search_entities(db, query, search_type)
        return results
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")