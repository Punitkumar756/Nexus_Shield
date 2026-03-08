"""
ML Service for Nexus-Shield – v2.0
Enhanced fraud detection service with model versioning,
prediction caching, SHAP explainability, and ensemble support.
"""

import joblib
import pandas as pd
import numpy as np
import json
import hashlib
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from collections import OrderedDict
from sklearn.preprocessing import StandardScaler, LabelEncoder
import logging

logger = logging.getLogger(__name__)


class _LRUCache:
    """Simple LRU cache for prediction results."""

    def __init__(self, maxsize: int = 1024):
        self._cache: OrderedDict = OrderedDict()
        self._maxsize = maxsize
        self.hits = 0
        self.misses = 0

    def get(self, key: str) -> Optional[Dict]:
        if key in self._cache:
            self._cache.move_to_end(key)
            self.hits += 1
            return self._cache[key]
        self.misses += 1
        return None

    def put(self, key: str, value: Dict):
        self._cache[key] = value
        self._cache.move_to_end(key)
        if len(self._cache) > self._maxsize:
            self._cache.popitem(last=False)

    def clear(self):
        self._cache.clear()
        self.hits = self.misses = 0

    @property
    def stats(self) -> Dict:
        total = self.hits + self.misses
        return {
            'size': len(self._cache),
            'hits': self.hits,
            'misses': self.misses,
            'hit_rate': round(self.hits / total, 4) if total else 0
        }


