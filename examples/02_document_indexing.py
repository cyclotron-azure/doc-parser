"""
Example 2: Document Indexing with Vector Store

This example demonstrates:
- Loading and processing PDF documents
- Generating embeddings
- Storing documents in vector database (Qdrant or FAISS)
- Preparing for context-aware retrieval
"""

import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config import get_settings
from src import (
    DocumentProcessor,
    EmbeddingGenerator,
    VectorStoreManager,
    DocumentIndexer,
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """Run document indexing example."""
    
    settings = get_settings()
    
    logger.info("=== Document Indexing Example ===\n")
    
    try:
        # Initialize components
        logger.info("Initializing document processor...")
        processor = DocumentProcessor(chunk_size=500, chunk_overlap=100)
        
        logger.info("Initializing embedding generator...")
        embeddings = EmbeddingGenerator(
            azure_endpoint=settings.azure_openai_endpoint,
            azure_api_key=settings.azure_openai_api_key,
            model="text-embedding-3-small",
            batch_size=10,
        )
        await embeddings.initialize()
        
        logger.info("Initializing vector store...")
        vector_store = VectorStoreManager(
            use_faiss=settings.use_faiss,
            qdrant_host=settings.qdrant_host,
            qdrant_port=settings.qdrant_port,
            qdrant_url=settings.qdrant_url,
            qdrant_api_key=settings.qdrant_api_key,
            faiss_index_path=settings.faiss_index_path,
        )
        await vector_store.initialize()
        
        # Create indexer
        indexer = DocumentIndexer(
            document_processor=processor,
            embedding_generator=embeddings,
            vector_store_manager=vector_store,
        )
        
        # Sample documents directory
        docs_dir = Path(settings.documents_dir)
        docs_dir.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"\nLooking for documents in: {docs_dir}")
        pdf_files = list(docs_dir.glob("*.pdf"))
        
        if not pdf_files:
            logger.warning("No PDF files found. Creating example files...")
            # Create example content files
            sample_file = docs_dir / "sample_report.txt"
            sample_file.write_text("This is a sample maintenance report...")
            pdf_files = list(docs_dir.glob("*.txt"))
        
        if pdf_files:
            logger.info(f"Found {len(pdf_files)} document(s)\n")
            
            # Index documents
            for doc_file in pdf_files:
                logger.info(f"Indexing: {doc_file.name}")
                try:
                    doc_id = await indexer.index_document(
                        file_path=str(doc_file),
                        metadata={"source": "field_reports"},
                    )
                    logger.info(f"  ✓ Indexed as: {doc_id}\n")
                except Exception as e:
                    logger.error(f"  ✗ Failed: {e}\n")
            
            # Test search
            logger.info("Testing vector search...")
            test_query = "equipment damage maintenance"
            
            test_embedding = await embeddings.generate(test_query)
            search_results = await vector_store.search(
                query_embedding=test_embedding,
                top_k=3
            )
            
            if search_results:
                logger.info(f"Search results for '{test_query}':")
                for i, result in enumerate(search_results, 1):
                    logger.info(
                        f"  {i}. [{result.metadata.get('filename')}] "
                        f"Relevance: {result.similarity_score:.1%}"
                    )
                    logger.info(f"     {result.text[:100]}...\n")
            else:
                logger.info("No search results found.")
        
        # Cleanup
        await vector_store.close()
        await embeddings.close()
        logger.info("\nIndexing complete and resources closed")
        
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
