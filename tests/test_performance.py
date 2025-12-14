"""
Performance tests for title chain automation system.

Tests processing time requirements:
- Requirement 10.1: <50 documents should complete in <10 minutes
- Requirement 10.2: 50-200 documents should complete in <30 minutes
- Requirement 10.3: Parallel processing efficiency
"""

import pytest
import asyncio
from datetime import datetime
from typing import List, Dict, Any
import sys
import os

# Add src to path for direct imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import directly from module files to avoid __init__.py service initialization
import importlib.util

# Load performance_monitoring_service module
perf_spec = importlib.util.spec_from_file_location(
    "performance_monitoring_service",
    os.path.join(os.path.dirname(__file__), '..', 'src', 'services', 'performance_monitoring_service.py')
)
perf_module = importlib.util.module_from_spec(perf_spec)
perf_spec.loader.exec_module(perf_module)

PerformanceMonitor = perf_module.PerformanceMonitor
ProcessingMetrics = perf_module.ProcessingMetrics

# Load parallel_processing_service module
parallel_spec = importlib.util.spec_from_file_location(
    "parallel_processing_service",
    os.path.join(os.path.dirname(__file__), '..', 'src', 'services', 'parallel_processing_service.py')
)
parallel_module = importlib.util.module_from_spec(parallel_spec)
sys.modules['src.config'] = type('obj', (object,), {'settings': type('obj', (object,), {'max_workers': 4})()})()
parallel_spec.loader.exec_module(parallel_module)

WorkerPool = parallel_module.WorkerPool
ParallelDocumentProcessor = parallel_module.ParallelDocumentProcessor


class TestSmallPropertyPerformance:
    """
    Test performance for properties with <50 documents.
    Requirement 10.1: Target <10 minutes processing time
    """
    
    @pytest.mark.asyncio
    async def test_small_property_processing_time(self):
        """Test that <50 documents complete within 10 minutes"""
        monitor = PerformanceMonitor()
        pool = WorkerPool(max_workers=4)
        processor = ParallelDocumentProcessor(pool)
        
        # Simulate processing 45 documents
        document_count = 45
        property_id = "test_prop_small"
        
        # Start property tracking
        monitor.start_operation(
            operation_id=f"prop_{property_id}",
            operation_type="property",
            entity_id=property_id,
            metadata={"document_count": document_count}
        )
        
        # Simulate document processing (fast mock)
        async def process_document(doc_id: str) -> Dict[str, Any]:
            """Simulate document processing"""
            await asyncio.sleep(0.01)  # Simulate minimal processing
            return {"document_id": doc_id, "status": "completed"}
        
        document_ids = [f"doc_{i}" for i in range(document_count)]
        
        start_time = datetime.utcnow()
        result = await processor.process_documents_parallel(
            property_id=property_id,
            document_ids=document_ids,
            process_func=process_document,
            max_concurrent=4
        )
        duration = (datetime.utcnow() - start_time).total_seconds()
        
        # Complete property tracking
        monitor.complete_operation(f"prop_{property_id}")
        
        # Verify results
        assert result["total_documents"] == document_count
        assert result["successful"] == document_count
        
        # Check performance threshold (10 minutes = 600 seconds)
        target_seconds = 600
        assert duration < target_seconds, (
            f"Processing {document_count} documents took {duration:.2f}s, "
            f"exceeds target of {target_seconds}s"
        )
        
        # Verify performance summary
        summary = monitor.get_property_performance_summary(property_id)
        assert summary["document_count"] == document_count
        assert summary["threshold_category"] == "small"
        assert summary["target_duration_minutes"] == 10
        
        await pool.shutdown()
    
    @pytest.mark.asyncio
    async def test_small_property_with_realistic_timing(self):
        """Test small property with more realistic processing times"""
        monitor = PerformanceMonitor()
        pool = WorkerPool(max_workers=4)
        processor = ParallelDocumentProcessor(pool)
        
        document_count = 30
        property_id = "test_prop_small_realistic"
        
        monitor.start_operation(
            operation_id=f"prop_{property_id}",
            operation_type="property",
            entity_id=property_id,
            metadata={"document_count": document_count}
        )
        
        # Simulate more realistic processing (2 seconds per document sequentially)
        # With 4 workers, should take ~15 seconds for 30 documents
        async def process_document(doc_id: str) -> Dict[str, Any]:
            await asyncio.sleep(0.5)  # Simulate realistic processing
            return {"document_id": doc_id, "status": "completed"}
        
        document_ids = [f"doc_{i}" for i in range(document_count)]
        
        start_time = datetime.utcnow()
        result = await processor.process_documents_parallel(
            property_id=property_id,
            document_ids=document_ids,
            process_func=process_document,
            max_concurrent=4
        )
        duration = (datetime.utcnow() - start_time).total_seconds()
        
        monitor.complete_operation(f"prop_{property_id}")
        
        # Verify parallel processing efficiency
        # Sequential would take 30 * 0.5 = 15 seconds
        # With 4 workers, should take ~4 seconds (30/4 * 0.5)
        sequential_time = document_count * 0.5
        expected_parallel_time = (document_count / 4) * 0.5
        
        assert result["successful"] == document_count
        assert duration < sequential_time * 0.5, (
            f"Parallel processing not efficient: {duration:.2f}s vs "
            f"expected ~{expected_parallel_time:.2f}s"
        )
        
        # Still well under 10 minute threshold
        assert duration < 600
        
        await pool.shutdown()


