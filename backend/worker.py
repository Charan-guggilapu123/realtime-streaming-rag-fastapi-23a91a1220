"""Background worker for processing document ingestion tasks."""
import asyncio
import signal
import sys
from backend.config import settings
from backend.queue import redis_queue
from backend.database import vector_db
from backend.embeddings import embedding_service
from backend.document_processor import document_processor
import structlog

# Configure structured logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer()
    ]
)

logger = structlog.get_logger()


class IngestionWorker:
    """Worker that processes document ingestion tasks from the queue."""
    
    def __init__(self):
        """Initialize the worker."""
        self.running = False
    
    async def process_ingestion_task(self, task_data: dict):
        """
        Process a single document ingestion task.
        
        Args:
            task_data: Dictionary containing task information
        """
        task_id = task_data.get("task_id")
        filename = task_data.get("filename")
        content_type = task_data.get("content_type")
        content_hex = task_data.get("content")
        
        logger.info("Processing ingestion task", task_id=task_id, filename=filename)
        
        try:
            # Update status to processing
            await redis_queue.set_task_status(task_id, "processing", {"filename": filename})
            
            # Convert hex string back to bytes
            content = bytes.fromhex(content_hex)
            
            # Process document into chunks
            chunks = await document_processor.process_document(
                file_content=content,
                filename=filename,
                file_type=content_type
            )
            
            logger.info("Document chunked", task_id=task_id, num_chunks=len(chunks))
            
            # Extract texts and metadatas
            texts = [chunk["text"] for chunk in chunks]
            metadatas = [chunk["metadata"] for chunk in chunks]
            
            # Generate embeddings in batches to avoid rate limits
            batch_size = 100
            all_embeddings = []
            
            for i in range(0, len(texts), batch_size):
                batch_texts = texts[i:i + batch_size]
                batch_embeddings = await embedding_service.generate_embeddings(batch_texts)
                all_embeddings.extend(batch_embeddings)
                
                # Small delay to avoid rate limiting
                if i + batch_size < len(texts):
                    await asyncio.sleep(0.5)
            
            logger.info("Embeddings generated", task_id=task_id, num_embeddings=len(all_embeddings))
            
            # Add to vector database
            doc_ids = await vector_db.add_documents(
                texts=texts,
                embeddings=all_embeddings,
                metadatas=metadatas
            )
            
            logger.info(
                "Documents added to vector database",
                task_id=task_id,
                num_documents=len(doc_ids)
            )
            
            # Update status to completed
            await redis_queue.set_task_status(
                task_id,
                "completed",
                {
                    "filename": filename,
                    "chunks_processed": len(chunks),
                    "document_ids": doc_ids[:5]  # Store first 5 IDs as sample
                }
            )
            
            logger.info("Task completed successfully", task_id=task_id)
            
        except Exception as e:
            logger.error("Error processing task", task_id=task_id, error=str(e))
            
            # Update status to failed
            try:
                await redis_queue.set_task_status(
                    task_id,
                    "failed",
                    {"filename": filename, "error": str(e)}
                )
            except:
                pass
    
    async def start(self):
        """Start the worker and begin processing tasks."""
        self.running = True
        logger.info("Starting ingestion worker")
        
        # Connect to Redis
        await redis_queue.connect()
        
        logger.info("Worker ready to process tasks")
        
        # Subscribe to ingestion queue
        try:
            await redis_queue.subscribe_to_ingestion_queue(self.process_ingestion_task)
        except asyncio.CancelledError:
            logger.info("Worker cancelled")
        finally:
            await redis_queue.disconnect()
    
    def stop(self):
        """Stop the worker gracefully."""
        logger.info("Stopping worker")
        self.running = False


# Global worker instance
worker = IngestionWorker()


async def main():
    """Main entry point for the worker."""
    # Setup signal handlers for graceful shutdown
    def signal_handler(sig, frame):
        logger.info("Received shutdown signal", signal=sig)
        worker.stop()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Start worker
    await worker.start()


if __name__ == "__main__":
    asyncio.run(main())
