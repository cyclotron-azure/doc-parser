"""Unit and Integration Tests for Operations Intake Agent"""

import asyncio
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.models import (
    IntakeClassification,
    DocumentCitation,
    TriageResult,
    TriageEvent,
)
from src.vector_store import (
    EmbeddingResult,
    SearchResult,
    FAISSVectorStore,
)


class TestModels:
    """Test data models."""
    
    def test_intake_classification_creation(self):
        """Test creating an IntakeClassification."""
        classification = IntakeClassification(
            request_type="CategoryA",
            severity="high",
            category="technical",
            summary="System downtime",
            next_action="CreateDraft",
            suggested_department="Technical Support",
            confidence_score=0.95,
        )
        
        assert classification.request_type == "CategoryA"
        assert classification.severity == "high"
        assert classification.confidence_score == 0.95
    
    def test_document_citation_creation(self):
        """Test creating a DocumentCitation."""
        citation = DocumentCitation(
            source_file="report_001.pdf",
            page_number=3,
            section_header="Maintenance",
            extracted_text="Equipment needs replacement",
            confidence=0.92,
        )
        
        assert citation.source_file == "report_001.pdf"
        assert citation.page_number == 3
        assert citation.confidence == 0.92
    
    def test_triage_result_creation(self):
        """Test creating a TriageResult."""
        classification = IntakeClassification(
            request_type="CategoryA",
            severity="high",
            category="technical",
            summary="System issue",
            next_action="CreateDraft",
            suggested_department="Technical",
            confidence_score=0.90,
        )
        
        result = TriageResult(
            classification=classification,
            document_id="doc_123",
            processing_time_ms=1250.5,
        )
        
        assert result.document_id == "doc_123"
        assert result.processing_time_ms == 1250.5
        assert len(result.citations) == 0
    
    def test_triage_event_creation(self):
        """Test creating a TriageEvent."""
        classification = IntakeClassification(
            request_type="CategoryB",
            severity="low",
            category="informational",
            summary="Status report",
            next_action="ManualReview",
            suggested_department="Management",
            confidence_score=0.85,
        )
        
        result = TriageResult(
            classification=classification,
            document_id="doc_456",
            processing_time_ms=800.0,
        )
        
        event = TriageEvent(
            triage_result=result,
            status="success",
            correlation_id="req_789",
        )
        
        assert event.status == "success"
        assert event.correlation_id == "req_789"


class TestVectorStore:
    """Test vector store implementations."""
    
    @pytest.mark.asyncio
    async def test_faiss_vector_store_initialization(self):
        """Test FAISS store initialization."""
        store = FAISSVectorStore(index_path="/tmp/test_index.bin")
        await store.initialize()
        assert store.store is None  # Index is lazy-loaded
    
    @pytest.mark.asyncio
    async def test_embedding_result_creation(self):
        """Test creating an EmbeddingResult."""
        result = EmbeddingResult(
            text_chunk="Sample text",
            embedding=[0.1, 0.2, 0.3],
            document_id="doc_123",
            metadata={"source": "pdf"},
        )
        
        assert result.text_chunk == "Sample text"
        assert len(result.embedding) == 3
        assert result.document_id == "doc_123"


class TestClassificationValidation:
    """Test classification validation."""
    
    def test_confidence_score_validation(self):
        """Test that confidence scores are validated."""
        # Valid score
        classification = IntakeClassification(
            request_type="CategoryA",
            severity="high",
            category="technical",
            summary="Issue",
            next_action="CreateDraft",
            suggested_department="Support",
            confidence_score=0.85,
        )
        assert classification.confidence_score == 0.85
        
        # Test boundary values
        classification2 = IntakeClassification(
            request_type="CategoryA",
            severity="high",
            category="technical",
            summary="Issue",
            next_action="CreateDraft",
            suggested_department="Support",
            confidence_score=0.0,
        )
        assert classification2.confidence_score == 0.0
        
        classification3 = IntakeClassification(
            request_type="CategoryA",
            severity="high",
            category="technical",
            summary="Issue",
            next_action="CreateDraft",
            suggested_department="Support",
            confidence_score=1.0,
        )
        assert classification3.confidence_score == 1.0


class TestModelSerialization:
    """Test model serialization to JSON."""
    
    def test_triage_event_serialization(self):
        """Test TriageEvent can be serialized to JSON."""
        classification = IntakeClassification(
            request_type="CategoryA",
            severity="high",
            category="technical",
            summary="Issue",
            next_action="CreateDraft",
            suggested_department="Support",
        )
        
        result = TriageResult(
            classification=classification,
            document_id="doc_123",
            processing_time_ms=500.0,
        )
        
        event = TriageEvent(triage_result=result)
        
        # Convert to JSON
        json_str = event.model_dump_json()
        assert isinstance(json_str, str)
        assert "doc_123" in json_str
        assert "CategoryA" in json_str


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
