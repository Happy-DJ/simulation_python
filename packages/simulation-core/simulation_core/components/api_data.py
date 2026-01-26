import json
from typing import Any, Dict

import requests
from loguru import logger

from .base import BaseComponent


class ApiDataComponent(BaseComponent):
    def __init__(self, component_id, properties=None, engine=None):
        super().__init__(component_id, properties, engine)
        self.url: str = ""
        self.method: str = "GET"
        self.token: str | None = None
        self.headers: Dict[str, Any] = {}
        self.params: Dict[str, Any] = {}
        self.body: Any = None
        self.output_key: str = ""

    def on_init(self):
        self.url = self.get_property("url", "")
        self.method = self.get_property("method", "GET")
        self.token = self.get_property("token")
        self.headers = self.get_property("headers", {}) or {}
        self.params = self.get_property("params", {}) or {}
        self.body = self.get_property("body")
        self.output_key = self.get_property("globalOutput", "") or self.get_property("outputKey", "")
        if not self.url or not self.output_key:
            logger.warning(f"ApiDataComponent {self.id} missing url/outputKey")
            return

        payload_context = {
            "baseData": self.context.get_shared_data() if self.context else {},
        }
        resolved_headers = self._resolve_dict(self.headers, payload_context)
        resolved_params = self._resolve_dict(self.params, payload_context)
        resolved_body = self._resolve_values(self.body, payload_context)

        if self.token:
            token_value = self.resolve_dynamic_param(self.token, payload_context)
            resolved_headers = dict(resolved_headers)
            resolved_headers.setdefault("Authorization", f"Bearer {token_value}")

        response = self._request(resolved_headers, resolved_params, resolved_body)
        if response is not None and self.context:
            self.context.set_shared(self.output_key, response)
            self.emit_event("onSuccess", {"outputKey": self.output_key})

    def _request(self, headers: Dict[str, Any], params: Dict[str, Any], body: Any):
        try:
            method = str(self.method or "GET").upper()
            if method == "POST":
                res = requests.post(str(self.url), headers=headers, params=params, json=body, timeout=10)
            else:
                res = requests.get(str(self.url), headers=headers, params=params, timeout=10)
            res.raise_for_status()
            content_type = res.headers.get("content-type", "")
            if "application/json" in content_type:
                return res.json()
            text = res.text
            try:
                return json.loads(text)
            except Exception:
                return text
        except Exception as exc:
            logger.error(f"ApiDataComponent {self.id} request failed: {exc}")
            self.emit_event("onError", {"error": str(exc)})
            return None

    def _resolve_values(self, data, context_data):
        if isinstance(data, dict):
            return {k: self._resolve_values(v, context_data) for k, v in data.items()}
        if isinstance(data, list):
            return [self._resolve_values(item, context_data) for item in data]
        if isinstance(data, str):
            return self.resolve_dynamic_param(data, context_data)
        return data

    def _resolve_dict(self, data: Any, context_data: Dict[str, Any]) -> Dict[str, Any]:
        if not isinstance(data, dict):
            return {}
        resolved = self._resolve_values(data, context_data)
        if isinstance(resolved, dict):
            return {str(k): v for k, v in resolved.items()}
        return {}
