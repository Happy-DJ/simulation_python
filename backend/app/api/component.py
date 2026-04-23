"""
Component Management API endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_
from typing import List, Optional, Dict, Any
import uuid
import json

from ..database.sqlite import (
    get_db,
    ComponentCategoryModel,
    ComponentModel,
    ComponentVersionModel,
    ResourceComponentCategoryModel,
    ResourceComponentModel,
    SimulationComponentCategoryModel,
    SimulationComponentModel,
    async_session
)
from ..models.schemas import (
    ComponentCategoryCreate,
    ComponentCategoryUpdate,
    ComponentCategoryReorder,
    ComponentCreate,
    ComponentUpdate,
    ComponentStatusUpdate,
    ComponentVersionSwitch,
    ComponentDefinition
)
from .sse import broadcast_category_update, broadcast_component_change, broadcast_category_change


DEFAULT_LIFECYCLE = [
    {"key": "init", "label": "INITIALIZE", "enabled": True, "description": "组件实例化时"},
    {"key": "start", "label": "START", "enabled": True, "description": "仿真开始时"},
    {"key": "update", "label": "UPDATE", "enabled": True, "description": "仿真时钟推进时"},
    {"key": "lateUpdate", "label": "LATEUPDATE", "enabled": True, "description": "Update 完成后"},
    {"key": "pause", "label": "PAUSE", "enabled": True, "description": "仿真暂停时"},
    {"key": "resume", "label": "RESUME", "enabled": True, "description": "仿真恢复时"},
    {"key": "stop", "label": "STOP", "enabled": True, "description": "仿真停止时"},
    {"key": "destroy", "label": "DESTROY", "enabled": True, "description": "组件销毁时"},
    {"key": "entityCreated", "label": "ENTITY_CREATED", "enabled": True, "description": "实体创建时"},
    {"key": "entityDestroyed", "label": "ENTITY_DESTROYED", "enabled": True, "description": "实体销毁时"},
    {"key": "flowCondition", "label": "FLOW_CONDITION", "enabled": True, "description": "流程条件触发时"}
]


LEGACY_TO_FORM_TYPE = {
    "string": "input",
    "number": "input-number",
    "boolean": "switch",
    "select": "select",
    "file": "upload",
    "json": "json-editor",
    "component_ref": "component-ref",
    "image_source_ref": "image-source-ref",
    "conditions": "conditions"
}

FORM_TO_LEGACY_TYPE = {value: key for key, value in LEGACY_TO_FORM_TYPE.items()}


def _default_lifecycle() -> List[Dict[str, Any]]:
    return [dict(item) for item in DEFAULT_LIFECYCLE]


def _normalize_property_definition(prop: Dict[str, Any]) -> Dict[str, Any]:
    normalized = dict(prop or {})

    legacy_type = normalized.get("type")
    form_type = normalized.get("formType") or LEGACY_TO_FORM_TYPE.get(legacy_type, "input")
    normalized["formType"] = form_type
    normalized["type"] = legacy_type or FORM_TO_LEGACY_TYPE.get(form_type, "string")

    if form_type == "upload":
        upload_config = dict(normalized.get("uploadConfig") or {})

        accept_from_upload = upload_config.get("accept")
        accept_from_legacy = normalized.get("accept")

        if "accept" not in upload_config and accept_from_legacy:
            if isinstance(accept_from_legacy, str):
                accepts = [item.strip() for item in accept_from_legacy.split(",") if item.strip()]
                upload_config["accept"] = accepts if accepts else [accept_from_legacy]
            elif isinstance(accept_from_legacy, list):
                upload_config["accept"] = [str(item) for item in accept_from_legacy if item is not None]

        if not normalized.get("accept") and isinstance(accept_from_upload, list) and accept_from_upload:
            normalized["accept"] = ",".join(str(item) for item in accept_from_upload)

        normalized["uploadConfig"] = upload_config

    options = normalized.get("options")
    if isinstance(options, list):
        normalized_options = []
        for idx, option in enumerate(options):
            if isinstance(option, dict):
                value = option.get("value")
                if value is None:
                    value = option.get("key", idx)
                normalized_options.append({
                    "key": str(option.get("key") or idx),
                    "value": value,
                    "label": option.get("label") or str(value),
                    "disabled": bool(option.get("disabled", False))
                })
            else:
                normalized_options.append({
                    "key": str(idx),
                    "value": option,
                    "label": str(option),
                    "disabled": False
                })
        normalized["options"] = normalized_options

    return normalized


def _normalize_method_definition(method: Dict[str, Any]) -> Dict[str, Any]:
    normalized = dict(method or {})
    normalized["returnType"] = normalized.get("returnType") or normalized.get("returns") or "void"
    normalized["returns"] = normalized.get("returns") or normalized.get("returnType")

    params = normalized.get("params")
    normalized_params: List[Dict[str, Any]] = []
    if isinstance(params, list):
        for param in params:
            if isinstance(param, dict):
                normalized_params.append({
                    "name": param.get("name", ""),
                    "type": param.get("type", "any"),
                    "required": bool(param.get("required", False)),
                    "default": param.get("default"),
                    "description": param.get("description")
                })
            elif isinstance(param, str):
                normalized_params.append({"name": param, "type": "any", "required": False})
    normalized["params"] = normalized_params

    if normalized.get("language") not in ["java", "python", "javascript"]:
        normalized["language"] = "java"
    normalized["code"] = normalized.get("code") or ""

    return normalized


def _normalize_component_definition_dict(definition: Dict[str, Any] | None) -> Dict[str, Any]:
    raw = dict(definition or {})

    properties = raw.get("properties") if isinstance(raw.get("properties"), list) else []
    methods = raw.get("methods") if isinstance(raw.get("methods"), list) else []
    inputs = raw.get("inputs") if isinstance(raw.get("inputs"), list) else []
    outputs = raw.get("outputs") if isinstance(raw.get("outputs"), list) else []

    lifecycle = raw.get("lifecycle") if isinstance(raw.get("lifecycle"), list) else []
    if not lifecycle:
        lifecycle = []
        output_name_set = {
            out.get("name")
            for out in outputs
            if isinstance(out, dict) and out.get("name")
        }
        for hook in _default_lifecycle():
            matched_output = next(
                (
                    out for out in outputs
                    if isinstance(out, dict) and out.get("name") == hook["key"]
                ),
                None
            )
            lifecycle.append({
                "key": hook["key"],
                "label": matched_output.get("label") if isinstance(matched_output, dict) and matched_output.get("label") else hook["label"],
                "enabled": hook["key"] in output_name_set if outputs else bool(hook.get("enabled", True)),
                "description": hook.get("description")
            })

    default_lifecycle_map = {item["key"]: item for item in _default_lifecycle()}
    normalized_lifecycle: List[Dict[str, Any]] = []
    existed_keys = set()
    for hook in lifecycle:
        if not isinstance(hook, dict):
            continue
        key = hook.get("key")
        if not key or key in existed_keys:
            continue
        existed_keys.add(key)
        default_hook = default_lifecycle_map.get(key)
        normalized_lifecycle.append({
            "key": key,
            "label": hook.get("label") or (default_hook["label"] if default_hook else key),
            "enabled": bool(hook.get("enabled", True)),
            "description": hook.get("description") or (default_hook.get("description") if default_hook else None)
        })

    if not normalized_lifecycle:
        normalized_lifecycle = _default_lifecycle()

    lifecycle_output_map = {
        hook["key"]: {
            "name": hook["key"],
            "label": hook.get("label") or hook["key"]
        }
        for hook in normalized_lifecycle
        if hook.get("enabled", True)
    }

    normalized_outputs = list(lifecycle_output_map.values())

    # 双轨兼容：保留 legacy outputs 自定义输出（非生命周期 key）
    for output in outputs:
        if not isinstance(output, dict):
            continue
        output_name = output.get("name")
        if not output_name:
            continue
        if output_name in lifecycle_output_map:
            continue
        normalized_outputs.append({
            "name": output_name,
            "label": output.get("label") or output_name
        })

    normalized_inputs = []
    for item in inputs:
        if not isinstance(item, dict):
            continue
        name = item.get("name")
        if not name:
            continue
        normalized_inputs.append({
            "name": name,
            "label": item.get("label") or name
        })

    return {
        "properties": [_normalize_property_definition(p) for p in properties if isinstance(p, dict)],
        "lifecycle": normalized_lifecycle,
        "methods": [_normalize_method_definition(m) for m in methods if isinstance(m, dict)],
        "inputs": normalized_inputs,
        "outputs": normalized_outputs
    }


def _normalize_definition_payload(definition: Any) -> Dict[str, Any]:
    if isinstance(definition, str):
        try:
            parsed = json.loads(definition)
        except json.JSONDecodeError:
            parsed = {}
    elif isinstance(definition, dict):
        parsed = definition
    elif hasattr(definition, "model_dump"):
        parsed = definition.model_dump()
    else:
        parsed = {}

    if not isinstance(parsed, dict):
        parsed = {}

    return _normalize_component_definition_dict(parsed)


def _dump_normalized_definition(definition: Any) -> str:
    normalized = _normalize_definition_payload(definition)
    return json.dumps(normalized, ensure_ascii=False)


def _component_to_response(component: ComponentModel) -> Dict[str, Any]:
    data = component.to_dict()
    data["definition"] = _normalize_definition_payload(data.get("definition"))
    return data


def _resource_category_to_legacy_response(category: ResourceComponentCategoryModel) -> Dict[str, Any]:
    return {
        "id": category.id,
        "name": category.name,
        "code": category.code,
        "icon": category.icon,
        "iconColor": category.icon_color,
        "parentId": category.parent_id,
        "sortOrder": category.sort_order,
        "type": "image_source",
        "componentCount": category.component_count,
        "isBuiltin": bool(category.is_builtin) if category.is_builtin is not None else False,
        "createdAt": category.created_at.isoformat() if category.created_at else None,
        "updatedAt": category.updated_at.isoformat() if category.updated_at else None,
    }


def _simulation_category_to_legacy_response(category: SimulationComponentCategoryModel) -> Dict[str, Any]:
    return {
        "id": category.id,
        "name": category.name,
        "code": category.code,
        "icon": category.icon,
        "iconColor": category.icon_color,
        "parentId": category.parent_id,
        "sortOrder": category.sort_order,
        "type": "scenario",
        "componentCount": category.component_count,
        "isBuiltin": bool(category.is_builtin) if category.is_builtin is not None else False,
        "createdAt": category.created_at.isoformat() if category.created_at else None,
        "updatedAt": category.updated_at.isoformat() if category.updated_at else None,
    }


def _resource_component_to_legacy_response(component: ResourceComponentModel) -> Dict[str, Any]:
    data = {
        "id": component.id,
        "name": component.name,
        "code": component.code,
        "description": component.description,
        "icon": component.icon,
        "iconColor": component.icon_color,
        "backgroundColor": "#1E293B",
        "titleColor": "#FFFFFF",
        "titlePosition": "bottom",
        "categoryId": component.category_id,
        "type": "image_source",
        "scope": None,
        "status": component.status,
        "version": component.version,
        "definition": _normalize_definition_payload(component.definition),
        "isBuiltin": bool(component.is_builtin) if component.is_builtin is not None else False,
        "createdAt": component.created_at.isoformat() if component.created_at else None,
        "updatedAt": component.updated_at.isoformat() if component.updated_at else None,
    }
    return data


def _simulation_component_to_legacy_response(component: SimulationComponentModel) -> Dict[str, Any]:
    data = {
        "id": component.id,
        "name": component.name,
        "code": component.code,
        "description": component.description,
        "icon": component.icon,
        "iconColor": component.icon_color,
        "backgroundColor": component.background_color,
        "titleColor": component.title_color,
        "titlePosition": component.title_position,
        "categoryId": component.category_id,
        "type": "scenario",
        "scope": component.scope,
        "status": component.status,
        "version": component.version,
        "definition": _normalize_definition_payload(component.definition),
        "isBuiltin": bool(component.is_builtin) if component.is_builtin is not None else False,
        "createdAt": component.created_at.isoformat() if component.created_at else None,
        "updatedAt": component.updated_at.isoformat() if component.updated_at else None,
    }
    return data

def _version_to_response(version: ComponentVersionModel) -> Dict[str, Any]:
    data = version.to_dict()
    data["definition"] = _normalize_definition_payload(data.get("definition"))
    return data


router = APIRouter()


BUILTIN_CATEGORIES = [
    {"code": "data", "name": "数据组件", "icon": "Database", "iconColor": "#722ED1", "sortOrder": 0},
    {"code": "entity", "name": "实体组件", "icon": "Box", "iconColor": "#52C41A", "sortOrder": 1},
    {"code": "algorithm", "name": "算法组件", "icon": "Cpu", "iconColor": "#FA8C16", "sortOrder": 2},
    {"code": "flow", "name": "流程组件", "icon": "GitBranch", "iconColor": "#1890FF", "sortOrder": 3},
]

BUILTIN_COMPONENTS = [
    {
        "code": "static_data",
        "name": "静态数据",
        "description": "加载JSON/CSV数据",
        "category": "data",
        "icon": "FileText",
        "scope": "init",
        "definition": {
            "properties": [
                {"name": "filePath", "label": "数据文件", "type": "file", "required": True},
                {"name": "dataType", "label": "数据类型", "type": "select", "options": [
                    {"value": "json", "label": "JSON"},
                    {"value": "csv", "label": "CSV"}
                ], "default": "json"},
                {"name": "jsonFile", "label": "JSON文件", "type": "file", "accept": "json"},
                {"name": "csvFile", "label": "CSV文件", "type": "file", "accept": "csv"},
                {"name": "globalOutput", "label": "输出键", "type": "string", "required": False, "default": "staticData"}
            ],
            "inputs": [],
            "outputs": [{"name": "onDataLoaded", "label": "数据加载完成"}],
            "methods": [{"name": "getData", "label": "获取数据", "returns": "List"}]
        }
    },
    {
        "code": "api_data",
        "name": "API数据",
        "description": "调用外部API获取数据",
        "category": "data",
        "icon": "Cloud",
        "scope": "init",
        "definition": {
            "properties": [
                {"name": "url", "label": "请求地址", "type": "string", "required": True},
                {"name": "method", "label": "请求方法", "type": "select", "options": [
                    {"value": "GET", "label": "GET"},
                    {"value": "POST", "label": "POST"}
                ], "default": "GET"},
                {"name": "token", "label": "Token", "type": "string"},
                {"name": "headers", "label": "请求头", "type": "json"},
                {"name": "params", "label": "请求参数", "type": "json"},
                {"name": "body", "label": "请求体", "type": "json"},
                {"name": "globalOutput", "label": "输出键", "type": "string", "required": False, "default": "apiData"}
            ],
            "inputs": [],
            "outputs": [
                {"name": "onSuccess", "label": "请求成功"},
                {"name": "onError", "label": "请求失败"}
            ],
            "methods": []
        }
    },
    {
        "code": "data_process",
        "name": "数据处理",
        "description": "根据表达式处理数据",
        "category": "data",
        "icon": "Settings",
        "scope": "common",
        "definition": {
            "properties": [
                {"name": "globalInputs", "label": "输入键", "type": "string", "required": False},
                {"name": "expression", "label": "表达式", "type": "string", "required": True, "description": "支持 ${baseData.xxx} / ${input.xxx}"},
                {"name": "globalOutput", "label": "输出键", "type": "string", "required": False, "default": "processedData"}
            ],
            "inputs": [],
            "outputs": [{"name": "onProcessed", "label": "处理完成"}],
            "methods": []
        }
    },
    {
        "code": "aircraft_generator",
        "name": "航空器生成",
        "description": "根据航班计划数据在指定时间生成航空器实体",
        "category": "entity",
        "icon": "Plane",
        "scope": "sim",
        "definition": {
            "properties": [
                {"name": "dataSource", "label": "源数据", "type": "component_ref", "default": {"method": "getData", "params": []}},
                {"name": "dataProcess", "label": "数据处理", "type": "string", "default": ""}
            ],
            "inputs": [],
            "outputs": [{"name": "onAircraftCreated", "label": "航空器创建事件"}],
            "methods": [{"name": "getActiveAircrafts", "label": "获取活跃航空器"}]
        }
    },
    {
        "code": "resource_coordinate",
        "name": "资源坐标",
        "description": "提供图源中资源的坐标",
        "category": "algorithm",
        "icon": "MapPin",
        "scope": "common",
        "definition": {
            "properties": [
                {"name": "baseDataKey", "label": "基础数据键", "type": "string", "default": "imageSource"},
                {"name": "imageSourceId", "label": "图源", "type": "image_source_ref", "required": True},
                {"name": "resourceType", "label": "资源类型", "type": "select", "options": [
                    {"value": "runway_head", "label": "跑道头"},
                    {"value": "stand", "label": "机位"},
                    {"value": "gate", "label": "登机口"}
                ]},
                {"name": "resourceId", "label": "资源ID", "type": "string", "required": False}
            ],
            "inputs": [],
            "outputs": [],
            "methods": [{"name": "getPosition", "label": "获取坐标", "params": ["resourceId"]}]
        }
    },
    {
        "code": "pathfinder",
        "name": "寻路",
        "description": "控制实体向目标移动",
        "category": "algorithm",
        "icon": "Route",
        "scope": "sim",
        "definition": {
            "properties": [
                {"name": "stepSize", "label": "步长(像素/秒)", "type": "number", "default": 10},
                {"name": "algorithm", "label": "算法", "type": "select", "options": [
                    {"value": "dijkstra", "label": "Dijkstra"},
                    {"value": "astar", "label": "A*"},
                    {"value": "direct", "label": "直线"}
                ], "default": "dijkstra"},
                {"name": "targetSource", "label": "目标坐标源", "type": "component_ref", "default": {"method": "getPosition", "params": []}},
                {"name": "targetParam", "label": "目标参数", "type": "string", "default": "${flightData.机位}", "description": "目标方法参数，支持${flightData.xxx}动态取值"}
            ],
            "inputs": [{"name": "setEntity", "label": "设置实体"}],
            "outputs": [{"name": "onArrived", "label": "到达事件"}],
            "methods": []
        }
    },
    {
        "code": "condition_judgment",
        "name": "判断",
        "description": "根据条件判断并输出不同分支",
        "category": "flow",
        "icon": "GitBranch",
        "scope": "common",
        "definition": {
            "properties": [
                {"name": "matchMode", "label": "匹配模式", "type": "select", "default": "first", "options": [
                    {"value": "first", "label": "命中首条"},
                    {"value": "all", "label": "全部命中"}
                ]},
                {"name": "conditions", "label": "判断条件", "type": "conditions", "default": []}
            ],
            "inputs": [{"name": "check", "label": "触发判断"}],
            "outputs": [],
            "methods": []
        }
    },
    {
        "code": "destroyer",
        "name": "销毁",
        "description": "销毁完成任务的实体",
        "category": "entity",
        "icon": "Trash2",
        "scope": "sim",
        "definition": {
            "properties": [],
            "inputs": [{"name": "destroy", "label": "销毁实体"}],
            "outputs": [{"name": "onDestroyed", "label": "销毁完成"}],
            "methods": []
        }
    },
    {
        "code": "loop_execution",
        "name": "循环执行",
        "description": "循环执行指定逻辑",
        "category": "flow",
        "icon": "RefreshCw",
        "scope": "common",
        "definition": {
            "properties": [
                {"name": "loopType", "label": "循环类型", "type": "select", "options": [
                    {"value": "count", "label": "固定次数"},
                    {"value": "condition", "label": "条件循环"},
                    {"value": "foreach", "label": "遍历数组"}
                ], "default": "count"},
                {"name": "count", "label": "循环次数", "type": "number", "default": 10},
                {"name": "condition", "label": "循环条件", "type": "string"},
                {"name": "arrayKey", "label": "数组键", "type": "string"}
            ],
            "inputs": [{"name": "start", "label": "开始循环"}],
            "outputs": [
                {"name": "onIteration", "label": "每次迭代"},
                {"name": "onComplete", "label": "循环完成"}
            ],
            "methods": []
        }
    }
]

# ============ Built-in Image Source Components ============

BUILTIN_IMAGE_SOURCE_CATEGORIES = [
    {"code": "bindpoint", "name": "绑定点", "icon": "MapPin", "iconColor": "#722ED1", "sortOrder": 0},
    {"code": "bindarea", "name": "绑定区域", "icon": "Square", "iconColor": "#52C41A", "sortOrder": 1},
    {"code": "bindpath", "name": "绑定路径", "icon": "Route", "iconColor": "#FA8C16", "sortOrder": 2},
]

BUILTIN_IMAGE_SOURCE_COMPONENTS = [
    {
        "code": "runway_head",
        "name": "跑道头",
        "description": "跑道头绑定点，用于标记跑道起始/结束位置",
        "category": "bindpoint",
        "icon": "Plane",
        "definition": {
            "properties": [
                {"name": "runwayId", "label": "跑道编号", "type": "string", "required": True},
                {"name": "direction", "label": "方向", "type": "select", "options": [
                    {"value": "north", "label": "北"},
                    {"value": "south", "label": "南"},
                    {"value": "east", "label": "东"},
                    {"value": "west", "label": "西"}
                ]}
            ],
            "inputs": [],
            "outputs": [],
            "methods": []
        }
    },
    {
        "code": "stand",
        "name": "机位",
        "description": "机位绑定点，用于标记停机位置",
        "category": "bindpoint",
        "icon": "ParkingCircle",
        "definition": {
            "properties": [
                {"name": "standId", "label": "机位编号", "type": "string", "required": True},
                {"name": "standType", "label": "机位类型", "type": "select", "options": [
                    {"value": "contact", "label": "靠桥位"},
                    {"value": "remote", "label": "远机位"}
                ], "default": "contact"},
                {"name": "aircraftSize", "label": "可停机型", "type": "select", "options": [
                    {"value": "C", "label": "C类"},
                    {"value": "D", "label": "D类"},
                    {"value": "E", "label": "E类"},
                    {"value": "F", "label": "F类"}
                ], "default": "C"}
            ],
            "inputs": [],
            "outputs": [],
            "methods": []
        }
    },
    {
        "code": "gate",
        "name": "登机口",
        "description": "登机口绑定点，用于标记旅客登机位置",
        "category": "bindpoint",
        "icon": "DoorOpen",
        "definition": {
            "properties": [
                {"name": "gateId", "label": "登机口编号", "type": "string", "required": True},
                {"name": "terminal", "label": "航站楼", "type": "string"}
            ],
            "inputs": [],
            "outputs": [],
            "methods": []
        }
    },
    {
        "code": "bindarea_rect",
        "name": "矩形区域",
        "description": "矩形绑定区域，用于标记区域范围",
        "category": "bindarea",
        "icon": "Square",
        "definition": {
            "properties": [
                {"name": "areaId", "label": "区域编号", "type": "string", "required": True},
                {"name": "areaType", "label": "区域类型", "type": "select", "options": [
                    {"value": "runway", "label": "跑道"},
                    {"value": "taxiway", "label": "滑行道"},
                    {"value": "apron", "label": "停机坪"},
                    {"value": "terminal", "label": "航站楼"}
                ]},
                {"name": "width", "label": "宽度", "type": "number", "default": 100},
                {"name": "height", "label": "高度", "type": "number", "default": 50}
            ],
            "inputs": [],
            "outputs": [],
            "methods": []
        }
    },
    {
        "code": "bindpath_taxiway",
        "name": "滑行路径",
        "description": "滑行道路径，用于定义航空器滑行路线",
        "category": "bindpath",
        "icon": "Route",
        "definition": {
            "properties": [
                {"name": "pathId", "label": "路径编号", "type": "string", "required": True},
                {"name": "pathType", "label": "路径类型", "type": "select", "options": [
                    {"value": "taxiway", "label": "滑行道"},
                    {"value": "runway", "label": "跑道"},
                    {"value": "apron", "label": "机坪通道"}
                ], "default": "taxiway"},
                {"name": "width", "label": "路径宽度", "type": "number", "default": 20}
            ],
            "inputs": [],
            "outputs": [],
            "methods": []
        }
    }
]


async def migrate_builtin_components():
    """Migrate built-in components to database if not exists (idempotent)"""
    async with async_session() as db:
        try:
            # Create categories first (check each builtin category)
            category_map = {}  # code -> id
            for cat_data in BUILTIN_CATEGORIES:
                # Check if this builtin category already exists
                result = await db.execute(
                    select(ComponentCategoryModel).where(
                        and_(
                            ComponentCategoryModel.code == cat_data["code"],
                            ComponentCategoryModel.type == "scenario"
                        )
                    )
                )
                existing_category = result.scalar_one_or_none()
                
                if existing_category:
                    # Category exists, use its ID
                    category_map[cat_data["code"]] = existing_category.id
                else:
                    # Create new builtin category
                    category = ComponentCategoryModel(
                        id=str(uuid.uuid4()),
                        name=cat_data["name"],
                        code=cat_data["code"],
                        icon=cat_data["icon"],
                        icon_color=cat_data["iconColor"],
                        parent_id=None,
                        sort_order=cat_data["sortOrder"],
                        type="scenario",
                        is_builtin=True  # Mark as builtin
                    )
                    db.add(category)
                    await db.flush()
                    category_map[cat_data["code"]] = category.id
            
            # Create components (check each builtin component)
            for comp_data in BUILTIN_COMPONENTS:
                # Check if this builtin component already exists
                result = await db.execute(
                    select(ComponentModel).where(ComponentModel.code == comp_data["code"])
                )
                existing_component = result.scalar_one_or_none()
                
                if existing_component:
                    # Component exists, skip
                    continue
                
                category_id = category_map.get(comp_data["category"])
                
                component = ComponentModel(
                    id=str(uuid.uuid4()),
                    name=comp_data["name"],
                    code=comp_data["code"],
                    description=comp_data.get("description", ""),
                    icon=comp_data.get("icon", "Box"),
                    icon_color="#409EFF",
                    background_color="#1E293B",
                    title_color="#FFFFFF",
                    title_position="bottom",
                    category_id=category_id,
                    type="scenario",
                    scope=comp_data.get("scope", "common"),
                    status="enabled",
                    version=1,
                    definition=_dump_normalized_definition(comp_data["definition"]),
                    is_builtin=True  # Mark as builtin
                )
                db.add(component)
                
                # Create initial version
                version = ComponentVersionModel(
                    id=str(uuid.uuid4()),
                    component_id=component.id,
                    version=1,
                    change_summary="内置组件初始化",
                    definition=component.definition
                )
                db.add(version)
            
            # ============ Image Source Categories and Components ============
            image_source_category_map = {}  # code -> id
            for cat_data in BUILTIN_IMAGE_SOURCE_CATEGORIES:
                result = await db.execute(
                    select(ComponentCategoryModel).where(
                        and_(
                            ComponentCategoryModel.code == cat_data["code"],
                            ComponentCategoryModel.type == "image_source"
                        )
                    )
                )
                existing_category = result.scalar_one_or_none()
                
                if existing_category:
                    image_source_category_map[cat_data["code"]] = existing_category.id
                else:
                    category = ComponentCategoryModel(
                        id=str(uuid.uuid4()),
                        name=cat_data["name"],
                        code=cat_data["code"],
                        icon=cat_data["icon"],
                        icon_color=cat_data["iconColor"],
                        parent_id=None,
                        sort_order=cat_data["sortOrder"],
                        type="image_source",
                        is_builtin=True
                    )
                    db.add(category)
                    await db.flush()
                    image_source_category_map[cat_data["code"]] = category.id
            
            for comp_data in BUILTIN_IMAGE_SOURCE_COMPONENTS:
                result = await db.execute(
                    select(ComponentModel).where(
                        and_(
                            ComponentModel.code == comp_data["code"],
                            ComponentModel.type == "image_source"
                        )
                    )
                )
                existing_component = result.scalar_one_or_none()
                
                if existing_component:
                    continue
                
                category_id = image_source_category_map.get(comp_data["category"])
                
                component = ComponentModel(
                    id=str(uuid.uuid4()),
                    name=comp_data["name"],
                    code=comp_data["code"],
                    description=comp_data.get("description", ""),
                    icon=comp_data.get("icon", "Box"),
                    icon_color="#409EFF",
                    background_color="#1E293B",
                    title_color="#FFFFFF",
                    title_position="bottom",
                    category_id=category_id,
                    type="image_source",
                    scope=None,
                    status="enabled",
                    version=1,
                    definition=_dump_normalized_definition(comp_data["definition"]),
                    is_builtin=True
                )
                db.add(component)
                
                version = ComponentVersionModel(
                    id=str(uuid.uuid4()),
                    component_id=component.id,
                    version=1,
                    change_summary="内置图源组件初始化",
                    definition=component.definition
                )
                db.add(version)
            
            await db.commit()
            print("Built-in components migrated successfully")
            
        except Exception as e:
            await db.rollback()
            print(f"Failed to migrate built-in components: {e}")
            raise


# ============ Category Endpoints ============

@router.get("/categories", response_model=List[dict])
async def list_categories(
    type: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """Get all categories, optionally filtered by type"""
    query = select(ComponentCategoryModel).order_by(
        ComponentCategoryModel.sort_order,
        ComponentCategoryModel.created_at
    )
    if type:
        query = query.where(ComponentCategoryModel.type == type)

    result = await db.execute(query)
    categories = [c.to_dict() for c in result.scalars().all()]
    existed_keys = {(item.get("type"), item.get("id")) for item in categories}

    if type in (None, "image_source"):
        resource_result = await db.execute(
            select(ResourceComponentCategoryModel).order_by(
                ResourceComponentCategoryModel.sort_order,
                ResourceComponentCategoryModel.created_at
            )
        )
        for item in resource_result.scalars().all():
            payload = _resource_category_to_legacy_response(item)
            key = (payload.get("type"), payload.get("id"))
            if key not in existed_keys:
                categories.append(payload)
                existed_keys.add(key)

    if type in (None, "scenario"):
        simulation_result = await db.execute(
            select(SimulationComponentCategoryModel).order_by(
                SimulationComponentCategoryModel.sort_order,
                SimulationComponentCategoryModel.created_at
            )
        )
        for item in simulation_result.scalars().all():
            payload = _simulation_category_to_legacy_response(item)
            key = (payload.get("type"), payload.get("id"))
            if key not in existed_keys:
                categories.append(payload)
                existed_keys.add(key)

    return categories

@router.post("/categories", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_category(
    data: ComponentCategoryCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new category"""
    # Check if code already exists for this type
    existing = await db.execute(
        select(ComponentCategoryModel).where(
            and_(
                ComponentCategoryModel.code == data.code,
                ComponentCategoryModel.type == data.type
            )
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category with code '{data.code}' already exists for type '{data.type}'"
        )
    
    # Validate parent category if provided
    if data.parentId:
        parent = await db.execute(
            select(ComponentCategoryModel).where(ComponentCategoryModel.id == data.parentId)
        )
        parent_cat = parent.scalar_one_or_none()
        if not parent_cat:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Parent category '{data.parentId}' not found"
            )
        
        # Check if parent has components (cannot create sub-category)
        has_components = await db.execute(
            select(ComponentModel).where(ComponentModel.category_id == data.parentId).limit(1)
        )
        if has_components.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot create sub-category under a category that has components"
            )
        
        # Check level (max 3 levels)
        level = await _get_category_level(db, data.parentId)
        if level >= 3:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Maximum category depth is 3 levels"
            )
    
    category = ComponentCategoryModel(
        id=str(uuid.uuid4()),
        name=data.name,
        code=data.code,
        icon=data.icon,
        icon_color=data.iconColor,
        parent_id=data.parentId,
        sort_order=data.sortOrder,
        type=data.type
    )
    db.add(category)
    await db.flush()
    return category.to_dict()


