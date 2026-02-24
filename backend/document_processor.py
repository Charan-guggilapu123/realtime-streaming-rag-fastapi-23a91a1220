"""Document processing utilities for chunking and loading."""
import asyncio
from typing import List, Dict, Any
from pathlib import Path
import aiofiles
from PyPDF2 import PdfReader
from io import BytesIO
from backend.config import settings


class DocumentProcessor:
    """Handles document loading and chunking."""
    
    def __init__(self):
        """Initialize document processor."""
        self.chunk_size = settings.chunk_size
        self.chunk_overlap = settings.chunk_overlap
    
    async def load_text_file(self, file_path: str) -> str:
        """Load text from a file asynchronously."""
        async with aiofiles.open(file_path, 'r', encoding='utf-8') as f:
            return await f.read()
    
    async def load_pdf_file(self, file_content: bytes, filename: str) -> str:
        """Load text from a PDF file."""
        # Run PDF parsing in executor to avoid blocking
        loop = asyncio.get_running_loop()
        
        def parse_pdf():
            pdf_file = BytesIO(file_content)
            pdf_reader = PdfReader(pdf_file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            return text
        
        return await loop.run_in_executor(None, parse_pdf)
    
    def chunk_text(self, text: str, metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Split text into overlapping chunks.
        
        Returns a list of dictionaries with 'text' and 'metadata' keys.
        """
        if metadata is None:
            metadata = {}
        
        chunks = []
        start = 0
        text_length = len(text)
        
        while start < text_length:
            end = start + self.chunk_size
            chunk_text = text[start:end]
            
            # Create chunk metadata
            chunk_metadata = {
                **metadata,
                "chunk_index": len(chunks),
                "start_char": start,
                "end_char": min(end, text_length)
            }
            
            chunks.append({
                "text": chunk_text,
                "metadata": chunk_metadata
            })
            
            start += self.chunk_size - self.chunk_overlap
        
        return chunks
    
    async def process_document(
        self,
        file_content: bytes,
        filename: str,
        file_type: str
    ) -> List[Dict[str, Any]]:
        """
        Process a document: load and chunk it.
        
        Returns a list of chunks with text and metadata.
        """
        # Load document based on type
        if file_type == "application/pdf" or filename.endswith('.pdf'):
            text = await self.load_pdf_file(file_content, filename)
        else:
            # Assume text file
            text = file_content.decode('utf-8')
        
        # Create base metadata
        metadata = {
            "source": filename,
            "file_type": file_type
        }
        
        # Chunk the text
        chunks = self.chunk_text(text, metadata)
        
        return chunks


# Global document processor instance
document_processor = DocumentProcessor()
