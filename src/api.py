"""FastAPI app for document upload and triage."""

from typing import Optional, List

from fastapi import FastAPI, File, UploadFile, HTTPException
from pydantic import BaseModel

from config import get_settings
from src import TriageAgent, TriageWorkflow, DocumentProcessor

app = FastAPI(title="Operations Intake API")


class CitationResponse(BaseModel):
    source_file: str
    page_number: Optional[int] = None
    extracted_text: str
    confidence: float


class TriageResponse(BaseModel):
    document_id: str
    classification_type: str
    severity: str
    category: str
    summary: str
    suggested_department: str
    next_action: str
    confidence: float
    processing_time_ms: float
    citations: List[CitationResponse]


@app.on_event("startup")
async def startup() -> None:
    settings = get_settings()
    agent = TriageAgent(
        azure_openai_endpoint=settings.azure_openai_endpoint,
        azure_openai_api_key=settings.azure_openai_api_key,
        model=settings.agent_model,
        temperature=settings.agent_temperature,
        max_completion_tokens=settings.agent_max_tokens,
    )
    await agent.initialize()

    app.state.settings = settings
    app.state.agent = agent
    app.state.workflow = TriageWorkflow(triage_agent=agent)
    app.state.processor = DocumentProcessor()


@app.on_event("shutdown")
async def shutdown() -> None:
    agent = getattr(app.state, "agent", None)
    if agent:
        await agent.close()


@app.get("/health")
async def health_check() -> dict:
    return {"status": "ok"}


@app.post("/api/v1/triage/file", response_model=TriageResponse)
async def triage_file(file: UploadFile = File(...)) -> TriageResponse:
    workflow = getattr(app.state, "workflow", None)
    processor = getattr(app.state, "processor", None)
    settings = getattr(app.state, "settings", None)

    if not workflow or not processor or not settings:
        raise HTTPException(status_code=503, detail="Service not ready")

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Empty upload")

    max_bytes = settings.max_document_size_mb * 1024 * 1024
    if len(file_bytes) > max_bytes:
        raise HTTPException(status_code=413, detail="File too large")

    file_name = file.filename or "uploaded_document.txt"

    try:
        document_id, chunks, image_urls = await processor.process_document(
            document_bytes=file_bytes,
            document_name=file_name,
        )
    except ValueError as exc:
        raise HTTPException(status_code=415, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    # If no text but we have images, use multimodal classification
    if not chunks and image_urls:
        try:
            result = await workflow.triage_agent.classify_with_multimodal(
                text_content=f"This is an image-based document: {file_name}",
                image_urls=image_urls,
            )
            # Create a minimal TriageResult
            from src import TriageResult
            result = TriageResult(
                classification=result,
                citations=[],
                document_id=document_id,
                processing_time_ms=0,
                model_version=workflow.triage_agent.model,
            )
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
    elif chunks:
        document_text = "\n\n".join(chunks)
        try:
            result = await workflow.process_document(
                document_id=document_id,
                document_text=document_text,
                image_urls=image_urls if image_urls else None,
            )
        except Exception as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc
    else:
        raise HTTPException(status_code=422, detail="No text or images extracted from document")

    return TriageResponse(
        document_id=result.document_id,
        classification_type=result.classification.request_type,
        severity=result.classification.severity,
        category=result.classification.category,
        summary=result.classification.summary,
        suggested_department=result.classification.suggested_department,
        next_action=result.classification.next_action,
        confidence=result.classification.confidence_score,
        processing_time_ms=result.processing_time_ms,
        citations=[
            CitationResponse(
                source_file=cite.source_file,
                page_number=cite.page_number,
                extracted_text=cite.extracted_text,
                confidence=cite.confidence,
            )
            for cite in result.citations
        ],
    )
