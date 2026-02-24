"""Unit tests for the RAG service."""
import pytest
from unittest.mock import Mock, AsyncMock, patch
from backend.rag_service import RAGService


@pytest.fixture
def rag_service():
    """Fixture for RAG service."""
    return RAGService()


@pytest.mark.asyncio
async def test_retrieve_context(rag_service):
    """Test context retrieval from vector database."""
    query = "What is machine learning?"
    
    # Mock the embedding service and vector database
    with patch('backend.rag_service.embedding_service') as mock_embedding:
        with patch('backend.rag_service.vector_db') as mock_db:
            # Setup mocks
            mock_embedding.generate_embedding = AsyncMock(return_value=[0.1] * 1536)
            mock_db.query = AsyncMock(return_value={
                "documents": [["Machine learning is a subset of AI."]],
                "metadatas": [[{"source": "test.txt", "chunk_index": 0}]],
                "distances": [[0.2]]
            })
            
            # Execute
            context, citations = await rag_service.retrieve_context(query)
            
            # Assert
            assert len(citations) == 1
            assert citations[0]["source"] == "test.txt"
            assert "Machine learning" in context


@pytest.mark.asyncio
async def test_generate_streaming_response(rag_service):
    """Test streaming response generation."""
    query = "What is AI?"
    context = "AI stands for Artificial Intelligence."
    
    # Mock the OpenAI client
    with patch.object(rag_service, 'client') as mock_client:
        # Create mock stream
        mock_chunk = Mock()
        mock_chunk.choices = [Mock()]
        mock_chunk.choices[0].delta.content = "Test token"
        
        async def mock_stream():
            yield mock_chunk
            mock_chunk.choices[0].delta.content = None
            yield mock_chunk
        
        mock_client.chat.completions.create = AsyncMock(return_value=mock_stream())
        
        # Execute and collect results
        results = []
        async for message in rag_service.generate_streaming_response(query, context):
            results.append(message)
        
        # Assert
        assert len(results) >= 1
        assert results[0]["type"] in ["token", "done", "error"]
