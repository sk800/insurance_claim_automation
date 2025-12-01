"""
FastAPI Backend for AI-Driven Insurance Claims Processing System

This module provides the REST API for:
- Claims management (CRUD operations)
- Document upload and analysis
- Fraud detection
- Compliance checking
- Customer communication
- Audit trail access
- AI agent interaction
"""
from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, Query, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update
from sqlalchemy.orm import selectinload
from typing import List, Optional
from datetime import datetime
import uuid
import os

from .config import settings
from .database.db import get_db, init_db, async_session, Claim, User, Document, AuditLog, Communication
from .models.schemas import (
    ClaimCreate, ClaimResponse, ClaimUpdate, ClaimStatus,
    UserCreate, UserResponse, Token,
    DocumentResponse, DocumentAnalysis,
    FraudAnalysisResult, ComplianceCheckResult,
    CommunicationRequest, CommunicationResponse,
    AuditLogResponse, AuditTrailResponse, DashboardStats
)
from .services.document_service import DocumentService
from .services.fraud_service import FraudDetectionService
from .services.compliance_service import ComplianceService
from .services.audit_service import AuditService
from .services.communication_service import CommunicationService
from .agents.claims_workflow import ClaimsWorkflow
from .agents.claims_agent import ClaimsAgent

# Initialize FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    description="AI-Driven End-to-End Autonomous Claims Processing System",
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
document_service = DocumentService()
fraud_service = FraudDetectionService()
compliance_service = ComplianceService()
audit_service = AuditService()
communication_service = CommunicationService()

# Initialize agents
claims_workflow = ClaimsWorkflow()
claims_agent = ClaimsAgent()


# Startup event
@app.on_event("startup")
async def startup_event():
    """Initialize database on startup."""
    await init_db()
    # Create upload directory
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)


# ==================== HEALTH CHECK ====================

# @app.get("/health")
# async def health_check():
#     """Health check endpoint."""
#     return {
#         "status": "healthy",
#         "app": settings.APP_NAME,
#         "version": settings.APP_VERSION,
#         "timestamp": datetime.utcnow().isoformat()
#     }


# ==================== CLAIMS ENDPOINTS ====================

