"""Custom Context Provider for Agent Framework Integration"""

import logging
from typing import Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class CustomVectorStoreContextProvider:
    """
    Context provider that retrieves relevant documents from vector store
    and injects them into agent context before model invocation.
    
    This can be used with Agent Framework agents to provide RAG (Retrieval-Augmented Generation)
    capabilities using Qdrant or FAISS.
    """
    
    def __init__(
        self,
        vector_store_manager: Any,  # VectorStoreManager instance
        embedding_generator: Any,  # EmbeddingGenerator instance
        top_k: int = 5,
        chunk_size: int = 500,
    ):
        """Initialize context provider.
        
        Args:
            vector_store_manager: VectorStoreManager instance for search
            embedding_generator: Function to generate embeddings for queries
            top_k: Number of top results to retrieve
            chunk_size: Size of text chunks for context formatting
        """
        self.vector_store_manager = vector_store_manager
        self.embedding_generator = embedding_generator
        self.top_k = top_k
        self.chunk_size = chunk_size
    
    async def invoke(self, query: str) -> str:
        """
        Retrieve context from vector store based on query.
        
        This method is called by the Agent Framework before model invocation.
        It generates embeddings for the query and retrieves relevant documents.
        
        Args:
            query: User query or message
            
        Returns:
            Formatted context string to inject into agent prompt
        """
        try:
            # Generate embedding for the query
            query_embedding = await self.embedding_generator.generate(query)
            
            # Search vector store
            search_results = await self.vector_store_manager.search(
                query_embedding=query_embedding,
                top_k=self.top_k
            )
            
            if not search_results:
                logger.info("No relevant documents found in vector store")
                return ""
            
            # Format context from search results with citations
            context = self._format_context(search_results)
            return context
            
        except Exception as e:
            logger.error(f"Error retrieving context: {e}")
            return ""
    
    def _format_context(self, search_results: List[Any]) -> str:
        """Format search results into context string with citations.
        
        Args:
            search_results: List of SearchResult objects from vector store
            
        Returns:
            Formatted context string with citations
        """
        formatted_parts = [
            "=== RETRIEVED CONTEXT ===\n",
            "(The following information was automatically retrieved from documents)\n"
        ]
        
        for i, result in enumerate(search_results, 1):
            # Format: [Source: filename] extracted text with confidence
            citation = f"[Source: {result.metadata.get('filename', 'unknown')}]"
            if result.metadata.get('page_number'):
                citation += f" Page {result.metadata['page_number']}"
            
            formatted_parts.append(f"\n{i}. {citation} (Relevance: {result.similarity_score:.1%})")
            formatted_parts.append(f"\n   {result.text}\n")
        
        formatted_parts.append("\n=== END RETRIEVED CONTEXT ===\n")
        return "".join(formatted_parts)
    
    async def get_citations(self, query: str) -> List[dict]:
        """
        Get structured citations for a query.
        
        Args:
            query: Reference query
            
        Returns:
            List of citation dictionaries with source information
        """
        try:
            query_embedding = await self.embedding_generator.generate(query)
            search_results = await self.vector_store_manager.search(
                query_embedding=query_embedding,
                top_k=self.top_k
            )
            
            citations = []
            for result in search_results:
                citations.append({
                    "source_file": result.metadata.get("filename", "unknown"),
                    "page_number": result.metadata.get("page_number"),
                    "excerpt": result.text[:200] + "..." if len(result.text) > 200 else result.text,
                    "relevance_score": result.similarity_score,
                })
            
            return citations
        except Exception as e:
            logger.error(f"Error getting citations: {e}")
            return []


# Integration pattern example for Agent Framework
def create_agent_with_context(
    chat_client: Any,
    vector_store_manager: Any,
    embedding_generator: Any,
    instructions: str,
    tools: Optional[List[Any]] = None,
) -> Any:
    """
    Create an Agent Framework ChatAgent with vector store context.
    
    Example integration with Agent Framework:
    
    .. code-block:: python
    
        from agent_framework import ChatAgent
        
        context_provider = CustomVectorStoreContextProvider(
            vector_store_manager=vs_manager,
            embedding_generator=embeddings,
            top_k=5
        )
        
        agent = ChatAgent(
            chat_client=chat_client,
            instructions=instructions,
            # Note: Agent Framework handles context injection internally
            # Pass context_provider if supported by agent implementation
        )
    
    Args:
        chat_client: Agent Framework chat client
        vector_store_manager: Vector store manager
        embedding_generator: Embedding generator
        instructions: Agent system instructions
        tools: Optional list of tools for the agent
        
    Returns:
        Configured ChatAgent instance
    """
    # This is a placeholder showing the pattern
    # Actual implementation depends on Agent Framework version
    # and how it supports custom context providers
    
    context_provider = CustomVectorStoreContextProvider(
        vector_store_manager=vector_store_manager,
        embedding_generator=embedding_generator,
        top_k=5,
    )
    
    logger.info("Context provider created and ready for agent integration")
    return context_provider