class TestLargePropertyPerformance:
    """
    Test performance for properties with 50-200 documents.
    Requirement 10.2: Target <30 minutes processing time
    """
    
    @pytest.mark.asyncio
    async def test_large_property_processing_time(self):
        """Test that 50-200 documents complete within 30 minutes"""
        monitor = PerformanceMonitor()
        pool = WorkerPool(max_workers=8)
        processor = ParallelDocumentProcessor(pool)
        
        # Test with 100 documents
        document_count = 100
        property_id = "test_prop_large"
        
        monitor.start_operation(
            operation_id=f"prop_{property_id}",
            operation_type="property",
            entity_id=property_id,
            metadata={"document_count": document_count}
        )
        
        async def process_document(doc_id: str) -> Dict[str, Any]:
            await asyncio.sleep(0.02)  # Simulate processing
            return {"document_id": doc_id, "status": "completed"}
        
        document_ids = [f"doc_{i}" for i in range(document_count)]
        
        start_time = datetime.utcnow()
        result = await processor.process_documents_parallel(
            property_id=property_id,
            document_ids=document_ids,
            process_func=process_document,
            max_concurrent=8
        )
        duration = (datetime.utcnow() - start_time).total_seconds()
        
        monitor.complete_operation(f"prop_{property_id}")
        
        # Verify results
        assert result["total_documents"] == document_count
        assert result["successful"] == document_count
        
        # Check performance threshold (30 minutes = 1800 seconds)
        target_seconds = 1800
        assert duration < target_seconds, (
            f"Processing {document_count} documents took {duration:.2f}s, "
            f"exceeds target of {target_seconds}s"
        )
        
        # Verify performance summary
        summary = monitor.get_property_performance_summary(property_id)
        assert summary["document_count"] == document_count
        assert summary["threshold_category"] == "large"
        assert summary["target_duration_minutes"] == 30
        
        await pool.shutdown()
    
    @pytest.mark.asyncio
    async def test_large_property_boundary_cases(self):
        """Test boundary cases: 50 and 200 documents"""
        monitor = PerformanceMonitor()
        pool = WorkerPool(max_workers=8)
        processor = ParallelDocumentProcessor(pool)
        
        # Test both boundaries
        test_cases = [
            (50, "test_prop_50"),
            (200, "test_prop_200")
        ]
        
        for document_count, property_id in test_cases:
            monitor.start_operation(
                operation_id=f"prop_{property_id}",
                operation_type="property",
                entity_id=property_id,
                metadata={"document_count": document_count}
            )
            
            async def process_document(doc_id: str) -> Dict[str, Any]:
                await asyncio.sleep(0.01)
                return {"document_id": doc_id, "status": "completed"}
            
            document_ids = [f"doc_{i}" for i in range(document_count)]
            
            start_time = datetime.utcnow()
            result = await processor.process_documents_parallel(
                property_id=property_id,
                document_ids=document_ids,
                process_func=process_document,
                max_concurrent=8
            )
            duration = (datetime.utcnow() - start_time).total_seconds()
            
            monitor.complete_operation(f"prop_{property_id}")
            
            # Verify results
            assert result["total_documents"] == document_count
            assert result["successful"] == document_count
            
            # Check 30 minute threshold
            assert duration < 1800, (
                f"Processing {document_count} documents took {duration:.2f}s"
            )
            
            # Verify threshold check
            threshold_check = monitor.check_performance_thresholds(property_id)
            assert threshold_check["meets_threshold"] is True
        
        await pool.shutdown()


