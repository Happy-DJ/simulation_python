"""
Offline Simulation API endpoints for trajectory playback
"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import Optional
from pathlib import Path
import uuid
import json
import aiofiles
import shutil
from datetime import datetime

from ..database.sqlite import get_db, OfflineSimulationModel
from ..models.schemas import OfflineSimulationResponse, OfflineSimulationList
from ..config import settings

router = APIRouter()


async def parse_trajectory_metadata(trajectory_path: Path) -> tuple[int, int]:
    """Parse trajectory JSON to extract frame_count and duration"""
    try:
        async with aiofiles.open(trajectory_path, "r", encoding="utf-8") as f:
            content = await f.read()
            data = json.loads(content)
        
        if not isinstance(data, list) or len(data) == 0:
            return 0, 0
        
        frame_count = len(data)
        
        # Calculate duration from time range
        first_time = data[0].get("syst", "")
        last_time = data[-1].get("syst", "")
        
        if first_time and last_time:
            try:
                from dateutil import parser
                start = parser.parse(first_time)
                end = parser.parse(last_time)
                duration = int((end - start).total_seconds())
            except Exception:
                duration = frame_count
        else:
            duration = frame_count
        
        return frame_count, duration
    except Exception:
        return 0, 0


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_offline_simulation(
    name: str = Form(...),
    description: Optional[str] = Form(None),
    canvas_width: int = Form(1200),
    canvas_height: int = Form(800),
    trajectory: UploadFile = File(...),
    background: Optional[UploadFile] = File(None),
    db: AsyncSession = Depends(get_db)
):
    """Create offline simulation with trajectory file and optional background image"""
    # Validate trajectory file
    if not trajectory.filename or not trajectory.filename.endswith(".json"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Trajectory file must be JSON format"
        )
    
    # Generate ID and create directory
    simulation_id = str(uuid.uuid4())
    sim_dir = settings.UPLOAD_DIR / "trajectories" / simulation_id
    sim_dir.mkdir(parents=True, exist_ok=True)
    
    # Save trajectory file
    trajectory_path = sim_dir / "trajectory.json"
    try:
        async with aiofiles.open(trajectory_path, "wb") as f:
            content = await trajectory.read()
            await f.write(content)
    except Exception as e:
        shutil.rmtree(sim_dir, ignore_errors=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save trajectory file: {str(e)}"
        )
    
    # Parse trajectory metadata
    frame_count, duration = await parse_trajectory_metadata(trajectory_path)
    
    # Save background image if provided
    background_image_path = None
    if background:
        ext = Path(background.filename).suffix if background.filename else ".png"
        background_filename = f"background{ext}"
        background_path = sim_dir / background_filename
        try:
            async with aiofiles.open(background_path, "wb") as f:
                bg_content = await background.read()
                await f.write(bg_content)
            background_image_path = f"/uploads/trajectories/{simulation_id}/{background_filename}"
        except Exception as e:
            shutil.rmtree(sim_dir, ignore_errors=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to save background image: {str(e)}"
            )
    
    # Create database record
    offline_sim = OfflineSimulationModel(
        id=simulation_id,
        name=name,
        description=description,
        trajectory_path=f"/uploads/trajectories/{simulation_id}/trajectory.json",
        background_image=background_image_path,
        frame_count=frame_count,
        duration=duration,
        canvas_width=canvas_width,
        canvas_height=canvas_height
    )
    db.add(offline_sim)
    await db.flush()
    
    return offline_sim.to_dict()


@router.get("", response_model=OfflineSimulationList)
async def list_offline_simulations(
    page: int = 1,
    size: int = 20,
    search: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """List offline simulations with pagination and search"""
    # Build query
    query = select(OfflineSimulationModel)
    
    # Apply search filter
    if search:
        query = query.where(OfflineSimulationModel.name.ilike(f"%{search}%"))
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = total_result.scalar() or 0
    
    # Apply pagination
    query = query.order_by(OfflineSimulationModel.created_at.desc())
    query = query.offset((page - 1) * size).limit(size)
    
    # Execute query
    result = await db.execute(query)
    simulations = result.scalars().all()
    
    return {
        "items": [s.to_dict() for s in simulations],
        "total": total,
        "page": page,
        "size": size
    }


@router.get("/{id}", response_model=OfflineSimulationResponse)
async def get_offline_simulation(
    id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get offline simulation by ID"""
    result = await db.execute(
        select(OfflineSimulationModel).where(OfflineSimulationModel.id == id)
    )
    simulation = result.scalar_one_or_none()
    
    if not simulation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Offline simulation '{id}' not found"
        )
    
    return simulation.to_dict()


@router.get("/{id}/trajectory")
async def get_trajectory(
    id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get trajectory JSON content"""
    result = await db.execute(
        select(OfflineSimulationModel).where(OfflineSimulationModel.id == id)
    )
    simulation = result.scalar_one_or_none()
    
    if not simulation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Offline simulation '{id}' not found"
        )
    
    # Read trajectory file
    trajectory_file = settings.UPLOAD_DIR / "trajectories" / id / "trajectory.json"
    if not trajectory_file.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Trajectory file not found"
        )
    
    try:
        async with aiofiles.open(trajectory_file, "r", encoding="utf-8") as f:
            content = await f.read()
            return json.loads(content)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to read trajectory file: {str(e)}"
        )


@router.delete("/{id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_offline_simulation(
    id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete offline simulation and cleanup files"""
    result = await db.execute(
        select(OfflineSimulationModel).where(OfflineSimulationModel.id == id)
    )
    simulation = result.scalar_one_or_none()
    
    if not simulation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Offline simulation '{id}' not found"
        )
    
    # Delete database record
    await db.delete(simulation)
    await db.flush()
    
    # Delete files
    sim_dir = settings.UPLOAD_DIR / "trajectories" / id
    if sim_dir.exists():
        shutil.rmtree(sim_dir, ignore_errors=True)
    
    return None
