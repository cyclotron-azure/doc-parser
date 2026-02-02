"""Classification models and data structures for Operations Intake Agent"""

from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum


class IntakeCategoryEnum(str, Enum):
    """Valid intake request categories."""
    CATEGORY_A = "CategoryA"  # Actionable issue
    CATEGORY_B = "CategoryB"  # Informational/statement
    UNKNOWN = "Unknown"  # Requires manual review


class SeverityEnum(str, Enum):
    """Severity levels for intake requests."""
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class DocumentCitation(BaseModel):
    """Citation reference to specific document location."""
    
    source_file: str = Field(..., description="Name of the source document file")
    page_number: Optional[int] = Field(None, description="Page number if applicable")
    section_header: Optional[str] = Field(None, description="Section header or context")
    extracted_text: str = Field(..., description="Extracted relevant text snippet")
    confidence: float = Field(
        default=0.95,
        ge=0.0,
        le=1.0,
        description="Confidence score for the citation (0-1)"
    )


class IntakeClassification(BaseModel):
    """Classification result for an intake document."""
    
    request_type: str = Field(
        ...,
        description="Type of request: CategoryA (actionable), CategoryB (informational), or Unknown"
    )
    severity: str = Field(
        ...,
        description="Severity level: high, medium, or low"
    )
    category: str = Field(
        ...,
        description="Business category (technical, billing, account, operational, other)"
    )
    summary: str = Field(
        ...,
        description="Concise summary of the intake request (2-3 sentences)"
    )
    next_action: str = Field(
        ...,
        description="Recommended next action: CreateDraft, ManualReview, or Escalate"
    )
    suggested_department: str = Field(
        ...,
        description="Department or team that should handle this request"
    )
    confidence_score: float = Field(
        default=0.85,
        ge=0.0,
        le=1.0,
        description="Overall confidence in the classification (0-1)"
    )


class TriageResult(BaseModel):
    """Complete triage result with classification and supporting evidence."""
    
    classification: IntakeClassification = Field(..., description="The classification result")
    citations: List[DocumentCitation] = Field(
        default_factory=list,
        description="Citations supporting the classification"
    )
    document_id: str = Field(..., description="Identifier for the processed document")
    processing_timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="When the document was processed"
    )
    processing_time_ms: float = Field(
        ...,
        description="Time taken to process and classify the document in milliseconds"
    )
    model_version: str = Field(
        default="gpt-4o",
        description="Model used for classification"
    )


class TriageEvent(BaseModel):
    """Event payload for webhook posting to downstream systems."""
    
    event_type: str = Field(
        default="intake.triage.complete",
        description="Type of event"
    )
    triage_result: TriageResult = Field(..., description="The triage result")
    status: str = Field(
        default="success",
        description="Status: success, failed, or requires_manual_review"
    )
    event_timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="When the event was generated"
    )
    correlation_id: Optional[str] = Field(
        None,
        description="Correlation ID for tracking across systems"
    )
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class BatchTriageResult(BaseModel):
    """Result for batch document processing."""
    
    total_documents: int = Field(..., description="Total documents processed")
    successful: int = Field(..., description="Successfully classified documents")
    failed: int = Field(..., description="Documents that failed processing")
    results: List[TriageResult] = Field(..., description="Individual triage results")
    batch_id: str = Field(..., description="Batch identifier")
    started_at: datetime = Field(..., description="When batch processing started")
    completed_at: datetime = Field(..., description="When batch processing completed")
