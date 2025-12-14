"""Parallel processing service for concurrent document processing"""

import asyncio
from typing import List, Dict, Any, Callable, Optional
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
from datetime import datetime
import structlog

from src.config import settings

logger = structlog.get_logger(__name__)


class WorkerPool:
    """
    Worker pool for parallel agent processing.
    Requirement 10.3: Implement concurrent document processing
    """
    
    def __init__(
        self,
        max_workers: Optional[int] = None,
        use_processes: bool = False
    ):
        """
        Initialize worker pool.
        
        Args:
            max_workers: Maximum number of workers (defaults to CPU count)
            use_processes: Use process pool instead of thread pool
        """
        self.max_workers = max_workers or settings.max_workers
        self.use_processes = use_processes
        
        if use_processes:
            self.executor = ProcessPoolExecutor(max_workers=self.max_workers)
        else:
            self.executor = ThreadPoolExecutor(max_workers=self.max_workers)
        
        self.active_tasks: Dict[str, asyncio.Task] = {}
        self._shutdown = False
        
        logger.info(
            "worker_pool_initialized",
            max_workers=self.max_workers,
            executor_type="process" if use_processes else "thread"
        )
    
    async def submit_task(
        self,
        task_id: str,
        func: Callable,
        *args,
        **kwargs
    ) -> Any:
        """
        Submit a task to the worker pool.
        
        Args:
            task_id: Unique identifier for the task
            func: Function to execute
            *args: Positional arguments for the function
            **kwargs: Keyword arguments for the function
            
        Returns:
            Result of the function execution
        """
        if self._shutdown:
            raise RuntimeError("Worker pool is shut down")
        
        logger.info("task_submitted", task_id=task_id)
        
        try:
            loop = asyncio.get_event_loop()
            result = await loop.run_in_executor(
                self.executor,
                func,
                *args
            )
            
            logger.info("task_completed", task_id=task_id)
            return result
            
        except Exception as e:
            logger.error("task_failed", task_id=task_id, error=str(e))
            raise
    
    async def submit_async_task(
        self,
        task_id: str,
        coro: Callable,
        *args,
        **kwargs
    ) -> Any:
        """
        Submit an async task to be executed concurrently.
        
        Args:
            task_id: Unique identifier for the task
            coro: Coroutine function to execute
            *args: Positional arguments for the coroutine
            **kwargs: Keyword arguments for the coroutine
            
        Returns:
            Result of the coroutine execution
        """
        if self._shutdown:
            raise RuntimeError("Worker pool is shut down")
        
        logger.info("async_task_submitted", task_id=task_id)
        
        try:
            task = asyncio.create_task(coro(*args, **kwargs))
            self.active_tasks[task_id] = task
            
            result = await task
            
            if task_id in self.active_tasks:
                del self.active_tasks[task_id]
            
            logger.info("async_task_completed", task_id=task_id)
            return result
            
        except Exception as e:
            if task_id in self.active_tasks:
                del self.active_tasks[task_id]
            logger.error("async_task_failed", task_id=task_id, error=str(e))
            raise
    
    async def map_tasks(
        self,
        func: Callable,
        items: List[Any],
        task_prefix: str = "task"
    ) -> List[Any]:
        """
        Execute function on multiple items in parallel.
        
        Args:
            func: Function to execute on each item
            items: List of items to process
            task_prefix: Prefix for task IDs
            
        Returns:
            List of results in the same order as items
        """
        if self._shutdown:
            raise RuntimeError("Worker pool is shut down")
        
        logger.info(
            "map_tasks_started",
            total_items=len(items),
            max_workers=self.max_workers
        )
        
        start_time = datetime.utcnow()
        
        # Create tasks for all items
        tasks = []
        for idx, item in enumerate(items):
            task_id = f"{task_prefix}_{idx}"
            if asyncio.iscoroutinefunction(func):
                task = self.submit_async_task(task_id, func, item)
            else:
                task = self.submit_task(task_id, func, item)
            tasks.append(task)
        
        # Wait for all tasks to complete
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        duration = (datetime.utcnow() - start_time).total_seconds()
        
        # Count successes and failures
        successes = sum(1 for r in results if not isinstance(r, Exception))
        failures = len(results) - successes
        
        logger.info(
            "map_tasks_completed",
            total_items=len(items),
            successes=successes,
            failures=failures,
            duration_seconds=duration
        )
        
        return results
    
    async def shutdown(self, wait: bool = True) -> None:
        """
        Shutdown the worker pool.
        
        Args:
            wait: Wait for active tasks to complete
        """
        if self._shutdown:
            return
        
        logger.info("worker_pool_shutting_down", wait=wait)
        
        self._shutdown = True
        
        # Cancel active async tasks if not waiting
        if not wait:
            for task_id, task in self.active_tasks.items():
                if not task.done():
                    task.cancel()
                    logger.info("task_cancelled", task_id=task_id)
        
        # Wait for active tasks
        if self.active_tasks:
            await asyncio.gather(*self.active_tasks.values(), return_exceptions=True)
        
        # Shutdown executor
        self.executor.shutdown(wait=wait)
        
        logger.info("worker_pool_shutdown_complete")
    
    @property
    def active_task_count(self) -> int:
        """Get count of active tasks"""
        return len(self.active_tasks)
    
    @property
    def is_shutdown(self) -> bool:
        """Check if worker pool is shut down"""
        return self._shutdown