@app.post("/api/claims", response_model=ClaimResponse)
async def create_claim(
    claim: ClaimCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new insurance claim.
    This initiates the FNOL (First Notice of Loss) process.
    """
    # Generate claim number
    claim_number = f"CLM-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8].upper()}"
    
    # Create claim record
    db_claim = Claim(
        id=str(uuid.uuid4()),
        claim_number=claim_number,
        user_id="default_user",  # In production, get from auth
        claim_type=claim.claim_type.value,
        incident_date=claim.incident_date,
        incident_description=claim.incident_description,
        claim_amount=claim.claim_amount,
        status="submitted",
        priority="medium",
        submitted_at=datetime.utcnow()
    )
    
    db.add(db_claim)
    
    # Create initial audit log
    audit_log = AuditLog(
        id=str(uuid.uuid4()),
        claim_id=db_claim.id,
        action="claim_submitted",
        action_by="system",
        action_details={
            "claim_type": claim.claim_type.value,
            "amount": claim.claim_amount
        },
        ai_explanation="New claim submitted and registered in the system."
    )
    db.add(audit_log)
    
    await db.commit()
    await db.refresh(db_claim)
    
    # AUTO-PROCESS: Run fraud check, compliance check, and make decision automatically
    background_tasks.add_task(
        auto_process_claim,
        db_claim.id,
        claim_number,
        {
            "claim_type": claim.claim_type.value,
            "incident_date": claim.incident_date.isoformat(),
            "incident_description": claim.incident_description,
            "claim_amount": claim.claim_amount
        }
    )
    
    return db_claim


@app.get("/api/claims", response_model=List[ClaimResponse])
async def list_claims(
    status: Optional[str] = None,
    claim_type: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db)
):
    """List all claims with optional filtering."""
    query = select(Claim)
    
    if status:
        query = query.filter(Claim.status == status)
    if claim_type:
        query = query.filter(Claim.claim_type == claim_type)
    
    query = query.order_by(Claim.submitted_at.desc()).offset(skip).limit(limit)
    
    result = await db.execute(query)
    claims = result.scalars().all()
    
    return claims


@app.get("/api/claims/{claim_id}", response_model=ClaimResponse)
async def get_claim(claim_id: str, db: AsyncSession = Depends(get_db)):
    """Get a specific claim by ID or claim number."""
    # Try to find by ID first
    result = await db.execute(
        select(Claim).filter(Claim.id == claim_id)
    )
    claim = result.scalar_one_or_none()
    
    # If not found, try by claim_number
    if not claim:
        result = await db.execute(
            select(Claim).filter(Claim.claim_number == claim_id)
        )
        claim = result.scalar_one_or_none()
    
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    return claim


@app.put("/api/claims/{claim_id}", response_model=ClaimResponse)
async def update_claim(
    claim_id: str,
    claim_update: ClaimUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a claim's status or details."""
    result = await db.execute(
        select(Claim).filter(Claim.id == claim_id)
    )
    claim = result.scalar_one_or_none()
    
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    # Track changes for audit
    changes = {}
    
    if claim_update.status:
        changes["status"] = {"from": claim.status, "to": claim_update.status.value}
        claim.status = claim_update.status.value
        
        if claim_update.status == ClaimStatus.APPROVED:
            claim.processed_at = datetime.utcnow()
        elif claim_update.status == ClaimStatus.SETTLED:
            claim.settled_at = datetime.utcnow()
    
    if claim_update.priority:
        changes["priority"] = {"from": claim.priority, "to": claim_update.priority.value}
        claim.priority = claim_update.priority.value
    
    if claim_update.approved_amount is not None:
        changes["approved_amount"] = {"from": claim.approved_amount, "to": claim_update.approved_amount}
        claim.approved_amount = claim_update.approved_amount
    
    # Create audit log
    if changes:
        audit_log = AuditLog(
            id=str(uuid.uuid4()),
            claim_id=claim_id,
            action="status_change",
            action_by="admin",  # In production, get from auth
            action_details=changes
        )
        db.add(audit_log)
    
    await db.commit()
    await db.refresh(claim)
    
    return claim


# ==================== DOCUMENT ENDPOINTS ====================

@app.post("/api/claims/{claim_id}/documents", response_model=DocumentResponse)
async def upload_document(
    claim_id: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """Upload a document for a claim."""
    # Verify claim exists
    result = await db.execute(
        select(Claim).filter(Claim.id == claim_id)
    )
    claim = result.scalar_one_or_none()
    
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    # Validate file
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type not allowed. Allowed: {settings.ALLOWED_EXTENSIONS}"
        )
    
    # Read file content
    content = await file.read()
    
    if len(content) > settings.MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large")
    
    # Save document
    doc_info = await document_service.save_document(content, file.filename, claim_id)
    
    # Create document record
    db_document = Document(
        id=str(uuid.uuid4()),
        claim_id=claim_id,
        filename=doc_info["filename"],
        file_path=doc_info["file_path"],
        file_type=doc_info["file_type"],
        file_size=doc_info["file_size"],
        uploaded_at=datetime.utcnow()
    )
    
    db.add(db_document)
    
    # Create audit log
    audit_log = AuditLog(
        id=str(uuid.uuid4()),
        claim_id=claim_id,
        action="document_uploaded",
        action_by="user",
        action_details={"filename": file.filename, "file_type": doc_info["file_type"]}
    )
    db.add(audit_log)
    
    await db.commit()
    await db.refresh(db_document)
    
    return db_document


@app.post("/api/claims/{claim_id}/documents/{document_id}/analyze", response_model=DocumentAnalysis)
async def analyze_document(
    claim_id: str,
    document_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Analyze an uploaded document using AI."""
    # Get document
    result = await db.execute(
        select(Document).filter(Document.id == document_id, Document.claim_id == claim_id)
    )
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    
    # Get claim for context
    claim_result = await db.execute(
        select(Claim).filter(Claim.id == claim_id)
    )
    claim = claim_result.scalar_one_or_none()
    
    # Extract text
    extracted_text = await document_service.extract_text(
        document.file_path,
        document.file_type
    )
    
    # Analyze document
    analysis = await document_service.analyze_document(
        extracted_text=extracted_text,
        claim_type=claim.claim_type,
        claim_description=claim.incident_description
    )
    
    # Update document record
    document.extracted_text = extracted_text
    document.analysis_result = analysis
    document.document_type = analysis.get("document_type")
    document.confidence_score = analysis.get("confidence_score")
    document.analyzed_at = datetime.utcnow()
    
    # Create audit log
    audit_log = AuditLog(
        id=str(uuid.uuid4()),
        claim_id=claim_id,
        action="document_analyzed",
        action_by="system",
        action_details={"document_type": analysis.get("document_type")},
        ai_explanation=f"Document identified as {analysis.get('document_type')} with {analysis.get('confidence_score', 0):.0%} confidence."
    )
    db.add(audit_log)
    
    await db.commit()
    
    return DocumentAnalysis(
        document_id=document_id,
        document_type=analysis.get("document_type", "unknown"),
        extracted_text=extracted_text[:1000],  # Limit for response
        key_information=analysis.get("key_information", {}),
        confidence_score=analysis.get("confidence_score", 0),
        validation_status=analysis.get("validation_status", "unknown"),
        issues_found=analysis.get("issues_found", [])
    )


@app.get("/api/claims/{claim_id}/documents", response_model=List[DocumentResponse])
async def list_documents(claim_id: str, db: AsyncSession = Depends(get_db)):
    """List all documents for a claim."""
    result = await db.execute(
        select(Document).filter(Document.claim_id == claim_id)
    )
    documents = result.scalars().all()
    return documents


# ==================== FRAUD DETECTION ENDPOINTS ====================

@app.post("/api/claims/{claim_id}/fraud-check", response_model=FraudAnalysisResult)
async def check_fraud(claim_id: str, db: AsyncSession = Depends(get_db)):
    """Run fraud detection analysis on a claim."""
    # Get claim
    result = await db.execute(
        select(Claim).filter(Claim.id == claim_id)
    )
    claim = result.scalar_one_or_none()
    
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    # Get documents
    doc_result = await db.execute(
        select(Document).filter(Document.claim_id == claim_id)
    )
    documents = doc_result.scalars().all()
    
    # Prepare claim data
    claim_data = {
        "id": claim.id,
        "claim_type": claim.claim_type,
        "claim_amount": claim.claim_amount,
        "incident_date": claim.incident_date.isoformat() if claim.incident_date else None,
        "incident_description": claim.incident_description,
        "submitted_at": claim.submitted_at.isoformat() if claim.submitted_at else None
    }
    
    # Prepare document data
    doc_data = [
        {
            "document_type": doc.document_type,
            "summary": doc.analysis_result.get("summary") if doc.analysis_result else None
        }
        for doc in documents
    ]
    
    # Run fraud analysis
    fraud_result = await fraud_service.analyze_claim(
        claim_data=claim_data,
        documents=doc_data
    )
    
    # Update claim
    claim.fraud_score = fraud_result["overall_risk_score"]
    
    # Create audit log
    audit_log = AuditLog(
        id=str(uuid.uuid4()),
        claim_id=claim_id,
        action="fraud_check",
        action_by="system",
        action_details={
            "risk_score": fraud_result["overall_risk_score"],
            "risk_level": fraud_result["risk_level"]
        },
        ai_explanation=fraud_result["explanation"]
    )
    db.add(audit_log)
    
    await db.commit()
    
    return FraudAnalysisResult(**fraud_result)


# ==================== COMPLIANCE ENDPOINTS ====================

@app.post("/api/claims/{claim_id}/compliance-check", response_model=ComplianceCheckResult)
async def check_compliance(claim_id: str, db: AsyncSession = Depends(get_db)):
    """Run compliance check on a claim."""
    # Get claim
    result = await db.execute(
        select(Claim).filter(Claim.id == claim_id)
    )
    claim = result.scalar_one_or_none()
    
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    # Get audit logs
    audit_result = await db.execute(
        select(AuditLog).filter(AuditLog.claim_id == claim_id)
    )
    audit_logs = audit_result.scalars().all()
    
    # Prepare data
    claim_data = {
        "id": claim.id,
        "claim_type": claim.claim_type,
        "claim_amount": claim.claim_amount,
        "status": claim.status,
        "submitted_at": claim.submitted_at.isoformat() if claim.submitted_at else None
    }
    
    audit_data = [
        {"action": log.action, "created_at": log.created_at.isoformat()}
        for log in audit_logs
    ]
    
    # Run compliance check
    compliance_result = await compliance_service.check_compliance(
        claim_data=claim_data,
        documents=[],
        audit_logs=audit_data
    )
    
    # Update claim
    claim.compliance_score = compliance_result["compliance_score"]
    
    # Create audit log
    audit_log = AuditLog(
        id=str(uuid.uuid4()),
        claim_id=claim_id,
        action="compliance_check",
        action_by="system",
        action_details={
            "compliance_score": compliance_result["compliance_score"],
            "is_compliant": compliance_result["is_compliant"]
        },
        ai_explanation=f"Compliance check completed. Score: {compliance_result['compliance_score']:.0%}"
    )
    db.add(audit_log)
    
    await db.commit()
    
    return ComplianceCheckResult(**compliance_result)


@app.get("/api/compliance/rules")
async def get_compliance_rules(regulation: Optional[str] = None):
    """Get compliance rules, optionally filtered by regulation."""
    rules = await compliance_service.get_compliance_rules(regulation)
    return rules


# ==================== COMMUNICATION ENDPOINTS ====================

@app.post("/api/claims/{claim_id}/communicate", response_model=CommunicationResponse)
async def send_communication(
    claim_id: str,
    request: CommunicationRequest,
    db: AsyncSession = Depends(get_db)
):
    """Send automated communication to customer."""
    # Get claim
    result = await db.execute(
        select(Claim).filter(Claim.id == claim_id)
    )
    claim = result.scalar_one_or_none()
    
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    # Prepare claim data for template
    claim_data = {
        "claim_number": claim.claim_number,
        "claim_type": claim.claim_type,
        "claim_amount": claim.claim_amount,
        "approved_amount": claim.approved_amount,
        "status": claim.status,
        "customer_name": "Valued Customer"  # In production, get from user profile
    }
    
    # Generate communication
    comm_result = await communication_service.generate_communication(
        template_type=request.template_type,
        claim_data=claim_data,
        additional_context={"custom_message": request.custom_message} if request.custom_message else None
    )
    
    if not comm_result.get("success"):
        raise HTTPException(status_code=500, detail=comm_result.get("error"))
    
    # Send notification
    send_result = await communication_service.send_notification(
        channel=request.channel,
        recipient=request.recipient,
        subject=comm_result.get("subject", ""),
        content=comm_result.get("content", "")
    )
    
    # Create communication record
    db_comm = Communication(
        id=str(uuid.uuid4()),
        claim_id=claim_id,
        channel=request.channel,
        recipient=request.recipient,
        subject=comm_result.get("subject"),
        content=comm_result.get("content"),
        template_used=request.template_type,
        status=send_result.get("status", "sent"),
        sent_at=datetime.utcnow() if send_result.get("success") else None
    )
    
    db.add(db_comm)
    
    # Create audit log
    audit_log = AuditLog(
        id=str(uuid.uuid4()),
        claim_id=claim_id,
        action="communication_sent",
        action_by="system",
        action_details={
            "channel": request.channel,
            "template": request.template_type
        }
    )
    db.add(audit_log)
    
    await db.commit()
    await db.refresh(db_comm)
    
    return db_comm


@app.get("/api/claims/{claim_id}/communications", response_model=List[CommunicationResponse])
async def list_communications(claim_id: str, db: AsyncSession = Depends(get_db)):
    """List all communications for a claim."""
    result = await db.execute(
        select(Communication).filter(Communication.claim_id == claim_id)
    )
    communications = result.scalars().all()
    return communications


@app.get("/api/communication/templates")
async def get_communication_templates():
    """Get available communication templates."""
    return communication_service.get_available_templates()


# ==================== AUDIT TRAIL ENDPOINTS ====================

@app.get("/api/claims/{claim_id}/audit-trail", response_model=AuditTrailResponse)
async def get_audit_trail(claim_id: str, db: AsyncSession = Depends(get_db)):
    """Get complete audit trail for a claim."""
    # Get claim
    result = await db.execute(
        select(Claim).filter(Claim.id == claim_id)
    )
    claim = result.scalar_one_or_none()
    
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    # Get audit logs
    audit_result = await db.execute(
        select(AuditLog)
        .filter(AuditLog.claim_id == claim_id)
        .order_by(AuditLog.created_at.asc())
    )
    audit_logs = audit_result.scalars().all()
    
    return AuditTrailResponse(
        claim_id=claim_id,
        claim_number=claim.claim_number,
        logs=[AuditLogResponse.model_validate(log) for log in audit_logs],
        total_actions=len(audit_logs)
    )


@app.get("/api/claims/{claim_id}/audit-report")
async def get_audit_report(claim_id: str, db: AsyncSession = Depends(get_db)):
    """Generate comprehensive audit report for a claim."""
    # Get claim
    result = await db.execute(
        select(Claim).filter(Claim.id == claim_id)
    )
    claim = result.scalar_one_or_none()
    
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    # Get audit logs
    audit_result = await db.execute(
        select(AuditLog).filter(AuditLog.claim_id == claim_id)
    )
    audit_logs = audit_result.scalars().all()
    
    # Prepare data
    claim_data = {
        "id": claim.id,
        "claim_number": claim.claim_number,
        "claim_type": claim.claim_type,
        "claim_amount": claim.claim_amount,
        "status": claim.status
    }
    
    audit_data = [
        {
            "action": log.action,
            "action_by": log.action_by,
            "created_at": log.created_at.isoformat(),
            "ai_explanation": log.ai_explanation
        }
        for log in audit_logs
    ]
    
    # Generate report
    report = await audit_service.generate_audit_report(
        claim_id=claim_id,
        claim_data=claim_data,
        audit_logs=audit_data
    )
    
    return report


# ==================== AI AGENT ENDPOINTS ====================

from pydantic import BaseModel

class ChatRequest(BaseModel):
    message: str
    claim_id: Optional[str] = None

@app.post("/api/agent/chat")
async def chat_with_agent(
    request: ChatRequest,
    db: AsyncSession = Depends(get_db)
):
    """Chat with the AI claims assistant."""
    context = None
    
    if request.claim_id:
        result = await db.execute(
            select(Claim).filter(Claim.id == request.claim_id)
        )
        claim = result.scalar_one_or_none()
        
        if claim:
            context = {
                "claim_number": claim.claim_number,
                "claim_type": claim.claim_type,
                "status": claim.status,
                "claim_amount": claim.claim_amount
            }
    
    try:
        response = await claims_agent.chat(request.message, context)
    except Exception as e:
        # Fallback response if AI fails
        response = f"""I'm here to help with your insurance claim questions! 

You can ask me about:
- Claim status and processing times
- Required documents for different claim types
- How fraud detection works
- Compliance and regulations

What would you like to know?"""
    
    return {
        "response": response,
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/api/claims/{claim_id}/explain-decision")
async def explain_claim_decision(claim_id: str, db: AsyncSession = Depends(get_db)):
    """Get AI explanation for a claim decision."""
    # Get claim
    result = await db.execute(
        select(Claim).filter(Claim.id == claim_id)
    )
    claim = result.scalar_one_or_none()
    
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    factors = {
        "fraud_score": claim.fraud_score,
        "compliance_score": claim.compliance_score,
        "claim_amount": claim.claim_amount,
        "approved_amount": claim.approved_amount or 0
    }
    
    explanation = await claims_agent.explain_decision(
        claim_id=claim_id,
        decision=claim.auto_decision or claim.status.upper(),
        factors=factors
    )
    
    return {
        "claim_id": claim_id,
        "decision": claim.auto_decision or claim.status,
        "explanation": explanation,
        "factors": factors
    }


# ==================== WORKFLOW ENDPOINTS ====================

@app.post("/api/claims/{claim_id}/process")
async def process_claim_workflow(
    claim_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Trigger the full claims processing workflow."""
    # Get claim
    result = await db.execute(
        select(Claim).filter(Claim.id == claim_id)
    )
    claim = result.scalar_one_or_none()
    
    if not claim:
        raise HTTPException(status_code=404, detail="Claim not found")
    
    # Get documents
    doc_result = await db.execute(
        select(Document).filter(Document.claim_id == claim_id)
    )
    documents = doc_result.scalars().all()
    
    # Update status
    claim.status = "processing"
    await db.commit()
    
    # Schedule workflow
    background_tasks.add_task(
        process_claim_background,
        claim_id,
        claim.claim_number,
        {
            "claim_type": claim.claim_type,
            "incident_date": claim.incident_date.isoformat() if claim.incident_date else None,
            "incident_description": claim.incident_description,
            "claim_amount": claim.claim_amount
        },
        [{"id": doc.id, "file_path": doc.file_path, "file_type": doc.file_type} for doc in documents]
    )
    
    return {
        "message": "Workflow started",
        "claim_id": claim_id,
        "status": "processing"
    }


# ==================== DASHBOARD ENDPOINTS ====================

@app.get("/api/dashboard/stats", response_model=DashboardStats)
async def get_dashboard_stats(db: AsyncSession = Depends(get_db)):
    """Get dashboard statistics."""
    # Total claims
    total_result = await db.execute(select(func.count(Claim.id)))
    total_claims = total_result.scalar()
    
    # Claims by status
    pending_result = await db.execute(
        select(func.count(Claim.id)).filter(Claim.status.in_(["submitted", "processing", "review"]))
    )
    pending_claims = pending_result.scalar()
    
    approved_result = await db.execute(
        select(func.count(Claim.id)).filter(Claim.status == "approved")
    )
    approved_claims = approved_result.scalar()
    
    rejected_result = await db.execute(
        select(func.count(Claim.id)).filter(Claim.status == "rejected")
    )
    rejected_claims = rejected_result.scalar()
    
    # Amounts
    amount_result = await db.execute(
        select(func.sum(Claim.claim_amount), func.sum(Claim.approved_amount))
    )
    amounts = amount_result.one()
    
    # Fraud detected
    fraud_result = await db.execute(
        select(func.count(Claim.id)).filter(Claim.fraud_score >= settings.FRAUD_RISK_THRESHOLD)
    )
    fraud_count = fraud_result.scalar()
    
    # Compliance violations (claims with score < 0.8)
    compliance_result = await db.execute(
        select(func.count(Claim.id)).filter(Claim.compliance_score < 0.8)
    )
    compliance_violations = compliance_result.scalar()
    
    return DashboardStats(
        total_claims=total_claims or 0,
        pending_claims=pending_claims or 0,
        approved_claims=approved_claims or 0,
        rejected_claims=rejected_claims or 0,
        total_amount_claimed=amounts[0] or 0,
        total_amount_approved=amounts[1] or 0,
        average_processing_time_hours=24.5,  # Would calculate from actual data
        fraud_detected_count=fraud_count or 0,
        compliance_violations_count=compliance_violations or 0
    )


@app.get("/api/dashboard/claims-by-status")
async def get_claims_by_status(db: AsyncSession = Depends(get_db)):
    """Get claim counts by status."""
    result = await db.execute(
        select(Claim.status, func.count(Claim.id))
        .group_by(Claim.status)
    )
    
    status_counts = result.all()
    total = sum(count for _, count in status_counts)
    
    return [
        {
            "status": status,
            "count": count,
            "percentage": round(count / total * 100, 1) if total > 0 else 0
        }
        for status, count in status_counts
    ]


@app.get("/api/dashboard/claims-by-type")
async def get_claims_by_type(db: AsyncSession = Depends(get_db)):
    """Get claim counts by type."""
    result = await db.execute(
        select(Claim.claim_type, func.count(Claim.id), func.sum(Claim.claim_amount))
        .group_by(Claim.claim_type)
    )
    
    type_counts = result.all()
    
    return [
        {
            "claim_type": claim_type,
            "count": count,
            "total_amount": total_amount or 0
        }
        for claim_type, count, total_amount in type_counts
    ]


# ==================== BACKGROUND TASKS ====================

async def auto_process_claim(
    claim_id: str,
    claim_number: str,
    claim_data: dict,
    documents: list = None
):
    """
    Automatically process a claim when submitted:
    1. Run fraud detection
    2. Run compliance check
    3. Make auto-decision (approve/reject/manual review)
    4. Update claim status
    5. Send customer notification
    """
    from sqlalchemy import update
    
    async with async_session() as db:
        try:
            # Get the claim
            result = await db.execute(
                select(Claim).filter(Claim.id == claim_id)
            )
            claim = result.scalar_one_or_none()
            if not claim:
                return
            
            # Update status to processing
            claim.status = "processing"
            await db.commit()
            
            # 1. RUN FRAUD CHECK
            fraud_result = await fraud_service.analyze_claim(
                claim_data=claim_data,
                documents=[]
            )
            claim.fraud_score = fraud_result.get("overall_risk_score", 0)
            
            # Log fraud check
            fraud_log = AuditLog(
                id=str(uuid.uuid4()),
                claim_id=claim_id,
                action="fraud_check",
                action_by="system",
                action_details={
                    "risk_score": fraud_result.get("overall_risk_score"),
                    "risk_level": fraud_result.get("risk_level")
                },
                ai_explanation=fraud_result.get("explanation", "Automated fraud analysis completed.")
            )
            db.add(fraud_log)
            
            # 2. RUN COMPLIANCE CHECK
            compliance_result = await compliance_service.check_compliance(
                claim_data={**claim_data, "id": claim_id, "status": "processing"},
                documents=[],
                audit_logs=[]
            )
            claim.compliance_score = compliance_result.get("compliance_score", 1.0)
            
            # Log compliance check
            compliance_log = AuditLog(
                id=str(uuid.uuid4()),
                claim_id=claim_id,
                action="compliance_check",
                action_by="system",
                action_details={
                    "compliance_score": compliance_result.get("compliance_score"),
                    "is_compliant": compliance_result.get("is_compliant")
                },
                ai_explanation=f"Compliance check completed. Score: {compliance_result.get('compliance_score', 0):.0%}"
            )
            db.add(compliance_log)
            
            # 3. MAKE DECISION BASED ON AI RECOMMENDATION
            fraud_score = fraud_result.get("overall_risk_score", 0)
            ai_recommendation = fraud_result.get("recommendation", "MANUAL_REVIEW")
            ai_explanation = fraud_result.get("explanation", "")
            ai_approved_amount = fraud_result.get("approved_amount")
            is_compliant = compliance_result.get("is_compliant", True)
            claim_amount = claim_data.get("claim_amount", 0)
            
            # Use AI recommendation as primary decision
            if ai_recommendation == "REJECT" or fraud_score >= 0.7:
                # AI says REJECT or very high risk
                decision = "REJECTED"
                claim.status = "rejected"
                claim.auto_decision = "rejected"
                claim.approved_amount = 0
                claim.ai_recommendation = f"Claim rejected by AI analysis. Risk: {fraud_score:.0%}. {ai_explanation}"
                claim.processed_at = datetime.utcnow()
                approved_amount = 0
                
            elif ai_recommendation == "MANUAL_REVIEW" or fraud_score >= 0.5 or not is_compliant:
                # AI says needs review OR compliance issues
                decision = "MANUAL_REVIEW"
                claim.status = "review"
                claim.auto_decision = "manual_review"
                claim.ai_recommendation = f"Manual review required. Risk: {fraud_score:.0%}. {ai_explanation}"
                approved_amount = None
                
            elif ai_recommendation == "APPROVE":
                # AI says APPROVE
                decision = "APPROVED"
                claim.status = "approved"
                claim.auto_decision = "approved"
                # Use AI suggested amount if available, else full amount
                approved_amount = ai_approved_amount if ai_approved_amount else claim_amount
                claim.approved_amount = approved_amount
                claim.ai_recommendation = f"Claim approved by AI. Risk: {fraud_score:.0%}. {ai_explanation}"
                claim.processed_at = datetime.utcnow()
                
            else:
                # Default to manual review for safety
                decision = "MANUAL_REVIEW"
                claim.status = "review"
                claim.auto_decision = "manual_review"
                claim.ai_recommendation = f"Claim requires review. Risk: {fraud_score:.0%}. {ai_explanation}"
                approved_amount = None
            
            # Log decision
            decision_log = AuditLog(
                id=str(uuid.uuid4()),
                claim_id=claim_id,
                action="auto_decision",
                action_by="system",
                action_details={
                    "decision": decision,
                    "fraud_score": fraud_score,
                    "compliance_score": compliance_result.get("compliance_score"),
                    "approved_amount": approved_amount
                },
                ai_explanation=claim.ai_recommendation
            )
            db.add(decision_log)
            
            # 4. SEND CUSTOMER NOTIFICATION
            if decision == "APPROVED":
                template = "claim_approved"
            elif decision == "REJECTED":
                template = "claim_rejected"
            else:
                template = "status_update"
            
            comm_result = await communication_service.generate_communication(
                template_type=template,
                claim_data={
                    "claim_number": claim_number,
                    "claim_type": claim_data.get("claim_type"),
                    "claim_amount": claim_amount,
                    "approved_amount": approved_amount or 0,
                    "status": claim.status,
                    "customer_name": "Valued Customer"
                }
            )
            
            # Log communication
            comm_log = AuditLog(
                id=str(uuid.uuid4()),
                claim_id=claim_id,
                action="communication_sent",
                action_by="system",
                action_details={"template": template, "channel": "email"},
                ai_explanation=f"Customer notified of claim {decision.lower()}."
            )
            db.add(comm_log)
            
            await db.commit()
            print(f"✅ Claim {claim_number} processed: {decision}")
            
        except Exception as e:
            print(f"❌ Error processing claim {claim_id}: {e}")
            # Mark as needs review if processing fails
            try:
                claim.status = "review"
                claim.ai_recommendation = f"Processing error: {str(e)}. Manual review required."
                await db.commit()
            except:
                pass


async def process_claim_background(
    claim_id: str,
    claim_number: str,
    claim_data: dict,
    documents: list = None
):
    """Background task to process a claim through the full workflow."""
    try:
        result = await claims_workflow.process_claim(
            claim_id=claim_id,
            claim_number=claim_number,
            claim_data=claim_data,
            documents=documents or []
        )
        
        if result.get("success"):
            print(f"✅ Workflow completed for claim {claim_number}")
            
    except Exception as e:
        print(f"❌ Error in workflow for claim {claim_id}: {e}")


# Run with: uvicorn backend.main:app --reload

