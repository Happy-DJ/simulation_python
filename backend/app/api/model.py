"""
3D Model Management API endpoints
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from typing import List, Optional
from pathlib import Path
import uuid
import json
import aiofiles

from ..database.sqlite import get_db, ModelCategoryModel, Model3DModel
from ..models.schemas import (
    ModelCategoryCreate,
    ModelCategoryUpdate,
    ModelCategoryReorder,
    Model3DCreate,
    Model3DUpdate,
)
from ..config import settings

router = APIRouter()

ALLOWED_MODEL_EXTENSIONS = {".glb", ".gltf"}
MAX_MODEL_SIZE = 100 * 1024 * 1024  # 100MB


# ============ Category Endpoints ============

@router.get("/categories", response_model=List[dict])
async def list_model_categories(db: AsyncSession = Depends(get_db)):
    """Get all model categories"""
    query = select(ModelCategoryModel).order_by(
        ModelCategoryModel.sort_order,
        ModelCategoryModel.created_at
    )
    result = await db.execute(query)
    categories = result.scalars().all()
    return [c.to_dict() for c in categories]


@router.post("/categories", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_model_category(
    data: ModelCategoryCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new model category"""
    existing = await db.execute(
        select(ModelCategoryModel).where(ModelCategoryModel.code == data.code)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category with code '{data.code}' already exists"
        )

    if data.parentId:
        parent = await db.execute(
            select(ModelCategoryModel).where(ModelCategoryModel.id == data.parentId)
        )
        if not parent.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Parent category '{data.parentId}' not found"
            )
        level = await _get_category_level(db, data.parentId)
        if level >= 3:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Maximum category depth is 3 levels"
            )

    category = ModelCategoryModel(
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
async def reorder_model_categories(
    data: ModelCategoryReorder,
    db: AsyncSession = Depends(get_db)
):
    """Reorder model categories"""
    updated = []
    for item in data.items:
        result = await db.execute(
            select(ModelCategoryModel).where(ModelCategoryModel.id == item.get("id"))
        )
        category = result.scalar_one_or_none()
        if category:
            new_parent_id = item.get("parentId")
            if new_parent_id != category.parent_id:
                category.parent_id = new_parent_id if new_parent_id else None
            if "sortOrder" in item:
                category.sort_order = item["sortOrder"]
            updated.append(category.to_dict())
    await db.flush()
    return updated


@router.get("/categories/{category_id}", response_model=dict)
async def get_model_category(
    category_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get model category by ID"""
    result = await db.execute(
        select(ModelCategoryModel).where(ModelCategoryModel.id == category_id)
    )
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")
    return category.to_dict()


@router.put("/categories/{category_id}", response_model=dict)
async def update_model_category(
    category_id: str,
    data: ModelCategoryUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update model category"""
    result = await db.execute(
        select(ModelCategoryModel).where(ModelCategoryModel.id == category_id)
    )
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    if data.code is not None:
        existing = await db.execute(
            select(ModelCategoryModel).where(
                and_(
                    ModelCategoryModel.code == data.code,
                    ModelCategoryModel.id != category_id
                )
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(
                status_code=400,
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
    if data.parentId is not None:
        category.parent_id = data.parentId if data.parentId else None

    await db.flush()
    return category.to_dict()


@router.delete("/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_model_category(
    category_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete model category"""
    result = await db.execute(
        select(ModelCategoryModel).where(ModelCategoryModel.id == category_id)
    )
    category = result.scalar_one_or_none()
    if not category:
        raise HTTPException(status_code=404, detail="Category not found")

    has_models = await db.execute(
        select(Model3DModel).where(Model3DModel.category_id == category_id).limit(1)
    )
    if has_models.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Cannot delete category that has models")

    has_children = await db.execute(
        select(ModelCategoryModel).where(ModelCategoryModel.parent_id == category_id).limit(1)
    )
    if has_children.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Cannot delete category that has sub-categories")

    await db.delete(category)
    return None


# ============ Model Endpoints ============

@router.get("", response_model=List[dict])
async def list_models(
    category_id: Optional[str] = None,
    status_filter: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """Get all 3D models with optional filters"""
    query = select(Model3DModel).order_by(Model3DModel.created_at.desc())
    conditions = []
    if category_id:
        conditions.append(Model3DModel.category_id == category_id)
    if status_filter:
        conditions.append(Model3DModel.status == status_filter)
    if conditions:
        query = query.where(and_(*conditions))

    result = await db.execute(query)
    models = result.scalars().all()
    return [m.to_dict() for m in models]


@router.post("/upload", response_model=dict, status_code=status.HTTP_201_CREATED)
async def upload_model(
    file: UploadFile = File(...),
    name: str = Form(...),
    code: str = Form(...),
    description: Optional[str] = Form(None),
    categoryId: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db)
):
    """Upload a 3D model file"""
    # Validate file extension
    file_ext = Path(file.filename).suffix.lower() if file.filename else ""
    if file_ext not in ALLOWED_MODEL_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format. Allowed: {', '.join(ALLOWED_MODEL_EXTENSIONS)}"
        )

    # Check code uniqueness
    existing = await db.execute(
        select(Model3DModel).where(Model3DModel.code == code)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail=f"Model with code '{code}' already exists")

    # Read file content
    content = await file.read()
    file_size = len(content)
    if file_size > MAX_MODEL_SIZE:
        raise HTTPException(status_code=400, detail="File too large. Maximum size is 100MB")

    # Save file
    model_id = str(uuid.uuid4())
    model_dir = settings.UPLOAD_DIR / "models"
    model_dir.mkdir(parents=True, exist_ok=True)
    file_name = f"{model_id}{file_ext}"
    file_path = model_dir / file_name

    async with aiofiles.open(file_path, "wb") as f:
        await f.write(content)

    # Parse tags
    tags_list = json.loads(tags) if tags else []

    # Create database record
    model = Model3DModel(
        id=model_id,
        name=name,
        code=code,
        description=description,
        category_id=categoryId,
        file_path=f"/uploads/models/{file_name}",
        file_name=file.filename or file_name,
        file_size=file_size,
        file_format=file_ext.lstrip("."),
        version=1,
        tags=json.dumps(tags_list, ensure_ascii=False),
    )
    db.add(model)
    await db.flush()

    # Update category model count
    if categoryId:
        await _update_category_model_count(db, categoryId)

    return model.to_dict()


@router.post("/{model_id}/file", response_model=dict)
async def replace_model_file(
    model_id: str,
    file: UploadFile = File(...),
    name: Optional[str] = Form(None),
    code: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
    categoryId: Optional[str] = Form(None),
    status_value: Optional[str] = Form(None, alias="status"),
    tags: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db)
):
    """Replace 3D model file and apply optional metadata updates with single version increment"""
    result = await db.execute(
        select(Model3DModel).where(Model3DModel.id == model_id)
    )
    model = result.scalar_one_or_none()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    changed = False
    old_category_id = model.category_id

    if code is not None and code != model.code:
        existing = await db.execute(
            select(Model3DModel).where(
                and_(Model3DModel.code == code, Model3DModel.id != model_id)
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=400, detail=f"Model with code '{code}' already exists")
        model.code = code
        changed = True

    if name is not None and name != model.name:
        model.name = name
        changed = True
    if description is not None and description != model.description:
        model.description = description
        changed = True
    if categoryId is not None:
        new_category_id = categoryId if categoryId else None
        if new_category_id != model.category_id:
            model.category_id = new_category_id
            changed = True
    if status_value is not None and status_value != model.status:
        if status_value not in {"enabled", "disabled"}:
            raise HTTPException(status_code=400, detail="Invalid status value")
        model.status = status_value
        changed = True
    if tags is not None:
        try:
            tags_list = json.loads(tags) if tags else []
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid tags format")
        old_tags = json.loads(model.tags) if model.tags else []
        if tags_list != old_tags:
            model.tags = json.dumps(tags_list, ensure_ascii=False)
            changed = True

    file_ext = Path(file.filename).suffix.lower() if file.filename else ""
    if file_ext not in ALLOWED_MODEL_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format. Allowed: {', '.join(ALLOWED_MODEL_EXTENSIONS)}"
        )

    content = await file.read()
    file_size = len(content)
    if file_size > MAX_MODEL_SIZE:
        raise HTTPException(status_code=400, detail="File too large. Maximum size is 100MB")

    old_content = b""
    if model.file_path:
        old_file_path = settings.UPLOAD_DIR.parent / model.file_path.lstrip("/")
        if old_file_path.exists():
            async with aiofiles.open(old_file_path, "rb") as f:
                old_content = await f.read()

    model_dir = settings.UPLOAD_DIR / "models"
    model_dir.mkdir(parents=True, exist_ok=True)
    file_name = f"{model_id}{file_ext}"
    file_path = model_dir / file_name

    async with aiofiles.open(file_path, "wb") as f:
        await f.write(content)

    file_changed = old_content != content
    model.file_path = f"/uploads/models/{file_name}"
    model.file_name = file.filename or file_name
    model.file_size = file_size
    model.file_format = file_ext.lstrip(".")

    if changed or file_changed:
        model.version += 1

    await db.flush()

    if categoryId is not None and old_category_id != model.category_id:
        if old_category_id:
            await _update_category_model_count(db, old_category_id)
        if model.category_id:
            await _update_category_model_count(db, model.category_id)

    return model.to_dict()


@router.post("/{model_id}/thumbnail", response_model=dict)
async def upload_thumbnail(
    model_id: str,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db)
):
    """Upload thumbnail for a 3D model"""
    result = await db.execute(
        select(Model3DModel).where(Model3DModel.id == model_id)
    )
    model = result.scalar_one_or_none()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    # Validate image type
    content_type = file.content_type or ""
    if not content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")

    content = await file.read()
    thumb_dir = settings.UPLOAD_DIR / "models" / "thumbnails"
    thumb_dir.mkdir(parents=True, exist_ok=True)

    ext = Path(file.filename).suffix.lower() if file.filename else ".png"
    thumb_name = f"{model_id}{ext}"
    thumb_path = thumb_dir / thumb_name

    async with aiofiles.open(thumb_path, "wb") as f:
        await f.write(content)

    model.thumbnail_path = f"/uploads/models/thumbnails/{thumb_name}"
    await db.flush()
    return model.to_dict()


@router.get("/{model_id}", response_model=dict)
async def get_model(
    model_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get 3D model by ID"""
    result = await db.execute(
        select(Model3DModel).where(Model3DModel.id == model_id)
    )
    model = result.scalar_one_or_none()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    return model.to_dict()


@router.put("/{model_id}", response_model=dict)
async def update_model(
    model_id: str,
    data: Model3DUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update 3D model info and auto-increment version on substantive changes"""
    result = await db.execute(
        select(Model3DModel).where(Model3DModel.id == model_id)
    )
    model = result.scalar_one_or_none()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    changed = False

    if data.code is not None and data.code != model.code:
        existing = await db.execute(
            select(Model3DModel).where(
                and_(Model3DModel.code == data.code, Model3DModel.id != model_id)
            )
        )
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=400, detail=f"Model with code '{data.code}' already exists")
        model.code = data.code
        changed = True

    old_category_id = model.category_id
    if data.name is not None and data.name != model.name:
        model.name = data.name
        changed = True
    if data.description is not None and data.description != model.description:
        model.description = data.description
        changed = True
    if data.categoryId is not None:
        new_category_id = data.categoryId if data.categoryId else None
        if new_category_id != model.category_id:
            model.category_id = new_category_id
            changed = True
    if data.status is not None and data.status != model.status:
        model.status = data.status
        changed = True
    if data.tags is not None:
        old_tags = json.loads(model.tags) if model.tags else []
        if data.tags != old_tags:
            model.tags = json.dumps(data.tags, ensure_ascii=False)
            changed = True

    if changed:
        model.version += 1

    await db.flush()

    if data.categoryId is not None and old_category_id != model.category_id:
        if old_category_id:
            await _update_category_model_count(db, old_category_id)
        if model.category_id:
            await _update_category_model_count(db, model.category_id)

    return model.to_dict()


@router.delete("/{model_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_model(
    model_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Delete 3D model and its files"""
    result = await db.execute(
        select(Model3DModel).where(Model3DModel.id == model_id)
    )
    model = result.scalar_one_or_none()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")

    category_id = model.category_id

    # Delete files
    if model.file_path:
        file_path = settings.UPLOAD_DIR.parent / model.file_path.lstrip("/")
        if file_path.exists():
            file_path.unlink()
    if model.thumbnail_path:
        thumb_path = settings.UPLOAD_DIR.parent / model.thumbnail_path.lstrip("/")
        if thumb_path.exists():
            thumb_path.unlink()

    await db.delete(model)
    await db.flush()

    if category_id:
        await _update_category_model_count(db, category_id)

    return None


# ============ Helper Functions ============

async def _update_category_model_count(db: AsyncSession, category_id: str):
    """Update model_count for a category"""
    if not category_id:
        return
    result = await db.execute(
        select(Model3DModel).where(Model3DModel.category_id == category_id)
    )
    count = len(result.scalars().all())
    cat_result = await db.execute(
        select(ModelCategoryModel).where(ModelCategoryModel.id == category_id)
    )
    category = cat_result.scalar_one_or_none()
    if category:
        category.model_count = count


async def _get_category_level(db: AsyncSession, category_id: str) -> int:
    """Get the depth level of a category"""
    level = 1
    current_id = category_id
    while current_id:
        result = await db.execute(
            select(ModelCategoryModel).where(ModelCategoryModel.id == current_id)
        )
        category = result.scalar_one_or_none()
        if not category or not category.parent_id:
            break
        current_id = category.parent_id
        level += 1
    return level
