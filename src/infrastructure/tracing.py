"""Distributed tracing and logging infrastructure for A2A pipeline"""

import sys
import logging
from typing import Any, Dict, Optional
from datetime import datetime, timezone
import structlog
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

from src.config import settings


def configure_logging() -> None:
    """
    Configure structured logging with structlog.
    Requirement 2.5: Distributed tracing and logging
    """
    
    # Configure structlog processors
    shared_processors = [
        structlog.contextvars.merge_contextvars,
        structlog.stdlib.add_log_level,
        structlog.stdlib.add_logger_name,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
    ]
    
    if settings.environment == "development":
        # Pretty console output for development
        processors = shared_processors + [
            structlog.dev.ConsoleRenderer()
        ]
    else:
        # JSON output for production
        processors = shared_processors + [
            structlog.processors.dict_tracebacks,
            structlog.processors.JSONRenderer()
        ]
    
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )
    
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, settings.log_level.upper())
    )


def configure_tracing() -> None:
    """
    Configure OpenTelemetry distributed tracing.
    Requirement 2.5: Distributed tracing
    """
    
    if not settings.enable_tracing:
        return
    
    # Create resource with service information
    resource = Resource.create({
        "service.name": settings.app_name,
        "service.version": settings.app_version,
        "deployment.environment": settings.environment
    })
    
    # Create tracer provider
    tracer_provider = TracerProvider(resource=resource)
    
    # Add console exporter for development
    if settings.environment == "development":
        console_exporter = ConsoleSpanExporter()
        tracer_provider.add_span_processor(
            BatchSpanProcessor(console_exporter)
        )
    
    # Set global tracer provider
    trace.set_tracer_provider(tracer_provider)


def instrument_fastapi(app: Any) -> None:
    """
    Instrument FastAPI application with OpenTelemetry.
    Requirement 2.5: API tracing
    """
    
    if settings.enable_tracing:
        FastAPIInstrumentor.instrument_app(app)


class TracingContext:
    """Context manager for distributed tracing spans"""
    
    def __init__(self, span_name: str, attributes: Optional[Dict[str, Any]] = None):
        self.span_name = span_name
        self.attributes = attributes or {}
        self.tracer = trace.get_tracer(__name__)
        self.span = None
    
    def __enter__(self):
        self.span = self.tracer.start_span(self.span_name)
        
        # Add attributes to span
        for key, value in self.attributes.items():
            self.span.set_attribute(key, str(value))
        
        return self.span
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            # Record exception in span
            self.span.record_exception(exc_val)
            self.span.set_attribute("error", True)
        
        self.span.end()


class MessageTracer:
    """
    Tracer for MCP messages in A2A pipeline.
    Tracks message flow across agents.
    """
    
    def __init__(self):
        self.tracer = trace.get_tracer(__name__)
    
    def trace_message_publish(
        self,
        message_id: str,
        message_type: str,
        source_agent: str,
        correlation_id: str
    ) -> None:
        """Trace message publication"""
        
        with self.tracer.start_as_current_span("message.publish") as span:
            span.set_attribute("message.id", message_id)
            span.set_attribute("message.type", message_type)
            span.set_attribute("message.source_agent", source_agent)
            span.set_attribute("message.correlation_id", correlation_id)
            span.set_attribute("timestamp", datetime.now(timezone.utc).isoformat())
    
    def trace_message_receive(
        self,
        message_id: str,
        message_type: str,
        target_agent: str,
        correlation_id: str
    ) -> None:
        """Trace message reception"""
        
        with self.tracer.start_as_current_span("message.receive") as span:
            span.set_attribute("message.id", message_id)
            span.set_attribute("message.type", message_type)
            span.set_attribute("message.target_agent", target_agent)
            span.set_attribute("message.correlation_id", correlation_id)
            span.set_attribute("timestamp", datetime.now(timezone.utc).isoformat())
    
    def trace_message_process(
        self,
        message_id: str,
        agent_name: str,
        correlation_id: str,
        processing_time: float,
        success: bool
    ) -> None:
        """Trace message processing"""
        
        with self.tracer.start_as_current_span("message.process") as span:
            span.set_attribute("message.id", message_id)
            span.set_attribute("agent.name", agent_name)
            span.set_attribute("message.correlation_id", correlation_id)
            span.set_attribute("processing.time_ms", processing_time * 1000)
            span.set_attribute("processing.success", success)
            span.set_attribute("timestamp", datetime.now(timezone.utc).isoformat())


# Global tracer instance
message_tracer = MessageTracer()


def get_logger(name: str) -> structlog.BoundLogger:
    """Get a structured logger instance"""
    return structlog.get_logger(name)


def add_log_context(**kwargs) -> None:
    """Add context variables to all subsequent log messages"""
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(**kwargs)


def clear_log_context() -> None:
    """Clear all context variables"""
    structlog.contextvars.clear_contextvars()
