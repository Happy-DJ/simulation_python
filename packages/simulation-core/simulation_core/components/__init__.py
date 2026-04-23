from .base import BaseComponent
from .static_data import StaticDataComponent
from .aircraft_generator import AircraftGeneratorComponent
from .resource_coordinate import ResourceCoordinateComponent
from .pathfinder import PathfinderComponent
from .condition_judgment import ConditionJudgmentComponent
from .destroyer import DestroyerComponent
from .api_data import ApiDataComponent
from .data_process import DataProcessComponent
from .loop_execution import LoopExecutionComponent


COMPONENT_REGISTRY = {
    "static_data": StaticDataComponent,
    "api_data": ApiDataComponent,
    "data_process": DataProcessComponent,
    "aircraft_generator": AircraftGeneratorComponent,
    "resource_coordinate": ResourceCoordinateComponent,
    "pathfinder": PathfinderComponent,
    "condition_judgment": ConditionJudgmentComponent,
    "destroyer": DestroyerComponent,
    "loop_execution": LoopExecutionComponent,
}


def create_component(component_type, component_id, properties, engine):
    component_class = COMPONENT_REGISTRY.get(component_type)
    if component_class:
        return component_class(component_id, properties, engine)
    return None


def get_available_components():
    return list(COMPONENT_REGISTRY.keys())
