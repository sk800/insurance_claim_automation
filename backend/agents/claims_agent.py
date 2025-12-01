"""
LangChain-based Claims Processing Agent
Provides conversational AI interface for claims processing.
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import json

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, SystemMessage

from ..config import settings
from ..utils.llm_helper import get_llm
from ..services.document_service import DocumentService
from ..services.fraud_service import FraudDetectionService
from ..services.compliance_service import ComplianceService
from ..services.audit_service import AuditService
from ..services.communication_service import CommunicationService


class ClaimsAgent:
    """
    Conversational AI agent for claims processing assistance.
    Can answer questions, provide status updates, and help with claims.
    """
    
    def __init__(self):
        # Initialize services
        self.document_service = DocumentService()
        self.fraud_service = FraudDetectionService()
        self.compliance_service = ComplianceService()
        self.audit_service = AuditService()
        self.communication_service = CommunicationService()
        
        # Initialize LLM (supports OpenAI and Groq)
        self.llm = get_llm(temperature=0.3)
        
        # Conversation history (simple in-memory storage)
        self.conversation_history: List[Dict[str, str]] = []
    
    def _get_system_prompt(self) -> str:
        """Get the system prompt for the agent."""
        return """You are an intelligent insurance claims processing assistant.
        
Your capabilities:
1. Answer questions about claims and their status
2. Explain claim decisions and processing steps
3. Help customers understand requirements
4. Provide information about fraud detection results
5. Explain compliance requirements
6. Assist with document requirements

Guidelines:
- Be helpful, professional, and empathetic
- Provide clear explanations
- If you don't know something, say so
- Protect sensitive information
- Always verify user identity before sharing claim details

Document Requirements by Claim Type:
- AUTO: Police report, photos of damage, repair estimates, driver's license, vehicle registration
- HEALTH: Medical records, itemized bills, prescription receipts, provider info, patient authorization
- PROPERTY: Police report (if theft), photos of damage, repair estimates, proof of ownership
- LIFE: Death certificate, claim form, beneficiary ID, policy documents

Processing Timelines:
- Auto claims: 3-5 business days (standard), 7-14 days (complex)
- Health claims: 2-4 business days (standard), 5-10 days (complex)
- Property claims: 4-7 business days (standard), 14-30 days (major damage)
- Life claims: 5-10 business days (standard), 30+ days (complex)

Compliance Regulations:
- HIPAA: Protects health information, requires encryption and limited access
- GDPR: Ensures data privacy rights, allows data access/correction/deletion requests
- State Insurance: Requires timely processing and fair settlement practices
- SOX: Ensures accurate financial reporting and complete audit trails

When discussing claim decisions, explain the factors that influenced the decision and provide transparency about the reasoning."""
    
    def _get_tools_info(self) -> str:
        """Get information about available tools/capabilities."""
        return """
