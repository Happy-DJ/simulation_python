"""
Image Source API endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
import uuid
import json

from ..database.sqlite import get_db, ImageSourceModel, ScenarioModel
from ..config import settings
from ..models.schemas import (
    ImageSourceCreate, 
    ImageSourceUpdate, 
    ImageSourceResponse,
    ImageSourceConfig
)

router = APIRouter()


def _sync_image_source_to_workspaces(source: ImageSourceModel) -> None:
    scenarios_dir = settings.WORKSPACE_DIR
    if not scenarios_dir.exists():
        return

    for workspace_dir in scenarios_dir.iterdir():
        if not workspace_dir.is_dir():
            continue
        config_dir = workspace_dir / "config"
        if not config_dir.exists():
            continue
        scenario_path = config_dir / "scenario.json"
        if not scenario_path.exists():
            continue
        try:
            scenario_config = json.loads(scenario_path.read_text(encoding="utf-8"))
        except Exception:
            continue
        if scenario_config.get("imageSourceId") != source.id:
            continue

        (config_dir / "image_source.json").write_text(
            json.dumps(json.loads(source.config) if source.config else {}, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )



@router.get("", response_model=List[dict])
async def list_image_sources(db: AsyncSession = Depends(get_db)):
    """Get all image sources"""
    result = await db.execute(select(ImageSourceModel).order_by(ImageSourceModel.created_at.desc()))
    sources = result.scalars().all()
    return [s.to_dict() for s in sources]


@router.post("", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_image_source(
    data: ImageSourceCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new image source"""
    # Check if name already exists
    existing = await db.execute(
        select(ImageSourceModel).where(ImageSourceModel.name == data.name)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Image source with name '{data.name}' already exists"
        )
    
    source = ImageSourceModel(
        id=str(uuid.uuid4()),
        name=data.name,
        description=data.description,
        config=json.dumps(ImageSourceConfig().model_dump())
    )
    db.add(source)
    await db.flush()
    return source.to_dict()


@router.get("/{source_id}", response_model=dict)
async def get_image_source(
    source_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get image source by ID"""
    result = await db.execute(
        select(ImageSourceModel).where(ImageSourceModel.id == source_id)
    )
    source = result.scalar_one_or_none()
    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Image source '{source_id}' not found"
        )
    return source.to_dict()


@router.put("/{source_id}", response_model=dict)
async def update_image_source(
    source_id: str,
    data: ImageSourceUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update image source"""
    result = await db.execute(
        select(ImageSourceModel).where(ImageSourceModel.id == source_id)
    )
    source = result.scalar_one_or_none()
    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Image source '{source_id}' not found"
        )
    
    if data.name is not None:
        # Check if new name conflicts with existing
        existing = await db.execute(
            select(ImageSourceModel).where(
                ImageSourceModel.name == data.name,
                ImageSourceModel.id != source_id
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Image source with name '{data.name}' already exists"
            )
        source.name = data.name
    
    if data.description is not None:
        source.description = data.description
    
    if data.backgroundImage is not None:
        source.background_image = data.backgroundImage
    
    if data.config is not None:
        source.config = json.dumps(data.config.model_dump())

    await db.flush()
    _sync_image_source_to_workspaces(source)
    return source.to_dict()


@router.delete("/{source_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_image_source(
    source_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete image source"""
    # Check if image source exists
    result = await db.execute(
        select(ImageSourceModel).where(ImageSourceModel.id == source_id)
    )
    source = result.scalar_one_or_none()
    if not source:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Image source '{source_id}' not found"
        )
    
    # Check if any scenarios reference this image source
    scenario_result = await db.execute(
        select(ScenarioModel).where(ScenarioModel.image_source_id == source_id)
    )
    referencing_scenarios = scenario_result.scalars().all()
    
    if referencing_scenarios:
        scenario_names = [s.name for s in referencing_scenarios]
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot delete image source. Referenced by scenarios: {', '.join(scenario_names)}"
        )
    
    # Safe to delete
    await db.delete(source)
    return None
