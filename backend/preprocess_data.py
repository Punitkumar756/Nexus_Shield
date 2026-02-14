"""
Preprocess the Datasets.csv file to match Nexus-Shield training format
Converts column names and creates proper timestamp format
"""

import pandas as pd
import numpy as np
from datetime import datetime
import re

def preprocess_dataset():
    """Convert the provided dataset to Nexus-Shield format"""
    
    print("Loading Datasets.csv...")
    # Load the dataset
    df = pd.read_csv('Datasets.csv')
    
    print(f"Original dataset shape: {df.shape}")
    print(f"Original columns: {list(df.columns)}")
    
    # Create new DataFrame with required columns
    processed_data = pd.DataFrame()
    
    # Map columns to required format
    processed_data['account_id'] = df['nameOrig']  # Use originating account as main account
    processed_data['from_account_id'] = df['nameOrig']
    processed_data['to_account_id'] = df['nameDest']
    processed_data['amount'] = df['amount']
    processed_data['transaction_type'] = df['type']
    processed_data['is_mule'] = df['isFraud']  # Use fraud flag as mule indicator
    
    # Create timestamp from date and time columns
    print("Processing timestamps...")
    timestamps = []
    
    for idx, row in df.iterrows():
        try:
            # Handle date formatting
            date_str = str(row['Date of transaction']).strip() if pd.notna(row['Date of transaction']) else "1/1/2018"
            time_str = str(row['Time of day']).strip().lower() if pd.notna(row['Time of day']) else "morning"
            
            # Parse date (handle different formats)
            if '/' in date_str:
                parts = date_str.split('/')
                if len(parts) == 3:
                    day, month, year = parts[0], parts[1], parts[2]
                else:
                    day, month, year = "1", "1", "2018"
            else:
                day, month, year = "1", "1", "2018"
            
            # Convert time of day to hour
            if 'morning' in time_str:
                hour = np.random.randint(6, 12)  # 6 AM to 11 AM
            elif 'afternoon' in time_str:
                hour = np.random.randint(12, 18)  # 12 PM to 5 PM
            elif 'night' in time_str:
                hour = np.random.randint(18, 24)  # 6 PM to 11 PM
            else:
                hour = np.random.randint(9, 17)  # Default business hours
            
            # Create timestamp
            timestamp = f"{year}-{month.zfill(2)}-{day.zfill(2)} {hour:02d}:{np.random.randint(0, 60):02d}:{np.random.randint(0, 60):02d}"
            timestamps.append(timestamp)
            
        except Exception as e:
            # Default timestamp if parsing fails
            timestamps.append("2018-01-01 12:00:00")
            if idx < 10:  # Only print first few errors
                print(f"Warning: Could not parse timestamp for row {idx}: {e}")
    
    processed_data['timestamp'] = timestamps
    
    # Remove rows with missing essential data
    print("Cleaning data...")
    initial_count = len(processed_data)
    
    # Remove rows where key fields are missing or invalid
    processed_data = processed_data.dropna(subset=['account_id', 'amount'])
    processed_data = processed_data[processed_data['amount'] > 0]  # Remove zero/negative amounts
    
    # Fill missing values
    processed_data['transaction_type'] = processed_data['transaction_type'].fillna('TRANSFER')
    processed_data['is_mule'] = processed_data['is_mule'].fillna(0)
    processed_data['from_account_id'] = processed_data['from_account_id'].fillna(processed_data['account_id'])
    processed_data['to_account_id'] = processed_data['to_account_id'].fillna('UNKNOWN')
    
    final_count = len(processed_data)
    print(f"Removed {initial_count - final_count} rows with missing data")
    
    # Print statistics
    print(f"\nProcessed dataset shape: {processed_data.shape}")
    print(f"Unique accounts: {processed_data['account_id'].nunique()}")
    print(f"Transaction types: {processed_data['transaction_type'].unique()}")
    print(f"Mule accounts (is_mule=1): {processed_data['is_mule'].sum()}")
    print(f"Normal accounts (is_mule=0): {(processed_data['is_mule'] == 0).sum()}")
    print(f"Fraud rate: {processed_data['is_mule'].mean():.2%}")
    
    # Save processed dataset
    output_filename = 'processed_datasets.csv'
    processed_data.to_csv(output_filename, index=False)
    print(f"\nProcessed data saved to: {output_filename}")
    
    # Display sample
    print("\nSample of processed data:")
    print(processed_data.head())
    
    return output_filename

if __name__ == "__main__":
    preprocess_dataset()