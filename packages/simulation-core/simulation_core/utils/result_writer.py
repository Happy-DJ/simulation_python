import json
from pathlib import Path
from typing import Dict, Any


class ResultWriter:
    def __init__(self, result_path):
        self.result_path = Path(result_path) if result_path else None
        if self.result_path:
            self.result_path.mkdir(parents=True, exist_ok=True)
            (self.result_path / "hourly").mkdir(exist_ok=True)
            (self.result_path / "entities").mkdir(exist_ok=True)
            
    def write_hourly_result(self, hour, data):
        if not self.result_path:
            return
        file_path = self.result_path / "hourly" / f"hour_{hour:02d}.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            
    def write_entity_timeline(self, entity):
        if not self.result_path:
            return
        timeline_data = entity.get_timeline()
        file_path = self.result_path / "entities" / f"{entity.id}.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(timeline_data, f, ensure_ascii=False, indent=2)
            
    def write_statistics(self, stats):
        if not self.result_path:
            return
        file_path = self.result_path / "statistics.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(stats, f, ensure_ascii=False, indent=2)
            
    def write_metadata(self, metadata):
        if not self.result_path:
            return
        file_path = self.result_path / "metadata.json"
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(metadata, f, ensure_ascii=False, indent=2)
