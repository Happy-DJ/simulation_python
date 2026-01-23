from typing import Dict, Any, Optional


class SimulationContext:
    def __init__(self, time_manager=None):
        self._components = {}
        self._stats = {}
        self._shared_data = {}
        self.time_manager = time_manager
        
    def register_component(self, component_id, component):
        self._components[component_id] = component
        
    def get(self, component_id):
        return self._components.get(component_id)
        
    def get_component(self, component_id):
        return self._components.get(component_id)
        
    def call_method(self, component_id, method_name, *args, **kwargs):
        component = self._components.get(component_id)
        if component and hasattr(component, method_name):
            method = getattr(component, method_name)
            return method(*args, **kwargs)
        return None

    def clear_components(self):
        self._components = {}
        
    def set_stat(self, key, value):
        self._stats[key] = value
        
    def get_stat(self, key, default=None):
        return self._stats.get(key, default)
        
    def increment_stat(self, key, amount=1):
        self._stats[key] = self._stats.get(key, 0) + amount
        
    def set_shared(self, key, value):
        self._shared_data[key] = value
        
    def get_shared(self, key, default=None):
        return self._shared_data.get(key, default)

    def get_shared_data(self):
        return dict(self._shared_data)
