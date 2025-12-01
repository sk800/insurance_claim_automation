"""Database configuration and session management."""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, Integer, String, Float, DateTime, Text, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from ..config import settings

# Create async engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True
)

# Create async session factory
async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# Create base class for models
Base = declarative_base()


def generate_uuid():
    return str(uuid.uuid4())


# Database Models
class User(Base):
    """User model for authentication and authorization."""
    __tablename__ = "users"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    email = Column(String, unique=True, nullable=False, index=True)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String)
    role = Column(String, default="customer")  # customer, agent, admin, auditor
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    claims = relationship("Claim", back_populates="user")


class Claim(Base):
    """Main claim model."""
    __tablename__ = "claims"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    claim_number = Column(String, unique=True, nullable=False, index=True)
    user_id = Column(String, ForeignKey("users.id"), nullable=False)
    
    # Claim Details
    claim_type = Column(String, nullable=False)  # auto, health, property, life
    incident_date = Column(DateTime, nullable=False)
    incident_description = Column(Text)
    claim_amount = Column(Float)
    approved_amount = Column(Float)
    
    # Status Tracking
    status = Column(String, default="submitted")  # submitted, processing, review, approved, rejected, settled
    priority = Column(String, default="medium")  # low, medium, high, critical
    
    # AI Analysis Results
    fraud_score = Column(Float, default=0.0)
    compliance_score = Column(Float, default=0.0)
    auto_decision = Column(String)
    ai_recommendation = Column(Text)
    
    # Timestamps
    submitted_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime)
    settled_at = Column(DateTime)
    
    # Relationships
    user = relationship("User", back_populates="claims")
    documents = relationship("Document", back_populates="claim")
    audit_logs = relationship("AuditLog", back_populates="claim")
    communications = relationship("Communication", back_populates="claim")


class Document(Base):
    """Document model for claim attachments."""
    __tablename__ = "documents"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    claim_id = Column(String, ForeignKey("claims.id"), nullable=False)
    
    filename = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    file_type = Column(String)  # pdf, image, docx, etc.
    file_size = Column(Integer)
    
    # AI Analysis
    extracted_text = Column(Text)
    analysis_result = Column(JSON)
    document_type = Column(String)  # invoice, medical_report, police_report, etc.
    confidence_score = Column(Float)
    
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    analyzed_at = Column(DateTime)
    
    claim = relationship("Claim", back_populates="documents")


class AuditLog(Base):
    """Audit trail for all claim actions."""
    __tablename__ = "audit_logs"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    claim_id = Column(String, ForeignKey("claims.id"), nullable=False)
    
    action = Column(String, nullable=False)
    action_by = Column(String)  # user_id or "system"
    action_details = Column(JSON)
    ai_explanation = Column(Text)  # Explainability for AI decisions
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    claim = relationship("Claim", back_populates="audit_logs")


class Communication(Base):
    """Customer communication records."""
    __tablename__ = "communications"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    claim_id = Column(String, ForeignKey("claims.id"), nullable=False)
    
    channel = Column(String)  # email, sms, in-app
    recipient = Column(String)
    subject = Column(String)
    content = Column(Text)
    template_used = Column(String)
    
    status = Column(String, default="pending")  # pending, sent, delivered, failed
    sent_at = Column(DateTime)
    
    claim = relationship("Claim", back_populates="communications")


class FraudPattern(Base):
    """Known fraud patterns for detection."""
    __tablename__ = "fraud_patterns"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    pattern_name = Column(String, nullable=False)
    pattern_description = Column(Text)
    pattern_rules = Column(JSON)
    risk_weight = Column(Float, default=1.0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class ComplianceRule(Base):
    """Regulatory compliance rules."""
    __tablename__ = "compliance_rules"
    
    id = Column(String, primary_key=True, default=generate_uuid)
    rule_name = Column(String, nullable=False)
    regulation = Column(String)  # HIPAA, GDPR, etc.
    rule_description = Column(Text)
    rule_criteria = Column(JSON)
    severity = Column(String, default="medium")  # low, medium, high, critical
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


async def get_db():
    """Dependency for getting database session."""
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db():
    """Initialize database and create tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

