"""Fraud detection and risk assessment service - AI-Powered."""
import json
import re
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, SystemMessage

from ..config import settings
from ..utils.llm_helper import get_llm


class FraudDetectionService:
    """AI-powered fraud detection service - Uses LLM for actual decision making."""
    
    def __init__(self):
        self.llm = get_llm(temperature=0)
    
    async def analyze_claim(
        self,
        claim_data: Dict[str, Any],
        documents: List[Dict[str, Any]],
        user_history: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """Perform AI-powered fraud analysis on a claim."""
        
        # If LLM is available, use AI for decision making
        if self.llm:
            return await self._ai_fraud_analysis(claim_data, documents)
        else:
            # Fallback to rule-based only if no AI available
            return self._rule_based_analysis(claim_data)
    
    async def _ai_fraud_analysis(
        self,
        claim_data: Dict[str, Any],
        documents: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Use AI to analyze claim for fraud - This is the PRIMARY decision maker."""
        
        claim_type = claim_data.get('claim_type', 'unknown')
        claim_amount = claim_data.get('claim_amount', 0)
        incident_date = claim_data.get('incident_date', 'unknown')
        description = claim_data.get('incident_description', '')
        
        prompt = f"""You are an expert insurance fraud investigator. Analyze this insurance claim for potential fraud.

CLAIM DETAILS:
- Claim Type: {claim_type}
- Claim Amount: ${claim_amount:,.2f}
- Incident Date: {incident_date}
- Description: {description}
- Documents Provided: {len(documents)} document(s)

FRAUD INDICATORS TO CHECK:
1. Is the claim amount suspiciously high or round number?
2. Is the description vague, lacking specific details?
3. Are there inconsistencies in the story?
4. Is the incident date suspicious (very recent, weekend)?
5. Does it mention missing documentation or urgent payment needs?
6. Are there red flags like "no photos", "no witnesses", "no police report"?
7. Does the amount seem inflated compared to the described damage?

IMPORTANT: You must respond with ONLY valid JSON, no other text. Use this exact format:
{{
    "risk_score": <number between 0.0 and 1.0>,
    "risk_level": "<low/medium/high/critical>",
    "recommendation": "<APPROVE/REJECT/MANUAL_REVIEW>",
    "indicators": [
        {{
            "indicator_name": "<name>",
            "description": "<why this is suspicious>",
            "risk_level": "<low/medium/high>",
            "confidence": <number between 0.0 and 1.0>
        }}
    ],
    "explanation": "<detailed explanation of your analysis>",
    "approved_amount": <suggested amount to approve, or null if reject>,
    "requires_manual_review": <true/false>
}}

SCORING GUIDE:
- 0.0-0.3: Low risk, likely legitimate claim - APPROVE
- 0.3-0.5: Some concerns but manageable - APPROVE with reduced amount or standard review
- 0.5-0.7: Significant concerns - MANUAL_REVIEW required
- 0.7-1.0: High fraud indicators - REJECT or detailed investigation

Analyze the claim and provide your assessment:"""

        try:
            messages = [HumanMessage(content=prompt)]
            response = await self.llm.ainvoke(messages)
            content = response.content
            
            # Extract JSON from response
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                result = json.loads(json_match.group())
                
                # Ensure all required fields exist
                risk_score = float(result.get("risk_score", 0.5))
                
                return {
                    "claim_id": claim_data.get("id", ""),
                    "overall_risk_score": min(1.0, max(0.0, risk_score)),
                    "risk_level": result.get("risk_level", "medium"),
                    "indicators": result.get("indicators", []),
                    "recommendation": result.get("recommendation", "MANUAL_REVIEW"),
                    "explanation": result.get("explanation", "AI analysis completed."),
                    "approved_amount": result.get("approved_amount"),
                    "requires_manual_review": result.get("requires_manual_review", risk_score >= 0.5)
                }
            else:
                # Couldn't parse JSON, use rule-based fallback
                return self._rule_based_analysis(claim_data)
                
        except Exception as e:
            print(f"AI Fraud Analysis Error: {e}")
            return self._rule_based_analysis(claim_data)
    
    def _rule_based_analysis(self, claim_data: Dict[str, Any]) -> Dict[str, Any]:
        """Fallback rule-based analysis when AI is not available."""
        
        indicators = []
        risk_score = 0.0
        
        amount = claim_data.get("claim_amount", 0)
        description = claim_data.get("incident_description", "")
        incident_date = claim_data.get("incident_date")
        
        # Check 1: Very high amount
        if amount > 50000:
            risk_score += 0.25
            indicators.append({
                "indicator_name": "high_value_claim",
                "description": f"Claim amount ${amount:,.2f} is unusually high",
                "risk_level": "high",
                "confidence": 0.8
            })
        
        # Check 2: Round number
        if amount > 0 and amount % 1000 == 0:
            risk_score += 0.15
            indicators.append({
                "indicator_name": "round_number_amount",
                "description": f"Claim amount ${amount:,.2f} is suspiciously round",
                "risk_level": "medium",
                "confidence": 0.6
            })
        
        # Check 3: Vague description
        if len(description) < 100:
            risk_score += 0.2
            indicators.append({
                "indicator_name": "vague_description",
                "description": "Description lacks specific details",
                "risk_level": "medium",
                "confidence": 0.7
            })
        
        # Check 4: Suspicious keywords
        suspicious_keywords = ["urgent", "immediately", "no photos", "no witnesses", 
                             "no police", "cash", "quick payment", "everything destroyed",
                             "all valuables", "need money"]
        desc_lower = description.lower()
        found_keywords = [kw for kw in suspicious_keywords if kw in desc_lower]
        
        if found_keywords:
            risk_score += 0.1 * len(found_keywords)
            indicators.append({
                "indicator_name": "suspicious_language",
                "description": f"Suspicious phrases found: {', '.join(found_keywords)}",
                "risk_level": "high",
                "confidence": 0.75
            })
        
        # Check 5: Recent incident
        if incident_date:
            try:
                if isinstance(incident_date, str):
                    incident_date = datetime.fromisoformat(incident_date.replace('Z', '+00:00'))
                
                days_ago = (datetime.utcnow() - incident_date.replace(tzinfo=None)).days
                if days_ago <= 1:
                    risk_score += 0.15
                    indicators.append({
                        "indicator_name": "very_recent_incident",
                        "description": "Incident occurred very recently",
                        "risk_level": "medium",
                        "confidence": 0.5
                    })
            except:
                pass
        
        # Normalize risk score
        risk_score = min(1.0, risk_score)
        
        # Determine risk level and recommendation
        if risk_score < 0.3:
            risk_level = "low"
            recommendation = "APPROVE"
            requires_review = False
        elif risk_score < 0.5:
            risk_level = "medium"
            recommendation = "APPROVE"
            requires_review = False
        elif risk_score < 0.7:
            risk_level = "high"
            recommendation = "MANUAL_REVIEW"
            requires_review = True
        else:
            risk_level = "critical"
            recommendation = "REJECT"
            requires_review = True
        
        return {
            "claim_id": claim_data.get("id", ""),
            "overall_risk_score": round(risk_score, 3),
            "risk_level": risk_level,
            "indicators": indicators,
            "recommendation": recommendation,
            "explanation": f"Rule-based analysis completed. Risk score: {risk_score:.1%}. "
                          f"Found {len(indicators)} risk indicator(s).",
            "approved_amount": claim_data.get("claim_amount") if recommendation == "APPROVE" else None,
            "requires_manual_review": requires_review
        }
    
    async def get_fraud_patterns(self) -> List[Dict[str, Any]]:
        """Get information about fraud patterns we check for."""
        return [
            {"name": "High Value Claim", "description": "Claims over $50,000 receive additional scrutiny"},
            {"name": "Round Numbers", "description": "Exact round amounts are statistically suspicious"},
            {"name": "Vague Description", "description": "Lacking specific details about incident"},
            {"name": "Suspicious Language", "description": "Keywords indicating urgency or missing documentation"},
            {"name": "Recent Incident", "description": "Very recent incidents filed immediately"},
            {"name": "Weekend/Holiday Incident", "description": "Incidents on weekends with no witnesses"},
        ]
