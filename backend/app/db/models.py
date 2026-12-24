from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.db.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(64), unique=True, nullable=False, index=True)
    email = Column(String(120), unique=True, nullable=False, index=True)
    full_name = Column(String(120), nullable=False)
    badge_number = Column(String(40), nullable=True)
    department = Column(String(120), default="Cyber Crime Wing, TN Police")
    role = Column(String(24), nullable=False, default="investigator", index=True)  # admin | investigator
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    last_login_at = Column(DateTime(timezone=True), nullable=True)

    complaints = relationship("Complaint", back_populates="assigned_user", foreign_keys="Complaint.assigned_to_id")
    investigations = relationship("Investigation", back_populates="created_by_user")


class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True, index=True)
    case_number = Column(String(40), unique=True, nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    complainant_name = Column(String(120), nullable=True)
    district = Column(String(80), nullable=False, default="Chennai", index=True)
    category = Column(String(80), nullable=False, default="Online Financial Fraud", index=True)
    source = Column(String(40), nullable=False, default="manual")  # manual | csv | xlsx | pdf | text | seed_demo
    loss_amount_inr = Column(Float, default=0.0, nullable=False)
    status = Column(String(32), default="new", nullable=False, index=True)  # new | analyzed | investigating | closed
    risk_score = Column(Float, default=0.0, nullable=False, index=True)
    risk_level = Column(String(16), default="LOW", nullable=False, index=True)  # LOW | MEDIUM | HIGH | CRITICAL
    risk_reasons = Column(JSON, default=list, nullable=False)
    confidence = Column(Float, default=0.0, nullable=False)
    ai_summary = Column(Text, nullable=True)
    is_simulated = Column(Boolean, default=False, nullable=False)
    reported_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    assigned_to_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    assigned_user = relationship("User", back_populates="complaints", foreign_keys=[assigned_to_id])
    indicators = relationship("Indicator", back_populates="complaint", cascade="all, delete-orphan")
    investigations = relationship("Investigation", back_populates="complaint", cascade="all, delete-orphan")
    evidence_items = relationship("Evidence", back_populates="complaint")
    reports = relationship("Report", back_populates="complaint")

    __table_args__ = (
        Index("ix_complaints_risk_status", "risk_level", "status"),
    )


class Indicator(Base):
    __tablename__ = "indicators"

    id = Column(Integer, primary_key=True, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True)
    indicator_type = Column(String(32), nullable=False, index=True)
    # phone | email | url | upi | domain | social_handle | transaction_ref | ifsc | bank_account
    value = Column(String(512), nullable=False, index=True)
    normalized_value = Column(String(512), nullable=False, index=True)
    confidence = Column(Float, default=0.9, nullable=False)
    extraction_method = Column(String(48), default="regex+nlp", nullable=False)
    is_suspicious = Column(Boolean, default=False, nullable=False, index=True)
    context_snippet = Column(String(300), nullable=True)
    is_simulated = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    complaint = relationship("Complaint", back_populates="indicators")

    __table_args__ = (
        UniqueConstraint("complaint_id", "indicator_type", "normalized_value", name="uq_complaint_indicator"),
        Index("ix_indicator_type_norm", "indicator_type", "normalized_value"),
    )


class Website(Base):
    __tablename__ = "websites"

    id = Column(Integer, primary_key=True, index=True)
    url = Column(String(1024), nullable=False)
    normalized_url = Column(String(1024), nullable=False, index=True)
    domain = Column(String(255), nullable=False, index=True)
    scheme = Column(String(12), nullable=False, default="https")
    ip_addresses = Column(JSON, default=list, nullable=False)
    is_https = Column(Boolean, default=False, nullable=False)
    ssl_valid = Column(Boolean, default=False, nullable=False)
    ssl_issuer = Column(String(255), nullable=True)
    ssl_expires_at = Column(String(64), nullable=True)
    http_status = Column(Integer, nullable=True)
    redirect_chain = Column(JSON, default=list, nullable=False)
    page_title = Column(String(255), nullable=True)
    suspicious_patterns = Column(JSON, default=list, nullable=False)
    has_login_form = Column(Boolean, default=False, nullable=False)
    has_payment_form = Column(Boolean, default=False, nullable=False)
    content_flags = Column(JSON, default=list, nullable=False)
    domain_info = Column(JSON, default=dict, nullable=False)
    risk_score = Column(Float, default=0.0, nullable=False, index=True)
    risk_level = Column(String(16), default="LOW", nullable=False, index=True)
    risk_reasons = Column(JSON, default=list, nullable=False)
    analysis_mode = Column(String(32), default="heuristic_simulated", nullable=False)
    # live_safe | heuristic_simulated | blocked_ssrf
    summary = Column(Text, nullable=True)
    screenshot_path = Column(String(512), nullable=True)
    is_simulated = Column(Boolean, default=False, nullable=False)
    last_checked_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    submitted_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    evidence_items = relationship("Evidence", back_populates="website")


class Investigation(Base):
    __tablename__ = "investigations"

    id = Column(Integer, primary_key=True, index=True)
    investigation_code = Column(String(48), unique=True, nullable=False, index=True)
    complaint_id = Column(Integer, ForeignKey("complaints.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(24), default="pending", nullable=False, index=True)  # pending | running | completed | failed
    llm_provider = Column(String(32), default="fallback_local", nullable=False)  # ollama | fallback_local
    llm_model = Column(String(64), default="rule-synthesizer-v1", nullable=False)
    progress_percent = Column(Integer, default=0, nullable=False)
    agent_steps = Column(JSON, default=list, nullable=False)
    findings = Column(JSON, default=dict, nullable=False)
    executive_summary = Column(Text, nullable=True)
    activity_logs = Column(JSON, default=list, nullable=False)
    risk_score = Column(Float, default=0.0, nullable=False)
    risk_level = Column(String(16), default="LOW", nullable=False)
    is_simulated = Column(Boolean, default=False, nullable=False)
    started_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    complaint = relationship("Complaint", back_populates="investigations")
    created_by_user = relationship("User", back_populates="investigations")


class RelationshipEdge(Base):
    __tablename__ = "relationships"

    id = Column(Integer, primary_key=True, index=True)
    source_node_id = Column(String(200), nullable=False, index=True)
    source_type = Column(String(40), nullable=False)
    source_label = Column(String(255), nullable=False)
    target_node_id = Column(String(200), nullable=False, index=True)
    target_type = Column(String(40), nullable=False)
    target_label = Column(String(255), nullable=False)
    relation_type = Column(String(64), nullable=False, index=True)
    # contains_phone | contains_upi | references_url | hosted_on_domain | contains_email | mentions_handle | linked_complaint
    weight = Column(Float, default=1.0, nullable=False)
    complaint_id = Column(Integer, ForeignKey("complaints.id", ondelete="CASCADE"), nullable=True, index=True)
    extra_metadata = Column(JSON, default=dict, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("source_node_id", "target_node_id", "relation_type", name="uq_relationship_edge"),
    )


class Evidence(Base):
    __tablename__ = "evidence"

    id = Column(Integer, primary_key=True, index=True)
    evidence_code = Column(String(48), unique=True, nullable=False, index=True)
    title = Column(String(255), nullable=False)
    evidence_type = Column(String(48), nullable=False, default="document")
    # document | screenshot | log | complaint_file | url_snapshot
    file_name = Column(String(255), nullable=False)
    stored_path = Column(String(512), nullable=False)
    mime_type = Column(String(120), nullable=False, default="application/octet-stream")
    file_size = Column(Integer, nullable=False, default=0)
    sha256_hash = Column(String(64), nullable=False, index=True)
    integrity_status = Column(String(24), default="verified", nullable=False)  # verified | tampered | missing
    last_verified_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    description = Column(Text, nullable=True)
    chain_of_custody = Column(JSON, default=list, nullable=False)
    is_simulated = Column(Boolean, default=False, nullable=False)
    complaint_id = Column(Integer, ForeignKey("complaints.id", ondelete="SET NULL"), nullable=True, index=True)
    website_id = Column(Integer, ForeignKey("websites.id", ondelete="SET NULL"), nullable=True)
    uploaded_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    complaint = relationship("Complaint", back_populates="evidence_items")
    website = relationship("Website", back_populates="evidence_items")


class Report(Base):
    __tablename__ = "reports"

    id = Column(Integer, primary_key=True, index=True)
    report_code = Column(String(48), unique=True, nullable=False, index=True)
    title = Column(String(255), nullable=False)
    report_type = Column(String(40), nullable=False, default="investigation")
    # investigation | legal_notice_draft
    complaint_id = Column(Integer, ForeignKey("complaints.id", ondelete="SET NULL"), nullable=True, index=True)
    investigation_id = Column(Integer, ForeignKey("investigations.id", ondelete="SET NULL"), nullable=True)
    risk_level = Column(String(16), default="LOW", nullable=False)
    risk_score = Column(Float, default=0.0, nullable=False)
    analyst_observations = Column(Text, nullable=True)
    pdf_path = Column(String(512), nullable=True)
    csv_path = Column(String(512), nullable=True)
    xlsx_path = Column(String(512), nullable=True)
    payload_snapshot = Column(JSON, default=dict, nullable=False)
    is_simulated = Column(Boolean, default=False, nullable=False)
    generated_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    complaint = relationship("Complaint", back_populates="reports")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(Integer, primary_key=True, index=True)
    alert_code = Column(String(48), unique=True, nullable=False, index=True)
    title = Column(String(255), nullable=False)
    message = Column(Text, nullable=False)
    severity = Column(String(16), default="MEDIUM", nullable=False, index=True)  # LOW | MEDIUM | HIGH | CRITICAL
    source_type = Column(String(40), default="patrol", nullable=False)  # patrol | website | complaint | correlation | system
    reference_id = Column(String(80), nullable=True)
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    is_simulated = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class PatrolSource(Base):
    __tablename__ = "patrol_sources"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(160), nullable=False, unique=True)
    source_type = Column(String(48), nullable=False, default="public_feed")
    # public_feed | submitted_urls | phishing_watchlist | complaint_indicators
    source_url = Column(String(512), nullable=True)
    description = Column(Text, nullable=True)
    schedule_interval_minutes = Column(Integer, default=60, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    last_run_at = Column(DateTime(timezone=True), nullable=True)
    items_checked = Column(Integer, default=0, nullable=False)
    alerts_generated = Column(Integer, default=0, nullable=False)
    is_simulated = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class PatrolRun(Base):
    __tablename__ = "patrol_runs"

    id = Column(Integer, primary_key=True, index=True)
    run_code = Column(String(48), unique=True, nullable=False, index=True)
    source_id = Column(Integer, ForeignKey("patrol_sources.id", ondelete="SET NULL"), nullable=True)
    source_name = Column(String(160), nullable=False)
    status = Column(String(24), default="completed", nullable=False)
    urls_analyzed = Column(Integer, default=0, nullable=False)
    duplicates_detected = Column(Integer, default=0, nullable=False)
    alerts_created = Column(Integer, default=0, nullable=False)
    findings = Column(JSON, default=list, nullable=False)
    is_simulated = Column(Boolean, default=True, nullable=False)
    started_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    username = Column(String(64), default="system", nullable=False, index=True)
    role = Column(String(24), default="system", nullable=False)
    action = Column(String(80), nullable=False, index=True)
    resource_type = Column(String(48), nullable=False, index=True)
    resource_id = Column(String(80), nullable=True)
    status = Column(String(24), default="success", nullable=False)
    ip_address = Column(String(64), nullable=True)
    details = Column(JSON, default=dict, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)


class SystemSetting(Base):
    __tablename__ = "system_settings"

    id = Column(Integer, primary_key=True, index=True)
    key = Column(String(80), unique=True, nullable=False, index=True)
    value = Column(JSON, nullable=False)
    description = Column(String(255), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
