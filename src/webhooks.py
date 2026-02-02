"""Webhook Integration Module for Downstream System Events"""

import asyncio
import json
import logging
from typing import Optional, Callable, Any
from datetime import datetime
import aiohttp

from .models import TriageEvent, TriageResult

logger = logging.getLogger(__name__)


class WebhookPublisher:
    """Publishes triage events to webhook endpoints."""
    
    def __init__(
        self,
        webhook_endpoint: str,
        api_key: Optional[str] = None,
        timeout: int = 30,
    ):
        """Initialize webhook publisher.
        
        Args:
            webhook_endpoint: URL to post events to
            api_key: Optional API key for authentication
            timeout: Request timeout in seconds
        """
        self.webhook_endpoint = webhook_endpoint
        self.api_key = api_key
        self.timeout = timeout
    
    async def publish(self, event: TriageEvent) -> bool:
        """
        Publish a triage event to the webhook.
        
        Args:
            event: TriageEvent to publish
            
        Returns:
            True if successful, False otherwise
        """
        try:
            headers = {
                "Content-Type": "application/json",
            }
            
            if self.api_key:
                headers["Authorization"] = f"Bearer {self.api_key}"
            
            payload = event.model_dump_json()
            
            async with aiohttp.ClientSession() as session:
                async with session.post(
                    self.webhook_endpoint,
                    data=payload,
                    headers=headers,
                    timeout=aiohttp.ClientTimeout(total=self.timeout),
                ) as response:
                    if response.status == 200:
                        logger.info(f"Event published successfully to {self.webhook_endpoint}")
                        return True
                    else:
                        logger.error(
                            f"Failed to publish event: HTTP {response.status} - "
                            f"{await response.text()}"
                        )
                        return False
        except asyncio.TimeoutError:
            logger.error("Webhook request timed out")
            return False
        except Exception as e:
            logger.error(f"Failed to publish webhook event: {e}")
            return False
    
    async def publish_batch(self, events: list[TriageEvent]) -> dict:
        """
        Publish multiple events.
        
        Args:
            events: List of TriageEvent objects
            
        Returns:
            Dictionary with success/failure counts
        """
        results = {
            "total": len(events),
            "successful": 0,
            "failed": 0,
        }
        
        for event in events:
            if await self.publish(event):
                results["successful"] += 1
            else:
                results["failed"] += 1
        
        return results


class WebhookEventBuilder:
    """Builder for constructing webhook events with various payload formats."""
    
    @staticmethod
    def build_triage_event(
        triage_result: TriageResult,
        status: str = "success",
        correlation_id: Optional[str] = None,
    ) -> TriageEvent:
        """
        Build a triage event from a result.
        
        Args:
            triage_result: TriageResult object
            status: Event status (success, failed, requires_manual_review)
            correlation_id: Optional correlation ID
            
        Returns:
            TriageEvent object
        """
        return TriageEvent(
            triage_result=triage_result,
            status=status,
            correlation_id=correlation_id,
        )
    
    @staticmethod
    def to_webhook_payload(event: TriageEvent) -> dict:
        """
        Convert event to webhook payload format.
        
        Useful for customizing the payload structure for different
        downstream systems (CRM, ticketing, etc).
        
        Args:
            event: TriageEvent to convert
            
        Returns:
            Dictionary representation of event
        """
        result = event.triage_result
        classificaton = result.classification
        
        return {
            "event_id": str(event.event_timestamp.timestamp()),
            "event_type": event.event_type,
            "timestamp": event.event_timestamp.isoformat(),
            "status": event.status,
            "correlation_id": event.correlation_id,
            "document": {
                "id": result.document_id,
                "processed_at": result.processing_timestamp.isoformat(),
                "processing_time_ms": result.processing_time_ms,
            },
            "classification": {
                "type": classificaton.request_type,
                "severity": classificaton.severity,
                "category": classificaton.category,
                "confidence": classificaton.confidence_score,
            },
            "summary": classificaton.summary,
            "next_action": classificaton.next_action,
            "assigned_to": classificaton.suggested_department,
            "citations": [
                {
                    "source": cite.source_file,
                    "page": cite.page_number,
                    "section": cite.section_header,
                    "relevance": cite.confidence,
                }
                for cite in result.citations
            ],
        }


