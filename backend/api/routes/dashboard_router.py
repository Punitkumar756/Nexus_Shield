"""Dashboard Router v2.0 – summary, alerts, charts, system status, WebSocket stats."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func, case, and_
from typing import List, Optional
from datetime import datetime, timedelta

from db.database import get_db
from models.transaction import Transaction
from models.account import Account
from models.alert import Alert
from services.ml_service import ml_service
from services.websocket_manager import manager as ws_manager

router = APIRouter()


# ── Summary ───────────────────────────────────────────────────────────────

@router.get("/summary")
async def get_dashboard_summary(db: Session = Depends(get_db)):
    """High-level dashboard summary metrics."""
    try:
        now = datetime.utcnow()
        day_ago = now - timedelta(days=1)
        week_ago = now - timedelta(days=7)

        total_txns = db.query(func.count(Transaction.id)).scalar() or 0
        txns_24h = db.query(func.count(Transaction.id)).filter(Transaction.timestamp >= day_ago).scalar() or 0
        suspicious_24h = (
            db.query(func.count(Transaction.id))
            .filter(Transaction.timestamp >= day_ago, Transaction.is_suspicious == True)
            .scalar() or 0
        )
        total_accounts = db.query(func.count(Account.id)).scalar() or 0
        flagged_accounts = db.query(func.count(Account.id)).filter(Account.is_flagged == True).scalar() or 0
        active_alerts = db.query(func.count(Alert.id)).filter(Alert.status == "active").scalar() or 0

        return {
            "total_transactions": total_txns,
            "transactions_24h": txns_24h,
            "suspicious_24h": suspicious_24h,
            "total_accounts": total_accounts,
            "flagged_accounts": flagged_accounts,
            "active_alerts": active_alerts,
            "model_loaded": ml_service.is_loaded,
            "ws_connections": ws_manager.connection_count,
            "timestamp": now.isoformat(),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Alerts ────────────────────────────────────────────────────────────────

@router.get("/alerts/recent")
async def get_recent_alerts(
    hours: int = Query(24, ge=1, le=720),
    severity: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Get recent alerts with optional severity / status filter."""
    try:
        start = datetime.utcnow() - timedelta(hours=hours)
        q = db.query(Alert).filter(Alert.created_at >= start)
        if severity:
            q = q.filter(Alert.severity == severity.upper())
        if status:
            q = q.filter(Alert.status == status.lower())
        alerts = q.order_by(Alert.created_at.desc()).limit(limit).all()
        return {"count": len(alerts), "alerts": [_alert_dict(a) for a in alerts]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(alert_id: int, db: Session = Depends(get_db)):
    """Acknowledge an alert."""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.status = "acknowledged"
    alert.acknowledged_at = datetime.utcnow()
    db.commit()

    await ws_manager.broadcast(
        {"type": "alert_acknowledged", "alert_id": alert_id, "timestamp": datetime.utcnow().isoformat()},
        channel="alert",
    )
    return {"status": "acknowledged", "alert_id": alert_id}


@router.post("/alerts/{alert_id}/resolve")
async def resolve_alert(alert_id: int, resolution_notes: str = "", db: Session = Depends(get_db)):
    """Resolve an alert with optional notes."""
    alert = db.query(Alert).filter(Alert.id == alert_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found")
    alert.status = "resolved"
    alert.resolution_notes = resolution_notes
    alert.resolved_at = datetime.utcnow()
    db.commit()

    await ws_manager.broadcast(
        {"type": "alert_resolved", "alert_id": alert_id, "timestamp": datetime.utcnow().isoformat()},
        channel="alert",
    )
    return {"status": "resolved", "alert_id": alert_id}


# ── Charts ────────────────────────────────────────────────────────────────

@router.get("/charts/transaction-volume")
async def get_transaction_volume_chart(
    days: int = Query(7, ge=1, le=90),
    db: Session = Depends(get_db),
):
    """Daily transaction volume for the last N days."""
    try:
        start = datetime.utcnow() - timedelta(days=days)
        rows = (
            db.query(
                func.date(Transaction.timestamp).label("day"),
                func.count(Transaction.id).label("count"),
                func.sum(Transaction.amount).label("volume"),
            )
            .filter(Transaction.timestamp >= start)
            .group_by(func.date(Transaction.timestamp))
            .order_by(func.date(Transaction.timestamp))
            .all()
        )
        return {
            "days": days,
            "labels": [str(r.day) for r in rows],
            "counts": [r.count for r in rows],
            "volumes": [float(r.volume or 0) for r in rows],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/charts/risk-distribution")
async def get_risk_distribution_chart(db: Session = Depends(get_db)):
    """Risk score distribution bucketed into LOW / MEDIUM / HIGH / CRITICAL."""
    try:
        buckets = {
            "LOW": db.query(func.count(Transaction.id)).filter(Transaction.risk_score < 0.25).scalar() or 0,
            "MEDIUM": db.query(func.count(Transaction.id)).filter(
                and_(Transaction.risk_score >= 0.25, Transaction.risk_score < 0.5)
            ).scalar() or 0,
            "HIGH": db.query(func.count(Transaction.id)).filter(
                and_(Transaction.risk_score >= 0.5, Transaction.risk_score < 0.8)
            ).scalar() or 0,
            "CRITICAL": db.query(func.count(Transaction.id)).filter(Transaction.risk_score >= 0.8).scalar() or 0,
        }
        return {"distribution": buckets}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/charts/mule-detection-trends")
async def get_mule_detection_trends(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
):
    """Daily counts of flagged accounts over time."""
    try:
        start = datetime.utcnow() - timedelta(days=days)
        # Simplified – count suspicious transactions per day as proxy
        rows = (
            db.query(
                func.date(Transaction.timestamp).label("day"),
                func.count(Transaction.id).label("flagged"),
            )
            .filter(Transaction.timestamp >= start, Transaction.is_suspicious == True)
            .group_by(func.date(Transaction.timestamp))
            .order_by(func.date(Transaction.timestamp))
            .all()
        )
        return {
            "days": days,
            "labels": [str(r.day) for r in rows],
            "flagged_counts": [r.flagged for r in rows],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── Accounts & risk ──────────────────────────────────────────────────────

@router.get("/top-risk-accounts")
async def get_top_risk_accounts(
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """Top accounts by risk score."""
    try:
        accounts = (
            db.query(Account)
            .filter(Account.risk_score.isnot(None))
            .order_by(Account.risk_score.desc())
            .limit(limit)
            .all()
        )
        return {
            "count": len(accounts),
            "accounts": [_acct_dict(a) for a in accounts],
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ── System / model / WS status ───────────────────────────────────────────

@router.get("/system-status")
async def get_system_status():
    """Overall system health including ML, WS, feature flags."""
    return {
        "status": "operational",
        "model_loaded": ml_service.is_loaded,
        "model_info": ml_service.get_model_status(),
        "websocket": ws_manager.get_stats(),
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/model-performance")
async def get_model_performance():
    """ML model performance metrics."""
    if not ml_service.is_loaded:
        return {"status": "model_not_loaded"}
    return {
        "status": "success",
        "metrics": ml_service.model_info.get("metrics", {}),
        "training_history": ml_service.get_training_history(),
        "prediction_analytics": ml_service.get_prediction_analytics(),
    }


@router.get("/ws-stats")
async def get_ws_stats():
    """WebSocket connection statistics."""
    return ws_manager.get_stats()


# ── Helpers ───────────────────────────────────────────────────────────────

def _alert_dict(a: Alert) -> dict:
    return {
        "id": a.id,
        "alert_id": a.alert_id,
        "alert_type": a.alert_type,
        "severity": a.severity,
        "title": a.title,
        "description": a.description,
        "confidence_score": float(a.confidence_score) if a.confidence_score else None,
        "risk_score": float(a.risk_score) if a.risk_score else None,
        "status": a.status,
        "created_at": a.created_at.isoformat() if a.created_at else None,
    }


def _acct_dict(a: Account) -> dict:
    return {
        "id": a.id,
        "account_number": a.account_number,
        "account_name": a.account_name,
        "risk_score": float(a.risk_score) if a.risk_score else None,
        "is_flagged": bool(a.is_flagged),
        "mule_probability": float(a.mule_probability) if a.mule_probability else None,
        "total_transactions": a.total_transactions,
        "in_degree": a.in_degree,
        "out_degree": a.out_degree,
    }