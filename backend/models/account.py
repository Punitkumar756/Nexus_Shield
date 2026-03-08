"""Account model v2.0 – extended graph metrics & community fields."""

from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, JSON, Index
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
    in_degree = Column(Integer, default=0)
    out_degree = Column(Integer, default=0)
    betweenness_centrality = Column(Float, default=0.0)
    clustering_coefficient = Column(Float, default=0.0)

    # ── v2.0 columns ─────────────────────────────────────────────────
    pagerank = Column(Float, default=0.0)  # PageRank centrality
    katz_centrality = Column(Float, default=0.0)  # Katz centrality
    community_id = Column(Integer, nullable=True, index=True)  # Louvain community
    bridge_score = Column(Float, default=0.0)  # Inter-community bridge score
    last_activity_at = Column(DateTime(timezone=True), nullable=True)  # Last tx timestamp
    risk_trend = Column(String(10), default="stable")  # rising / falling / stable

    # Metadata
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())

    __table_args__ = (
        Index("ix_acct_risk_flagged", "risk_score", "is_flagged"),
    )

    def __repr__(self):
        return f"<Account(id={self.id}, number={self.account_number}, risk={self.risk_score})>"