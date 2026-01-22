from loguru import logger
from .base import BaseComponent


class DestroyerComponent(BaseComponent):
    def __init__(self, component_id, properties=None, engine=None):
        super().__init__(component_id, properties, engine)
        self.pending_destroy = []
        
    def destroy(self, entity):
        if entity:
            self.pending_destroy.append(entity)
            
    def on_update(self, current_time):
        for entity in self.pending_destroy:
            entity.add_timeline_event(current_time, "destroyed", {})
            
            if self.engine:
                self.engine.remove_entity(entity.id)
                
            self.emit_event("onDestroyed", entity)
            logger.debug(f"Destroyed entity {entity.id}")
            
        self.pending_destroy = []

