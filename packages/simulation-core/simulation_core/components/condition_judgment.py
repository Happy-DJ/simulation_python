from loguru import logger
from .base import BaseComponent


class ConditionJudgmentComponent(BaseComponent):
    def __init__(self, component_id, properties=None, engine=None):
        super().__init__(component_id, properties, engine)
        self.conditions = self.get_property("conditions", []) or []
        self.match_mode = self.get_property("matchMode", "first")
        self.default_output = self.get_property("defaultOutput", "onNoMatch")

    def on_start(self):
        self.conditions = self.get_property("conditions", []) or []
        self.match_mode = self.get_property("matchMode", "first")
        self.default_output = self.get_property("defaultOutput", "onNoMatch")

    def check(self, entity=None, context_data=None):
        payload = {
            "entity": entity,
            "flightData": getattr(entity, "flight_data", None),
        }
        if isinstance(context_data, dict):
            payload.update(context_data)

        matched_any = False
        for idx, cond in enumerate(self.conditions):
            if self._evaluate_condition(cond, payload):
                matched_any = True
                output = self._normalize_output(cond.get("output") or f"onCondition_{idx + 1}")
                self.emit_event(output, payload)
                if self.match_mode == "first":
                    return

        if not matched_any:
            self.emit_event(self._normalize_output(self.default_output), payload)

    def _evaluate_condition(self, cond, context):
        if not isinstance(cond, dict):
            return False
        field = cond.get("field")
        operator = cond.get("operator")
        value = cond.get("value")
        if not field or not operator:
            return False

        if isinstance(field, str) and field.startswith("${"):
            left = self.resolve_dynamic_param(field, context)
        else:
            left = context.get(field)
            if left is None and isinstance(context.get("flightData"), dict):
                left = context.get("flightData", {}).get(field)
        if isinstance(left, str) and left.startswith("${"):
            left = self.resolve_dynamic_param(left, context)
        if isinstance(value, str) and value.startswith("${"):
            value = self.resolve_dynamic_param(value, context)
        if operator in {"startsWith", "endsWith", "regex"}:
            return self._evaluate_string_condition(operator, left, value)

        try:
            if operator == "==":
                return left == value
            if operator == "!=":
                return left != value
            if operator == ">":
                if left is None or value is None:
                    return False
                return left > value
            if operator == ">=":
                if left is None or value is None:
                    return False
                return left >= value
            if operator == "<":
                if left is None or value is None:
                    return False
                return left < value
            if operator == "<=":
                if left is None or value is None:
                    return False
                return left <= value
            if operator == "in":
                if isinstance(value, (list, tuple, set)):
                    return left in value
                return False
            if operator == "contains":
                if isinstance(left, (list, str)):
                    if value is None:
                        return False
                    return value in left
                return False
        except Exception as exc:
            logger.warning(f"Condition evaluation failed: {exc}")
            return False

        return False

    def _normalize_output(self, output_name):
        if not output_name:
            return "onOutput"
        if isinstance(output_name, str):
            return output_name if output_name.startswith("on") else f"on{output_name}"
        return "onOutput"

    def _evaluate_string_condition(self, operator, left, value):
        if left is None or value is None:
            return False
        if operator == "startsWith":
            return str(left).startswith(str(value))
        if operator == "endsWith":
            return str(left).endswith(str(value))
        if operator == "regex":
            try:
                import re
                return re.search(str(value), str(left)) is not None
            except Exception as exc:
                logger.warning(f"Regex match failed: {exc}")
                return False
        return False
