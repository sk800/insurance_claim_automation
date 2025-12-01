"""Document processing and analysis service."""
import os
import re
from datetime import datetime
from typing import Dict, Any, Optional, List
from pathlib import Path
import json

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.messages import HumanMessage, SystemMessage

from ..config import settings
from ..utils.llm_helper import get_llm, get_vision_llm, is_vision_available


class DocumentService:
    """Service for document processing and AI-powered analysis with Vision support."""
    
    def __init__(self):
        self.upload_dir = Path(settings.UPLOAD_DIR)
        self.upload_dir.mkdir(exist_ok=True)
        
        # Initialize LLM for document analysis
        self.llm = get_llm(temperature=0)
        
        # Initialize Vision LLM for image analysis (Azure OpenAI GPT-4V)
        self.vision_llm = get_vision_llm() if is_vision_available() else None
    
    async def save_document(
        self, 
        file_content: bytes, 
        filename: str, 
        claim_id: str
    ) -> Dict[str, Any]:
        """Save uploaded document to filesystem."""
        # Create claim-specific directory
        claim_dir = self.upload_dir / claim_id
        claim_dir.mkdir(exist_ok=True)
        
        # Generate unique filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_filename = f"{timestamp}_{filename}"
        file_path = claim_dir / safe_filename
        
        # Save file
        with open(file_path, "wb") as f:
            f.write(file_content)
        
        # Get file info
        file_ext = Path(filename).suffix.lower()
        file_size = len(file_content)
        
        return {
            "filename": filename,
            "file_path": str(file_path),
            "file_type": file_ext.replace(".", ""),
            "file_size": file_size
        }
    
    async def extract_text(self, file_path: str, file_type: str) -> str:
        """Extract text from document based on file type."""
        try:
            if file_type == "pdf":
                return await self._extract_pdf_text(file_path)
            elif file_type in ["png", "jpg", "jpeg"]:
                return await self._extract_image_text(file_path)
            elif file_type == "docx":
                return await self._extract_docx_text(file_path)
            else:
                return ""
        except Exception as e:
            return f"Error extracting text: {str(e)}"
    
    async def _extract_pdf_text(self, file_path: str) -> str:
        """Extract text from PDF."""
        try:
            from pypdf import PdfReader
            reader = PdfReader(file_path)
            text = ""
            for page in reader.pages:
                text += page.extract_text() + "\n"
            return text.strip()
        except Exception as e:
            return f"PDF extraction error: {str(e)}"
    
    async def _extract_image_text(self, file_path: str) -> str:
        """Extract text from image using OCR or Vision AI."""
        # Try Vision AI first (Azure OpenAI GPT-4V)
        if self.vision_llm:
            try:
                vision_result = await self._analyze_image_with_vision(file_path)
                if vision_result:
                    return vision_result
            except Exception as e:
                print(f"Vision AI failed, falling back to OCR: {e}")
        
        # Fallback to OCR
        try:
            import pytesseract
            from PIL import Image
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image)
            return text.strip()
        except Exception as e:
            return f"Image text extraction not available: {str(e)}"
    
    async def _analyze_image_with_vision(self, file_path: str) -> Optional[str]:
        """Analyze image using Azure OpenAI GPT-4 Vision."""
        if not self.vision_llm:
            return None
        
        try:
            import base64
            from langchain_core.messages import HumanMessage
            
            # Read and encode image
            with open(file_path, "rb") as image_file:
                image_data = base64.b64encode(image_file.read()).decode("utf-8")
            
            # Determine image type
            file_ext = Path(file_path).suffix.lower()
            mime_type = {
                ".jpg": "image/jpeg",
                ".jpeg": "image/jpeg",
                ".png": "image/png",
                ".gif": "image/gif"
            }.get(file_ext, "image/jpeg")
            
            # Create message with image
            message = HumanMessage(
                content=[
                    {
                        "type": "text",
                        "text": """Analyze this insurance claim document/image. Extract and describe:
1. What type of document is this? (invoice, medical report, damage photo, receipt, etc.)
2. Any text visible in the image
3. If it's a damage photo: describe the damage, severity, and estimated repair needs
4. Key information: dates, amounts, names, reference numbers
5. Any signs of tampering or inconsistencies

Provide a detailed analysis for insurance claim processing."""
                    },
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{image_data}"
                        }
                    }
                ]
            )
            
            response = await self.vision_llm.ainvoke([message])
            return response.content
            
        except Exception as e:
            print(f"Vision analysis error: {e}")
            return None
    
    async def analyze_damage_image(
        self,
        file_path: str,
        claim_type: str
    ) -> Dict[str, Any]:
        """Analyze damage photos using Vision AI for claim assessment."""
        if not self.vision_llm:
            return {
                "analyzed": False,
                "error": "Vision AI not available",
                "recommendation": "Manual review required for damage assessment"
            }
        
        try:
            import base64
            from langchain_core.messages import HumanMessage
            
            with open(file_path, "rb") as image_file:
                image_data = base64.b64encode(image_file.read()).decode("utf-8")
            
            file_ext = Path(file_path).suffix.lower()
            mime_type = "image/jpeg" if file_ext in [".jpg", ".jpeg"] else "image/png"
            
            prompt = f"""You are an expert insurance damage assessor. Analyze this {claim_type} insurance claim damage photo.

Provide your assessment in JSON format:
{{
    "damage_type": "type of damage visible",
    "severity": "minor/moderate/severe/total_loss",
    "description": "detailed description of visible damage",
    "estimated_repair_cost": "estimated cost range in USD",
    "authenticity_check": {{
        "appears_genuine": true/false,
        "concerns": ["list any concerns about photo authenticity"]
    }},
    "additional_notes": "any other observations"
}}"""

            message = HumanMessage(
                content=[
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime_type};base64,{image_data}"}
                    }
                ]
            )
            
            response = await self.vision_llm.ainvoke([message])
            
            # Parse JSON from response
            json_match = re.search(r'\{[\s\S]*\}', response.content)
            if json_match:
                analysis = json.loads(json_match.group())
                analysis["analyzed"] = True
                return analysis
            
            return {
                "analyzed": True,
                "raw_analysis": response.content,
                "description": response.content
            }
            
        except Exception as e:
            return {
                "analyzed": False,
                "error": str(e),
                "recommendation": "Manual review required"
            }
    
    async def _extract_docx_text(self, file_path: str) -> str:
        """Extract text from DOCX."""
        try:
            from docx import Document
            doc = Document(file_path)
            text = "\n".join([para.text for para in doc.paragraphs])
            return text.strip()
        except Exception as e:
            return f"DOCX extraction error: {str(e)}"
    
    async def analyze_document(
        self, 
        extracted_text: str, 
        claim_type: str,
        claim_description: str
    ) -> Dict[str, Any]:
        """Use AI to analyze document content."""
        
        if not self.llm:
            # Fallback analysis without LLM
            return self._basic_document_analysis(extracted_text, claim_type)
        
        prompt = ChatPromptTemplate.from_messages([
            SystemMessage(content="""You are an expert insurance document analyst. 
            Analyze the provided document and extract key information relevant to the insurance claim.
            
            Provide your analysis in the following JSON format:
            {
                "document_type": "type of document (invoice, medical_report, police_report, estimate, receipt, etc.)",
                "key_information": {
                    "dates": ["list of relevant dates"],
                    "amounts": ["list of monetary amounts"],
                    "parties_involved": ["list of names/entities"],
                    "incident_details": "summary of incident if mentioned",
                    "diagnosis_or_damage": "medical diagnosis or damage description",
                    "provider_info": "service provider information"
                },
                "validation_status": "valid/invalid/needs_review",
                "confidence_score": 0.0-1.0,
                "relevance_to_claim": "high/medium/low",
                "issues_found": ["list of potential issues or discrepancies"],
                "summary": "brief summary of the document"
            }
            """),
            HumanMessage(content=f"""
            Claim Type: {claim_type}
            Claim Description: {claim_description}
            
            Document Content:
            {extracted_text[:4000]}  # Limit to avoid token limits
            
            Analyze this document and provide the structured analysis.
            """)
        ])
        
        try:
            response = await self.llm.ainvoke(prompt.format_messages())
            
            # Parse JSON from response
            content = response.content
            # Try to extract JSON from the response
            json_match = re.search(r'\{[\s\S]*\}', content)
            if json_match:
                analysis = json.loads(json_match.group())
            else:
                analysis = self._basic_document_analysis(extracted_text, claim_type)
            
            return analysis
            
        except Exception as e:
            return self._basic_document_analysis(extracted_text, claim_type)
    
    def _basic_document_analysis(
        self, 
        text: str, 
        claim_type: str
    ) -> Dict[str, Any]:
        """Basic document analysis without LLM."""
        # Extract dates using regex
        date_pattern = r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}'
        dates = re.findall(date_pattern, text)
        
        # Extract amounts
        amount_pattern = r'\$[\d,]+\.?\d*'
        amounts = re.findall(amount_pattern, text)
        
        # Determine document type based on keywords
        doc_type = "unknown"
        keywords_map = {
            "invoice": ["invoice", "bill", "payment due", "total amount"],
            "medical_report": ["diagnosis", "patient", "treatment", "prescription", "doctor"],
            "police_report": ["police", "officer", "incident", "report number", "violation"],
            "estimate": ["estimate", "repair", "quote", "assessment"],
            "receipt": ["receipt", "paid", "thank you", "transaction"]
        }
        
        text_lower = text.lower()
        for dtype, keywords in keywords_map.items():
            if any(kw in text_lower for kw in keywords):
                doc_type = dtype
                break
        
        return {
            "document_type": doc_type,
            "key_information": {
                "dates": dates[:5],
                "amounts": amounts[:5],
                "parties_involved": [],
                "incident_details": "",
                "diagnosis_or_damage": "",
                "provider_info": ""
            },
            "validation_status": "needs_review",
            "confidence_score": 0.6,
            "relevance_to_claim": "medium",
            "issues_found": [],
            "summary": f"Document contains {len(text.split())} words with {len(dates)} dates and {len(amounts)} monetary amounts."
        }
    
    async def validate_document(
        self, 
        analysis: Dict[str, Any], 
        claim_type: str
    ) -> Dict[str, Any]:
        """Validate document against claim requirements."""
        required_docs = {
            "auto": ["police_report", "estimate", "invoice"],
            "health": ["medical_report", "invoice", "receipt"],
            "property": ["police_report", "estimate", "invoice"],
            "life": ["medical_report", "death_certificate"]
        }
        
        doc_type = analysis.get("document_type", "unknown")
        required = required_docs.get(claim_type, [])
        
        validation = {
            "is_valid": analysis.get("validation_status") != "invalid",
            "is_required_type": doc_type in required,
            "confidence": analysis.get("confidence_score", 0.5),
            "issues": analysis.get("issues_found", []),
            "recommendations": []
        }
        
        if not validation["is_required_type"]:
            validation["recommendations"].append(
                f"Consider uploading one of: {', '.join(required)}"
            )
        
        return validation

