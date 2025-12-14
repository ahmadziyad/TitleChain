"""Tests for performance monitoring and parallel processing"""

import pytest
import asyncio
from datetime import datetime

from src.services.performance_monitoring_service import (
    PerformanceMonitor,
    ProcessingMetrics
)
from src.services.parallel_processing_service import (
    WorkerPool,
    ParallelDocumentProcessor
)
from src.services.progress_service import ProgressTracker


class TestPerformanceMonitor:
    """Test performance monitoring service"""
    
    def test_start_operation(self):
        """Test starting a performance tracking operation"""
        monitor = PerformanceMonitor()
        
        metrics = monitor.start_operation(
            operation_id="test_op_1",
            operation_type="document",
            entity_id="doc_123",
            metadata={"test": "data"}
        )
        
        assert metrics.operation_id == "test_op_1"
        assert metrics.operation_type == "document"
        assert metrics.entity_id == "doc_123"
        assert metrics.status == "in_progress"
        assert metrics.metadata["test"] == "data"
    
    def test_complete_operation(self):
        """Test completing a performance tracking operation"""
        monitor = PerformanceMonitor()
        
        # Start operation
        monitor.start_operation(
            operation_id="test_op_2",
            operation_type="document",
            entity_id="doc_456"
        )
        
        # Complete operation
        metrics = monitor.complete_operation("test_op_2", status="completed")
        
        assert metrics is not None
        assert metrics.status == "completed"
        assert metrics.duration_seconds is not None
        assert metrics.duration_seconds >= 0
    
    def test_get_document_metrics(self):
        """Test retrieving document metrics"""
        monitor = PerformanceMonitor()
        
        # Start and complete operation
        monitor.start_operation(
            operation_id="test_op_3",
            operation_type="document",
            entity_id="doc_789"
        )
        monitor.complete_operation("test_op_3")
        
        # Retrieve metrics
        metrics = monitor.get_document_metrics("doc_789")
        
        assert metrics is not None
        assert metrics.entity_id == "doc_789"
        assert metrics.status == "completed"
    
    def test_property_performance_summary(self):
        """Test property performance summary"""
        monitor = PerformanceMonitor()
        
        # Start and complete property operation
        monitor.start_operation(
            operation_id="test_prop_1",
            operation_type="property",
            entity_id="prop_123",
            metadata={"document_count": 25}
        )
        monitor.complete_operation("test_prop_1")
        
        # Get summary
        summary = monitor.get_property_performance_summary("prop_123")
        
        assert summary["property_id"] == "prop_123"
        assert summary["document_count"] == 25
        assert summary["threshold_category"] == "small"
        assert summary["target_duration_minutes"] == 10
        assert "actual_duration_seconds" in summary
    
    def test_check_performance_thresholds(self):
        """Test performance threshold checking"""
        monitor = PerformanceMonitor()
        
        # Create property with 45 documents (should be <10 minutes)
        monitor.start_operation(
            operation_id="test_prop_2",
            operation_type="property",
            entity_id="prop_456",
            metadata={"document_count": 45}
        )
        monitor.complete_operation("test_prop_2")
        
        # Check thresholds
        result = monitor.check_performance_thresholds("prop_456")
        
        assert result["property_id"] == "prop_456"
        assert result["document_count"] == 45
        assert "meets_threshold" in result
        assert "recommendations" in result


class TestWorkerPool:
    """Test worker pool for parallel processing"""
    
    @pytest.mark.asyncio
    async def test_submit_async_task(self):
        """Test submitting async task to worker pool"""
        pool = WorkerPool(max_workers=2)
        
        async def sample_task(value):
            await asyncio.sleep(0.1)
            return value * 2
        
        result = await pool.submit_async_task("task_1", sample_task, 5)
        
        assert result == 10
        
        await pool.shutdown()
    
    @pytest.mark.asyncio
    async def test_map_tasks(self):
        """Test mapping tasks across multiple items"""
        pool = WorkerPool(max_workers=2)
        
        async def process_item(item):
            await asyncio.sleep(0.05)
            return item * 2
        
        items = [1, 2, 3, 4, 5]
        results = await pool.map_tasks(process_item, items)
        
        assert len(results) == 5
        assert results == [2, 4, 6, 8, 10]
        
        await pool.shutdown()
    
    @pytest.mark.asyncio
    async def test_parallel_processing_efficiency(self):
        """Test that parallel processing is faster than sequential"""
        pool = WorkerPool(max_workers=4)
        
        async def slow_task(item):
            await asyncio.sleep(0.1)
            return item
        
        items = list(range(8))
        
        # Parallel processing
        start_time = datetime.utcnow()
        results = await pool.map_tasks(slow_task, items)
        parallel_duration = (datetime.utcnow() - start_time).total_seconds()
        
        assert len(results) == 8
        # With 4 workers and 8 items, should take ~0.2s (2 batches)
        # Sequential would take ~0.8s
        assert parallel_duration < 0.5
        
        await pool.shutdown()


