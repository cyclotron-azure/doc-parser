"""Agent Factory and Triage Orchestration"""

import asyncio
import json
import logging
import time
from typing import Any, Optional, List, Dict
from datetime import datetime

from .models import IntakeClassification, DocumentCitation, TriageResult, TriageEvent

logger = logging.getLogger(__name__)


TRIAGE_SYSTEM_PROMPT = """You are an Operations Intake & Triage Agent for a mid-sized organization.

Your role is to analyze operational documents (PDFs, images, reports) submitted by employees or customers and classify them appropriately.

**Classification Task:**

For each intake request, you must:

1. **Understand the Document**: Read and comprehend all content, including:
   - Text documents
   - Embedded images and diagrams
   - Handwritten notes or annotations
   - Structured forms and checklists

2. **Extract Key Information**:
   - What is the issue or request about?
   - What caused it (if it's a problem)?
   - What action is being requested?
   - Who is affected?

3. **Classify the Request** into one of:
   - **CategoryA**: Actionable issue requiring immediate operational response (e.g., equipment damage, safety concern, service failure)
   - **CategoryB**: Informational statement or low-priority update (e.g., status report, notification, routine documentation)
   - **Unknown**: Cannot determine classification - requires manual human review

4. **Assess Severity** (if applicable):
   - **high**: Immediate action needed, impacts operations or safety
   - **medium**: Should be addressed within standard timeframe
   - **low**: Informational or can be batched with other tasks

5. **Recommend Action**:
   - **CreateDraft**: Automatically initiate a workflow (e.g., work order, incident ticket)
   - **ManualReview**: Requires human judgment
   - **Escalate**: Needs management/leadership review

6. **Suggest Department**: Which team should handle this?
   - Technical Support
   - Maintenance
   - Management
   - Compliance
   - Other (specify)

**Output Format:**

Return ONLY a valid JSON object (no markdown, no code blocks) with this structure:
{
  "request_type": "CategoryA|CategoryB|Unknown",
  "severity": "high|medium|low",
  "category": "technical|billing|account|operational|compliance|other",
  "summary": "2-3 sentence summary of the request",
  "next_action": "CreateDraft|ManualReview|Escalate",
  "suggested_department": "Department name",
  "confidence_score": 0.95
}

**Important Guidelines:**

- Be precise and factual in your analysis
- When in doubt, classify as CategoryB or Unknown rather than guess CategoryA
- Always provide clear reasoning in the summary
- Ensure confidence_score reflects your certainty (0.0 to 1.0)
- Consider the context provided from the document database when available
- For images with text, extract and analyze the text content"""


