# Real-Time Streaming RAG Application - Architecture

## System Overview

This document provides a detailed architectural overview of the Real-Time Streaming RAG application.

```
┌──────────────────────────────────────────────────────────────────┐
│                         USER INTERFACE                            │
│                     React Frontend (Port 3000)                    │
│  ┌─────────────────┐  ┌──────────────────┐  ┌─────────────────┐ │
│  │ Query Component │  │ Document Upload  │  │ Stats Dashboard │ │
│  └────────┬────────┘  └────────┬─────────┘  └────────┬────────┘ │
└───────────┼──────────────────────┼──────────────────────┼─────────┘
            │ WebSocket            │ HTTP POST            │ HTTP GET
            │                      │                      │
┌───────────▼──────────────────────▼──────────────────────▼─────────┐
│                       BACKEND API LAYER                            │
│                   FastAPI Server (Port 8000)                       │
│  ┌──────────────────────────────────────────────────────────────┐ │
│  │  /query (WebSocket) │ /ingest (POST) │ /health │ /stats     │ │
│  └───────┬───────────────────┬────────────────────────────────┬─┘ │
│          │                   │                                │   │
│          │ RAG Service       │ Queue Publish                  │   │
│          │                   │                                │   │
│  ┌───────▼────────┐   ┌──────▼──────┐   ┌──────────────────┐ │   │
│  │ Retrieve       │   │   Redis     │   │   ChromaDB       │ │   │
│  │ + Generate     │◄──┤   Client    │   │   Query          │ │   │
│  └────────────────┘   └─────────────┘   └──────────────────┘ │   │
└────────────────────────────────┬──────────────────────────────────┘
                                 │
                          Redis Pub/Sub
                                 │
┌────────────────────────────────▼──────────────────────────────────┐
│                      MESSAGE QUEUE LAYER                           │
│                    Redis (Port 6379)                               │
│  ┌──────────────────────────────────────────────────────────────┐ │
│  │          ingestion_queue (Pub/Sub Channel)                   │ │
│  │          task:*:status (Task Status Keys)                    │ │
│  └───────────────────────────┬──────────────────────────────────┘ │
└───────────────────────────────┼────────────────────────────────────┘
                                │ Subscribe
┌───────────────────────────────▼────────────────────────────────────┐
│                      WORKER LAYER                                  │
│                 Background Worker Process                          │
│  ┌──────────────────────────────────────────────────────────────┐ │
│  │ 1. Receive Task → 2. Load Document → 3. Chunk Text          │ │
│  │ 4. Generate Embeddings → 5. Store in Vector DB              │ │
│  └───────────┬──────────────────────────────┬───────────────────┘ │
│              │ OpenAI API                   │ ChromaDB Write       │
└──────────────┼──────────────────────────────┼───────────────────────┘
               │                              │
     ┌─────────▼──────────┐        ┌─────────▼──────────┐
     │   OpenAI API       │        │    ChromaDB        │
     │ - Embeddings       │        │ Vector Database    │
     │ - Chat Completions │        │ (Persistent)       │
     └────────────────────┘        └────────────────────┘
```

## Component Details

### 1. Frontend (React)

**Technology**: React 18 with WebSocket API

**Components**:
- **QueryComponent**: Manages WebSocket connection and displays streaming responses
- **DocumentUpload**: Handles file selection and upload to backend
- **Stats**: Displays real-time system statistics

**Key Features**:
- Automatic WebSocket reconnection
- Real-time token rendering
- Citation display during streaming
- File upload with validation

### 2. Backend API (FastAPI)

**Technology**: FastAPI with async/await, uvicorn server

**Endpoints**:
- `GET /`: Root endpoint
- `GET /health`: Health check with service status
- `GET /stats`: System statistics
- `WebSocket /query`: Streaming RAG queries
- `POST /ingest`: Document upload
- `GET /ingest/status/{task_id}`: Task status polling

**Key Features**:
- Fully asynchronous request handling
- WebSocket connection management
- CORS middleware for frontend communication
- Structured logging with structlog

### 3. Message Queue (Redis)

**Technology**: Redis 7 with Pub/Sub

**Channels**:
- `ingestion_queue`: Document ingestion tasks

**Key Patterns**:
- `task:{task_id}:status`: Task status tracking

**Key Features**:
- Decouples API from document processing
- Enables horizontal scaling of workers
- Task status persistence

### 4. Background Worker

**Technology**: Python asyncio with Redis subscriber

**Process Flow**:
1. Subscribe to ingestion queue
2. Receive document task
3. Parse document (PDF/text)
4. Chunk into smaller pieces
5. Generate embeddings (OpenAI)
6. Store in vector database
7. Update task status

**Key Features**:
- Runs independently of API
- Graceful error handling
- Batch embedding generation

### 5. Vector Database (ChromaDB)

**Technology**: ChromaDB with persistent storage

**Collections**:
- `documents`: Main collection for all document chunks

**Storage**:
- Local file-based (production: use hosted solution)
- Persistent across restarts
- Supports semantic similarity search

### 6. External Services

