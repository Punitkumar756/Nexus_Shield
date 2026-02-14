# CSV Training Guide for Nexus-Shield

This guide explains how to train the Nexus-Shield models using your CSV dataset.

## CSV Format Requirements

Your CSV file must contain these required columns:

| Column          | Type     | Description                    | Example                   |
|----------------|----------|--------------------------------|---------------------------|
| `account_id`   | string   | Unique account identifier      | ACC001, USER123           |
| `amount`       | float    | Transaction amount             | 150.50, 5000.00          |
| `timestamp`    | datetime | Transaction timestamp          | 2024-01-01 09:30:00      |
| `transaction_type` | string | Type of transaction        | transfer, deposit, withdrawal |

### Optional Columns (Recommended)

| Column          | Type     | Description                    | Example                   |
|----------------|----------|--------------------------------|---------------------------|
| `from_account_id` | string | Source account (for network analysis) | ACC001, BANK001     |
| `to_account_id` | string   | Destination account (for network) | ACC002, MERCHANT001   |
| `is_mule`      | integer  | Label: 1 for mule, 0 for normal | 0, 1                   |
| `risk_score`   | float    | Pre-calculated risk (0-1)      | 0.25, 0.89              |

## Sample CSV Format

```csv
account_id,amount,timestamp,transaction_type,from_account_id,to_account_id,is_mule
ACC001,150.50,2024-01-01 09:30:00,deposit,BANK001,ACC001,0
ACC001,75.25,2024-01-01 14:20:00,withdrawal,ACC001,MERCHANT1,0
ACC002,5000.00,2024-01-15 02:30:00,transfer,ACC333,ACC002,1
ACC002,4900.00,2024-01-15 03:15:00,transfer,ACC002,ACC222,1
```

## Training Commands

### Basic Training
```bash
cd backend
python scripts/train_models_from_csv.py your_dataset.csv
```

### Advanced Training with Custom Parameters
```bash
cd backend
python scripts/train_models_from_csv.py your_dataset.csv \
    --sequence-length 50 \
    --epochs 150 \
    --batch-size 64 \
    --output-dir ./my_trained_models
```

### Training with Configuration File
```bash
cd backend
python scripts/train_models_from_csv.py your_dataset.csv \
    --config training_config.json
```

## Configuration Options

Create a `training_config.json` file to customize training:

```json
{
  "lstm": {
    "sequence_length": 30,
    "batch_size": 32, 
    "epochs": 100,
    "validation_split": 0.2,
    "early_stopping_patience": 10,
    "learning_rate": 0.001
  },
  "data": {
    "test_size": 0.2,
    "random_state": 42,
    "min_transactions_per_account": 10
  },
  "features": {
    "amount_features": true,
    "temporal_features": true,
    "categorical_features": true,
    "derived_features": true
  },
  "output": {
    "model_dir": "./trained_models",
    "results_dir": "./training_results",
    "save_plots": true,
    "save_metrics": true
  }
}
```

## Understanding Training Output

The training script will:

1. **Load and validate** your CSV data
2. **Engineer features** from the raw transaction data
3. **Train LSTM model** for temporal pattern detection
4. **Perform graph analysis** for network pattern detection  
5. **Save trained models** and results
6. **Generate performance plots** and metrics

### Example Output
```
🚀 Starting Nexus-Shield Model Training
============================================================
Loading CSV data from: transactions.csv
Loaded 50000 records
Columns: ['account_id', 'amount', 'timestamp', 'transaction_type', 'is_mule']
✓ CSV format validation passed

Preprocessing data...
Engineering features...
Filtering accounts with minimum 10 transactions
Accounts before filtering: 1000
Accounts after filtering: 800
Final dataset size: 48000 transactions
Label distribution: {0: 43200, 1: 4800}

==================================================
TRAINING LSTM MODEL
==================================================
Preparing LSTM sequences...
Generated 15000 sequences
Sequence shape: (15000, 30, 8)
Training set: 12000 sequences
Test set: 3000 sequences

Training with 12000 sequences...
Epoch 1/100: loss: 0.4521 - accuracy: 0.7823 - val_loss: 0.3892 - val_accuracy: 0.8234
...
Epoch 45/100: loss: 0.0892 - accuracy: 0.9687 - val_loss: 0.1234 - val_accuracy: 0.9521

LSTM Training Results:
Training Accuracy: 0.9687
Test Accuracy: 0.9521
Test AUC: 0.9834

==================================================
GRAPH NETWORK ANALYSIS
==================================================
Network nodes: 800
Network edges: 48000
High-risk accounts: 67
Suspicious paths: 12
Communities detected: 23

✅ Training pipeline completed successfully!
Results saved to: ./training_results/training_results_20240214_143052.json
LSTM Test Accuracy: 0.9521
LSTM Test AUC: 0.9834
High-risk accounts identified: 67
```

## Understanding Results

### Model Performance Files
- `trained_models/lstm_model_TIMESTAMP.h5` - Trained LSTM model
- `training_results/training_results_TIMESTAMP.json` - Detailed metrics
- `training_results/training_history_TIMESTAMP.png` - Training plots

### Key Metrics
- **Accuracy**: Percentage of correct predictions
- **AUC Score**: Area under ROC curve (0.5-1.0, higher is better)
- **Precision/Recall**: Balance between false positives and false negatives
- **High-risk accounts**: Accounts identified by graph analysis

## Using Trained Models

After training, you can use the models for prediction:

```python
from ml.lstm_model import MuleDetectionLSTM

# Load trained model
model = MuleDetectionLSTM()
model.load_model('trained_models/lstm_model_20240214_143052.h5')

# Make predictions on new data
prediction = model.predict_account('NEW_ACCOUNT', transaction_sequences)
print(f"Mule probability: {prediction['probability']}")
```

## Troubleshooting

### Common Issues

1. **"No sequences generated"**
   - Check that accounts have enough transactions (min 10-30)
   - Verify timestamp format is correct
   - Ensure `account_id` column has valid values

2. **"Missing required columns"**
   - Verify CSV has all required columns
   - Check column names match exactly (case-sensitive)

3. **"Memory Error"**
   - Reduce batch size: `--batch-size 16`
   - Reduce sequence length: `--sequence-length 20`
   - Filter to smaller dataset

4. **Poor Model Performance**
   - Increase training epochs: `--epochs 200`
   - Add more features to your CSV
   - Ensure good balance between mule/normal accounts
   - Check data quality and labels

### Data Quality Tips

1. **Balanced Dataset**: Aim for 10-20% mule accounts
2. **Sufficient History**: Each account needs 10+ transactions
3. **Clean Timestamps**: Use consistent datetime format
4. **Realistic Amounts**: Remove outliers or data entry errors
5. **Clear Labels**: Ensure `is_mule` column is accurate

## Next Steps

After successful training:

1. **Test Predictions** on new/holdout data
2. **Deploy Models** to production environment
3. **Monitor Performance** with real-world data
4. **Retrain Periodically** as patterns evolve

For additional help, see:
- `backend/README.md` - Backend documentation
- `tests/test_ml.py` - Example usage and tests
- `scripts/generate_sample_data.py` - Sample data generation