"""Vector Database Manager - Support for Qdrant and FAISS"""

import asyncio
import logging
import os
from abc import ABC, abstractmethod
from typing import Any, List, Optional, Tuple, Dict
import numpy as np
from dataclasses import dataclass
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class EmbeddingResult:
    """Result of embedding generation."""
    text_chunk: str
    embedding: List[float]
    metadata: Dict[str, Any]
    document_id: str


@dataclass
class SearchResult:
    """Single search result with similarity score."""
    text: str
    similarity_score: float
    metadata: Dict[str, Any]
    document_id: str


class VectorStoreBase(ABC):
    """Abstract base class for vector store implementations."""
    
    @abstractmethod
    async def initialize(self) -> None:
        """Initialize the vector store connection."""
        pass
    
    @abstractmethod
    async def add_documents(self, documents: List[EmbeddingResult]) -> None:
        """Add documents with embeddings to the store."""
        pass
    
    @abstractmethod
    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5
    ) -> List[SearchResult]:
        """Search for similar documents."""
        pass
    
    @abstractmethod
    async def delete_collection(self, collection_name: str) -> None:
        """Delete a collection."""
        pass
    
    @abstractmethod
    async def close(self) -> None:
        """Close the vector store connection."""
        pass


class QdrantVectorStore(VectorStoreBase):
    """Qdrant-based vector store implementation."""
    
    def __init__(
        self,
        collection_name: str = "intake_documents",
        host: str = "localhost",
        port: int = 6333,
        url: Optional[str] = None,
        api_key: Optional[str] = None,
    ):
        """Initialize Qdrant vector store.
        
        Args:
            collection_name: Name of the collection
            host: Qdrant server host
            port: Qdrant server port
            url: Override URL (precedence over host/port)
            api_key: API key for authentication
        """
        self.collection_name = collection_name
        self.host = host
        self.port = port
        self.url = url
        self.api_key = api_key
        self.client = None
        self._vector_size = None
    
    async def initialize(self) -> None:
        """Initialize Qdrant client."""
        try:
            from qdrant_client import QdrantClient
            from qdrant_client.models import Distance, VectorParams
            
            # Determine connection method
            if self.url:
                self.client = QdrantClient(
                    url=self.url,
                    api_key=self.api_key
                )
            else:
                self.client = QdrantClient(
                    host=self.host,
                    port=self.port
                )
            
            # Check if collection exists
            collections = await asyncio.to_thread(
                self.client.get_collections
            )
            collection_names = [c.name for c in collections.collections]
            
            if self.collection_name not in collection_names:
                logger.info(f"Creating collection '{self.collection_name}'")
                # Will be created when first documents are added
            
            logger.info("Qdrant vector store initialized")
        except ImportError:
            raise ImportError("qdrant-client not installed. Install with: pip install qdrant-client")
        except Exception as e:
            logger.error(f"Failed to initialize Qdrant: {e}")
            raise
    
    async def add_documents(self, documents: List[EmbeddingResult]) -> None:
        """Add documents with embeddings to Qdrant."""
        try:
            from qdrant_client.models import Distance, VectorParams, PointStruct
            
            if not self.client:
                raise RuntimeError("Qdrant client not initialized")
            
            if not documents:
                logger.warning("No documents to add")
                return
            
            # Determine vector size from first document
            vector_size = len(documents[0].embedding)
            
            # Create collection if needed
            collections = await asyncio.to_thread(
                self.client.get_collections
            )
            collection_names = [c.name for c in collections.collections]
            
            if self.collection_name not in collection_names:
                await asyncio.to_thread(
                    self.client.create_collection,
                    collection_name=self.collection_name,
                    vectors_config=VectorParams(
                        size=vector_size,
                        distance=Distance.COSINE
                    ),
                )
                logger.info(f"Created collection '{self.collection_name}'")
            
            # Prepare points
            points = [
                PointStruct(
                    id=hash(doc.document_id + doc.text_chunk) % (2**31),
                    vector=doc.embedding,
                    payload={
                        "text": doc.text_chunk,
                        "document_id": doc.document_id,
                        "metadata": doc.metadata,
                        "timestamp": datetime.utcnow().isoformat(),
                    }
                )
                for doc in documents
            ]
            
            # Add points
            await asyncio.to_thread(
                self.client.upsert,
                collection_name=self.collection_name,
                points=points,
            )
            
            logger.info(f"Added {len(documents)} documents to Qdrant")
        except Exception as e:
            logger.error(f"Failed to add documents to Qdrant: {e}")
            raise
    
    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5
    ) -> List[SearchResult]:
        """Search Qdrant for similar documents."""
        try:
            if not self.client:
                raise RuntimeError("Qdrant client not initialized")
            
            results = await asyncio.to_thread(
                self.client.search,
                collection_name=self.collection_name,
                query_vector=query_embedding,
                limit=top_k,
            )
            
            search_results = []
            for result in results:
                search_results.append(
                    SearchResult(
                        text=result.payload.get("text", ""),
                        similarity_score=result.score,
                        metadata=result.payload.get("metadata", {}),
                        document_id=result.payload.get("document_id", ""),
                    )
                )
            
            return search_results
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []
    
    async def delete_collection(self, collection_name: str) -> None:
        """Delete a collection."""
        try:
            if self.client:
                await asyncio.to_thread(
                    self.client.delete_collection,
                    collection_name=collection_name
                )
                logger.info(f"Deleted collection '{collection_name}'")
        except Exception as e:
            logger.error(f"Failed to delete collection: {e}")
    
    async def close(self) -> None:
        """Close Qdrant connection."""
        if self.client:
            self.client.close()
            logger.info("Qdrant connection closed")


