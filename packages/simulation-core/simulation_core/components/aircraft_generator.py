from datetime import datetime
from loguru import logger
from .base import BaseComponent
from ..entities.aircraft import Aircraft


class AircraftGeneratorComponent(BaseComponent):
    def __init__(self, component_id, properties=None, engine=None):
        super().__init__(component_id, properties, engine)
        self.flight_data = []
        self.created_aircrafts = {}
        self.time_manager = None
        
    def on_init(self):
        if self.engine:
            self.time_manager = self.engine.time_manager
            
    def on_start(self):
        data_source = self.get_property("dataSource")
        if data_source:
            self.flight_data = self.call_ref(data_source) or []
            logger.info(f"AircraftGenerator loaded {len(self.flight_data)} flights")
            
    def on_update(self, current_time):
        if not self.time_manager:
            return
            
        current_datetime = self.time_manager.get_current_time()
        
        for flight in self.flight_data:
            aircraft_no = flight.get("机号")
            if aircraft_no in self.created_aircrafts:
                continue
                
            flight_flag = flight.get("航班进出标志", "")
            
            if flight_flag == "A":
                plan_time_str = flight.get("计划到达时间")
            else:
                plan_time_str = flight.get("计划起飞时间")
                
            if not plan_time_str:
                continue
                
            try:
                plan_time = datetime.strptime(str(plan_time_str), "%Y-%m-%d %H:%M:%S")
            except:
                continue
                
            if plan_time <= current_datetime:
                self._create_aircraft(flight, current_time)
                
    def _create_aircraft(self, flight, current_time):
        aircraft_no = flight.get("机号")
        flight_no = flight.get("航班号")
        flight_flag = flight.get("航班进出标志", "A")
        
        aircraft = Aircraft(
            entity_id=f"aircraft_{aircraft_no}",
            aircraft_no=aircraft_no,
            flight_no=flight_no,
            flight_data=flight
        )
        
        position_source = self.get_property("positionSource")
        position_method = self.get_property("positionMethod")
        position_param = self.get_property("positionParam")
        if position_source:
            context_data = {"flightData": flight}
            ref_config = dict(position_source) if isinstance(position_source, dict) else None
            if ref_config:
                if position_method:
                    ref_config["method"] = position_method
                if position_param:
                    ref_config["params"] = [position_param]
                else:
                    fallback_param = flight.get("跑道编号") if flight_flag == "A" else flight.get("机位")
                    ref_config["params"] = [fallback_param] if fallback_param else []
                pos = self.call_ref_with_context(ref_config, context_data)
            else:
                pos = None
                
            if pos:
                aircraft.set_position(pos.get("x", 0), pos.get("y", 0))
                
        if flight_flag == "A":
            aircraft.set_state("arriving")
        else:
            aircraft.set_state("departing")
            
        aircraft.add_timeline_event(current_time, "created", {
            "flightNo": flight_no,
            "flightFlag": flight_flag
        })
        
        self.created_aircrafts[aircraft_no] = aircraft
        
        if self.engine:
            self.engine.register_entity(aircraft)
            self.engine.context.increment_stat("arrivals" if flight_flag == "A" else "departures")
            
        self.emit_event("onAircraftCreated", aircraft)
        logger.debug(f"Created aircraft {aircraft_no} for flight {flight_no}")
        
    def getActiveAircrafts(self):
        return list(self.created_aircrafts.values())
