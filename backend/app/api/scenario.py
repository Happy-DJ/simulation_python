"""
Scenario API endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Dict, Any, Optional
from pathlib import Path
import uuid
import json
import shutil
import time
import asyncio

from ..database.sqlite import get_db, ScenarioModel, ImageSourceModel, ComponentModel, ComponentCategoryModel
from ..models.schemas import (
    ScenarioCreate,
    ScenarioUpdate,
    ScenarioResponse,
    ScenarioConfig
)
from ..config import settings

router = APIRouter()


_PACKAGE_STATUS: Dict[str, Dict[str, Any]] = {}
_PACKAGE_LOGS: Dict[str, list] = {}


def _log_package(scenario_id: str, message: str):
    logs = _PACKAGE_LOGS.setdefault(scenario_id, [])
    logs.append({"time": time.time(), "message": message})


def _update_package_status(scenario_id: str, status: str, progress: int = 0, file_name: str = ""):
    _PACKAGE_STATUS[scenario_id] = {
        "scenarioId": scenario_id,
        "status": status,
        "progress": progress,
        "fileName": file_name,
        "updatedAt": time.time()
    }


def _load_image_source_config(source: Optional[ImageSourceModel]) -> Dict[str, Any]:
    if not source:
        return {}
    try:
        return json.loads(source.config) if source.config else {}
    except Exception:
        return {}


def _sync_workspace_config(scenario: ScenarioModel, image_source_config: Dict[str, Any], components: List[dict]) -> None:
    workspace_dir = settings.WORKSPACE_DIR / scenario.id
    if not workspace_dir.exists():
        return

    scenario_config = json.loads(scenario.config) if scenario.config else {}
    base_data = scenario_config.get("baseData") if isinstance(scenario_config.get("baseData"), dict) else {}
    if base_data is None:
        base_data = {}
    if image_source_config:
        base_data["imageSource"] = image_source_config
    scenario_config["baseData"] = base_data

    if scenario_config.get("simFlow") is None and isinstance(scenario_config.get("components"), list):
        scenario_config["simFlow"] = scenario_config.get("components", [])
    if scenario_config.get("initFlow") is None:
        scenario_config["initFlow"] = []

    (workspace_dir / "config" / "scenario.json").write_text(
        json.dumps(scenario_config, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    (workspace_dir / "config" / "image_source.json").write_text(
        json.dumps(image_source_config, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    (workspace_dir / "config" / "components.json").write_text(
        json.dumps(components, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )


@router.get("", response_model=List[dict])
async def list_scenarios(db: AsyncSession = Depends(get_db)):
    """Get all scenarios"""
    result = await db.execute(select(ScenarioModel).order_by(ScenarioModel.created_at.desc()))
    scenarios = result.scalars().all()
    return [s.to_dict() for s in scenarios]


@router.post("", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_scenario(
    data: ScenarioCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new scenario"""
    existing = await db.execute(
        select(ScenarioModel).where(ScenarioModel.name == data.name)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Scenario with name '{data.name}' already exists"
        )
    
    scenario = ScenarioModel(
        id=str(uuid.uuid4()),
        name=data.name,
        description=data.description,
        config=json.dumps(ScenarioConfig().model_dump())
    )
    db.add(scenario)
    await db.flush()

    try:
        create_workspace_for_scenario(scenario)
        components = await _fetch_available_components(db)
        _sync_workspace_config(scenario, {}, components)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create scenario workspace: {exc}"
        )

    return scenario.to_dict()


