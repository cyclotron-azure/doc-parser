"""Document Processing Module - PDF Handling and Embedding Generation"""

import asyncio
import logging
from pathlib import Path
from typing import List, Optional, Tuple, BinaryIO
import io
import base64

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Handles document loading, chunking, and preparation for vector storage."""
    
    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 100,
    ):
        """Initialize document processor.
        
        Args:
            chunk_size: Size of text chunks in characters
            chunk_overlap: Number of overlapping characters between chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
    
    async def load_pdf(
        self,
        file_path: Optional[str] = None,
        file_bytes: Optional[bytes] = None,
        document_name: Optional[str] = None,
    ) -> Tuple[str, List[str], List[str]]:
        """
        Load and extract text and images from PDF file.
        
        Args:
            file_path: Path to PDF file
            file_bytes: PDF file as bytes
            document_name: Name of the document
            
        Returns:
            Tuple of (document_id, list of text chunks, list of image data URLs)
        """
        try:
            import PyPDF2
            
            if file_path:
                document_id = Path(file_path).stem
                with open(file_path, 'rb') as f:
                    pdf_bytes = f.read()
            elif file_bytes:
                document_id = Path(document_name).stem if document_name else "pdf_document"
                pdf_bytes = file_bytes
            else:
                raise ValueError("Either file_path or file_bytes must be provided")
            
            # Extract text from PDF
            pdf_reader = PyPDF2.PdfReader(io.BytesIO(pdf_bytes))
            full_text = ""
            
            for page_num, page in enumerate(pdf_reader.pages):
                try:
                    text = page.extract_text()
                    if text:
                        full_text += f"\n[Page {page_num + 1}]\n{text}"
                except Exception as e:
                    logger.warning(f"Failed to extract text from page {page_num}: {e}")
            
            # Extract images if no text found
            image_urls = []
            if not full_text.strip():
                try:
                    image_urls = await self._extract_pdf_images(pdf_bytes)
                except Exception as e:
                    logger.warning(f"Failed to extract images from PDF: {e}")
            
            # Split text into chunks
            chunks = self._chunk_text(full_text) if full_text.strip() else []
            logger.info(f"Extracted {len(chunks)} text chunks and {len(image_urls)} images from {document_id}")
            
            return document_id, chunks, image_urls
            
        except ImportError:
            raise ImportError("PyPDF2 not installed. Install with: pip install PyPDF2")
        except Exception as e:
            logger.error(f"Failed to load PDF: {e}")
            raise
    
    async def _extract_pdf_images(self, pdf_bytes: bytes) -> List[str]:
        """
        Extract images from PDF and return as base64 data URLs.
        
        Args:
            pdf_bytes: PDF file bytes
            
        Returns:
            List of base64 data URLs for images
        """
        try:
            from PIL import Image
            import PyPDF2
            
            image_urls = []
            pdf_reader = PyPDF2.PdfReader(io.BytesIO(pdf_bytes))
            
            for page_num, page in enumerate(pdf_reader.pages):
                if "/XObject" in page["/Resources"]:
                    xObject = page["/Resources"]["/XObject"].get_object()
                    for obj_name in xObject:
                        if xObject[obj_name]["/Subtype"] == "/Image":
                            try:
                                data = xObject[obj_name].get_data()
                                image = Image.open(io.BytesIO(data))
                                
                                # Convert to base64 data URL
                                buffered = io.BytesIO()
                                image_format = image.format or "PNG"
                                image.save(buffered, format=image_format)
                                img_base64 = base64.b64encode(buffered.getvalue()).decode()
                                mime_type = f"image/{image_format.lower()}"
                                data_url = f"data:{mime_type};base64,{img_base64}"
                                image_urls.append(data_url)
                                
                                logger.debug(f"Extracted image from page {page_num + 1}")
                            except Exception as e:
                                logger.warning(f"Failed to process image: {e}")
            
            return image_urls
        except Exception as e:
            logger.warning(f"Image extraction not fully supported: {e}")
            return []
    
    def _chunk_text(self, text: str) -> List[str]:
        """
        Split text into overlapping chunks.
        
        Args:
            text: Full text to chunk
            
        Returns:
            List of text chunks
        """
        chunks = []
        start = 0
        
        while start < len(text):
            # Find good break point (end of sentence if possible)
            end = start + self.chunk_size
            
            if end < len(text):
                # Look back for sentence boundary
                for i in range(end, max(start, end - 100), -1):
                    if text[i] in '.!?\n':
                        end = i + 1
                        break
            
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)
            
            # Move start position with overlap
            start = end - self.chunk_overlap
        
        return chunks
    
    async def process_document(
        self,
        document_path: Optional[str] = None,
        document_bytes: Optional[bytes] = None,
        document_name: Optional[str] = None,
    ) -> Tuple[str, List[str], List[str]]:
        """
        Process a document (PDF or text) into chunks.
        
        Args:
            document_path: Path to document
            document_bytes: Document as bytes
            document_name: Name of document
            
        Returns:
            Tuple of (document_id, list of chunks, list of image data URLs)
        """
        # Determine file type from extension or content
        if document_path:
            ext = Path(document_path).suffix.lower()
            if ext == '.pdf':
                return await self.load_pdf(file_path=document_path)
            elif ext in ['.txt', '.md']:
                return await self.load_text_file(file_path=document_path)
        elif document_bytes:
            # Try to detect type from bytes (PDF starts with %PDF)
            if document_bytes.startswith(b'%PDF'):
                return await self.load_pdf(file_bytes=document_bytes, document_name=document_name)
            if document_name:
                ext = Path(document_name).suffix.lower()
                if ext in ['.txt', '.md']:
                    return await self.load_text_bytes(text_bytes=document_bytes, document_name=document_name)
        
        raise ValueError("Unsupported document format or missing file information")

    async def load_text_bytes(self, text_bytes: bytes, document_name: str) -> Tuple[str, List[str], List[str]]:
        """Load and chunk text from uploaded bytes."""
        try:
            document_id = Path(document_name).stem
            text = text_bytes.decode("utf-8", errors="replace")
            chunks = self._chunk_text(text)
            logger.info(f"Loaded {len(chunks)} chunks from {document_id}")
            return document_id, chunks, []
        except Exception as e:
            logger.error(f"Failed to load text bytes: {e}")
            raise
    
    async def load_text_file(self, file_path: str) -> Tuple[str, List[str], List[str]]:
        """Load and chunk a text file."""
        try:
            document_id = Path(file_path).stem
            
            with open(file_path, 'r', encoding='utf-8') as f:
                text = f.read()
            
            chunks = self._chunk_text(text)
            logger.info(f"Loaded {len(chunks)} chunks from {document_id}")
            
            return document_id, chunks, []
        except Exception as e:
            logger.error(f"Failed to load text file: {e}")
            raise


