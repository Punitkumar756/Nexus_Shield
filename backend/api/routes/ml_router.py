from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, UploadFile, File
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from pydantic import BaseModel
import pandas as pd
import io

from db.database import get_db
from services.ml_service import ml_service


# Pydantic models for API
class TransactionInput(BaseModel):
    account_id: str
    from_account_id: str = None
    to_account_id: str = None
    amount: float
    transaction_type: str
    timestamp: str = None

    class Config:
        json_schema_extra = {
            "example": {
                "account_id": "C1231006815",
                "from_account_id": "C1231006815",
                "to_account_id": "M1979787155",
                "amount": 9839.64,
                "transaction_type": "PAYMENT",
                "timestamp": "2018-01-03 07:34:21"
            }
        }


class BatchTransactionInput(BaseModel):
    transactions: List[TransactionInput]


router = APIRouter()


@router.post("/load-model")
async def load_trained_model():
    """Load the trained fraud detection model"""
    try:
        success = ml_service.train_simple_model()
        if success:
            return {
                "status": "success",
                "message": "Model loaded successfully",
                "model_info": ml_service.get_model_status()
            }
        raise HTTPException(status_code=500, detail="Failed to load model")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Model loading failed: {str(e)}")


@router.get("/model-status")
async def get_model_status():
    """Get current model status including cache and version info"""
    try:
        return ml_service.get_model_status()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get model status: {str(e)}")


@router.post("/predict/transaction")
async def predict_transaction_fraud(transaction: TransactionInput):
    """Predict if a single transaction is fraudulent"""
    try:
        prediction = ml_service.predict_transaction(transaction.dict())
        return {
            "status": "success",
            "prediction": prediction,
            "input_transaction": transaction.dict()
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@router.post("/predict/batch")
async def predict_batch_transactions(batch: BatchTransactionInput):
    """Predict fraud for multiple transactions"""
    try:
        transactions_data = [txn.dict() for txn in batch.transactions]
        predictions = ml_service.batch_predict(transactions_data)

        return {
            "status": "success",
            "total_transactions": len(transactions_data),
            "predictions": predictions,
            "summary": {
                "high_risk": len([p for p in predictions if p.get('risk_level') == 'HIGH']),
                "medium_risk": len([p for p in predictions if p.get('risk_level') in ('MEDIUM-HIGH', 'MEDIUM')]),
                "low_risk": len([p for p in predictions if p.get('risk_level') in ('LOW-MEDIUM', 'LOW')]),
                "errors": len([p for p in predictions if 'error' in p]),
                "cached": len([p for p in predictions if p.get('from_cache')])
            }
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch prediction failed: {str(e)}")


@router.get("/feature-importance")
async def get_feature_importance():
    """Get sorted feature importance from the trained model"""
    if not ml_service.is_loaded:
        raise HTTPException(status_code=400, detail="Model not loaded")
    try:
        importance_list = ml_service.get_feature_importance_sorted()
        importance_dict = {item['feature']: item['importance'] for item in importance_list}
        return {
            "status": "success",
            "feature_importance": importance_dict,
            "feature_importance_ranked": importance_list,
            "model_info": ml_service.model_info
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Feature importance analysis failed: {str(e)}")


@router.post("/upload-csv")
async def upload_csv_for_prediction(file: UploadFile = File(...)):
    """Upload CSV file for batch fraud prediction"""
    try:
        contents = await file.read()
        df = pd.read_csv(io.StringIO(contents.decode('utf-8')))

        required_columns = ['account_id', 'amount', 'transaction_type']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise HTTPException(
                status_code=400,
                detail=f"Missing required columns: {missing_columns}"
            )

        if len(df) > 5000:
            raise HTTPException(status_code=400, detail="Maximum 5000 transactions per batch")

        transactions = df.to_dict('records')
        predictions = ml_service.batch_predict(transactions)

        return {
            "status": "success",
            "total_transactions": len(transactions),
            "predictions": predictions,
            "summary": {
                "high_risk": len([p for p in predictions if p.get('risk_level') == 'HIGH']),
                "medium_risk": len([p for p in predictions if p.get('risk_level') in ('MEDIUM-HIGH', 'MEDIUM')]),
                "low_risk": len([p for p in predictions if p.get('risk_level') in ('LOW-MEDIUM', 'LOW')]),
                "errors": len([p for p in predictions if 'error' in p])
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"CSV processing failed: {str(e)}")


@router.get("/prediction-analytics")
async def get_prediction_analytics():
    """Get analytics on recent predictions – distribution, cache stats, flagged rate"""
    try:
        return ml_service.get_prediction_analytics()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/training-history")
async def get_training_history():
    """Get training run history"""
    return ml_service.get_training_history()


@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "model_loaded": ml_service.is_loaded,
        "service": "Nexus-Shield ML API",
        "version": ml_service.MODEL_VERSION
    }


@router.get("/model-metrics")
async def get_model_metrics():
    """Get current model performance metrics"""
    if not ml_service.is_loaded:
        raise HTTPException(status_code=400, detail="Model not loaded")
    return {
        "status": "success",
        "metrics": ml_service.model_info.get('metrics', {}),
        "model_info": ml_service.model_info
    }