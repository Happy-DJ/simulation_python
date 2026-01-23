"""
Simulation API endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional
from pathlib import Path
import uuid
import json
from datetime import datetime

from ..database.sqlite import get_db, SimulationModel, ScenarioModel, ImageSourceModel
from ..models.schemas import SimulationCreate, SimulationResponse, SimulationFrameResponse
from ..config import settings
from ..services.simulation_service import (
    run_simulation_task,
    pause_simulation,
    resume_simulation,
    stop_simulation,
    get_simulation_runtime_status
)

router = APIRouter()


@router.get("", response_model=list)
async def list_simulations(db: AsyncSession = Depends(get_db)):
    """Get all simulations"""
    result = await db.execute(
        select(SimulationModel).order_by(SimulationModel.created_at.desc())
    )
    simulations = result.scalars().all()
    return [s.to_dict() for s in simulations]


@router.post("", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_simulation(
    data: SimulationCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """Start a new simulation"""
    # Verify scenario exists
    result = await db.execute(
        select(ScenarioModel).where(ScenarioModel.id == data.scenarioId)
    )
    scenario = result.scalar_one_or_none()
    if not scenario:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Scenario '{data.scenarioId}' not found"
        )

    image_source_config = None
    if scenario.image_source_id:
        result = await db.execute(
            select(ImageSourceModel).where(ImageSourceModel.id == scenario.image_source_id)
        )
        image_source = result.scalar_one_or_none()
        if image_source and image_source.config:
            image_source_config = json.loads(image_source.config)

    scenario_config = json.loads(scenario.config)
    if image_source_config is not None:
        scenario_config["imageSourceConfig"] = image_source_config
        base_data = scenario_config.get("baseData") if isinstance(scenario_config.get("baseData"), dict) else {}
        if base_data is None:
            base_data = {}
        base_data["imageSource"] = image_source_config
        scenario_config["baseData"] = base_data

    if scenario_config.get("simFlow") is None and isinstance(scenario_config.get("components"), list):
        scenario_config["simFlow"] = scenario_config.get("components", [])

    duration = scenario_config.get("simulationDuration", data.duration)

    simulation_id = str(uuid.uuid4())
    result_path = str(settings.RESULT_DIR / f"sim_{simulation_id}")

    simulation = SimulationModel(
        id=simulation_id,
        scenario_id=data.scenarioId,
        status="pending",
        progress=0,
        duration=duration,
        result_path=result_path
    )
    db.add(simulation)
    await db.flush()

    background_tasks.add_task(
        run_simulation_task,
        simulation_id=simulation_id,
        scenario_config=scenario_config,
        duration=duration,
        result_path=result_path
    )

    return simulation.to_dict()


@router.get("/{simulation_id}", response_model=dict)
async def get_simulation(
    simulation_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get simulation by ID"""
    result = await db.execute(
        select(SimulationModel).where(SimulationModel.id == simulation_id)
    )
    simulation = result.scalar_one_or_none()
    if not simulation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation '{simulation_id}' not found"
        )
    return simulation.to_dict()


@router.get("/{simulation_id}/status", response_model=dict)
async def get_simulation_status(
    simulation_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get simulation status"""
    result = await db.execute(
        select(SimulationModel).where(SimulationModel.id == simulation_id)
    )
    simulation = result.scalar_one_or_none()
    if not simulation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation '{simulation_id}' not found"
        )
    return {
        "id": simulation.id,
        "status": simulation.status,
        "progress": simulation.progress,
        "errorMessage": simulation.error_message
    }


@router.get("/{simulation_id}/frame", response_model=dict)
async def get_simulation_frame(
    simulation_id: str,
    time: int = 0,
    speed: int = 1,
    db: AsyncSession = Depends(get_db)
):
    """Get simulation frame at specified time"""
    result = await db.execute(
        select(SimulationModel).where(SimulationModel.id == simulation_id)
    )
    simulation = result.scalar_one_or_none()
    if not simulation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation '{simulation_id}' not found"
        )
    
    if simulation.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Simulation is not completed yet. Status: {simulation.status}"
        )
    
    # Calculate which hour file to read
    hour = time // 3600
    hour_file = Path(simulation.result_path) / "hourly" / f"hour_{hour:02d}.json"
    
    if not hour_file.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Result file for hour {hour} not found"
        )
    
    with open(hour_file, "r", encoding="utf-8") as f:
        hour_data = json.load(f)
    
    # Find the frame at the specified time
    frame_index = time % 3600
    if frame_index < len(hour_data.get("frames", [])):
        frame = hour_data["frames"][frame_index]
    else:
        frame = {"time": time, "simTime": "", "entities": [], "events": []}
    
    return {
        "frame": frame,
        "totalFrames": simulation.duration,
        "currentHour": hour
    }


@router.get("/{simulation_id}/results/hourly/{hour}", response_model=dict)
async def get_hourly_result(
    simulation_id: str,
    hour: int,
    db: AsyncSession = Depends(get_db)
):
    """Get hourly simulation result"""
    result = await db.execute(
        select(SimulationModel).where(SimulationModel.id == simulation_id)
    )
    simulation = result.scalar_one_or_none()
    if not simulation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation '{simulation_id}' not found"
        )
    
    hour_file = Path(simulation.result_path) / "hourly" / f"hour_{hour:02d}.json"
    if not hour_file.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Result file for hour {hour} not found"
        )
    
    with open(hour_file, "r", encoding="utf-8") as f:
        return json.load(f)


@router.get("/{simulation_id}/results/entity/{entity_id}", response_model=dict)
async def get_entity_timeline(
    simulation_id: str,
    entity_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get entity timeline"""
    result = await db.execute(
        select(SimulationModel).where(SimulationModel.id == simulation_id)
    )
    simulation = result.scalar_one_or_none()
    if not simulation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation '{simulation_id}' not found"
        )
    
    entity_file = Path(simulation.result_path) / "entities" / f"{entity_id}.json"
    if not entity_file.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Entity '{entity_id}' timeline not found"
        )
    
    with open(entity_file, "r", encoding="utf-8") as f:
        return json.load(f)


