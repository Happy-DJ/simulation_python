import csv
import json
from pathlib import Path

from loguru import logger

from .base import BaseComponent


class StaticDataComponent(BaseComponent):
    def __init__(self, component_id, properties=None, engine=None):
        super().__init__(component_id, properties, engine)
        self.data = []
        self.file_path = None
        self.data_type = None
        self.output_key = None

    def on_init(self):
        self.file_path = self.get_property("filePath")
        self.data_type = self.get_property("dataType")
        self.output_key = self.get_property("globalOutput") or self.get_property("outputKey")
        if self.file_path:
            self._load_data()

    def _resolve_safe_path(self) -> Path:
        raw_path = Path(str(self.file_path))
        workspace_root = Path.cwd().resolve()
        candidate = raw_path if raw_path.is_absolute() else (workspace_root / raw_path)
        resolved = candidate.resolve()

        data_root = (workspace_root / "data").resolve()
        if not (data_root == resolved or data_root in resolved.parents):
            raise ValueError("filePath is outside allowed data directory")
        return resolved

    def _load_data(self):
        try:
            if not self.file_path:
                raise ValueError("filePath is required")
            path = self._resolve_safe_path()
            if path.stat().st_size > 20 * 1024 * 1024:
                raise ValueError("data file exceeds 20MB limit")
            suffix = path.suffix.lower()
            data_type = (self.data_type or suffix.lstrip(".")).lower()
            if data_type == "json":
                self.data = json.loads(path.read_text(encoding="utf-8"))
            elif data_type == "csv":
                with path.open("r", encoding="utf-8", newline="") as f:
                    reader = csv.DictReader(f)
                    self.data = list(reader)
            else:
                raise ValueError(f"Unsupported data type: {data_type}")
            logger.info(f"Loaded {len(self.data)} records from {path}")
            if self.output_key and self.context:
                self.context.set_shared(self.output_key, self.data)
            self.emit_event("onDataLoaded", {"count": len(self.data)})
        except Exception as e:
            logger.error(f"Failed to load data from {self.file_path}: {e}")
            self.data = []

    def getData(self):
        return self.data

    def getDataByFilter(self, field, value):
        return [d for d in self.data if d.get(field) == value]

    def getCount(self):
        return len(self.data)
