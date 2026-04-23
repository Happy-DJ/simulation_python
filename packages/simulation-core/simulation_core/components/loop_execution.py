from .base import BaseComponent


class LoopExecutionComponent(BaseComponent):
    def __init__(self, component_id, properties=None, engine=None):
        super().__init__(component_id, properties, engine)
        self.loop_type = "count"
        self.count = 0
        self.condition = ""
        self.array_key = ""

    def on_init(self):
        self.loop_type = str(self.get_property("loopType", "count") or "count")
        self.count = int(self.get_property("count", 0) or 0)
        self.condition = str(self.get_property("condition", "") or "")
        self.array_key = str(self.get_property("arrayKey", "") or "")

    def start(self, payload=None):
        context_data = {
            "baseData": self.context.get_shared_data() if self.context else {},
            "payload": payload or {}
        }

        if self.loop_type == "foreach":
            items = self._resolve_array_items(context_data)
            for index, item in enumerate(items):
                self.emit_event("onIteration", {"index": index, "item": item})
            self.emit_event("onComplete", {"iterations": len(items)})
            return

        if self.loop_type == "condition":
            max_iterations = max(self.count, 1)
            executed = 0
            while executed < max_iterations and self._check_condition(context_data):
                self.emit_event("onIteration", {"index": executed, "item": payload})
                executed += 1
            self.emit_event("onComplete", {"iterations": executed})
            return

        iterations = max(self.count, 0)
        for index in range(iterations):
            self.emit_event("onIteration", {"index": index, "item": payload})
        self.emit_event("onComplete", {"iterations": iterations})

    def _resolve_array_items(self, context_data):
        if not self.array_key:
            return []
        value = self.resolve_dynamic_param(self.array_key, context_data)
        return value if isinstance(value, list) else []

    def _check_condition(self, context_data):
        if not self.condition:
            return False
        value = self.resolve_dynamic_param(self.condition, context_data)
        if isinstance(value, bool):
            return value
        if isinstance(value, (int, float)):
            return value != 0
        if isinstance(value, str):
            return value.lower() in {"true", "1", "yes"}
        return bool(value)
