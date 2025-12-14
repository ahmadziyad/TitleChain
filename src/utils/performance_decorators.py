"""Decorators and utilities for automatic performance tracking"""

import functools
from typing import Callable, Any, Optional
import asyncio
import structlog

from src.services.performance_monitoring_service import performance_monitor

logger = structlog.get_logger(__name__)


def track_document_processing(func: Callable) -> Callable:
    """
    Decorator to automatically track document processing performance.
    
    Usage:
        @track_document_processing
        async def process_document(document_id: str, ...):
            ...
    """
    @functools.wraps(func)
    async def wrapper(*args, **kwargs) -> Any:
        # Extract document_id from args or kwargs
        document_id = kwargs.get("document_id") or (args[0] if args else None)
        
        if not document_id:
            logger.warning("track_document_processing: document_id not found")
            return await func(*args, **kwargs)
        
        # Start tracking
        operation_id = f"doc_{document_id}_{func.__name__}"
        performance_monitor.start_operation(
            operation_id=operation_id,
            operation_type="document",
            entity_id=document_id,
            metadata={"function": func.__name__}
        )
        
        try:
            result = await func(*args, **kwargs)
            performance_monitor.complete_operation(operation_id, status="completed")
            return result
        except Exception as e:
            performance_monitor.complete_operation(
                operation_id,
                status="failed",
                metadata={"error": str(e)}
            )
            raise
    
    return wrapper


def track_property_processing(func: Callable) -> Callable:
    """
    Decorator to automatically track property processing performance.
    
    Usage:
        @track_property_processing
        async def process_property(property_id: str, ...):
            ...
    """
    @functools.wraps(func)
    async def wrapper(*args, **kwargs) -> Any:
        # Extract property_id from args or kwargs
        property_id = kwargs.get("property_id") or (args[0] if args else None)
        
        if not property_id:
            logger.warning("track_property_processing: property_id not found")
            return await func(*args, **kwargs)
        
        # Extract document count if available
        document_count = kwargs.get("document_count", 0)
        
        # Start tracking
        operation_id = f"prop_{property_id}_{func.__name__}"
        performance_monitor.start_operation(
            operation_id=operation_id,
            operation_type="property",
            entity_id=property_id,
            metadata={
                "function": func.__name__,
                "document_count": document_count
            }
        )
        
        try:
            result = await func(*args, **kwargs)
            performance_monitor.complete_operation(operation_id, status="completed")
            return result
        except Exception as e:
            performance_monitor.complete_operation(
                operation_id,
                status="failed",
                metadata={"error": str(e)}
            )
            raise
    
    return wrapper


def track_agent_processing(agent_name: str) -> Callable:
    """
    Decorator to automatically track agent processing performance.
    
    Usage:
        @track_agent_processing("ocr_agent")
        async def process_message(message):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            # Generate operation ID
            operation_id = f"agent_{agent_name}_{id(args)}"
            
            # Start tracking
            performance_monitor.start_operation(
                operation_id=operation_id,
                operation_type="agent",
                entity_id=agent_name,
                metadata={"function": func.__name__}
            )
            
            try:
                result = await func(*args, **kwargs)
                performance_monitor.complete_operation(operation_id, status="completed")
                return result
            except Exception as e:
                performance_monitor.complete_operation(
                    operation_id,
                    status="failed",
                    metadata={"error": str(e)}
                )
                raise
        
        return wrapper
    return decorator


class PerformanceContext:
    """
    Context manager for tracking performance of code blocks.
    
    Usage:
        async with PerformanceContext("operation_name", "document", doc_id):
            # code to track
            ...
    """
    
    def __init__(
        self,
        operation_name: str,
        operation_type: str,
        entity_id: str,
        metadata: Optional[dict] = None
    ):
        self.operation_id = f"{operation_type}_{entity_id}_{operation_name}"
        self.operation_type = operation_type
        self.entity_id = entity_id
        self.metadata = metadata or {}
        self.metadata["operation_name"] = operation_name
    
    async def __aenter__(self):
        performance_monitor.start_operation(
            operation_id=self.operation_id,
            operation_type=self.operation_type,
            entity_id=self.entity_id,
            metadata=self.metadata
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if exc_type is None:
            performance_monitor.complete_operation(self.operation_id, status="completed")
        else:
            performance_monitor.complete_operation(
                self.operation_id,
                status="failed",
                metadata={"error": str(exc_val)}
            )
        return False


def track_sync_operation(
    operation_name: str,
    operation_type: str,
    entity_id: str
) -> Callable:
    """
    Decorator for tracking synchronous operations.
    
    Usage:
        @track_sync_operation("extract_text", "document", doc_id)
        def extract_text(document):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            operation_id = f"{operation_type}_{entity_id}_{operation_name}"
            
            performance_monitor.start_operation(
                operation_id=operation_id,
                operation_type=operation_type,
                entity_id=entity_id,
                metadata={"function": func.__name__}
            )
            
            try:
                result = func(*args, **kwargs)
                performance_monitor.complete_operation(operation_id, status="completed")
                return result
            except Exception as e:
                performance_monitor.complete_operation(
                    operation_id,
                    status="failed",
                    metadata={"error": str(e)}
                )
                raise
        
        return wrapper
    return decorator