Available Information:
- Claim status lookup
- Document requirements by claim type
- Processing timelines
- Compliance regulations (HIPAA, GDPR, SOX, State Insurance)
- Fraud risk score explanations
"""
    
    async def chat(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Process a chat message and return response."""
        
        if not self.llm:
            return self._fallback_response(message, context)
        
        try:
            # Build context string
            context_str = ""
            if context:
                context_str = f"""
Current Claim Context:
- Claim Number: {context.get('claim_number', 'N/A')}
- Claim Type: {context.get('claim_type', 'N/A')}
- Status: {context.get('status', 'N/A')}
- Amount: ${context.get('claim_amount', 0):,.2f}
"""
            
            # Build messages
            messages = [
                SystemMessage(content=self._get_system_prompt() + self._get_tools_info()),
            ]
            
            # Add conversation history (last 5 exchanges)
            for hist in self.conversation_history[-10:]:
                if hist["role"] == "user":
                    messages.append(HumanMessage(content=hist["content"]))
                else:
                    messages.append(SystemMessage(content=hist["content"]))
            
            # Add current message
            full_message = context_str + "\nUser Question: " + message if context_str else message
            messages.append(HumanMessage(content=full_message))
            
            # Get response
            response = await self.llm.ainvoke(messages)
            
            # Store in history
            self.conversation_history.append({"role": "user", "content": message})
            self.conversation_history.append({"role": "assistant", "content": response.content})
            
            return response.content
            
        except Exception as e:
            return self._fallback_response(message, context)
    
    def _fallback_response(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ) -> str:
        """Provide fallback response when LLM is not available."""
        
        message_lower = message.lower()
        
        if "status" in message_lower:
            return "To check your claim status, please provide your claim number. Our team processes claims within 3-5 business days."
        
        elif "document" in message_lower:
            return """For most claims, you'll need:
- Proof of incident (photos, police report)
- Estimates or invoices
- Your identification

Specific requirements depend on your claim type."""
        
        elif "fraud" in message_lower:
            return "Our fraud detection system analyzes claims to protect all policyholders. If your claim is flagged, our team will contact you for verification."
        
        elif "time" in message_lower or "long" in message_lower:
            return "Standard claims are processed within 3-5 business days. Complex claims may take 7-14 days. You'll receive email updates throughout the process."
        
        elif "hipaa" in message_lower or "compliance" in message_lower:
            return "We comply with all regulatory requirements including HIPAA for health data, GDPR for data privacy, and state insurance regulations for fair processing."
        
        else:
            return """I'm here to help with your insurance claim. You can ask me about:
- Claim status
- Required documents
- Processing timeline
- Claim decisions
- Compliance requirements

How can I assist you today?"""
    
    async def explain_decision(
        self,
        claim_id: str,
        decision: str,
        factors: Dict[str, Any]
    ) -> str:
        """Generate a detailed explanation of a claim decision."""
        
        if not self.llm:
            return self._basic_decision_explanation(decision, factors)
        
        prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content="""You are an insurance claims specialist explaining a decision to a customer.
            
Provide a clear, empathetic explanation that:
1. States the decision clearly
2. Explains the key factors
3. Provides next steps
4. Maintains a supportive tone

Avoid technical jargon and be understanding of customer concerns."""),
            HumanMessage(content=f"""
Decision: {decision}

Factors:
- Fraud Risk Score: {factors.get('fraud_score', 'N/A')}
- Compliance Score: {factors.get('compliance_score', 'N/A')}
- Claim Amount: ${factors.get('claim_amount', 0):,.2f}
- Approved Amount: ${factors.get('approved_amount', 0):,.2f}

Additional Notes: {factors.get('notes', 'None')}

Generate a customer-friendly explanation.""")
        ])
        
        try:
            response = await self.llm.ainvoke(prompt.format_messages())
            return response.content
        except:
            return self._basic_decision_explanation(decision, factors)
    
    def _basic_decision_explanation(
        self,
        decision: str,
        factors: Dict[str, Any]
    ) -> str:
        """Generate basic decision explanation without LLM."""
        
        if decision == "APPROVED":
            return f"""
Your claim has been approved!

Claim Amount: ${factors.get('claim_amount', 0):,.2f}
Approved Amount: ${factors.get('approved_amount', 0):,.2f}

Your claim met all requirements and passed our verification process. 
Payment will be processed within 5-7 business days.

Thank you for your patience during our review process.
            """.strip()
        
        elif decision == "REJECTED":
            return f"""
We have completed our review of your claim.

Unfortunately, we were unable to approve your claim at this time.

If you believe this decision was made in error, you have the option to:
1. Submit additional documentation
2. Request a detailed review
3. File an appeal within 30 days

Our team is here to help if you have questions.
            """.strip()
        
        else:  # MANUAL_REVIEW
            return f"""
Your claim is currently under additional review.

This is a standard part of our verification process for some claims.
Our specialists will review your case and may contact you for additional information.

Expected timeline: 5-10 business days

We appreciate your patience.
            """.strip()
    
    async def answer_faq(self, question: str) -> str:
        """Answer frequently asked questions."""
        
        faqs = {
            "how long": "Most claims are processed within 3-5 business days. Complex claims may take longer.",
            "what documents": "Required documents vary by claim type. Generally: proof of incident, estimates, and identification.",
            "track claim": "You can track your claim status through our online portal or by contacting customer service.",
            "appeal": "You can appeal a decision within 30 days. Submit additional documentation or request a review.",
            "contact": "Contact our claims department at claims@insurance.com or call 1-800-XXX-XXXX.",
            "fraud": "Our fraud detection protects all policyholders. Legitimate claims are never affected."
        }
        
        question_lower = question.lower()
        
        for key, answer in faqs.items():
            if key in question_lower:
                return answer
        
        if self.llm:
            return await self.chat(question)
        
        return "For specific questions, please contact our claims department or check our FAQ section."
    
    def clear_history(self):
        """Clear conversation history."""
        self.conversation_history = []
