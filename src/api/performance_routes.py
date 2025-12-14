"""API routes for performance monitoring and metrics"""

from fastapi import APIRouter, HTTPException, Query
from typing import Optional
import structlog

from src.services.performance_monitoring_service import performance_monitor

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/performance", tags=["performance"])


@router.get("/documents/{document_id}")
async def get_document_performance(document_id: str):
    """
    Get performance metrics for a specific document.
    
    Requirement 10.1, 10.2: Track processing time per document
    """
    metrics = performance_monitor.get_document_metrics(document_id)
    
    if not metrics:
        raise HTTPException(
            status_code=404,
            detail=f"No performance metrics found for document {document_id}"
        )
    
    return {
        "document_id": document_id,
        "operation_id": metrics.operation_id,
        "start_time": metrics.start_time.isoformat(),
        "end_time": metrics.end_time.isoformat() if metrics.end_time else None,
        "duration_seconds": metrics.duration_seconds,
        "duration_minutes": metrics.duration_seconds / 60 if metrics.duration_seconds else None,
        "status": metrics.status,
        "metadata": metrics.metadata
    }


@router.get("/properties/{property_id}")
async def get_property_performance(property_id: str):
    """
    Get performance metrics for a specific property.
    
    Requirement 10.1, 10.2: Track processing time per property
    """
    metrics = performance_monitor.get_property_metrics(property_id)
    
    if not metrics:
        raise HTTPException(
            status_code=404,
            detail=f"No performance metrics found for property {property_id}"
        )
    
    return {
        "property_id": property_id,
        "operation_id": metrics.operation_id,
        "start_time": metrics.start_time.isoformat(),
        "end_time": metrics.end_time.isoformat() if metrics.end_time else None,
        "duration_seconds": metrics.duration_seconds,
        "duration_minutes": metrics.duration_seconds / 60 if metrics.duration_seconds else None,
        "status": metrics.status,
        "document_count": metrics.metadata.get("document_count", 0),
        "metadata": metrics.metadata
    }


@router.get("/properties/{property_id}/summary")
async def get_property_performance_summary(property_id: str):
    """
    Get comprehensive performance summary for a property.
    Includes threshold validation and performance rating.
    
    Requirements 10.1, 10.2: Performance tracking with thresholds
    """
    summary = performance_monitor.get_property_performance_summary(property_id)
    
    if summary.get("status") == "not_found":
        raise HTTPException(
            status_code=404,
            detail=f"No performance metrics found for property {property_id}"
        )
    
    return summary


@router.get("/properties/{property_id}/thresholds")
async def check_property_thresholds(property_id: str):
    """
    Check if property processing meets performance thresholds.
    
    Requirements 10.1, 10.2:
    - <50 documents: target <10 minutes
    - 50-200 documents: target <30 minutes
    """
    result = performance_monitor.check_performance_thresholds(property_id)
    
    if result.get("status") == "not_found":
        raise HTTPException(
            status_code=404,
            detail=f"No performance metrics found for property {property_id}"
        )
    
    return result


@router.get("/agents/{agent_name}")
async def get_agent_performance(agent_name: str):
    """
    Get aggregated performance metrics for a specific agent.
    
    Returns statistics on agent processing times.
    """
    metrics = performance_monitor.get_agent_metrics(agent_name)
    
    if metrics["total_operations"] == 0:
        raise HTTPException(
            status_code=404,
            detail=f"No performance metrics found for agent {agent_name}"
        )
    
    return metrics


@router.get("/agents")
async def get_all_agents_performance():
    """
    Get performance dashboard for all agents.
    
    Returns comprehensive metrics for monitoring agent performance.
    """
    dashboard = performance_monitor.get_agent_performance_dashboard()
    
    if dashboard["total_agents"] == 0:
        return {
            "message": "No agent metrics available",
            "agents": {},
            "total_agents": 0
        }
    
    return dashboard


@router.get("/system")
async def get_system_performance(
    time_window_hours: int = Query(default=24, ge=1, le=168)
):
    """
    Get system-wide performance summary.
    
    Args:
        time_window_hours: Time window for metrics (1-168 hours, default 24)
    
    Returns:
        System performance statistics including success rates and operation counts
    """
    summary = performance_monitor.get_system_performance_summary(time_window_hours)
    
    return summary


@router.get("/dashboard")
async def get_performance_dashboard():
    """
    Get comprehensive performance dashboard.
    
    Combines system, agent, and recent operation metrics.
    """
    system_summary = performance_monitor.get_system_performance_summary(24)
    agent_dashboard = performance_monitor.get_agent_performance_dashboard()
    
    return {
        "system": system_summary,
        "agents": agent_dashboard,
        "timestamp": performance_monitor.get_system_performance_summary(1).get("timestamp")
    }


@router.post("/cleanup")
async def cleanup_old_metrics(
    retention_days: int = Query(default=7, ge=1, le=90)
):
    """
    Clean up old performance metrics.
    
    Args:
        retention_days: Number of days to retain (1-90, default 7)
    
    Returns:
        Number of metrics cleared
    """
    cleared_count = performance_monitor.clear_old_metrics(retention_days)
    
    return {
        "message": "Old metrics cleared successfully",
        "cleared_count": cleared_count,
        "retention_days": retention_days
    }
