"""Operations Intake & Triage Agent - Main Package"""

__version__ = "0.1.0"
__author__ = "Operations Team"

# Models
from .models import (
    IntakeClassification,
    DocumentCitation,
    TriageResult,
    TriageEvent,
    BatchTriageResult,
)

# Agent and Workflow
from .agent import (
    TriageAgent,
    TriageWorkflow,
)

# Document Processing
from .document_processor import (
    DocumentProcessor,
    EmbeddingGenerator,
    DocumentIndexer,
)

# Vector Storage
from .vector_store import (
    VectorStoreManager,
    EmbeddingResult,
    SearchResult,
)

# Context Provider
from .context_provider import (
    CustomVectorStoreContextProvider,
    create_agent_with_context,
)

# Webhooks
from .webhooks import (
    WebhookPublisher,
    WebhookEventBuilder,
    EventHandler,
    CRMWebhookAdapter,
    TicketingWebhookAdapter,
    WorkflowWebhookAdapter,
)

__all__ = [
    # Models
    "IntakeClassification",
    "DocumentCitation",
    "TriageResult",
    "TriageEvent",
    "BatchTriageResult",
    
    # Agent and Workflow
    "TriageAgent",
    "TriageWorkflow",
    
    # Document Processing
    "DocumentProcessor",
    "EmbeddingGenerator",
    "DocumentIndexer",
    
    # Vector Storage
    "VectorStoreManager",
    "EmbeddingResult",
    "SearchResult",
    
    # Context Provider
    "CustomVectorStoreContextProvider",
    "create_agent_with_context",
    
    # Webhooks
    "WebhookPublisher",
    "WebhookEventBuilder",
    "EventHandler",
    "CRMWebhookAdapter",
    "TicketingWebhookAdapter",
    "WorkflowWebhookAdapter",
]
