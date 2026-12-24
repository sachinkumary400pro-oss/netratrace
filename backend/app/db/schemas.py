from datetime import datetime
from typing import Any, Optional
from pydantic import BaseModel, ConfigDict, Field


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    email: str
    full_name: str
    badge_number: Optional[str] = None
    department: str
    role: str
    is_active: bool
    created_at: datetime
    last_login_at: Optional[datetime] = None


class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=64)
    email: str = Field(..., min_length=5, max_length=120)
    full_name: str = Field(..., min_length=2, max_length=120)
    badge_number: Optional[str] = None
    department: str = "Cyber Crime Wing, TN Police"
    role: str = Field(default="investigator", pattern="^(admin|investigator)$")
    password: str = Field(..., min_length=6, max_length=128)


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    badge_number: Optional[str] = None
    department: Optional[str] = None
    role: Optional[str] = Field(default=None, pattern="^(admin|investigator)$")
    is_active: Optional[bool] = None
    password: Optional[str] = Field(default=None, min_length=6, max_length=128)


class LoginRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class IndicatorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    complaint_id: int
    indicator_type: str
    value: str
    normalized_value: str
    confidence: float
    extraction_method: str
    is_suspicious: bool
    context_snippet: Optional[str] = None
    is_simulated: bool
    created_at: datetime


class ComplaintCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=255)
    description: str = Field(..., min_length=10)
    complainant_name: Optional[str] = "Anonymous Citizen"
    district: str = "Chennai"
    category: str = "Online Financial Fraud"
    loss_amount_inr: float = Field(default=0.0, ge=0.0)
    source: str = "manual"
    auto_analyze: bool = True


class ComplaintOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    case_number: str
    title: str
    description: str
    complainant_name: Optional[str]
    district: str
    category: str
    source: str
    loss_amount_inr: float
    status: str
    risk_score: float
    risk_level: str
    risk_reasons: list[Any]
    confidence: float
    ai_summary: Optional[str]
    is_simulated: bool
    reported_at: datetime
    created_at: datetime
    updated_at: datetime
    indicator_count: int = 0
    indicators: list[IndicatorOut] = []


class WebsiteAnalyzeRequest(BaseModel):
    url: str = Field(..., min_length=4, max_length=1024)
    force_live: bool = True


class WebsiteOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    url: str
    normalized_url: str
    domain: str
    scheme: str
    ip_addresses: list[str]
    is_https: bool
    ssl_valid: bool
    ssl_issuer: Optional[str]
    ssl_expires_at: Optional[str]
    http_status: Optional[int]
    redirect_chain: list[Any]
    page_title: Optional[str]
    suspicious_patterns: list[str]
    has_login_form: bool
    has_payment_form: bool
    content_flags: list[str]
    domain_info: dict[str, Any]
    risk_score: float
    risk_level: str
    risk_reasons: list[Any]
    analysis_mode: str
    summary: Optional[str]
    screenshot_path: Optional[str]
    is_simulated: bool
    last_checked_at: datetime
    created_at: datetime


class InvestigationRunRequest(BaseModel):
    complaint_id: int
    use_ollama: bool = True


class InvestigationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    investigation_code: str
    complaint_id: int
    status: str
    llm_provider: str
    llm_model: str
    progress_percent: int
    agent_steps: list[Any]
    findings: dict[str, Any]
    executive_summary: Optional[str]
    activity_logs: list[Any]
    risk_score: float
    risk_level: str
    is_simulated: bool
    started_at: datetime
    completed_at: Optional[datetime]
    case_number: Optional[str] = None
    complaint_title: Optional[str] = None


class EvidenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    evidence_code: str
    title: str
    evidence_type: str
    file_name: str
    mime_type: str
    file_size: int
    sha256_hash: str
    integrity_status: str
    last_verified_at: datetime
    description: Optional[str]
    chain_of_custody: list[Any]
    is_simulated: bool
    complaint_id: Optional[int]
    website_id: Optional[int]
    created_at: datetime


class ReportCreateRequest(BaseModel):
    complaint_id: int
    report_type: str = Field(default="investigation", pattern="^(investigation|legal_notice_draft)$")
    analyst_observations: Optional[str] = ""


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    report_code: str
    title: str
    report_type: str
    complaint_id: Optional[int]
    investigation_id: Optional[int]
    risk_level: str
    risk_score: float
    analyst_observations: Optional[str]
    has_pdf: bool = False
    has_csv: bool = False
    has_xlsx: bool = False
    payload_snapshot: dict[str, Any]
    is_simulated: bool
    created_at: datetime


class AlertOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    alert_code: str
    title: str
    message: str
    severity: str
    source_type: str
    reference_id: Optional[str]
    is_read: bool
    is_simulated: bool
    created_at: datetime


class PatrolSourceCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=160)
    source_type: str = "public_feed"
    source_url: Optional[str] = None
    description: Optional[str] = None
    schedule_interval_minutes: int = Field(default=60, ge=5, le=1440)
    is_active: bool = True


class PatrolRunRequest(BaseModel):
    source_id: Optional[int] = None
    urls: list[str] = Field(default_factory=list)


class RiskConfigUpdate(BaseModel):
    weights: dict[str, float]
    thresholds: dict[str, float]


class SystemSettingUpdate(BaseModel):
    value: Any
    description: Optional[str] = None
