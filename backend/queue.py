"""Redis queue management for async task processing."""
import json
import asyncio
from typing import Optional, Callable, Any
import redis.asyncio as redis
from backend.config import settings
import structlog

logger = structlog.get_logger()


class RedisQueue:
    """Manages Redis-based message queue for document ingestion."""
    
    def __init__(self):
        """Initialize Redis connection."""
        self.redis_url = f"redis://{settings.redis_host}:{settings.redis_port}"
        self.client: Optional[redis.Redis] = None
        self.pubsub: Optional[redis.client.PubSub] = None
        self.ingestion_channel = "ingestion_queue"
    
    async def connect(self):
        """Establish Redis connection."""
        self.client = redis.from_url(
            self.redis_url,
            encoding="utf-8",
            decode_responses=False
        )
        logger.info("Connected to Redis", url=self.redis_url)
    
    async def disconnect(self):
        """Close Redis connection."""
        if self.client:
            await self.client.close()
            logger.info("Disconnected from Redis")
    
    async def publish_ingestion_task(self, task_data: dict) -> bool:
        """
        Publish a document ingestion task to the queue.
        
        Args:
            task_data: Dictionary containing task information
            
        Returns:
            True if published successfully
        """
        try:
            if not self.client:
                raise RuntimeError("Redis client is not connected")
            message = json.dumps(task_data)
            await self.client.publish(self.ingestion_channel, message)
            logger.info("Published ingestion task", filename=task_data.get("filename"))
            return True
        except Exception as e:
            logger.error("Failed to publish task", error=str(e))
            return False
    
    async def subscribe_to_ingestion_queue(self, callback: Callable[[dict], Any]):
        """
        Subscribe to the ingestion queue and process messages.
        
        Args:
            callback: Async function to call with each message
        """
        if not self.client:
            raise RuntimeError("Redis client is not connected")
        self.pubsub = self.client.pubsub()
        await self.pubsub.subscribe(self.ingestion_channel)
        
        logger.info("Subscribed to ingestion queue", channel=self.ingestion_channel)
        
        try:
            async for message in self.pubsub.listen():
                if message["type"] == "message":
                    try:
                        # Decode and parse the message
                        data = json.loads(message["data"].decode('utf-8'))
                        logger.info("Received ingestion task", task_id=data.get("task_id"))
                        
                        # Process the message with callback
                        await callback(data)
                        
                    except json.JSONDecodeError as e:
                        logger.error("Failed to decode message", error=str(e))
                    except Exception as e:
                        logger.error("Error processing message", error=str(e))
        except asyncio.CancelledError:
            logger.info("Subscription cancelled")
            raise
        finally:
            if self.pubsub:
                await self.pubsub.unsubscribe(self.ingestion_channel)
                await self.pubsub.close()
    
    async def set_task_status(self, task_id: str, status: str, details: Optional[dict] = None):
        """Store task status in Redis for tracking."""
        if not self.client:
            raise RuntimeError("Redis client is not connected")
        key = f"task:{task_id}:status"
        value = {
            "status": status,
            "details": details or {}
        }
        await self.client.set(key, json.dumps(value), ex=3600)  # Expire after 1 hour
    
    async def get_task_status(self, task_id: str) -> Optional[dict]:
        """Retrieve task status from Redis."""
        if not self.client:
            raise RuntimeError("Redis client is not connected")
        key = f"task:{task_id}:status"
        value = await self.client.get(key)
        if value:
            return json.loads(value.decode('utf-8'))
        return None


# Global Redis queue instance
redis_queue = RedisQueue()