@router.get("/{scenario_id}", response_model=dict)
async def get_scenario(
    scenario_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get scenario by ID"""
    result = await db.execute(
        select(ScenarioModel).where(ScenarioModel.id == scenario_id)
    )
    scenario = result.scalar_one_or_none()
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario '{scenario_id}' not found"
        )
    return scenario.to_dict()


@router.put("/{scenario_id}", response_model=dict)
async def update_scenario(
    scenario_id: str,
    data: ScenarioUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update scenario"""
    result = await db.execute(
        select(ScenarioModel).where(ScenarioModel.id == scenario_id)
    )
    scenario = result.scalar_one_or_none()
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario '{scenario_id}' not found"
        )
    
    if data.name is not None:
        existing = await db.execute(
            select(ScenarioModel).where(
                ScenarioModel.name == data.name,
                ScenarioModel.id != scenario_id
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Scenario with name '{data.name}' already exists"
            )
        scenario.name = data.name
    
    if data.description is not None:
        scenario.description = data.description
    
    if data.imageSourceId is not None:
        scenario.image_source_id = data.imageSourceId
    
    if data.config is not None:
        scenario.config = json.dumps(data.config.model_dump())
    
    # 处理独立的流程数据更新（initFlow/simFlow）
    if data.initFlow is not None or data.simFlow is not None:
        current_config = json.loads(scenario.config) if scenario.config else {}
        if data.initFlow is not None:
            current_config["initFlow"] = data.initFlow
        if data.simFlow is not None:
            current_config["simFlow"] = data.simFlow
        scenario.config = json.dumps(current_config, ensure_ascii=False)

    await db.flush()

    image_source = None
    if scenario.image_source_id:
        result = await db.execute(
            select(ImageSourceModel).where(ImageSourceModel.id == scenario.image_source_id)
        )
        image_source = result.scalar_one_or_none()

    components = await _fetch_available_components(db)
    _sync_workspace_config(scenario, _load_image_source_config(image_source), components)

    return scenario.to_dict()


@router.delete("/{scenario_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_scenario(
    scenario_id: str,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(ScenarioModel).where(ScenarioModel.id == scenario_id)
    )
    scenario = result.scalar_one_or_none()
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario '{scenario_id}' not found"
        )
    
    await db.delete(scenario)
    return None


@router.post("/{scenario_id}/package", response_model=dict)
async def package_scenario(
    scenario_id: str,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(ScenarioModel).where(ScenarioModel.id == scenario_id)
    )
    scenario = result.scalar_one_or_none()
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario '{scenario_id}' not found"
        )

    workspace_dir = settings.WORKSPACE_DIR / scenario_id
    if not workspace_dir.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workspace for scenario '{scenario_id}' not found"
        )

    image_source = None
    if scenario.image_source_id:
        result = await db.execute(
            select(ImageSourceModel).where(ImageSourceModel.id == scenario.image_source_id)
        )
        image_source = result.scalar_one_or_none()

    components = await _fetch_available_components(db)
    _sync_workspace_config(scenario, _load_image_source_config(image_source), components)

    _update_package_status(scenario_id, "running", progress=0)
    _log_package(scenario_id, "打包任务已启动")

    async def run_package():
        package_name = f"{scenario_id}_{int(time.time())}.zip"
        package_path = settings.PACKAGE_DIR / package_name
        try:
            _log_package(scenario_id, "开始压缩工作空间")
            _update_package_status(scenario_id, "running", progress=20)
            if package_path.exists():
                package_path.unlink()
            shutil.make_archive(str(package_path.with_suffix("")), "zip", workspace_dir)
            _update_package_status(scenario_id, "completed", progress=100, file_name=package_name)
            _log_package(scenario_id, "打包完成")
        except Exception as exc:
            _update_package_status(scenario_id, "failed", progress=100)
            _log_package(scenario_id, f"打包失败: {exc}")

    asyncio.create_task(run_package())

    return {
        "scenarioId": scenario_id,
        "status": "running",
        "message": "打包任务已启动"
    }


@router.get("/{scenario_id}/package/status", response_model=dict)
async def get_package_status(scenario_id: str):
    status_info = _PACKAGE_STATUS.get(scenario_id)
    if not status_info:
        return {"scenarioId": scenario_id, "status": "idle", "progress": 0}
    return status_info


@router.get("/{scenario_id}/package/stream")
async def stream_package_status(scenario_id: str):
    async def event_stream():
        last_index = 0
        while True:
            status_info = _PACKAGE_STATUS.get(scenario_id, {"status": "idle", "progress": 0})
            logs = _PACKAGE_LOGS.get(scenario_id, [])
            new_logs = logs[last_index:]
            last_index = len(logs)
            payload = {
                "status": status_info.get("status"),
                "progress": status_info.get("progress"),
                "fileName": status_info.get("fileName", ""),
                "logs": new_logs
            }
            yield f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"
            if status_info.get("status") in ["completed", "failed"]:
                break
            await asyncio.sleep(1)

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@router.get("/{scenario_id}/package/download")
async def download_package(scenario_id: str, file: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ScenarioModel).where(ScenarioModel.id == scenario_id)
    )
    scenario = result.scalar_one_or_none()
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario '{scenario_id}' not found"
        )

    package_path = settings.PACKAGE_DIR / file
    if not package_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Package file not found"
        )
    return FileResponse(package_path, filename=file)


