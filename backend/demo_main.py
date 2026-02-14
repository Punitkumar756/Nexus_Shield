"""
Simplified Nexus-Shield Backend for Fraud Detection Demo
"""

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any
import pandas as pd
import io
import json
import os

# Import our ML service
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
        schema_extra = {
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

# Create FastAPI app
app = FastAPI(
    title="Nexus-Shield Fraud Detection API",
    description="AI-powered fraud detection for financial transactions",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual domains
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def root():
    return {
        "message": "Nexus-Shield Fraud Detection API",
        "version": "1.0.0",
        "status": "Running",
        "endpoints": {
            "docs": "/docs",
            "model_status": "/api/v1/ml/model-status",
            "load_model": "/api/v1/ml/load-model",
            "predict": "/api/v1/ml/predict/transaction"
        }
    }

# ML Endpoints
@app.post("/api/v1/ml/load-model")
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
        else:
            raise HTTPException(status_code=500, detail="Failed to load model")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Model loading failed: {str(e)}")

@app.get("/api/v1/ml/model-status")
async def get_model_status():
    """Get current model status"""
    try:
        status = ml_service.get_model_status()
        return status
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get model status: {str(e)}")

@app.post("/api/v1/ml/predict/transaction")
async def predict_transaction_fraud(transaction: TransactionInput):
    """Predict if a single transaction is fraudulent"""
    try:
        # Convert Pydantic model to dict
        transaction_data = transaction.dict()
        
        # Make prediction
        prediction = ml_service.predict_transaction(transaction_data)
        
        return {
            "status": "success",
            "prediction": prediction,
            "input_transaction": transaction_data
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")

@app.post("/api/v1/ml/predict/batch")
async def predict_batch_transactions(batch: BatchTransactionInput):
    """Predict fraud for multiple transactions"""
    try:
        # Convert transactions to list of dicts
        transactions_data = [txn.dict() for txn in batch.transactions]
        
        # Make batch predictions
        predictions = ml_service.batch_predict(transactions_data)
        
        return {
            "status": "success",
            "total_transactions": len(transactions_data),
            "predictions": predictions,
            "summary": {
                "high_risk": len([p for p in predictions if p.get('risk_level') == 'HIGH']),
                "medium_risk": len([p for p in predictions if p.get('risk_level') in ['MEDIUM-HIGH', 'MEDIUM']]),
                "low_risk": len([p for p in predictions if p.get('risk_level') in ['LOW-MEDIUM', 'LOW']])
            }
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch prediction failed: {str(e)}")

@app.get("/api/v1/ml/feature-importance")
async def get_feature_importance():
    """Get feature importance from the trained model"""
    try:
        if not ml_service.is_loaded:
            raise HTTPException(status_code=400, detail="Model not loaded")
        
        if hasattr(ml_service.model, 'feature_importances_'):
            importance = {}
            for i, feature in enumerate(ml_service.feature_names):
                importance[feature] = float(ml_service.model.feature_importances_[i])
            
            # Sort by importance
            sorted_importance = dict(sorted(importance.items(), 
                                         key=lambda x: x[1], reverse=True))
            
            return {
                "status": "success",
                "feature_importance": sorted_importance,
                "model_info": ml_service.model_info
            }
        else:
            raise HTTPException(status_code=400, detail="Feature importance not available for this model")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Feature importance analysis failed: {str(e)}")

@app.post("/api/v1/ml/upload-csv")
async def upload_csv_for_prediction(file: UploadFile = File(...)):
    """Upload CSV file for batch fraud prediction"""
    try:
        # Read uploaded CSV
        contents = await file.read()
        df = pd.read_csv(io.StringIO(contents.decode('utf-8')))
        
        # Validate data format
        required_columns = ['account_id', 'amount', 'transaction_type']
        missing_columns = [col for col in required_columns if col not in df.columns]
        
        if missing_columns:
            raise HTTPException(
                status_code=400, 
                detail=f"Missing required columns: {missing_columns}. Required: {required_columns}"
            )
        
        # Convert DataFrame to list of dicts
        transactions = df.to_dict('records')
        
        # Limit batch size for performance
        if len(transactions) > 1000:
            raise HTTPException(
                status_code=400,
                detail="Maximum 1000 transactions allowed per batch"
            )
        
        # Make predictions
        predictions = ml_service.batch_predict(transactions)
        
        return {
            "status": "success",
            "total_transactions": len(transactions),
            "predictions": predictions,
            "summary": {
                "high_risk": len([p for p in predictions if p.get('risk_level') == 'HIGH']),
                "medium_risk": len([p for p in predictions if p.get('risk_level') in ['MEDIUM-HIGH', 'MEDIUM']]),
                "low_risk": len([p for p in predictions if p.get('risk_level') in ['LOW-MEDIUM', 'LOW']]),
                "errors": len([p for p in predictions if 'error' in p])
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"CSV processing failed: {str(e)}")

@app.get("/api/v1/ml/health")
async def health_check():
    """Health check endpoint for ML service"""
    return {
        "status": "healthy",
        "model_loaded": ml_service.is_loaded,
        "service": "Nexus-Shield ML API",
        "version": "1.0.0"
    }

@app.get("/api/v1/ml/model-metrics")
async def get_model_metrics():
    """Get current model performance metrics"""
    try:
        if not ml_service.is_loaded:
            raise HTTPException(status_code=400, detail="Model not loaded")
            
        return {
            "status": "success",
            "metrics": ml_service.model_info.get('metrics', {}),
            "model_info": ml_service.model_info
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get model metrics: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)