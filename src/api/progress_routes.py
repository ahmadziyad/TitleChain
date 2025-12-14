"""API routes for progress tracking and real-time updates"""

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from typing import Optional
import asyncio
import json
import structlog

from src.services.progress_service import progress_tracker

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/progress", tags=["progress"])


@router.get("/documents/{document_id}")
async def get_document_progress(document_id: str):
    """
    Get current progress for a specific document.
    
    Requirement 10.4: Progress tracking API
    """
    progress = progress_tracker.get_progress(document_id)
    
    if not progress:
        raise HTTPException(
            status_code=404,
            detail=f"Progress not found for document {document_id}"
        )
    
    return progress


@router.get("/properties/{property_id}")
async def get_property_progress(property_id: str):
    """
    Get aggregated progress for all documents in a property.
    
    Requirement 10.4: Property-level progress tracking
    """
    progress = progress_tracker.get_property_progress(property_id)
    
    if progress["total_documents"] == 0:
        raise HTTPException(
            status_code=404,
            detail=f"No documents found for property {property_id}"
        )
    
    return progress


@router.get("/properties/{property_id}/stream")
async def stream_property_progress(
    property_id: str,
    format: str = Query(default="sse", regex="^(sse|json)$")
):
    """
    Stream real-time progress updates for a property using Server-Sent Events (SSE).
    
    Requirement 10.4: Real-time progress updates via SSE
    
    Args:
        property_id: Property ID to monitor
        format: Response format (sse or json)
    
    Returns:
        StreamingResponse with progress updates
    """
    
    async def event_generator():
        """Generate SSE events for progress updates"""
        
        # Send initial progress
        initial_progress = progress_tracker.get_property_progress(property_id)
        
        if format == "sse":
            yield f"data: {json.dumps(initial_progress)}\n\n"
        else:
            yield json.dumps(initial_progress) + "\n"
        
        # Create queue for progress updates
        update_queue = asyncio.Queue()
        
        # Subscribe to progress updates
        async def progress_callback(progress: dict):
            await update_queue.put(progress)
        
        progress_tracker.subscribe_to_progress(property_id, progress_callback)
        
        try:
            # Stream updates until completion or timeout
            while True:
                try:
                    # Wait for progress update with timeout
                    progress = await asyncio.wait_for(
                        update_queue.get(),
                        timeout=30.0
                    )
                    
                    if format == "sse":
                        yield f"data: {json.dumps(progress)}\n\n"
                    else:
                        yield json.dumps(progress) + "\n"
                    
                    # Check if processing is complete
                    if progress.get("overall_percentage") == 100:
                        logger.info(
                            "progress_stream_completed",
                            property_id=property_id
                        )
                        break
                    
                except asyncio.TimeoutError:
                    # Send keepalive
                    if format == "sse":
                        yield ": keepalive\n\n"
                    continue
                    
        except asyncio.CancelledError:
            logger.info(
                "progress_stream_cancelled",
                property_id=property_id
            )
        finally:
            # Unsubscribe from progress updates
            progress_tracker.unsubscribe_from_progress(property_id, progress_callback)
    
    # Return streaming response
    media_type = "text/event-stream" if format == "sse" else "application/x-ndjson"
    
    return StreamingResponse(
        event_generator(),
        media_type=media_type,
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


@router.get("/properties/{property_id}/milestones")
async def get_property_milestones(property_id: str):
    """
    Get progress milestone history for a property.
    Shows when 25%, 50%, 75%, 100% milestones were reached.
    
    Requirement 10.4: Progress milestone tracking
    """
    # Get all document progress for property
    property_progress = progress_tracker.get_property_progress(property_id)
    
    if property_progress["total_documents"] == 0:
        raise HTTPException(
            status_code=404,
            detail=f"No documents found for property {property_id}"
        )
    
    # Calculate milestone information
    milestones = {
        "property_id": property_id,
        "current_percentage": property_progress["overall_percentage"],
        "milestones": {
            "25%": property_progress["overall_percentage"] >= 25,
            "50%": property_progress["overall_percentage"] >= 50,
            "75%": property_progress["overall_percentage"] >= 75,
            "100%": property_progress["overall_percentage"] == 100
        },
        "completed_documents": property_progress["completed_documents"],
        "total_documents": property_progress["total_documents"],
        "processing_documents": property_progress["processing_documents"],
        "failed_documents": property_progress["failed_documents"]
    }
    
    return milestones