@router.get("/components/available", response_model=List[dict])
async def get_available_components(
    scope: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """Get list of available components for scenario building"""
    components = await _fetch_available_components(db, scope)
    if not components:
        components = get_builtin_components()
    return components


async def _fetch_available_components(db: AsyncSession, scope: Optional[str] = None) -> List[dict]:
    query = select(ComponentModel).where(
        ComponentModel.type == "scenario",
        ComponentModel.status == "enabled"
    )
    if scope:
        if scope in ["init", "sim"]:
            query = query.where(
                ComponentModel.scope.in_([scope, "common"])
            )
        else:
            query = query.where(ComponentModel.scope == scope)

    result = await db.execute(query)
    items = result.scalars().all()
    if not items:
        return []

    category_result = await db.execute(select(ComponentCategoryModel))
    categories = {cat.id: cat.code for cat in category_result.scalars().all()}

    payload = []
    for item in items:
        definition = json.loads(item.definition) if item.definition else {}
        payload.append({
            "id": item.code,
            "name": item.name,
            "description": item.description or "",
            "category": categories.get(item.category_id) or "custom",
            "categoryId": item.category_id,
            "icon": item.icon or "collection",
            "iconColor": item.icon_color,
            "backgroundColor": item.background_color,
            "titleColor": item.title_color,
            "titlePosition": item.title_position,
            "properties": definition.get("properties", []),
            "inputs": definition.get("inputs", []),
            "outputs": definition.get("outputs", []),
            "methods": definition.get("methods", []),
            "scope": item.scope,
            "status": item.status
        })

    return payload


def create_workspace_for_scenario(scenario: ScenarioModel) -> Path:
    template_dir = settings.SIMULATION_CORE_TEMPLATE_DIR
    if not template_dir.exists():
        raise RuntimeError(f"Simulation core template not found: {template_dir}")

    workspace_dir = settings.WORKSPACE_DIR / scenario.id
    if workspace_dir.exists():
        shutil.rmtree(workspace_dir)

    workspace_dir.mkdir(parents=True, exist_ok=True)

    core_package_src = template_dir / "simulation_core"
    if not core_package_src.exists():
        raise RuntimeError(f"Simulation core package not found: {core_package_src}")

    shutil.copytree(core_package_src, workspace_dir / "simulation_core")

    for dir_name in ["plugins", "config", "data"]:
        (workspace_dir / dir_name).mkdir(parents=True, exist_ok=True)

    (workspace_dir / "data" / "uploads").mkdir(parents=True, exist_ok=True)
    (workspace_dir / "data" / "results").mkdir(parents=True, exist_ok=True)

    scenario_config = ScenarioConfig().model_dump()
    scenario_config["baseData"] = {}
    scenario_config["initFlow"] = []
    scenario_config["simFlow"] = scenario_config.get("components", [])
    (workspace_dir / "config" / "scenario.json").write_text(
        json.dumps(scenario_config, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    (workspace_dir / "config" / "image_source.json").write_text(
        json.dumps({}, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )
    components = get_builtin_components()
    (workspace_dir / "config" / "components.json").write_text(
        json.dumps(components, ensure_ascii=False, indent=2),
        encoding="utf-8"
    )

    (workspace_dir / "main.py").write_text(
        "import asyncio\n"
        "import json\n"
        "from pathlib import Path\n"
        "from simulation_core.engine.simulation_engine import SimulationEngine\n\n"
        "def load_config():\n"
        "    config_dir = Path('config')\n"
        "    scenario_path = config_dir / 'scenario.json'\n"
        "    image_source_path = config_dir / 'image_source.json'\n"
        "    scenario_config = json.loads(scenario_path.read_text(encoding='utf-8')) if scenario_path.exists() else {}\n"
        "    image_source_config = json.loads(image_source_path.read_text(encoding='utf-8')) if image_source_path.exists() else {}\n"
        "    scenario_config['imageSourceConfig'] = image_source_config\n"
        "    return scenario_config\n\n"
        "if __name__ == '__main__':\n"
        "    scenario_config = load_config()\n"
        "    duration = scenario_config.get('simulationDuration', 86400)\n"
        "    engine = SimulationEngine(config=scenario_config, duration=duration, step_size=scenario_config.get('stepSize', 1), result_path='data/results')\n"
        "    asyncio.run(engine.run())\n",
        encoding="utf-8"
    )

    (workspace_dir / "requirements.txt").write_text(
        "loguru\n"
        "pandas\n"
        "openpyxl\n"
        "numpy\n"
        "pydantic\n"
        "pydantic-settings\n"
        "python-dateutil\n"
        "requests\n",
        encoding="utf-8"
    )

    (workspace_dir / "run.sh").write_text(
        "#!/usr/bin/env bash\n"
        "python main.py\n",
        encoding="utf-8"
    )

    (workspace_dir / "run.bat").write_text(
        "@echo off\r\n"
        "python main.py\r\n",
        encoding="utf-8"
    )

    (workspace_dir / "Dockerfile").write_text(
        "FROM python:3.10-slim\n"
        "WORKDIR /app\n"
        "COPY . .\n"
        "RUN pip install --no-cache-dir -r requirements.txt\n"
        "CMD [\"python\", \"main.py\"]\n",
        encoding="utf-8"
    )

    (workspace_dir / "docker-compose.yml").write_text(
        "version: '3.8'\n"
        "services:\n"
        "  simulation:\n"
        "    build: .\n"
        "    container_name: simulation_app\n"
        "    volumes:\n"
        "      - ./data:/app/data\n",
        encoding="utf-8"
    )

    (workspace_dir / "README.md").write_text(
        "# Simulation Workspace\n\n"
        "## Run (Python)\n"
        "pip install -r requirements.txt\n"
        "python main.py\n\n"
        "## Run (Docker)\n"
        "docker compose up --build\n\n"
        "## Paths\n"
        "- config/scenario.json\n"
        "- config/image_source.json\n"
        "- data/uploads\n"
        "- data/results\n",
        encoding="utf-8"
    )

    return workspace_dir


def get_builtin_components():
    return [
        {
            "id": "static_data",
            "name": "静态数据",
            "description": "加载JSON/CSV数据",
            "category": "data",
            "icon": "document",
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
        },
        {
            "id": "api_data",
            "name": "API数据",
            "description": "调用外部API获取数据",
            "category": "data",
            "icon": "connection",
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
        },
        {
            "id": "data_process",
            "name": "数据处理",
            "description": "根据表达式处理数据",
            "category": "data",
            "icon": "setting",
            "properties": [
                {"name": "globalInputs", "label": "输入键", "type": "string", "required": False},
                {"name": "expression", "label": "表达式", "type": "string", "required": True, "description": "支持 ${baseData.xxx} / ${input.xxx}"},
                {"name": "globalOutput", "label": "输出键", "type": "string", "required": False, "default": "processedData"}
            ],
            "inputs": [],
            "outputs": [{"name": "onProcessed", "label": "处理完成"}],
            "methods": []
        },
        {
            "id": "aircraft_generator",
            "name": "航空器生成",
            "description": "根据航班计划数据在指定时间生成航空器实体",
            "category": "generator",
            "icon": "plane",
            "properties": [
                {"name": "dataSource", "label": "源数据", "type": "component_ref", "default": {"method": "getData", "params": []}},
                {"name": "dataProcess", "label": "数据处理", "type": "string", "default": ""}
            ],
            "inputs": [],
            "outputs": [{"name": "onAircraftCreated", "label": "航空器创建事件"}],
            "methods": [{"name": "getActiveAircrafts", "label": "获取活跃航空器"}]
        },
        {
            "id": "resource_coordinate",
            "name": "资源坐标",
            "description": "提供图源中资源的坐标",
            "category": "resource",
            "icon": "location",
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
        },
        {
            "id": "pathfinder",
            "name": "寻路",
            "description": "控制实体向目标移动",
            "category": "movement",
            "icon": "route",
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
        },
        {
            "id": "condition_judgment",
            "name": "判断",
            "description": "根据条件判断并输出不同分支",
            "category": "logic",
            "icon": "switch",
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
        },
        {
            "id": "destroyer",
            "name": "销毁",
            "description": "销毁完成任务的实体",
            "category": "lifecycle",
            "icon": "delete",
            "properties": [],
            "inputs": [{"name": "destroy", "label": "销毁实体"}],
            "outputs": [{"name": "onDestroyed", "label": "销毁完成"}],
            "methods": []
        }
    ]
