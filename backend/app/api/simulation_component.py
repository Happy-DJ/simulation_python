"""Simulation component split API endpoints."""
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from ..database.sqlite import (
    get_db,
    SimulationComponentCategoryModel,
    SimulationComponentModel,
)
from ..models.schemas import ComponentCategoryCreate, ComponentCategoryUpdate, ComponentCategoryReorder

router = APIRouter()


@router.get("/categories", response_model=List[dict])
async def list_simulation_categories(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(SimulationComponentCategoryModel).order_by(
            SimulationComponentCategoryModel.sort_order,
            SimulationComponentCategoryModel.created_at,
        )
    )
    items = result.scalars().all()
    return [item.to_dict() for item in items]


@router.post("/categories", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_simulation_category(
    data: ComponentCategoryCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new simulation component category"""
    existing = await db.execute(
        select(SimulationComponentCategoryModel).where(
            SimulationComponentCategoryModel.code == data.code
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category with code '{data.code}' already exists",
        )
    if data.parentId:
        parent = await db.execute(
            select(SimulationComponentCategoryModel).where(
                SimulationComponentCategoryModel.id == data.parentId
            )
        )
        if not parent.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Parent category '{data.parentId}' not found",
            )
    category = SimulationComponentCategoryModel(
        id=str(uuid.uuid4()),
        name=data.name,
        code=data.code,
        icon=data.icon,
        icon_color=data.iconColor,
        parent_id=data.parentId,
        sort_order=data.sortOrder,
    )
    db.add(category)
    await db.flush()
    return category.to_dict()


@router.put("/categories/reorder", response_model=List[dict])
async def reorder_simulation_categories(
    data: ComponentCategoryReorder,
    db: AsyncSession = Depends(get_db),
):
    """Reorder simulation component categories"""
    updated = []
    for item in data.items:
        result = await db.execute(
            select(SimulationComponentCategoryModel).where(
                SimulationComponentCategoryModel.id == item["id"]
            )
        )
        category = result.scalar_one_or_none()
        if category:
            category.parent_id = item.get("parentId") or None
            if "sortOrder" in item:
                category.sort_order = item["sortOrder"]
            updated.append(category.to_dict())
    await db.flush()
    return updated


@router.put("/categories/{category_id}", response_model=dict)
async def update_simulation_category(
    category_id: str,
    data: ComponentCategoryUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update simulation component category"""
    result = await db.execute(
        select(SimulationComponentCategoryModel).where(
            SimulationComponentCategoryModel.id == category_id
        )
    )
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category '{category_id}' not found",
        )
    if data.code is not None:
        existing = await db.execute(
            select(SimulationComponentCategoryModel).where(
                SimulationComponentCategoryModel.code == data.code,
                SimulationComponentCategoryModel.id != category_id,
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Category with code '{data.code}' already exists",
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
    if data.parentId is not None:
        category.parent_id = data.parentId if data.parentId else None
    await db.flush()
    return category.to_dict()


@router.get("", response_model=List[dict])
async def list_simulation_components(
    category_id: Optional[str] = Query(None, alias="category_id"),
    categoryId: Optional[str] = None,
    scope: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status_filter"),
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    final_category_id = category_id or categoryId
    final_status = status_filter or status

    query = select(SimulationComponentModel).order_by(
        SimulationComponentModel.created_at.desc(),
        SimulationComponentModel.name,
    )
    if final_category_id:
        query = query.where(SimulationComponentModel.category_id == final_category_id)
    if scope:
        if scope in ["init", "sim"]:
            query = query.where(SimulationComponentModel.scope.in_([scope, "common"]))
        else:
            query = query.where(SimulationComponentModel.scope == scope)
    if final_status:
        query = query.where(SimulationComponentModel.status == final_status)

    result = await db.execute(query)
    items = result.scalars().all()
    return [item.to_dict() for item in items]


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_simulation_category(
    category_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete simulation component category"""
    result = await db.execute(
        select(SimulationComponentCategoryModel).where(
            SimulationComponentCategoryModel.id == category_id
        )
    )
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category '{category_id}' not found",
        )
    # Check if category has components
    has_components = await db.execute(
        select(SimulationComponentModel)
        .where(SimulationComponentModel.category_id == category_id)
        .limit(1)
    )
    if has_components.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete category that has components",
        )
    # Check if category has sub-categories
    has_children = await db.execute(
        select(SimulationComponentCategoryModel)
        .where(SimulationComponentCategoryModel.parent_id == category_id)
        .limit(1)
    )
    if has_children.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete category that has sub-categories",
        )
    await db.delete(category)
    return None

