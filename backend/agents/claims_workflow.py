"""
LangGraph-based Claims Processing Workflow
End-to-end autonomous claims processing pipeline.
"""
from typing import TypedDict, Annotated, Sequence, Dict, Any, List, Optional
from datetime import datetime
import operator
import json

from langgraph.graph import StateGraph, END
from langchain_core.messages import HumanMessage, SystemMessage

from ..config import settings
from ..utils.llm_helper import get_llm
from ..services.document_service import DocumentService
from ..services.fraud_service import FraudDetectionService
from ..services.compliance_service import ComplianceService
from ..services.audit_service import AuditService
from ..services.communication_service import CommunicationService


class WorkflowState(TypedDict):
    """State object for the claims processing workflow."""
    # Claim Information
    claim_id: str
    claim_number: str
    claim_data: Dict[str, Any]
    
    # Documents
    documents: List[Dict[str, Any]]
    document_analysis: List[Dict[str, Any]]
    
    # Analysis Results
    fraud_analysis: Optional[Dict[str, Any]]
    compliance_analysis: Optional[Dict[str, Any]]
    
    # Decision Making
    decision: Optional[str]
    decision_reasoning: Optional[str]
    approved_amount: Optional[float]
    
    # Workflow Control
    current_step: str
    completed_steps: Annotated[Sequence[str], operator.add]
    errors: Annotated[Sequence[str], operator.add]
    
    # Audit Trail
    audit_logs: Annotated[Sequence[Dict[str, Any]], operator.add]
    
    # Communication
    notifications_sent: Annotated[Sequence[Dict[str, Any]], operator.add]
    
    # Flags
    requires_manual_review: bool
    is_complete: bool


