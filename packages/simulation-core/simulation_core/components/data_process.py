from typing import Any, Dict

from loguru import logger

from .base import BaseComponent


class DataProcessComponent(BaseComponent):
    def __init__(self, component_id, properties=None, engine=None):
        super().__init__(component_id, properties, engine)
        self.input_key = None
        self.expression = None
        self.output_key = None

    def on_init(self):
        self.input_key = self.get_property("globalInputs") or self.get_property("inputKey")
        self.expression = self.get_property("expression")
        self.output_key = self.get_property("globalOutput") or self.get_property("outputKey")
        if not self.input_key or not self.output_key or not self.expression:
            logger.warning(f"DataProcessComponent {self.id} missing inputKey/expression/outputKey")
            return

        input_data = None
        if self.context:
            if isinstance(self.input_key, list):
                input_data = [self.context.get_shared(key) for key in self.input_key if key]
            else:
                input_data = self.context.get_shared(self.input_key)

        context_data = {
            "input": input_data,
            "baseData": self.context._shared_data if self.context else {},
        }
        result = self.resolve_dynamic_param(self.expression, context_data)
        if self.context:
            self.context.set_shared(self.output_key, result)
            self.emit_event("onProcessed", {"outputKey": self.output_key})
