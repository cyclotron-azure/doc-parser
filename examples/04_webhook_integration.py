"""
Example 4: Webhook Integration

This example shows how to publish triage results to downstream systems
via webhooks for integration with CRM, ticketing systems, or workflows.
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
    WebhookPublisher,
    WebhookEventBuilder,
    CRMWebhookAdapter,
    TicketingWebhookAdapter,
    WorkflowWebhookAdapter,
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """Run webhook integration example."""
    
    settings = get_settings()
    
    logger.info("=== Webhook Integration Example ===\n")
    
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
        
        workflow = TriageWorkflow(triage_agent=agent)
        
        # Process a document
        logger.info("Processing intake document...")
        sample_document = """
        INCIDENT REPORT: System Downtime
        
        The billing system experienced a 30-minute outage this morning,
        affecting all transaction processing. Root cause: Database connection pool exhausted.
        
        Immediate actions taken: Restarted database service, monitored recovery.
        """
        
        result = await workflow.process_document(
            document_id="incident_2026_0201_001",
            document_text=sample_document,
        )
        
        logger.info(f"Document classified as: {result.classification.request_type}")
        
        # Build webhook event
        logger.info("\nBuilding webhook event...")
        event = WebhookEventBuilder.build_triage_event(
            triage_result=result,
            status="success",
            correlation_id="req_123456",
        )
        
        # Example 1: Show webhook payload format
        logger.info("\n--- Webhook Payload Format ---")
        payload = WebhookEventBuilder.to_webhook_payload(event)
        import json
        logger.info(json.dumps(payload, indent=2, default=str))
        
        # Example 2: CRM Integration (simulated)
        logger.info("\n--- CRM Integration Example ---")
        crm_adapter = CRMWebhookAdapter(
            crm_endpoint="https://api.salesforce.com/webhooks/intake",
            crm_api_key="crm_key_123",
        )
        crm_result = await crm_adapter.handle_triage_event(event)
        logger.info(f"CRM integration result: {crm_result}")
        
        # Example 3: Ticketing System Integration (simulated)
        logger.info("\n--- Ticketing System Integration Example ---")
        ticketing_adapter = TicketingWebhookAdapter(
            ticketing_endpoint="https://jira.company.com/webhooks/incidents",
            api_token="jira_token_456",
        )
        ticketing_result = await ticketing_adapter.handle_triage_event(event)
        logger.info(f"Ticketing integration result: {ticketing_result}")
        
        # Example 4: Workflow Automation (simulated)
        logger.info("\n--- Workflow Automation Integration Example ---")
        workflow_adapter = WorkflowWebhookAdapter(
            workflow_endpoint="https://flow.microsoft.com/webhooks/intake",
        )
        workflow_result = await workflow_adapter.handle_triage_event(event)
        logger.info(f"Workflow integration result: {workflow_result}")
        
        # Example 5: Real webhook publishing (only if endpoint configured)
        if settings.webhook_endpoint:
            logger.info("\n--- Publishing to Configured Webhook ---")
            publisher = WebhookPublisher(
                webhook_endpoint=settings.webhook_endpoint,
                api_key=settings.webhook_api_key,
            )
            success = await publisher.publish(event)
            logger.info(f"Webhook publish result: {success}")
        else:
            logger.info("\n--- Webhook Configuration ---")
            logger.info("No webhook endpoint configured. To enable real webhook publishing,")
            logger.info("set WEBHOOK_ENDPOINT and WEBHOOK_API_KEY in .env file")
        
        # Cleanup
        await agent.close()
        logger.info("\nExample complete")
        
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
