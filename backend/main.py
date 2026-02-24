"""Main FastAPI application with WebSocket support."""
import asyncio
import uuid
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import structlog

from backend.config import settings
from backend.queue import redis_queue
from backend.rag_service import rag_service
from backend.database import vector_db

# Configure structured logging
structlog.configure(
    processors=[
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.JSONRenderer()
    ]
)

logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup and shutdown events."""
    # Startup
    logger.info("Starting application", environment=settings.environment)
    await redis_queue.connect()
    logger.info("Application started successfully")
    
    yield
    
    # Shutdown
    logger.info("Shutting down application")
    await redis_queue.disconnect()
    logger.info("Application shut down successfully")


# Create FastAPI application
app = FastAPI(
    title="Real-Time Streaming RAG API",
    description="A real-time RAG application with streaming responses and async document ingestion",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Real-Time Streaming RAG API",
        "version": "1.0.0",
        "status": "operational"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    try:
        # Check Redis connection
        if redis_queue.client:
            await redis_queue.client.ping()
        
        # Check vector database
        doc_count = await vector_db.get_collection_count()
        
        return {
            "status": "healthy",
            "redis": "connected",
            "vector_db": "connected",
            "document_count": doc_count
        }
    except Exception as e:
        logger.error("Health check failed", error=str(e))
        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "error": str(e)
            }
        )


@app.post("/ingest")
async def ingest_document(file: UploadFile = File(...)):
    """
    Ingest a new document into the knowledge base.
    
    The document is added to the message queue for async processing.
    """
    try:
        # Validate file type
        allowed_types = ["text/plain", "application/pdf", "text/markdown"]
        if file.content_type not in allowed_types and not file.filename.endswith(('.txt', '.pdf', '.md')):
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file type: {file.content_type}. Allowed: {allowed_types}"
            )
        
        # Read file content
        content = await file.read()
        
        # Generate task ID
        task_id = str(uuid.uuid4())
        
        # Create task data
        task_data = {
            "task_id": task_id,
            "filename": file.filename,
            "content_type": file.content_type,
            "content": content.hex(),  # Convert bytes to hex string for JSON serialization
            "size": len(content)
        }
        
        # Publish to queue
        success = await redis_queue.publish_ingestion_task(task_data)
        
        if not success:
            raise HTTPException(status_code=500, detail="Failed to queue document for processing")
        
        # Set initial task status
        await redis_queue.set_task_status(
            task_id,
            "queued",
            {"filename": file.filename, "size": len(content)}
        )
        
        logger.info("Document queued for ingestion", task_id=task_id, filename=file.filename)
        
        return {
            "message": "Document ingestion initiated",
            "task_id": task_id,
            "filename": file.filename,
            "status": "queued"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Error ingesting document", error=str(e))
        raise HTTPException(status_code=500, detail=f"Error processing document: {str(e)}")


@app.get("/ingest/status/{task_id}")
async def get_ingestion_status(task_id: str):
    """Get the status of a document ingestion task."""
    status = await redis_queue.get_task_status(task_id)
    
    if not status:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return status


@app.websocket("/query")
async def websocket_query_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for streaming RAG queries.
    
    Protocol:
    - Client sends: {"query": "user question"}
    - Server streams: {"type": "status|citations|token|done|error", "payload": ...}
    """
    await websocket.accept()
    logger.info("WebSocket connection established")
    
    try:
        while True:
            # Receive query from client
            data = await websocket.receive_json()
            query = data.get("query", "").strip()
            
            if not query:
                await websocket.send_json({
                    "type": "error",
                    "payload": "Query cannot be empty"
                })
                continue
            
            logger.info("Processing query", query=query[:100])
            
            # Stream the RAG response
            async for message in rag_service.process_query_stream(query):
                await websocket.send_json(message)
                
                # Small delay to prevent overwhelming the client
                await asyncio.sleep(0.01)
    
    except WebSocketDisconnect:
        logger.info("WebSocket connection closed by client")
    
    except Exception as e:
        logger.error("WebSocket error", error=str(e))
        try:
            await websocket.send_json({
                "type": "error",
                "payload": f"Server error: {str(e)}"
            })
        except:
            pass
    
    finally:
        logger.info("WebSocket connection terminated")


@app.get("/stats")
async def get_stats():
    """Get system statistics."""
    doc_count = await vector_db.get_collection_count()
    
    return {
        "total_documents": doc_count,
        "vector_db_path": settings.vector_db_path,
        "llm_model": settings.llm_model,
        "embedding_model": settings.embedding_model
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host=settings.backend_host,
        port=settings.backend_port,
        reload=settings.environment == "development"
    )
