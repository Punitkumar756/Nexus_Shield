"""
Simplified training script for Nexus-Shield without TensorFlow dependency
Uses scikit-learn for basic ML and NetworkX for graph analytics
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
import matplotlib.pyplot as plt
import seaborn as sns

# Try to import NetworkX for graph analysis
try:
    import networkx as nx
    NETWORKX_AVAILABLE = True
except ImportError:
    print("Warning: NetworkX not available. Graph analysis will be skipped.")
    NETWORKX_AVAILABLE = False

class SimplifiedModelTrainer:
    """Train models using scikit-learn without TensorFlow"""
    
    def __init__(self, csv_path: str):
        self.csv_path = csv_path
        self.data = None
        self.processed_data = None
        self.results = {}
        
    def load_and_preprocess_data(self):
        """Load and preprocess CSV data"""
        print(f"Loading data from: {self.csv_path}")
        
        # Load data
        self.data = pd.read_csv(self.csv_path)
        print(f"Loaded {len(self.data)} records")
        print(f"Columns: {list(self.data.columns)}")
        
        # Basic preprocessing
        self.data['timestamp'] = pd.to_datetime(self.data['timestamp'])
        
        # Feature engineering
        self.engineer_features()
        
        # Filter accounts with multiple transactions
        account_counts = self.data['account_id'].value_counts()
        valid_accounts = account_counts[account_counts >= 2].index
        self.processed_data = self.data[self.data['account_id'].isin(valid_accounts)].copy()
        
        print(f"After filtering: {len(self.processed_data)} transactions")
        print(f"Unique accounts: {self.processed_data['account_id'].nunique()}")
        
        # Print label distribution
        if 'is_mule' in self.processed_data.columns:
            mule_dist = self.processed_data['is_mule'].value_counts()
            print(f"Label distribution: Normal={mule_dist.get(0, 0)}, Mule={mule_dist.get(1, 0)}")
        
    def engineer_features(self):
        """Create features for machine learning"""
        print("Engineering features...")
        
        # Temporal features
        self.data['hour'] = self.data['timestamp'].dt.hour
        self.data['day_of_week'] = self.data['timestamp'].dt.dayofweek
        self.data['is_weekend'] = (self.data['day_of_week'] >= 5).astype(int)
        self.data['month'] = self.data['timestamp'].dt.month
        
        # Amount features
        self.data['log_amount'] = np.log1p(self.data['amount'])
        
        # Amount categories
        self.data['amount_category'] = pd.cut(
            self.data['amount'], 
            bins=[0, 100, 1000, 10000, float('inf')],
            labels=[0, 1, 2, 3]
        ).astype(float)
        
        # Transaction type encoding
        le_txn_type = LabelEncoder()
        self.data['transaction_type_encoded'] = le_txn_type.fit_transform(
            self.data['transaction_type'].fillna('UNKNOWN')
        )
        
        # Account-level aggregated features
        print("Calculating account-level features...")
        account_features = self.data.groupby('account_id').agg({
            'amount': ['mean', 'std', 'min', 'max', 'count', 'sum'],
            'timestamp': lambda x: (x.max() - x.min()).total_seconds() / 86400,  # Active days
            'hour': ['mean', 'std'],
            'is_weekend': 'mean'
        }).round(4)
        
        # Flatten column names
        account_features.columns = [
            f"account_{col[0]}_{col[1]}" if col[1] else f"account_{col[0]}"
            for col in account_features.columns
        ]
        
        # Calculate velocity features
        account_features['velocity_txns_per_day'] = (
            account_features['account_amount_count'] / 
            (account_features['account_timestamp_<lambda>'] + 1)
        )
        
        account_features['velocity_amount_per_day'] = (
            account_features['account_amount_sum'] / 
            (account_features['account_timestamp_<lambda>'] + 1)
        )
        
        # Merge back to original data
        self.data = self.data.merge(
            account_features, 
            left_on='account_id', 
            right_index=True, 
            how='left'
        )
        
    def prepare_ml_features(self):
        """Prepare features for machine learning"""
        
        # Feature columns for ML
        feature_columns = [
            'log_amount', 'hour', 'day_of_week', 'is_weekend', 'month',
            'transaction_type_encoded', 'amount_category',
            'account_amount_mean', 'account_amount_std', 'account_amount_count',
            'account_amount_sum', 'account_hour_mean', 'account_is_weekend_mean',
            'velocity_txns_per_day', 'velocity_amount_per_day'
        ]
        
        # Use only available columns
        available_features = [col for col in feature_columns 
                            if col in self.processed_data.columns]
        
        print(f"Using {len(available_features)} features for ML")
        
        # Get account-level data (one row per account)
        account_data = self.processed_data.groupby('account_id').agg({
            'is_mule': 'first',  # Use the first label (should be same for all transactions from same account)
            **{col: 'first' for col in available_features}
        }).reset_index()
        
        # Prepare features and labels
        X = account_data[available_features].fillna(0)
        y = account_data['is_mule']
        
        print(f"ML dataset: {X.shape[0]} accounts, {X.shape[1]} features")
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
            
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, 
            stratify=y if len(y.unique()) > 1 else None
        )
        
        # Scale features
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_test_scaled = scaler.transform(X_test)
        
        # Train multiple models
        models = {
            'Random Forest': RandomForestClassifier(n_estimators=100, random_state=42),
            'Gradient Boosting': GradientBoostingClassifier(n_estimators=100, random_state=42),
            'Logistic Regression': LogisticRegression(random_state=42, max_iter=1000)
        }
        
        model_results = {}
        
        for name, model in models.items():
            print(f"\nTraining {name}...")
            
            # Train model
            model.fit(X_train_scaled, y_train)
            
            # Predictions
            train_pred = model.predict(X_train_scaled)
            test_pred = model.predict(X_test_scaled)
            
            # Get probabilities if available
            if hasattr(model, 'predict_proba'):
                test_proba = model.predict_proba(X_test_scaled)[:, 1]
            else:
                test_proba = test_pred
            
            # Calculate metrics
            train_report = classification_report(y_train, train_pred, output_dict=True)
            test_report = classification_report(y_test, test_pred, output_dict=True)
            
            # Store results
            model_results[name] = {
                'train_accuracy': train_report['accuracy'],
                'test_accuracy': test_report['accuracy'],
                'test_report': test_report,
                'model': model
            }
            
            # AUC if binary classification
            if len(np.unique(y_test)) > 1:
                auc_score = roc_auc_score(y_test, test_proba)
                model_results[name]['test_auc'] = auc_score
            
            print(f"{name} - Test Accuracy: {test_report['accuracy']:.4f}")
            if 'test_auc' in model_results[name]:
                print(f"{name} - Test AUC: {model_results[name]['test_auc']:.4f}")
        
        self.results['ml_models'] = model_results
        self.results['feature_names'] = feature_names
        
        # Feature importance for best model
        best_model_name = max(model_results.keys(), 
                             key=lambda k: model_results[k]['test_accuracy'])
        best_model = model_results[best_model_name]['model']
        
        if hasattr(best_model, 'feature_importances_'):
            importances = best_model.feature_importances_
            feature_importance = dict(zip(feature_names, importances))
            
            print(f"\nTop 10 Important Features ({best_model_name}):")
            sorted_features = sorted(feature_importance.items(), 
                                   key=lambda x: x[1], reverse=True)[:10]
            for feature, importance in sorted_features:
                print(f"{feature}: {importance:.4f}")
            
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
            # Create network graph
            G = nx.DiGraph()
            
            # Add edges (transactions)
            for _, row in self.processed_data.iterrows():
                if pd.notna(row['from_account_id']) and pd.notna(row['to_account_id']):
                    G.add_edge(
                        row['from_account_id'], 
                        row['to_account_id'],
                        amount=row['amount'],
                        timestamp=row['timestamp']
                    )
            
            print(f"Network: {G.number_of_nodes()} nodes, {G.number_of_edges()} edges")
            
            # Calculate centrality measures
            node_centrality = {}
            
            if G.number_of_nodes() > 0:
                print("Calculating centrality measures...")
                
                # Degree centrality
                degree_centrality = nx.degree_centrality(G)
                
                # Betweenness centrality (for smaller networks)
                if G.number_of_nodes() < 1000:
                    betweenness_centrality = nx.betweenness_centrality(G)
                else:
                    print("Network too large for betweenness centrality")
                    betweenness_centrality = {node: 0 for node in G.nodes()}
                
                # PageRank
                pagerank = nx.pagerank(G)
                
                # Identify high-centrality nodes
                high_degree_nodes = [
                    node for node, centrality in degree_centrality.items() 
                    if centrality > np.percentile(list(degree_centrality.values()), 90)
                ]
                
                high_betweenness_nodes = [
                    node for node, centrality in betweenness_centrality.items() 
                    if centrality > np.percentile(list(betweenness_centrality.values()), 90)
                ]
                
                print(f"High degree centrality nodes: {len(high_degree_nodes)}")
                print(f"High betweenness centrality nodes: {len(high_betweenness_nodes)}")
                
                # Store network results
                self.results['network_analysis'] = {
                    'num_nodes': G.number_of_nodes(),
                    'num_edges': G.number_of_edges(),
                    'high_degree_nodes': len(high_degree_nodes),
                    'high_betweenness_nodes': len(high_betweenness_nodes),
                    'avg_degree_centrality': np.mean(list(degree_centrality.values())),
                    'avg_betweenness_centrality': np.mean(list(betweenness_centrality.values()))
                }
                
                return True
            else:
                print("Empty network - no analysis possible")
                return False
                
        except Exception as e:
            print(f"Error in network analysis: {e}")
            return False
    
    def save_results(self):
        """Save training results"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Create output directory
        output_dir = Path("training_results")
        output_dir.mkdir(exist_ok=True)
        
        # Save results to JSON
        results_path = output_dir / f"simple_training_results_{timestamp}.json"
        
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
        print("🚀 Starting Simplified Nexus-Shield Model Training")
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
                        key=lambda x: x[1]['test_accuracy']
                    )
                    print(f"Best Model: {best_model[0]}")
                    print(f"Best Accuracy: {best_model[1]['test_accuracy']:.4f}")
                    if 'test_auc' in best_model[1]:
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
    parser = argparse.ArgumentParser(description='Simplified Nexus-Shield Model Training')
    parser.add_argument('csv_path', help='Path to CSV dataset file')
    
    args = parser.parse_args()
    
    # Check if file exists
    if not os.path.exists(args.csv_path):
        print(f"Error: CSV file not found: {args.csv_path}")
        return
    
    # Run training
    trainer = SimplifiedModelTrainer(args.csv_path)
    success = trainer.run_training()
    
    if success:
        print("\n✅ Training completed successfully!")
    else:
        print("\n❌ Training failed!")

if __name__ == "__main__":
    main()