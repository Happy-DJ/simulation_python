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
    # 独立的流程数据字段，用于单独更新流程而不需要传递完整config
    initFlow: Optional[List[Dict[str, Any]]] = None
    simFlow: Optional[List[Dict[str, Any]]] = None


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


# ============ Legacy Component Schemas (for backward compatibility) ============

class LegacyComponentProperty(BaseModel):
    """Legacy component property definition (for backward compatibility)"""
    name: str
    label: str
    type: str  # string, number, boolean, component_ref, select
    required: bool = False
    default: Any = None
    options: Optional[List[Dict[str, Any]]] = None  # For select type
    description: Optional[str] = None


class LegacyComponentDefinition(BaseModel):
    """Legacy component definition (for backward compatibility)"""
    id: str
    name: str
    description: str
    category: str
    icon: str
    properties: List[LegacyComponentProperty]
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


# ============ Component Category Schemas ============

class ComponentCategoryCreate(BaseModel):
    """Create component category request"""
    name: str = Field(..., min_length=1, max_length=100)
    code: str = Field(..., min_length=1, max_length=50)
    icon: str = "Folder"
    iconColor: str = "#409EFF"
    parentId: Optional[str] = None
    sortOrder: int = 0
    type: str = Field(..., pattern="^(image_source|scenario)$")


class ComponentCategoryUpdate(BaseModel):
    """Update component category request"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    icon: Optional[str] = None
    iconColor: Optional[str] = None
    parentId: Optional[str] = None
    sortOrder: Optional[int] = None


class ComponentCategoryReorder(BaseModel):
    """Reorder categories request"""
    items: List[Dict[str, Any]]  # [{id, parentId, sortOrder}, ...]


class ComponentCategoryResponse(BaseModel):
    """Component category response"""
    id: str
    name: str
    code: str
    icon: str
    iconColor: str
    parentId: Optional[str]
    sortOrder: int
    type: str
    componentCount: int = 0
    isBuiltin: bool = False
    createdAt: Optional[datetime]
    updatedAt: Optional[datetime]


# ============ Component Schemas ============

class ComponentPropertyOption(BaseModel):
    """Option for enum/select/radio/checkbox type property"""
    key: Optional[str] = None
    value: str | int | bool
    label: str
    disabled: bool = False


class ComponentPropertyLayout(BaseModel):
    """Layout metadata for property form rendering"""
    groupKey: Optional[str] = None
    groupTitle: Optional[str] = None
    span: Optional[int] = None
    row: Optional[int] = None
    inline: Optional[bool] = None


class ComponentPropertyUploadConfig(BaseModel):
    """Upload configuration for upload form type"""
    accept: Optional[List[str]] = None
    multiple: Optional[bool] = None
    limit: Optional[int] = None


class ComponentPropertyOptionConfig(BaseModel):
    """Field mapping config for options JSON"""
    keyField: Optional[str] = None
    valueField: Optional[str] = None
    labelField: Optional[str] = None


class ComponentPropertyDef(BaseModel):
    """Component property definition"""
    name: str
    label: str
    type: Optional[str] = None  # legacy field
    formType: Optional[str] = None
    required: bool = False
    disabled: bool = False
    default: Any = None
    formProps: Optional[Dict[str, Any]] = None
    uploadConfig: Optional[ComponentPropertyUploadConfig] = None
    layout: Optional[ComponentPropertyLayout] = None
    options: Optional[List[ComponentPropertyOption]] = None
    optionConfig: Optional[ComponentPropertyOptionConfig] = None
    description: Optional[str] = None
    accept: Optional[str] = None  # legacy field
    contentPosition: Optional[str] = None  # divider: left/center/right
    borderStyle: Optional[str] = None  # divider: solid/dashed/dotted etc.


class ComponentInputDef(BaseModel):
    """Component input definition"""
    name: str
    label: str


class ComponentOutputDef(BaseModel):
    """Component output definition"""
    name: str
    label: str


class ComponentLifecycleDef(BaseModel):
    """Lifecycle hook definition for scenario flow outputs"""
    key: str
    label: str
    enabled: Optional[bool] = True
    description: Optional[str] = None
    code: Optional[str] = None


class ComponentMethodParamDef(BaseModel):
    """Structured method param definition"""
    name: str
    type: str
    required: Optional[bool] = False
    default: Optional[Any] = None
    description: Optional[str] = None


class ComponentMethodDef(BaseModel):
    """Component method definition"""
    name: str
    label: str
    params: Optional[List[ComponentMethodParamDef]] = None
    returns: Optional[str] = None  # legacy field
    returnType: Optional[str] = None
    language: Optional[str] = None
    code: Optional[str] = None


class ComponentDefinition(BaseModel):
    """Component definition structure"""
    properties: List[ComponentPropertyDef] = []
    lifecycle: Optional[List[ComponentLifecycleDef]] = None
    methods: List[ComponentMethodDef] = []
    inputs: List[ComponentInputDef] = []  # deprecated: compatibility only
    outputs: List[ComponentOutputDef] = []  # deprecated: compatibility only


class ComponentCreate(BaseModel):
    """Create component request"""
    name: str = Field(..., min_length=1, max_length=100)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None
    icon: str = "Box"
    iconColor: str = "#409EFF"
    backgroundColor: str = "#1E293B"
    titleColor: str = "#FFFFFF"
    titlePosition: str = "bottom"
    categoryId: Optional[str] = None
    type: str = Field(..., pattern="^(image_source|scenario)$")
    scope: Optional[str] = Field(None, pattern="^(init|sim|common)$")
    definition: ComponentDefinition = ComponentDefinition()


class ComponentUpdate(BaseModel):
    """Update component request"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    description: Optional[str] = None
    icon: Optional[str] = None
    iconColor: Optional[str] = None
    backgroundColor: Optional[str] = None
    titleColor: Optional[str] = None
    titlePosition: Optional[str] = None
    categoryId: Optional[str] = None
    scope: Optional[str] = Field(None, pattern="^(init|sim|common)$")
    status: Optional[str] = Field(None, pattern="^(enabled|disabled)$")
    definition: Optional[ComponentDefinition] = None
    changeSummary: Optional[str] = None  # Required when updating definition


