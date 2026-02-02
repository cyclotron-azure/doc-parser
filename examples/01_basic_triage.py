"""
Example 1: Basic Triage - Classify a Single Document

This example shows the simplest use case:
- Load a document
- Classify it without vector store context
- Display the results
"""

import asyncio
import logging
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import get_settings
from src import (
    TriageAgent,
    TriageWorkflow,
    DocumentProcessor,
)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """Run basic triage example."""
    
    # Get settings
    settings = get_settings()
    
    # Sample document content (simulating PDF extraction)
    sample_document = """
    FIELD REPORT - EQUIPMENT DAMAGE
    
    Date: 2026-02-01
    Location: Building A, Floor 3
    Reported by: John Smith, Technician
    
    ISSUE DESCRIPTION:
    Heavy equipment in the production area (Conveyor Unit #3) sustained damage 
    during shift changeover. The drive belt has multiple tears and the motor 
    is making unusual grinding sounds. This is preventing normal production flow.
    
    IMMEDIATE IMPACT:
    - Production line halted
    - 15% of daily output affected
    - Estimated downtime: 2-4 hours pending repair or replacement
    
    PHOTOS: [Attached images show damage to conveyor mechanism]
    
    RECOMMENDED ACTION:
    Urgent maintenance inspection and repair needed.
    """
    
    logger.info("=== Operations Intake Triage - Basic Example ===\n")
    
    try:
        # Initialize triage agent
        logger.info("Initializing Triage Agent...")
        agent = TriageAgent(
            azure_openai_endpoint=settings.azure_openai_endpoint,
            azure_openai_api_key=settings.azure_openai_api_key,
            model=settings.azure_openai_model,
            temperature=settings.agent_temperature,
            max_completion_tokens=settings.agent_max_tokens,
        )
        await agent.initialize()
        
        # Create workflow (without context provider for this basic example)
        workflow = TriageWorkflow(triage_agent=agent)
        
        # Process document
        logger.info("Processing document...")
        result = await workflow.process_document(
            document_id="field_report_001",
            document_text=sample_document,
        )
        
        # Display results
        logger.info("\n=== TRIAGE RESULT ===")
        logger.info(f"Document ID: {result.document_id}")
        logger.info(f"Processing Time: {result.processing_time_ms:.2f}ms")
        
        classification = result.classification
        logger.info(f"\nClassification: {classification.request_type}")
        logger.info(f"Severity: {classification.severity}")
        logger.info(f"Category: {classification.category}")
        logger.info(f"Confidence: {classification.confidence_score:.1%}")
        logger.info(f"\nSummary: {classification.summary}")
        logger.info(f"Next Action: {classification.next_action}")
        logger.info(f"Suggested Department: {classification.suggested_department}")
        
        logger.info("\n=== END TRIAGE RESULT ===")
        
        # Cleanup
        await agent.close()
        logger.info("\nAgent closed successfully")
        
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
