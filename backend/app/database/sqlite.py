"""
SQLite database configuration and session management
"""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import Column, String, DateTime, Text, Integer, Boolean, select
from datetime import datetime
import json

from ..config import settings


class Base(DeclarativeBase):
    """Base class for all models"""
    pass


# Create async engine
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,
    future=True
)

# Create async session factory
async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)


async def get_db() -> AsyncSession:
    """Dependency to get database session"""
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db():
    """Initialize database tables and run lightweight migrations"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

        # Ensure models_3d.version exists for older SQLite databases
        table_info = await conn.exec_driver_sql("PRAGMA table_info(models_3d)")
        existing_columns = {row[1] for row in table_info.fetchall()}
        if "version" not in existing_columns:
            await conn.exec_driver_sql(
                "ALTER TABLE models_3d ADD COLUMN version INTEGER NOT NULL DEFAULT 1"
            )

    from .component_split_migration import migrate_component_split_data
    await migrate_component_split_data()


async def close_db():
    """Close database connections"""
    await engine.dispose()


# ============ Database Models ============

class ImageSourceModel(Base):
    """Image source database model"""
    __tablename__ = "image_sources"
    
    id = Column(String(36), primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    background_image = Column(String(255), nullable=True)
    config = Column(Text, nullable=False, default="{}")  # JSON string
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "backgroundImage": self.background_image,
            "config": json.loads(self.config) if self.config else {},
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None
        }


class ScenarioModel(Base):
    """Scenario database model"""
    __tablename__ = "scenarios"
    
    id = Column(String(36), primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    image_source_id = Column(String(36), nullable=True)
    config = Column(Text, nullable=False, default="{}")  # JSON string
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "imageSourceId": self.image_source_id,
            "config": json.loads(self.config) if self.config else {},
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None
        }


class SimulationModel(Base):
    """Simulation run database model"""
    __tablename__ = "simulations"
    
    id = Column(String(36), primary_key=True)
    scenario_id = Column(String(36), nullable=False)
    status = Column(String(20), default="pending")  # pending, running, completed, failed
    progress = Column(Integer, default=0)  # 0-100
    duration = Column(Integer, default=86400)  # simulation duration in seconds
    result_path = Column(String(255), nullable=True)
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            "id": self.id,
            "scenarioId": self.scenario_id,
            "status": self.status,
            "progress": self.progress,
            "duration": self.duration,
            "resultPath": self.result_path,
            "errorMessage": self.error_message,
            "startedAt": self.started_at.isoformat() if self.started_at else None,
            "completedAt": self.completed_at.isoformat() if self.completed_at else None,
            "createdAt": self.created_at.isoformat() if self.created_at else None
        }


class ComponentCategoryModel(Base):
    """Component category database model for hierarchical classification"""
    __tablename__ = "component_categories"
    
    id = Column(String(36), primary_key=True)
    name = Column(String(100), nullable=False)
    code = Column(String(50), nullable=False)
    icon = Column(String(50), nullable=True, default="Folder")
    icon_color = Column(String(20), nullable=True, default="#409EFF")
    parent_id = Column(String(36), nullable=True)  # null for root categories
    sort_order = Column(Integer, default=0)
    type = Column(String(20), nullable=False)  # 'image_source' or 'scenario'
    component_count = Column(Integer, default=0)  # count of components in this category
    is_builtin = Column(Boolean, default=False)  # whether this is a built-in category
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "icon": self.icon,
            "iconColor": self.icon_color,
            "parentId": self.parent_id,
            "sortOrder": self.sort_order,
            "type": self.type,
            "componentCount": self.component_count,
            "isBuiltin": bool(self.is_builtin) if self.is_builtin is not None else False,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None
        }


class ComponentModel(Base):
    """Component database model"""
    __tablename__ = "components"
    
    id = Column(String(36), primary_key=True)
    name = Column(String(100), nullable=False)
    code = Column(String(50), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    icon = Column(String(50), nullable=True, default="Box")
    icon_color = Column(String(20), nullable=True, default="#409EFF")
    background_color = Column(String(20), nullable=True, default="#1E293B")
    title_color = Column(String(20), nullable=True, default="#FFFFFF")
    title_position = Column(String(20), nullable=True, default="bottom")  # top, center, bottom
    category_id = Column(String(36), nullable=True)
    type = Column(String(20), nullable=False)  # 'image_source' or 'scenario'
    scope = Column(String(20), nullable=True)  # 'init', 'sim', 'common' (only for scenario type)
    status = Column(String(20), default="enabled")  # 'enabled' or 'disabled'
    version = Column(Integer, default=1)
    definition = Column(Text, nullable=False, default="{}")  # JSON string for component definition
    is_builtin = Column(Boolean, default=False)  # whether this is a built-in component
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "description": self.description,
            "icon": self.icon,
            "iconColor": self.icon_color,
            "backgroundColor": self.background_color,
            "titleColor": self.title_color,
            "titlePosition": self.title_position,
            "categoryId": self.category_id,
            "type": self.type,
            "scope": self.scope,
            "status": self.status,
            "version": self.version,
            "definition": json.loads(self.definition) if self.definition else {},
            "isBuiltin": bool(self.is_builtin) if self.is_builtin is not None else False,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None
        }


class ComponentVersionModel(Base):
    """Component version history database model"""
    __tablename__ = "component_versions"
    
    id = Column(String(36), primary_key=True)
    component_id = Column(String(36), nullable=False)
    version = Column(Integer, nullable=False)
    change_summary = Column(Text, nullable=True)
    definition = Column(Text, nullable=False, default="{}")  # JSON snapshot of component definition
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def to_dict(self):
        return {
            "id": self.id,
            "componentId": self.component_id,
            "version": self.version,
            "changeSummary": self.change_summary,
            "definition": json.loads(self.definition) if self.definition else {},
            "createdAt": self.created_at.isoformat() if self.created_at else None
        }


class ResourceComponentCategoryModel(Base):
    """Resource component category model (split from component_categories)"""
    __tablename__ = "resource_component_categories"

    id = Column(String(36), primary_key=True)
    name = Column(String(100), nullable=False)
    code = Column(String(50), nullable=False, unique=True)
    icon = Column(String(50), nullable=True, default="Folder")
    icon_color = Column(String(20), nullable=True, default="#409EFF")
    parent_id = Column(String(36), nullable=True)
    sort_order = Column(Integer, default=0)
    component_count = Column(Integer, default=0)
    is_builtin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "icon": self.icon,
            "iconColor": self.icon_color,
            "parentId": self.parent_id,
            "sortOrder": self.sort_order,
            "componentCount": self.component_count,
            "isBuiltin": bool(self.is_builtin) if self.is_builtin is not None else False,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None
        }


class ResourceComponentModel(Base):
    """Resource component model (split from components where type=image_source)"""
    __tablename__ = "resource_components"

    id = Column(String(36), primary_key=True)
    name = Column(String(100), nullable=False)
    code = Column(String(50), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    icon = Column(String(50), nullable=True, default="Box")
    icon_color = Column(String(20), nullable=True, default="#409EFF")
    category_id = Column(String(36), nullable=True)
    status = Column(String(20), default="enabled")
    version = Column(Integer, default=1)
    definition = Column(Text, nullable=False, default="{}")
    is_builtin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "description": self.description,
            "icon": self.icon,
            "iconColor": self.icon_color,
            "backgroundColor": None,
            "titleColor": None,
            "titlePosition": None,
            "categoryId": self.category_id,
            "type": "image_source",
            "scope": "common",
            "status": self.status,
            "version": self.version,
            "definition": json.loads(self.definition) if self.definition else {},
            "isBuiltin": bool(self.is_builtin) if self.is_builtin is not None else False,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None
        }


class SimulationComponentCategoryModel(Base):
    """Simulation component category model (split from component_categories)"""
    __tablename__ = "simulation_component_categories"

    id = Column(String(36), primary_key=True)
    name = Column(String(100), nullable=False)
    code = Column(String(50), nullable=False, unique=True)
    icon = Column(String(50), nullable=True, default="Folder")
    icon_color = Column(String(20), nullable=True, default="#409EFF")
    parent_id = Column(String(36), nullable=True)
    sort_order = Column(Integer, default=0)
    component_count = Column(Integer, default=0)
    is_builtin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "icon": self.icon,
            "iconColor": self.icon_color,
            "parentId": self.parent_id,
            "sortOrder": self.sort_order,
            "componentCount": self.component_count,
            "isBuiltin": bool(self.is_builtin) if self.is_builtin is not None else False,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None
        }


class SimulationComponentModel(Base):
    """Simulation component model (split from components where type=scenario)"""
    __tablename__ = "simulation_components"

    id = Column(String(36), primary_key=True)
    name = Column(String(100), nullable=False)
    code = Column(String(50), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    icon = Column(String(50), nullable=True, default="Box")
    icon_color = Column(String(20), nullable=True, default="#409EFF")
    background_color = Column(String(20), nullable=True, default="#1E293B")
    title_color = Column(String(20), nullable=True, default="#FFFFFF")
    title_position = Column(String(20), nullable=True, default="bottom")
    category_id = Column(String(36), nullable=True)
    scope = Column(String(20), nullable=False, default="common")
    status = Column(String(20), default="enabled")
    version = Column(Integer, default=1)
    definition = Column(Text, nullable=False, default="{}")
    is_builtin = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "description": self.description,
            "icon": self.icon,
            "iconColor": self.icon_color,
            "backgroundColor": self.background_color,
            "titleColor": self.title_color,
            "titlePosition": self.title_position,
            "categoryId": self.category_id,
            "scope": self.scope,
            "status": self.status,
            "version": self.version,
            "definition": json.loads(self.definition) if self.definition else {},
            "isBuiltin": bool(self.is_builtin) if self.is_builtin is not None else False,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None
        }


class SimulationComponentVersionModel(Base):
    """Simulation component version model (split from component_versions)"""
    __tablename__ = "simulation_component_versions"

    id = Column(String(36), primary_key=True)
    component_id = Column(String(36), nullable=False)
    version = Column(Integer, nullable=False)
    change_summary = Column(Text, nullable=True)
    definition = Column(Text, nullable=False, default="{}")
    created_at = Column(DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "componentId": self.component_id,
            "version": self.version,
            "changeSummary": self.change_summary,
            "definition": json.loads(self.definition) if self.definition else {},
            "createdAt": self.created_at.isoformat() if self.created_at else None
        }


class ModelCategoryModel(Base):
    """Model category database model for hierarchical classification"""
    __tablename__ = "model_categories"

    id = Column(String(36), primary_key=True)
    name = Column(String(100), nullable=False)
    code = Column(String(50), nullable=False)
    icon = Column(String(50), nullable=True, default="Folder")
    icon_color = Column(String(20), nullable=True, default="#409EFF")
    parent_id = Column(String(36), nullable=True)
    sort_order = Column(Integer, default=0)
    model_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "icon": self.icon,
            "iconColor": self.icon_color,
            "parentId": self.parent_id,
            "sortOrder": self.sort_order,
            "modelCount": self.model_count,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None
        }


class Model3DModel(Base):
    """3D model database model"""
    __tablename__ = "models_3d"

    id = Column(String(36), primary_key=True)
    name = Column(String(100), nullable=False)
    code = Column(String(50), nullable=False, unique=True)
    description = Column(Text, nullable=True)
    category_id = Column(String(36), nullable=True)
    file_path = Column(String(255), nullable=False)
    file_name = Column(String(255), nullable=False)
    file_size = Column(Integer, default=0)
    file_format = Column(String(20), nullable=False)
    thumbnail_path = Column(String(255), nullable=True)
    status = Column(String(20), default="enabled")
    version = Column(Integer, nullable=False, default=1)
    tags = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "code": self.code,
            "description": self.description,
            "categoryId": self.category_id,
            "filePath": self.file_path,
            "fileName": self.file_name,
            "fileSize": self.file_size,
            "fileFormat": self.file_format,
            "thumbnailPath": self.thumbnail_path,
            "status": self.status,
            "version": self.version,
            "tags": json.loads(self.tags) if self.tags else [],
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None
        }


class OfflineSimulationModel(Base):
    """Offline simulation database model for trajectory playback"""
    __tablename__ = "offline_simulations"
    
    id = Column(String(36), primary_key=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    trajectory_path = Column(String(255), nullable=False)
    background_image = Column(String(255), nullable=True)
    frame_count = Column(Integer, default=0)
    duration = Column(Integer, default=0)  # Duration in seconds
    canvas_width = Column(Integer, default=1200)  # Canvas width in pixels
    canvas_height = Column(Integer, default=800)  # Canvas height in pixels
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "trajectoryPath": self.trajectory_path,
            "backgroundImage": self.background_image,
            "frameCount": self.frame_count,
            "duration": self.duration,
            "canvasWidth": self.canvas_width,
            "canvasHeight": self.canvas_height,
            "createdAt": self.created_at.isoformat() if self.created_at else None,
            "updatedAt": self.updated_at.isoformat() if self.updated_at else None
        }
