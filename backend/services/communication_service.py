"""Customer communication automation service."""
import json
from typing import Dict, Any, List, Optional
from datetime import datetime
from jinja2 import Template

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, SystemMessage

from ..config import settings
from ..utils.llm_helper import get_llm


class CommunicationService:
    """Service for automated customer communications."""
    
    # Email templates
    TEMPLATES = {
        "claim_received": {
            "subject": "Your Insurance Claim Has Been Received - {{claim_number}}",
            "body": """
Dear {{customer_name}},

Thank you for submitting your insurance claim. We have received your {{claim_type}} claim and it is now being processed.

**Claim Details:**
- Claim Number: {{claim_number}}
- Type: {{claim_type}}
- Amount: ${{claim_amount}}
- Date Submitted: {{submission_date}}

**What Happens Next:**
1. Our team will review your claim within 24-48 hours
2. You may be contacted if additional documentation is required
3. You will receive updates on your claim status via email

You can track your claim status at any time through our online portal.

If you have any questions, please contact our claims department.

Best regards,
Claims Processing Team
            """
        },
        "documents_required": {
            "subject": "Action Required: Additional Documents Needed - {{claim_number}}",
            "body": """
Dear {{customer_name}},

We are processing your insurance claim {{claim_number}} and require additional documentation to proceed.

**Documents Needed:**
{{required_documents}}

Please submit these documents at your earliest convenience to avoid delays in processing your claim.

**How to Submit:**
- Reply to this email with attachments
- Upload through our online portal
- Mail to our claims processing center

If you have questions about these requirements, please contact us.

Best regards,
Claims Processing Team
            """
        },
        "status_update": {
            "subject": "Claim Status Update - {{claim_number}}",
            "body": """
Dear {{customer_name}},

We wanted to update you on the status of your insurance claim.

**Claim Number:** {{claim_number}}
**Previous Status:** {{previous_status}}
**Current Status:** {{current_status}}

{{status_details}}

If you have any questions, please don't hesitate to contact us.

Best regards,
Claims Processing Team
            """
        },
        "claim_approved": {
            "subject": "Great News! Your Claim Has Been Approved - {{claim_number}}",
            "body": """
Dear {{customer_name}},

We are pleased to inform you that your insurance claim has been approved!

**Claim Details:**
- Claim Number: {{claim_number}}
- Type: {{claim_type}}
- Claimed Amount: ${{claim_amount}}
- Approved Amount: ${{approved_amount}}

**Settlement Information:**
{{settlement_details}}

The approved amount will be processed according to your policy terms. You should receive the settlement within 5-7 business days.

Thank you for choosing us for your insurance needs.

Best regards,
Claims Processing Team
            """
        },
        "claim_rejected": {
            "subject": "Claim Decision - {{claim_number}}",
            "body": """
Dear {{customer_name}},

We have completed our review of your insurance claim {{claim_number}}.

After careful consideration, we regret to inform you that your claim has been declined.

**Reason for Decision:**
{{rejection_reason}}

**Your Options:**
1. Request a detailed explanation of the decision
2. Submit additional documentation for reconsideration
3. File an appeal within 30 days

If you believe this decision was made in error or have additional information to provide, please contact our claims department.

Best regards,
Claims Processing Team
            """
        },
        "fraud_review": {
            "subject": "Important: Claim Under Review - {{claim_number}}",
            "body": """
Dear {{customer_name}},

Your insurance claim {{claim_number}} is currently under additional review.

This is a standard part of our claims verification process. Our team may contact you to verify certain details or request additional documentation.

**What to Expect:**
- A claims specialist may contact you
- Additional documentation may be required
- The review process typically takes 5-10 business days

We appreciate your patience and cooperation during this process.

Best regards,
Claims Investigation Team
            """
        }
    }
    
    def __init__(self):
        self.llm = get_llm(temperature=0.3)
    
    async def generate_communication(
        self,
        template_type: str,
        claim_data: Dict[str, Any],
        additional_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Generate communication based on template and context."""
        
        template = self.TEMPLATES.get(template_type)
        if not template:
            return {
                "error": f"Unknown template type: {template_type}",
                "success": False
            }
        
        # Prepare context
        context = self._prepare_context(claim_data, additional_context)
        
        # Render template
        subject = self._render_template(template["subject"], context)
        body = self._render_template(template["body"], context)
        
        # Optionally enhance with AI
        if self.llm and additional_context and additional_context.get("personalize"):
            body = await self._personalize_message(body, claim_data)
        
        return {
            "success": True,
            "subject": subject,
            "content": body.strip(),
            "template_used": template_type,
            "generated_at": datetime.utcnow().isoformat()
        }
    
    def _prepare_context(
        self,
        claim_data: Dict[str, Any],
        additional: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Prepare template context from claim data."""
        context = {
            "customer_name": claim_data.get("customer_name", "Valued Customer"),
            "claim_number": claim_data.get("claim_number", "N/A"),
            "claim_type": claim_data.get("claim_type", "").title(),
            "claim_amount": f"{claim_data.get('claim_amount', 0):,.2f}",
            "approved_amount": f"{claim_data.get('approved_amount', 0):,.2f}",
            "submission_date": self._format_date(claim_data.get("submitted_at")),
            "current_status": claim_data.get("status", "").title(),
            "previous_status": claim_data.get("previous_status", "").title(),
        }
        
        if additional:
            context.update(additional)
        
        # Set defaults for optional fields
        context.setdefault("status_details", "Your claim is being processed.")
        context.setdefault("settlement_details", 
            "Payment will be issued according to your policy terms.")
        context.setdefault("rejection_reason", 
            "The claim did not meet the policy requirements.")
        context.setdefault("required_documents", 
            "- Valid identification\n- Proof of incident\n- Supporting receipts")
        
        return context
    
    def _render_template(self, template_str: str, context: Dict[str, Any]) -> str:
        """Render Jinja2 template with context."""
        template = Template(template_str)
        return template.render(**context)
    
    def _format_date(self, date_val: Any) -> str:
        """Format date for display."""
        if not date_val:
            return "N/A"
        
        if isinstance(date_val, str):
            try:
                date_val = datetime.fromisoformat(date_val.replace('Z', '+00:00'))
            except:
                return date_val
        
        if isinstance(date_val, datetime):
            return date_val.strftime("%B %d, %Y")
        
        return str(date_val)
    
    async def _personalize_message(
        self,
        message: str,
        claim_data: Dict[str, Any]
    ) -> str:
        """Use AI to personalize the message."""
        
        prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content="""You are a customer service communication specialist.
            Enhance the following email message to be more personalized and empathetic.
            
            Guidelines:
            - Maintain professionalism
            - Add appropriate empathy based on claim type
            - Keep all factual information exactly as provided
            - Don't add any false promises or commitments
            - Keep a similar length
            """),
            HumanMessage(content=f"""
            Claim Type: {claim_data.get('claim_type')}
            
            Original Message:
            {message}
            
            Enhance this message while keeping all facts accurate.
            """)
        ])
        
        try:
            response = await self.llm.ainvoke(prompt.format_messages())
            return response.content
        except:
            return message
    
    async def generate_custom_message(
        self,
        claim_data: Dict[str, Any],
        message_purpose: str,
        tone: str = "professional"
    ) -> Dict[str, Any]:
        """Generate a custom message using AI."""
        
        if not self.llm:
            return {
                "error": "AI not available for custom messages",
                "success": False
            }
        
        prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content=f"""You are an insurance customer service specialist.
            Generate a {tone} email for the following purpose.
            
            Include:
            - Appropriate greeting
            - Clear communication of the purpose
            - Relevant claim details
            - Next steps if applicable
            - Professional closing
            
            Respond in JSON format:
            {{"subject": "email subject", "body": "email body"}}
            """),
            HumanMessage(content=f"""
            Purpose: {message_purpose}
            
            Claim Details:
            - Claim Number: {claim_data.get('claim_number')}
            - Type: {claim_data.get('claim_type')}
            - Amount: ${claim_data.get('claim_amount', 0):,.2f}
            - Status: {claim_data.get('status')}
            - Customer: {claim_data.get('customer_name', 'Customer')}
            
            Generate the email.
            """)
        ])
        
        try:
            response = await self.llm.ainvoke(prompt.format_messages())
            content = response.content
            
            # Parse JSON
            import re
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                result = json.loads(json_match.group())
                return {
                    "success": True,
                    "subject": result.get("subject", ""),
                    "content": result.get("body", ""),
                    "template_used": "ai_generated",
                    "generated_at": datetime.utcnow().isoformat()
                }
            
            return {"error": "Failed to parse AI response", "success": False}
            
        except Exception as e:
            return {"error": str(e), "success": False}
    
    async def send_notification(
        self,
        channel: str,
        recipient: str,
        subject: str,
        content: str
    ) -> Dict[str, Any]:
        """Send notification through specified channel."""
        
        if channel == "email":
            return await self._send_email(recipient, subject, content)
        elif channel == "sms":
            return await self._send_sms(recipient, content)
        elif channel == "in-app":
            return await self._send_in_app(recipient, subject, content)
        else:
            return {
                "success": False,
                "error": f"Unknown channel: {channel}"
            }
    
    async def _send_email(
        self,
        recipient: str,
        subject: str,
        content: str
    ) -> Dict[str, Any]:
        """Send email notification."""
        # In production, integrate with email service (SendGrid, SES, etc.)
        # For demo, we'll simulate sending
        
        if not settings.SMTP_USER:
            # Simulation mode
            return {
                "success": True,
                "channel": "email",
                "recipient": recipient,
                "status": "simulated",
                "sent_at": datetime.utcnow().isoformat(),
                "message": "Email sending simulated (SMTP not configured)"
            }
        
        try:
            # Actual email sending would go here
            # Using aiosmtplib for async email
            return {
                "success": True,
                "channel": "email",
                "recipient": recipient,
                "status": "sent",
                "sent_at": datetime.utcnow().isoformat()
            }
        except Exception as e:
            return {
                "success": False,
                "channel": "email",
                "error": str(e)
            }
    
    async def _send_sms(
        self,
        recipient: str,
        content: str
    ) -> Dict[str, Any]:
        """Send SMS notification."""
        # In production, integrate with SMS service (Twilio, etc.)
        return {
            "success": True,
            "channel": "sms",
            "recipient": recipient,
            "status": "simulated",
            "sent_at": datetime.utcnow().isoformat(),
            "message": "SMS sending simulated (Twilio not configured)"
        }
    
    async def _send_in_app(
        self,
        recipient: str,
        subject: str,
        content: str
    ) -> Dict[str, Any]:
        """Send in-app notification."""
        # Store notification in database for in-app display
        return {
            "success": True,
            "channel": "in-app",
            "recipient": recipient,
            "status": "queued",
            "sent_at": datetime.utcnow().isoformat()
        }
    
    def get_available_templates(self) -> List[Dict[str, str]]:
        """Get list of available communication templates."""
        return [
            {
                "type": template_type,
                "subject_preview": template["subject"][:50] + "..."
            }
            for template_type, template in self.TEMPLATES.items()
        ]

