"""Alert model v2.0 – investigation tracking, false-positive feedback."""

from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey, JSON, Index
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from db.database import Base


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    alert_id = Column(String(100), unique=True, index=True, nullable=False)

    # Related entities
    account_id = Column(Integer, ForeignKey("accounts.id"), nullable=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id"), nullable=True)

    # Alert details
    alert_type = Column(String(50), nullable=False)  # MULE_ACCOUNT, SUSPICIOUS_PATTERN, GRAPH_ANOMALY, LAYERING
    severity = Column(String(20), nullable=False)  # LOW, MEDIUM, HIGH, CRITICAL
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)

    # Scores and metrics
    confidence_score = Column(Float, nullable=True)
    risk_score = Column(Float, nullable=True)

    # Detection source
    detection_method = Column(String(50), nullable=False)  # LSTM, GRAPH, RULE_BASED, HYBRID, ENSEMBLE
    model_version = Column(String(20))

    # Additional data
    evidence = Column(JSON)  # Supporting evidence and features
    recommendations = Column(JSON)  # Suggested actions

    # Status tracking
    status = Column(String(20), default="active")  # active, acknowledged, investigating, resolved, false_positive
    assigned_to = Column(String(100))
    resolution_notes = Column(Text)

    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)

    # ── v2.0 columns ─────────────────────────────────────────────────
    investigation_duration_min = Column(Float, nullable=True)  # Minutes from open to resolve
    false_positive_feedback = Column(Boolean, nullable=True)  # Analyst feedback
    related_alert_ids = Column(JSON, nullable=True)  # List of related alert IDs
    community_id = Column(Integer, nullable=True)  # Community that triggered alert

    # Relationships
    account = relationship("Account", back_populates="alerts")
    transaction = relationship("Transaction")

    __table_args__ = (
        Index("ix_alert_status_severity", "status", "severity"),
        Index("ix_alert_created", "created_at"),
    )

    def __repr__(self):
        return f"<Alert(id={self.id}, type={self.alert_type}, severity={self.severity})>"


# Add reverse relationship to Account
from models.account import Account
Account.alerts = relationship("Alert", back_populates="account")