"""Tests for document processing."""
import pytest
from backend.document_processor import DocumentProcessor


@pytest.fixture
def processor():
    """Document processor fixture."""
    return DocumentProcessor()


def test_chunk_text(processor):
    """Test text chunking."""
    text = "This is a test. " * 100  # Create a long text
    metadata = {"source": "test.txt"}
    
    chunks = processor.chunk_text(text, metadata)
    
    assert len(chunks) > 0
    assert all("text" in chunk for chunk in chunks)
    assert all("metadata" in chunk for chunk in chunks)
    assert all(chunk["metadata"]["source"] == "test.txt" for chunk in chunks)


@pytest.mark.asyncio
async def test_process_text_document(processor):
    """Test processing a text document."""
    content = b"This is test content for processing."
    filename = "test.txt"
    file_type = "text/plain"
    
    chunks = await processor.process_document(content, filename, file_type)
    
    assert len(chunks) > 0
    assert chunks[0]["metadata"]["source"] == filename
    assert chunks[0]["metadata"]["file_type"] == file_type
