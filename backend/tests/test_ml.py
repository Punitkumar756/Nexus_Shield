"""
Test suite for Nexus-Shield ML models
Tests LSTM model training, prediction accuracy, and graph analytics
"""

import unittest
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import tempfile
import os
import sys

# Add backend to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ml.lstm_model import MuleDetectionLSTM
from ml.graph_analytics import TransactionNetworkAnalyzer

class TestLSTMModel(unittest.TestCase):
    """Test cases for Bi-directional LSTM model"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.model = MuleDetectionLSTM()
        
        # Generate synthetic test data
        self.sample_data = self.generate_sample_transaction_data()
        
    def generate_sample_transaction_data(self):
        """Generate sample transaction data for testing"""
        np.random.seed(42)  # For reproducible tests
        
        data = []
        
        # Generate normal account patterns (class 0)
        for account_id in range(100):
            for day in range(30):
                # Normal accounts: consistent, moderate activity
                num_transactions = np.random.poisson(2)  # Average 2 transactions per day
                
                for _ in range(num_transactions):
                    amount = np.random.lognormal(6, 1)  # Log-normal distribution
                    amount = max(10, min(amount, 5000))  # Cap amounts
                    
                    data.append({
                        'account_id': f'normal_{account_id}',
                        'amount': amount,
                        'timestamp': datetime.now() - timedelta(days=30-day) + timedelta(hours=np.random.randint(0, 24)),
                        'transaction_type': np.random.choice(['transfer', 'deposit', 'withdrawal']),
                        'is_mule': 0
                    })
        
        # Generate mule account patterns (class 1)
        for account_id in range(50):
            # Dormant period (first 20 days)
            for day in range(20):
                if np.random.random() < 0.1:  # 10% chance of transaction
                    data.append({
                        'account_id': f'mule_{account_id}',
                        'amount': np.random.uniform(10, 100),
                        'timestamp': datetime.now() - timedelta(days=30-day) + timedelta(hours=np.random.randint(0, 24)),
                        'transaction_type': 'deposit',
                        'is_mule': 1
                    })
            
            # Burst period (last 10 days)
            for day in range(20, 30):
                num_transactions = np.random.poisson(15)  # High activity
                
                for _ in range(num_transactions):
                    amount = np.random.uniform(5000, 20000)  # Large amounts
                    
                    data.append({
                        'account_id': f'mule_{account_id}',
                        'amount': amount,
                        'timestamp': datetime.now() - timedelta(days=30-day) + timedelta(hours=np.random.randint(0, 24)),
                        'transaction_type': 'transfer',
                        'is_mule': 1
                    })
        
        return pd.DataFrame(data)
    
    def test_data_preparation(self):
        """Test sequence preparation for LSTM"""
        sequences, labels = self.model.prepare_sequences(self.sample_data)
        
        # Check that sequences are properly shaped
        self.assertGreater(len(sequences), 0, "Should generate sequences")
        self.assertEqual(len(sequences), len(labels), "Sequences and labels should match")
        
        # Check sequence structure
        if len(sequences) > 0:
            seq_length = len(sequences[0])
            feature_count = len(sequences[0][0])
            
            self.assertGreater(seq_length, 0, "Sequences should have length > 0")
            self.assertGreater(feature_count, 0, "Features should have count > 0")
            
            print(f"Generated {len(sequences)} sequences with length {seq_length} and {feature_count} features")
    
    def test_model_training(self):
        """Test LSTM model training"""
        # Prepare data
        sequences, labels = self.model.prepare_sequences(self.sample_data)
        
        if len(sequences) < 10:
            self.skipTest("Not enough sequences for training test")
        
        # Train model
        history = self.model.train(sequences, labels, epochs=5, validation_split=0.2)
        
        # Check that model was trained
        self.assertIsNotNone(self.model.model, "Model should be trained")
        self.assertIsNotNone(history, "Training history should be returned")
        
        # Check that loss decreased
        if len(history.history['loss']) > 1:
            initial_loss = history.history['loss'][0]
            final_loss = history.history['loss'][-1]
            self.assertLess(final_loss, initial_loss * 1.1, "Loss should decrease or stay stable")
    
    def test_model_prediction(self):
        """Test model prediction functionality"""
        # Train a simple model first
        sequences, labels = self.model.prepare_sequences(self.sample_data)
        
        if len(sequences) < 10:
            self.skipTest("Not enough sequences for prediction test")
        
        self.model.train(sequences, labels, epochs=3, validation_split=0.2)
        
        # Test prediction on new data
        test_account = 'test_account_123'
        test_sequence = sequences[0]  # Use first sequence as test
        
        prediction = self.model.predict_account(test_account, [test_sequence])
        
        # Check prediction format
        self.assertIsInstance(prediction, dict, "Prediction should be a dictionary")
        self.assertIn('probability', prediction, "Should contain probability")
        self.assertIn('is_mule', prediction, "Should contain mule classification")
        self.assertIn('confidence', prediction, "Should contain confidence score")
        
        # Check probability range
        prob = prediction['probability']
        self.assertGreaterEqual(prob, 0.0, "Probability should be >= 0")
        self.assertLessEqual(prob, 1.0, "Probability should be <= 1")
    
    def test_burst_pattern_detection(self):
        """Test burst pattern detection functionality"""
        # Create sample account with burst pattern
        burst_data = []
        account_id = 'burst_test_account'
        
        # Dormant period
        for day in range(10):
            burst_data.append({
                'account_id': account_id,
                'amount': 50,
                'timestamp': datetime.now() - timedelta(days=20-day),
                'transaction_type': 'deposit'
            })
        
        # Burst period
        for day in range(10, 15):
            for _ in range(20):  # Many transactions
                burst_data.append({
                    'account_id': account_id,
                    'amount': np.random.uniform(5000, 15000),
                    'timestamp': datetime.now() - timedelta(days=20-day) + timedelta(hours=np.random.randint(0, 24)),
                    'transaction_type': 'transfer'
                })
        
        burst_df = pd.DataFrame(burst_data)
        
        # Test burst detection
        burst_result = self.model.detect_burst_pattern(account_id, burst_df)
        
        # Verify result structure
        self.assertIsInstance(burst_result, dict, "Burst result should be a dictionary")
        self.assertIn('has_burst', burst_result, "Should indicate if burst detected")
        self.assertIn('burst_score', burst_result, "Should provide burst score")
        
        # Should detect burst in this obvious case
        self.assertTrue(burst_result['has_burst'], "Should detect clear burst pattern")
    
    def test_model_persistence(self):
        """Test model saving and loading"""
        # Train a simple model
        sequences, labels = self.model.prepare_sequences(self.sample_data)
        
        if len(sequences) < 5:
            self.skipTest("Not enough data for persistence test")
        
        self.model.train(sequences, labels, epochs=2)
        
        # Save model to temporary file
        with tempfile.NamedTemporaryFile(suffix='.h5', delete=False) as tmp_file:
            model_path = tmp_file.name
        
        try:
            self.model.save_model(model_path)
            
            # Create new model instance and load
            new_model = MuleDetectionLSTM()
            new_model.load_model(model_path)
            
            # Test that loaded model works
            test_sequence = sequences[0]
            original_pred = self.model.predict_account('test', [test_sequence])
            loaded_pred = new_model.predict_account('test', [test_sequence])
            
            # Predictions should be very close
            prob_diff = abs(original_pred['probability'] - loaded_pred['probability'])
            self.assertLess(prob_diff, 0.01, "Loaded model should give similar predictions")
            
        finally:
            # Clean up temporary file
            if os.path.exists(model_path):
                os.unlink(model_path)


class TestGraphAnalytics(unittest.TestCase):
    """Test cases for Graph Analytics functionality"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.analyzer = TransactionNetworkAnalyzer()
        
        # Generate sample transaction network
        self.sample_transactions = self.generate_sample_network_data()
    
    def generate_sample_network_data(self):
        """Generate sample transaction data for network analysis"""
        transactions = []
        
        # Create a simple network with known structure
        # Hub pattern (potential mule)
        hub_account = 'hub_001'
        
        # Hub receives from many sources
        for i in range(10):
            transactions.append({
                'from_account_id': f'source_{i}',
                'to_account_id': hub_account,
                'amount': 1000 + i * 100,
                'timestamp': datetime.now() - timedelta(hours=i),
                'transaction_type': 'transfer'
            })
        
        # Hub sends to many destinations
        for i in range(8):
            transactions.append({
                'from_account_id': hub_account,
                'to_account_id': f'dest_{i}',
                'amount': 800 + i * 50,
                'timestamp': datetime.now() - timedelta(hours=i + 12),
                'transaction_type': 'transfer'
            })
        
        # Chain pattern
        chain_accounts = ['chain_1', 'chain_2', 'chain_3', 'chain_4', 'chain_5']
        for i in range(len(chain_accounts) - 1):
            transactions.append({
                'from_account_id': chain_accounts[i],
                'to_account_id': chain_accounts[i + 1],
                'amount': 5000 * (0.98 ** i),  # Amount decreases slightly (fees)
                'timestamp': datetime.now() - timedelta(hours=i * 2),
                'transaction_type': 'transfer'
            })
        
        # Normal scattered transactions
        for i in range(20):
            transactions.append({
                'from_account_id': f'normal_{i}',
                'to_account_id': f'normal_{(i + 5) % 20}',
                'amount': np.random.uniform(100, 1000),
                'timestamp': datetime.now() - timedelta(hours=np.random.randint(0, 48)),
                'transaction_type': 'transfer'
            })
        
        return pd.DataFrame(transactions)
    
    def test_network_creation(self):
        """Test transaction network graph creation"""
        # Build network
        network = self.analyzer.build_transaction_network(self.sample_transactions)
        
        # Check that network was created
        self.assertGreater(network.number_of_nodes(), 0, "Network should have nodes")
        self.assertGreater(network.number_of_edges(), 0, "Network should have edges")
        
        # Check that hub account is in network
        self.assertIn('hub_001', network.nodes(), "Hub account should be in network")
        
        print(f"Network created with {network.number_of_nodes()} nodes and {network.number_of_edges()} edges")
    
    def test_centrality_calculations(self):
        """Test network centrality measures"""
        # Build network
        network = self.analyzer.build_transaction_network(self.sample_transactions)
        
        # Calculate centralities
        centralities = self.analyzer.calculate_centralities(network)
        
        # Check that centralities were calculated
        self.assertIn('betweenness', centralities, "Should calculate betweenness centrality")
        self.assertIn('closeness', centralities, "Should calculate closeness centrality")
        self.assertIn('eigenvector', centralities, "Should calculate eigenvector centrality")
        
        # Check that hub has high centrality
        hub_betweenness = centralities['betweenness'].get('hub_001', 0)
        self.assertGreater(hub_betweenness, 0, "Hub should have positive betweenness centrality")
        
        # Betweenness centrality should be highest for hub
        max_betweenness = max(centralities['betweenness'].values())
        self.assertEqual(hub_betweenness, max_betweenness, "Hub should have highest betweenness centrality")
    
    def test_community_detection(self):
        """Test community detection in transaction network"""
        # Build network
        network = self.analyzer.build_transaction_network(self.sample_transactions)
        
        # Detect communities
        communities = self.analyzer.detect_communities(network)
        
        # Check that communities were found
        self.assertIsInstance(communities, dict, "Communities should be a dictionary")
        self.assertGreater(len(communities), 0, "Should find at least one community")
        
        # Check that all nodes are assigned to communities
        network_nodes = set(network.nodes())
        community_nodes = set(communities.keys())
        self.assertEqual(network_nodes, community_nodes, "All nodes should be assigned to communities")
    
    def test_suspicious_path_detection(self):
        """Test detection of suspicious transaction paths"""
        # Build network
        network = self.analyzer.build_transaction_network(self.sample_transactions)
        
        # Find suspicious paths
        suspicious_paths = self.analyzer.find_suspicious_paths(network, min_path_length=3)
        
        # Check result structure
        self.assertIsInstance(suspicious_paths, list, "Should return list of paths")
        
        # Should find the chain pattern
        chain_found = False
        for path_info in suspicious_paths:
            path = path_info['path']
            if 'chain_1' in path and 'chain_5' in path:
                chain_found = True
                break
        
        self.assertTrue(chain_found, "Should detect the chain pattern")
    
    def test_mule_network_analysis(self):
        """Test comprehensive mule network analysis"""
        # Perform full analysis
        analysis_result = self.analyzer.analyze_mule_network(self.sample_transactions)
        
        # Check result structure
        expected_keys = ['network_stats', 'high_risk_accounts', 'suspicious_paths', 'communities']
        for key in expected_keys:
            self.assertIn(key, analysis_result, f"Result should contain {key}")
        
        # Check network stats
        stats = analysis_result['network_stats']
        self.assertGreater(stats['num_nodes'], 0, "Should have nodes")
        self.assertGreater(stats['num_edges'], 0, "Should have edges")
        
        # Should identify hub as high risk
        high_risk = analysis_result['high_risk_accounts']
        hub_in_high_risk = any('hub_001' == account['account_id'] for account in high_risk)
        self.assertTrue(hub_in_high_risk, "Hub account should be identified as high risk")
    
    def test_network_visualization_data(self):
        """Test network visualization data generation"""
        # Build network
        network = self.analyzer.build_transaction_network(self.sample_transactions)
        
        # Generate visualization data
        viz_data = self.analyzer.generate_network_visualization(network)
        
        # Check structure
        self.assertIn('nodes', viz_data, "Should contain nodes data")
        self.assertIn('edges', viz_data, "Should contain edges data")
        
        # Check that nodes have required fields
        if viz_data['nodes']:
            node = viz_data['nodes'][0]
            required_fields = ['id', 'risk_score', 'centrality_score']
            for field in required_fields:
                self.assertIn(field, node, f"Nodes should have {field}")
        
        # Check that edges have required fields
        if viz_data['edges']:
            edge = viz_data['edges'][0]
            required_fields = ['source', 'target', 'weight']
            for field in required_fields:
                self.assertIn(field, edge, f"Edges should have {field}")


