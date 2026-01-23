"""
Pydantic schemas for API request/response validation
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


# ============ Image Source Schemas ============

class ResourceItem(BaseModel):
    """Resource item in image source (runway, gate, etc.)"""
    id: str
    type: str  # runway, runway_head, gate, stand
    name: str
    position: Dict[str, float]  # {"x": 0, "y": 0}
    properties: Dict[str, Any] = {}
    icon: Optional[str] = None
    image: Optional[str] = None


class PathPoint(BaseModel):
    """Point in a path"""
    x: float
    y: float
    controlPoint1: Optional[Dict[str, float]] = None  # Bezier control point
    controlPoint2: Optional[Dict[str, float]] = None
    tags: Optional[List[str]] = None
    tag: Optional[str] = None


class PathItem(BaseModel):
    """Path/route in image source"""
    id: str
    name: str
    points: List[PathPoint]
    width: float = 10
    properties: Dict[str, Any] = {}


class ImageSourceConfig(BaseModel):
    """Image source configuration"""
    width: int = 1920
    height: int = 1080
    scale: float = 1.0
    resources: List[ResourceItem] = []
    paths: List[PathItem] = []


class ImageSourceCreate(BaseModel):
    """Create image source request"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None


class ImageSourceUpdate(BaseModel):
    """Update image source request"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    backgroundImage: Optional[str] = None
    config: Optional[ImageSourceConfig] = None


class ImageSourceResponse(BaseModel):
    """Image source response"""
    id: str
    name: str
    description: Optional[str]
    backgroundImage: Optional[str]
    config: ImageSourceConfig
    createdAt: Optional[datetime]
    updatedAt: Optional[datetime]


# ============ Scenario Schemas ============

class ComponentRef(BaseModel):
    """Reference to another component"""
    ref: str  # Component ID
    method: str  # Method name
    params: List[Any] = []


class ComponentConnection(BaseModel):
    """Connection between components"""
    output: str  # Output event name
    target: str  # Target component ID
    input: str  # Target method name


class ScenarioComponent(BaseModel):
    """Component in scenario"""
    id: str
    type: str
    name: str
    position: Dict[str, float]  # {"x": 0, "y": 0} on canvas
    properties: Dict[str, Any] = {}
    connections: List[ComponentConnection] = []


class ScenarioConfig(BaseModel):
    """Scenario configuration"""
    imageSourceId: Optional[str] = None
    components: List[ScenarioComponent] = []
    initFlow: List[ScenarioComponent] = []
    simFlow: List[ScenarioComponent] = []
    baseData: Dict[str, Any] = {}
    simulationDuration: int = 86400  # 24 hours
    stepSize: int = 1  # 1 second


class ScenarioCreate(BaseModel):
    """Create scenario request"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None


class ScenarioUpdate(BaseModel):
    """Update scenario request"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    imageSourceId: Optional[str] = None
    config: Optional[ScenarioConfig] = None


class ScenarioResponse(BaseModel):
    """Scenario response"""
    id: str
    name: str
    description: Optional[str]
    imageSourceId: Optional[str]
    config: ScenarioConfig
    createdAt: Optional[datetime]
    updatedAt: Optional[datetime]


# ============ Simulation Schemas ============

class SimulationCreate(BaseModel):
    """Create/start simulation request"""
    scenarioId: str
    duration: int = 86400  # 24 hours in seconds


class SimulationResponse(BaseModel):
    """Simulation response"""
    id: str
    scenarioId: str
    status: str
    progress: int
    duration: int
    resultPath: Optional[str]
    errorMessage: Optional[str]
    startedAt: Optional[datetime]
    completedAt: Optional[datetime]
    createdAt: Optional[datetime]


class EntityState(BaseModel):
    """Entity state at a point in time"""
    id: str
    type: str
    position: Dict[str, float]
    state: str
    properties: Dict[str, Any] = {}


class SimulationFrame(BaseModel):
    """Single frame of simulation data"""
    time: int  # Simulation time in seconds
    simTime: str  # Formatted time string
    entities: List[EntityState]
    events: List[Dict[str, Any]] = []


class SimulationFrameResponse(BaseModel):
    """Response for frame query"""
    frame: SimulationFrame
    totalFrames: int
    currentHour: int


# ============ Component Schemas ============

class ComponentProperty(BaseModel):
    """Component property definition"""
    name: str
    label: str
    type: str  # string, number, boolean, component_ref, select
    required: bool = False
    default: Any = None
    options: Optional[List[Dict[str, Any]]] = None  # For select type
    description: Optional[str] = None


class ComponentDefinition(BaseModel):
    """Component definition"""
    id: str
    name: str
    description: str
    category: str
    icon: str
    properties: List[ComponentProperty]
    inputs: List[Dict[str, str]] = []
    outputs: List[Dict[str, str]] = []
    methods: List[Dict[str, str]] = []


# ============ Statistics Schemas ============

class SimulationStatistics(BaseModel):
    """Simulation statistics"""
    totalArrivals: int = 0
    totalDepartures: int = 0
    avgTaxiTime: float = 0
    maxEntities: int = 0
    hourlyStats: List[Dict[str, Any]] = []
