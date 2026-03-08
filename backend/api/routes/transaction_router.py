"""Transaction Router v2.0 – CRUD, filtering, risk analysis, bulk import."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, func
from typing import List, Optional
from datetime import datetime, timedelta
from pydantic import BaseModel, Field

from db.database import get_db
from models.transaction import Transaction
from models.account import Account
from services.ml_service import ml_service

router = APIRouter()


# ── Pydantic schemas (self-contained) ────────────────────────────────────

class TransactionCreate(BaseModel):
    transaction_id: str
    from_account_id: Optional[int] = None
    to_account_id: Optional[int] = None
    amount: float
    currency: str = "USD"
    transaction_type: str = "TRANSFER"
    description: str = ""
    reference_number: str = ""
    timestamp: Optional[datetime] = None


class TransactionOut(BaseModel):
    id: int
    transaction_id: str
    amount: float
    currency: str
    transaction_type: str
    risk_score: Optional[float] = None
    is_suspicious: bool = False
    timestamp: Optional[datetime] = None

    class Config:
        from_attributes = True


# ── Endpoints ─────────────────────────────────────────────────────────────

@router.post("/")
async def create_transaction(payload: TransactionCreate, db: Session = Depends(get_db)):
    """Create a new transaction and auto-score its risk."""
    try:
        txn = Transaction(**payload.dict())
        if txn.timestamp is None:
            txn.timestamp = datetime.utcnow()

        # Auto-score via ML if model is loaded
        if ml_service.is_loaded:
            pred = ml_service.predict_transaction({
                "account_id": str(payload.from_account_id or ""),
                "amount": payload.amount,
                "transaction_type": payload.transaction_type,
                "timestamp": (payload.timestamp or datetime.utcnow()).isoformat(),
            })
            txn.risk_score = pred.get("fraud_probability", 0.0)
            txn.is_suspicious = pred.get("is_fraudulent", False)

        db.add(txn)
        db.commit()
        db.refresh(txn)
        return {"status": "created", "transaction": _txn_dict(txn)}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/")
async def list_transactions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    sort_by: str = Query("timestamp", regex="^(timestamp|amount|risk_score)$"),
    order: str = Query("desc", regex="^(asc|desc)$"),
    min_amount: Optional[float] = None,
    max_amount: Optional[float] = None,
    min_risk: Optional[float] = None,
    transaction_type: Optional[str] = None,
    date_from: Optional[datetime] = None,
    date_to: Optional[datetime] = None,
    db: Session = Depends(get_db),
):
    """List transactions with rich filtering, sorting and pagination."""
    q = db.query(Transaction)

    if min_amount is not None:
        q = q.filter(Transaction.amount >= min_amount)
    if max_amount is not None:
        q = q.filter(Transaction.amount <= max_amount)
    if min_risk is not None:
        q = q.filter(Transaction.risk_score >= min_risk)
    if transaction_type:
        q = q.filter(Transaction.transaction_type == transaction_type.upper())
    if date_from:
        q = q.filter(Transaction.timestamp >= date_from)
    if date_to:
        q = q.filter(Transaction.timestamp <= date_to)

    total = q.count()

    col = getattr(Transaction, sort_by, Transaction.timestamp)
    q = q.order_by(col.desc() if order == "desc" else col.asc())

    transactions = q.offset(skip).limit(limit).all()
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "transactions": [_txn_dict(t) for t in transactions],
    }


@router.get("/suspicious/recent")
async def get_recent_suspicious(
    hours: int = Query(24, ge=1, le=168),
    min_risk_score: float = Query(0.7, ge=0.0, le=1.0),
    limit: int = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    """Get recent suspicious transactions ordered by risk."""
    start_time = datetime.utcnow() - timedelta(hours=hours)
    txns = (
        db.query(Transaction)
        .filter(Transaction.timestamp >= start_time, Transaction.risk_score >= min_risk_score)
        .order_by(Transaction.risk_score.desc())
        .limit(limit)
        .all()
    )
    return {
        "time_range": f"Last {hours} hours",
        "min_risk_score": min_risk_score,
        "count": len(txns),
        "transactions": [_txn_dict(t) for t in txns],
    }


@router.get("/stats")
async def transaction_stats(
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
):
    """Aggregate statistics for recent transactions."""
    start = datetime.utcnow() - timedelta(days=days)
    q = db.query(
        func.count(Transaction.id).label("total"),
        func.sum(Transaction.amount).label("total_amount"),
        func.avg(Transaction.amount).label("avg_amount"),
        func.max(Transaction.amount).label("max_amount"),
        func.avg(Transaction.risk_score).label("avg_risk"),
        func.sum(func.cast(Transaction.is_suspicious, type_=db.bind.dialect.name != 'sqlite' and None)).label("suspicious_count"),
    ).filter(Transaction.timestamp >= start)

    row = q.first()
    return {
        "days": days,
        "total_transactions": row.total or 0,
        "total_amount": float(row.total_amount or 0),
        "avg_amount": float(row.avg_amount or 0),
        "max_amount": float(row.max_amount or 0),
        "avg_risk_score": float(row.avg_risk or 0),
    }


@router.get("/{transaction_id}")
async def get_transaction(transaction_id: int, db: Session = Depends(get_db)):
    """Get a specific transaction by primary key."""
    txn = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return _txn_dict(txn)


@router.get("/account/{account_number}")
async def get_account_transactions(
    account_number: str,
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db),
):
    """Get transactions for a specific account."""
    account = db.query(Account).filter(Account.account_number == account_number).first()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")

    start_date = datetime.utcnow() - timedelta(days=days)
    txns = (
        db.query(Transaction)
        .filter(
            or_(Transaction.from_account_id == account.id, Transaction.to_account_id == account.id),
            Transaction.timestamp >= start_date,
        )
        .order_by(Transaction.timestamp.desc())
        .all()
    )
    return {
        "account_number": account_number,
        "transaction_count": len(txns),
        "date_range": f"Last {days} days",
        "transactions": [_txn_dict(t) for t in txns],
    }


@router.post("/analyze/{transaction_id}")
async def analyze_transaction(transaction_id: int, db: Session = Depends(get_db)):
    """Run ML risk analysis on an existing transaction."""
    txn = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    if not ml_service.is_loaded:
        raise HTTPException(status_code=400, detail="ML model not loaded")

    pred = ml_service.predict_transaction({
        "account_id": str(txn.from_account_id or ""),
        "amount": float(txn.amount),
        "transaction_type": txn.transaction_type or "TRANSFER",
        "timestamp": txn.timestamp.isoformat() if txn.timestamp else "",
    })

    txn.risk_score = pred.get("fraud_probability", txn.risk_score)
    txn.is_suspicious = pred.get("is_fraudulent", txn.is_suspicious)
    db.commit()

    return {"status": "analyzed", "transaction_id": transaction_id, "prediction": pred}


@router.post("/bulk-import")
async def bulk_import_transactions(transactions: List[TransactionCreate], db: Session = Depends(get_db)):
    """Bulk import transactions (max 5000)."""
    if len(transactions) > 5000:
        raise HTTPException(status_code=400, detail="Maximum 5000 transactions per batch")
    try:
        objs = [Transaction(**t.dict()) for t in transactions]
        db.add_all(objs)
        db.commit()
        return {"status": "success", "imported_count": len(objs)}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=400, detail=f"Bulk import failed: {str(e)}")


# ── Helper ────────────────────────────────────────────────────────────────

def _txn_dict(t: Transaction) -> dict:
    """Serialize a Transaction ORM object to dict."""
    return {
        "id": t.id,
        "transaction_id": t.transaction_id,
        "from_account_id": t.from_account_id,
        "to_account_id": t.to_account_id,
        "amount": float(t.amount) if t.amount else 0,
        "currency": t.currency,
        "transaction_type": t.transaction_type,
        "description": t.description,
        "reference_number": t.reference_number,
        "risk_score": float(t.risk_score) if t.risk_score else None,
        "is_suspicious": bool(t.is_suspicious),
        "timestamp": t.timestamp.isoformat() if t.timestamp else None,
    }