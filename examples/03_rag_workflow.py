"""
Example 3: Full RAG Workflow - Classification with Context

This example demonstrates:
- Document indexing with vector store
- Retrieving context for classification
- Enhanced triage with retrieved document references
"""

import asyncio
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config import get_settings
from src import (
    TriageAgent,
    TriageWorkflow,
    DocumentProcessor,
    EmbeddingGenerator,
    VectorStoreManager,
    DocumentIndexer,
    CustomVectorStoreContextProvider,
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """Run full RAG triage example."""
    
    settings = get_settings()
    
    logger.info("=== Full RAG Triage Workflow Example ===\n")
    
    try:
        # Initialize components
        logger.info("Step 1: Initializing components...")
        
        processor = DocumentProcessor(chunk_size=500, chunk_overlap=100)
        
        embeddings = EmbeddingGenerator(
            azure_endpoint=settings.azure_openai_endpoint,
            azure_api_key=settings.azure_openai_api_key,
            model="text-embedding-3-small",
        )
        await embeddings.initialize()
        
        vector_store = VectorStoreManager(
            use_faiss=settings.use_faiss,
            qdrant_host=settings.qdrant_host,
            qdrant_port=settings.qdrant_port,
        )
        await vector_store.initialize()
        
        logger.info("Step 2: Indexing sample documents...")
        indexer = DocumentIndexer(
            document_processor=processor,
            embedding_generator=embeddings,
            vector_store_manager=vector_store,
        )
        
        # Index sample documents
        sample_docs = [
            ("maintenance_policy.txt", "Equipment maintenance must be performed quarterly..."),
            ("previous_report.txt", "Conveyor system requires regular belt inspection..."),
        ]
        
        docs_dir = Path(settings.documents_dir)
        docs_dir.mkdir(parents=True, exist_ok=True)
        
        for filename, content in sample_docs:
            filepath = docs_dir / filename
            filepath.write_text(content)
            try:
                doc_id = await indexer.index_document(file_path=str(filepath))
                logger.info(f"  ✓ Indexed: {filename}")
            except Exception as e:
                logger.warning(f"  ⚠ Could not index {filename}: {e}")
        
        logger.info("\nStep 3: Initializing context provider...")
        context_provider = CustomVectorStoreContextProvider(
            vector_store_manager=vector_store,
            embedding_generator=embeddings,
            top_k=3,
        )
        
        logger.info("Step 4: Initializing triage agent...")
        agent = TriageAgent(
            azure_openai_endpoint=settings.azure_openai_endpoint,
            azure_openai_api_key=settings.azure_openai_api_key,
            model=settings.azure_openai_model,
        )
        await agent.initialize()
        
        logger.info("Step 5: Creating triage workflow...")
        workflow = TriageWorkflow(
            triage_agent=agent,
            context_provider=context_provider,
            vector_store_manager=vector_store,
        )
        
        # Process document with all context
        logger.info("\nStep 6: Processing intake document with RAG context...\n")
        
        intake_document = """
        URGENT MAINTENANCE REQUEST
        
        Equipment: Conveyor Unit #3
        Location: Production Floor A
        
        ISSUE: The conveyor belt is failing and needs immediate replacement.
        This is affecting our production schedule.
        
        Please advise on next steps.
        """
        
        result = await workflow.process_document(
            document_id="intake_maintenance_001",
            document_text=intake_document,
        )
        
        # Display results with citations
        logger.info("=== TRIAGE RESULT WITH CONTEXT ===")
        logger.info(f"Document: {result.document_id}")
        logger.info(f"Processing Time: {result.processing_time_ms:.2f}ms")
        
        classification = result.classification
        logger.info(f"\nClassification: {classification.request_type}")
        logger.info(f"Severity: {classification.severity}")
        logger.info(f"Summary: {classification.summary}")
        
        if result.citations:
            logger.info("\nCitations from Document Database:")
            for i, citation in enumerate(result.citations, 1):
                logger.info(f"  {i}. {citation.source_file}")
                if citation.page_number:
                    logger.info(f"     Page: {citation.page_number}")
                logger.info(f"     Confidence: {citation.confidence:.1%}")
                logger.info(f"     Content: {citation.extracted_text[:80]}...\n")
        
        logger.info("=== END RESULT ===")
        
        # Cleanup
        await agent.close()
        await vector_store.close()
        await embeddings.close()
        logger.info("\nWorkflow complete - Resources cleaned up")
        
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
