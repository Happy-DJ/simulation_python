import json
import asyncio
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable
from loguru import logger

from .event_queue import EventQueue
from .time_manager import TimeManager
from .context import SimulationContext
from ..entities.base import Entity
from ..utils.result_writer import ResultWriter


class SimulationEngine:
    def __init__(self, config, duration=86400, step_size=1, result_path=None, start_time=None):
        self.config = config
        self.duration = duration
        self.step_size = step_size
        self.result_path = Path(result_path) if result_path else None
        self.start_time = start_time or datetime(2025, 3, 10, 0, 0, 0)
        
        self.current_time = 0
        self.is_running = False
        self.is_paused = False
        self._stop_requested = False
        self._pause_event = asyncio.Event()
        self._pause_event.set()  # Initially not paused
        
        self.event_queue = EventQueue()
        self.time_manager = TimeManager(self.start_time)
        self.context = SimulationContext(self.time_manager)
        
        self.entities = {}
        self.components = {}

        self._active_components = []
        self._init_components = []
        
        self.result_writer = ResultWriter(self.result_path) if self.result_path else None
        self.progress_callback = None
        
        self._hourly_frames = []
        self._current_hour = 0
    
    def pause(self):
        """Pause the simulation"""
        if self.is_running and not self.is_paused:
            self.is_paused = True
            self._pause_event.clear()
            logger.info(f"Simulation paused at time {self.current_time}")
            for component in self._active_components:
                if hasattr(component, "on_pause"):
                    component.on_pause()
            
    def resume(self):
        """Resume the simulation"""
        if self.is_running and self.is_paused:
            self.is_paused = False
            self._pause_event.set()
            logger.info(f"Simulation resumed at time {self.current_time}")
            for component in self._active_components:
                if hasattr(component, "on_resume"):
                    component.on_resume()
            
    def stop(self):
        """Stop the simulation"""
        self._stop_requested = True
        if self.is_paused:
            self._pause_event.set()  # Unblock if paused
        logger.info(f"Simulation stop requested at time {self.current_time}")
        for component in self._active_components:
            if hasattr(component, "on_stop"):
                component.on_stop()
        
    def get_status(self):
        """Get current simulation status"""
        return {
            "is_running": self.is_running,
            "is_paused": self.is_paused,
            "current_time": self.current_time,
            "duration": self.duration,
            "progress": int((self.current_time / self.duration) * 100) if self.duration > 0 else 0
        }
        
    def set_progress_callback(self, callback):
        self.progress_callback = callback
        
    def register_component(self, component_id, component):
        self.components[component_id] = component
        self.context.register_component(component_id, component)
        
    def register_entity(self, entity):
        self.entities[entity.id] = entity
        entity.set_context(self.context)
        
    def remove_entity(self, entity_id):
        if entity_id in self.entities:
            entity = self.entities[entity_id]
            entity.on_destroy()
            entity.add_timeline_event(self.current_time, "destroyed", {})
            if self.result_writer:
                self.result_writer.write_entity_timeline(entity)
            del self.entities[entity_id]
            
    def schedule_event(self, time, event_type, data=None):
        self.event_queue.push(time, event_type, data or {})
        
    async def run(self):
        logger.info(f"Starting simulation for {self.duration} seconds")
        self.is_running = True
        self._stop_requested = False

        await self._execute_init_flow()
        await self._on_init()
        await self._on_start()
        
        try:
            for time_step in range(self.duration):
                if self._stop_requested:
                    logger.info(f"Simulation stopped at time {time_step}")
                    break

                await self._pause_event.wait()
                
                if self._stop_requested:
                    break
                    
                self.current_time = time_step
                self.time_manager.set_time(time_step)

                await self._process_events(time_step)
                await self._update_all(time_step)
                await self._late_update_all(time_step)
                self._record_frame(time_step)
                
                if (time_step + 1) % 3600 == 0:
                    await self._save_hourly_result()
                    
                if self.progress_callback and time_step % 60 == 0:
                    await self.progress_callback(time_step, self.duration)
                    
                await asyncio.sleep(0)
                
        except Exception as e:
            logger.error(f"Simulation error at time {self.current_time}: {e}")
            raise
        finally:
            await self._on_end()
            await self._on_destroy()
            
            if self._hourly_frames:
                await self._save_hourly_result()
                
            if self.result_writer:
                self.result_writer.write_statistics(self._collect_statistics())
            
            self.is_running = False
            logger.info("Simulation completed")
            
    async def _on_init(self):
        logger.debug("Initializing simulation")
        components_config = self.config.get("simFlow")
        if not components_config:
            components_config = self.config.get("components", [])
        self._load_components(components_config)
        self._active_components = list(self.components.values())

        for component in self._active_components:
            if hasattr(component, "on_init"):
                component.on_init()
                
    async def _on_start(self):
        logger.debug("Starting simulation")
        for component in self._active_components:
            if hasattr(component, "on_start"):
                component.on_start()
                
    async def _on_end(self):
        logger.debug("Ending simulation")
        for component in self._active_components:
            if hasattr(component, "on_end"):
                component.on_end()
                
        for entity in list(self.entities.values()):
            entity.on_end()
            entity.add_timeline_event(self.current_time, "ended", {})
            
    async def _on_destroy(self):
        logger.debug("Destroying simulation")
        for entity in list(self.entities.values()):
            if self.result_writer:
                self.result_writer.write_entity_timeline(entity)

        for component in self._active_components:
            if hasattr(component, "on_destroy"):
                component.on_destroy()
                
    async def _process_events(self, current_time):
        while self.event_queue.has_events_at(current_time):
            event = self.event_queue.pop()
            await self._handle_event(event)
            
    async def _handle_event(self, event):
        event_type = event.get("type")
        event_data = event.get("data", {})

        for component in self._active_components:
            if hasattr(component, "handle_event"):
                component.handle_event(event_type, event_data)
                
    async def _update_all(self, current_time):
        for component in self._active_components:
            if hasattr(component, "on_update"):
                component.on_update(current_time)
                
        for entity in list(self.entities.values()):
            entity.on_update(current_time)

    async def _late_update_all(self, current_time):
        for component in self._active_components:
            if hasattr(component, "on_late_update"):
                component.on_late_update(current_time)
            
    def _record_frame(self, time_step):
        sim_time = self.time_manager.get_formatted_time()
        
        entities_state = []
        for entity in self.entities.values():
            entities_state.append(entity.get_state())
            
        frame = {
            "time": time_step,
            "simTime": sim_time,
            "entities": entities_state,
            "events": []
        }
        
        self._hourly_frames.append(frame)
        
    async def _save_hourly_result(self):
        if not self.result_writer or not self._hourly_frames:
            return

        entity_count = len(self.entities)
        max_entities = self.context.get_stat("max_entities")
        if not isinstance(max_entities, int):
            max_entities = 0
        if entity_count > max_entities:
            self.context.set_stat("max_entities", entity_count)

        hourly_stats = self.context.get_stat("hourly_stats")
        if not isinstance(hourly_stats, list):
            hourly_stats = []
        hourly_stats.append({
            "hour": self._current_hour,
            "entityCount": entity_count,
            "arrivals": self.context.get_stat("arrivals", 0),
            "departures": self.context.get_stat("departures", 0)
        })
        self.context.set_stat("hourly_stats", hourly_stats)

        hour_data = {
            "hour": self._current_hour,
            "timeRange": {
                "start": self._current_hour * 3600,
                "end": min((self._current_hour + 1) * 3600 - 1, self.duration - 1)
            },
            "frames": self._hourly_frames,
            "statistics": {
                "entityCount": entity_count,
                "arrivals": self.context.get_stat("arrivals", 0),
                "departures": self.context.get_stat("departures", 0)
            }
        }
        
        self.result_writer.write_hourly_result(self._current_hour, hour_data)
        
        self._hourly_frames = []
        self._current_hour += 1
        
    def _load_components(self, components_config):
        from ..components import create_component

        self.context.set_shared("stepSize", self.step_size)
        image_source_config = self.config.get("imageSourceConfig")
        if image_source_config:
            self.context.set_shared("imageSourceConfig", image_source_config)

        base_data = self.config.get("baseData")
        if isinstance(base_data, dict):
            for key, value in base_data.items():
                self.context.set_shared(key, value)

        for comp_config in components_config:
            try:
                component = create_component(
                    comp_config.get("type"),
                    comp_config.get("id"),
                    comp_config.get("properties", {}),
                    self
                )
                if component:
                    self.register_component(comp_config["id"], component)
            except Exception as e:
                logger.error(f"Failed to load component {comp_config.get('id')}: {e}")

    async def _execute_init_flow(self):
        init_components = self.config.get("initFlow", [])
        if not init_components:
            return
        logger.debug("Executing init flow")
        self.context.clear_components()
        self.components = {}
        self._init_components = []
        self._load_components(init_components)
        self._init_components = list(self.components.values())
        for component in self._init_components:
            if hasattr(component, "on_init"):
                component.on_init()
        for component in self._init_components:
            if hasattr(component, "on_start"):
                component.on_start()
        for component in self._init_components:
            if hasattr(component, "on_end"):
                component.on_end()
        for component in self._init_components:
            if hasattr(component, "on_destroy"):
                component.on_destroy()
        self.context.clear_components()
        self.components = {}
                
    def _collect_statistics(self):
        return {
            "totalArrivals": self.context.get_stat("arrivals", 0),
            "totalDepartures": self.context.get_stat("departures", 0),
            "avgTaxiTime": self.context.get_stat("avg_taxi_time", 0),
            "maxEntities": self.context.get_stat("max_entities", 0),
            "hourlyStats": self.context.get_stat("hourly_stats", [])
        }
