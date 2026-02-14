from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, JSON
from sqlalchemy.sql import func
from db.database import Base

class Account(Base):
    __tablename__ = "accounts"
    
    id = Column(Integer, primary_key=True, index=True)
    account_number = Column(String(50), unique=True, index=True, nullable=False)
    account_name = Column(String(200), nullable=False)
    bank_code = Column(String(10), nullable=False)
    account_type = Column(String(50), default="CHECKING")
    
    # Risk scoring
    risk_score = Column(Float, default=0.0)
    is_flagged = Column(Boolean, default=False)
    mule_probability = Column(Float, default=0.0)
    
    # Activity metrics
    total_transactions = Column(Integer, default=0)
    total_volume = Column(Float, default=0.0)
    avg_transaction_amount = Column(Float, default=0.0)
    dormancy_days = Column(Integer, default=0)
    
    # Graph metrics
    in_degree = Column(Integer, default=0)  # Number of incoming connections
    out_degree = Column(Integer, default=0)  # Number of outgoing connections
    betweenness_centrality = Column(Float, default=0.0)
    clustering_coefficient = Column(Float, default=0.0)
    
    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    def __repr__(self):
        return f"<Account(id={self.id}, account_number={self.account_number}, risk_score={self.risk_score})>"