"""
Train Nexus-Shield models from CSV dataset
Supports both LSTM and Graph Analytics training from CSV files
"""

import pandas as pd
import numpy as np
import os
import sys
import argparse
import json
from datetime import datetime
from pathlib import Path
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, roc_curve
import matplotlib.pyplot as plt
import seaborn as sns

# Add backend to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ml.lstm_model import MuleDetectionLSTM
from ml.graph_analytics import TransactionNetworkAnalyzer

class CSVModelTrainer:
    """Train models from CSV dataset"""
    
    def __init__(self, csv_path: str, config: dict = None):
        """
        Initialize trainer with CSV data
        
        Args:
            csv_path: Path to CSV file
            config: Training configuration dictionary
        """
        self.csv_path = csv_path
        self.config = config or self.get_default_config()
        
        # Initialize models
        self.lstm_model = MuleDetectionLSTM()
        self.graph_analyzer = TransactionNetworkAnalyzer()
        
        # Data storage
        self.data = None
        self.processed_data = None
        
        # Results storage
        self.results = {
            'lstm_metrics': {},
            'graph_metrics': {},
            'training_history': {},
            'model_paths': {}
        }
    
    def get_default_config(self):
        """Get default training configuration"""
        return {
            'lstm': {
                'sequence_length': 30,
                'batch_size': 32,
                'epochs': 100,
                'validation_split': 0.2,
                'early_stopping_patience': 10,
                'learning_rate': 0.001
            },
            'data': {
                'test_size': 0.2,
                'random_state': 42,
                'min_transactions_per_account': 10,
                'max_sequence_length': 50
            },
            'features': {
                'amount_features': True,
                'temporal_features': True,
                'categorical_features': True,
                'derived_features': True
            },
            'output': {
                'model_dir': './trained_models',
                'results_dir': './training_results',
                'save_plots': True,
                'save_metrics': True
            }
        }
    
    def load_csv_data(self):
        """Load and validate CSV data"""
        print(f"Loading CSV data from: {self.csv_path}")
        
        try:
            self.data = pd.read_csv(self.csv_path)
            print(f"Loaded {len(self.data)} records")
            
            # Display basic info
            print(f"Columns: {list(self.data.columns)}")
            print(f"Shape: {self.data.shape}")
            
            # Validate required columns
            self.validate_csv_format()
            
            return True
            
        except Exception as e:
            print(f"Error loading CSV: {e}")
            return False
    
    def validate_csv_format(self):
        """Validate CSV has required columns"""
        required_columns = [
            'account_id', 'amount', 'timestamp', 'transaction_type'
        ]
        
        optional_columns = [
            'from_account_id', 'to_account_id', 'is_mule', 'risk_score'
        ]
        
        missing_required = [col for col in required_columns if col not in self.data.columns]
        
        if missing_required:
            print(f"Missing required columns: {missing_required}")
            print("\nRequired CSV format:")
            print("- account_id: Account identifier")
            print("- amount: Transaction amount")
            print("- timestamp: Transaction timestamp")
            print("- transaction_type: Type of transaction")
            print("\nOptional columns:")
            print("- from_account_id: Source account (for network analysis)")
            print("- to_account_id: Destination account (for network analysis)")
            print("- is_mule: Boolean label (0/1) for supervised training")
            print("- risk_score: Pre-calculated risk score")
            raise ValueError("CSV format validation failed")
        
        # Check for label column
        if 'is_mule' not in self.data.columns:
            print("Warning: 'is_mule' column not found. Training will be unsupervised.")
            self.data['is_mule'] = 0  # Default to non-mule
        
        # Auto-generate missing network columns if not present
        if 'from_account_id' not in self.data.columns:
            print("Info: Generating 'from_account_id' from 'account_id'")
            self.data['from_account_id'] = self.data['account_id']
        
        if 'to_account_id' not in self.data.columns:
            print("Info: Generating random 'to_account_id' for network analysis")
            unique_accounts = self.data['account_id'].unique()
            np.random.seed(42)
            self.data['to_account_id'] = np.random.choice(unique_accounts, len(self.data))
        
        print("✓ CSV format validation passed")
    
    def preprocess_data(self):
        """Preprocess data for model training"""
        print("Preprocessing data...")
        
        # Convert timestamp column
        self.data['timestamp'] = pd.to_datetime(self.data['timestamp'])
        
        # Sort by account and timestamp
        self.data = self.data.sort_values(['account_id', 'timestamp'])
        
        # Feature engineering
        self.data = self.engineer_features(self.data)
        
        # Filter accounts with minimum transactions
        min_txns = self.config['data']['min_transactions_per_account']
        account_counts = self.data['account_id'].value_counts()
        valid_accounts = account_counts[account_counts >= min_txns].index
        
        print(f"Filtering accounts with minimum {min_txns} transactions")
        print(f"Accounts before filtering: {len(account_counts)}")
        print(f"Accounts after filtering: {len(valid_accounts)}")
        
        self.processed_data = self.data[self.data['account_id'].isin(valid_accounts)].copy()
        
        print(f"Final dataset size: {len(self.processed_data)} transactions")
        print(f"Unique accounts: {self.processed_data['account_id'].nunique()}")
        
        if 'is_mule' in self.processed_data.columns:
            mule_distribution = self.processed_data['is_mule'].value_counts()
            print(f"Label distribution: {mule_distribution.to_dict()}")
    
    def engineer_features(self, df):
        """Engineer features for model training"""
        print("Engineering features...")
        
        df = df.copy()
        
        if self.config['features']['temporal_features']:
            # Temporal features
            df['hour'] = df['timestamp'].dt.hour
            df['day_of_week'] = df['timestamp'].dt.dayofweek
            df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
            df['month'] = df['timestamp'].dt.month
        
        if self.config['features']['amount_features']:
            # Amount-based features
            df['log_amount'] = np.log1p(df['amount'])
            
            # Amount categories
            df['amount_category'] = pd.cut(
                df['amount'], 
                bins=[0, 100, 1000, 10000, float('inf')],
                labels=['small', 'medium', 'large', 'very_large']
            )
        
        if self.config['features']['derived_features']:
            # Account-level aggregated features
            account_features = df.groupby('account_id').agg({
                'amount': ['mean', 'std', 'min', 'max', 'count'],
                'timestamp': lambda x: (x.max() - x.min()).total_seconds() / 86400  # Active days
            }).round(4)
            
            # Flatten column names
            account_features.columns = [
                f"account_{col[0]}_{col[1]}" if col[1] else f"account_{col[0]}"
                for col in account_features.columns
            ]
            
            # Merge back to main dataframe
            df = df.merge(account_features, left_on='account_id', right_index=True, how='left')
        
        if self.config['features']['categorical_features']:
            # Encode categorical features
            le_txn_type = LabelEncoder()
            df['transaction_type_encoded'] = le_txn_type.fit_transform(df['transaction_type'])
            
            if 'amount_category' in df.columns:
                le_amount_cat = LabelEncoder()
                df['amount_category_encoded'] = le_amount_cat.fit_transform(df['amount_category'])
        
        return df
    
    def prepare_lstm_data(self):
        """Prepare data for LSTM training"""
        print("Preparing LSTM sequences...")
        
        # Group by account
        account_groups = self.processed_data.groupby('account_id')
        
        sequences = []
        labels = []
        account_ids = []
        
        feature_columns = [
            'log_amount', 'hour', 'day_of_week', 'is_weekend', 'month',
            'transaction_type_encoded', 'amount_category_encoded'
        ]
        
        # Add account-level features
        account_feature_columns = [col for col in self.processed_data.columns 
                                 if col.startswith('account_')]
        feature_columns.extend(account_feature_columns)
        
        # Remove any missing columns
        feature_columns = [col for col in feature_columns 
                         if col in self.processed_data.columns]
        
        print(f"Using features: {feature_columns}")
        
        seq_length = self.config['lstm']['sequence_length']
        
        for account_id, group in account_groups:
            if len(group) < seq_length:
                continue
            
            # Sort by timestamp
            group = group.sort_values('timestamp')
            
            # Extract features
            features = group[feature_columns].values
            
            # Create sequences
            for i in range(len(features) - seq_length + 1):
                sequence = features[i:i + seq_length]
                
                # Handle NaN values
                if np.isnan(sequence).any():
                    sequence = np.nan_to_num(sequence, 0)
                
                sequences.append(sequence)
                
                # Label (use the label from the account, not individual transactions)
                label = group['is_mule'].iloc[0] if 'is_mule' in group.columns else 0
                labels.append(label)
                account_ids.append(account_id)
        
        sequences = np.array(sequences)
        labels = np.array(labels)
        
        print(f"Generated {len(sequences)} sequences")
        print(f"Sequence shape: {sequences.shape}")
        print(f"Feature count: {len(feature_columns)}")
        
        if len(np.unique(labels)) > 1:
            print(f"Label distribution: {np.bincount(labels)}")
        
        return sequences, labels, account_ids, feature_columns
    
    def train_lstm_model(self):
        """Train LSTM model"""
        print("\n" + "="*50)
        print("TRAINING LSTM MODEL")
        print("="*50)
        
        # Prepare data
        sequences, labels, account_ids, feature_names = self.prepare_lstm_data()
        
        if len(sequences) == 0:
            print("No sequences generated. Check data and sequence length.")
            return False
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            sequences, labels,
            test_size=self.config['data']['test_size'],
            random_state=self.config['data']['random_state'],
            stratify=labels if len(np.unique(labels)) > 1 else None
        )
        
        print(f"Training set: {X_train.shape[0]} sequences")
        print(f"Test set: {X_test.shape[0]} sequences")
        
        # Train model
        history = self.lstm_model.train(
            X_train, y_train,
            epochs=self.config['lstm']['epochs'],
            batch_size=self.config['lstm']['batch_size'],
            validation_split=self.config['lstm']['validation_split']
        )
        
        # Evaluate model
        train_predictions = self.lstm_model.model.predict(X_train)
        test_predictions = self.lstm_model.model.predict(X_test)
        
        # Convert probabilities to binary predictions
        train_pred_binary = (train_predictions > 0.5).astype(int).flatten()
        test_pred_binary = (test_predictions > 0.5).astype(int).flatten()
        
        # Calculate metrics
        train_report = classification_report(y_train, train_pred_binary, output_dict=True)
        test_report = classification_report(y_test, test_pred_binary, output_dict=True)
        
        # Store results
        self.results['lstm_metrics'] = {
            'train_accuracy': train_report['accuracy'],
            'test_accuracy': test_report['accuracy'],
            'train_report': train_report,
            'test_report': test_report,
            'feature_names': feature_names
        }
        
        if len(np.unique(y_test)) > 1:
            train_auc = roc_auc_score(y_train, train_predictions)
            test_auc = roc_auc_score(y_test, test_predictions)
            self.results['lstm_metrics']['train_auc'] = train_auc
            self.results['lstm_metrics']['test_auc'] = test_auc
        
        self.results['training_history'] = history.history
        
        print(f"\nLSTM Training Results:")
        print(f"Training Accuracy: {train_report['accuracy']:.4f}")
        print(f"Test Accuracy: {test_report['accuracy']:.4f}")
        
        if 'test_auc' in self.results['lstm_metrics']:
            print(f"Test AUC: {self.results['lstm_metrics']['test_auc']:.4f}")
        
        return True
    
    def train_graph_model(self):
        """Train/analyze graph model"""
        print("\n" + "="*50)
        print("GRAPH NETWORK ANALYSIS")
        print("="*50)
        
        # Check if we have network data
        if 'from_account_id' not in self.processed_data.columns or \
           'to_account_id' not in self.processed_data.columns:
            print("Network columns not available. Skipping graph analysis.")
            return False
        
        # Perform network analysis
        try:
            network_results = self.graph_analyzer.analyze_mule_network(self.processed_data)
            
            # Store results
            self.results['graph_metrics'] = {
                'network_stats': network_results['network_stats'],
                'high_risk_accounts': len(network_results['high_risk_accounts']),
                'suspicious_paths': len(network_results['suspicious_paths']),
                'communities': len(set(network_results['communities'].values()))
            }
            
            print(f"Graph Analysis Results:")
            print(f"Network nodes: {network_results['network_stats']['num_nodes']}")
            print(f"Network edges: {network_results['network_stats']['num_edges']}")
            print(f"High-risk accounts: {len(network_results['high_risk_accounts'])}")
            print(f"Suspicious paths: {len(network_results['suspicious_paths'])}")
            print(f"Communities detected: {len(set(network_results['communities'].values()))}")
            
            return True
            
        except Exception as e:
            print(f"Error in graph analysis: {e}")
            return False
    
    def save_models(self):
        """Save trained models"""
        print("\nSaving trained models...")
        
        # Create output directory
        model_dir = Path(self.config['output']['model_dir'])
        model_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Save LSTM model
        if self.lstm_model.model is not None:
            lstm_path = model_dir / f"lstm_model_{timestamp}.h5"
            self.lstm_model.save_model(str(lstm_path))
            self.results['model_paths']['lstm'] = str(lstm_path)
            print(f"LSTM model saved: {lstm_path}")
        
        # Save training results
        results_dir = Path(self.config['output']['results_dir'])
        results_dir.mkdir(parents=True, exist_ok=True)
        
        results_path = results_dir / f"training_results_{timestamp}.json"
        with open(results_path, 'w') as f:
            json.dump(self.results, f, indent=2, default=str)
        print(f"Training results saved: {results_path}")
        
        return str(results_path)
    
    def generate_plots(self):
        """Generate training plots"""
        if not self.config['output']['save_plots']:
            return
        
        print("Generating training plots...")
        
        results_dir = Path(self.config['output']['results_dir'])
        results_dir.mkdir(parents=True, exist_ok=True)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Plot training history
        if 'training_history' in self.results and self.results['training_history']:
            history = self.results['training_history']
            
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4))
            
            # Loss plot
            ax1.plot(history['loss'], label='Training Loss')
            if 'val_loss' in history:
                ax1.plot(history['val_loss'], label='Validation Loss')
            ax1.set_title('Model Loss')
            ax1.set_xlabel('Epoch')
            ax1.set_ylabel('Loss')
            ax1.legend()
            
            # Accuracy plot
            if 'accuracy' in history:
                ax2.plot(history['accuracy'], label='Training Accuracy') 
                if 'val_accuracy' in history:
                    ax2.plot(history['val_accuracy'], label='Validation Accuracy')
                ax2.set_title('Model Accuracy')
                ax2.set_xlabel('Epoch')
                ax2.set_ylabel('Accuracy')
                ax2.legend()
            
            plt.tight_layout()
            plot_path = results_dir / f"training_history_{timestamp}.png"
            plt.savefig(plot_path, dpi=300, bbox_inches='tight')
            plt.close()
            
            print(f"Training history plot saved: {plot_path}")
    
    def run_training(self):
        """Run complete training pipeline"""
        print("🚀 Starting Nexus-Shield Model Training")
        print("="*60)
        
        # Load data
        if not self.load_csv_data():
            return False
        
        # Preprocess data
        self.preprocess_data()
        
        # Train LSTM model
        lstm_success = self.train_lstm_model()
        
        # Train graph model
        graph_success = self.train_graph_model()
        
        # Save models and results
        if lstm_success or graph_success:
            results_path = self.save_models()
            self.generate_plots()
            
            print("\n" + "="*60)
            print("🎉 TRAINING COMPLETED SUCCESSFULLY!")
            print("="*60)
            print(f"Results saved to: {results_path}")
            
            if lstm_success:
                metrics = self.results['lstm_metrics']
                print(f"LSTM Test Accuracy: {metrics['test_accuracy']:.4f}")
                if 'test_auc' in metrics:
                    print(f"LSTM Test AUC: {metrics['test_auc']:.4f}")
            
            if graph_success:
                graph_metrics = self.results['graph_metrics']  
                print(f"High-risk accounts identified: {graph_metrics['high_risk_accounts']}")
            
            return True
        else:
            print("❌ Training failed")
            return False