@router.get("/{simulation_id}/statistics", response_model=dict)
async def get_simulation_statistics(
    simulation_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get simulation statistics"""
    result = await db.execute(
        select(SimulationModel).where(SimulationModel.id == simulation_id)
    )
    simulation = result.scalar_one_or_none()
    if not simulation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation '{simulation_id}' not found"
        )
    
    stats_file = Path(simulation.result_path) / "statistics.json"
    if not stats_file.exists():
        return {
            "totalArrivals": 0,
            "totalDepartures": 0,
            "avgTaxiTime": 0,
            "maxEntities": 0,
            "hourlyStats": []
        }
    
    with open(stats_file, "r", encoding="utf-8") as f:
        return json.load(f)


@router.get("/{simulation_id}/entities", response_model=list)
async def list_simulation_entities(
    simulation_id: str,
    db: AsyncSession = Depends(get_db)
):
    """List all entities in simulation"""
    result = await db.execute(
        select(SimulationModel).where(SimulationModel.id == simulation_id)
    )
    simulation = result.scalar_one_or_none()
    if not simulation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation '{simulation_id}' not found"
        )
    
    entities_dir = Path(simulation.result_path) / "entities"
    if not entities_dir.exists():
        return []
    
    entities = []
    for entity_file in entities_dir.glob("*.json"):
        with open(entity_file, "r", encoding="utf-8") as f:
            data = json.load(f)
        entities.append({
            "id": data.get("entityId", entity_file.stem),
            "type": data.get("type"),
            "state": data.get("timeline", [{}])[-1].get("state") if data.get("timeline") else "unknown"
        })
    
    return entities


@router.post("/{simulation_id}/pause", response_model=dict)
async def pause_simulation_endpoint(
    simulation_id: str,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(SimulationModel).where(SimulationModel.id == simulation_id)
    )
    simulation = result.scalar_one_or_none()
    if not simulation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation '{simulation_id}' not found"
        )
    
    if pause_simulation(simulation_id):
        return {"success": True, "message": "Simulation paused"}
    
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Simulation is not running or already paused"
    )


@router.post("/{simulation_id}/resume", response_model=dict)
async def resume_simulation_endpoint(
    simulation_id: str,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(SimulationModel).where(SimulationModel.id == simulation_id)
    )
    simulation = result.scalar_one_or_none()
    if not simulation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation '{simulation_id}' not found"
        )
    
    if resume_simulation(simulation_id):
        return {"success": True, "message": "Simulation resumed"}
    
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Simulation is not running or not paused"
    )


@router.post("/{simulation_id}/stop", response_model=dict)
async def stop_simulation_endpoint(
    simulation_id: str,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(SimulationModel).where(SimulationModel.id == simulation_id)
    )
    simulation = result.scalar_one_or_none()
    if not simulation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation '{simulation_id}' not found"
        )
    
    if stop_simulation(simulation_id):
        return {"success": True, "message": "Simulation stop requested"}
    
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Simulation is not running"
    )


@router.get("/{simulation_id}/runtime-status", response_model=dict)
async def get_runtime_status(
    simulation_id: str,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(SimulationModel).where(SimulationModel.id == simulation_id)
    )
    simulation = result.scalar_one_or_none()
    if not simulation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Simulation '{simulation_id}' not found"
        )
    
    runtime_status = get_simulation_runtime_status(simulation_id)
    if runtime_status:
        return {
            "id": simulation_id,
            "dbStatus": simulation.status,
            "runtime": runtime_status
        }
    
    return {
        "id": simulation_id,
        "dbStatus": simulation.status,
        "runtime": None
    }
