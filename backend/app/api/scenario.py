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
from .component import BUILTIN_COMPONENTS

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

    if scenario_config.get("simFlow") is None:
        scenario_config["simFlow"] = []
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

    safe_name = Path(file).name
    if safe_name != file or not safe_name.lower().endswith(".zip"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid package file name"
        )

    if not safe_name.startswith(f"{scenario_id}_"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Package file does not belong to scenario"
        )

    package_root = settings.PACKAGE_DIR.resolve()
    package_path = (package_root / safe_name).resolve()
    if package_root not in package_path.parents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid package file path"
        )

    if not package_path.exists() or not package_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Package file not found"
        )
    return FileResponse(package_path, filename=safe_name)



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
    scenario_config["simFlow"] = []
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
    components: List[Dict[str, Any]] = []
    for component in BUILTIN_COMPONENTS:
        definition = component.get("definition") or {}
        components.append({
            "id": component["code"],
            "name": component["name"],
            "description": component.get("description", ""),
            "category": component.get("category", "custom"),
            "icon": component.get("icon", "Box"),
            "properties": json.loads(json.dumps(definition.get("properties", []), ensure_ascii=False)),
            "inputs": json.loads(json.dumps(definition.get("inputs", []), ensure_ascii=False)),
            "outputs": json.loads(json.dumps(definition.get("outputs", []), ensure_ascii=False)),
            "methods": json.loads(json.dumps(definition.get("methods", []), ensure_ascii=False)),
            "scope": component.get("scope", "common"),
            "status": "enabled"
        })
    return components
