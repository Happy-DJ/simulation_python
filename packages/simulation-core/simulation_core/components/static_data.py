import pandas as pd
from pathlib import Path
from loguru import logger
from .base import BaseComponent


class StaticDataComponent(BaseComponent):
    def __init__(self, component_id, properties=None, engine=None):
        super().__init__(component_id, properties, engine)
        self.data = []
        self.file_path = None
        
    def on_init(self):
        self.file_path = self.get_property("filePath")
        if self.file_path:
            self._load_data()
            
    def _load_data(self):
        try:
            path = Path(self.file_path)
            if path.suffix.lower() == ".csv":
                df = pd.read_csv(path, encoding="utf-8")
            else:
                df = pd.read_excel(path)
            self.data = df.to_dict("records")
            logger.info(f"Loaded {len(self.data)} records from {self.file_path}")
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