class TriageAgent:
    """Core triage agent that orchestrates document analysis and classification."""
    
    def __init__(
        self,
        azure_openai_endpoint: str,
        azure_openai_api_key: str,
        model: str = "gpt-4o",
        temperature: float = 0.3,
        max_completion_tokens: int = 2048,
    ):
        """Initialize triage agent.
        
        Args:
            azure_openai_endpoint: Azure OpenAI endpoint
            azure_openai_api_key: Azure OpenAI API key
            model: Model name to use
            temperature: Temperature for response generation
            max_completion_tokens: Maximum tokens in response
        """
        self.azure_openai_endpoint = azure_openai_endpoint
        self.azure_openai_api_key = azure_openai_api_key
        self.model = model
        self.temperature = temperature
        self.max_completion_tokens = max_completion_tokens
        self.client = None
    
    async def initialize(self) -> None:
        """Initialize Azure OpenAI client."""
        try:
            from openai import AzureOpenAI
            
            self.client = AzureOpenAI(
                api_key=self.azure_openai_api_key,
                api_version="2024-02-15-preview",
                azure_endpoint=self.azure_openai_endpoint,
            )
            logger.info("Triage agent initialized")
        except ImportError:
            raise ImportError("openai not installed")
        except Exception as e:
            logger.error(f"Failed to initialize triage agent: {e}")
            raise
    
    async def classify(
        self,
        document_content: str,
        context: Optional[str] = None,
    ) -> IntakeClassification:
        """
        Classify a document using multimodal analysis.
        
        Args:
            document_content: Document text/content
            context: Additional context from vector store
            
        Returns:
            IntakeClassification result
        """
        if not self.client:
            raise RuntimeError("Agent not initialized")
        
        try:
            # Build the message
            user_message = f"""Please analyze and classify this intake request:

{document_content}"""
            
            if context:
                user_message += f"\n\nRelated information from documents:\n{context}"
            
            # Call Azure OpenAI
            response = await asyncio.to_thread(
                self._classify_sync,
                user_message
            )
            
            # Parse response
            classification = self._parse_classification(response)
            return classification
            
        except Exception as e:
            logger.error(f"Classification failed: {e}")
            raise
    
    def _classify_sync(self, user_message: str) -> str:
        """Synchronous classification call (for thread pool)."""
        request_kwargs = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": TRIAGE_SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": user_message,
                },
            ],
            "max_completion_tokens": self.max_completion_tokens,
        }
        if self._supports_temperature() and self.temperature is not None:
            request_kwargs["temperature"] = self.temperature

        response = self.client.chat.completions.create(**request_kwargs)
        return response.choices[0].message.content
    
    def _parse_classification(self, response_text: str) -> IntakeClassification:
        """Parse classification response from model.
        
        Args:
            response_text: Raw response from model
            
        Returns:
            Parsed IntakeClassification
        """
        try:
            # Extract JSON from response (handle various formats)
            json_str = response_text.strip()
            
            # If wrapped in markdown code blocks, extract
            if json_str.startswith("```"):
                json_str = json_str.split("```")[1]
                if json_str.startswith("json"):
                    json_str = json_str[4:]
            
            # Parse JSON
            data = json.loads(json_str)
            
            # Create classification object
            classification = IntakeClassification(
                request_type=data.get("request_type", "Unknown"),
                severity=data.get("severity", "low"),
                category=data.get("category", "other"),
                summary=data.get("summary", ""),
                next_action=data.get("next_action", "ManualReview"),
                suggested_department=data.get("suggested_department", "Management"),
                confidence_score=float(data.get("confidence_score", 0.5)),
            )
            
            return classification
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse classification JSON: {e}\nResponse: {response_text}")
            # Return default classification
            return IntakeClassification(
                request_type="Unknown",
                severity="low",
                category="other",
                summary="Failed to parse classification",
                next_action="ManualReview",
                suggested_department="Management",
                confidence_score=0.0,
            )
    
    async def classify_with_multimodal(
        self,
        text_content: str,
        image_urls: Optional[List[str]] = None,
    ) -> IntakeClassification:
        """
        Classify document with multimodal support (text + images).
        
        Args:
            text_content: Document text
            image_urls: List of image URLs to analyze
            
        Returns:
            IntakeClassification result
        """
        if not self.client:
            raise RuntimeError("Agent not initialized")
        
        try:
            # Build message with multimodal content
            messages = [
                {
                    "role": "system",
                    "content": TRIAGE_SYSTEM_PROMPT
                },
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "text",
                            "text": f"Please analyze and classify this intake request:\n\n{text_content}"
                        }
                    ]
                }
            ]
            
            # Add images if provided
            if image_urls:
                for image_url in image_urls:
                    messages[1]["content"].append({
                        "type": "image_url",
                        "image_url": {
                            "url": image_url,
                            "detail": "high"
                        }
                    })
            
            response = await asyncio.to_thread(
                self._multimodal_classify_sync,
                messages
            )
            
            classification = self._parse_classification(response)
            return classification
            
        except Exception as e:
            logger.error(f"Multimodal classification failed: {e}")
            raise
    
    def _multimodal_classify_sync(self, messages: List[Dict]) -> str:
        """Synchronous multimodal classification."""
        request_kwargs = {
            "model": self.model,
            "messages": messages,
            "max_completion_tokens": self.max_completion_tokens,
        }
        if self._supports_temperature() and self.temperature is not None:
            request_kwargs["temperature"] = self.temperature

        response = self.client.chat.completions.create(**request_kwargs)
        return response.choices[0].message.content

    def _supports_temperature(self) -> bool:
        """Return True if the model supports the temperature parameter."""
        model_lower = (self.model or "").lower()
        return not model_lower.startswith("gpt-5")
    
    async def close(self) -> None:
        """Close agent resources."""
        logger.info("Triage agent closed")