@router.put("/categories/reorder", response_model=List[dict])
async def reorder_categories(
    data: ComponentCategoryReorder,
    db: AsyncSession = Depends(get_db)
):
    """Reorder categories (batch update sortOrder and parentId)"""
    updated = []
    for item in data.items:
        result = await db.execute(
            select(ComponentCategoryModel).where(ComponentCategoryModel.id == item.get("id"))
        )
        category = result.scalar_one_or_none()
        if category:
            new_parent_id = item.get("parentId")
            
            # Validate move if parent changed
            if new_parent_id != category.parent_id:
                if new_parent_id:
                    can_move, error = await _can_move_category(db, category.id, new_parent_id)
                    if not can_move:
                        raise HTTPException(
                            status_code=status.HTTP_400_BAD_REQUEST,
                            detail=f"Cannot move category '{category.name}': {error}"
                        )
                category.parent_id = new_parent_id if new_parent_id else None
            
            if "sortOrder" in item:
                category.sort_order = item["sortOrder"]
            updated.append(category.to_dict())
    
    await db.flush()
    return updated


@router.get("/categories/{category_id}", response_model=dict)
async def get_category(
    category_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get category by ID"""
    result = await db.execute(
        select(ComponentCategoryModel).where(ComponentCategoryModel.id == category_id)
    )
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category '{category_id}' not found"
        )
    return category.to_dict()


@router.put("/categories/{category_id}", response_model=dict)
async def update_category(
    category_id: str,
    data: ComponentCategoryUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update category"""
    result = await db.execute(
        select(ComponentCategoryModel).where(ComponentCategoryModel.id == category_id)
    )
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category '{category_id}' not found"
        )
    
    if data.code is not None:
        # Check if new code conflicts
        existing = await db.execute(
            select(ComponentCategoryModel).where(
                and_(
                    ComponentCategoryModel.code == data.code,
                    ComponentCategoryModel.type == category.type,
                    ComponentCategoryModel.id != category_id
                )
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Category with code '{data.code}' already exists"
            )
        category.code = data.code
    
    if data.name is not None:
        category.name = data.name
    if data.icon is not None:
        category.icon = data.icon
    if data.iconColor is not None:
        category.icon_color = data.iconColor
    if data.sortOrder is not None:
        category.sort_order = data.sortOrder
    
    # Handle parent change
    if data.parentId is not None and data.parentId != category.parent_id:
        if data.parentId:
            # Validate new parent
            can_move, error = await _can_move_category(db, category_id, data.parentId)
            if not can_move:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=error
                )
        category.parent_id = data.parentId if data.parentId else None
    
    await db.flush()
    return category.to_dict()


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_category(
    category_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete category"""
    result = await db.execute(
        select(ComponentCategoryModel).where(ComponentCategoryModel.id == category_id)
    )
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category '{category_id}' not found"
        )
    
    # Check if category has components
    has_components = await db.execute(
        select(ComponentModel).where(ComponentModel.category_id == category_id).limit(1)
    )
    if has_components.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete category that has components"
        )
    
    # Check if category has sub-categories
    has_children = await db.execute(
        select(ComponentCategoryModel).where(ComponentCategoryModel.parent_id == category_id).limit(1)
    )
    if has_children.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete category that has sub-categories"
        )
    
    await db.delete(category)
    return None


# ============ Component Endpoints ============

@router.get("", response_model=List[dict])
async def list_components(
    type: Optional[str] = None,
    category_id: Optional[str] = None,
    scope: Optional[str] = None,
    status_filter: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """Get all components with optional filters"""
    query = select(ComponentModel).order_by(ComponentModel.created_at.desc())

    conditions = []
    if type:
        conditions.append(ComponentModel.type == type)
    if category_id:
        conditions.append(ComponentModel.category_id == category_id)
    if scope:
        # For 'common' scope, include both 'common' and the specific scope
        if scope in ['init', 'sim']:
            conditions.append(or_(
                ComponentModel.scope == scope,
                ComponentModel.scope == 'common'
            ))
        else:
            conditions.append(ComponentModel.scope == scope)
    if status_filter:
        conditions.append(ComponentModel.status == status_filter)

    if conditions:
        query = query.where(and_(*conditions))

    result = await db.execute(query)
    components = [_component_to_response(c) for c in result.scalars().all()]
    existed_keys = {(item.get("type"), item.get("id")) for item in components}

    if type in (None, "image_source") and not scope:
        resource_query = select(ResourceComponentModel).order_by(ResourceComponentModel.created_at.desc())
        if category_id:
            resource_query = resource_query.where(ResourceComponentModel.category_id == category_id)
        if status_filter:
            resource_query = resource_query.where(ResourceComponentModel.status == status_filter)

        resource_result = await db.execute(resource_query)
        for item in resource_result.scalars().all():
            payload = _resource_component_to_legacy_response(item)
            key = (payload.get("type"), payload.get("id"))
            if key not in existed_keys:
                components.append(payload)
                existed_keys.add(key)

    if type in (None, "scenario"):
        simulation_query = select(SimulationComponentModel).order_by(SimulationComponentModel.created_at.desc())
        if category_id:
            simulation_query = simulation_query.where(SimulationComponentModel.category_id == category_id)
        if scope:
            if scope in ["init", "sim"]:
                simulation_query = simulation_query.where(
                    SimulationComponentModel.scope.in_([scope, "common"])
                )
            else:
                simulation_query = simulation_query.where(SimulationComponentModel.scope == scope)
        if status_filter:
            simulation_query = simulation_query.where(SimulationComponentModel.status == status_filter)

        simulation_result = await db.execute(simulation_query)
        for item in simulation_result.scalars().all():
            payload = _simulation_component_to_legacy_response(item)
            key = (payload.get("type"), payload.get("id"))
            if key not in existed_keys:
                components.append(payload)
                existed_keys.add(key)

    return components


@router.post("", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_component(
    data: ComponentCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new component"""
    # Check if code already exists
    existing = await db.execute(
        select(ComponentModel).where(ComponentModel.code == data.code)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Component with code '{data.code}' already exists"
        )
    
    # Validate category if provided
    if data.categoryId:
        cat_result = await db.execute(
            select(ComponentCategoryModel).where(ComponentCategoryModel.id == data.categoryId)
        )
        category = cat_result.scalar_one_or_none()
        if not category:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Category '{data.categoryId}' not found"
            )
        
        # Check if category has sub-categories (cannot add component)
        has_children = await db.execute(
            select(ComponentCategoryModel).where(
                ComponentCategoryModel.parent_id == data.categoryId
            ).limit(1)
        )
        if has_children.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot add component to a category that has sub-categories"
            )
    
    component = ComponentModel(
        id=str(uuid.uuid4()),
        name=data.name,
        code=data.code,
        description=data.description,
        icon=data.icon,
        icon_color=data.iconColor,
        background_color=data.backgroundColor,
        title_color=data.titleColor,
        title_position=data.titlePosition,
        category_id=data.categoryId,
        type=data.type,
        scope=data.scope,
        status="enabled",
        version=1,
        definition=_dump_normalized_definition(data.definition)
    )
    db.add(component)
    await db.flush()
    
    # Create initial version record
    version = ComponentVersionModel(
        id=str(uuid.uuid4()),
        component_id=component.id,
        version=1,
        change_summary="初始版本",
        definition=component.definition
    )
    db.add(version)
    await db.flush()
    
    # Update category component count
    if data.categoryId:
        await _update_category_component_count(db, data.categoryId)
    
    return _component_to_response(component)


