from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from db.database import get_db
from models.transaction import Transaction
from models.account import Account
from schemas.transaction_schemas import TransactionCreate, TransactionResponse, TransactionFilter
from services.transaction_service import TransactionService

router = APIRouter()
transaction_service = TransactionService()

@router.post("/", response_model=TransactionResponse)
async def create_transaction(
    transaction: TransactionCreate,
    db: Session = Depends(get_db)
):
    """Create a new transaction"""
    try:
        result = await transaction_service.create_transaction(db, transaction)
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/", response_model=List[TransactionResponse])
async def get_transactions(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    """Get paginated list of transactions"""
    transactions = db.query(Transaction).offset(skip).limit(limit).all()
    return transactions

@router.get("/{transaction_id}", response_model=TransactionResponse)
async def get_transaction(
    transaction_id: int,
    db: Session = Depends(get_db)
):
    """Get a specific transaction by ID"""
    transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return transaction

@router.get("/account/{account_number}")
async def get_account_transactions(
    account_number: str,
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db)
):
    """Get transactions for a specific account"""
    
    # Get account ID
    account = db.query(Account).filter(Account.account_number == account_number).first()
    if not account:
        raise HTTPException(status_code=404, detail="Account not found")
    
    # Get transactions from the last N days
    start_date = datetime.utcnow() - timedelta(days=days)
    
    transactions = db.query(Transaction).filter(
        (Transaction.from_account_id == account.id) | 
        (Transaction.to_account_id == account.id),
        Transaction.timestamp >= start_date
    ).order_by(Transaction.timestamp.desc()).all()
    
    return {
        "account_number": account_number,
        "transaction_count": len(transactions),
        "date_range": f"Last {days} days",
        "transactions": transactions
    }

@router.post("/analyze")
async def analyze_transaction(
    transaction_id: int,
    db: Session = Depends(get_db)
):
    """Analyze a transaction for suspicious patterns"""
    
    transaction = db.query(Transaction).filter(Transaction.id == transaction_id).first()
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")
    
    # Run analysis
    analysis_result = await transaction_service.analyze_transaction_risk(db, transaction)
    
    return analysis_result

@router.post("/bulk-import")
async def bulk_import_transactions(
    transactions: List[TransactionCreate],
    db: Session = Depends(get_db)
):
    """Bulk import transactions (for data loading)"""
    
    try:
        results = await transaction_service.bulk_import_transactions(db, transactions)
        return {
            "imported_count": len(results),
            "status": "success"
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Bulk import failed: {str(e)}")

@router.get("/suspicious/recent")
async def get_recent_suspicious_transactions(
    hours: int = Query(24, ge=1, le=168),
    min_risk_score: float = Query(0.7, ge=0.0, le=1.0),
    db: Session = Depends(get_db)
):
    """Get recent suspicious transactions"""
    
    start_time = datetime.utcnow() - timedelta(hours=hours)
    
    suspicious_transactions = db.query(Transaction).filter(
        Transaction.timestamp >= start_time,
        Transaction.risk_score >= min_risk_score
    ).order_by(Transaction.risk_score.desc()).limit(50).all()
    
    return {
        "time_range": f"Last {hours} hours",
        "min_risk_score": min_risk_score,
        "count": len(suspicious_transactions),
        "transactions": suspicious_transactions
    }