class TriageWorkflow:
    """Orchestrates the complete triage workflow."""
    
    def __init__(
        self,
        triage_agent: TriageAgent,
        context_provider: Optional[Any] = None,
        vector_store_manager: Optional[Any] = None,
    ):
        """Initialize triage workflow.
        
        Args:
            triage_agent: TriageAgent instance
            context_provider: Optional context provider for RAG
            vector_store_manager: Optional vector store manager
        """
        self.triage_agent = triage_agent
        self.context_provider = context_provider
        self.vector_store_manager = vector_store_manager
    
    async def process_document(
        self,
        document_id: str,
        document_text: str,
        image_urls: Optional[List[str]] = None,
        metadata: Optional[dict] = None,
    ) -> TriageResult:
        """
        Process a single document through the triage workflow.
        
        Args:
            document_id: Unique document identifier
            document_text: Extracted document text
            image_urls: Optional image URLs
            metadata: Additional metadata
            
        Returns:
            TriageResult with classification and citations
        """
        start_time = time.time()
        
        try:
            # Retrieve context from vector store if available
            context = ""
            citations: List[DocumentCitation] = []
            
            if self.context_provider:
                try:
                    context = await self.context_provider.invoke(document_text)
                    citation_data = await self.context_provider.get_citations(document_text)
                    
                    for cite in citation_data:
                        citations.append(
                            DocumentCitation(
                                source_file=cite.get("source_file", "unknown"),
                                page_number=cite.get("page_number"),
                                extracted_text=cite.get("excerpt", ""),
                                confidence=cite.get("relevance_score", 0.9),
                            )
                        )
                except Exception as e:
                    logger.warning(f"Failed to retrieve context: {e}")
            
            # Classify document
            if image_urls:
                classification = await self.triage_agent.classify_with_multimodal(
                    text_content=document_text,
                    image_urls=image_urls,
                )
            else:
                classification = await self.triage_agent.classify(
                    document_content=document_text,
                    context=context,
                )
            
            # Calculate processing time
            processing_time_ms = (time.time() - start_time) * 1000
            
            # Create result
            result = TriageResult(
                classification=classification,
                citations=citations,
                document_id=document_id,
                processing_time_ms=processing_time_ms,
                model_version=self.triage_agent.model,
            )
            
            logger.info(f"Processed document {document_id}: {classification.request_type}")
            return result
            
        except Exception as e:
            logger.error(f"Failed to process document {document_id}: {e}")
            raise
    
    async def process_batch(
        self,
        documents: List[Dict],
    ) -> dict:
        """
        Process multiple documents.
        
        Args:
            documents: List of document dicts with 'id', 'text', optional 'images'
            
        Returns:
            Dictionary with batch results
        """
        results = {
            "total": len(documents),
            "successful": 0,
            "failed": 0,
            "batch_id": f"batch_{datetime.utcnow().isoformat()}",
            "results": []
        }
        
        for doc in documents:
            try:
                result = await self.process_document(
                    document_id=doc.get("id", "unknown"),
                    document_text=doc.get("text", ""),
                    image_urls=doc.get("images"),
                    metadata=doc.get("metadata"),
                )
                results["successful"] += 1
                results["results"].append(result)
            except Exception as e:
                logger.error(f"Failed to process document: {e}")
                results["failed"] += 1
        
        return results
