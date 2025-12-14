"""Performance monitoring service for tracking processing times and metrics"""

from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from collections import defaultdict
import statistics
import structlog

logger = structlog.get_logger(__name__)


@dataclass
class ProcessingMetrics:
    """Metrics for a single processing operation"""
    operation_id: str
    operation_type: str  # document, property, agent
    entity_id: str  # document_id, property_id, or agent_name
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_seconds: Optional[float] = None
    status: str = "in_progress"  # in_progress, completed, failed
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def complete(self, status: str = "completed") -> None:
        """Mark operation as complete and calculate duration"""
        self.end_time = datetime.utcnow()
        self.duration_seconds = (self.end_time - self.start_time).total_seconds()
        self.status = status


class PerformanceMonitor:
    """
    Performance monitoring service for tracking processing times.
    
    Requirements:
    - Requirement 10.1: Track processing time for <50 documents (target: <10 minutes)
    - Requirement 10.2: Track processing time for 50-200 documents (target: <30 minutes)
    - Requirement 10.3: Monitor parallel processing efficiency
    """
    
    def __init__(self):
        # Active operations being tracked
        self._active_operations: Dict[str, ProcessingMetrics] = {}
        
        # Completed operations history
        self._completed_operations: List[ProcessingMetrics] = []
        
        # Agent-specific metrics
        self._agent_metrics: Dict[str, List[float]] = defaultdict(list)
        
        # Document processing metrics
        self._document_metrics: Dict[str, ProcessingMetrics] = {}
        
        # Property processing metrics
        self._property_metrics: Dict[str, ProcessingMetrics] = {}
        
        logger.info("performance_monitor_initialized")
    
    def start_operation(
        self,
        operation_id: str,
        operation_type: str,
        entity_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ProcessingMetrics:
        """
        Start tracking a processing operation.
        
        Args:
            operation_id: Unique operation identifier
            operation_type: Type of operation (document, property, agent)
            entity_id: ID of entity being processed
            metadata: Additional metadata
            
        Returns:
            ProcessingMetrics object
        """
        metrics = ProcessingMetrics(
            operation_id=operation_id,
            operation_type=operation_type,
            entity_id=entity_id,
            start_time=datetime.utcnow(),
            metadata=metadata or {}
        )
        
        self._active_operations[operation_id] = metrics
        
        logger.info(
            "operation_started",
            operation_id=operation_id,
            operation_type=operation_type,
            entity_id=entity_id
        )
        
        return metrics
    
    def complete_operation(
        self,
        operation_id: str,
        status: str = "completed",
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[ProcessingMetrics]:
        """
        Complete a processing operation and calculate metrics.
        
        Args:
            operation_id: Operation identifier
            status: Final status (completed, failed)
            metadata: Additional metadata to add
            
        Returns:
            ProcessingMetrics object or None if not found
        """
        if operation_id not in self._active_operations:
            logger.warning(
                "operation_not_found",
                operation_id=operation_id
            )
            return None
        
        metrics = self._active_operations[operation_id]
        metrics.complete(status)
        
        if metadata:
            metrics.metadata.update(metadata)
        
        # Move to completed operations
        del self._active_operations[operation_id]
        self._completed_operations.append(metrics)
        
        # Store in type-specific metrics
        if metrics.operation_type == "document":
            self._document_metrics[metrics.entity_id] = metrics
        elif metrics.operation_type == "property":
            self._property_metrics[metrics.entity_id] = metrics
        elif metrics.operation_type == "agent":
            self._agent_metrics[metrics.entity_id].append(metrics.duration_seconds)
        
        logger.info(
            "operation_completed",
            operation_id=operation_id,
            operation_type=metrics.operation_type,
            entity_id=metrics.entity_id,
            duration_seconds=metrics.duration_seconds,
            status=status
        )
        
        return metrics
    
    def get_document_metrics(self, document_id: str) -> Optional[ProcessingMetrics]:
        """
        Get processing metrics for a specific document.
        
        Requirement 10.1, 10.2: Track processing time per document
        """
        return self._document_metrics.get(document_id)
    
    def get_property_metrics(self, property_id: str) -> Optional[ProcessingMetrics]:
        """
        Get processing metrics for a specific property.
        
        Requirement 10.1, 10.2: Track processing time per property
        """
        return self._property_metrics.get(property_id)
    
    def get_agent_metrics(self, agent_name: str) -> Dict[str, Any]:
        """
        Get aggregated metrics for a specific agent.
        
        Returns statistics on agent processing times.
        """
        processing_times = self._agent_metrics.get(agent_name, [])
        
        if not processing_times:
            return {
                "agent_name": agent_name,
                "total_operations": 0,
                "avg_duration_seconds": 0,
                "min_duration_seconds": 0,
                "max_duration_seconds": 0,
                "median_duration_seconds": 0
            }
        
        return {
            "agent_name": agent_name,
            "total_operations": len(processing_times),
            "avg_duration_seconds": statistics.mean(processing_times),
            "min_duration_seconds": min(processing_times),
            "max_duration_seconds": max(processing_times),
            "median_duration_seconds": statistics.median(processing_times),
            "stdev_duration_seconds": statistics.stdev(processing_times) if len(processing_times) > 1 else 0
        }
    
    def get_property_performance_summary(
        self,
        property_id: str
    ) -> Dict[str, Any]:
        """
        Get comprehensive performance summary for a property.
        
        Requirements 10.1, 10.2: Performance tracking and thresholds
        """
        property_metrics = self.get_property_metrics(property_id)
        
        if not property_metrics:
            return {
                "property_id": property_id,
                "status": "not_found",
                "message": "No metrics found for property"
            }
        
        # Get all document metrics for this property
        document_count = property_metrics.metadata.get("document_count", 0)
        
        # Determine performance threshold based on document count
        if document_count < 50:
            target_minutes = 10
            threshold_category = "small"
        elif document_count <= 200:
            target_minutes = 30
            threshold_category = "large"
        else:
            target_minutes = 60
            threshold_category = "extra_large"
        
        target_seconds = target_minutes * 60
        
        # Calculate performance metrics
        duration = property_metrics.duration_seconds or 0
        within_threshold = duration <= target_seconds
        performance_ratio = (duration / target_seconds) * 100 if target_seconds > 0 else 0
        
        return {
            "property_id": property_id,
            "document_count": document_count,
            "threshold_category": threshold_category,
            "target_duration_minutes": target_minutes,
            "actual_duration_seconds": duration,
            "actual_duration_minutes": duration / 60,
            "within_threshold": within_threshold,
            "performance_ratio_percent": performance_ratio,
            "status": property_metrics.status,
            "start_time": property_metrics.start_time.isoformat(),
            "end_time": property_metrics.end_time.isoformat() if property_metrics.end_time else None
        }
    
    def get_system_performance_summary(
        self,
        time_window_hours: int = 24
    ) -> Dict[str, Any]:
        """
        Get system-wide performance summary.
        
        Args:
            time_window_hours: Time window for metrics (default 24 hours)
            
        Returns:
            System performance statistics
        """
        cutoff_time = datetime.utcnow() - timedelta(hours=time_window_hours)
        
        # Filter recent operations
        recent_ops = [
            op for op in self._completed_operations
            if op.start_time >= cutoff_time
        ]
        
        if not recent_ops:
            return {
                "time_window_hours": time_window_hours,
                "total_operations": 0,
                "message": "No operations in time window"
            }
        
        # Calculate statistics by operation type
        by_type = defaultdict(list)
        for op in recent_ops:
            if op.duration_seconds:
                by_type[op.operation_type].append(op.duration_seconds)
        
        type_stats = {}
        for op_type, durations in by_type.items():
            type_stats[op_type] = {
                "count": len(durations),
                "avg_duration_seconds": statistics.mean(durations),
                "min_duration_seconds": min(durations),
                "max_duration_seconds": max(durations),
                "median_duration_seconds": statistics.median(durations)
            }
        
        # Calculate success rate
        total_ops = len(recent_ops)
        successful_ops = sum(1 for op in recent_ops if op.status == "completed")
        success_rate = (successful_ops / total_ops * 100) if total_ops > 0 else 0
        
        return {
            "time_window_hours": time_window_hours,
            "total_operations": total_ops,
            "successful_operations": successful_ops,
            "failed_operations": total_ops - successful_ops,
            "success_rate_percent": success_rate,
            "operations_by_type": type_stats,
            "active_operations": len(self._active_operations)
        }
    
    def get_agent_performance_dashboard(self) -> Dict[str, Any]:
        """
        Get performance dashboard for all agents.
        
        Returns comprehensive agent metrics for monitoring.
        """
        agent_stats = {}
        
        for agent_name in self._agent_metrics.keys():
            agent_stats[agent_name] = self.get_agent_metrics(agent_name)
        
        return {
            "agents": agent_stats,
            "total_agents": len(agent_stats),
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def check_performance_thresholds(
        self,
        property_id: str
    ) -> Dict[str, Any]:
        """
        Check if property processing meets performance thresholds.
        
        Requirements 10.1, 10.2: Validate against performance targets
        """
        summary = self.get_property_performance_summary(property_id)
        
        if summary.get("status") == "not_found":
            return summary
        
        # Determine if thresholds are met
        within_threshold = summary["within_threshold"]
        document_count = summary["document_count"]
        actual_minutes = summary["actual_duration_minutes"]
        target_minutes = summary["target_duration_minutes"]
        
        # Generate recommendations
        recommendations = []
        if not within_threshold:
            recommendations.append(
                f"Processing exceeded target by {actual_minutes - target_minutes:.1f} minutes"
            )
            recommendations.append("Consider increasing parallel processing workers")
            recommendations.append("Review agent processing times for bottlenecks")
        else:
            recommendations.append("Processing completed within performance targets")
        
        return {
            "property_id": property_id,
            "document_count": document_count,
            "meets_threshold": within_threshold,
            "target_minutes": target_minutes,
            "actual_minutes": actual_minutes,
            "performance_rating": "excellent" if summary["performance_ratio_percent"] < 80 else
                                 "good" if summary["performance_ratio_percent"] < 100 else
                                 "needs_improvement",
            "recommendations": recommendations
        }
    
    def clear_old_metrics(self, days: int = 7) -> int:
        """
        Clear metrics older than specified days.
        
        Args:
            days: Number of days to retain
            
        Returns:
            Number of metrics cleared
        """
        cutoff_time = datetime.utcnow() - timedelta(days=days)
        
        original_count = len(self._completed_operations)
        self._completed_operations = [
            op for op in self._completed_operations
            if op.start_time >= cutoff_time
        ]
        
        cleared_count = original_count - len(self._completed_operations)
        
        logger.info(
            "old_metrics_cleared",
            cleared_count=cleared_count,
            retention_days=days
        )
        
        return cleared_count


# Global performance monitor instance
performance_monitor = PerformanceMonitor()
