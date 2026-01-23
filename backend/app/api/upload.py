"""
File Upload API endpoints
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, status
from pathlib import Path
import uuid
import aiofiles

from ..config import settings

router = APIRouter()


@router.post("/image")
async def upload_image(file: UploadFile = File(...)):
    """Upload background image for image source"""
    if file.content_type not in settings.ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type. Allowed types: {settings.ALLOWED_IMAGE_TYPES}"
        )
    
    ext = Path(file.filename).suffix if file.filename else ".png"
    filename = f"{uuid.uuid4()}{ext}"
    file_path = settings.UPLOAD_DIR / "images" / filename
    
    file_path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        async with aiofiles.open(file_path, "wb") as f:
            content = await file.read()
            if len(content) > settings.MAX_UPLOAD_SIZE:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"File too large. Max size: {settings.MAX_UPLOAD_SIZE / 1024 / 1024}MB"
                )
            await f.write(content)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save file: {str(e)}"
        )
    
    return {
        "filename": filename,
        "path": f"/uploads/images/{filename}",
        "size": len(content),
        "contentType": file.content_type
    }


@router.post("/excel")
async def upload_excel(file: UploadFile = File(...)):
    """Upload Excel file for flight plan data"""
    allowed_types = settings.ALLOWED_EXCEL_TYPES + ["text/csv"]
    if file.content_type not in allowed_types:
        ext = Path(file.filename).suffix.lower() if file.filename else ""
        if ext not in [".xlsx", ".xls", ".csv"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid file type. Allowed: Excel (.xlsx, .xls) or CSV (.csv)"
            )
    
    ext = Path(file.filename).suffix if file.filename else ".xlsx"
    filename = f"{uuid.uuid4()}{ext}"
    file_path = settings.UPLOAD_DIR / "excel" / filename
    
    file_path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        async with aiofiles.open(file_path, "wb") as f:
            content = await file.read()
            if len(content) > settings.MAX_UPLOAD_SIZE:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"File too large. Max size: {settings.MAX_UPLOAD_SIZE / 1024 / 1024}MB"
                )
            await f.write(content)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save file: {str(e)}"
        )
    
    return {
        "filename": filename,
        "path": f"/uploads/excel/{filename}",
        "originalName": file.filename,
        "size": len(content),
        "contentType": file.content_type
    }


@router.post("/json")
async def upload_json(file: UploadFile = File(...)):
    """Upload JSON file for static data"""
    ext = Path(file.filename).suffix.lower() if file.filename else ""
    if file.content_type not in ["application/json", "text/json"] and ext != ".json":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file type. Allowed: JSON (.json)"
        )

    filename = f"{uuid.uuid4()}.json"
    file_path = settings.UPLOAD_DIR / "json" / filename

    file_path.parent.mkdir(parents=True, exist_ok=True)

    try:
        async with aiofiles.open(file_path, "wb") as f:
            content = await file.read()
            if len(content) > settings.MAX_UPLOAD_SIZE:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"File too large. Max size: {settings.MAX_UPLOAD_SIZE / 1024 / 1024}MB"
                )
            await f.write(content)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save file: {str(e)}"
        )

    return {
        "filename": filename,
        "path": f"/uploads/json/{filename}",
        "originalName": file.filename,
        "size": len(content),
        "contentType": file.content_type
    }


@router.post("/icon")
async def upload_icon(file: UploadFile = File(...)):
    """Upload icon for resources"""
    if file.content_type not in settings.ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid file type. Allowed types: {settings.ALLOWED_IMAGE_TYPES}"
        )
    
    ext = Path(file.filename).suffix if file.filename else ".png"
    filename = f"{uuid.uuid4()}{ext}"
    file_path = settings.UPLOAD_DIR / "icons" / filename
    
    file_path.parent.mkdir(parents=True, exist_ok=True)
    
    try:
        async with aiofiles.open(file_path, "wb") as f:
            content = await file.read()
            await f.write(content)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save file: {str(e)}"
        )
    
    return {
        "filename": filename,
        "path": f"/uploads/icons/{filename}",
        "size": len(content)
    }
