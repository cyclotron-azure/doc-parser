"""Configuration Settings for Operations Intake Agent"""

from typing import Optional
from functools import lru_cache
from dotenv import load_dotenv
from pathlib import Path
import os

# Load environment variables from .env file
_BASE_DIR = Path(__file__).resolve().parents[1]
load_dotenv(_BASE_DIR / ".env")


class Settings:
    """Application configuration settings loaded from environment variables."""
    
    # ========================================================================
    # Azure AI Foundry Configuration
    # ========================================================================
    
    @property
    def azure_project_endpoint(self) -> str:
        """Azure AI Project endpoint URL."""
        endpoint = os.getenv("AZURE_PROJECT_ENDPOINT")
        if not endpoint:
            raise ValueError("AZURE_PROJECT_ENDPOINT environment variable not set")
        return endpoint
    
    @property
    def azure_openai_endpoint(self) -> str:
        """Azure OpenAI endpoint URL."""
        endpoint = os.getenv("AZURE_OPENAI_ENDPOINT")
        if not endpoint:
            raise ValueError("AZURE_OPENAI_ENDPOINT environment variable not set")
        return endpoint
    
    @property
    def azure_openai_api_key(self) -> str:
        """Azure OpenAI API key."""
        key = os.getenv("AZURE_OPENAI_API_KEY")
        if not key:
            raise ValueError("AZURE_OPENAI_API_KEY environment variable not set")
        return key
    
    @property
    def azure_openai_model(self) -> str:
        """Azure OpenAI model deployment name."""
        return os.getenv("AZURE_OPENAI_MODEL", "gpt-4o")
    
    @property
    def azure_auth_method(self) -> str:
        """Azure authentication method: cli, managed_identity, or environment."""
        return os.getenv("AZURE_AUTH_METHOD", "cli")
    
    # ========================================================================
    # Vector Database Configuration
    # ========================================================================
    
    @property
    def use_faiss(self) -> bool:
        """Use FAISS instead of Qdrant for vector storage."""
        return os.getenv("USE_FAISS", "false").lower() == "true"
    
    @property
    def qdrant_host(self) -> str:
        """Qdrant server hostname."""
        return os.getenv("QDRANT_HOST", "localhost")
    
    @property
    def qdrant_port(self) -> int:
        """Qdrant server port."""
        return int(os.getenv("QDRANT_PORT", "6333"))
    
    @property
    def qdrant_url(self) -> Optional[str]:
        """Override Qdrant URL (takes precedence over host/port)."""
        return os.getenv("QDRANT_URL")
    
    @property
    def qdrant_api_key(self) -> Optional[str]:
        """Qdrant API key (for cloud deployments)."""
        key = os.getenv("QDRANT_API_KEY", "")
        return key if key else None
    
    @property
    def faiss_index_path(self) -> str:
        """Path to FAISS index file."""
        return os.getenv("FAISS_INDEX_PATH", "./data/faiss_index.bin")
    
    # ========================================================================
    # Document Processing Configuration
    # ========================================================================
    
    @property
    def documents_dir(self) -> str:
        """Directory for sample documents and uploads."""
        return os.getenv("DOCUMENTS_DIR", "./sample_docs")
    
    @property
    def embeddings_batch_size(self) -> int:
        """Batch size for generating embeddings."""
        return int(os.getenv("EMBEDDINGS_BATCH_SIZE", "10"))
    
    @property
    def max_document_size_mb(self) -> int:
        """Maximum document size in MB."""
        return int(os.getenv("MAX_DOCUMENT_SIZE_MB", "50"))
    
    # ========================================================================
    # Triage Agent Configuration
    # ========================================================================
    
    @property
    def agent_model(self) -> str:
        """LLM model for the agent."""
        return os.getenv("AGENT_MODEL", "gpt-4o")
    
    @property
    def agent_temperature(self) -> float:
        """Agent temperature for response generation."""
        return float(os.getenv("AGENT_TEMPERATURE", "0.3"))
    
    @property
    def agent_max_tokens(self) -> int:
        """Maximum tokens for agent response."""
        return int(os.getenv("AGENT_MAX_TOKENS", "2048"))
    
    @property
    def intake_categories(self) -> list[str]:
        """Valid intake categories for classification."""
        categories = os.getenv("INTAKE_CATEGORIES", "CategoryA,CategoryB,Unknown")
        return [cat.strip() for cat in categories.split(",")]
    
    @property
    def severity_levels(self) -> list[str]:
        """Valid severity levels."""
        levels = os.getenv("SEVERITY_LEVELS", "high,medium,low")
        return [level.strip() for level in levels.split(",")]
    
    # ========================================================================
    # Webhook Configuration
    # ========================================================================
    
    @property
    def webhook_endpoint(self) -> Optional[str]:
        """Webhook endpoint for triage results."""
        return os.getenv("WEBHOOK_ENDPOINT")
    
    @property
    def webhook_api_key(self) -> Optional[str]:
        """API key for webhook authentication."""
        return os.getenv("WEBHOOK_API_KEY")
    
    # ========================================================================
    # Logging & Monitoring
    # ========================================================================
    
    @property
    def log_level(self) -> str:
        """Logging level: DEBUG, INFO, WARNING, ERROR, CRITICAL."""
        return os.getenv("LOG_LEVEL", "INFO")
    
    @property
    def log_format(self) -> str:
        """Log format: json or text."""
        return os.getenv("LOG_FORMAT", "text")
    
    @property
    def application_insights_connection(self) -> Optional[str]:
        """Application Insights connection string."""
        return os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Get singleton Settings instance."""
    return Settings()
