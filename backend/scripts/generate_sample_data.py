"""
Sample data generation script for Nexus-Shield
Generates realistic transaction patterns including mule account behaviors
"""

import random
import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Any
import numpy as np
from sqlalchemy.orm import sessionmaker
from sqlalchemy import create_engine

# Import models (adjust path as needed)
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.account import Account, AccountCreate
from models.transaction import Transaction, TransactionCreate
from models.alert import Alert, AlertCreate

class MulePatternGenerator:
    """Generate transaction patterns that simulate mule account behavior"""
    
    def __init__(self):
        self.account_types = ["checking", "savings", "business", "investment"]
        self.transaction_types = ["transfer", "deposit", "withdrawal", "payment"]
        
    def generate_normal_account_pattern(self, account_id: int, days: int = 90) -> List[Dict[str, Any]]:
        """Generate normal transaction patterns"""
        transactions = []
        current_date = datetime.now() - timedelta(days=days)
        
        # Normal accounts have consistent, moderate activity
        transactions_per_day = random.uniform(1, 5)
        
        for day in range(days):
            date = current_date + timedelta(days=day)
            
            # Skip some days randomly (normal behavior)
            if random.random() < 0.3:
                continue
                
            num_transactions = np.random.poisson(transactions_per_day)
            
            for _ in range(num_transactions):
                # Normal transaction amounts follow log-normal distribution
                amount = np.random.lognormal(mean=6, sigma=1.5)  # Mean ~$400
                amount = max(10, min(amount, 10000))  # Cap between $10-$10k
                
                # Normal transaction times during business hours
                hour = random.choices(
                    range(24),
                    weights=[0.5] * 6 + [2] * 6 + [4] * 6 + [2] * 6,  # Higher during day
                    k=1
                )[0]
                
                transaction_time = date.replace(hour=hour, minute=random.randint(0, 59))
                
                transactions.append({
                    "from_account_id": account_id,
                    "to_account_id": random.randint(1, 1000),  # Random recipient
                    "amount": round(amount, 2),
                    "transaction_type": random.choice(self.transaction_types),
                    "timestamp": transaction_time,
                    "risk_score": random.uniform(0.0, 0.3),  # Low risk
                })
        
        return transactions
    
    def generate_mule_account_pattern(self, account_id: int, days: int = 90) -> List[Dict[str, Any]]:
        """Generate mule account transaction patterns (dormancy followed by burst)"""
        transactions = []
        current_date = datetime.now() - timedelta(days=days)
        
        # Mule accounts: dormant period followed by burst activity
        dormant_days = random.randint(30, 70)  # 1-2+ months dormant
        burst_start = dormant_days + random.randint(5, 15)
        burst_duration = random.randint(3, 10)  # Short burst period
        
        for day in range(days):
            date = current_date + timedelta(days=day)
            
            if day < dormant_days:
                # Dormant period: minimal or no activity
                if random.random() < 0.1:  # 10% chance of transaction
                    amount = random.uniform(10, 100)  # Small amounts
                    transactions.append({
                        "from_account_id": account_id,
                        "to_account_id": random.randint(1, 1000),
                        "amount": round(amount, 2),
                        "transaction_type": random.choice(["deposit", "withdrawal"]),
                        "timestamp": date.replace(hour=random.randint(9, 17)),
                        "risk_score": random.uniform(0.1, 0.4),
                    })
                    
            elif burst_start <= day < burst_start + burst_duration:
                # Burst period: high volume, large amounts
                num_transactions = random.randint(10, 30)  # Many transactions per day
                
                for _ in range(num_transactions):
                    # Large transaction amounts
                    amount = random.uniform(5000, 50000)
                    
                    # Unusual hours (early morning, late night)
                    hour = random.choices(
                        range(24),
                        weights=[3] * 6 + [1] * 12 + [3] * 6,  # Higher at odd hours
                        k=1
                    )[0]
                    
                    transaction_time = date.replace(
                        hour=hour, 
                        minute=random.randint(0, 59),
                        second=random.randint(0, 59)
                    )
                    
                    transactions.append({
                        "from_account_id": account_id,
                        "to_account_id": random.randint(1, 1000),
                        "amount": round(amount, 2),
                        "transaction_type": "transfer",  # Mostly transfers
                        "timestamp": transaction_time,
                        "risk_score": random.uniform(0.7, 1.0),  # High risk
                    })
            
            elif day >= burst_start + burst_duration:
                # Post-burst: return to low activity or dormancy
                if random.random() < 0.05:  # Very low activity
                    amount = random.uniform(10, 500)
                    transactions.append({
                        "from_account_id": account_id,
                        "to_account_id": random.randint(1, 1000),
                        "amount": round(amount, 2),
                        "transaction_type": random.choice(self.transaction_types),
                        "timestamp": date.replace(hour=random.randint(0, 23)),
                        "risk_score": random.uniform(0.3, 0.6),
                    })
        
        return transactions
    
    def generate_layering_pattern(self, account_ids: List[int], days: int = 90) -> List[Dict[str, Any]]:
        """Generate layering pattern (money moving through multiple accounts)"""
        transactions = []
        current_date = datetime.now() - timedelta(days=days)
        
        # Create chains of transactions through multiple accounts
        for day in range(0, days, random.randint(5, 15)):  # Every 5-15 days
            date = current_date + timedelta(days=day)
            
            # Create a chain of transactions
            chain_length = random.randint(3, 8)
            amount = random.uniform(10000, 100000)
            
            for i in range(chain_length - 1):
                # Each transaction in the chain has slight amount variation
                chain_amount = amount * random.uniform(0.95, 0.99)  # Small fees
                
                transaction_time = date + timedelta(
                    hours=random.randint(0, 6),  # Transactions within 6 hours
                    minutes=random.randint(0, 59)
                )
                
                transactions.append({
                    "from_account_id": account_ids[i],
                    "to_account_id": account_ids[i + 1],
                    "amount": round(chain_amount, 2),
                    "transaction_type": "transfer",
                    "timestamp": transaction_time,
                    "risk_score": random.uniform(0.6, 0.9),
                })
                
                amount = chain_amount  # Update amount for next transaction
        
        return transactions