class TestParallelDocumentProcessor:
    """Test parallel document processing service"""
    
    @pytest.mark.asyncio
    async def test_process_documents_parallel(self):
        """Test processing multiple documents in parallel"""
        pool = WorkerPool(max_workers=2)
        processor = ParallelDocumentProcessor(pool)
        
        async def process_doc(doc_id):
            await asyncio.sleep(0.05)
            return {"document_id": doc_id, "status": "processed"}
        
        document_ids = ["doc_1", "doc_2", "doc_3", "doc_4"]
        
        result = await processor.process_documents_parallel(
            property_id="prop_123",
            document_ids=document_ids,
            process_func=process_doc,
            max_concurrent=2
        )
        
        assert result["property_id"] == "prop_123"
        assert result["total_documents"] == 4
        assert result["successful"] == 4
        assert result["failed"] == 0
        assert "duration_seconds" in result
        assert "throughput" in result
        
        await pool.shutdown()
    
    @pytest.mark.asyncio
    async def test_process_independent_documents(self):
        """Test processing independent documents concurrently"""
        pool = WorkerPool(max_workers=3)
        processor = ParallelDocumentProcessor(pool)
        
        async def process_doc(doc_id):
            await asyncio.sleep(0.05)
            return f"processed_{doc_id}"
        
        document_ids = ["doc_1", "doc_2", "doc_3"]
        
        result = await processor.process_independent_documents(
            property_id="prop_456",
            document_ids=document_ids,
            process_func=process_doc
        )
        
        assert result["total_documents"] == 3
        assert result["successful"] == 3
        
        await pool.shutdown()


class TestProgressTracker:
    """Test progress tracking service"""
    
    def test_initialize_progress(self):
        """Test initializing progress tracking"""
        tracker = ProgressTracker()
        
        tracker.initialize_progress(
            document_id="doc_123",
            property_id="prop_456",
            total_steps=5
        )
        
        progress = tracker.get_progress("doc_123")
        
        assert progress is not None
        assert progress["document_id"] == "doc_123"
        assert progress["property_id"] == "prop_456"
        assert progress["total_steps"] == 5
        assert progress["percentage"] == 0
    
    def test_update_progress(self):
        """Test updating progress"""
        tracker = ProgressTracker()
        
        tracker.initialize_progress("doc_123", "prop_456", total_steps=4)
        
        # Update to 50%
        progress = tracker.update_progress(
            document_id="doc_123",
            completed_steps=2,
            current_stage="processing"
        )
        
        assert progress["percentage"] == 50
        assert progress["current_stage"] == "processing"
    
    def test_progress_milestones(self):
        """Test progress milestone tracking"""
        tracker = ProgressTracker()
        
        tracker.initialize_progress("doc_123", "prop_456", total_steps=4)
        
        # Progress through milestones
        tracker.update_progress("doc_123", 1, "stage1")  # 25%
        tracker.update_progress("doc_123", 2, "stage2")  # 50%
        tracker.update_progress("doc_123", 3, "stage3")  # 75%
        tracker.update_progress("doc_123", 4, "stage4")  # 100%
        
        progress = tracker.get_progress("doc_123")
        assert progress["percentage"] == 100
    
    def test_get_property_progress(self):
        """Test getting aggregated property progress"""
        tracker = ProgressTracker()
        
        # Initialize multiple documents for same property
        tracker.initialize_progress("doc_1", "prop_123", total_steps=4)
        tracker.initialize_progress("doc_2", "prop_123", total_steps=4)
        tracker.initialize_progress("doc_3", "prop_123", total_steps=4)
        
        # Update progress
        tracker.update_progress("doc_1", 4, "completed", status="completed")
        tracker.update_progress("doc_2", 2, "processing")
        tracker.update_progress("doc_3", 1, "processing")
        
        # Get property progress
        property_progress = tracker.get_property_progress("prop_123")
        
        assert property_progress["property_id"] == "prop_123"
        assert property_progress["total_documents"] == 3
        assert property_progress["completed_documents"] == 1
        assert property_progress["processing_documents"] == 2
