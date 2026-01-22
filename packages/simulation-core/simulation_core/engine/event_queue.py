import heapq
from typing import Dict, Any, List, Tuple


class EventQueue:
    def __init__(self):
        self._queue = []
        self._counter = 0
        
    def push(self, time, event_type, data=None):
        heapq.heappush(self._queue, (time, self._counter, event_type, data or {}))
        self._counter += 1
        
    def pop(self):
        if self._queue:
            time, _, event_type, data = heapq.heappop(self._queue)
            return {"time": time, "type": event_type, "data": data}
        return None
        
    def peek(self):
        if self._queue:
            time, _, event_type, data = self._queue[0]
            return {"time": time, "type": event_type, "data": data}
        return None
        
    def has_events_at(self, time):
        return bool(self._queue) and self._queue[0][0] == time
        
    def is_empty(self):
        return len(self._queue) == 0
        
    def clear(self):
        self._queue.clear()
        self._counter = 0