@router.get("/{component_id}", response_model=dict)
async def get_component(
    component_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get component by ID"""
    result = await db.execute(
        select(ComponentModel).where(ComponentModel.id == component_id)
    )
    component = result.scalar_one_or_none()
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component '{component_id}' not found"
        )
    return _component_to_response(component)


@router.put("/{component_id}", response_model=dict)
async def update_component(
    component_id: str,
    data: ComponentUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update component (auto-increments version if definition changes)"""
    result = await db.execute(
        select(ComponentModel).where(ComponentModel.id == component_id)
    )
    component = result.scalar_one_or_none()
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component '{component_id}' not found"
        )
    
    # Check code uniqueness if changing
    if data.code is not None and data.code != component.code:
        existing = await db.execute(
            select(ComponentModel).where(
                and_(
                    ComponentModel.code == data.code,
                    ComponentModel.id != component_id
                )
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Component with code '{data.code}' already exists"
            )
        component.code = data.code
    
    # Update basic fields
    if data.name is not None:
        component.name = data.name
    if data.description is not None:
        component.description = data.description
    if data.icon is not None:
        component.icon = data.icon
    if data.iconColor is not None:
        component.icon_color = data.iconColor
    if data.backgroundColor is not None:
        component.background_color = data.backgroundColor
    if data.titleColor is not None:
        component.title_color = data.titleColor
    if data.titlePosition is not None:
        component.title_position = data.titlePosition
    
    # Handle category change - track old category for count update
    old_category_id = component.category_id
    if data.categoryId is not None:
        component.category_id = data.categoryId if data.categoryId else None
    
    if data.scope is not None:
        component.scope = data.scope
    if data.status is not None:
        component.status = data.status
    
    # Handle definition update (version increment)
    if data.definition is not None:
        # Create version snapshot before update
        version = ComponentVersionModel(
            id=str(uuid.uuid4()),
            component_id=component.id,
            version=component.version,
            change_summary=data.changeSummary or "更新组件定义",
            definition=component.definition  # Save old definition
        )
        db.add(version)
        
        # Update definition and increment version
        component.definition = _dump_normalized_definition(data.definition)
        component.version += 1
    
    await db.flush()
    
    # Update category component counts if category changed
    if data.categoryId is not None and old_category_id != component.category_id:
        if old_category_id:
            await _update_category_component_count(db, old_category_id)
        if component.category_id:
            await _update_category_component_count(db, component.category_id)
    
    return _component_to_response(component)


@router.delete("/{component_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_component(
    component_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete component and its version history"""
    result = await db.execute(
        select(ComponentModel).where(ComponentModel.id == component_id)
    )
    component = result.scalar_one_or_none()
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component '{component_id}' not found"
        )
    
    # Check if component is builtin
    if component.is_builtin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot delete builtin component"
        )
    
    # Store category_id before deletion for count update
    category_id = component.category_id
    
    # Delete version history
    versions = await db.execute(
        select(ComponentVersionModel).where(ComponentVersionModel.component_id == component_id)
    )
    for v in versions.scalars().all():
        await db.delete(v)
    
    await db.delete(component)
    await db.flush()
    
    # Update category component count
    if category_id:
        await _update_category_component_count(db, category_id)
    
    return None


@router.put("/{component_id}/status", response_model=dict)
async def update_component_status(
    component_id: str,
    data: ComponentStatusUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Toggle component status (enabled/disabled)"""
    result = await db.execute(
        select(ComponentModel).where(ComponentModel.id == component_id)
    )
    component = result.scalar_one_or_none()
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component '{component_id}' not found"
        )
    
    component.status = data.status
    await db.flush()
    return _component_to_response(component)


# ============ Version Endpoints ============

@router.get("/{component_id}/versions", response_model=List[dict])
async def list_component_versions(
    component_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get version history for a component"""
    # Verify component exists
    comp_result = await db.execute(
        select(ComponentModel).where(ComponentModel.id == component_id)
    )
    if not comp_result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component '{component_id}' not found"
        )
    
    result = await db.execute(
        select(ComponentVersionModel)
        .where(ComponentVersionModel.component_id == component_id)
        .order_by(ComponentVersionModel.version.desc())
    )
    versions = result.scalars().all()
    return [_version_to_response(v) for v in versions]


@router.put("/{component_id}/versions/{version}", response_model=dict)
async def switch_component_version(
    component_id: str,
    version: int,
    data: ComponentVersionSwitch,
    db: AsyncSession = Depends(get_db)
):
    """Switch component to a specific version"""
    # Get component
    comp_result = await db.execute(
        select(ComponentModel).where(ComponentModel.id == component_id)
    )
    component = comp_result.scalar_one_or_none()
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component '{component_id}' not found"
        )
    
    # Get target version
    ver_result = await db.execute(
        select(ComponentVersionModel).where(
            and_(
                ComponentVersionModel.component_id == component_id,
                ComponentVersionModel.version == version
            )
        )
    )
    target_version = ver_result.scalar_one_or_none()
    if not target_version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version {version} not found for component '{component_id}'"
        )
    
    # Save current state as new version
    new_version = ComponentVersionModel(
        id=str(uuid.uuid4()),
        component_id=component.id,
        version=component.version,
        change_summary=data.changeSummary or f"切换到版本 V{version}",
        definition=component.definition
    )
    db.add(new_version)
    
    # Restore target version's definition
    component.definition = target_version.definition
    component.version += 1
    
    await db.flush()
    return _component_to_response(component)


# ============ Helper Functions ============

async def _update_category_component_count(db: AsyncSession, category_id: str):
    """Update component_count for a category and broadcast via SSE"""
    if not category_id:
        return
    
    # Count components in this category
    result = await db.execute(
        select(ComponentModel).where(ComponentModel.category_id == category_id)
    )
    count = len(result.scalars().all())
    
    # Update category
    cat_result = await db.execute(
        select(ComponentCategoryModel).where(ComponentCategoryModel.id == category_id)
    )
    category = cat_result.scalar_one_or_none()
    if category:
        category.component_count = count
        # Broadcast SSE event
        await broadcast_category_update(category_id, count)


async def _get_category_level(db: AsyncSession, category_id: str) -> int:
    """Get the depth level of a category (1-based)"""
    level = 1
    current_id = category_id
    
    while current_id:
        result = await db.execute(
            select(ComponentCategoryModel).where(ComponentCategoryModel.id == current_id)
        )
        category = result.scalar_one_or_none()
        if not category or not category.parent_id:
            break
        current_id = category.parent_id
        level += 1
    
    return level


async def _get_category_max_depth(db: AsyncSession, category_id: str) -> int:
    """Get the maximum depth of children under a category"""
    result = await db.execute(
        select(ComponentCategoryModel).where(ComponentCategoryModel.parent_id == category_id)
    )
    children = result.scalars().all()
    
    if not children:
        return 0
    
    max_child_depth = 0
    for child in children:
        child_depth = await _get_category_max_depth(db, child.id)
        max_child_depth = max(max_child_depth, child_depth + 1)
    
    return max_child_depth


async def _can_move_category(db: AsyncSession, source_id: str, target_id: str) -> tuple[bool, str]:
    """Check if a category can be moved to a new parent"""
    # Cannot move to itself
    if source_id == target_id:
        return False, "Cannot move category to itself"
    
    # Check if target is a descendant of source (would create cycle)
    current_id = target_id
    while current_id:
        if current_id == source_id:
            return False, "Cannot move category to its own descendant"
        result = await db.execute(
            select(ComponentCategoryModel).where(ComponentCategoryModel.id == current_id)
        )
        category = result.scalar_one_or_none()
        if not category:
            break
        current_id = category.parent_id
    
    # Check target level
    target_level = await _get_category_level(db, target_id)
    source_depth = await _get_category_max_depth(db, source_id)
    
    if target_level + source_depth + 1 > 3:
        return False, "Moving would exceed maximum category depth of 3 levels"
    
    # Check if target has components
    has_components = await db.execute(
        select(ComponentModel).where(ComponentModel.category_id == target_id).limit(1)
    )
    if has_components.scalar_one_or_none():
        # Check if source has children
        has_children = await db.execute(
            select(ComponentCategoryModel).where(ComponentCategoryModel.parent_id == source_id).limit(1)
        )
        if has_children.scalar_one_or_none():
            return False, "Cannot move category with sub-categories to a category that has components"
    
    return True, ""
