from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from db.database import Base

class Transaction(Base):
    __tablename__ = "transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(String(100), unique=True, index=True, nullable=False)
    
    # Account relationships
    from_account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    to_account_id = Column(Integer, ForeignKey("accounts.id"), nullable=False)
    
    # Transaction details
    amount = Column(Float, nullable=False)
    currency = Column(String(3), default="USD")
    transaction_type = Column(String(50), nullable=False)  # TRANSFER, DEPOSIT, WITHDRAWAL
    description = Column(Text)
    reference_number = Column(String(100))
    
    # Timing
    timestamp = Column(DateTime(timezone=True), nullable=False)
    processed_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Risk assessment
    risk_score = Column(Float, default=0.0)
    is_suspicious = Column(Boolean, default=False)
    fraud_indicators = Column(Text)  # JSON string of fraud indicators
    
    # ML features (for LSTM)
    time_since_last_transaction = Column(Float, default=0.0)  # Hours
    velocity_score = Column(Float, default=0.0)  # Transactions per hour
    amount_zscore = Column(Float, default=0.0)  # Z-score of amount
    
    # Graph features
    path_length = Column(Integer, default=0)  # Shortest path in money flow graph
    hop_count = Column(Integer, default=1)  # Number of hops from source
    
    # Relationships
    from_account = relationship("Account", foreign_keys=[from_account_id])
    to_account = relationship("Account", foreign_keys=[to_account_id])
    
    def __repr__(self):
        return f"<Transaction(id={self.id}, amount={self.amount}, risk_score={self.risk_score})>"