class EmbeddingGenerator:
    """Generate embeddings for text chunks using Azure OpenAI."""
    
    def __init__(
        self,
        azure_endpoint: str,
        azure_api_key: str,
        model: str = "text-embedding-3-small",
        batch_size: int = 10,
    ):
        """Initialize embedding generator.
        
        Args:
            azure_endpoint: Azure OpenAI endpoint
            azure_api_key: Azure OpenAI API key
            model: Embedding model name
            batch_size: Batch size for generating embeddings
        """
        self.azure_endpoint = azure_endpoint
        self.azure_api_key = azure_api_key
        self.model = model
        self.batch_size = batch_size
        self.client = None
    
    async def initialize(self) -> None:
        """Initialize Azure OpenAI client."""
        try:
            from openai import AzureOpenAI
            
            self.client = AzureOpenAI(
                api_key=self.azure_api_key,
                api_version="2024-02-15-preview",
                azure_endpoint=self.azure_endpoint,
            )
            logger.info(f"Embedding generator initialized with model: {self.model}")
        except ImportError:
            raise ImportError("openai not installed. Install with: pip install openai")
        except Exception as e:
            logger.error(f"Failed to initialize embedding generator: {e}")
            raise
    
    async def generate(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.
        
        Args:
            text: Text to embed
            
        Returns:
            Embedding vector as list of floats
        """
        if not self.client:
            raise RuntimeError("Embedding generator not initialized")
        
        try:
            response = await asyncio.to_thread(
                self._generate_sync,
                text
            )
            return response
        except Exception as e:
            logger.error(f"Failed to generate embedding: {e}")
            raise
    
    def _generate_sync(self, text: str) -> List[float]:
        """Synchronous embedding generation (for thread pool)."""
        response = self.client.embeddings.create(
            input=text,
            model=self.model,
        )
        return response.data[0].embedding
    
    async def generate_batch(
        self,
        texts: List[str],
    ) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batches.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        if not self.client:
            raise RuntimeError("Embedding generator not initialized")
        
        embeddings = []
        
        for i in range(0, len(texts), self.batch_size):
            batch = texts[i:i + self.batch_size]
            try:
                response = await asyncio.to_thread(
                    self._generate_batch_sync,
                    batch
                )
                embeddings.extend(response)
                logger.debug(f"Generated embeddings for batch {i//self.batch_size + 1}")
            except Exception as e:
                logger.error(f"Failed to generate batch embeddings: {e}")
                # Add placeholder embeddings for failed batch
                embeddings.extend([[0.0] * 1536 for _ in batch])
        
        return embeddings
    
    def _generate_batch_sync(self, texts: List[str]) -> List[List[float]]:
        """Synchronous batch embedding generation."""
        response = self.client.embeddings.create(
            input=texts,
            model=self.model,
        )
        # Sort by index to ensure correct order
        sorted_data = sorted(response.data, key=lambda x: x.index)
        return [item.embedding for item in sorted_data]
    
    async def close(self) -> None:
        """Close embedding generator."""
        # No explicit close needed for Azure OpenAI client
        logger.info("Embedding generator closed")


class DocumentIndexer:
    """High-level interface for indexing documents into vector store."""
    
    def __init__(
        self,
        document_processor: DocumentProcessor,
        embedding_generator: EmbeddingGenerator,
        vector_store_manager: any,
    ):
        """Initialize document indexer.
        
        Args:
            document_processor: DocumentProcessor instance
            embedding_generator: EmbeddingGenerator instance
            vector_store_manager: VectorStoreManager instance
        """
        self.document_processor = document_processor
        self.embedding_generator = embedding_generator
        self.vector_store_manager = vector_store_manager
    
    async def index_document(
        self,
        file_path: Optional[str] = None,
        file_bytes: Optional[bytes] = None,
        metadata: Optional[dict] = None,
    ) -> str:
        """
        Index a single document.
        
        Args:
            file_path: Path to document
            file_bytes: Document as bytes
            metadata: Additional metadata to store
            
        Returns:
            Document ID
        """
        try:
            # Process document into chunks
            document_id, chunks, image_urls = await self.document_processor.process_document(
                document_path=file_path,
                document_bytes=file_bytes,
            )
            
            if not chunks:
                raise ValueError(f"No content extracted from document {document_id}")
            
            # Generate embeddings
            embeddings = await self.embedding_generator.generate_batch(chunks)
            
            # Prepare documents for vector store
            from .vector_store import EmbeddingResult
            
            embedding_results = []
            for i, (chunk, embedding) in enumerate(zip(chunks, embeddings)):
                result = EmbeddingResult(
                    text_chunk=chunk,
                    embedding=embedding,
                    document_id=document_id,
                    metadata={
                        **(metadata or {}),
                        "filename": Path(file_path).name if file_path else "pdf_document",
                        "chunk_index": i,
                        "total_chunks": len(chunks),
                    }
                )
                embedding_results.append(result)
            
            # Add to vector store
            await self.vector_store_manager.add_documents(embedding_results)
            
            logger.info(f"Successfully indexed document: {document_id}")
            return document_id
            
        except Exception as e:
            logger.error(f"Failed to index document: {e}")
            raise
    
    async def index_batch(
        self,
        file_paths: List[str],
    ) -> dict:
        """
        Index multiple documents.
        
        Args:
            file_paths: List of document paths
            
        Returns:
            Dictionary with results
        """
        results = {
            "total": len(file_paths),
            "successful": 0,
            "failed": 0,
            "documents": []
        }
        
        for file_path in file_paths:
            try:
                doc_id = await self.index_document(file_path=file_path)
                results["successful"] += 1
                results["documents"].append(doc_id)
            except Exception as e:
                logger.error(f"Failed to index {file_path}: {e}")
                results["failed"] += 1
        
        return results
