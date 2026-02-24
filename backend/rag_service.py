"""RAG (Retrieval-Augmented Generation) service with streaming support."""
import asyncio
from typing import AsyncGenerator, Dict, Any, List
from openai import AsyncOpenAI
from backend.config import settings
from backend.database import vector_db
from backend.embeddings import embedding_service
import structlog

logger = structlog.get_logger()


class RAGService:
    """Handles RAG pipeline with streaming responses."""
    
    def __init__(self):
        """Initialize RAG service with OpenAI client."""
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.llm_model
        self.max_tokens = settings.max_tokens
        self.temperature = settings.temperature
    
    async def retrieve_context(self, query: str) -> tuple[str, List[Dict[str, Any]]]:
        """
        Retrieve relevant context from vector database.
        
        Returns:
            Tuple of (context_text, citations)
        """
        # Generate query embedding
        query_embedding = await embedding_service.generate_embedding(query)
        
        # Query vector database
        results = await vector_db.query(
            query_embedding=query_embedding,
            n_results=settings.max_retrieval_results
        )
        
        # Extract documents and metadata
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]
        
        # Build context and citations
        context_parts = []
        citations = []
        
        for i, (doc, metadata, distance) in enumerate(zip(documents, metadatas, distances)):
            context_parts.append(f"[Source {i+1}]: {doc}")
            
            citations.append({
                "index": i + 1,
                "source": metadata.get("source", "Unknown"),
                "chunk_index": metadata.get("chunk_index", 0),
                "relevance_score": 1 - distance,  # Convert distance to similarity
                "text_preview": doc[:200] + "..." if len(doc) > 200 else doc
            })
        
        context_text = "\n\n".join(context_parts)
        
        logger.info("Retrieved context", num_documents=len(documents), query=query[:50])
        
        return context_text, citations
    
    async def generate_streaming_response(
        self,
        query: str,
        context: str
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Generate streaming response from LLM.
        
        Yields dictionaries with type and payload:
        - {"type": "token", "payload": "text"}
        - {"type": "done", "payload": None}
        """
        # Build prompt
        system_prompt = """You are a helpful AI assistant that answers questions based on the provided context. 
If the context doesn't contain relevant information, say so clearly. 
Always be accurate and cite sources when possible."""
        
        user_prompt = f"""Context:
{context}

Question: {query}

Please provide a detailed answer based on the context above."""
        
        try:
            # Create streaming completion
            stream = await self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                max_tokens=self.max_tokens,
                temperature=self.temperature,
                stream=True
            )
            
            # Stream tokens
            async for chunk in stream:
                if chunk.choices[0].delta.content is not None:
                    token = chunk.choices[0].delta.content
                    yield {
                        "type": "token",
                        "payload": token
                    }
            
            # Signal completion
            yield {
                "type": "done",
                "payload": None
            }
            
            logger.info("Completed streaming response", query=query[:50])
            
        except Exception as e:
            logger.error("Error generating response", error=str(e))
            yield {
                "type": "error",
                "payload": f"Error generating response: {str(e)}"
            }
    
    async def process_query_stream(
        self,
        query: str
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """
        Process a query end-to-end with streaming.
        
        Yields:
        - {"type": "status", "payload": "Retrieving context..."}
        - {"type": "citations", "payload": [...]}
        - {"type": "token", "payload": "text"}
        - {"type": "done", "payload": None}
        - {"type": "error", "payload": "error message"}
        """
        try:
            # Send status update
            yield {
                "type": "status",
                "payload": "Retrieving context..."
            }
            
            # Retrieve context
            context, citations = await self.retrieve_context(query)
            
            # Send citations first
            yield {
                "type": "citations",
                "payload": citations
            }
            
            # Send status update
            yield {
                "type": "status",
                "payload": "Generating response..."
            }
            
            # Stream the response
            async for message in self.generate_streaming_response(query, context):
                yield message
                
        except Exception as e:
            logger.error("Error in query stream", error=str(e), query=query)
            yield {
                "type": "error",
                "payload": f"An error occurred: {str(e)}"
            }


# Global RAG service instance
rag_service = RAGService()
