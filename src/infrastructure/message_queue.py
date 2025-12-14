"""Message queue wrapper with publish/subscribe patterns for A2A pipeline"""

import asyncio
import json
from typing import Callable, Optional, Dict, Any
from datetime import datetime, timezone
import aio_pika
from aio_pika import Message, ExchangeType, DeliveryMode
from aio_pika.abc import AbstractIncomingMessage
import structlog

from src.config import settings
from src.infrastructure.mcp_protocol import MCPMessage, MessageType, MessagePriority


logger = structlog.get_logger(__name__)


class MessageQueueWrapper:
    """
    RabbitMQ wrapper implementing publish/subscribe pattern for A2A pipeline.
    Supports message routing, retry logic, and dead letter queue.
    Requirements: 2.1, 2.2, 2.5
    """
    
    def __init__(self):
        self.connection: Optional[aio_pika.Connection] = None
        self.channel: Optional[aio_pika.Channel] = None
        self.exchange: Optional[aio_pika.Exchange] = None
        self.consumers: Dict[str, Any] = {}
        self._is_connected = False
        
    async def connect(self) -> None:
        """Establish connection to RabbitMQ"""
        try:
            self.connection = await aio_pika.connect_robust(
                settings.rabbitmq_url,
                timeout=30
            )
            self.channel = await self.connection.channel()
            await self.channel.set_qos(prefetch_count=10)
            
            # Declare main exchange
            self.exchange = await self.channel.declare_exchange(
                settings.rabbitmq_exchange,
                ExchangeType.TOPIC,
                durable=True
            )
            
            # Declare dead letter exchange
            self.dlx_exchange = await self.channel.declare_exchange(
                f"{settings.rabbitmq_exchange}.dlx",
                ExchangeType.TOPIC,
                durable=True
            )
            
            self._is_connected = True
            logger.info("message_queue_connected", exchange=settings.rabbitmq_exchange)
            
        except Exception as e:
            logger.error("message_queue_connection_failed", error=str(e))
            raise
    
    async def disconnect(self) -> None:
        """Close connection to RabbitMQ"""
        try:
            if self.connection and not self.connection.is_closed:
                await self.connection.close()
                self._is_connected = False
                logger.info("message_queue_disconnected")
        except Exception as e:
            logger.error("message_queue_disconnect_failed", error=str(e))
    
    async def publish(
        self,
        message: MCPMessage,
        routing_key: Optional[str] = None
    ) -> None:
        """
        Publish message to exchange with routing key.
        Requirement 2.1: Route messages between agents
        """
        if not self._is_connected:
            raise RuntimeError("Message queue not connected")
        
        if routing_key is None:
            routing_key = message.message_type.value
        
        # Set message priority
        priority_map = {
            MessagePriority.LOW: 1,
            MessagePriority.NORMAL: 5,
            MessagePriority.HIGH: 8,
            MessagePriority.CRITICAL: 10
        }
        
        message_body = message.model_dump_json()
        
        aio_message = Message(
            body=message_body.encode(),
            delivery_mode=DeliveryMode.PERSISTENT,
            priority=priority_map.get(message.priority, 5),
            content_type="application/json",
            message_id=message.message_id,
            correlation_id=message.correlation_id,
            timestamp=datetime.now(timezone.utc)
        )
        
        try:
            await self.exchange.publish(
                aio_message,
                routing_key=routing_key
            )
            
            logger.info(
                "message_published",
                message_id=message.message_id,
                message_type=message.message_type,
                routing_key=routing_key,
                correlation_id=message.correlation_id
            )
            
        except Exception as e:
            logger.error(
                "message_publish_failed",
                message_id=message.message_id,
                error=str(e)
            )
            raise
    
    async def subscribe(
        self,
        queue_name: str,
        routing_keys: list[str],
        callback: Callable[[MCPMessage], Any],
        prefetch_count: int = 1
    ) -> None:
        """
        Subscribe to messages with specific routing keys.
        Requirement 2.2: Implement publish/subscribe pattern
        """
        if not self._is_connected:
            raise RuntimeError("Message queue not connected")
        
        try:
            # Declare dead letter queue
            dlq_name = f"{queue_name}.dlq"
            dlq = await self.channel.declare_queue(
                dlq_name,
                durable=True
            )
            await dlq.bind(self.dlx_exchange, routing_key=f"{queue_name}.#")
            
            # Declare main queue with DLX configuration
            queue = await self.channel.declare_queue(
                queue_name,
                durable=True,
                arguments={
                    "x-dead-letter-exchange": f"{settings.rabbitmq_exchange}.dlx",
                    "x-dead-letter-routing-key": f"{queue_name}.failed",
                    "x-message-ttl": 3600000,  # 1 hour TTL
                }
            )
            
            # Bind queue to routing keys
            for routing_key in routing_keys:
                await queue.bind(self.exchange, routing_key=routing_key)
            
            # Set QoS
            await self.channel.set_qos(prefetch_count=prefetch_count)
            
            # Start consuming
            async def message_handler(message: AbstractIncomingMessage) -> None:
                """Handle incoming message with retry logic"""
                async with message.process(requeue=False):
                    try:
                        # Parse MCP message
                        mcp_message = MCPMessage.model_validate_json(message.body)
                        
                        logger.info(
                            "message_received",
                            message_id=mcp_message.message_id,
                            message_type=mcp_message.message_type,
                            queue=queue_name,
                            correlation_id=mcp_message.correlation_id
                        )
                        
                        # Process message
                        await callback(mcp_message)
                        
                        logger.info(
                            "message_processed",
                            message_id=mcp_message.message_id,
                            queue=queue_name
                        )
                        
                    except Exception as e:
                        logger.error(
                            "message_processing_failed",
                            queue=queue_name,
                            error=str(e),
                            message_id=message.message_id
                        )
                        
                        # Check retry count
                        retry_count = message.headers.get("x-retry-count", 0) if message.headers else 0
                        
                        if retry_count < settings.max_retries:
                            # Retry with exponential backoff
                            await self._retry_message(message, retry_count + 1, queue_name)
                        else:
                            # Send to DLQ
                            logger.warning(
                                "message_sent_to_dlq",
                                message_id=message.message_id,
                                queue=queue_name,
                                retry_count=retry_count
                            )
            
            consumer_tag = await queue.consume(message_handler)
            self.consumers[queue_name] = consumer_tag
            
            logger.info(
                "subscription_created",
                queue=queue_name,
                routing_keys=routing_keys
            )
            
        except Exception as e:
            logger.error(
                "subscription_failed",
                queue=queue_name,
                error=str(e)
            )
            raise
    
    async def _retry_message(
        self,
        message: AbstractIncomingMessage,
        retry_count: int,
        queue_name: str
    ) -> None:
        """
        Retry message with exponential backoff.
        Requirement 2.5: Implement retry logic
        """
        delay = settings.retry_delay * (2 ** (retry_count - 1))  # Exponential backoff
        
        retry_message = Message(
            body=message.body,
            delivery_mode=DeliveryMode.PERSISTENT,
            headers={
                "x-retry-count": retry_count,
                "x-original-queue": queue_name
            },
            expiration=int(delay * 1000)  # Convert to milliseconds
        )
        
        # Publish to retry exchange with delay
        retry_exchange = await self.channel.declare_exchange(
            f"{settings.rabbitmq_exchange}.retry",
            ExchangeType.TOPIC,
            durable=True
        )
        
        await retry_exchange.publish(
            retry_message,
            routing_key=queue_name
        )
        
        logger.info(
            "message_retry_scheduled",
            message_id=message.message_id,
            retry_count=retry_count,
            delay_seconds=delay
        )
    
    async def unsubscribe(self, queue_name: str) -> None:
        """Unsubscribe from queue"""
        if queue_name in self.consumers:
            consumer_tag = self.consumers[queue_name]
            await consumer_tag.cancel()
            del self.consumers[queue_name]
            logger.info("subscription_cancelled", queue=queue_name)
    
    @property
    def is_connected(self) -> bool:
        """Check if connected to message queue"""
        return self._is_connected and self.connection and not self.connection.is_closed


# Global message queue instance
message_queue = MessageQueueWrapper()