**OpenAI API**:
- Embeddings: `text-embedding-ada-002`
- Chat: `gpt-3.5-turbo` with streaming
- Rate limiting handled with delays

## Data Flow

### Query Flow (Streaming Response)

```
1. User enters query in React frontend
   ↓
2. Frontend sends JSON via WebSocket: {"query": "..."}
   ↓
3. Backend receives query in /query endpoint
   ↓
4. RAG Service: Generate query embedding
   ↓
5. Vector DB: Search for similar document chunks
   ↓
6. RAG Service: Build context from retrieved chunks
   ↓
7. RAG Service: Stream citations to client
   ↓
8. OpenAI API: Generate streaming completion
   ↓
9. Backend: Forward tokens to client as received
   ↓
10. Frontend: Render tokens in real-time
```

### Document Ingestion Flow

```
1. User uploads document via React frontend
   ↓
2. Frontend sends multipart/form-data to /ingest
   ↓
3. Backend: Validate file, generate task_id
   ↓
4. Backend: Publish task to Redis queue
   ↓
5. Backend: Return task_id to frontend
   ↓
6. Worker: Receive task from Redis subscription
   ↓
7. Worker: Parse document content
   ↓
8. Worker: Chunk text with overlap
   ↓
9. Worker: Generate embeddings (OpenAI API)
   ↓
10. Worker: Store chunks + embeddings in ChromaDB
    ↓
11. Worker: Update task status to "completed"
    ↓
12. Frontend: Poll /ingest/status/{task_id}
    ↓
13. Frontend: Display completion message
```

## Scalability Considerations

### Horizontal Scaling

**Backend API**:
- Stateless design enables multiple instances
- Add load balancer (Nginx, AWS ALB)
- Scale based on CPU/memory usage

**Workers**:
- Multiple worker containers can subscribe to same queue
- Redis Pub/Sub distributes tasks
- Scale based on queue depth

**Redis**:
- Use managed Redis (ElastiCache, Azure Cache)
- Enable persistence (AOF, RDB)
- Consider Redis Cluster for high availability

**Vector Database**:
- For > 10K documents, migrate to hosted solution
- Options: Pinecone, Weaviate, Qdrant
- Implement sharding for large collections

### Performance Optimization

1. **Caching**:
   - Cache query results in Redis
   - TTL-based invalidation
   - Reduce duplicate OpenAI calls

2. **Connection Pooling**:
   - Reuse database connections
   - HTTP connection pooling for OpenAI
   - WebSocket connection limits

3. **Batch Processing**:
   - Batch embed multiple texts
   - Batch vector DB insertions
   - Reduce API call overhead

4. **Async Operations**:
   - All I/O operations use async/await
   - Non-blocking database queries
   - Concurrent task processing

## Security Considerations

### Current Implementation

- CORS configured for specific origins
- Environment-based configuration
- API key management via environment variables

### Production Requirements

1. **Authentication**:
   - JWT tokens for API access
   - OAuth 2.0 integration
   - Session management

2. **Authorization**:
   - Role-based access control
   - Document-level permissions
   - Rate limiting per user

3. **Data Security**:
   - HTTPS/WSS only
   - API key rotation
   - Secrets management (Vault, AWS Secrets Manager)

4. **Input Validation**:
   - File type validation
   - File size limits
   - Query sanitization

## Monitoring and Observability

### Implemented

- Structured logging (JSON format)
- Health check endpoints
- System statistics API

### Recommended

1. **Application Monitoring**:
   - APM (New Relic, Datadog)
   - Error tracking (Sentry)
   - Performance metrics

2. **Infrastructure Monitoring**:
   - Container metrics (Prometheus)
   - Visualization (Grafana)
   - Alerts (PagerDuty)

3. **Logging**:
   - Centralized logging (ELK stack)
   - Log aggregation
   - Log retention policies

## Technology Choices Rationale

### FastAPI
- Native async/await support
- Excellent WebSocket handling
- Automatic API documentation
- High performance

### React
- Component-based architecture
- Excellent WebSocket libraries
- Large ecosystem
- Easy to build UI

### Redis
- Fast, in-memory operations
- Pub/Sub for message queue
- Simple to deploy
- Lightweight

### ChromaDB
- Easy local development
- Python-native
- Persistent storage
- Good for prototyping

### OpenAI
- High-quality embeddings
- Streaming support
- Reliable API
- Good documentation

## Future Architecture Enhancements

1. **Multi-Tenancy**:
   - Separate collections per user
   - Namespace isolation
   - User-specific configurations

2. **Advanced RAG**:
   - Hybrid search (keyword + semantic)
   - Re-ranking retrieved results
   - Multi-stage retrieval
   - Query expansion

3. **Document Processing**:
   - OCR for images
   - Table extraction
   - Metadata extraction
   - Document versioning

4. **Real-Time Collaboration**:
   - Shared query sessions
   - Live document annotation
   - Team workspaces

---

This architecture is designed for:
- ✅ High performance (sub-500ms TTFT)
- ✅ Scalability (horizontal scaling)
- ✅ Reliability (graceful error handling)
- ✅ Maintainability (clean separation of concerns)
- ✅ Observability (structured logging, metrics)
