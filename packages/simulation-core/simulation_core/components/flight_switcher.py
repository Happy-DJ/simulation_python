from datetime import datetime
from loguru import logger
from .base import BaseComponent


class FlightSwitcherComponent(BaseComponent):
    def __init__(self, component_id, properties=None, engine=None):
        super().__init__(component_id, properties, engine)
        self.pending_switches = {}
        self.flight_data = []
        
    def on_start(self):
        data_source = self.get_property("dataSource")
        if data_source:
            self.flight_data = self.call_ref(data_source) or []
            
    def checkSwitch(self, entity):
        if not entity or not hasattr(entity, "aircraft_no"):
            return
            
        aircraft_no = entity.aircraft_no
        current_flight = entity.flight_no
        
        next_flight = self._find_next_flight(aircraft_no, current_flight)
        if next_flight:
            self.pending_switches[entity.id] = {
                "entity": entity,
                "next_flight": next_flight
            }
            
    def _find_next_flight(self, aircraft_no, current_flight_no):
        match_field = self.get_property("matchField", "机号")
        matching_flights = [
            f for f in self.flight_data 
            if f.get(match_field) == aircraft_no and f.get("航班号") != current_flight_no
        ]
        
        if not matching_flights:
            return None
            
        for flight in matching_flights:
            flag = flight.get("航班进出标志", "")
            if flag == "D":
                return flight
                
        return matching_flights[0] if matching_flights else None
        
    def on_update(self, current_time):
        if not self.engine:
            return
            
        current_datetime = self.engine.time_manager.get_current_time()
        
        completed_switches = []
        for entity_id, switch_info in self.pending_switches.items():
            entity = switch_info["entity"]
            next_flight = switch_info["next_flight"]
            
            plan_time_str = next_flight.get("计划到达时间") or next_flight.get("计划起飞时间")
            if not plan_time_str:
                continue
                
            try:
                plan_time = datetime.strptime(str(plan_time_str), "%Y-%m-%d %H:%M:%S")
            except:
                continue
                
            if plan_time <= current_datetime:
                entity.switch_flight(next_flight.get("航班号"), next_flight)
                entity.set_state("departing" if next_flight.get("航班进出标志") == "D" else "arriving")
                entity.add_timeline_event(current_time, "flight_switched", {
                    "newFlightNo": next_flight.get("航班号"),
                    "flightFlag": next_flight.get("航班进出标志")
                })
                
                completed_switches.append(entity_id)
                self.emit_event("onFlightSwitched", entity)
                
        for entity_id in completed_switches:
            del self.pending_switches[entity_id]