def main():
    """Main training script"""
    parser = argparse.ArgumentParser(description='Train Nexus-Shield models from CSV data')
    parser.add_argument('csv_path', help='Path to CSV dataset file')
    parser.add_argument('--config', help='Path to training configuration JSON')
    parser.add_argument('--sequence-length', type=int, default=30, help='LSTM sequence length')
    parser.add_argument('--epochs', type=int, default=100, help='Training epochs')
    parser.add_argument('--batch-size', type=int, default=32, help='Batch size')
    parser.add_argument('--output-dir', default='./trained_models', help='Output directory for models')
    
    args = parser.parse_args()
    
    # Load configuration
    if args.config and os.path.exists(args.config):
        with open(args.config, 'r') as f:
            config = json.load(f)
    else:
        config = {}
    
    # Override config with command line arguments
    config.setdefault('lstm', {})
    config['lstm']['sequence_length'] = args.sequence_length
    config['lstm']['epochs'] = args.epochs
    config['lstm']['batch_size'] = args.batch_size
    
    config.setdefault('output', {})
    config['output']['model_dir'] = args.output_dir
    
    # Check if CSV file exists
    if not os.path.exists(args.csv_path):
        print(f"Error: CSV file not found: {args.csv_path}")
        return
    
    # Run training
    trainer = CSVModelTrainer(args.csv_path, config)
    success = trainer.run_training()
    
    if success:
        print("\n✅ Training pipeline completed successfully!")
    else:
        print("\n❌ Training pipeline failed!")


if __name__ == "__main__":
    main()