# Sample Documents for Testing

This directory contains sample documents for testing the RAG application.

## Usage

1. Start the application:
```bash
docker-compose up -d
```

2. Upload a sample document:
```bash
curl -X POST http://localhost:8000/ingest \
  -F "file=@sample_ml.txt"
```

3. Query the document:
- Open http://localhost:3000
- Ask: "What is machine learning?"
- View the streaming response with citations

## Creating Your Own Test Documents

You can create any text file (.txt), PDF (.pdf), or Markdown (.md) file and upload it through:
- The web interface at http://localhost:3000
- The API endpoint `/ingest`

## Best Practices

- Keep documents focused on specific topics
- Use clear, concise language
- Documents work best between 500-5000 words
- Larger documents will be automatically chunked
