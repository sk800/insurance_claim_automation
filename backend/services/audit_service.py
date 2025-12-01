"""Audit trail and explainability service."""
import json
from typing import Dict, Any, List, Optional
from datetime import datetime

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, SystemMessage

from ..config import settings
from ..utils.llm_helper import get_llm


class AuditService:
    """Service for maintaining audit trails and providing AI explainability."""
    
    # Action categories and their descriptions
    ACTION_TYPES = {
        "claim_submitted": "New claim was submitted",
        "document_uploaded": "Document was uploaded to claim",
        "document_analyzed": "AI analyzed uploaded document",
        "fraud_check": "Fraud detection analysis performed",
        "compliance_check": "Regulatory compliance check performed",
        "status_change": "Claim status was updated",
        "amount_adjusted": "Claim amount was adjusted",
        "manual_review": "Manual review was performed",
        "auto_decision": "Automated decision was made",
        "communication_sent": "Customer communication was sent",
        "claim_approved": "Claim was approved",
        "claim_rejected": "Claim was rejected",
        "claim_settled": "Claim was settled",
        "escalation": "Claim was escalated for review"
    }
    
    def __init__(self):
        self.llm = get_llm(temperature=0)
    
    def create_log_entry(
        self,
        claim_id: str,
        action: str,
        action_by: str,
        details: Dict[str, Any],
        ai_explanation: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a new audit log entry."""
        return {
            "claim_id": claim_id,
            "action": action,
            "action_by": action_by,
            "action_details": details,
            "ai_explanation": ai_explanation,
            "created_at": datetime.utcnow().isoformat()
        }
    
    async def generate_explanation(
        self,
        action: str,
        decision: str,
        factors: List[Dict[str, Any]],
        context: Dict[str, Any]
    ) -> str:
        """Generate human-readable explanation for AI decisions."""
        
        if not self.llm:
            return self._generate_basic_explanation(action, decision, factors)
        
        prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content="""You are an AI explainability specialist.
            Generate clear, human-readable explanations for AI decisions in insurance claims.
            
            The explanation should:
            1. Be understandable by non-technical users
            2. Clearly state what decision was made
            3. List the key factors that influenced the decision
            4. Provide confidence level and reasoning
            5. Be suitable for regulatory audit purposes
            
            Keep the explanation concise but comprehensive (2-4 paragraphs).
            """),
            HumanMessage(content=f"""
            Action: {action}
            Decision: {decision}
            
            Key Factors:
            {json.dumps(factors, indent=2)}
            
            Context:
            {json.dumps(context, indent=2)}
            
            Generate a clear explanation for this decision.
            """)
        ])
        
        try:
            response = await self.llm.ainvoke(prompt.format_messages())
            return response.content
        except Exception as e:
            return self._generate_basic_explanation(action, decision, factors)
    
    def _generate_basic_explanation(
        self,
        action: str,
        decision: str,
        factors: List[Dict[str, Any]]
    ) -> str:
        """Generate basic explanation without LLM."""
        action_desc = self.ACTION_TYPES.get(action, action)
        
        explanation = f"Action: {action_desc}\n"
        explanation += f"Decision: {decision}\n\n"
        explanation += "Factors considered:\n"
        
        for factor in factors:
            name = factor.get("name", "Unknown")
            value = factor.get("value", "N/A")
            impact = factor.get("impact", "neutral")
            explanation += f"- {name}: {value} (Impact: {impact})\n"
        
        return explanation
    
    async def generate_audit_report(
        self,
        claim_id: str,
        claim_data: Dict[str, Any],
        audit_logs: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate comprehensive audit report for a claim."""
        
        # Organize logs by category
        categorized_logs = self._categorize_logs(audit_logs)
        
        # Calculate processing metrics
        metrics = self._calculate_processing_metrics(claim_data, audit_logs)
        
        # Generate timeline
        timeline = self._generate_timeline(audit_logs)
        
        # AI-powered summary
        if self.llm:
            summary = await self._generate_ai_summary(claim_data, audit_logs)
        else:
            summary = self._generate_basic_summary(claim_data, audit_logs)
        
        return {
            "claim_id": claim_id,
            "claim_number": claim_data.get("claim_number"),
            "report_generated_at": datetime.utcnow().isoformat(),
            "summary": summary,
            "timeline": timeline,
            "categorized_actions": categorized_logs,
            "processing_metrics": metrics,
            "total_actions": len(audit_logs),
            "compliance_status": self._determine_audit_compliance(audit_logs)
        }
    
    def _categorize_logs(
        self,
        logs: List[Dict[str, Any]]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Categorize audit logs by type."""
        categories = {
            "processing": [],
            "analysis": [],
            "decisions": [],
            "communications": [],
            "status_changes": []
        }
        
        for log in logs:
            action = log.get("action", "")
            
            if action in ["claim_submitted", "document_uploaded"]:
                categories["processing"].append(log)
            elif action in ["document_analyzed", "fraud_check", "compliance_check"]:
                categories["analysis"].append(log)
            elif action in ["auto_decision", "manual_review", "claim_approved", 
                           "claim_rejected", "amount_adjusted"]:
                categories["decisions"].append(log)
            elif action in ["communication_sent"]:
                categories["communications"].append(log)
            elif action in ["status_change", "claim_settled", "escalation"]:
                categories["status_changes"].append(log)
        
        return categories
    
    def _calculate_processing_metrics(
        self,
        claim_data: Dict[str, Any],
        logs: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Calculate processing metrics from audit logs."""
        if not logs:
            return {
                "processing_time_hours": 0,
                "actions_count": 0,
                "automated_actions": 0,
                "manual_actions": 0
            }
        
        # Sort logs by time
        sorted_logs = sorted(
            logs,
            key=lambda x: x.get("created_at", "")
        )
        
        # Calculate time metrics
        first_log = sorted_logs[0]
        last_log = sorted_logs[-1]
        
        try:
            start_time = datetime.fromisoformat(
                first_log.get("created_at", "").replace('Z', '+00:00')
            )
            end_time = datetime.fromisoformat(
                last_log.get("created_at", "").replace('Z', '+00:00')
            )
            processing_hours = (end_time - start_time).total_seconds() / 3600
        except:
            processing_hours = 0
        
        # Count action types
        automated = sum(
            1 for log in logs 
            if log.get("action_by") == "system"
        )
        manual = len(logs) - automated
        
        return {
            "processing_time_hours": round(processing_hours, 2),
            "actions_count": len(logs),
            "automated_actions": automated,
            "manual_actions": manual,
            "automation_rate": round(automated / len(logs) * 100, 1) if logs else 0
        }
    
    def _generate_timeline(
        self,
        logs: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Generate timeline view of claim processing."""
        sorted_logs = sorted(
            logs,
            key=lambda x: x.get("created_at", "")
        )
        
        timeline = []
        for log in sorted_logs:
            timeline.append({
                "timestamp": log.get("created_at"),
                "action": log.get("action"),
                "description": self.ACTION_TYPES.get(
                    log.get("action", ""),
                    log.get("action", "Unknown action")
                ),
                "performed_by": log.get("action_by", "Unknown"),
                "has_explanation": bool(log.get("ai_explanation"))
            })
        
        return timeline
    
    async def _generate_ai_summary(
        self,
        claim_data: Dict[str, Any],
        logs: List[Dict[str, Any]]
    ) -> str:
        """Generate AI-powered audit summary."""
        
        log_summary = "\n".join([
            f"- {log.get('action')}: {log.get('action_by')} at {log.get('created_at')}"
            for log in logs[-10:]  # Last 10 actions
        ])
        
        prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content="""You are an insurance audit specialist.
            Generate a concise executive summary of the claim processing audit trail.
            
            Include:
            1. Overview of the claim and its current status
            2. Key processing steps taken
            3. Any notable decisions or findings
            4. Compliance observations
            5. Recommendations if any
            
            Keep it professional and suitable for regulatory review.
            """),
            HumanMessage(content=f"""
            Claim Number: {claim_data.get('claim_number')}
            Claim Type: {claim_data.get('claim_type')}
            Status: {claim_data.get('status')}
            Amount: ${claim_data.get('claim_amount', 0):,.2f}
            
            Recent Actions:
            {log_summary}
            
            Generate an audit summary.
            """)
        ])
        
        try:
            response = await self.llm.ainvoke(prompt.format_messages())
            return response.content
        except Exception as e:
            return self._generate_basic_summary(claim_data, logs)
    
    def _generate_basic_summary(
        self,
        claim_data: Dict[str, Any],
        logs: List[Dict[str, Any]]
    ) -> str:
        """Generate basic audit summary without LLM."""
        return f"""
Claim Audit Summary
==================
Claim Number: {claim_data.get('claim_number', 'N/A')}
Claim Type: {claim_data.get('claim_type', 'N/A')}
Current Status: {claim_data.get('status', 'N/A')}
Claim Amount: ${claim_data.get('claim_amount', 0):,.2f}

Processing History:
- Total Actions Recorded: {len(logs)}
- First Action: {logs[0].get('created_at', 'N/A') if logs else 'N/A'}
- Latest Action: {logs[-1].get('created_at', 'N/A') if logs else 'N/A'}

This audit trail is automatically maintained for compliance purposes.
        """.strip()
    
    def _determine_audit_compliance(
        self,
        logs: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Determine if audit trail meets compliance requirements."""
        required_actions = [
            "claim_submitted",
            "fraud_check",
            "compliance_check"
        ]
        
        logged_actions = [log.get("action") for log in logs]
        
        missing = [
            action for action in required_actions
            if action not in logged_actions
        ]
        
        return {
            "is_compliant": len(missing) == 0,
            "required_actions": required_actions,
            "missing_actions": missing,
            "has_explanations": any(
                log.get("ai_explanation") for log in logs
            )
        }

