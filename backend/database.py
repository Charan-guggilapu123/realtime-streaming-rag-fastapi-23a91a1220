"""Vector database management using ChromaDB."""
import asyncio
from typing import List, Dict, Any
import chromadb
from chromadb.config import Settings as ChromaSettings
from backend.config import settings
import uuid
from concurrent.futures import ThreadPoolExecutor


class VectorDatabase:
    """Manages vector database operations with ChromaDB."""
    
    def __init__(self):
        """Initialize ChromaDB client and collection."""
        self.client = chromadb.PersistentClient(
            path=settings.vector_db_path,
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        self.collection_name = "documents"
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )
        self.executor = ThreadPoolExecutor(max_workers=4)
    
    async def add_documents(
        self,
        texts: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]]
    ) -> List[str]:
        """Add documents to the vector database asynchronously."""
        loop = asyncio.get_running_loop()
        
        # Generate unique IDs
        ids = [str(uuid.uuid4()) for _ in texts]
        
        # Run blocking ChromaDB operation in executor
        await loop.run_in_executor(
            self.executor,
            lambda: self.collection.add(
                documents=texts,
                embeddings=embeddings,
                metadatas=metadatas,
                ids=ids
            )
        )
        
        return ids
    
    async def query(
        self,
        query_embedding: List[float],
        n_results: int = 5
    ) -> Dict[str, Any]:
        """Query the vector database for similar documents."""
        loop = asyncio.get_running_loop()
        
        # Run blocking ChromaDB operation in executor
        results = await loop.run_in_executor(
            self.executor,
            lambda: self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results
            )
        )
        
        return results
    
    async def get_collection_count(self) -> int:
        """Get the total number of documents in the collection."""
        loop = asyncio.get_running_loop()
        count = await loop.run_in_executor(
            self.executor,
            lambda: self.collection.count()
        )
        return count
    
    def reset(self):
        """Reset the collection (use with caution)."""
        self.client.delete_collection(name=self.collection_name)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"hnsw:space": "cosine"}
        )


# Global database instance
vector_db = VectorDatabase()
