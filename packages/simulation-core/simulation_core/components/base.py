from typing import Dict, Any, Optional
from loguru import logger
import re


class BaseComponent:
    def __init__(self, component_id, properties=None, engine=None):
        self.id = component_id
        self.properties = properties or {}
        self.engine = engine
        self.context = engine.context if engine else None
        
    def on_init(self):
        pass
        
    def on_start(self):
        pass
        
    def on_update(self, current_time):
        pass
        
    def on_end(self):
        pass
        
    def on_destroy(self):
        pass
        
    def handle_event(self, event_type, event_data):
        pass
        
    def get_property(self, name, default=None):
        return self.properties.get(name, default)
    
    def resolve_dynamic_param(self, param_str: str, context_data: Dict[str, Any]) -> Any:
        if not isinstance(param_str, str):
            return param_str
        
        match = re.match(r"^\$\{flightData\.(.+)\}$", param_str)
        if not match:
            return param_str
        
        flight_data = context_data.get("flightData")
        if not isinstance(flight_data, dict):
            return param_str
        
        field_path = match.group(1)
        value = flight_data
        for part in field_path.split("."):
            if isinstance(value, dict):
                value = value.get(part)
            else:
                value = getattr(value, part, None)
        
        return value if value is not None else param_str

        
        match = re.match(r"^\$\{flightData\.(.+)\}$", param_str)
        if not match:
            return param_str
        
        flight_data = context_data.get("flightData")
        if not isinstance(flight_data, dict):
            return param_str
        
        field_path = match.group(1)
        value = flight_data
        for part in field_path.split("."):
            if isinstance(value, dict):
                value = value.get(part)
            else:
                value = getattr(value, part, None)
        
        return value if value is not None else param_str
    
    def resolve_all_params(self, params: list, context_data: Dict[str, Any]) -> list:
        return [self.resolve_dynamic_param(p, context_data) for p in params]
        
    def call_ref(self, ref_config, *args, **kwargs):
        if not self.context:
            return None
        if not isinstance(ref_config, dict):
            logger.warning(f"Component {self.id} call_ref expects dict config, got {type(ref_config)}")
            return None
        ref_id = ref_config.get("ref")
        method_name = ref_config.get("method")
        params = ref_config.get("params", [])
        
        component = self.context.get(ref_id)
        if component and method_name and hasattr(component, method_name):
            method = getattr(component, method_name)
            all_params = list(params) + list(args)
            return method(*all_params, **kwargs)
        return None
    
    def call_ref_with_context(self, ref_config, context_data: Dict[str, Any], *args, **kwargs):
        if not self.context:
            return None
        if not isinstance(ref_config, dict):
            logger.warning(f"Component {self.id} call_ref_with_context expects dict config, got {type(ref_config)}")
            return None
        ref_id = ref_config.get("ref")
        method_name = ref_config.get("method")
        params = ref_config.get("params", [])
        
        resolved_params = self.resolve_all_params(params, context_data)
        
        component = self.context.get(ref_id)
        if component and method_name and hasattr(component, method_name):
            method = getattr(component, method_name)
            all_params = resolved_params + list(args)
            return method(*all_params, **kwargs)
        return None

        if not isinstance(ref_config, dict):
            logger.warning(f"Component {self.id} call_ref expects dict config, got {type(ref_config)}")
            return None
        ref_id = ref_config.get("ref")
        method_name = ref_config.get("method")
        params = ref_config.get("params", [])
        
        component = self.context.get(ref_id)
        if component and method_name and hasattr(component, method_name):
            method = getattr(component, method_name)
            all_params = list(params) + list(args)
            return method(*all_params, **kwargs)
        return None
    
    def call_ref_with_context(self, ref_config, context_data: Dict[str, Any], *args, **kwargs):
        if not self.context:
            return None
        if not isinstance(ref_config, dict):
            logger.warning(f"Component {self.id} call_ref_with_context expects dict config, got {type(ref_config)}")
            return None
        ref_id = ref_config.get("ref")
        method_name = ref_config.get("method")
        params = ref_config.get("params", [])
        
        resolved_params = self.resolve_all_params(params, context_data)
        
        component = self.context.get(ref_id)
        if component and method_name and hasattr(component, method_name):
            method = getattr(component, method_name)
            all_params = resolved_params + list(args)
            return method(*all_params, **kwargs)
        return None
        
    def emit_event(self, event_name, data=None):
        connections = self.properties.get("connections", [])
        for conn in connections:
            if conn.get("output") == event_name:
                target_id = conn.get("target")
                input_method = conn.get("input")
                target = self.context.get(target_id) if self.context else None
                if target and hasattr(target, input_method):
                    method = getattr(target, input_method)
                    method(data)