class ClaimsWorkflow:
    """
    LangGraph workflow for end-to-end claims processing.
    
    Workflow Steps:
    1. FNOL (First Notice of Loss) - Receive claim
    2. Document Analysis - AI-powered document processing
    3. Fraud Detection - Risk assessment
    4. Compliance Check - Regulatory validation
    5. Decision Engine - Auto-approve/reject/escalate
    6. Settlement - Calculate and process payment
    7. Communication - Notify customer
    """
    
    def __init__(self):
        # Initialize services
        self.document_service = DocumentService()
        self.fraud_service = FraudDetectionService()
        self.compliance_service = ComplianceService()
        self.audit_service = AuditService()
        self.communication_service = CommunicationService()
        
        # Initialize LLM (supports OpenAI and Groq)
        self.llm = get_llm(temperature=0)
        
        # Build the workflow graph
        self.workflow = self._build_workflow()
    
    def _build_workflow(self) -> StateGraph:
        """Build the LangGraph workflow."""
        
        # Create the graph
        workflow = StateGraph(WorkflowState)
        
        # Add nodes (processing steps)
        workflow.add_node("fnol_receipt", self.fnol_receipt)
        workflow.add_node("document_analysis", self.document_analysis)
        workflow.add_node("fraud_detection", self.fraud_detection)
        workflow.add_node("compliance_check", self.compliance_check)
        workflow.add_node("decision_engine", self.decision_engine)
        workflow.add_node("settlement_calculation", self.settlement_calculation)
        workflow.add_node("customer_notification", self.customer_notification)
        workflow.add_node("manual_review_queue", self.manual_review_queue)
        
        # Set entry point
        workflow.set_entry_point("fnol_receipt")
        
        # Add edges (workflow flow)
        workflow.add_edge("fnol_receipt", "document_analysis")
        workflow.add_edge("document_analysis", "fraud_detection")
        workflow.add_edge("fraud_detection", "compliance_check")
        
        # Conditional edge after compliance check
        workflow.add_conditional_edges(
            "compliance_check",
            self._route_after_compliance,
            {
                "decision_engine": "decision_engine",
                "manual_review": "manual_review_queue"
            }
        )
        
        # Conditional edge after decision
        workflow.add_conditional_edges(
            "decision_engine",
            self._route_after_decision,
            {
                "settlement": "settlement_calculation",
                "manual_review": "manual_review_queue",
                "end": END
            }
        )
        
        workflow.add_edge("settlement_calculation", "customer_notification")
        workflow.add_edge("customer_notification", END)
        workflow.add_edge("manual_review_queue", END)
        
        return workflow.compile()
    
    def _route_after_compliance(self, state: WorkflowState) -> str:
        """Route based on compliance and fraud results."""
        fraud = state.get("fraud_analysis", {})
        compliance = state.get("compliance_analysis", {})
        
        # Check if manual review is needed
        if fraud.get("requires_manual_review"):
            return "manual_review"
        
        if not compliance.get("is_compliant"):
            critical_violations = [
                v for v in compliance.get("violations", [])
                if v.get("severity") == "critical"
            ]
            if critical_violations:
                return "manual_review"
        
        return "decision_engine"
    
    def _route_after_decision(self, state: WorkflowState) -> str:
        """Route based on decision."""
        decision = state.get("decision", "")
        
        if decision == "APPROVED":
            return "settlement"
        elif decision == "MANUAL_REVIEW":
            return "manual_review"
        else:  # REJECTED
            return "end"
    
    async def fnol_receipt(self, state: WorkflowState) -> Dict[str, Any]:
        """Step 1: First Notice of Loss - Receive and validate claim."""
        claim_data = state["claim_data"]
        
        # Create audit log
        audit_log = self.audit_service.create_log_entry(
            claim_id=state["claim_id"],
            action="claim_submitted",
            action_by="system",
            details={
                "claim_type": claim_data.get("claim_type"),
                "amount": claim_data.get("claim_amount"),
                "incident_date": str(claim_data.get("incident_date"))
            },
            ai_explanation="Claim received and registered in the system for processing."
        )
        
        # Generate confirmation communication
        comm_result = await self.communication_service.generate_communication(
            template_type="claim_received",
            claim_data={
                **claim_data,
                "claim_number": state["claim_number"]
            }
        )
        
        return {
            "current_step": "fnol_receipt",
            "completed_steps": ["fnol_receipt"],
            "audit_logs": [audit_log],
            "notifications_sent": [comm_result] if comm_result.get("success") else []
        }
    
    async def document_analysis(self, state: WorkflowState) -> Dict[str, Any]:
        """Step 2: Analyze uploaded documents using AI."""
        documents = state.get("documents", [])
        claim_data = state["claim_data"]
        analyses = []
        
        for doc in documents:
            # Extract text from document
            extracted_text = await self.document_service.extract_text(
                doc.get("file_path", ""),
                doc.get("file_type", "")
            )
            
            # Analyze document
            analysis = await self.document_service.analyze_document(
                extracted_text=extracted_text,
                claim_type=claim_data.get("claim_type", ""),
                claim_description=claim_data.get("incident_description", "")
            )
            
            analyses.append({
                "document_id": doc.get("id"),
                "filename": doc.get("filename"),
                **analysis
            })
        
        # Generate audit log with explanation
        explanation = await self.audit_service.generate_explanation(
            action="document_analyzed",
            decision=f"Analyzed {len(documents)} documents",
            factors=[
                {"name": "Documents processed", "value": len(documents), "impact": "neutral"},
                {"name": "Document types found", "value": [a.get("document_type") for a in analyses], "impact": "positive"}
            ],
            context={"claim_type": claim_data.get("claim_type")}
        )
        
        audit_log = self.audit_service.create_log_entry(
            claim_id=state["claim_id"],
            action="document_analyzed",
            action_by="system",
            details={"documents_analyzed": len(documents), "results": analyses},
            ai_explanation=explanation
        )
        
        return {
            "document_analysis": analyses,
            "current_step": "document_analysis",
            "completed_steps": ["document_analysis"],
            "audit_logs": [audit_log]
        }
    
    async def fraud_detection(self, state: WorkflowState) -> Dict[str, Any]:
        """Step 3: Perform fraud detection analysis."""
        claim_data = state["claim_data"]
        documents = state.get("document_analysis", [])
        
        # Run fraud analysis
        fraud_result = await self.fraud_service.analyze_claim(
            claim_data=claim_data,
            documents=documents,
            user_history=claim_data.get("user_history", [])
        )
        
        # Generate explanation
        explanation = await self.audit_service.generate_explanation(
            action="fraud_check",
            decision=fraud_result.get("recommendation", ""),
            factors=[
                {"name": "Risk Score", "value": fraud_result.get("overall_risk_score"), "impact": "critical"},
                {"name": "Risk Level", "value": fraud_result.get("risk_level"), "impact": "high"},
                {"name": "Indicators Found", "value": len(fraud_result.get("indicators", [])), "impact": "medium"}
            ],
            context={"claim_amount": claim_data.get("claim_amount")}
        )
        
        audit_log = self.audit_service.create_log_entry(
            claim_id=state["claim_id"],
            action="fraud_check",
            action_by="system",
            details={
                "risk_score": fraud_result.get("overall_risk_score"),
                "risk_level": fraud_result.get("risk_level"),
                "indicators": fraud_result.get("indicators")
            },
            ai_explanation=explanation
        )
        
        return {
            "fraud_analysis": fraud_result,
            "requires_manual_review": fraud_result.get("requires_manual_review", False),
            "current_step": "fraud_detection",
            "completed_steps": ["fraud_detection"],
            "audit_logs": [audit_log]
        }
    
    async def compliance_check(self, state: WorkflowState) -> Dict[str, Any]:
        """Step 4: Check regulatory compliance."""
        claim_data = state["claim_data"]
        documents = state.get("document_analysis", [])
        audit_logs = state.get("audit_logs", [])
        
        # Run compliance check
        compliance_result = await self.compliance_service.check_compliance(
            claim_data=claim_data,
            documents=documents,
            audit_logs=audit_logs
        )
        
        # Generate explanation
        explanation = await self.audit_service.generate_explanation(
            action="compliance_check",
            decision="Compliant" if compliance_result.get("is_compliant") else "Non-compliant",
            factors=[
                {"name": "Compliance Score", "value": compliance_result.get("compliance_score"), "impact": "critical"},
                {"name": "Violations", "value": len(compliance_result.get("violations", [])), "impact": "high"},
                {"name": "Regulations Checked", "value": compliance_result.get("checked_regulations"), "impact": "neutral"}
            ],
            context={"claim_type": claim_data.get("claim_type")}
        )
        
        audit_log = self.audit_service.create_log_entry(
            claim_id=state["claim_id"],
            action="compliance_check",
            action_by="system",
            details={
                "compliance_score": compliance_result.get("compliance_score"),
                "is_compliant": compliance_result.get("is_compliant"),
                "violations": compliance_result.get("violations")
            },
            ai_explanation=explanation
        )
        
        return {
            "compliance_analysis": compliance_result,
            "current_step": "compliance_check",
            "completed_steps": ["compliance_check"],
            "audit_logs": [audit_log]
        }
    
    async def decision_engine(self, state: WorkflowState) -> Dict[str, Any]:
        """Step 5: Make automated decision on the claim."""
        claim_data = state["claim_data"]
        fraud_analysis = state.get("fraud_analysis", {})
        compliance_analysis = state.get("compliance_analysis", {})
        
        # Decision logic
        fraud_score = fraud_analysis.get("overall_risk_score", 0)
        compliance_score = compliance_analysis.get("compliance_score", 1)
        is_compliant = compliance_analysis.get("is_compliant", True)
        
        # Determine decision
        if fraud_score >= settings.FRAUD_RISK_THRESHOLD:
            decision = "MANUAL_REVIEW"
            reasoning = f"High fraud risk score ({fraud_score:.2%}) requires manual investigation."
            approved_amount = None
        elif not is_compliant:
            decision = "MANUAL_REVIEW"
            reasoning = f"Compliance issues detected. Score: {compliance_score:.2%}"
            approved_amount = None
        elif fraud_score < settings.AUTO_APPROVE_THRESHOLD and compliance_score > 0.9:
            decision = "APPROVED"
            reasoning = f"Auto-approved: Low risk ({fraud_score:.2%}), high compliance ({compliance_score:.2%})"
            approved_amount = claim_data.get("claim_amount")
        else:
            # Use AI for nuanced decision
            if self.llm:
                ai_decision = await self._ai_decision(state)
                decision = ai_decision.get("decision", "MANUAL_REVIEW")
                reasoning = ai_decision.get("reasoning", "AI analysis inconclusive")
                approved_amount = ai_decision.get("approved_amount")
            else:
                decision = "MANUAL_REVIEW"
                reasoning = "Moderate risk level requires human review"
                approved_amount = None
        
        # Generate explanation
        explanation = await self.audit_service.generate_explanation(
            action="auto_decision",
            decision=decision,
            factors=[
                {"name": "Fraud Score", "value": f"{fraud_score:.2%}", "impact": "critical"},
                {"name": "Compliance Score", "value": f"{compliance_score:.2%}", "impact": "high"},
                {"name": "Claim Amount", "value": f"${claim_data.get('claim_amount', 0):,.2f}", "impact": "medium"}
            ],
            context={
                "decision": decision,
                "reasoning": reasoning
            }
        )
        
        audit_log = self.audit_service.create_log_entry(
            claim_id=state["claim_id"],
            action="auto_decision",
            action_by="system",
            details={
                "decision": decision,
                "reasoning": reasoning,
                "approved_amount": approved_amount,
                "factors": {
                    "fraud_score": fraud_score,
                    "compliance_score": compliance_score
                }
            },
            ai_explanation=explanation
        )
        
        return {
            "decision": decision,
            "decision_reasoning": reasoning,
            "approved_amount": approved_amount,
            "current_step": "decision_engine",
            "completed_steps": ["decision_engine"],
            "audit_logs": [audit_log]
        }
    
    async def _ai_decision(self, state: WorkflowState) -> Dict[str, Any]:
        """Use AI for complex decision making."""
        claim_data = state["claim_data"]
        fraud = state.get("fraud_analysis", {})
        compliance = state.get("compliance_analysis", {})
        docs = state.get("document_analysis", [])
        
        prompt_messages = [
            SystemMessage(content="""You are an expert insurance claims adjuster AI.
            Analyze all the information and make a decision on the claim.
            
            Respond in JSON format:
            {
                "decision": "APPROVED" or "REJECTED" or "MANUAL_REVIEW",
                "reasoning": "detailed reasoning",
                "approved_amount": amount or null,
                "confidence": 0.0-1.0,
                "conditions": ["any conditions for approval"]
            }
            """),
            HumanMessage(content=f"""
            Claim Type: {claim_data.get('claim_type')}
            Claim Amount: ${claim_data.get('claim_amount', 0):,.2f}
            Description: {claim_data.get('incident_description')}
            
            Fraud Analysis:
            - Risk Score: {fraud.get('overall_risk_score', 0):.2%}
            - Risk Level: {fraud.get('risk_level')}
            - Indicators: {len(fraud.get('indicators', []))}
            
            Compliance Analysis:
            - Score: {compliance.get('compliance_score', 0):.2%}
            - Is Compliant: {compliance.get('is_compliant')}
            - Violations: {len(compliance.get('violations', []))}
            
            Documents Analyzed: {len(docs)}
            
            Make your decision.
            """)
        ]
        
        try:
            response = await self.llm.ainvoke(prompt_messages)
            import re
            json_match = re.search(r'\{[\s\S]*\}', response.content)
            if json_match:
                return json.loads(json_match.group())
        except Exception as e:
            pass
        
        return {
            "decision": "MANUAL_REVIEW",
            "reasoning": "Unable to make automated decision",
            "approved_amount": None
        }
    
    async def settlement_calculation(self, state: WorkflowState) -> Dict[str, Any]:
        """Step 6: Calculate settlement amount."""
        claim_data = state["claim_data"]
        approved_amount = state.get("approved_amount", claim_data.get("claim_amount"))
        
        # In production, this would include:
        # - Policy limits checking
        # - Deductible application
        # - Coverage verification
        # - Payment processing
        
        settlement_details = {
            "claim_amount": claim_data.get("claim_amount"),
            "approved_amount": approved_amount,
            "deductible": 0,  # Would be calculated from policy
            "net_settlement": approved_amount,
            "payment_method": "direct_deposit",
            "estimated_payment_date": datetime.utcnow().strftime("%Y-%m-%d")
        }
        
        audit_log = self.audit_service.create_log_entry(
            claim_id=state["claim_id"],
            action="claim_approved",
            action_by="system",
            details=settlement_details,
            ai_explanation=f"Claim approved for settlement. Amount: ${approved_amount:,.2f}"
        )
        
        return {
            "current_step": "settlement_calculation",
            "completed_steps": ["settlement_calculation"],
            "audit_logs": [audit_log],
            "is_complete": True
        }
    
    async def customer_notification(self, state: WorkflowState) -> Dict[str, Any]:
        """Step 7: Send final notification to customer."""
        claim_data = state["claim_data"]
        decision = state.get("decision", "")
        
        # Select template based on decision
        if decision == "APPROVED":
            template = "claim_approved"
            additional = {
                "settlement_details": f"Your approved amount of ${state.get('approved_amount', 0):,.2f} "
                                    f"will be processed within 5-7 business days."
            }
        elif decision == "REJECTED":
            template = "claim_rejected"
            additional = {
                "rejection_reason": state.get("decision_reasoning", "Claim did not meet policy requirements")
            }
        else:
            template = "status_update"
            additional = {
                "status_details": "Your claim is under review by our specialists."
            }
        
        # Generate communication
        comm_result = await self.communication_service.generate_communication(
            template_type=template,
            claim_data={
                **claim_data,
                "claim_number": state["claim_number"],
                "approved_amount": state.get("approved_amount", 0)
            },
            additional_context=additional
        )
        
        audit_log = self.audit_service.create_log_entry(
            claim_id=state["claim_id"],
            action="communication_sent",
            action_by="system",
            details={
                "template": template,
                "channel": "email"
            },
            ai_explanation=f"Customer notified of claim {decision.lower()}"
        )
        
        return {
            "current_step": "customer_notification",
            "completed_steps": ["customer_notification"],
            "notifications_sent": [comm_result],
            "audit_logs": [audit_log],
            "is_complete": True
        }
    
    async def manual_review_queue(self, state: WorkflowState) -> Dict[str, Any]:
        """Handle claims requiring manual review."""
        fraud = state.get("fraud_analysis", {})
        compliance = state.get("compliance_analysis", {})
        
        # Prepare escalation details
        escalation_reason = []
        if fraud.get("requires_manual_review"):
            escalation_reason.append(f"High fraud risk: {fraud.get('risk_level')}")
        if compliance.get("violations"):
            escalation_reason.append(f"Compliance violations: {len(compliance.get('violations', []))}")
        
        # Send notification about review
        comm_result = await self.communication_service.generate_communication(
            template_type="fraud_review",
            claim_data={
                **state["claim_data"],
                "claim_number": state["claim_number"]
            }
        )
        
        audit_log = self.audit_service.create_log_entry(
            claim_id=state["claim_id"],
            action="escalation",
            action_by="system",
            details={
                "reasons": escalation_reason,
                "fraud_score": fraud.get("overall_risk_score"),
                "compliance_score": compliance.get("compliance_score")
            },
            ai_explanation=f"Claim escalated for manual review. Reasons: {', '.join(escalation_reason)}"
        )
        
        return {
            "decision": "MANUAL_REVIEW",
            "current_step": "manual_review_queue",
            "completed_steps": ["manual_review_queue"],
            "notifications_sent": [comm_result],
            "audit_logs": [audit_log],
            "requires_manual_review": True
        }
    
    async def process_claim(
        self,
        claim_id: str,
        claim_number: str,
        claim_data: Dict[str, Any],
        documents: List[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Execute the complete claims processing workflow."""
        
        # Initialize state
        initial_state: WorkflowState = {
            "claim_id": claim_id,
            "claim_number": claim_number,
            "claim_data": claim_data,
            "documents": documents or [],
            "document_analysis": [],
            "fraud_analysis": None,
            "compliance_analysis": None,
            "decision": None,
            "decision_reasoning": None,
            "approved_amount": None,
            "current_step": "init",
            "completed_steps": [],
            "errors": [],
            "audit_logs": [],
            "notifications_sent": [],
            "requires_manual_review": False,
            "is_complete": False
        }
        
        # Run the workflow
        try:
            final_state = await self.workflow.ainvoke(initial_state)
            return {
                "success": True,
                "claim_id": claim_id,
                "final_state": final_state
            }
        except Exception as e:
            return {
                "success": False,
                "claim_id": claim_id,
                "error": str(e)
            }