class TestParallelProcessingEfficiency:
    """
    Test parallel processing efficiency.
    Requirement 10.3: Process documents in parallel when dependencies allow
    """
    
    @pytest.mark.asyncio
    async def test_parallel_vs_sequential_speedup(self):
        """Test that parallel processing provides significant speedup"""
        pool = WorkerPool(max_workers=4)
        processor = ParallelDocumentProcessor(pool)
        
        document_count = 20
        processing_time_per_doc = 0.1  # 100ms per document
        
        async def process_document(doc_id: str) -> Dict[str, Any]:
            await asyncio.sleep(processing_time_per_doc)
            return {"document_id": doc_id, "status": "completed"}
        
        document_ids = [f"doc_{i}" for i in range(document_count)]
        
        # Parallel processing
        start_time = datetime.utcnow()
        result = await processor.process_documents_parallel(
            property_id="test_parallel",
            document_ids=document_ids,
            process_func=process_document,
            max_concurrent=4
        )
        parallel_duration = (datetime.utcnow() - start_time).total_seconds()
        
        # Calculate expected times
        sequential_time = document_count * processing_time_per_doc
        expected_parallel_time = (document_count / 4) * processing_time_per_doc
        
        # Verify speedup
        speedup = sequential_time / parallel_duration
        
        assert result["successful"] == document_count
        assert speedup > 2.5, (
            f"Parallel speedup {speedup:.2f}x is insufficient. "
            f"Expected >2.5x with 4 workers"
        )
        
        # Verify parallel time is close to expected
        assert parallel_duration < expected_parallel_time * 1.5, (
            f"Parallel processing took {parallel_duration:.2f}s, "
            f"expected ~{expected_parallel_time:.2f}s"
        )
        
        await pool.shutdown()
    
    @pytest.mark.asyncio
    async def test_worker_pool_utilization(self):
        """Test that worker pool is efficiently utilized"""
        pool = WorkerPool(max_workers=8)
        processor = ParallelDocumentProcessor(pool)
        
        # Process 32 documents (4 batches of 8)
        document_count = 32
        
        async def process_document(doc_id: str) -> Dict[str, Any]:
            await asyncio.sleep(0.1)
            return {"document_id": doc_id, "status": "completed"}
        
        document_ids = [f"doc_{i}" for i in range(document_count)]
        
        start_time = datetime.utcnow()
        result = await processor.process_documents_parallel(
            property_id="test_utilization",
            document_ids=document_ids,
            process_func=process_document,
            max_concurrent=8
        )
        duration = (datetime.utcnow() - start_time).total_seconds()
        
        # With 8 workers and 32 documents, should take ~4 batches * 0.1s = 0.4s
        expected_time = (document_count / 8) * 0.1
        
        assert result["successful"] == document_count
        assert duration < expected_time * 1.5, (
            f"Worker pool not efficiently utilized: {duration:.2f}s vs "
            f"expected ~{expected_time:.2f}s"
        )
        
        # Verify throughput
        throughput = result["throughput"]
        expected_throughput = document_count / expected_time
        
        assert throughput > expected_throughput * 0.6, (
            f"Throughput {throughput:.2f} docs/s is too low"
        )
        
        await pool.shutdown()
    
    @pytest.mark.asyncio
    async def test_independent_document_processing(self):
        """Test processing independent documents concurrently"""
        pool = WorkerPool(max_workers=6)
        processor = ParallelDocumentProcessor(pool)
        
        document_count = 24
        
        async def process_document(doc_id: str) -> Dict[str, Any]:
            await asyncio.sleep(0.05)
            return {"document_id": doc_id, "status": "completed"}
        
        document_ids = [f"doc_{i}" for i in range(document_count)]
        
        start_time = datetime.utcnow()
        result = await processor.process_independent_documents(
            property_id="test_independent",
            document_ids=document_ids,
            process_func=process_document
        )
        duration = (datetime.utcnow() - start_time).total_seconds()
        
        # All documents should be processed in parallel
        # With 6 workers, 24 documents should take ~4 batches * 0.05s = 0.2s
        expected_time = (document_count / 6) * 0.05
        
        assert result["successful"] == document_count
        assert duration < expected_time * 2, (
            f"Independent processing inefficient: {duration:.2f}s"
        )
        
        await pool.shutdown()
    
    @pytest.mark.asyncio
    async def test_dependent_document_processing(self):
        """Test processing documents with dependencies in groups"""
        pool = WorkerPool(max_workers=4)
        processor = ParallelDocumentProcessor(pool)
        
        # 3 groups of documents (simulating dependency groups)
        document_groups = [
            [f"group1_doc_{i}" for i in range(8)],
            [f"group2_doc_{i}" for i in range(8)],
            [f"group3_doc_{i}" for i in range(8)]
        ]
        
        async def process_document(doc_id: str) -> Dict[str, Any]:
            await asyncio.sleep(0.05)
            return {"document_id": doc_id, "status": "completed"}
        
        start_time = datetime.utcnow()
        result = await processor.process_dependent_documents(
            property_id="test_dependent",
            document_groups=document_groups,
            process_func=process_document
        )
        duration = (datetime.utcnow() - start_time).total_seconds()
        
        # Groups processed sequentially, documents within group in parallel
        # 3 groups * (8 docs / 4 workers) * 0.05s = 3 * 2 * 0.05 = 0.3s
        expected_time = len(document_groups) * (8 / 4) * 0.05
        
        assert result["total_documents"] == 24
        assert result["successful"] == 24
        assert duration < expected_time * 2, (
            f"Dependent processing inefficient: {duration:.2f}s"
        )
        
        await pool.shutdown()


