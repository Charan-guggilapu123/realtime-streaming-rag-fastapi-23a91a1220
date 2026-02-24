"""Tests for the main FastAPI application."""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, AsyncMock
from backend.main import app


@pytest.fixture
def client():
    """Test client fixture."""
    return TestClient(app)


def test_root_endpoint(client):
    """Test the root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    assert "message" in response.json()


def test_health_check(client):
    """Test the health check endpoint."""
    with patch('backend.main.redis_queue') as mock_redis:
        with patch('backend.main.vector_db') as mock_db:
            mock_redis.client.ping = AsyncMock()
            mock_db.get_collection_count = AsyncMock(return_value=10)
            
            response = client.get("/health")
            assert response.status_code == 200


def test_stats_endpoint(client):
    """Test the stats endpoint."""
    with patch('backend.main.vector_db') as mock_db:
        mock_db.get_collection_count = AsyncMock(return_value=5)
        
        response = client.get("/stats")
        assert response.status_code == 200
        data = response.json()
        assert "total_documents" in data
