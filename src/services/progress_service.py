"""Progress tracking service for document processing"""

from typing import Dict, Optional, List, Callable, Any
from datetime import datetime
import asyncio
import structlog

logger = structlog.get_logger(__name__)


class ProgressTracker:
    """
    Track document processing progress with real-time updates.
    
    Requirement 10.4: Add progress tracking for document processing status
    Requirement 10.4: Emit progress updates at 25%, 50%, 75%, 100% completion
    """
    
    def __init__(self):
        # In-memory progress tracking (would use Redis in production)
        self._progress: Dict[str, Dict] = {}
        
        # Progress update subscribers (for WebSocket/SSE)
        self._subscribers: Dict[str, List[Callable]] = {}
        
        # Property-level progress tracking
        self._property_progress: Dict[str, Dict] = {}
    
    def initialize_progress(
        self,
        document_id: str,
        property_id: str,
        total_steps: int = 5
    ) -> None:
        """Initialize progress tracking for a document"""
        self._progress[document_id] = {
            "document_id": document_id,
            "property_id": property_id,
            "total_steps": total_steps,
            "completed_steps": 0,
            "percentage": 0,
            "current_stage": "uploaded",
            "started_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "status": "processing"
        }
        
        logger.info(
            "progress_initialized",
            document_id=document_id,
            property_id=property_id
        )
    
    def update_progress(
        self,
        document_id: str,
        completed_steps: int,
        current_stage: str,
        status: str = "processing"
    ) -> Dict:
        """
        Update progress for a document.
        Emits progress updates at 25%, 50%, 75%, 100% completion.
        Returns current progress state.
        
        Requirement 10.4: Emit progress updates at milestones
        """
        if document_id not in self._progress:
            logger.warning(
                "progress_not_initialized",
                document_id=document_id
            )
            return {}
        
        progress = self._progress[document_id]
        old_percentage = progress["percentage"]
        
        progress["completed_steps"] = completed_steps
        progress["current_stage"] = current_stage
        progress["status"] = status
        progress["percentage"] = int((completed_steps / progress["total_steps"]) * 100)
        progress["updated_at"] = datetime.utcnow()
        
        # Log and emit progress milestones (25%, 50%, 75%, 100%)
        percentage = progress["percentage"]
        if percentage in [25, 50, 75, 100] and old_percentage < percentage:
            logger.info(
                "progress_milestone",
                document_id=document_id,
                percentage=percentage,
                stage=current_stage
            )
            
            # Emit progress update to subscribers
            self._emit_progress_update(document_id, progress)
        
        # Update property-level progress
        property_id = progress["property_id"]
        self._update_property_progress(property_id)
        
        return progress
    
    def get_progress(self, document_id: str) -> Optional[Dict]:
        """Get current progress for a document"""
        return self._progress.get(document_id)
    
    def get_property_progress(self, property_id: str) -> Dict:
        """
        Get aggregated progress for all documents in a property.
        Returns overall progress statistics.
        """
        property_docs = [
            p for p in self._progress.values()
            if p["property_id"] == property_id
        ]
        
        if not property_docs:
            return {
                "property_id": property_id,
                "total_documents": 0,
                "completed_documents": 0,
                "processing_documents": 0,
                "failed_documents": 0,
                "overall_percentage": 0
            }
        
        total = len(property_docs)
        completed = sum(1 for p in property_docs if p["status"] == "completed")
        processing = sum(1 for p in property_docs if p["status"] == "processing")
        failed = sum(1 for p in property_docs if p["status"] == "failed")
        
        # Calculate overall percentage
        total_percentage = sum(p["percentage"] for p in property_docs)
        overall_percentage = int(total_percentage / total) if total > 0 else 0
        
        return {
            "property_id": property_id,
            "total_documents": total,
            "completed_documents": completed,
            "processing_documents": processing,
            "failed_documents": failed,
            "overall_percentage": overall_percentage
        }
    
    def mark_completed(self, document_id: str) -> None:
        """Mark document processing as completed"""
        if document_id in self._progress:
            progress = self._progress[document_id]
            progress["completed_steps"] = progress["total_steps"]
            progress["percentage"] = 100
            progress["status"] = "completed"
            progress["current_stage"] = "completed"
            progress["updated_at"] = datetime.utcnow()
            
            logger.info(
                "progress_completed",
                document_id=document_id,
                duration=(progress["updated_at"] - progress["started_at"]).total_seconds()
            )
    
    def mark_failed(self, document_id: str, error: str) -> None:
        """Mark document processing as failed"""
        if document_id in self._progress:
            progress = self._progress[document_id]
            progress["status"] = "failed"
            progress["error"] = error
            progress["updated_at"] = datetime.utcnow()
            
            logger.warning(
                "progress_failed",
                document_id=document_id,
                error=error
            )
    
    def clear_progress(self, document_id: str) -> None:
        """Clear progress tracking for a document"""
        if document_id in self._progress:
            del self._progress[document_id]
    
    def subscribe_to_progress(
        self,
        property_id: str,
        callback: Callable[[Dict], Any]
    ) -> str:
        """
        Subscribe to progress updates for a property.
        Used for WebSocket/SSE real-time updates.
        
        Args:
            property_id: Property ID to subscribe to
            callback: Callback function to receive progress updates
            
        Returns:
            Subscription ID
        
        Requirement 10.4: Real-time progress updates
        """
        if property_id not in self._subscribers:
            self._subscribers[property_id] = []
        
        self._subscribers[property_id].append(callback)
        subscription_id = f"{property_id}_{len(self._subscribers[property_id])}"
        
        logger.info(
            "progress_subscription_added",
            property_id=property_id,
            subscription_id=subscription_id
        )
        
        return subscription_id
    
    def unsubscribe_from_progress(
        self,
        property_id: str,
        callback: Callable
    ) -> None:
        """
        Unsubscribe from progress updates.
        
        Args:
            property_id: Property ID to unsubscribe from
            callback: Callback function to remove
        """
        if property_id in self._subscribers:
            if callback in self._subscribers[property_id]:
                self._subscribers[property_id].remove(callback)
                
                logger.info(
                    "progress_subscription_removed",
                    property_id=property_id
                )
    
    def _emit_progress_update(self, document_id: str, progress: Dict) -> None:
        """
        Emit progress update to all subscribers.
        
        Args:
            document_id: Document ID
            progress: Progress data
        """
        property_id = progress["property_id"]
        
        if property_id not in self._subscribers:
            return
        
        # Call all subscriber callbacks
        for callback in self._subscribers[property_id]:
            try:
                if asyncio.iscoroutinefunction(callback):
                    # Schedule async callback
                    asyncio.create_task(callback(progress))
                else:
                    # Call sync callback
                    callback(progress)
            except Exception as e:
                logger.error(
                    "progress_callback_failed",
                    property_id=property_id,
                    document_id=document_id,
                    error=str(e)
                )
    
    def _update_property_progress(self, property_id: str) -> None:
        """
        Update aggregated property-level progress.
        Emits property progress updates at milestones.
        
        Args:
            property_id: Property ID
        """
        property_progress = self.get_property_progress(property_id)
        
        # Store previous percentage
        old_percentage = 0
        if property_id in self._property_progress:
            old_percentage = self._property_progress[property_id].get("overall_percentage", 0)
        
        self._property_progress[property_id] = property_progress
        
        # Emit property-level milestone updates
        percentage = property_progress["overall_percentage"]
        if percentage in [25, 50, 75, 100] and old_percentage < percentage:
            logger.info(
                "property_progress_milestone",
                property_id=property_id,
                percentage=percentage,
                completed=property_progress["completed_documents"],
                total=property_progress["total_documents"]
            )
            
            # Emit to subscribers
            if property_id in self._subscribers:
                for callback in self._subscribers[property_id]:
                    try:
                        if asyncio.iscoroutinefunction(callback):
                            asyncio.create_task(callback(property_progress))
                        else:
                            callback(property_progress)
                    except Exception as e:
                        logger.error(
                            "property_progress_callback_failed",
                            property_id=property_id,
                            error=str(e)
                        )
    
    def get_property_progress_cached(self, property_id: str) -> Optional[Dict]:
        """
        Get cached property progress without recalculation.
        
        Args:
            property_id: Property ID
            
        Returns:
            Cached property progress or None
        """
        return self._property_progress.get(property_id)


# Global progress tracker instance
progress_tracker = ProgressTracker()
