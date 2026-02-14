import numpy as np
import pandas as pd
from tensorflow.keras.models import Model, load_model
from tensorflow.keras.layers import LSTM, Bidirectional, Dense, Dropout, Input, BatchNormalization
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
from sklearn.preprocessing import MinMaxScaler, StandardScaler
from sklearn.metrics import classification_report, confusion_matrix
import joblib
from typing import Tuple, List, Optional
import os
from datetime import datetime, timedelta

class MuleDetectionLSTM:
    """
    Bi-Directional LSTM for Mule Account Detection
    
    Analyzes time-series patterns to identify accounts that:
    1. Show dormancy followed by burst activity
    2. Exhibit unusual transaction patterns
    3. Have suspicious velocity characteristics
    """
    
    def __init__(self, sequence_length: int = 30, features_dim: int = 10):
        self.sequence_length = sequence_length
        self.features_dim = features_dim
        self.model = None
        self.scaler = StandardScaler()
        self.is_trained = False
        
    def build_model(self) -> Model:
        """Build the bi-directional LSTM architecture"""
        
        # Input layer
        inputs = Input(shape=(self.sequence_length, self.features_dim))
        
        # First Bi-LSTM layer
        x = Bidirectional(LSTM(128, return_sequences=True, dropout=0.2))(inputs)
        x = BatchNormalization()(x)
        
        # Second Bi-LSTM layer
        x = Bidirectional(LSTM(64, return_sequences=True, dropout=0.2))(x)
        x = BatchNormalization()(x)
        
        # Third Bi-LSTM layer (final)
        x = Bidirectional(LSTM(32, dropout=0.2))(x)
        x = BatchNormalization()(x)
        
        # Dense layers
        x = Dense(64, activation='relu')(x)
        x = Dropout(0.3)(x)
        
        x = Dense(32, activation='relu')(x)
        x = Dropout(0.2)(x)
        
        # Output layer (sigmoid for binary classification)
        outputs = Dense(1, activation='sigmoid')(x)
        
        model = Model(inputs=inputs, outputs=outputs)
        
        # Compile model
        model.compile(
            optimizer=Adam(learning_rate=0.001),
            loss='binary_crossentropy',
            metrics=['accuracy', 'precision', 'recall']
        )
        
        self.model = model
        return model
    
    def prepare_features(self, transactions_df: pd.DataFrame) -> np.ndarray:
        """
        Prepare time-series features from transaction data
        
        Features include:
        1. Transaction amount (normalized)
        2. Time since last transaction
        3. Transaction velocity (count per hour)
        4. Amount velocity (total per hour)
        5. Transaction type encoding
        6. Day of week encoding
        7. Hour of day encoding
        8. Account balance (if available)
        9. Risk indicators
        10. Graph centrality measures
        """
        
        features = []
        
        # Sort by timestamp
        transactions_df = transactions_df.sort_values('timestamp')
        
        # Calculate time-based features
        transactions_df['hour'] = pd.to_datetime(transactions_df['timestamp']).dt.hour
        transactions_df['day_of_week'] = pd.to_datetime(transactions_df['timestamp']).dt.dayofweek
        transactions_df['amount_log'] = np.log1p(transactions_df['amount'])
        
        # Rolling window features
        transactions_df['amount_rolling_mean'] = transactions_df['amount'].rolling(window=5).mean()
        transactions_df['amount_rolling_std'] = transactions_df['amount'].rolling(window=5).std()
        
        # Velocity features
        transactions_df['time_diff'] = transactions_df['timestamp'].diff().dt.total_seconds() / 3600  # Hours
        transactions_df['velocity'] = 1 / (transactions_df['time_diff'] + 1e-6)  # Transactions per hour
        
        feature_columns = [
            'amount_log',
            'time_diff',
            'velocity',
            'hour',
            'day_of_week',
            'amount_rolling_mean',
            'amount_rolling_std',
            'risk_score',
            'velocity_score',
            'amount_zscore'
        ]
        
        # Fill NaN values
        for col in feature_columns:
            if col in transactions_df.columns:
                transactions_df[col] = transactions_df[col].fillna(0)
        
        return transactions_df[feature_columns].values
    
    def prepare_sequences(self, data: pd.DataFrame, sequence_length: int = 30, feature_columns: list = None) -> Tuple[np.ndarray, np.ndarray]:
        """
        Prepare sequences for LSTM training from transaction data
        
        Args:
            data: DataFrame with transaction data
            sequence_length: Length of each sequence
            feature_columns: List of feature column names to use
            
        Returns:
            Tuple of (sequences, labels)
        """
        sequences = []
        labels = []
        
        # Default feature columns if not provided
        if feature_columns is None:
            feature_columns = self._get_default_features(data)
        
        # Group by account
        for account_id, account_data in data.groupby('account_id'):
            if len(account_data) < sequence_length:
                continue
                
            # Sort by timestamp
            account_data = account_data.sort_values('timestamp')
            
            # Extract features using specified columns
            try:
                # Use only available feature columns
                available_features = [col for col in feature_columns if col in account_data.columns]
                if not available_features:
                    continue
                    
                feature_matrix = account_data[available_features].values
                
                # Handle NaN values
                feature_matrix = np.nan_to_num(feature_matrix, 0)
                
                # Create sequences from feature matrix
                for i in range(len(feature_matrix) - sequence_length + 1):
                    sequence = feature_matrix[i:i + sequence_length]
                    sequences.append(sequence)
                    
                    # Use account-level label (assume all transactions from same account have same label)
                    label = account_data['is_mule'].iloc[0] if 'is_mule' in account_data.columns else 0
                    labels.append(label)
                    
            except Exception as e:
                print(f"Error processing account {account_id}: {e}")
                continue
        
        if not sequences:
            print("Warning: No sequences generated")
            return np.array([]), np.array([])
            
        sequences = np.array(sequences)
        labels = np.array(labels)
        
        # Ensure sequences have consistent shape
        if len(sequences.shape) != 3:
            print(f"Warning: Unexpected sequence shape: {sequences.shape}")
            
        return sequences, labels
    
    def _get_default_features(self, data: pd.DataFrame) -> list:
        """Get default feature columns from data"""
        feature_columns = []
        
        # Amount-based features
        if 'amount' in data.columns:
            feature_columns.append('amount')
        if 'log_amount' in data.columns:
            feature_columns.append('log_amount')
            
        # Temporal features
        temporal_cols = ['hour', 'day_of_week', 'is_weekend', 'month']
        feature_columns.extend([col for col in temporal_cols if col in data.columns])
        
        # Categorical features
        categorical_cols = ['transaction_type_encoded', 'amount_category_encoded']
        feature_columns.extend([col for col in categorical_cols if col in data.columns])
        
        # Account-level features
        account_cols = [col for col in data.columns if col.startswith('account_')]
        feature_columns.extend(account_cols)
        
        return feature_columns
    
    def create_sequences(self, data: np.ndarray, labels: np.ndarray = None) -> Tuple[np.ndarray, np.ndarray]:
        """Create sequences for LSTM training/prediction"""
        
        sequences = []
        sequence_labels = []
        
        for i in range(len(data) - self.sequence_length + 1):
            sequences.append(data[i:i + self.sequence_length])
            if labels is not None:
                # Use the label from the last transaction in the sequence
                sequence_labels.append(labels[i + self.sequence_length - 1])
        
        X = np.array(sequences)
        y = np.array(sequence_labels) if labels is not None else None
        
        return X, y
    
    def train(self, training_data: pd.DataFrame, validation_data: pd.DataFrame = None):
        """Train the LSTM model"""
        
        # Prepare training features
        X_train_raw = self.prepare_features(training_data)
        y_train = training_data['is_mule'].values  # Assuming this column exists
        
        # Scale features
        X_train_scaled = self.scaler.fit_transform(X_train_raw)
        
        # Create sequences
        X_train, y_train_seq = self.create_sequences(X_train_scaled, y_train)
        
        # Prepare validation data if provided
        X_val, y_val_seq = None, None
        if validation_data is not None:
            X_val_raw = self.prepare_features(validation_data)
            y_val = validation_data['is_mule'].values
            X_val_scaled = self.scaler.transform(X_val_raw)
            X_val, y_val_seq = self.create_sequences(X_val_scaled, y_val)
        
        # Build model if not already built
        if self.model is None:
            self.build_model()
        
        # Callbacks
        callbacks = [
            EarlyStopping(monitor='val_loss', patience=10, restore_best_weights=True),
            ModelCheckpoint('best_mule_detection_model.h5', save_best_only=True, monitor='val_loss')
        ]
        
        # Train model
        history = self.model.fit(
            X_train, y_train_seq,
            validation_data=(X_val, y_val_seq) if X_val is not None else None,
            epochs=100,
            batch_size=32,
            callbacks=callbacks,
            verbose=1
        )
        
        self.is_trained = True
        return history
    
    def train(self, X_sequences: np.ndarray, y_labels: np.ndarray, epochs: int = 100, 
              batch_size: int = 32, validation_split: float = 0.2, **kwargs) -> any:
        """
        Train the LSTM model with pre-prepared sequences
        
        Args:
            X_sequences: Input sequences of shape (samples, sequence_length, features)
            y_labels: Labels of shape (samples,)
            epochs: Number of training epochs
            batch_size: Batch size for training
            validation_split: Fraction of data to use for validation
            
        Returns:
            Training history
        """
        
        if len(X_sequences) == 0:
            raise ValueError("No training sequences provided")
            
        # Build model if not already built
        if self.model is None:
            # Dynamically determine input shape from data
            input_shape = (X_sequences.shape[1], X_sequences.shape[2])
            self.sequence_length = X_sequences.shape[1]
            self.build_model(input_shape=input_shape)
        
        # Scale features if scaler is not fitted
        if not hasattr(self.scaler, 'scale_'):
            # Reshape for scaling (samples * sequence_length, features)
            X_reshaped = X_sequences.reshape(-1, X_sequences.shape[-1])
            self.scaler.fit(X_reshaped)
            
        # Apply scaling
        X_scaled = np.zeros_like(X_sequences)
        for i in range(len(X_sequences)):
            X_scaled[i] = self.scaler.transform(X_sequences[i])
        
        # Callbacks
        callbacks = [
            EarlyStopping(monitor='val_loss', patience=15, restore_best_weights=True),
            ReduceLROnPlateau(monitor='val_loss', factor=0.5, patience=10, min_lr=1e-7)
        ]
        
        # Train model
        print(f"Training with {len(X_scaled)} sequences...")
        print(f"Input shape: {X_scaled.shape}")
        print(f"Labels shape: {y_labels.shape}")
        
        history = self.model.fit(
            X_scaled, y_labels,
            epochs=epochs,
            batch_size=batch_size,
            validation_split=validation_split,
            callbacks=callbacks,
            verbose=1
        )
        
        self.is_trained = True
        return history
    
    def train_from_dataframe(self, training_data: pd.DataFrame, validation_data: pd.DataFrame = None):
        """Train the LSTM model from DataFrame (legacy method)"""
    
    def predict_mule_probability(self, account_transactions: pd.DataFrame) -> float:
        """Predict mule probability for a single account"""
        
        if not self.is_trained:
            raise ValueError("Model must be trained before making predictions")
        
        # Prepare features
        features = self.prepare_features(account_transactions)
        
        # Scale features
        features_scaled = self.scaler.transform(features)
        
        # Create sequences
        X, _ = self.create_sequences(features_scaled)
        
        if len(X) == 0:
            return 0.0  # Not enough data
        
        # Predict
        predictions = self.model.predict(X, verbose=0)
        
        # Return the maximum probability (most suspicious sequence)
        return float(np.max(predictions))
    
    def detect_burst_pattern(self, account_transactions: pd.DataFrame) -> dict:
        """Detect dormancy followed by burst activity pattern"""
        
        transactions_df = account_transactions.copy()
        transactions_df['timestamp'] = pd.to_datetime(transactions_df['timestamp'])
        transactions_df = transactions_df.sort_values('timestamp')
        
        # Calculate daily transaction counts
        daily_counts = transactions_df.groupby(transactions_df['timestamp'].dt.date).size()
        
        # Find dormancy periods (days with 0 transactions)
        all_dates = pd.date_range(daily_counts.index.min(), daily_counts.index.max())
        daily_counts_full = daily_counts.reindex(all_dates, fill_value=0)
        
        # Identify dormancy periods
        dormancy_threshold = 7  # 7 consecutive days of no activity
        dormancy_periods = []
        current_dormancy = 0
        
        for date, count in daily_counts_full.items():
            if count == 0:
                current_dormancy += 1
            else:
                if current_dormancy >= dormancy_threshold:
                    dormancy_periods.append(current_dormancy)
                current_dormancy = 0
        
        # Check for burst activity (high transaction frequency after dormancy)
        burst_detected = False
        max_daily_transactions = daily_counts_full.max()
        avg_daily_transactions = daily_counts_full.mean()
        
        if max_daily_transactions > avg_daily_transactions * 5:  # 5x average
            burst_detected = True
        
        return {
            'dormancy_periods': dormancy_periods,
            'max_dormancy_days': max(dormancy_periods) if dormancy_periods else 0,
            'burst_detected': burst_detected,
            'max_daily_transactions': int(max_daily_transactions),
            'avg_daily_transactions': float(avg_daily_transactions),
            'burst_ratio': float(max_daily_transactions / (avg_daily_transactions + 1e-6))
        }
    
    def save_model(self, filepath: str):
        """Save the trained model and scaler"""
        if self.model is not None:
            self.model.save(f"{filepath}_model.h5")
            joblib.dump(self.scaler, f"{filepath}_scaler.pkl")
        
    def load_model(self, filepath: str):
        """Load a trained model and scaler"""
        self.model = load_model(f"{filepath}_model.h5")
        self.scaler = joblib.load(f"{filepath}_scaler.pkl")
        self.is_trained = True