class FAISSVectorStore(VectorStoreBase):
    """FAISS-based vector store implementation for local development."""
    
    def __init__(self, index_path: str = "./data/faiss_index.bin"):
        """Initialize FAISS vector store.
        
        Args:
            index_path: Path to store/load FAISS index
        """
        self.index_path = index_path
        self.index = None
        self.documents_store: List[Dict[str, Any]] = []
        self._vector_size = None
    
    async def initialize(self) -> None:
        """Initialize FAISS index."""
        try:
            import faiss
            logger.info(f"FAISS vector store initialized (path: {self.index_path})")
        except ImportError:
            raise ImportError("faiss-cpu not installed. Install with: pip install faiss-cpu")
    
    async def add_documents(self, documents: List[EmbeddingResult]) -> None:
        """Add documents to FAISS index."""
        try:
            import faiss
            
            if not documents:
                logger.warning("No documents to add")
                return
            
            # Convert embeddings to numpy array
            embeddings = np.array([doc.embedding for doc in documents], dtype=np.float32)
            
            # Initialize index if needed
            if self.index is None:
                self._vector_size = embeddings.shape[1]
                self.index = faiss.IndexFlatL2(self._vector_size)
            
            # Add to index
            self.index.add(embeddings)
            
            # Store document metadata
            for doc in documents:
                self.documents_store.append({
                    "text": doc.text_chunk,
                    "document_id": doc.document_id,
                    "metadata": doc.metadata,
                    "timestamp": datetime.utcnow().isoformat(),
                })
            
            logger.info(f"Added {len(documents)} documents to FAISS")
        except Exception as e:
            logger.error(f"Failed to add documents to FAISS: {e}")
            raise
    
    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5
    ) -> List[SearchResult]:
        """Search FAISS index for similar documents."""
        try:
            if self.index is None:
                logger.warning("FAISS index not initialized")
                return []
            
            query_vector = np.array([query_embedding], dtype=np.float32)
            distances, indices = self.index.search(query_vector, top_k)
            
            search_results = []
            for i, idx in enumerate(indices[0]):
                if idx < len(self.documents_store):
                    doc = self.documents_store[idx]
                    # Convert L2 distance to similarity (lower distance = higher similarity)
                    similarity = 1.0 / (1.0 + distances[0][i])
                    search_results.append(
                        SearchResult(
                            text=doc["text"],
                            similarity_score=similarity,
                            metadata=doc["metadata"],
                            document_id=doc["document_id"],
                        )
                    )
            
            return search_results
        except Exception as e:
            logger.error(f"Search failed: {e}")
            return []
    
    async def delete_collection(self, collection_name: str) -> None:
        """Delete collection (reset FAISS)."""
        self.index = None
        self.documents_store = []
        logger.info("FAISS collection cleared")
    
    async def close(self) -> None:
        """Close and save FAISS index."""
        if self.index is not None:
            import faiss
            index_dir = os.path.dirname(self.index_path)
            if index_dir:
                os.makedirs(index_dir, exist_ok=True)
            faiss.write_index(self.index, self.index_path)
            logger.info(f"FAISS index saved to {self.index_path}")


class VectorStoreManager:
    """Manager for vector store operations with embedding generation."""
    
    def __init__(
        self,
        use_faiss: bool = False,
        qdrant_host: str = "localhost",
        qdrant_port: int = 6333,
        qdrant_url: Optional[str] = None,
        qdrant_api_key: Optional[str] = None,
        faiss_index_path: str = "./data/faiss_index.bin",
    ):
        """Initialize Vector Store Manager.
        
        Args:
            use_faiss: Use FAISS instead of Qdrant
            qdrant_host: Qdrant host
            qdrant_port: Qdrant port
            qdrant_url: Override Qdrant URL
            qdrant_api_key: Qdrant API key
            faiss_index_path: FAISS index file path
        """
        if use_faiss:
            self.store = FAISSVectorStore(faiss_index_path)
        else:
            self.store = QdrantVectorStore(
                host=qdrant_host,
                port=qdrant_port,
                url=qdrant_url,
                api_key=qdrant_api_key,
            )
    
    async def initialize(self) -> None:
        """Initialize the vector store."""
        await self.store.initialize()
    
    async def add_documents(self, documents: List[EmbeddingResult]) -> None:
        """Add documents to the vector store."""
        await self.store.add_documents(documents)
    
    async def search(
        self,
        query_embedding: List[float],
        top_k: int = 5
    ) -> List[SearchResult]:
        """Search for similar documents."""
        return await self.store.search(query_embedding, top_k)
    
    async def close(self) -> None:
        """Close the vector store."""
        await self.store.close()
