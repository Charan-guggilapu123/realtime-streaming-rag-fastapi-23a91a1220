# Quick Start Guide

Get your Real-Time Streaming RAG application running in 5 minutes!

## Prerequisites

- Docker Desktop installed and running
- OpenAI API key ([Get one here](https://platform.openai.com/api-keys))
- At least 2GB free RAM
- Internet connection

## Step-by-Step Setup

### 1. Configure Environment (1 minute)

```bash
# Navigate to project directory
cd realtime-streaming-rag-fastapi-23a91a1220

# Create .env file
cp .env.example .env
```

Open `.env` in a text editor and add your OpenAI API key:
```
OPENAI_API_KEY=sk-your-actual-api-key-here
```

### 2. Start the Application (2 minutes)

```bash
# Build and start all services
docker-compose up --build -d

# Wait 30 seconds for services to initialize
# Windows PowerShell:
Start-Sleep -Seconds 30

# Check if services are healthy
docker-compose ps
```

You should see all services running:
- `streaming-rag-backend` - Running on port 8000
- `streaming-rag-worker` - Processing documents
- `streaming-rag-frontend` - Running on port 3000
- `streaming-rag-redis` - Message queue

### 3. Verify Installation (1 minute)

```bash
# Check backend health
curl http://localhost:8000/health

# Should return: {"status":"healthy",...}
```

Open your browser to http://localhost:3000 - you should see the application!

### 4. Upload Your First Document (1 minute)

**Option A: Using the Web Interface**
1. Go to http://localhost:3000
2. Click on the "Upload Documents" section
3. Select a file (try `sample_documents/sample_ml.txt`)
4. Click "Upload Document"
5. Wait 5-10 seconds for processing

**Option B: Using Command Line**
```bash
# Upload sample document
curl -X POST http://localhost:8000/ingest \
  -F "file=@sample_documents/sample_ml.txt"
```

### 5. Ask Your First Question (30 seconds)

1. In the web interface, type a question in the query box:
   - "What is machine learning?"
   - "Explain supervised learning"
   - "What are the applications of AI?"

2. Click "Ask" and watch the response stream in real-time!

3. Notice the source citations appearing during the stream

## What's Happening Behind the Scenes?

1. **Document Upload**: Your document is sent to the backend API
2. **Queue**: The backend publishes the document to Redis
3. **Worker Processing**: 
   - Worker receives the task
   - Parses the document
   - Chunks it into smaller pieces
   - Generates embeddings for each chunk
   - Stores in ChromaDB vector database
4. **Query Processing**:
   - Your question is embedded
   - Similar chunks are retrieved from ChromaDB
   - Context is sent to OpenAI
   - Response streams back token-by-token

## Common First-Time Issues

### "Connection refused" Error
**Cause**: Services not fully started yet
**Solution**: Wait 30-60 seconds, then retry

### WebSocket Connection Failed
**Cause**: Backend not ready
**Solution**: 
```bash
# Check backend logs
docker-compose logs backend

# Restart if needed
docker-compose restart backend
```

### "Invalid API Key" Error
**Cause**: OpenAI API key not set or invalid
**Solution**: 
1. Check `.env` file has correct API key
2. Restart services: `docker-compose restart`

### Document Upload Shows Error
**Cause**: Worker not processing
**Solution**: 
```bash
# Check worker logs
docker-compose logs worker

# Restart worker
docker-compose restart worker
```

## Quick Tips

### View Real-Time Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f backend
docker-compose logs -f worker
```

### Reset Everything
```bash
# Stop and remove all data
docker-compose down -v

# Start fresh
docker-compose up --build -d
```

### Stop the Application
```bash
# Stop but keep data
docker-compose stop

# Stop and remove containers
docker-compose down
```

### Restart After Changes
```bash
# Rebuild and restart
docker-compose up --build -d
```

## Testing Your Setup

### 1. Check All Endpoints
```bash
# Root
curl http://localhost:8000/

# Health
curl http://localhost:8000/health

# Stats
curl http://localhost:8000/stats

# Frontend
curl http://localhost:3000
```

### 2. Run Unit Tests
```bash
docker-compose exec backend pytest tests/ -v
```

### 3. Run Benchmarks
```bash
# From project root
python tests/benchmark.py
```

## Next Steps

1. **Upload More Documents**: Try different file types (.txt, .pdf, .md)
2. **Experiment with Queries**: Ask complex, multi-part questions
3. **Monitor Performance**: Check the Stats dashboard
4. **Read Full Documentation**: See [README.md](README.md)
5. **Explore API**: Visit http://localhost:8000/docs

## Performance Expectations

- **Time-to-First-Token**: < 500ms
- **Document Processing**: 5-10 seconds for typical documents
- **Concurrent Users**: Supports 10+ users simultaneously
- **Success Rate**: 99%+ for valid queries

## Getting Help

1. Check [README.md](README.md) for detailed documentation
2. Review [TROUBLESHOOTING](#common-first-time-issues)
3. Check logs: `docker-compose logs -f`
4. Open an issue on GitHub

## Stopping the Application

When you're done:

```bash
# Stop services but keep data
docker-compose stop

# Or stop and remove everything
docker-compose down

# Remove data volumes too (complete cleanup)
docker-compose down -v
```

## What You've Accomplished

✅ Deployed a production-grade RAG application
✅ Set up real-time WebSocket streaming
✅ Configured async document processing
✅ Implemented vector database for semantic search
✅ Created a decoupled, scalable architecture

## Architecture You've Deployed

```
Your Browser (Frontend)
    ↓ WebSocket
FastAPI Backend (Port 8000)
    ↓ Redis Pub/Sub
Background Worker
    ↓
ChromaDB Vector Database
```

Congratulations! Your Real-Time Streaming RAG application is now running. 🎉

---

**Total Setup Time**: ~5 minutes
**Difficulty**: Easy with Docker
**Next**: Explore the full [README.md](README.md) for advanced features
