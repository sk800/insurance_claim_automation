"""Regulatory compliance checking service."""
import json
import re
from typing import Dict, Any, List, Optional
from datetime import datetime

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, SystemMessage

from ..config import settings
from ..utils.llm_helper import get_llm


class ComplianceService:
    """Service for checking regulatory compliance."""
    
    # Compliance rules by regulation
    COMPLIANCE_RULES = {
        "HIPAA": {
            "name": "Health Insurance Portability and Accountability Act",
            "rules": [
                {
                    "id": "HIPAA-001",
                    "name": "PHI Protection",
                    "description": "Protected Health Information must be encrypted and secured",
                    "severity": "critical"
                },
                {
                    "id": "HIPAA-002",
                    "name": "Minimum Necessary",
                    "description": "Only minimum necessary PHI should be collected",
                    "severity": "high"
                },
                {
                    "id": "HIPAA-003",
                    "name": "Authorization",
                    "description": "Patient authorization required for PHI disclosure",
                    "severity": "critical"
                }
            ]
        },
        "GDPR": {
            "name": "General Data Protection Regulation",
            "rules": [
                {
                    "id": "GDPR-001",
                    "name": "Data Minimization",
                    "description": "Only collect data necessary for processing",
                    "severity": "high"
                },
                {
                    "id": "GDPR-002",
                    "name": "Right to Access",
                    "description": "Users must be able to access their data",
                    "severity": "medium"
                },
                {
                    "id": "GDPR-003",
                    "name": "Consent",
                    "description": "Explicit consent required for data processing",
                    "severity": "critical"
                }
            ]
        },
        "SOX": {
            "name": "Sarbanes-Oxley Act",
            "rules": [
                {
                    "id": "SOX-001",
                    "name": "Financial Accuracy",
                    "description": "Financial claims must be accurately documented",
                    "severity": "critical"
                },
                {
                    "id": "SOX-002",
                    "name": "Audit Trail",
                    "description": "All transactions must have complete audit trail",
                    "severity": "high"
                }
            ]
        },
        "STATE_INSURANCE": {
            "name": "State Insurance Regulations",
            "rules": [
                {
                    "id": "STATE-001",
                    "name": "Timely Processing",
                    "description": "Claims must be processed within regulatory timeframes",
                    "severity": "high"
                },
                {
                    "id": "STATE-002",
                    "name": "Fair Settlement",
                    "description": "Settlements must be fair and reasonable",
                    "severity": "high"
                },
                {
                    "id": "STATE-003",
                    "name": "Disclosure",
                    "description": "All policy terms must be clearly disclosed",
                    "severity": "medium"
                }
            ]
        }
    }
    
    # Processing time requirements by claim type (in hours)
    PROCESSING_DEADLINES = {
        "auto": 72,
        "health": 48,
        "property": 96,
        "life": 120
    }
    
    def __init__(self):
        self.llm = get_llm(temperature=0)
    
    async def check_compliance(
        self,
        claim_data: Dict[str, Any],
        documents: List[Dict[str, Any]],
        audit_logs: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Perform comprehensive compliance check."""
        
        violations = []
        recommendations = []
        checked_regulations = []
        
        # Determine applicable regulations
        applicable_regs = self._get_applicable_regulations(claim_data)
        
        # Check each applicable regulation
        for reg in applicable_regs:
            checked_regulations.append(reg)
            reg_violations = await self._check_regulation(
                reg, claim_data, documents, audit_logs
            )
            violations.extend(reg_violations)
        
        # Check processing timeline compliance
        timeline_check = self._check_processing_timeline(claim_data)
        if timeline_check:
            violations.append(timeline_check)
        
        # AI-powered compliance analysis
        if self.llm:
            ai_analysis = await self._ai_compliance_analysis(
                claim_data, documents, violations
            )
            if ai_analysis.get("additional_violations"):
                violations.extend(ai_analysis["additional_violations"])
            if ai_analysis.get("recommendations"):
                recommendations.extend(ai_analysis["recommendations"])
        
        # Calculate compliance score
        compliance_score = self._calculate_compliance_score(violations)
        
        return {
            "claim_id": claim_data.get("id", ""),
            "compliance_score": round(compliance_score, 3),
            "is_compliant": len([v for v in violations if v["severity"] == "critical"]) == 0,
            "violations": violations,
            "recommendations": recommendations,
            "checked_regulations": checked_regulations
        }
    
    def _get_applicable_regulations(self, claim_data: Dict[str, Any]) -> List[str]:
        """Determine which regulations apply to this claim."""
        applicable = ["STATE_INSURANCE", "SOX"]  # Always apply
        
        claim_type = claim_data.get("claim_type", "").lower()
        
        if claim_type == "health":
            applicable.append("HIPAA")
        
        # GDPR applies if EU customer (simplified check)
        applicable.append("GDPR")
        
        return applicable
    
    async def _check_regulation(
        self,
        regulation: str,
        claim_data: Dict[str, Any],
        documents: List[Dict[str, Any]],
        audit_logs: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Check compliance with a specific regulation."""
        violations = []
        
        reg_info = self.COMPLIANCE_RULES.get(regulation, {})
        rules = reg_info.get("rules", [])
        
        for rule in rules:
            violation = self._check_rule(rule, claim_data, documents, audit_logs)
            if violation:
                violations.append({
                    "rule_name": rule["name"],
                    "regulation": regulation,
                    "severity": rule["severity"],
                    "description": violation["description"],
                    "remediation": violation["remediation"]
                })
        
        return violations
    
    def _check_rule(
        self,
        rule: Dict[str, Any],
        claim_data: Dict[str, Any],
        documents: List[Dict[str, Any]],
        audit_logs: List[Dict[str, Any]]
    ) -> Optional[Dict[str, str]]:
        """Check a specific compliance rule."""
        rule_id = rule.get("id", "")
        
        # SOX-002: Audit Trail
        if rule_id == "SOX-002":
            if len(audit_logs) < 2:  # At least submission and one action
                return {
                    "description": "Incomplete audit trail detected. Missing required action logs.",
                    "remediation": "Ensure all claim actions are properly logged."
                }
        
        # STATE-001: Timely Processing
        if rule_id == "STATE-001":
            deadline = self.PROCESSING_DEADLINES.get(
                claim_data.get("claim_type", "").lower(), 72
            )
            submitted_at = claim_data.get("submitted_at")
            
            if submitted_at:
                if isinstance(submitted_at, str):
                    try:
                        submitted_at = datetime.fromisoformat(
                            submitted_at.replace('Z', '+00:00')
                        )
                    except:
                        submitted_at = None
                
                if submitted_at:
                    hours_elapsed = (
                        datetime.utcnow() - submitted_at.replace(tzinfo=None)
                    ).total_seconds() / 3600
                    
                    if hours_elapsed > deadline and claim_data.get("status") == "submitted":
                        return {
                            "description": f"Claim processing exceeded {deadline}h deadline. "
                                         f"Currently at {hours_elapsed:.1f}h.",
                            "remediation": "Expedite claim processing immediately."
                        }
        
        # HIPAA-003: Authorization for health claims
        if rule_id == "HIPAA-003" and claim_data.get("claim_type") == "health":
            has_authorization = any(
                d.get("document_type") == "authorization" 
                for d in documents
            )
            if not has_authorization:
                return {
                    "description": "Health claim missing patient authorization document.",
                    "remediation": "Obtain signed patient authorization for PHI disclosure."
                }
        
        return None
    
    def _check_processing_timeline(
        self,
        claim_data: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Check if claim processing meets timeline requirements."""
        status = claim_data.get("status", "")
        claim_type = claim_data.get("claim_type", "").lower()
        submitted_at = claim_data.get("submitted_at")
        
        if status in ["approved", "rejected", "settled"]:
            return None  # Already processed
        
        if not submitted_at:
            return None
        
        if isinstance(submitted_at, str):
            try:
                submitted_at = datetime.fromisoformat(submitted_at.replace('Z', '+00:00'))
            except:
                return None
        
        deadline = self.PROCESSING_DEADLINES.get(claim_type, 72)
        hours_elapsed = (
            datetime.utcnow() - submitted_at.replace(tzinfo=None)
        ).total_seconds() / 3600
        
        if hours_elapsed > deadline * 0.8:  # Warning at 80% of deadline
            return {
                "rule_name": "Processing Timeline Warning",
                "regulation": "STATE_INSURANCE",
                "severity": "medium" if hours_elapsed < deadline else "high",
                "description": f"Approaching or exceeded processing deadline. "
                             f"Elapsed: {hours_elapsed:.1f}h / Deadline: {deadline}h",
                "remediation": "Prioritize this claim for immediate processing."
            }
        
        return None
    
    async def _ai_compliance_analysis(
        self,
        claim_data: Dict[str, Any],
        documents: List[Dict[str, Any]],
        existing_violations: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Use AI for advanced compliance analysis."""
        
        prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content="""You are an insurance regulatory compliance expert.
            Analyze the claim for potential compliance issues that automated rules might miss.
            
            Consider:
            1. Documentation completeness
            2. Data privacy concerns
            3. Fair claims handling practices
            4. Disclosure requirements
            5. Consumer protection regulations
            
            Provide analysis in JSON format:
            {
                "additional_violations": [
                    {
                        "rule_name": "name",
                        "regulation": "applicable regulation",
                        "severity": "low/medium/high/critical",
                        "description": "detailed description",
                        "remediation": "how to fix"
                    }
                ],
                "recommendations": ["list of compliance recommendations"],
                "risk_areas": ["areas needing attention"]
            }
            """),
            HumanMessage(content=f"""
            Claim Type: {claim_data.get('claim_type')}
            Claim Amount: ${claim_data.get('claim_amount', 0):,.2f}
            Status: {claim_data.get('status')}
            
            Documents: {len(documents)} submitted
            Existing Violations: {len(existing_violations)} found
            
            Analyze for additional compliance concerns.
            """)
        ])
        
        try:
            response = await self.llm.ainvoke(prompt.format_messages())
            content = response.content
            
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                return json.loads(json_match.group())
            return {"additional_violations": [], "recommendations": []}
            
        except Exception as e:
            return {
                "additional_violations": [],
                "recommendations": [],
                "error": str(e)
            }
    
    def _calculate_compliance_score(
        self,
        violations: List[Dict[str, Any]]
    ) -> float:
        """Calculate compliance score based on violations."""
        if not violations:
            return 1.0
        
        severity_weights = {
            "critical": 0.4,
            "high": 0.25,
            "medium": 0.15,
            "low": 0.05
        }
        
        total_penalty = sum(
            severity_weights.get(v.get("severity", "low"), 0.05)
            for v in violations
        )
        
        return max(0.0, 1.0 - min(1.0, total_penalty))
    
    async def get_compliance_rules(
        self,
        regulation: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get all compliance rules or rules for specific regulation."""
        if regulation:
            return self.COMPLIANCE_RULES.get(regulation, {})
        return self.COMPLIANCE_RULES

