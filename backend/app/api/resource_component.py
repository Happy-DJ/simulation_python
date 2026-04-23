"""Resource component split API endpoints."""
import uuid
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional

from ..database.sqlite import (
    get_db,
    ResourceComponentCategoryModel,
    ResourceComponentModel,
)
from ..models.schemas import ComponentCategoryCreate, ComponentCategoryUpdate, ComponentCategoryReorder

router = APIRouter()


@router.get("/categories", response_model=List[dict])
async def list_resource_categories(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ResourceComponentCategoryModel).order_by(
            ResourceComponentCategoryModel.sort_order,
            ResourceComponentCategoryModel.created_at,
        )
    )
    items = result.scalars().all()
    return [item.to_dict() for item in items]


@router.post("/categories", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_resource_category(
    data: ComponentCategoryCreate,
    db: AsyncSession = Depends(get_db),
):
    """Create a new resource component category"""
    existing = await db.execute(
        select(ResourceComponentCategoryModel).where(
            ResourceComponentCategoryModel.code == data.code
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category with code '{data.code}' already exists",
        )
    if data.parentId:
        parent = await db.execute(
            select(ResourceComponentCategoryModel).where(
                ResourceComponentCategoryModel.id == data.parentId
            )
        )
        if not parent.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Parent category '{data.parentId}' not found",
            )
    category = ResourceComponentCategoryModel(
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
async def reorder_resource_categories(
    data: ComponentCategoryReorder,
    db: AsyncSession = Depends(get_db),
):
    """Reorder resource component categories"""
    updated = []
    for item in data.items:
        result = await db.execute(
            select(ResourceComponentCategoryModel).where(
                ResourceComponentCategoryModel.id == item["id"]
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
async def update_resource_category(
    category_id: str,
    data: ComponentCategoryUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Update resource component category"""
    result = await db.execute(
        select(ResourceComponentCategoryModel).where(
            ResourceComponentCategoryModel.id == category_id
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
            select(ResourceComponentCategoryModel).where(
                ResourceComponentCategoryModel.code == data.code,
                ResourceComponentCategoryModel.id != category_id,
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
async def list_resource_components(
    category_id: Optional[str] = Query(None, alias="category_id"),
    categoryId: Optional[str] = None,
    status_filter: Optional[str] = Query(None, alias="status_filter"),
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    final_category_id = category_id or categoryId
    final_status = status_filter or status

    query = select(ResourceComponentModel).order_by(
        ResourceComponentModel.created_at.desc(),
        ResourceComponentModel.name,
    )
    if final_category_id:
        query = query.where(ResourceComponentModel.category_id == final_category_id)
    if final_status:
        query = query.where(ResourceComponentModel.status == final_status)

    result = await db.execute(query)
    items = result.scalars().all()
    return [item.to_dict() for item in items]


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_resource_category(
    category_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Delete resource component category"""
    result = await db.execute(
        select(ResourceComponentCategoryModel).where(
            ResourceComponentCategoryModel.id == category_id
        )
    )
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category '{category_id}' not found",
        )
    has_components = await db.execute(
        select(ResourceComponentModel)
        .where(ResourceComponentModel.category_id == category_id)
        .limit(1)
    )
    if has_components.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete category that has components",
        )
    has_children = await db.execute(
        select(ResourceComponentCategoryModel)
        .where(ResourceComponentCategoryModel.parent_id == category_id)
        .limit(1)
    )
    if has_children.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete category that has sub-categories",
        )
    await db.delete(category)
    return None


@router.put("/{component_id}", response_model=dict)
async def update_resource_component(
    component_id: str,
    data: dict,
    db: AsyncSession = Depends(get_db),
):
    """Update resource component"""
    result = await db.execute(
        select(ResourceComponentModel).where(ResourceComponentModel.id == component_id)
    )
    component = result.scalar_one_or_none()
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component '{component_id}' not found",
        )

    # Update fields
    if "name" in data and data["name"] is not None:
        component.name = data["name"]
    if "description" in data and data["description"] is not None:
        component.description = data["description"]
    if "icon" in data and data["icon"] is not None:
        component.icon = data["icon"]
    if "iconColor" in data and data["iconColor"] is not None:
        component.icon_color = data["iconColor"]
    if "categoryId" in data:
        component.category_id = data["categoryId"] if data["categoryId"] else None
    if "status" in data and data["status"] is not None:
        component.status = data["status"]
    if "definition" in data and data["definition"] is not None:
        import json
        component.definition = json.dumps(data["definition"], ensure_ascii=False)
        component.version += 1

    await db.flush()
    return component.to_dict()


@router.put("/{component_id}/status", response_model=dict)
async def update_resource_component_status(
    component_id: str,
    data: dict,
    db: AsyncSession = Depends(get_db),
):
    """Update resource component status"""
    result = await db.execute(
        select(ResourceComponentModel).where(ResourceComponentModel.id == component_id)
    )
    component = result.scalar_one_or_none()
    if not component:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Component '{component_id}' not found",
        )

    status_value = data.get("status")
    if status_value not in ("enabled", "disabled"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Status must be 'enabled' or 'disabled'",
        )

    component.status = status_value
    await db.flush()
    return component.to_dict()
