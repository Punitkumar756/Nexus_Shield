"""
ML Service for Nexus-Shield
Loads and serves the trained fraud detection models
"""

import joblib
import pandas as pd
import numpy as np
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
from sklearn.preprocessing import StandardScaler, LabelEncoder
import logging

logger = logging.getLogger(__name__)

class MLService:
    """Service for managing ML models and predictions"""
    
    def __init__(self):
        self.model = None
        self.scaler = None
        self.feature_names = None
        self.model_info = {}
        self.is_loaded = False
        
    def load_model_from_training(self, results_path: str = None):
        """Load model from training results"""
        try:
            # Find the latest training results if no path specified
            if results_path is None:
                results_dir = Path("training_results")
                if not results_dir.exists():
                    raise FileNotFoundError("No training results directory found")
                
                # Find the latest results file
                result_files = list(results_dir.glob("transaction_training_results_*.json"))
                if not result_files:
                    raise FileNotFoundError("No training results found")
                
                results_path = max(result_files, key=lambda p: p.stat().st_mtime)
            
            # Load results
            with open(results_path, 'r') as f:
                results = json.load(f)
            
            # Get best model info
            ml_models = results.get('ml_models', {})
            if not ml_models:
                raise ValueError("No ML models found in results")
            
            # Find best model by F1 score
            best_model_name = max(ml_models.keys(), 
                                key=lambda k: ml_models[k].get('test_f1', 0))
            
            self.model_info = {
                'name': best_model_name,
                'metrics': ml_models[best_model_name],
                'feature_names': results.get('feature_names', []),
                'training_date': results_path.stem.split('_')[-2:],  # Extract date from filename
                'loaded_at': datetime.now().isoformat()
            }
            
            self.feature_names = results.get('feature_names', [])
            
            # Note: We need to retrain the model since we didn't save the actual model objects
            # For now, we'll create a placeholder that uses the feature importance patterns
            logger.info(f"Model info loaded: {best_model_name}")
            self.is_loaded = True
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False
    
    def train_simple_model(self, csv_path: str = "processed_datasets.csv"):
        """Train a simple model for inference"""
        try:
            from sklearn.ensemble import GradientBoostingClassifier
            from sklearn.model_selection import train_test_split
            from sklearn.preprocessing import StandardScaler, LabelEncoder
            
            # Load data
            data = pd.read_csv(csv_path)
            
            # Feature engineering (same as in training script)
            data = self._engineer_features(data)
            
            # Prepare features
            X, y, feature_names = self._prepare_ml_features(data)
            
            if len(X) == 0:
                raise ValueError("No data available for training")
            
            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )
            
            # Scale features
            self.scaler = StandardScaler()
            X_train_scaled = self.scaler.fit_transform(X_train)
            
            # Train model
            self.model = GradientBoostingClassifier(
                n_estimators=100, 
                random_state=42,
                max_depth=6
            )
            self.model.fit(X_train_scaled, y_train)
            
            self.feature_names = feature_names
            self.is_loaded = True
            
            # Test model
            X_test_scaled = self.scaler.transform(X_test)
            test_pred = self.model.predict(X_test_scaled)
            test_proba = self.model.predict_proba(X_test_scaled)[:, 1]
            
            from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
            
            self.model_info = {
                'name': 'Gradient Boosting',
                'metrics': {
                    'test_accuracy': accuracy_score(y_test, test_pred),
                    'test_f1': f1_score(y_test, test_pred),
                    'test_auc': roc_auc_score(y_test, test_proba)
                },
                'feature_names': feature_names,
                'training_date': datetime.now().strftime("%Y%m%d_%H%M%S"),
                'loaded_at': datetime.now().isoformat()
            }
            
            logger.info("Model trained and loaded successfully")
            return True
            
        except Exception as e:
            logger.error(f"Failed to train model: {e}")
            return False
    
    def _engineer_features(self, data: pd.DataFrame) -> pd.DataFrame:
        """Engineer features for the model"""
        # Convert timestamp
        data['timestamp'] = pd.to_datetime(data['timestamp'])
        
        # Temporal features
        data['hour'] = data['timestamp'].dt.hour
        data['day_of_week'] = data['timestamp'].dt.dayofweek
        data['is_weekend'] = (data['day_of_week'] >= 5).astype(int)
        data['month'] = data['timestamp'].dt.month
        data['is_night'] = ((data['hour'] >= 22) | (data['hour'] <= 6)).astype(int)
        
        # Amount features
        data['log_amount'] = np.log1p(data['amount'])
        data['amount_rounded'] = (data['amount'] % 1 == 0).astype(int)
        
        # Amount categories
        amount_percentiles = np.percentile(data['amount'], [25, 50, 75, 90, 95])
        data['amount_category'] = np.digitize(data['amount'], amount_percentiles)
        
        # Transaction type encoding
        le_txn_type = LabelEncoder()
        data['transaction_type_encoded'] = le_txn_type.fit_transform(
            data['transaction_type'].fillna('UNKNOWN')
        )
        
        # Account ID patterns
        data['account_id_length'] = data['account_id'].astype(str).str.len()
        data['account_starts_with_C'] = data['account_id'].astype(str).str.startswith('C').astype(int)
        data['account_starts_with_M'] = data['account_id'].astype(str).str.startswith('M').astype(int)
        
        # To/From account patterns
        data['to_account_length'] = data['to_account_id'].astype(str).str.len()
        data['to_starts_with_C'] = data['to_account_id'].astype(str).str.startswith('C').astype(int)
        data['to_starts_with_M'] = data['to_account_id'].astype(str).str.startswith('M').astype(int)
        
        # Same account transaction
        data['is_self_transfer'] = (
            data['account_id'] == data['to_account_id']
        ).astype(int)
        
        return data
    
    def _prepare_ml_features(self, data: pd.DataFrame):
        """Prepare features for ML"""
        feature_columns = [
            'log_amount', 'hour', 'day_of_week', 'is_weekend', 'month', 'is_night',
            'transaction_type_encoded', 'amount_category', 'amount_rounded',
            'account_id_length', 'account_starts_with_C', 'account_starts_with_M',
            'to_account_length', 'to_starts_with_C', 'to_starts_with_M',
            'is_self_transfer'
        ]
        
        available_features = [col for col in feature_columns if col in data.columns]
        
        X = data[available_features].fillna(0)
        y = data['is_mule'] if 'is_mule' in data.columns else None
        
        return X, y, available_features
    
    def predict_transaction(self, transaction_data: Dict[str, Any]) -> Dict[str, Any]:
        """Predict if a single transaction is from a mule account"""
        if not self.is_loaded or self.model is None:
            raise ValueError("Model not loaded. Call load_model() or train_simple_model() first")
        
        try:
            # Convert to DataFrame
            df = pd.DataFrame([transaction_data])
            
            # Engineer features
            df = self._engineer_features(df)
            
            # Prepare features
            X, _, _ = self._prepare_ml_features(df)
            
            # Scale features
            X_scaled = self.scaler.transform(X)
            
            # Make prediction
            prediction = self.model.predict(X_scaled)[0]
            probability = self.model.predict_proba(X_scaled)[0]
            
            # Get feature importance for this prediction
            feature_contributions = {}
            if hasattr(self.model, 'feature_importances_'):
                for i, feature in enumerate(self.feature_names):
                    feature_contributions[feature] = {
                        'importance': float(self.model.feature_importances_[i]),
                        'value': float(X.iloc[0, i])
                    }
            
            result = {
                'is_mule': bool(prediction),
                'mule_probability': float(probability[1]),
                'normal_probability': float(probability[0]),
                'confidence': float(max(probability)),
                'risk_level': self._get_risk_level(probability[1]),
                'feature_contributions': feature_contributions,
                'model_info': self.model_info
            }
            
            return result
            
        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            raise ValueError(f"Prediction failed: {str(e)}")
    
    def _get_risk_level(self, probability: float) -> str:
        """Determine risk level based on probability"""
        if probability >= 0.8:
            return "HIGH"
        elif probability >= 0.6:
            return "MEDIUM-HIGH"
        elif probability >= 0.4:
            return "MEDIUM"
        elif probability >= 0.2:
            return "LOW-MEDIUM"
        else:
            return "LOW"
    
    def get_model_status(self) -> Dict[str, Any]:
        """Get current model status"""
        return {
            'is_loaded': self.is_loaded,
            'model_info': self.model_info,
            'feature_count': len(self.feature_names) if self.feature_names else 0,
            'supported_features': self.feature_names
        }
    
    def batch_predict(self, transactions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Predict multiple transactions"""
        if not self.is_loaded or self.model is None:
            raise ValueError("Model not loaded")
        
        results = []
        for transaction in transactions:
            try:
                prediction = self.predict_transaction(transaction)
                prediction['transaction_id'] = transaction.get('transaction_id', 'unknown')
                results.append(prediction)
            except Exception as e:
                results.append({
                    'transaction_id': transaction.get('transaction_id', 'unknown'),
                    'error': str(e),
                    'is_mule': None,
                    'mule_probability': None
                })
        
        return results

# Global ML service instance
ml_service = MLService()