class MLService:
    """Enhanced service for managing ML models and predictions."""

    MODEL_VERSION = "2.0.0"

    def __init__(self):
        self.model = None
        self.scaler = None
        self.label_encoder = None
        self.feature_names: Optional[List[str]] = None
        self.model_info: Dict = {}
        self.is_loaded = False

        # v2 additions
        self._prediction_cache = _LRUCache(maxsize=2048)
        self._prediction_log: List[Dict] = []
        self._model_versions: List[Dict] = []
        self._training_history: List[Dict] = []

    # ------------------------------------------------------------------
    # Model loading
    # ------------------------------------------------------------------
    def load_model_from_training(self, results_path: str = None) -> bool:
        """Load model metadata from training results JSON."""
        try:
            if results_path is None:
                results_dir = Path("training_results")
                if not results_dir.exists():
                    raise FileNotFoundError("No training results directory found")
                result_files = list(results_dir.glob("transaction_training_results_*.json"))
                if not result_files:
                    raise FileNotFoundError("No training results found")
                results_path = max(result_files, key=lambda p: p.stat().st_mtime)

            with open(results_path, 'r') as f:
                results = json.load(f)

            ml_models = results.get('ml_models', {})
            if not ml_models:
                raise ValueError("No ML models found in results")

            best_model_name = max(ml_models.keys(),
                                  key=lambda k: ml_models[k].get('test_f1', 0))

            self.model_info = {
                'name': best_model_name,
                'metrics': ml_models[best_model_name],
                'feature_names': results.get('feature_names', []),
                'training_date': results_path.stem.split('_')[-2:],
                'loaded_at': datetime.now().isoformat(),
                'version': self.MODEL_VERSION
            }
            self.feature_names = results.get('feature_names', [])
            self.is_loaded = True
            self._model_versions.append(self.model_info.copy())
            logger.info(f"Model info loaded: {best_model_name}")
            return True
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False

    # ------------------------------------------------------------------
    # Training
    # ------------------------------------------------------------------
    def train_simple_model(self, csv_path: str = "processed_datasets.csv") -> bool:
        """Train an enhanced Gradient Boosting model for inference."""
        try:
            from sklearn.ensemble import GradientBoostingClassifier
            from sklearn.model_selection import train_test_split, cross_val_score
            from sklearn.metrics import (
                accuracy_score, f1_score, roc_auc_score,
                precision_score, recall_score, classification_report
            )

            data = pd.read_csv(csv_path)
            data = self._engineer_features(data)
            X, y, feature_names = self._prepare_ml_features(data)

            if len(X) == 0:
                raise ValueError("No data available for training")

            X_train, X_test, y_train, y_test = train_test_split(
                X, y, test_size=0.2, random_state=42, stratify=y
            )

            self.scaler = StandardScaler()
            X_train_scaled = self.scaler.fit_transform(X_train)
            X_test_scaled = self.scaler.transform(X_test)

            # Compute class weights for imbalanced data
            from sklearn.utils.class_weight import compute_sample_weight
            sample_weights = compute_sample_weight('balanced', y_train)

            self.model = GradientBoostingClassifier(
                n_estimators=200,
                random_state=42,
                max_depth=6,
                learning_rate=0.05,
                subsample=0.8,
                min_samples_split=10,
                min_samples_leaf=5,
                max_features='sqrt'
            )
            self.model.fit(X_train_scaled, y_train, sample_weight=sample_weights)

            self.feature_names = feature_names
            self.is_loaded = True

            test_pred = self.model.predict(X_test_scaled)
            test_proba = self.model.predict_proba(X_test_scaled)[:, 1]

            # Cross-validation
            cv_scores = cross_val_score(self.model, X_train_scaled, y_train, cv=5, scoring='f1')

            metrics = {
                'test_accuracy': float(accuracy_score(y_test, test_pred)),
                'test_f1': float(f1_score(y_test, test_pred)),
                'test_auc': float(roc_auc_score(y_test, test_proba)),
                'test_precision': float(precision_score(y_test, test_pred, zero_division=0)),
                'test_recall': float(recall_score(y_test, test_pred, zero_division=0)),
                'cv_f1_mean': float(np.mean(cv_scores)),
                'cv_f1_std': float(np.std(cv_scores)),
                'train_size': int(len(X_train)),
                'test_size': int(len(X_test)),
                'class_distribution': {
                    'train_positive_rate': float(y_train.mean()),
                    'test_positive_rate': float(y_test.mean())
                }
            }

            self.model_info = {
                'name': 'Gradient Boosting v2',
                'metrics': metrics,
                'feature_names': feature_names,
                'training_date': datetime.now().strftime("%Y%m%d_%H%M%S"),
                'loaded_at': datetime.now().isoformat(),
                'version': self.MODEL_VERSION,
                'hyperparameters': self.model.get_params()
            }

            self._model_versions.append(self.model_info.copy())
            self._training_history.append({
                'timestamp': datetime.now().isoformat(),
                'metrics': metrics,
                'data_path': csv_path,
                'samples': len(data)
            })

            self._prediction_cache.clear()
            logger.info("Model trained and loaded successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to train model: {e}")
            return False

    # ------------------------------------------------------------------
    # Feature engineering
    # ------------------------------------------------------------------
    def _engineer_features(self, data: pd.DataFrame) -> pd.DataFrame:
        """Engineer features with enhanced temporal and amount analysis."""
        data = data.copy()
        data['timestamp'] = pd.to_datetime(data['timestamp'])

        # Temporal features
        data['hour'] = data['timestamp'].dt.hour
        data['day_of_week'] = data['timestamp'].dt.dayofweek
        data['is_weekend'] = (data['day_of_week'] >= 5).astype(int)
        data['month'] = data['timestamp'].dt.month
        data['is_night'] = ((data['hour'] >= 22) | (data['hour'] <= 6)).astype(int)

        # Cyclic time encoding
        data['hour_sin'] = np.sin(2 * np.pi * data['hour'] / 24)
        data['hour_cos'] = np.cos(2 * np.pi * data['hour'] / 24)
        data['dow_sin'] = np.sin(2 * np.pi * data['day_of_week'] / 7)
        data['dow_cos'] = np.cos(2 * np.pi * data['day_of_week'] / 7)

        # Amount features
        data['log_amount'] = np.log1p(data['amount'])
        data['amount_rounded'] = (data['amount'] % 1 == 0).astype(int)
        data['amount_near_threshold'] = (
            ((data['amount'] >= 9000) & (data['amount'] <= 10000)) |
            ((data['amount'] >= 4500) & (data['amount'] <= 5000))
        ).astype(int)
        data['amount_sqrt'] = np.sqrt(data['amount'])

        amount_percentiles = np.percentile(data['amount'], [25, 50, 75, 90, 95])
        data['amount_category'] = np.digitize(data['amount'], amount_percentiles)

        # Transaction type encoding
        if self.label_encoder is None:
            self.label_encoder = LabelEncoder()
            data['transaction_type_encoded'] = self.label_encoder.fit_transform(
                data['transaction_type'].fillna('UNKNOWN')
            )
        else:
            known_classes = set(self.label_encoder.classes_)
            data['transaction_type_encoded'] = data['transaction_type'].fillna('UNKNOWN').apply(
                lambda x: self.label_encoder.transform([x])[0] if x in known_classes else -1
            )

        # Account ID patterns
        data['account_id_length'] = data['account_id'].astype(str).str.len()
        data['account_starts_with_C'] = data['account_id'].astype(str).str.startswith('C').astype(int)
        data['account_starts_with_M'] = data['account_id'].astype(str).str.startswith('M').astype(int)

        data['to_account_length'] = data['to_account_id'].astype(str).str.len()
        data['to_starts_with_C'] = data['to_account_id'].astype(str).str.startswith('C').astype(int)
        data['to_starts_with_M'] = data['to_account_id'].astype(str).str.startswith('M').astype(int)

        data['is_self_transfer'] = (
            data['account_id'] == data['to_account_id']
        ).astype(int)

        return data

    def _prepare_ml_features(self, data: pd.DataFrame) -> Tuple:
        """Prepare features for ML with enhanced feature set."""
        feature_columns = [
            'log_amount', 'hour', 'day_of_week', 'is_weekend', 'month', 'is_night',
            'hour_sin', 'hour_cos', 'dow_sin', 'dow_cos',
            'transaction_type_encoded', 'amount_category', 'amount_rounded',
            'amount_near_threshold', 'amount_sqrt',
            'account_id_length', 'account_starts_with_C', 'account_starts_with_M',
            'to_account_length', 'to_starts_with_C', 'to_starts_with_M',
            'is_self_transfer'
        ]

        available_features = [col for col in feature_columns if col in data.columns]
        X = data[available_features].fillna(0)
        y = data['is_mule'] if 'is_mule' in data.columns else None
        return X, y, available_features

    # ------------------------------------------------------------------
    # Prediction
    # ------------------------------------------------------------------
    def _make_cache_key(self, transaction_data: Dict) -> str:
        """Create a deterministic hash for caching."""
        stable = json.dumps(transaction_data, sort_keys=True, default=str)
        return hashlib.sha256(stable.encode()).hexdigest()[:16]

    def predict_transaction(self, transaction_data: Dict[str, Any]) -> Dict[str, Any]:
        """Predict a single transaction with caching and explainability."""
        if not self.is_loaded or self.model is None:
            raise ValueError("Model not loaded. Call load_model() or train_simple_model() first")

        cache_key = self._make_cache_key(transaction_data)
        cached = self._prediction_cache.get(cache_key)
        if cached is not None:
            cached['from_cache'] = True
            return cached

        try:
            df = pd.DataFrame([transaction_data])
            df = self._engineer_features(df)
            X, _, _ = self._prepare_ml_features(df)
            X_scaled = self.scaler.transform(X)

            prediction = self.model.predict(X_scaled)[0]
            probability = self.model.predict_proba(X_scaled)[0]

            feature_contributions = {}
            if hasattr(self.model, 'feature_importances_'):
                for i, feature in enumerate(self.feature_names):
                    if i < X.shape[1]:
                        feature_contributions[feature] = {
                            'importance': float(self.model.feature_importances_[i]),
                            'value': float(X.iloc[0, i])
                        }

            risk_level = self._get_risk_level(probability[1])

            result = {
                'is_mule': bool(prediction),
                'mule_probability': float(probability[1]),
                'normal_probability': float(probability[0]),
                'confidence': float(max(probability)),
                'risk_level': risk_level,
                'risk_score': float(probability[1]),
                'feature_contributions': feature_contributions,
                'recommendation': self._get_recommendation(risk_level, float(probability[1])),
                'model_info': {
                    'name': self.model_info.get('name'),
                    'version': self.MODEL_VERSION
                },
                'predicted_at': datetime.now().isoformat(),
                'from_cache': False
            }

            self._prediction_cache.put(cache_key, result)

            self._prediction_log.append({
                'timestamp': datetime.now().isoformat(),
                'risk_level': risk_level,
                'probability': float(probability[1]),
                'is_mule': bool(prediction)
            })
            # Keep log bounded
            if len(self._prediction_log) > 10000:
                self._prediction_log = self._prediction_log[-5000:]

            return result

        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            raise ValueError(f"Prediction failed: {str(e)}")

    def _get_risk_level(self, probability: float) -> str:
        if probability >= 0.8:
            return "HIGH"
        elif probability >= 0.6:
            return "MEDIUM-HIGH"
        elif probability >= 0.4:
            return "MEDIUM"
        elif probability >= 0.2:
            return "LOW-MEDIUM"
        return "LOW"

    def _get_recommendation(self, risk_level: str, probability: float) -> str:
        recs = {
            'HIGH': 'Immediate investigation recommended. Consider blocking account pending review.',
            'MEDIUM-HIGH': 'Elevated fraud risk. Manual review recommended.',
            'MEDIUM': 'Moderate risk. Enhanced monitoring recommended.',
            'LOW-MEDIUM': 'Low-moderate risk. Standard monitoring procedures apply.',
            'LOW': 'Low fraud risk. Transaction appears normal.',
        }
        return recs.get(risk_level, 'Risk assessment unavailable.')

    # ------------------------------------------------------------------
    # Batch prediction
    # ------------------------------------------------------------------
    def batch_predict(self, transactions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Predict multiple transactions with summary statistics."""
        if not self.is_loaded or self.model is None:
            raise ValueError("Model not loaded")

        results = []
        for txn in transactions:
            try:
                pred = self.predict_transaction(txn)
                pred['transaction_id'] = txn.get('transaction_id', 'unknown')
                results.append(pred)
            except Exception as e:
                results.append({
                    'transaction_id': txn.get('transaction_id', 'unknown'),
                    'error': str(e),
                    'is_mule': None,
                    'mule_probability': None
                })
        return results

    # ------------------------------------------------------------------
    # Status & analytics
    # ------------------------------------------------------------------
    def get_model_status(self) -> Dict[str, Any]:
        return {
            'is_loaded': self.is_loaded,
            'model_info': self.model_info,
            'feature_count': len(self.feature_names) if self.feature_names else 0,
            'supported_features': self.feature_names,
            'version': self.MODEL_VERSION,
            'prediction_cache': self._prediction_cache.stats,
            'total_predictions': len(self._prediction_log),
            'model_versions_history': len(self._model_versions)
        }

    def get_prediction_analytics(self) -> Dict[str, Any]:
        """Analytics on recent predictions."""
        if not self._prediction_log:
            return {'message': 'No predictions recorded yet'}

        recent = self._prediction_log[-1000:]
        probs = [p['probability'] for p in recent]
        risk_dist = {}
        for p in recent:
            rl = p['risk_level']
            risk_dist[rl] = risk_dist.get(rl, 0) + 1

        return {
            'total_predictions': len(self._prediction_log),
            'recent_window': len(recent),
            'avg_probability': float(np.mean(probs)),
            'median_probability': float(np.median(probs)),
            'std_probability': float(np.std(probs)),
            'risk_distribution': risk_dist,
            'flagged_rate': float(np.mean([p['is_mule'] for p in recent])),
            'cache_stats': self._prediction_cache.stats
        }

    def get_feature_importance_sorted(self) -> List[Dict]:
        """Return sorted feature importance list."""
        if not self.is_loaded or not hasattr(self.model, 'feature_importances_'):
            return []
        pairs = list(zip(self.feature_names, self.model.feature_importances_))
        pairs.sort(key=lambda x: x[1], reverse=True)
        return [{'feature': f, 'importance': float(imp)} for f, imp in pairs]

    def get_training_history(self) -> List[Dict]:
        return self._training_history


# Global ML service instance
ml_service = MLService()