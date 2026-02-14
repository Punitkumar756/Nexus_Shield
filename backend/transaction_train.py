"""
Transaction-level training script for Nexus-Shield
Works with individual transactions rather than account aggregates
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
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, roc_curve
from sklearn.metrics import precision_score, recall_score, f1_score
import matplotlib.pyplot as plt
from collections import Counter

# Try to import NetworkX for graph analysis
try:
    import networkx as nx
    NETWORKX_AVAILABLE = True
except ImportError:
    print("Warning: NetworkX not available. Graph analysis will be skipped.")
    NETWORKX_AVAILABLE = False

class TransactionLevelTrainer:
    """Train models on individual transactions"""
    
    def __init__(self, csv_path: str):
        self.csv_path = csv_path
        self.data = None
        self.results = {}
        
    def load_and_preprocess_data(self):
        """Load and preprocess CSV data"""
        print(f"Loading data from: {self.csv_path}")
        
        # Load data
        self.data = pd.read_csv(self.csv_path)
        print(f"Loaded {len(self.data)} transactions")
        print(f"Columns: {list(self.data.columns)}")
        
        # Basic info
        print(f"Unique accounts: {self.data['account_id'].nunique()}")
        
        # Print label distribution
        if 'is_mule' in self.data.columns:
            mule_dist = self.data['is_mule'].value_counts()
            print(f"Label distribution:")
            print(f"  Normal transactions: {mule_dist.get(0.0, 0)} ({mule_dist.get(0.0, 0)/len(self.data)*100:.2f}%)")
            print(f"  Mule transactions: {mule_dist.get(1.0, 0)} ({mule_dist.get(1.0, 0)/len(self.data)*100:.2f}%)")
        
        # Convert timestamp
        self.data['timestamp'] = pd.to_datetime(self.data['timestamp'])
        
        # Feature engineering
        self.engineer_features()
        
    def engineer_features(self):
        """Create features from transaction data"""
        print("Engineering features...")
        
        # Temporal features
        self.data['hour'] = self.data['timestamp'].dt.hour
        self.data['day_of_week'] = self.data['timestamp'].dt.dayofweek
        self.data['is_weekend'] = (self.data['day_of_week'] >= 5).astype(int)
        self.data['month'] = self.data['timestamp'].dt.month
        self.data['is_night'] = ((self.data['hour'] >= 22) | (self.data['hour'] <= 6)).astype(int)
        
        # Amount features
        self.data['log_amount'] = np.log1p(self.data['amount'])
        self.data['amount_rounded'] = (self.data['amount'] % 1 == 0).astype(int)  # Round number indicator
        
        # Amount categories
        amount_percentiles = np.percentile(self.data['amount'], [25, 50, 75, 90, 95])
        self.data['amount_category'] = np.digitize(self.data['amount'], amount_percentiles)
        
        # Transaction type encoding
        le_txn_type = LabelEncoder()
        self.data['transaction_type_encoded'] = le_txn_type.fit_transform(
            self.data['transaction_type'].fillna('UNKNOWN')
        )
        
        # Account ID patterns (basic anonymization pattern detection)
        self.data['account_id_length'] = self.data['account_id'].astype(str).str.len()
        self.data['account_starts_with_C'] = self.data['account_id'].astype(str).str.startswith('C').astype(int)
        self.data['account_starts_with_M'] = self.data['account_id'].astype(str).str.startswith('M').astype(int)
        
        # To/From account patterns
        self.data['to_account_length'] = self.data['to_account_id'].astype(str).str.len()
        self.data['to_starts_with_C'] = self.data['to_account_id'].astype(str).str.startswith('C').astype(int)
        self.data['to_starts_with_M'] = self.data['to_account_id'].astype(str).str.startswith('M').astype(int)
        
        # Same account transaction (self-transfer)
        self.data['is_self_transfer'] = (
            self.data['account_id'] == self.data['to_account_id']
        ).astype(int)
        
        print(f"Created features. Dataset shape: {self.data.shape}")
        
    def prepare_ml_features(self):
        """Prepare features for machine learning"""
        
        # Feature columns for ML
        feature_columns = [
            'log_amount', 'hour', 'day_of_week', 'is_weekend', 'month', 'is_night',
            'transaction_type_encoded', 'amount_category', 'amount_rounded',
            'account_id_length', 'account_starts_with_C', 'account_starts_with_M',
            'to_account_length', 'to_starts_with_C', 'to_starts_with_M',
            'is_self_transfer'
        ]
        
        # Use only available columns
        available_features = [col for col in feature_columns 
                            if col in self.data.columns]
        
        print(f"Using {len(available_features)} features for ML")
        print(f"Features: {available_features}")
        
        # Prepare features and labels
        X = self.data[available_features].fillna(0)
        y = self.data['is_mule']
        
        print(f"ML dataset: {X.shape[0]} transactions, {X.shape[1]} features")
        print(f"Class distribution: {y.value_counts().to_dict()}")
        
        return X, y, available_features
        
    def train_ml_models(self):
        """Train scikit-learn models"""
        print("\n" + "="*50)
        print("TRAINING MACHINE LEARNING MODELS")
        print("="*50)
        
        # Prepare data
        X, y, feature_names = self.prepare_ml_features()
        
        if len(X) == 0:
            print("No data available for ML training")
            return False
            
        # Check class distribution
        class_counts = Counter(y)
        print(f"Class distribution: {dict(class_counts)}")
        
        if len(class_counts) < 2:
            print("Need at least 2 classes for classification")
            return False
        
        # Split data with stratification
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, 
            stratify=y
        )
        
        print(f"Train set: {len(X_train)} transactions")
        print(f"Test set: {len(X_test)} transactions")
        
        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # Train multiple models
        models = {
            'Random Forest': RandomForestClassifier(
                n_estimators=100, 
                random_state=42, 
                class_weight='balanced',  # Handle imbalanced classes
                max_depth=10
            ),
            'Gradient Boosting': GradientBoostingClassifier(
                n_estimators=100, 
                random_state=42,
                max_depth=6
            ),
            'Logistic Regression': LogisticRegression(
                random_state=42, 
                max_iter=1000,
                class_weight='balanced'  # Handle imbalanced classes
            )
        }
        
        model_results = {}
        
        for name, model in models.items():
            print(f"\nTraining {name}...")
            
            # Train model
            model.fit(X_train_scaled, y_train)
            
            # Predictions
            train_pred = model.predict(X_train_scaled)
            test_pred = model.predict(X_test_scaled)
            
            # Get probabilities
            if hasattr(model, 'predict_proba'):
                test_proba = model.predict_proba(X_test_scaled)[:, 1]
                train_proba = model.predict_proba(X_train_scaled)[:, 1]
            else:
                test_proba = test_pred
                train_proba = train_pred
            
            # Calculate detailed metrics
            test_precision = precision_score(y_test, test_pred, zero_division=0)
            test_recall = recall_score(y_test, test_pred, zero_division=0)
            test_f1 = f1_score(y_test, test_pred, zero_division=0)
            
            # Classification reports
            train_report = classification_report(y_train, train_pred, output_dict=True, zero_division=0)
            test_report = classification_report(y_test, test_pred, output_dict=True, zero_division=0)
            
            # Confusion matrix
            cm = confusion_matrix(y_test, test_pred)
            
            # Store results
            model_results[name] = {
                'train_accuracy': train_report['accuracy'],
                'test_accuracy': test_report['accuracy'],
                'test_precision': test_precision,
                'test_recall': test_recall,
                'test_f1': test_f1,
                'test_report': test_report,
                'confusion_matrix': cm.tolist(),
                'model': model
            }
            
            # AUC calculation
            try:
                auc_score = roc_auc_score(y_test, test_proba)
                model_results[name]['test_auc'] = auc_score
            except ValueError as e:
                print(f"Could not calculate AUC for {name}: {e}")
                model_results[name]['test_auc'] = None
            
            # Print metrics
            print(f"{name} Results:")
            print(f"  Test Accuracy: {test_report['accuracy']:.4f}")
            print(f"  Test Precision: {test_precision:.4f}")
            print(f"  Test Recall: {test_recall:.4f}")
            print(f"  Test F1-Score: {test_f1:.4f}")
            if model_results[name]['test_auc'] is not None:
                print(f"  Test AUC: {model_results[name]['test_auc']:.4f}")
            
            print(f"  Confusion Matrix:")
            print(f"    TN: {cm[0,0]}, FP: {cm[0,1]}")
            print(f"    FN: {cm[1,0]}, TP: {cm[1,1]}")
        
        self.results['ml_models'] = model_results
        self.results['feature_names'] = feature_names
        
        # Feature importance for best model (by F1 score)
        best_model_name = max(model_results.keys(), 
                             key=lambda k: model_results[k]['test_f1'])
        best_model = model_results[best_model_name]['model']
        
        print(f"\nBest Model: {best_model_name} (F1: {model_results[best_model_name]['test_f1']:.4f})")
        
        if hasattr(best_model, 'feature_importances_'):
            importances = best_model.feature_importances_
            feature_importance = dict(zip(feature_names, importances))
            
            print(f"\nTop 10 Important Features ({best_model_name}):")
            sorted_features = sorted(feature_importance.items(), 
                                   key=lambda x: x[1], reverse=True)[:10]
            for feature, importance in sorted_features:
                print(f"  {feature}: {importance:.4f}")
            
            self.results['feature_importance'] = feature_importance
        
        return True
    
    def analyze_network(self):
        """Perform network analysis if NetworkX is available"""
        if not NETWORKX_AVAILABLE:
            print("Skipping network analysis - NetworkX not available")
            return False
            
        print("\n" + "="*50)
        print("NETWORK ANALYSIS")
        print("="*50)
        
        try:
            # Create network graph from transactions
            G = nx.DiGraph()
            
            # Add edges for each transaction
            for _, row in self.data.iterrows():
                # Only add edges where from and to accounts are different
                if (pd.notna(row['from_account_id']) and 
                    pd.notna(row['to_account_id']) and
                    row['from_account_id'] != row['to_account_id']):
                    
                    G.add_edge(
                        str(row['from_account_id']), 
                        str(row['to_account_id']),
                        amount=row['amount'],
                        timestamp=row['timestamp'],
                        is_mule=row['is_mule']
                    )
            
            print(f"Network: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
            
            if G.number_of_nodes() == 0:
                print("Empty network - no analysis possible")
                return False
            
            # Basic network statistics
            print("Calculating network statistics...")
            
            # Degree statistics
            in_degrees = dict(G.in_degree())
            out_degrees = dict(G.out_degree())
            
            print(f"Average in-degree: {np.mean(list(in_degrees.values())):.2f}")
            print(f"Average out-degree: {np.mean(list(out_degrees.values())):.2f}")
            
            # Find nodes with high degrees
            high_in_degree_nodes = [
                node for node, degree in in_degrees.items() 
                if degree > np.percentile(list(in_degrees.values()), 95)
            ]
            
            high_out_degree_nodes = [
                node for node, degree in out_degrees.items() 
                if degree > np.percentile(list(out_degrees.values()), 95)
            ]
            
            print(f"High in-degree nodes (top 5%): {len(high_in_degree_nodes)}")
            print(f"High out-degree nodes (top 5%): {len(high_out_degree_nodes)}")
            
            # Analyze mule account patterns in network
            mule_transactions = self.data[self.data['is_mule'] == 1]
            if len(mule_transactions) > 0:
                mule_accounts = set(mule_transactions['account_id'].unique())
                mule_to_accounts = set(mule_transactions['to_account_id'].unique())
                
                print(f"Mule accounts in network: {len(mule_accounts)}")
                print(f"Accounts receiving from mules: {len(mule_to_accounts)}")
                
                # Check if mule accounts have unusual network patterns
                mule_in_degrees = [in_degrees.get(str(acc), 0) for acc in mule_accounts]
                mule_out_degrees = [out_degrees.get(str(acc), 0) for acc in mule_accounts]
                
                normal_accounts = set(self.data[self.data['is_mule'] == 0]['account_id'].unique())
                normal_in_degrees = [in_degrees.get(str(acc), 0) for acc in normal_accounts if str(acc) in in_degrees]
                normal_out_degrees = [out_degrees.get(str(acc), 0) for acc in normal_accounts if str(acc) in out_degrees]
                
                if mule_in_degrees and normal_in_degrees:
                    print(f"Average mule in-degree: {np.mean(mule_in_degrees):.2f}")
                    print(f"Average normal in-degree: {np.mean(normal_in_degrees):.2f}")
                
                if mule_out_degrees and normal_out_degrees:
                    print(f"Average mule out-degree: {np.mean(mule_out_degrees):.2f}")
                    print(f"Average normal out-degree: {np.mean(normal_out_degrees):.2f}")
            
            # Store network results
            self.results['network_analysis'] = {
                'num_nodes': G.number_of_nodes(),
                'num_edges': G.number_of_edges(),
                'avg_in_degree': np.mean(list(in_degrees.values())),
                'avg_out_degree': np.mean(list(out_degrees.values())),
                'high_in_degree_nodes': len(high_in_degree_nodes),
                'high_out_degree_nodes': len(high_out_degree_nodes)
            }
            
            return True
                
        except Exception as e:
            print(f"Error in network analysis: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def save_results(self):
        """Save training results"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Create output directory
        output_dir = Path("training_results")
        output_dir.mkdir(exist_ok=True)
        
        # Save results to JSON
        results_path = output_dir / f"transaction_training_results_{timestamp}.json"
        
        # Convert non-serializable objects
        serializable_results = {}
        for key, value in self.results.items():
            if key == 'ml_models':
                # Don't save the actual model objects, just metrics
                serializable_results[key] = {
                    name: {k: v for k, v in model_data.items() if k != 'model'}
                    for name, model_data in value.items()
                }
            else:
                serializable_results[key] = value
                
        with open(results_path, 'w') as f:
            json.dump(serializable_results, f, indent=2, default=str)
        
        print(f"\nResults saved to: {results_path}")
        return str(results_path)
    
    def run_training(self):
        """Run complete training pipeline"""
        print("🚀 Starting Transaction-Level Nexus-Shield Training")
        print("="*60)
        
        try:
            # Load and preprocess data
            self.load_and_preprocess_data()
            
            # Train ML models
            ml_success = self.train_ml_models()
            
            # Network analysis
            network_success = self.analyze_network()
            
            # Save results
            if ml_success or network_success:
                results_path = self.save_results()
                
                print("\n" + "="*60)
                print("🎉 TRAINING COMPLETED SUCCESSFULLY!")
                print("="*60)
                
                # Print summary
                if ml_success and 'ml_models' in self.results:
                    best_model = max(
                        self.results['ml_models'].items(),
                        key=lambda x: x[1]['test_f1']  # Use F1 score for imbalanced data
                    )
                    print(f"Best Model: {best_model[0]}")
                    print(f"Best F1-Score: {best_model[1]['test_f1']:.4f}")
                    print(f"Best Accuracy: {best_model[1]['test_accuracy']:.4f}")
                    if best_model[1]['test_auc'] is not None:
                        print(f"Best AUC: {best_model[1]['test_auc']:.4f}")
                
                if network_success and 'network_analysis' in self.results:
                    network_stats = self.results['network_analysis']
                    print(f"Network Analysis: {network_stats['num_nodes']} nodes, {network_stats['num_edges']} edges")
                
                return True
            else:
                print("❌ Training failed")
                return False
                
        except Exception as e:
            print(f"❌ Training failed with error: {e}")
            import traceback
            traceback.print_exc()
            return False

def main():
    """Main function"""
    parser = argparse.ArgumentParser(description='Transaction-Level Nexus-Shield Training')
    parser.add_argument('csv_path', help='Path to CSV dataset file')
    
    args = parser.parse_args()
    
    # Check if file exists
    if not os.path.exists(args.csv_path):
        print(f"Error: CSV file not found: {args.csv_path}")
        return
    
    # Run training
    trainer = TransactionLevelTrainer(args.csv_path)
    success = trainer.run_training()
    
    if success:
        print("\n✅ Training completed successfully!")
    else:
        print("\n❌ Training failed!")

if __name__ == "__main__":
    main()