import numpy as np
import pandas as pd
from tensorflow.keras.models import Model, load_model
from tensorflow.keras.layers import (
    LSTM, Bidirectional, Dense, Dropout, Input, BatchNormalization,
    MultiHeadAttention, LayerNormalization, GlobalAveragePooling1D,
    Concatenate, GaussianNoise, SpatialDropout1D
)
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
from tensorflow.keras.regularizers import l1_l2
from sklearn.preprocessing import StandardScaler, RobustScaler
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score
from sklearn.utils.class_weight import compute_class_weight
import joblib
from typing import Tuple, List, Optional, Dict
import os
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class MuleDetectionLSTM:
    """
    Enhanced Bi-Directional LSTM with Attention for Mule Account Detection
    
    v2.0 Improvements:
    - Multi-Head Self-Attention for long-range dependency capture
    - Gaussian noise injection & spatial dropout for regularization
    - RobustScaler tolerant to outliers
    - Class-weight balancing for imbalanced fraud datasets
    - Ensemble prediction with confidence calibration
    - Comprehensive anomaly scoring beyond binary classification
    - Enhanced burst detection with velocity-change analysis
    - Temporal pattern analysis (timing entropy, periodicity)
    """
    
    def __init__(self, sequence_length: int = 30, features_dim: int = 10,
                 use_attention: bool = True, ensemble_size: int = 3):
        self.sequence_length = sequence_length
        self.features_dim = features_dim
        self.model = None
        self.scaler = RobustScaler()
        self.feature_scaler = StandardScaler()
        self.is_trained = False
        self.use_attention = use_attention
        self.ensemble_size = ensemble_size
        self.ensemble_models: List = []
        self.training_history: Dict = {}
        self.feature_importance_scores: Dict = {}

    # ------------------------------------------------------------------
    # Model Architecture
    # ------------------------------------------------------------------
    def build_model(self, input_shape: Tuple = None) -> Model:
        """Build enhanced Bi-LSTM + Multi-Head Attention architecture"""

        if input_shape is None:
            input_shape = (self.sequence_length, self.features_dim)

        inputs = Input(shape=input_shape, name='transaction_sequence')

        # Training-time noise regularization
        x = GaussianNoise(0.01)(inputs)
        x = SpatialDropout1D(0.1)(x)

        # Bi-LSTM stack with L1/L2 regularization
        lstm_1 = Bidirectional(
            LSTM(128, return_sequences=True, dropout=0.2, recurrent_dropout=0.1,
                 kernel_regularizer=l1_l2(l1=1e-5, l2=1e-4)),
            name='bilstm_1')(x)
        lstm_1 = BatchNormalization()(lstm_1)

        lstm_2 = Bidirectional(
            LSTM(64, return_sequences=True, dropout=0.2, recurrent_dropout=0.1,
                 kernel_regularizer=l1_l2(l1=1e-5, l2=1e-4)),
            name='bilstm_2')(lstm_1)
        lstm_2 = BatchNormalization()(lstm_2)

        lstm_3 = Bidirectional(
            LSTM(32, return_sequences=True, dropout=0.2, recurrent_dropout=0.1),
            name='bilstm_3')(lstm_2)
        lstm_3 = BatchNormalization()(lstm_3)

        if self.use_attention:
            attn = MultiHeadAttention(
                num_heads=4, key_dim=16, dropout=0.1,
                name='multi_head_attention')(lstm_3, lstm_3)
            attn = LayerNormalization()(attn)
            attn = attn + lstm_3  # residual

            pooled = GlobalAveragePooling1D()(attn)
            last_step = lstm_3[:, -1, :]
            x = Concatenate()([pooled, last_step])
        else:
            x = Bidirectional(LSTM(32, dropout=0.2))(lstm_2)
            x = BatchNormalization()(x)

        # Dense head
        x = Dense(128, activation='relu', kernel_regularizer=l1_l2(l1=1e-5, l2=1e-4))(x)
        x = Dropout(0.3)(x)
        x = BatchNormalization()(x)
        x = Dense(64, activation='relu', kernel_regularizer=l1_l2(l1=1e-5, l2=1e-4))(x)
        x = Dropout(0.25)(x)
        x = Dense(32, activation='relu')(x)
        x = Dropout(0.2)(x)

        outputs = Dense(1, activation='sigmoid', name='mule_probability')(x)

        model = Model(inputs=inputs, outputs=outputs, name='NexusShield_MuleDetector_v2')
        model.compile(
            optimizer=Adam(learning_rate=0.001, clipnorm=1.0),
            loss='binary_crossentropy',
            metrics=['accuracy', 'precision', 'recall']
        )
        self.model = model
        logger.info(f"Model built: {model.count_params():,} parameters")
        return model

    def build_simple_model(self, input_shape: Tuple = None) -> Model:
        """Lightweight single-output model for quick iteration"""

        if input_shape is None:
            input_shape = (self.sequence_length, self.features_dim)

        inputs = Input(shape=input_shape)
        x = Bidirectional(LSTM(128, return_sequences=True, dropout=0.2))(inputs)
        x = BatchNormalization()(x)
        x = Bidirectional(LSTM(64, return_sequences=True, dropout=0.2))(x)
        x = BatchNormalization()(x)
        x = Bidirectional(LSTM(32, dropout=0.2))(x)
        x = BatchNormalization()(x)
        x = Dense(64, activation='relu')(x)
        x = Dropout(0.3)(x)
        x = Dense(32, activation='relu')(x)
        x = Dropout(0.2)(x)
        outputs = Dense(1, activation='sigmoid')(x)

        model = Model(inputs=inputs, outputs=outputs)
        model.compile(optimizer=Adam(learning_rate=0.001),
                      loss='binary_crossentropy',
                      metrics=['accuracy', 'precision', 'recall'])
        self.model = model
        return model

    # ------------------------------------------------------------------
    # Feature Engineering
    # ------------------------------------------------------------------
    def prepare_features(self, transactions_df: pd.DataFrame) -> np.ndarray:
        """
        15-dimensional feature vector:
        amount_log, time_diff, velocity, hour_sin, hour_cos, dow_sin, dow_cos,
        rolling_mean, rolling_std, z-score, percentile, burstiness,
        iat_deviation, is_off_hours, cusum
        """
        df = transactions_df.copy()
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')

        df['amount_log'] = np.log1p(df['amount'])

        # Cyclic time encoding
        df['hour'] = df['timestamp'].dt.hour
        df['hour_sin'] = np.sin(2 * np.pi * df['hour'] / 24)
        df['hour_cos'] = np.cos(2 * np.pi * df['hour'] / 24)
        df['day_of_week'] = df['timestamp'].dt.dayofweek
        df['dow_sin'] = np.sin(2 * np.pi * df['day_of_week'] / 7)
        df['dow_cos'] = np.cos(2 * np.pi * df['day_of_week'] / 7)

        # Velocity
        df['time_diff'] = df['timestamp'].diff().dt.total_seconds() / 3600
        df['velocity'] = 1 / (df['time_diff'].clip(lower=0.001) + 1e-6)

        # Rolling statistics
        df['amount_rolling_mean'] = df['amount'].rolling(window=5, min_periods=1).mean()
        df['amount_rolling_std'] = df['amount'].rolling(window=5, min_periods=1).std().fillna(0)

        # Statistical
        df['amount_zscore'] = (df['amount'] - df['amount'].mean()) / (df['amount'].std() + 1e-6)
        df['amount_percentile'] = df['amount'].rank(pct=True)

        # Behavioural
        df['burstiness'] = (df['amount_rolling_std'] / (df['amount_rolling_mean'] + 1e-6)).fillna(0)
        df['iat_deviation'] = (df['time_diff'] - df['time_diff'].rolling(5, min_periods=1).mean()).fillna(0)
        df['is_off_hours'] = ((df['hour'] >= 22) | (df['hour'] <= 6) | (df['day_of_week'] >= 5)).astype(float)
        df['cusum'] = (df['amount_log'] - df['amount_log'].expanding().mean()).cumsum().fillna(0)

        cols = [
            'amount_log', 'time_diff', 'velocity',
            'hour_sin', 'hour_cos', 'dow_sin', 'dow_cos',
            'amount_rolling_mean', 'amount_rolling_std',
            'amount_zscore', 'amount_percentile',
            'burstiness', 'iat_deviation', 'is_off_hours', 'cusum'
        ]
        for c in cols:
            df[c] = df[c].fillna(0)
        return df[[c for c in cols if c in df.columns]].values

    # ------------------------------------------------------------------
    # Sequence creation
    # ------------------------------------------------------------------
    def prepare_sequences(self, data: pd.DataFrame, sequence_length: int = 30,
                          feature_columns: list = None) -> Tuple[np.ndarray, np.ndarray]:
        """Generate overlapping sequences with short-sequence padding"""
        sequences, labels = [], []
        if feature_columns is None:
            feature_columns = self._get_default_features(data)

        for account_id, acct in data.groupby('account_id'):
            if len(acct) < sequence_length:
                if len(acct) >= max(5, sequence_length // 3):
                    acct = self._pad_sequence(acct, sequence_length)
                else:
                    continue
            acct = acct.sort_values('timestamp')
            avail = [c for c in feature_columns if c in acct.columns]
            if not avail:
                continue
            fm = np.nan_to_num(acct[avail].values, 0)
            stride = max(1, sequence_length // 4)
            for i in range(0, len(fm) - sequence_length + 1, stride):
                sequences.append(fm[i:i + sequence_length])
                labels.append(acct['is_mule'].iloc[0] if 'is_mule' in acct.columns else 0)

        if not sequences:
            return np.array([]), np.array([])
        X, y = np.array(sequences), np.array(labels)
        logger.info(f"Generated {len(X)} sequences, class dist: {dict(zip(*np.unique(y, return_counts=True)))}")
        return X, y

    def _pad_sequence(self, data: pd.DataFrame, target: int) -> pd.DataFrame:
        reps = (target // len(data)) + 1
        return pd.concat([data] * reps).head(target).reset_index(drop=True)

    def _get_default_features(self, data: pd.DataFrame) -> list:
        cols = []
        for c in ['amount', 'log_amount', 'amount_log']:
            if c in data.columns:
                cols.append(c)
        for c in ['hour', 'hour_sin', 'hour_cos', 'day_of_week', 'dow_sin', 'dow_cos',
                   'is_weekend', 'month', 'is_off_hours']:
            if c in data.columns:
                cols.append(c)
        for c in ['transaction_type_encoded', 'amount_category_encoded']:
            if c in data.columns:
                cols.append(c)
        for c in ['amount_zscore', 'burstiness', 'velocity', 'cusum', 'amount_percentile']:
            if c in data.columns:
                cols.append(c)
        cols.extend([c for c in data.columns if c.startswith('account_')])
        return cols

    def create_sequences(self, data: np.ndarray, labels: np.ndarray = None):
        seqs, seq_labels = [], []
        for i in range(len(data) - self.sequence_length + 1):
            seqs.append(data[i:i + self.sequence_length])
            if labels is not None:
                seq_labels.append(labels[i + self.sequence_length - 1])
        return np.array(seqs), np.array(seq_labels) if labels is not None else None

    # ------------------------------------------------------------------
    # Training
    # ------------------------------------------------------------------
    def train(self, X_sequences: np.ndarray, y_labels: np.ndarray,
              epochs: int = 100, batch_size: int = 32,
              validation_split: float = 0.2,
              use_class_weights: bool = True, **kwargs):
        """Train with class balancing and LR scheduling"""

        if len(X_sequences) == 0:
            raise ValueError("No training sequences provided")

        if self.model is None:
            shape = (X_sequences.shape[1], X_sequences.shape[2])
            self.sequence_length = X_sequences.shape[1]
            self.build_simple_model(input_shape=shape)

        # Scale
        if not hasattr(self.scaler, 'center_'):
            self.scaler.fit(X_sequences.reshape(-1, X_sequences.shape[-1]))

        X_scaled = np.zeros_like(X_sequences, dtype=np.float32)
        for i in range(len(X_sequences)):
            X_scaled[i] = self.scaler.transform(X_sequences[i])

        # Class weights
        cw = None
        if use_class_weights and len(np.unique(y_labels)) > 1:
            classes = np.unique(y_labels)
            weights = compute_class_weight('balanced', classes=classes, y=y_labels)
            cw = dict(zip(classes.astype(int), weights))
            logger.info(f"Class weights: {cw}")

        callbacks = [
            EarlyStopping(monitor='val_loss', patience=15, restore_best_weights=True,
                          min_delta=1e-4, verbose=1),
            ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=8,
                              min_lr=1e-7, verbose=1),
        ]

        logger.info(f"Training {len(X_scaled)} seqs, shape={X_scaled.shape}, pos_rate={y_labels.mean():.4f}")

        history = self.model.fit(
            X_scaled, y_labels,
            epochs=epochs, batch_size=batch_size,
            validation_split=validation_split,
            callbacks=callbacks, class_weight=cw, verbose=1
        )
        self.is_trained = True
        self.training_history = {
            'epochs_trained': len(history.history['loss']),
            'final_loss': float(history.history['loss'][-1]),
            'final_val_loss': float(history.history.get('val_loss', [0])[-1]),
            'best_val_loss': float(min(history.history.get('val_loss', [float('inf')]))),
            'training_date': datetime.now().isoformat()
        }
        return history

    def train_ensemble(self, X_sequences: np.ndarray, y_labels: np.ndarray,
                       n_models: int = 3, **kwargs):
        """Train N models with different shuffles for robust ensemble"""
        self.ensemble_models = []
        for i in range(n_models):
            logger.info(f"Ensemble model {i + 1}/{n_models}")
            m = MuleDetectionLSTM(self.sequence_length, self.features_dim, use_attention=False)
            m.build_simple_model(input_shape=(X_sequences.shape[1], X_sequences.shape[2]))
            m.scaler = self.scaler
            np.random.seed(42 + i)
            idx = np.random.permutation(len(X_sequences))
            m.train(X_sequences[idx], y_labels[idx], **kwargs)
            self.ensemble_models.append(m)
        self.is_trained = True

    # ------------------------------------------------------------------
    # Prediction
    # ------------------------------------------------------------------
    def predict_mule_probability(self, account_transactions: pd.DataFrame) -> Dict:
        """Detailed prediction with confidence intervals and explanations"""
        if not self.is_trained:
            raise ValueError("Model must be trained")

        features = self.prepare_features(account_transactions)
        features_scaled = self.scaler.transform(features)
        X, _ = self.create_sequences(features_scaled)

        if len(X) == 0:
            return {'probability': 0.0, 'confidence': 0.0, 'risk_level': 'UNKNOWN',
                    'reason': 'Insufficient data'}

        preds = self.model.predict(X, verbose=0)
        if self.ensemble_models:
            all_p = [preds] + [em.model.predict(X, verbose=0) for em in self.ensemble_models]
            ep = np.array(all_p)
            mean_p, std_p = float(np.mean(ep)), float(np.std(ep))
            confidence = 1.0 - std_p
        else:
            mean_p = float(np.max(preds))
            confidence = float(np.mean(preds > 0.5))

        return {
            'probability': mean_p,
            'confidence': confidence,
            'risk_level': self._classify_risk(mean_p),
            'max_sequence_score': float(np.max(preds)),
            'avg_sequence_score': float(np.mean(preds)),
            'sequences_analyzed': len(X),
            'high_risk_sequences': int(np.sum(preds > 0.7)),
            'prediction_details': {
                'mean': float(np.mean(preds)), 'std': float(np.std(preds)),
                'min': float(np.min(preds)), 'max': float(np.max(preds)),
                'median': float(np.median(preds))
            }
        }

    def _classify_risk(self, prob: float) -> str:
        if prob >= 0.9: return 'CRITICAL'
        if prob >= 0.75: return 'HIGH'
        if prob >= 0.6: return 'MEDIUM-HIGH'
        if prob >= 0.4: return 'MEDIUM'
        if prob >= 0.2: return 'LOW-MEDIUM'
        return 'LOW'

    # ------------------------------------------------------------------
    # Burst / Temporal Analysis
    # ------------------------------------------------------------------
    def detect_burst_pattern(self, account_transactions: pd.DataFrame) -> dict:
        """Statistical dormancy-to-burst detection with composite scoring"""
        df = account_transactions.copy()
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')

        daily = df.groupby(df['timestamp'].dt.date).agg(
            tx_count=('amount', 'count'), tx_volume=('amount', 'sum'),
            tx_mean=('amount', 'mean'), tx_std=('amount', 'std'))
        all_dates = pd.date_range(daily.index.min(), daily.index.max())
        daily = daily.reindex(all_dates, fill_value=0)

        dormancy_periods, cur, start = [], 0, None
        for date, row in daily.iterrows():
            if row['tx_count'] == 0:
                if cur == 0: start = date
                cur += 1
            else:
                if cur >= 7:
                    dormancy_periods.append({'start': str(start), 'end': str(date), 'days': cur})
                cur = 0

        active = daily[daily['tx_count'] > 0]
        if len(active) > 0:
            mu = active['tx_count'].mean()
            sigma = active['tx_count'].std() if len(active) > 1 else 0
            threshold = mu + 2 * (sigma if sigma > 0 else mu)
            burst_days = active[active['tx_count'] > threshold]
            burst_after_dormancy = any(
                any(abs((bd - pd.Timestamp(d['end'])).days) <= 3 for d in dormancy_periods)
                for bd in burst_days.index)
        else:
            burst_days = pd.DataFrame()
            burst_after_dormancy = False

        max_d = int(daily['tx_count'].max())
        avg_d = float(daily['tx_count'].mean())

        if len(daily) >= 14:
            recent_v = daily['tx_count'].tail(7).mean()
            hist_v = daily['tx_count'].head(len(daily) - 7).mean()
            vel_change = float((recent_v - hist_v) / (hist_v + 1e-6))
        else:
            recent_v = hist_v = avg_d
            vel_change = 0.0

        score = (0.3 if dormancy_periods else 0) + \
                (0.3 if len(burst_days) > 0 else 0) + \
                (0.4 if burst_after_dormancy else 0)

        return {
            'dormancy_periods': dormancy_periods,
            'dormancy_count': len(dormancy_periods),
            'max_dormancy_days': max(d['days'] for d in dormancy_periods) if dormancy_periods else 0,
            'total_dormancy_days': sum(d['days'] for d in dormancy_periods),
            'burst_detected': len(burst_days) > 0,
            'burst_after_dormancy': burst_after_dormancy,
            'burst_days_count': len(burst_days),
            'max_daily_transactions': max_d, 'avg_daily_transactions': avg_d,
            'burst_ratio': float(max_d / (avg_d + 1e-6)),
            'velocity_change': vel_change,
            'recent_velocity': float(recent_v), 'historical_velocity': float(hist_v),
            'burst_score': score,
            'risk_assessment': 'HIGH' if score >= 0.7 else ('MEDIUM' if score >= 0.3 else 'LOW')
        }

    def analyze_temporal_patterns(self, account_transactions: pd.DataFrame) -> Dict:
        """Timing entropy, periodicity, off-hours ratio analysis"""
        df = account_transactions.copy()
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values('timestamp')

        hour_dist = df['timestamp'].dt.hour.value_counts(normalize=True)
        night_r = hour_dist.reindex(list(range(22, 24)) + list(range(0, 7)), fill_value=0).sum()
        dow_dist = df['timestamp'].dt.dayofweek.value_counts(normalize=True)
        weekend_r = dow_dist.reindex([5, 6], fill_value=0).sum()

        td = df['timestamp'].diff().dt.total_seconds().dropna() / 3600
        entropy = float(-np.sum(hour_dist * np.log2(hour_dist + 1e-10))) if len(hour_dist) else 0

        return {
            'night_transaction_ratio': float(night_r),
            'weekend_transaction_ratio': float(weekend_r),
            'avg_inter_arrival_hours': float(td.mean()) if len(td) else 0,
            'std_inter_arrival_hours': float(td.std()) if len(td) > 1 else 0,
            'min_inter_arrival_hours': float(td.min()) if len(td) else 0,
            'timing_entropy': entropy,
            'timing_regularity': 1.0 - min(entropy / 4.5, 1.0),
            'peak_hour': int(hour_dist.idxmax()) if len(hour_dist) else -1,
            'peak_day': int(dow_dist.idxmax()) if len(dow_dist) else -1,
            'transaction_span_days': float((df['timestamp'].max() - df['timestamp'].min()).total_seconds() / 86400)
        }

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------
    def get_model_summary(self) -> Dict:
        s = {
            'model_name': 'NexusShield MuleDetector v2.0',
            'architecture': 'Bi-LSTM + Multi-Head Attention' if self.use_attention else 'Bi-LSTM',
            'sequence_length': self.sequence_length, 'features_dim': self.features_dim,
            'is_trained': self.is_trained, 'ensemble_size': len(self.ensemble_models),
            'training_history': self.training_history
        }
        if self.model:
            s['total_parameters'] = int(self.model.count_params())
            s['layers'] = len(self.model.layers)
        return s

    def save_model(self, filepath: str):
        if self.model is not None:
            self.model.save(f"{filepath}_model.h5")
            joblib.dump(self.scaler, f"{filepath}_scaler.pkl")
            joblib.dump({
                'sequence_length': self.sequence_length,
                'features_dim': self.features_dim,
                'use_attention': self.use_attention,
                'training_history': self.training_history,
                'is_trained': self.is_trained
            }, f"{filepath}_metadata.pkl")
            for i, em in enumerate(self.ensemble_models):
                em.model.save(f"{filepath}_ensemble_{i}.h5")
            logger.info(f"Model saved to {filepath}")

    def load_model(self, filepath: str):
        self.model = load_model(f"{filepath}_model.h5")
        self.scaler = joblib.load(f"{filepath}_scaler.pkl")
        mp = f"{filepath}_metadata.pkl"
        if os.path.exists(mp):
            md = joblib.load(mp)
            self.sequence_length = md.get('sequence_length', self.sequence_length)
            self.features_dim = md.get('features_dim', self.features_dim)
            self.use_attention = md.get('use_attention', self.use_attention)
            self.training_history = md.get('training_history', {})
        self.is_trained = True
        i = 0
        while os.path.exists(f"{filepath}_ensemble_{i}.h5"):
            em = MuleDetectionLSTM(self.sequence_length, self.features_dim)
            em.model = load_model(f"{filepath}_ensemble_{i}.h5")
            em.scaler = self.scaler
            em.is_trained = True
            self.ensemble_models.append(em)
            i += 1
        logger.info(f"Model loaded from {filepath} ({len(self.ensemble_models)} ensemble models)")