class TestIntegration(unittest.TestCase):
    """Integration tests for combined ML and graph analytics"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.lstm_model = MuleDetectionLSTM()
        self.graph_analyzer = TransactionNetworkAnalyzer()
        
        # Generate comprehensive test data
        self.test_data = self.generate_comprehensive_test_data()
    
    def generate_comprehensive_test_data(self):
        """Generate test data with both temporal and network patterns"""
        data = []
        
        # Create accounts with both temporal and network suspicious patterns
        mule_account = 'integrated_mule_001'
        
        # Mule account: dormant period followed by burst with network activity
        # Dormant period (first 15 days)
        for day in range(15):
            if np.random.random() < 0.05:  # Very low activity
                data.append({
                    'account_id': mule_account,
                    'from_account_id': mule_account,
                    'to_account_id': f'random_{np.random.randint(1, 100)}',
                    'amount': np.random.uniform(10, 100),
                    'timestamp': datetime.now() - timedelta(days=20-day),
                    'transaction_type': 'withdrawal',
                    'is_mule': 1
                })
        
        # Burst period with hub pattern (last 5 days)
        for day in range(15, 20):
            # Receive from many sources (hub pattern)
            for source in range(10):
                data.append({
                    'account_id': mule_account,
                    'from_account_id': f'source_{source}',
                    'to_account_id': mule_account,
                    'amount': np.random.uniform(5000, 15000),
                    'timestamp': datetime.now() - timedelta(days=20-day, hours=source),
                    'transaction_type': 'transfer',
                    'is_mule': 1
                })
            
            # Send to destinations (layering)  
            for dest in range(8):
                data.append({
                    'account_id': mule_account,
                    'from_account_id': mule_account,
                    'to_account_id': f'dest_{dest}',
                    'amount': np.random.uniform(4000, 12000),
                    'timestamp': datetime.now() - timedelta(days=20-day, hours=12+dest),
                    'transaction_type': 'transfer',
                    'is_mule': 1
                })
        
        return pd.DataFrame(data)
    
    def test_integrated_detection(self):
        """Test combined LSTM and graph analytics detection"""
        if len(self.test_data) < 10:
            self.skipTest("Not enough data for integration test")
        
        # Test LSTM detection
        sequences, labels = self.lstm_model.prepare_sequences(self.test_data)
        
        if len(sequences) > 0:
            self.lstm_model.train(sequences, labels, epochs=3)
            lstm_result = self.lstm_model.predict_account('integrated_mule_001', [sequences[0]])
            
            # Test graph analytics
            graph_result = self.graph_analyzer.analyze_mule_network(self.test_data)
            
            # Both methods should identify suspicious activity
            self.assertGreater(lstm_result['probability'], 0.5, "LSTM should detect mule pattern")
            
            high_risk_accounts = [acc['account_id'] for acc in graph_result['high_risk_accounts']]
            self.assertIn('integrated_mule_001', high_risk_accounts, "Graph analysis should identify high-risk account")
            
            # Combined score should be high
            combined_score = lstm_result['probability'] * 0.6 + \
                           max(acc['risk_score'] for acc in graph_result['high_risk_accounts'] 
                               if acc['account_id'] == 'integrated_mule_001') * 0.4
            
            self.assertGreater(combined_score, 0.6, "Combined analysis should show high risk")


def run_tests():
    """Run all tests with detailed output"""
    
    # Create test suite
    test_suite = unittest.TestSuite()
    
    # Add test cases
    test_suite.addTest(unittest.makeSuite(TestLSTMModel))
    test_suite.addTest(unittest.makeSuite(TestGraphAnalytics))
    test_suite.addTest(unittest.makeSuite(TestIntegration))
    
    # Run tests with verbose output
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(test_suite)
    
    # Print summary
    print(f"\n{'='*50}")
    print("TEST SUMMARY")
    print(f"{'='*50}")
    print(f"Tests run: {result.testsRun}")
    print(f"Failures: {len(result.failures)}")
    print(f"Errors: {len(result.errors)}")
    print(f"Success rate: {((result.testsRun - len(result.failures) - len(result.errors)) / result.testsRun * 100):.1f}%")
    
    if result.failures:
        print(f"\nFAILURES:")
        for test, traceback in result.failures:
            print(f"- {test}: {traceback}")
    
    if result.errors:
        print(f"\nERRORS:")
        for test, traceback in result.errors:
            print(f"- {test}: {traceback}")
    
    return result.wasSuccessful()


if __name__ == "__main__":
    success = run_tests()
    sys.exit(0 if success else 1)