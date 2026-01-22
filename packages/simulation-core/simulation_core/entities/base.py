from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field


@dataclass
class Position:
    x: float = 0.0
    y: float = 0.0
    
    def to_dict(self):
        return {"x": self.x, "y": self.y}
        
    def distance_to(self, other):
        return ((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5


class Entity:
    def __init__(self, entity_id, entity_type, properties=None):
        self.id = entity_id
        self.type = entity_type
        self.properties = properties or {}
        self.position = Position()
        self.state = "created"
        self.context = None
        self.time_manager = None
        self.timeline = []
        self._created_time = 0
        
    def set_context(self, context):
        self.context = context
        self.time_manager = getattr(context, "time_manager", None)
        
    def on_init(self):
        pass
        
    def on_start(self):
        pass
        
    def on_update(self, current_time):
        pass
        
    def on_end(self):
        pass
        
    def on_destroy(self):
        self.state = "destroyed"
        
    def set_position(self, x, y):
        self.position.x = x
        self.position.y = y
        
    def set_state(self, state):
        self.state = state
        
    def add_timeline_event(self, time, event_type, data=None):
        sim_time = None
        if self.time_manager:
            sim_time = self.time_manager.seconds_to_datetime(time).strftime("%Y-%m-%d %H:%M:%S")

        self.timeline.append({
            "time": time,
            "simTime": sim_time,
            "event": event_type,
            "state": self.state,
            "position": self.position.to_dict(),
            "data": data or {}
        })
        
    def get_state(self):
        return {
            "id": self.id,
            "type": self.type,
            "position": self.position.to_dict(),
            "state": self.state,
            "properties": self.properties
        }
        
    def get_timeline(self):
        return {
            "entityId": self.id,
            "type": self.type,
            "timeline": sorted(self.timeline, key=lambda x: x.get("time", 0))
        }