class TestPerformanceMonitoring:
    """Test performance monitoring and metrics collection"""
    
    def test_performance_threshold_validation_small(self):
        """Test performance threshold validation for small properties"""
        monitor = PerformanceMonitor()
        
        # Simulate processing 40 documents in 8 minutes (within threshold)
        property_id = "test_threshold_small"
        monitor.start_operation(
            operation_id=f"prop_{property_id}",
            operation_type="property",
            entity_id=property_id,
            metadata={"document_count": 40}
        )
        
        # Simulate 8 minutes of processing
        import time
        time.sleep(0.1)  # Small delay for testing
        
        monitor.complete_operation(f"prop_{property_id}")
        
        # Check thresholds
        threshold_check = monitor.check_performance_thresholds(property_id)
        
        assert threshold_check["document_count"] == 40
        assert threshold_check["target_minutes"] == 10
        assert "meets_threshold" in threshold_check
        assert "recommendations" in threshold_check
    
    def test_performance_threshold_validation_large(self):
        """Test performance threshold validation for large properties"""
        monitor = PerformanceMonitor()
        
        # Simulate processing 150 documents
        property_id = "test_threshold_large"
        monitor.start_operation(
            operation_id=f"prop_{property_id}",
            operation_type="property",
            entity_id=property_id,
            metadata={"document_count": 150}
        )
        
        import time
        time.sleep(0.1)
        
        monitor.complete_operation(f"prop_{property_id}")
        
        # Check thresholds
        threshold_check = monitor.check_performance_thresholds(property_id)
        
        assert threshold_check["document_count"] == 150
        assert threshold_check["target_minutes"] == 30
        assert threshold_check["meets_threshold"] is True
    
    def test_performance_summary_generation(self):
        """Test comprehensive performance summary generation"""
        monitor = PerformanceMonitor()
        
        # Process multiple properties
        test_cases = [
            ("prop_1", 25, "small"),
            ("prop_2", 75, "large"),
            ("prop_3", 150, "large")
        ]
        
        for property_id, doc_count, expected_category in test_cases:
            monitor.start_operation(
                operation_id=f"prop_{property_id}",
                operation_type="property",
                entity_id=property_id,
                metadata={"document_count": doc_count}
            )
            
            import time
            time.sleep(0.05)
            
            monitor.complete_operation(f"prop_{property_id}")
            
            # Get summary
            summary = monitor.get_property_performance_summary(property_id)
            
            assert summary["property_id"] == property_id
            assert summary["document_count"] == doc_count
            assert summary["threshold_category"] == expected_category
            assert "actual_duration_seconds" in summary
            assert "within_threshold" in summary
            assert "performance_ratio_percent" in summary


