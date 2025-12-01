"""Pydantic schemas for request/response validation."""
from pydantic import BaseModel, Field, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


# Enums
class ClaimType(str, Enum):
    AUTO = "auto"
    HEALTH = "health"
    PROPERTY = "property"
    LIFE = "life"


class ClaimStatus(str, Enum):
    SUBMITTED = "submitted"
    PROCESSING = "processing"
    REVIEW = "review"
    APPROVED = "approved"
    REJECTED = "rejected"
    SETTLED = "settled"


class Priority(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class UserRole(str, Enum):
    CUSTOMER = "customer"
    AGENT = "agent"
    ADMIN = "admin"
    AUDITOR = "auditor"


# User Schemas
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8)
    full_name: str
    role: UserRole = UserRole.CUSTOMER


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    user_id: Optional[str] = None
    email: Optional[str] = None


# Claim Schemas
class ClaimCreate(BaseModel):
    claim_type: ClaimType
    incident_date: datetime
    incident_description: str = Field(..., min_length=10)
    claim_amount: float = Field(..., gt=0)


class ClaimUpdate(BaseModel):
    status: Optional[ClaimStatus] = None
    priority: Optional[Priority] = None
    approved_amount: Optional[float] = None
    ai_recommendation: Optional[str] = None


class ClaimResponse(BaseModel):
    id: str
    claim_number: str
    user_id: str
    claim_type: str
    incident_date: datetime
    incident_description: str
    claim_amount: float
    approved_amount: Optional[float]
    status: str
    priority: str
    fraud_score: float
    compliance_score: float
    auto_decision: Optional[str]
    ai_recommendation: Optional[str]
    submitted_at: datetime
    processed_at: Optional[datetime]
    settled_at: Optional[datetime]

    class Config:
        from_attributes = True


class ClaimListResponse(BaseModel):
    claims: List[ClaimResponse]
    total: int
    page: int
    page_size: int


# Document Schemas
class DocumentResponse(BaseModel):
    id: str
    claim_id: str
    filename: str
    file_type: Optional[str]
    file_size: Optional[int]
    document_type: Optional[str]
    confidence_score: Optional[float]
    uploaded_at: datetime
    analyzed_at: Optional[datetime]

    class Config:
        from_attributes = True


class DocumentAnalysis(BaseModel):
    document_id: str
    document_type: str
    extracted_text: str
    key_information: Dict[str, Any]
    confidence_score: float
    validation_status: str
    issues_found: List[str]


# Fraud Detection Schemas
class FraudIndicator(BaseModel):
    indicator_name: str
    description: str
    risk_level: str
    confidence: float


class FraudAnalysisResult(BaseModel):
    claim_id: str
    overall_risk_score: float
    risk_level: str  # low, medium, high, critical
    indicators: List[FraudIndicator]
    recommendation: str
    explanation: str
    requires_manual_review: bool


# Compliance Schemas
class ComplianceViolation(BaseModel):
    rule_name: str
    regulation: str
    severity: str
    description: str
    remediation: str


class ComplianceCheckResult(BaseModel):
    claim_id: str
    compliance_score: float
    is_compliant: bool
    violations: List[ComplianceViolation]
    recommendations: List[str]
    checked_regulations: List[str]


# Communication Schemas
class CommunicationRequest(BaseModel):
    channel: str = "email"  # email, sms, in-app
    recipient: str
    template_type: str  # claim_received, status_update, approval, rejection, etc.
    custom_message: Optional[str] = None


class CommunicationResponse(BaseModel):
    id: str
    claim_id: str
    channel: str
    recipient: str
    subject: Optional[str]
    content: str
    status: str
    sent_at: Optional[datetime]

    class Config:
        from_attributes = True


# Audit Schemas
class AuditLogResponse(BaseModel):
    id: str
    claim_id: str
    action: str
    action_by: Optional[str]
    action_details: Optional[Dict[str, Any]]
    ai_explanation: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True


class AuditTrailResponse(BaseModel):
    claim_id: str
    claim_number: str
    logs: List[AuditLogResponse]
    total_actions: int


# Dashboard Schemas
class DashboardStats(BaseModel):
    total_claims: int
    pending_claims: int
    approved_claims: int
    rejected_claims: int
    total_amount_claimed: float
    total_amount_approved: float
    average_processing_time_hours: float
    fraud_detected_count: int
    compliance_violations_count: int


class ClaimsByStatus(BaseModel):
    status: str
    count: int
    percentage: float


class ClaimsByType(BaseModel):
    claim_type: str
    count: int
    total_amount: float


class ProcessingMetrics(BaseModel):
    date: datetime
    claims_processed: int
    average_time_hours: float
    auto_approved: int
    manual_review: int


# Agent Response Schemas
class AgentDecision(BaseModel):
    decision: str
    confidence: float
    reasoning: str
    next_steps: List[str]
    human_review_required: bool


class WorkflowState(BaseModel):
    claim_id: str
    current_step: str
    completed_steps: List[str]
    pending_steps: List[str]
    decisions: List[AgentDecision]
    final_outcome: Optional[str]

