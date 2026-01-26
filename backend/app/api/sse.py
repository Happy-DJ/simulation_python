"""
Server-Sent Events (SSE) for real-time data updates
"""
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from typing import Dict, Set, Any
import asyncio
import json
from datetime import datetime

router = APIRouter()

# Global event manager
class SSEManager:
    """Manages SSE connections and broadcasts events"""
    
    def __init__(self):
        self.connections: Dict[str, Set[asyncio.Queue]] = {}
    
    async def subscribe(self, channel: str) -> asyncio.Queue:
        """Subscribe to a channel"""
        if channel not in self.connections:
            self.connections[channel] = set()
        
        queue: asyncio.Queue = asyncio.Queue()
        self.connections[channel].add(queue)
        return queue
    
    def unsubscribe(self, channel: str, queue: asyncio.Queue):
        """Unsubscribe from a channel"""
        if channel in self.connections:
            self.connections[channel].discard(queue)
            if not self.connections[channel]:
                del self.connections[channel]
    
    async def broadcast(self, channel: str, event_type: str, data: Any):
        """Broadcast an event to all subscribers of a channel"""
        if channel not in self.connections:
            return
        
        message = {
            "type": event_type,
            "data": data,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        for queue in self.connections[channel]:
            try:
                await queue.put(message)
            except Exception:
                pass  # Ignore failed queues


# Global SSE manager instance
sse_manager = SSEManager()


async def event_generator(request: Request, channel: str):
    """Generate SSE events for a channel"""
    queue = await sse_manager.subscribe(channel)
    
    try:
        # Send initial connection message
        yield f"data: {json.dumps({'type': 'connected', 'channel': channel})}\n\n"
        
        while True:
            # Check if client disconnected
            if await request.is_disconnected():
                break
            
            try:
                # Wait for message with timeout
                message = await asyncio.wait_for(queue.get(), timeout=30.0)
                yield f"data: {json.dumps(message)}\n\n"
            except asyncio.TimeoutError:
                # Send heartbeat to keep connection alive
                yield f": heartbeat\n\n"
    finally:
        sse_manager.unsubscribe(channel, queue)


@router.get("/components")
async def component_events(request: Request):
    """SSE endpoint for component-related events (category count updates, etc.)"""
    return StreamingResponse(
        event_generator(request, "components"),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"  # Disable nginx buffering
        }
    )


# Helper functions to broadcast events
async def broadcast_category_update(category_id: str, component_count: int):
    """Broadcast category component count update"""
    await sse_manager.broadcast(
        "components",
        "category_count_update",
        {
            "categoryId": category_id,
            "componentCount": component_count
        }
    )


async def broadcast_component_change(action: str, component_data: dict):
    """Broadcast component change (create/update/delete)"""
    await sse_manager.broadcast(
        "components",
        f"component_{action}",
        component_data
    )


async def broadcast_category_change(action: str, category_data: dict):
    """Broadcast category change (create/update/delete)"""
    await sse_manager.broadcast(
        "components",
        f"category_{action}",
        category_data
    )