class TestEndToEndPerformance:
    """End-to-end performance tests simulating full pipeline"""
    
    @pytest.mark.asyncio
    async def test_full_pipeline_small_property(self):
        """Test full pipeline performance for small property"""
        monitor = PerformanceMonitor()
        pool = WorkerPool(max_workers=4)
        processor = ParallelDocumentProcessor(pool)
        
        document_count = 35
        property_id = "test_e2e_small"
        
        # Start property processing
        monitor.start_operation(
            operation_id=f"prop_{property_id}",
            operation_type="property",
            entity_id=property_id,
            metadata={"document_count": document_count}
        )
        
        # Simulate multi-stage pipeline
        async def simulate_pipeline_stage(doc_id: str, stage: str) -> Dict[str, Any]:
            """Simulate a pipeline stage (OCR, NLP, etc.)"""
            await asyncio.sleep(0.02)  # Each stage takes 20ms
            return {"document_id": doc_id, "stage": stage, "status": "completed"}
        
        document_ids = [f"doc_{i}" for i in range(document_count)]
        
        # Stage 1: OCR
        await processor.process_documents_parallel(
            property_id=property_id,
            document_ids=document_ids,
            process_func=lambda doc_id: simulate_pipeline_stage(doc_id, "ocr"),
            max_concurrent=4
        )
        
        # Stage 2: NLP
        await processor.process_documents_parallel(
            property_id=property_id,
            document_ids=document_ids,
            process_func=lambda doc_id: simulate_pipeline_stage(doc_id, "nlp"),
            max_concurrent=4
        )
        
        # Stage 3: Validation
        await processor.process_documents_parallel(
            property_id=property_id,
            document_ids=document_ids,
            process_func=lambda doc_id: simulate_pipeline_stage(doc_id, "validation"),
            max_concurrent=4
        )
        
        # Complete property processing
        metrics = monitor.complete_operation(f"prop_{property_id}")
        
        # Verify performance
        assert metrics is not None
        assert metrics.duration_seconds < 600  # Under 10 minutes
        
        # Check threshold
        threshold_check = monitor.check_performance_thresholds(property_id)
        assert threshold_check["meets_threshold"] is True
        
        await pool.shutdown()
    
    @pytest.mark.asyncio
    async def test_full_pipeline_large_property(self):
        """Test full pipeline performance for large property"""
        monitor = PerformanceMonitor()
        pool = WorkerPool(max_workers=8)
        processor = ParallelDocumentProcessor(pool)
        
        document_count = 120
        property_id = "test_e2e_large"
        
        monitor.start_operation(
            operation_id=f"prop_{property_id}",
            operation_type="property",
            entity_id=property_id,
            metadata={"document_count": document_count}
        )
        
        async def simulate_pipeline_stage(doc_id: str, stage: str) -> Dict[str, Any]:
            await asyncio.sleep(0.02)
            return {"document_id": doc_id, "stage": stage, "status": "completed"}
        
        document_ids = [f"doc_{i}" for i in range(document_count)]
        
        # Process through pipeline stages
        for stage in ["ocr", "nlp", "validation", "risk_scoring"]:
            await processor.process_documents_parallel(
                property_id=property_id,
                document_ids=document_ids,
                process_func=lambda doc_id, s=stage: simulate_pipeline_stage(doc_id, s),
                max_concurrent=8
            )
        
        metrics = monitor.complete_operation(f"prop_{property_id}")
        
        # Verify performance
        assert metrics is not None
        assert metrics.duration_seconds < 1800  # Under 30 minutes
        
        threshold_check = monitor.check_performance_thresholds(property_id)
        assert threshold_check["meets_threshold"] is True
        
        await pool.shutdown()