class SampleDataGenerator:
    """Main class for generating comprehensive sample data"""
    
    def __init__(self, database_url: str):
        self.engine = create_engine(database_url)
        self.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=self.engine)
        self.pattern_generator = MulePatternGenerator()
    
    def generate_accounts(self, num_accounts: int = 1000) -> List[Dict[str, Any]]:
        """Generate sample accounts with varying risk profiles"""
        accounts = []
        
        for i in range(num_accounts):
            account_number = f"ACC{str(i+1).zfill(8)}"
            
            # 10% are mule accounts, 90% normal
            is_mule = random.random() < 0.1
            
            if is_mule:
                risk_score = random.uniform(0.7, 1.0)
                balance = random.uniform(100, 10000)  # Lower balances initially
            else:
                risk_score = random.uniform(0.0, 0.4)
                balance = random.uniform(1000, 100000)  # Normal balances
            
            accounts.append({
                "account_number": account_number,
                "account_type": random.choice(["checking", "savings", "business"]),
                "balance": round(balance, 2),
                "risk_score": round(risk_score, 3),
                "is_suspicious": is_mule,
                "centrality_score": 0.0,  # Will be calculated later
                "community_id": None,     # Will be assigned later
            })
        
        return accounts
    
    def generate_transactions(self, accounts: List[Dict[str, Any]], days: int = 90) -> List[Dict[str, Any]]:
        """Generate transactions based on account types"""
        all_transactions = []
        
        for i, account in enumerate(accounts):
            account_id = i + 1  # Assuming sequential IDs
            
            if account["is_suspicious"]:
                # Generate mule pattern
                transactions = self.pattern_generator.generate_mule_account_pattern(
                    account_id, days
                )
            else:
                # Generate normal pattern
                transactions = self.pattern_generator.generate_normal_account_pattern(
                    account_id, days
                )
            
            all_transactions.extend(transactions)
        
        # Add some layering patterns
        mule_accounts = [i+1 for i, acc in enumerate(accounts) if acc["is_suspicious"]]
        if len(mule_accounts) >= 3:
            # Create layering patterns using groups of mule accounts
            for i in range(0, len(mule_accounts) - 2, 3):
                layer_accounts = mule_accounts[i:i+3]
                layering_transactions = self.pattern_generator.generate_layering_pattern(
                    layer_accounts, days
                )
                all_transactions.extend(layering_transactions)
        
        # Sort transactions by timestamp
        all_transactions.sort(key=lambda x: x["timestamp"])
        
        return all_transactions
    
    def generate_alerts(self, transactions: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Generate alerts based on suspicious transactions"""
        alerts = []
        alert_id = 1
        
        # Group transactions by account
        account_transactions = {}
        for trans in transactions:
            account_id = trans["from_account_id"]
            if account_id not in account_transactions:
                account_transactions[account_id] = []
            account_transactions[account_id].append(trans)
        
        for account_id, trans_list in account_transactions.items():
            # Check for burst patterns
            high_risk_transactions = [t for t in trans_list if t["risk_score"] > 0.7]
            
            if len(high_risk_transactions) > 5:
                # High-risk burst pattern detected
                total_amount = sum(t["amount"] for t in high_risk_transactions)
                
                alerts.append({
                    "account_id": account_id,
                    "alert_type": "burst_pattern",
                    "severity": "critical" if total_amount > 100000 else "high",
                    "title": f"Burst Pattern Detected - Account {account_id}",
                    "description": f"Account showed burst activity with {len(high_risk_transactions)} high-risk transactions totaling ${total_amount:,.2f}",
                    "evidence": {
                        "transaction_count": len(high_risk_transactions),
                        "total_amount": total_amount,
                        "time_span_hours": (
                            max(t["timestamp"] for t in high_risk_transactions) - 
                            min(t["timestamp"] for t in high_risk_transactions)
                        ).total_seconds() / 3600,
                        "risk_scores": [t["risk_score"] for t in high_risk_transactions]
                    },
                    "status": random.choice(["open", "investigating", "resolved"]),
                    "created_at": min(t["timestamp"] for t in high_risk_transactions),
                })
            
            # Check for unusual amounts
            amounts = [t["amount"] for t in trans_list]
            if amounts:
                avg_amount = np.mean(amounts)
                std_amount = np.std(amounts)
                
                unusual_transactions = [
                    t for t in trans_list 
                    if t["amount"] > avg_amount + 3 * std_amount
                ]
                
                if unusual_transactions:
                    alerts.append({
                        "account_id": account_id,
                        "alert_type": "unusual_amount",
                        "severity": "medium",
                        "title": f"Unusual Transaction Amounts - Account {account_id}",
                        "description": f"Account had {len(unusual_transactions)} transactions with unusually large amounts",
                        "evidence": {
                            "unusual_transactions": len(unusual_transactions),
                            "amounts": [t["amount"] for t in unusual_transactions],
                            "average_amount": avg_amount,
                            "standard_deviation": std_amount
                        },
                        "status": random.choice(["open", "investigating"]),
                        "created_at": unusual_transactions[0]["timestamp"],
                    })
        
        return alerts
    
    async def save_to_database(self, accounts: List[Dict], transactions: List[Dict], alerts: List[Dict]):
        """Save generated data to database"""
        db = self.SessionLocal()
        
        try:
            # Save accounts
            print(f"Saving {len(accounts)} accounts...")
            for account_data in accounts:
                account = Account(**account_data)
                db.add(account)
            
            db.commit()
            print("Accounts saved successfully!")
            
            # Save transactions
            print(f"Saving {len(transactions)} transactions...")
            for i, trans_data in enumerate(transactions):
                if i % 1000 == 0:
                    print(f"Processed {i}/{len(transactions)} transactions...")
                
                transaction = Transaction(**trans_data)
                db.add(transaction)
                
                # Commit in batches to avoid memory issues
                if i % 1000 == 0:
                    db.commit()
            
            db.commit()
            print("Transactions saved successfully!")
            
            # Save alerts
            print(f"Saving {len(alerts)} alerts...")
            for alert_data in alerts:
                alert = Alert(**alert_data)
                db.add(alert)
            
            db.commit()
            print("Alerts saved successfully!")
            
        except Exception as e:
            print(f"Error saving to database: {e}")
            db.rollback()
            raise
        finally:
            db.close()

async def main():
    """Main function to generate and save sample data"""
    
    # Configuration
    DATABASE_URL = "postgresql://username:password@localhost:5432/nexus_shield"
    NUM_ACCOUNTS = 1000
    DAYS_OF_DATA = 90
    
    # Initialize generator
    generator = SampleDataGenerator(DATABASE_URL)
    
    print("Generating sample data for Nexus-Shield...")
    print(f"Accounts: {NUM_ACCOUNTS}")
    print(f"Time period: {DAYS_OF_DATA} days")
    
    # Generate data
    print("\n1. Generating accounts...")
    accounts = generator.generate_accounts(NUM_ACCOUNTS)
    
    print("\n2. Generating transactions...")
    transactions = generator.generate_transactions(accounts, DAYS_OF_DATA)
    
    print("\n3. Generating alerts...")
    alerts = generator.generate_alerts(transactions)
    
    print(f"\nGenerated:")
    print(f"- {len(accounts)} accounts ({sum(1 for a in accounts if a['is_suspicious'])} suspicious)")
    print(f"- {len(transactions)} transactions")
    print(f"- {len(alerts)} alerts")
    
    # Save to database
    print("\n4. Saving to database...")
    await generator.save_to_database(accounts, transactions, alerts)
    
    print("\n✅ Sample data generation completed successfully!")
    print("\nSummary:")
    print(f"- Normal accounts: {len(accounts) - sum(1 for a in accounts if a['is_suspicious'])}")
    print(f"- Mule accounts: {sum(1 for a in accounts if a['is_suspicious'])}")
    print(f"- Total transactions: {len(transactions)}")
    print(f"- Critical alerts: {sum(1 for a in alerts if a.get('severity') == 'critical')}")
    print(f"- High alerts: {sum(1 for a in alerts if a.get('severity') == 'high')}")
    print(f"- Medium alerts: {sum(1 for a in alerts if a.get('severity') == 'medium')}")

if __name__ == "__main__":
    asyncio.run(main())