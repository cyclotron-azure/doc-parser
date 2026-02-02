"""
Example 5: Batch Processing

This example demonstrates processing multiple documents in a batch
and collecting results for reporting or further processing.
"""

import asyncio
import logging
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent.parent))

from config import get_settings
from src import (
    TriageAgent,
    TriageWorkflow,
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """Run batch processing example."""
    
    settings = get_settings()
    
    logger.info("=== Batch Document Processing Example ===\n")
    
    try:
        # Sample documents to process
        documents = [
            {
                "id": "doc_001",
                "text": """
MAINTENANCE REQUEST: Air Conditioning System
Building: Office Complex A
Issue: AC unit in Conference Room 3 not cooling properly
Impact: 10 people uncomfortable during meetings
Requested by: Alice Johnson
Priority: Fix within 24 hours
                """,
            },
            {
                "id": "doc_002",
                "text": """
SUPPLY NOTIFICATION: Monthly Inventory Status
Item: Office Supplies - Q1 2026
Status: All items in stock, no action needed
Inventory Level: Within normal ranges
Submitted by: Warehouse Team
                """,
            },
            {
                "id": "doc_003",
                "text": """
CRITICAL ALERT: Data Center Temperature Alarm
Location: Server Room B
Alert: Temperature exceeded 28°C (82°F)
System: HVAC 2 malfunction detected
Action Required: Immediate inspection needed to prevent equipment damage
Reported at: 2026-02-01 14:30:00 UTC
                """,
            },
            {
                "id": "doc_004",
                "text": """
FEEDBACK: Employee Suggestion Program
Suggestion: Add more electric vehicle charging stations
Department: Operations
Benefit: Support sustainability goals
Status: Submitted for consideration
                """,
            },
        ]
        
        # Initialize agent
        logger.info("Initializing Triage Agent...")
        agent = TriageAgent(
            azure_openai_endpoint=settings.azure_openai_endpoint,
            azure_openai_api_key=settings.azure_openai_api_key,
        )
        await agent.initialize()
        
        workflow = TriageWorkflow(triage_agent=agent)
        
        # Process batch
        logger.info(f"Processing batch of {len(documents)} documents...\n")
        batch_results = await workflow.process_batch(documents)
        
        # Display results
        logger.info("=== BATCH PROCESSING RESULTS ===")
        logger.info(f"Total: {batch_results['total']}")
        logger.info(f"Successful: {batch_results['successful']}")
        logger.info(f"Failed: {batch_results['failed']}")
        logger.info(f"Batch ID: {batch_results['batch_id']}\n")
        
        # Summary by category
        category_counts = {}
        severity_counts = {}
        action_counts = {}
        
        logger.info("=== DETAILED RESULTS ===\n")
        
        for i, result in enumerate(batch_results['results'], 1):
            classification = result.classification
            
            logger.info(f"Document {i}: {result.document_id}")
            logger.info(f"  Classification: {classification.request_type}")
            logger.info(f"  Severity: {classification.severity}")
            logger.info(f"  Category: {classification.category}")
            logger.info(f"  Department: {classification.suggested_department}")
            logger.info(f"  Confidence: {classification.confidence_score:.1%}")
            logger.info(f"  Processing Time: {result.processing_time_ms:.2f}ms\n")
            
            # Aggregate for summary
            category_counts[classification.category] = category_counts.get(
                classification.category, 0
            ) + 1
            severity_counts[classification.severity] = severity_counts.get(
                classification.severity, 0
            ) + 1
            action_counts[classification.next_action] = action_counts.get(
                classification.next_action, 0
            ) + 1
        
        # Display aggregated summary
        logger.info("=== SUMMARY STATISTICS ===\n")
        
        logger.info("By Classification Type:")
        type_counts = {}
        for result in batch_results['results']:
            t = result.classification.request_type
            type_counts[t] = type_counts.get(t, 0) + 1
        for type_name, count in sorted(type_counts.items()):
            logger.info(f"  {type_name}: {count}")
        
        logger.info("\nBy Category:")
        for category, count in sorted(category_counts.items()):
            logger.info(f"  {category}: {count}")
        
        logger.info("\nBy Severity:")
        for severity, count in sorted(severity_counts.items()):
            logger.info(f"  {severity}: {count}")
        
        logger.info("\nBy Next Action:")
        for action, count in sorted(action_counts.items()):
            logger.info(f"  {action}: {count}")
        
        # Department assignment summary
        logger.info("\nAssignments by Department:")
        dept_counts = {}
        for result in batch_results['results']:
            dept = result.classification.suggested_department
            dept_counts[dept] = dept_counts.get(dept, 0) + 1
        for dept, count in sorted(dept_counts.items()):
            logger.info(f"  {dept}: {count}")
        
        logger.info("\n=== BATCH PROCESSING COMPLETE ===")
        
        # Cleanup
        await agent.close()
        
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