class ParallelDocumentProcessor:
    """
    Service for processing multiple documents in parallel.
    Requirement 10.3: Process documents in parallel when dependencies allow
    """
    
    def __init__(self, worker_pool: Optional[WorkerPool] = None):
        """
        Initialize parallel document processor.
        
        Args:
            worker_pool: Worker pool to use (creates new one if not provided)
        """
        self.worker_pool = worker_pool or WorkerPool()
        self._processing_groups: Dict[str, List[str]] = {}
    
    async def process_documents_parallel(
        self,
        property_id: str,
        document_ids: List[str],
        process_func: Callable,
        max_concurrent: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Process multiple documents in parallel.
        
        Args:
            property_id: Property ID for grouping
            document_ids: List of document IDs to process
            process_func: Async function to process each document
            max_concurrent: Maximum concurrent documents (defaults to worker pool size)
            
        Returns:
            Dictionary with processing results and statistics
        """
        if not document_ids:
            return {
                "property_id": property_id,
                "total_documents": 0,
                "successful": 0,
                "failed": 0,
                "results": []
            }
        
        max_concurrent = max_concurrent or self.worker_pool.max_workers
        
        logger.info(
            "parallel_processing_started",
            property_id=property_id,
            total_documents=len(document_ids),
            max_concurrent=max_concurrent
        )
        
        start_time = datetime.utcnow()
        
        # Process documents in batches to control concurrency
        results = []
        for i in range(0, len(document_ids), max_concurrent):
            batch = document_ids[i:i + max_concurrent]
            batch_results = await self.worker_pool.map_tasks(
                process_func,
                batch,
                task_prefix=f"{property_id}_doc"
            )
            results.extend(batch_results)
        
        duration = (datetime.utcnow() - start_time).total_seconds()
        
        # Analyze results
        successful = sum(1 for r in results if not isinstance(r, Exception))
        failed = len(results) - successful
        
        logger.info(
            "parallel_processing_completed",
            property_id=property_id,
            total_documents=len(document_ids),
            successful=successful,
            failed=failed,
            duration_seconds=duration,
            throughput=len(document_ids) / duration if duration > 0 else 0
        )
        
        return {
            "property_id": property_id,
            "total_documents": len(document_ids),
            "successful": successful,
            "failed": failed,
            "duration_seconds": duration,
            "throughput": len(document_ids) / duration if duration > 0 else 0,
            "results": results
        }
    
    async def process_independent_documents(
        self,
        property_id: str,
        document_ids: List[str],
        process_func: Callable
    ) -> Dict[str, Any]:
        """
        Process independent documents that have no dependencies.
        All documents are processed concurrently.
        
        Args:
            property_id: Property ID for grouping
            document_ids: List of independent document IDs
            process_func: Async function to process each document
            
        Returns:
            Dictionary with processing results
        """
        logger.info(
            "independent_processing_started",
            property_id=property_id,
            document_count=len(document_ids)
        )
        
        return await self.process_documents_parallel(
            property_id=property_id,
            document_ids=document_ids,
            process_func=process_func,
            max_concurrent=None  # Use all available workers
        )
    
    async def process_dependent_documents(
        self,
        property_id: str,
        document_groups: List[List[str]],
        process_func: Callable
    ) -> Dict[str, Any]:
        """
        Process documents with dependencies in groups.
        Documents within a group are processed in parallel,
        but groups are processed sequentially.
        
        Args:
            property_id: Property ID for grouping
            document_groups: List of document ID groups (each group processed in parallel)
            process_func: Async function to process each document
            
        Returns:
            Dictionary with processing results
        """
        logger.info(
            "dependent_processing_started",
            property_id=property_id,
            group_count=len(document_groups),
            total_documents=sum(len(g) for g in document_groups)
        )
        
        start_time = datetime.utcnow()
        all_results = []
        
        # Process each group sequentially
        for group_idx, document_ids in enumerate(document_groups):
            logger.info(
                "processing_group",
                property_id=property_id,
                group_index=group_idx,
                document_count=len(document_ids)
            )
            
            # Process documents within group in parallel
            group_results = await self.worker_pool.map_tasks(
                process_func,
                document_ids,
                task_prefix=f"{property_id}_group{group_idx}"
            )
            all_results.extend(group_results)
        
        duration = (datetime.utcnow() - start_time).total_seconds()
        
        # Analyze results
        total_documents = sum(len(g) for g in document_groups)
        successful = sum(1 for r in all_results if not isinstance(r, Exception))
        failed = len(all_results) - successful
        
        logger.info(
            "dependent_processing_completed",
            property_id=property_id,
            total_documents=total_documents,
            successful=successful,
            failed=failed,
            duration_seconds=duration
        )
        
        return {
            "property_id": property_id,
            "total_documents": total_documents,
            "successful": successful,
            "failed": failed,
            "duration_seconds": duration,
            "results": all_results
        }


# Global instances
default_worker_pool = WorkerPool()
parallel_processor = ParallelDocumentProcessor(default_worker_pool)