class ComponentStatusUpdate(BaseModel):
    """Update component status request"""
    status: str = Field(..., pattern="^(enabled|disabled)$")


class ComponentResponse(BaseModel):
    """Component response"""
    id: str
    name: str
    code: str
    description: Optional[str]
    icon: str
    iconColor: str
    backgroundColor: str
    titleColor: str
    titlePosition: str
    categoryId: Optional[str]
    type: str
    scope: Optional[str]
    status: str
    version: int
    definition: ComponentDefinition
    isBuiltin: bool = False
    createdAt: Optional[datetime]
    updatedAt: Optional[datetime]


# ============ Component Version Schemas ============

class ComponentVersionResponse(BaseModel):
    """Component version response"""
    id: str
    componentId: str
    version: int
    changeSummary: Optional[str]
    definition: ComponentDefinition
    createdAt: Optional[datetime]


class ComponentVersionSwitch(BaseModel):
    """Switch to specific version request"""
    changeSummary: Optional[str] = "切换到历史版本"


# ============ Split Component Schemas ============

class ResourceComponentCategoryCreate(BaseModel):
    """Create resource component category request"""
    name: str = Field(..., min_length=1, max_length=100)
    code: str = Field(..., min_length=1, max_length=50)
    icon: str = "Folder"
    iconColor: str = "#409EFF"
    parentId: Optional[str] = None
    sortOrder: int = 0


class ResourceComponentCategoryUpdate(BaseModel):
    """Update resource component category request"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    icon: Optional[str] = None
    iconColor: Optional[str] = None
    parentId: Optional[str] = None
    sortOrder: Optional[int] = None


class ResourceComponentCategoryResponse(BaseModel):
    """Resource component category response"""
    id: str
    name: str
    code: str
    icon: str
    iconColor: str
    parentId: Optional[str]
    sortOrder: int
    componentCount: int = 0
    isBuiltin: bool = False
    createdAt: Optional[datetime]
    updatedAt: Optional[datetime]


class ResourceComponentDefinition(BaseModel):
    """Resource component definition (properties only)"""
    properties: List[ComponentPropertyDef] = []


class ResourceComponentCreate(BaseModel):
    """Create resource component request"""
    name: str = Field(..., min_length=1, max_length=100)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None
    icon: str = "Box"
    iconColor: str = "#409EFF"
    categoryId: Optional[str] = None
    definition: ResourceComponentDefinition = ResourceComponentDefinition()


class ResourceComponentUpdate(BaseModel):
    """Update resource component request"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    description: Optional[str] = None
    icon: Optional[str] = None
    iconColor: Optional[str] = None
    categoryId: Optional[str] = None
    status: Optional[str] = Field(None, pattern="^(enabled|disabled)$")
    definition: Optional[ResourceComponentDefinition] = None


class ResourceComponentResponse(BaseModel):
    """Resource component response"""
    id: str
    name: str
    code: str
    description: Optional[str]
    icon: str
    iconColor: str
    categoryId: Optional[str]
    status: str
    version: int
    definition: ResourceComponentDefinition
    isBuiltin: bool = False
    createdAt: Optional[datetime]
    updatedAt: Optional[datetime]