class EventHandler:
    """Handles events with customizable callbacks."""
    
    def __init__(self):
        """Initialize event handler."""
        self.handlers: dict[str, list[Callable]] = {}
    
    def subscribe(
        self,
        event_type: str,
        callback: Callable[[Any], Any],
    ) -> None:
        """
        Subscribe to an event type.
        
        Args:
            event_type: Type of event to listen for
            callback: Async callback function to execute
        """
        if event_type not in self.handlers:
            self.handlers[event_type] = []
        
        self.handlers[event_type].append(callback)
        logger.info(f"Subscribed to event: {event_type}")
    
    async def emit(self, event_type: str, event: Any) -> list:
        """
        Emit an event to all subscribed handlers.
        
        Args:
            event_type: Type of event
            event: Event data
            
        Returns:
            List of results from handlers
        """
        if event_type not in self.handlers:
            logger.debug(f"No handlers for event type: {event_type}")
            return []
        
        results = []
        for callback in self.handlers[event_type]:
            try:
                if asyncio.iscoroutinefunction(callback):
                    result = await callback(event)
                else:
                    result = callback(event)
                results.append(result)
            except Exception as e:
                logger.error(f"Error in event handler: {e}")
                results.append(None)
        
        return results


# Example webhook integration patterns

class CRMWebhookAdapter:
    """Adapter for CRM system webhooks (e.g., Salesforce, HubSpot)."""
    
    def __init__(self, crm_endpoint: str, crm_api_key: str):
        """Initialize CRM adapter."""
        self.endpoint = crm_endpoint
        self.api_key = crm_api_key
    
    async def handle_triage_event(self, event: TriageEvent) -> bool:
        """
        Handle triage event for CRM integration.
        
        Example: Create a lead or update a contact with intake info.
        """
        payload = WebhookEventBuilder.to_webhook_payload(event)
        
        # Convert to CRM format
        crm_payload = {
            "type": "intake_classification",
            "fields": {
                "subject": payload["summary"][:100],
                "description": payload["summary"],
                "priority": payload["classification"]["severity"],
                "category": payload["classification"]["category"],
                "source": "operations_intake",
                "external_id": payload["document"]["id"],
            }
        }
        
        logger.info(f"CRM payload: {crm_payload}")
        return True


class TicketingWebhookAdapter:
    """Adapter for ticketing system webhooks (e.g., Jira, Azure DevOps)."""
    
    def __init__(self, ticketing_endpoint: str, api_token: str):
        """Initialize ticketing adapter."""
        self.endpoint = ticketing_endpoint
        self.api_token = api_token
    
    async def handle_triage_event(self, event: TriageEvent) -> bool:
        """Handle triage event for ticketing system integration."""
        payload = WebhookEventBuilder.to_webhook_payload(event)
        result = event.triage_result
        classification = result.classification
        
        # Create ticket payload
        ticket_payload = {
            "summary": classification.summary,
            "description": f"{classification.summary}\n\nCategory: {classification.category}\nSeverity: {classification.severity}",
            "issue_type": "Incident" if classification.severity == "high" else "Task",
            "priority": classification.severity.upper(),
            "assignee": classification.suggested_department,
            "external_link": payload["correlation_id"],
        }
        
        logger.info(f"Ticketing payload: {ticket_payload}")
        return True


class WorkflowWebhookAdapter:
    """Adapter for workflow automation (e.g., Power Automate, Zapier)."""
    
    def __init__(self, workflow_endpoint: str):
        """Initialize workflow adapter."""
        self.endpoint = workflow_endpoint
    
    async def handle_triage_event(self, event: TriageEvent) -> bool:
        """
        Handle triage event for workflow automation.
        
        Publishes structured data that workflows can consume.
        """
        payload = WebhookEventBuilder.to_webhook_payload(event)
        
        # Workflow-friendly format
        workflow_payload = {
            "action": "create_workflow_item",
            "item_type": event.triage_result.classification.request_type,
            "priority": event.triage_result.classification.severity,
            "department": event.triage_result.classification.suggested_department,
            "details": payload,
        }
        
        logger.info(f"Workflow payload: {workflow_payload}")
        return True
