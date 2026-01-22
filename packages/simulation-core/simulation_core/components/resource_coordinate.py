from loguru import logger
from .base import BaseComponent


class ResourceCoordinateComponent(BaseComponent):
    def __init__(self, component_id, properties=None, engine=None):
        super().__init__(component_id, properties, engine)
        self.resources = {}
        
    def on_init(self):
        image_source_config = self.get_property("imageSourceConfig")
        if not image_source_config and self.context:
            image_source_config = self.context.get_shared("imageSourceConfig")
        if not image_source_config and self.context:
            base_key = self.get_property("baseDataKey", "imageSource")
            base_data = self.context.get_shared(base_key)
            if isinstance(base_data, dict):
                image_source_config = base_data
        if image_source_config:
            self._load_resources(image_source_config)
            
    def _load_resources(self, config):
        resources_list = config.get("resources", [])
        for resource in resources_list:
            resource_id = resource.get("id")
            resource_type = resource.get("type")
            position = resource.get("position", {})
            
            key = f"{resource_type}_{resource_id}"
            self.resources[key] = {
                "id": resource_id,
                "type": resource_type,
                "position": position,
                "properties": resource.get("properties", {})
            }
        logger.info(f"Loaded {len(self.resources)} resources")
        
    def getPosition(self, resource_id, resource_type=None):
        if resource_type:
            key = f"{resource_type}_{resource_id}"
            resource = self.resources.get(key)
        else:
            for key, res in self.resources.items():
                if res["id"] == resource_id:
                    resource = res
                    break
            else:
                resource = None
                
        if resource:
            return resource.get("position", {"x": 0, "y": 0})
        return {"x": 0, "y": 0}
        
    def getResourcesByType(self, resource_type):
        return [r for r in self.resources.values() if r["type"] == resource_type]
        
    def getAllResources(self):
        return list(self.resources.values())