class SimulationComponentCategoryCreate(BaseModel):
    """Create simulation component category request"""
    name: str = Field(..., min_length=1, max_length=100)
    code: str = Field(..., min_length=1, max_length=50)
    icon: str = "Folder"
    iconColor: str = "#409EFF"
    parentId: Optional[str] = None
    sortOrder: int = 0


class SimulationComponentCategoryUpdate(BaseModel):
    """Update simulation component category request"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    icon: Optional[str] = None
    iconColor: Optional[str] = None
    parentId: Optional[str] = None
    sortOrder: Optional[int] = None


class SimulationComponentCategoryResponse(BaseModel):
    """Simulation component category response"""
    id: str
    name: str
    code: str
    icon: str
    iconColor: str
    parentId: Optional[str]
    sortOrder: int
    componentCount: int = 0
    isBuiltin: bool = False
    createdAt: Optional[datetime]
    updatedAt: Optional[datetime]


class SimulationComponentCreate(BaseModel):
    """Create simulation component request"""
    name: str = Field(..., min_length=1, max_length=100)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None
    icon: str = "Box"
    iconColor: str = "#409EFF"
    backgroundColor: str = "#1E293B"
    titleColor: str = "#FFFFFF"
    titlePosition: str = "bottom"
    categoryId: Optional[str] = None
    scope: str = Field("common", pattern="^(init|sim|common)$")
    definition: ComponentDefinition = ComponentDefinition()


class SimulationComponentUpdate(BaseModel):
    """Update simulation component request"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    description: Optional[str] = None
    icon: Optional[str] = None
    iconColor: Optional[str] = None
    backgroundColor: Optional[str] = None
    titleColor: Optional[str] = None
    titlePosition: Optional[str] = None
    categoryId: Optional[str] = None
    scope: Optional[str] = Field(None, pattern="^(init|sim|common)$")
    status: Optional[str] = Field(None, pattern="^(enabled|disabled)$")
    definition: Optional[ComponentDefinition] = None
    changeSummary: Optional[str] = None


class SimulationComponentResponse(BaseModel):
    """Simulation component response"""
    id: str
    name: str
    code: str
    description: Optional[str]
    icon: str
    iconColor: str
    backgroundColor: str
    titleColor: str
    titlePosition: str
    categoryId: Optional[str]
    scope: str
    status: str
    version: int
    definition: ComponentDefinition
    isBuiltin: bool = False
    createdAt: Optional[datetime]
    updatedAt: Optional[datetime]


class SimulationComponentVersionResponse(BaseModel):
    """Simulation component version response"""
    id: str
    componentId: str
    version: int
    changeSummary: Optional[str]
    definition: ComponentDefinition
    createdAt: Optional[datetime]


class ModelCategoryCreate(BaseModel):
    """Create model category request"""
    name: str = Field(..., min_length=1, max_length=100)
    code: str = Field(..., min_length=1, max_length=50)
    icon: str = "Folder"
    iconColor: str = "#409EFF"
    parentId: Optional[str] = None
    sortOrder: int = 0


class ModelCategoryUpdate(BaseModel):
    """Update model category request"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    icon: Optional[str] = None
    iconColor: Optional[str] = None
    parentId: Optional[str] = None
    sortOrder: Optional[int] = None


class ModelCategoryReorder(BaseModel):
    """Reorder model categories request"""
    items: List[Dict[str, Any]]


class Model3DCreate(BaseModel):
    """Create 3D model request (after file upload)"""
    name: str = Field(..., min_length=1, max_length=100)
    code: str = Field(..., min_length=1, max_length=50)
    description: Optional[str] = None
    categoryId: Optional[str] = None
    tags: Optional[List[str]] = None
    version: int = 1


class Model3DUpdate(BaseModel):
    """Update 3D model request"""
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    code: Optional[str] = Field(None, min_length=1, max_length=50)
    description: Optional[str] = None
    categoryId: Optional[str] = None
    status: Optional[str] = Field(None, pattern="^(enabled|disabled)$")
    tags: Optional[List[str]] = None
    version: Optional[int] = None


class OfflineSimulationCreate(BaseModel):
    """Create offline simulation request"""
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None


class OfflineSimulationResponse(BaseModel):
    """Offline simulation response"""
    id: str
    name: str
    description: Optional[str]
    trajectoryPath: str
    backgroundImage: Optional[str]
    frameCount: int
    duration: int
    canvasWidth: int = 1200
    canvasHeight: int = 800
    createdAt: Optional[datetime]
    updatedAt: Optional[datetime]


class OfflineSimulationList(BaseModel):
    """Offline simulation list response"""
    items: List["OfflineSimulationResponse"]
    total: int
    page: int
    size: int
